"""Phase A only. Disposable host experiments, no app code or real library inputs."""
from contextlib import closing
import errno
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4
from xml.etree import ElementTree

CLIP = Path("tv-app/assets/generated/bay.mp4")


class ProbeScopeTests(unittest.TestCase):
    """Keep the two fixture packages independent and their access minimal."""

    def test_probe_permissions(self):
        android = "{http://schemas.android.com/apk/res/android}"
        owner = ElementTree.parse(Path(__file__).with_name("AndroidManifest.xml")).getroot()
        observer = ElementTree.parse(Path(__file__).with_name("ObserverManifest.xml")).getroot()
        self.assertNotEqual(owner.get("package"), observer.get("package"))
        for manifest, allowed in ((owner, {"android.permission.INTERNET"}), (observer, set())):
            self.assertIsNone(manifest.get(android + "sharedUserId"))
            permissions = {entry.get(android + "name") for entry in manifest
                           if entry.tag.startswith("uses-permission")}
            self.assertEqual(permissions, allowed)
            self.assertEqual(manifest.find("application").get(android + "allowBackup"), "false")
        self.assertEqual(observer.findall("application/provider"), [])
        provider, = owner.findall("application/provider")
        self.assertEqual(provider.get(android + "exported"), "false")
        self.assertEqual(provider.get(android + "grantUriPermissions"), "true")


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(65536):
            sha.update(chunk)
    return sha.hexdigest()


class FixtureTests(unittest.TestCase):
    def setUp(self):
        Path(".local").mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=".local")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.drive = self.root / "volume"
        self.drive.mkdir()

    def test_index_snapshot(self):
        # Model independent logical identities, not 500 distinct decoded videos.
        rows = [(str(uuid4()), f"Show {s}/S01E{e:02}.mp4")
                for s in range(10) for e in range(1, 51)]
        for _, name in rows:
            path = self.drive / name
            path.parent.mkdir(exist_ok=True)
            with path.open("xb") as file:
                file.write(name.encode())
        schema = "create table sample(id text primary key, name text unique, sha text unique)"
        with closing(sqlite3.connect(self.root / "private.db")) as db:
            db.execute(schema)
            db.executemany("insert into sample values(?,?,?)",
                           ((key, name, digest(self.drive / name)) for key, name in rows))
            db.commit()
            self.assertEqual(len(list(self.drive.rglob("*.mp4"))), 500)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("insert into sample values(?,?,?)",
                           (str(uuid4()), "duplicate", digest(self.drive / rows[0][1])))
            db.rollback()
            renamed = "Other.mp4"
            key, old = rows[0]
            (self.drive / old).rename(self.drive / renamed)
            db.execute("update sample set name=? where id=?", (renamed, key))
            db.commit()
            snapshot = db.execute("select * from sample order by id").fetchall()
            (self.drive / "v1.json").write_text(json.dumps(snapshot))
            (self.drive / "v2.partial").write_bytes(b"[[")
        moved = self.root / "another-mount"
        self.drive.rename(moved)
        with closing(sqlite3.connect(self.root / "fresh.db")) as db:
            db.execute(schema)
            with self.assertRaises(json.JSONDecodeError):
                json.loads((moved / "v2.partial").read_bytes())
            with db:
                db.executemany("insert into sample values(?,?,?)",
                               json.loads((moved / "v1.json").read_bytes()))
            self.assertEqual(snapshot, db.execute("select * from sample order by id").fetchall())
            self.assertEqual(len(snapshot), 500)
            self.assertTrue(all(digest(moved / name) == sha for _, name, sha in snapshot))
            self.assertIn((key, renamed, digest(moved / renamed)), snapshot)

    def test_non_destructive_copy(self):
        original = self.drive / "Incoming.mp4"
        shutil.copyfile(CLIP, original)
        stage = self.drive / "job.partial"
        target = self.drive / "S01E01.mp4"
        target.write_bytes(b"existing")
        with original.open("rb") as src, stage.open("xb") as out:
            shutil.copyfileobj(src, out, length=65536)
        self.assertEqual(digest(stage), digest(original))
        with self.assertRaises(FileExistsError):
            with target.open("xb"):
                self.fail("overwrote a collision")
        self.assertEqual(target.read_bytes(), b"existing")
        self.assertEqual(digest(original), digest(CLIP))

    def test_interruption(self):
        for fault in (errno.ENOSPC, errno.EIO, errno.EACCES):
            part = self.drive / f"{fault}.partial"
            journal = self.root / f"{fault}.json"
            journal.write_text(json.dumps([part.name, digest(CLIP)]))
            with self.assertRaises(OSError), CLIP.open("rb") as src, part.open("xb") as out:
                out.write(src.read(65536))
                raise OSError(fault, "injected after first chunk")
            name, expected = json.loads(journal.read_text())
            self.assertNotEqual(digest(self.drive / name), expected)
        self.assertEqual(list(self.drive.glob("*.mp4")), [])

    def test_process_exit_before_commit(self):
        # Exit only the disposable writer, after a durable intent but before commit.
        writer = """
import os
import sqlite3
db = sqlite3.connect("jobs.db")
db.execute("create table job (state text)")
db.execute("insert into job values ('staging')")
db.commit()
with open("volume/job.partial", "xb") as out:
    out.write(b"synthetic prefix")
    out.flush()
    os.fsync(out.fileno())
db.execute("update job set state='ready'")
os._exit(23)
"""
        result = subprocess.run([sys.executable, "-I", "-c", writer], cwd=self.root, timeout=10)
        self.assertEqual(result.returncode, 23)
        with closing(sqlite3.connect(self.root / "jobs.db")) as db:
            self.assertEqual(db.execute("pragma integrity_check").fetchone(), ("ok",))
            self.assertEqual(db.execute("select state from job").fetchall(), [("staging",)])
        self.assertEqual((self.drive / "job.partial").read_bytes(), b"synthetic prefix")
        self.assertEqual(list(self.drive.glob("*.mp4")), [])

    def test_unavailable_and_wrong_volume(self):
        marker = self.drive / "marker"
        identity = str(uuid4())
        marker.write_text(identity)
        saved = self.root / "detached"
        self.drive.rename(saved)
        with self.assertRaises(FileNotFoundError):
            marker.read_text()
        self.drive.mkdir()
        marker.write_text(str(uuid4()))
        self.assertNotEqual(marker.read_text(), identity)
        self.drive.rename(self.root / "other")
        saved.rename(self.drive)
        self.assertEqual(marker.read_text(), identity)

    def test_corruption(self):
        clip = self.drive / "bad.mp4"
        clip.write_bytes(b"invalid")
        result = subprocess.run(["ffprobe", "-v", "quiet", clip], check=False)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
