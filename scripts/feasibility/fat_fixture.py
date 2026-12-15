"""Offline Phase A experiment. Only temporary, unmounted SDK images and generated clips.

This checks FAT operations independent of Android grants. No image, path or device input.
"""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess as sp
import tempfile
import unittest

ASSETS = Path("tv-app/assets/generated")


class VirtualCard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=".local")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.image = self.root / "fixture.img"
        sp.run(["mksdcard", "256M", self.image], check=True, timeout=30)
        with self.image.open("rb") as card:
            self.assertEqual(card.read(512)[82:90], b"FAT32   ")
        for folder in ("Movies", "Movies/Incoming", "Library", "Staging", "Recovery"):
            self.fat("mmd", "::/" + folder)

    def fat(self, command, *args, data=b"", check=True):
        return sp.run([command, "-i", self.image, *args], input=data, capture_output=True,
                      check=check, timeout=15)

    def put(self, name, data):
        # Skip any name clash. Successful creation also requires exact readback.
        self.fat("mcopy", "-D", "s", "-", "::/" + name, data=data)
        self.assertEqual(self.read(name), data)

    def read(self, name):
        return self.fat("mcopy", "::/" + name, "-").stdout

    def replay_fixture(self, db):
        # Test oracle for one fixed fixture. Never use a path supplied by metadata.
        record = json.loads(self.read("Recovery/committed.json"))
        digest = sha256(self.read("Library/active.mp4")).hexdigest()
        if record != ["a1", "active.mp4", digest]:
            raise ValueError("unverified fixture")
        with db:
            db.execute("insert into active values (?,?,?) on conflict(id) do nothing", record)
            self.assertEqual(db.execute("select * from active").fetchall(), [tuple(record)])

    def test_bad_committed_digest(self):
        self.put("Library/active.mp4", (ASSETS / "night.mp4").read_bytes())
        self.put("Recovery/committed.json", json.dumps(["a1", "active.mp4", "0" * 64]).encode())
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("create table active(id text primary key, name text, digest text)")
            with self.assertRaisesRegex(ValueError, "unverified fixture"):
                self.replay_fixture(db)
            self.assertEqual(db.execute("select count(*) from active").fetchone(), (0,))

    def test_external_seed_and_decode(self):
        # Simulate another computer placing a movie and a marker before discovery.
        source = ASSETS / "bay.mp4"
        item = "Movies/Incoming/Show - S01E01.mp4"
        self.fat("mcopy", "-D", "s", source, "::/" + item)
        self.put("Movies/Incoming/info.json", b'{"fixture":true}')
        listing = self.fat("mdir", "-b", "::/Movies/Incoming").stdout
        self.assertIn(b"Show - S01E01.mp4", listing)
        self.assertIn(b"info.json", listing)
        self.assertEqual(sha256(self.read(item)).digest(), sha256(source.read_bytes()).digest())
        # Pipe bytes from the image to the decoder without making a playback copy.
        with sp.Popen(["mcopy", "-i", self.image, "::/" + item, "-"],
                      stdin=sp.DEVNULL, stdout=sp.PIPE) as reader:
            try:
                result = sp.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1",
                                 "-i", "pipe:0", "-map", "0:v:0", "-map", "0:a:0",
                                 "-progress", "pipe:1", "-f", "null", "-"],
                                stdin=reader.stdout, capture_output=True, timeout=30, check=True)
            finally:
                reader.stdout.close()
            self.assertEqual(reader.wait(timeout=5), 0)
        self.assertIn(b"frame=432\n", result.stdout)
        self.assertIn(b"progress=end", result.stdout)

    def test_recovery_with_untrusted_staging(self):
        active = (ASSETS / "night.mp4").read_bytes()
        incoming = (ASSETS / "bay.mp4").read_bytes()
        original = "Movies/Incoming/bay.mp4"
        self.put(original, incoming)
        self.put("Library/active.mp4", active)
        committed = ["a1", "active.mp4", sha256(active).hexdigest()]
        snapshot = json.dumps(committed).encode()
        self.put("Recovery/committed.json", snapshot)
        expected = sha256(incoming).digest()
        # A detached drive may leave a short file, a complete but uncommitted file,
        # or equal-length bad bytes. None may silently enter the active snapshot.
        candidates = {"short.part": incoming[:65536], "complete.part": incoming,
                      "bad.part": bytes([incoming[0] ^ 1]) + incoming[1:]}
        for name, data in candidates.items():
            self.put("Staging/" + name, data)
        self.put("Recovery/new.partial", snapshot[:9])
        detached = self.image.rename(self.root / "disconnected.img")
        self.assertNotEqual(self.fat("mdir", "::/Library", check=False).returncode, 0)
        detached.rename(self.image)

        # No prior private index. Recover a single known fixture record in a fresh DB.
        with self.assertRaises(json.JSONDecodeError):
            json.loads(self.read("Recovery/new.partial"))
        with closing(sqlite3.connect(self.root / "fresh.db")) as db:
            db.execute("create table active(id text primary key, name text, digest text)")
            self.replay_fixture(db)
            self.replay_fixture(db)
            listing = self.fat("mdir", "-b", "::/Staging").stdout
            for name in candidates:
                self.assertIn(name.encode(), listing)
                chunk = self.read("Staging/" + name)
                self.assertEqual(len(chunk) == len(incoming) and sha256(chunk).digest() == expected,
                                 name == "complete.part")
            # Retry from intact source to a new stage. Preserve all uncertain outputs.
            self.put("Staging/retry.part", self.read(original))
            self.assertEqual(sha256(self.read("Staging/retry.part")).digest(), expected)
            self.assertEqual(self.read("Library/ACTIVE.MP4"), active)
            collision = self.fat("mcopy", "-D", "s", "-", "::/Library/ACTIVE.MP4",
                                 data=incoming, check=False)
            self.assertEqual(collision.returncode, 1)
            self.assertEqual(collision.stderr, b"")
            self.assertEqual(self.read("Library/active.mp4"), active)
            self.assertEqual(len(self.fat("mdir", "-b", "::/Library").stdout.splitlines()), 1)
            self.assertEqual(self.read("Recovery/committed.json"), snapshot)
            self.assertEqual(db.execute("select * from active").fetchall(), [tuple(committed)])
            self.assertEqual(db.execute("pragma integrity_check").fetchone(), ("ok",))
        self.assertEqual(self.read(original), incoming)
        self.assertEqual(self.read("Recovery/new.partial"), snapshot[:9])
        for name, data in candidates.items():
            self.assertEqual(self.read("Staging/" + name), data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
