"""Allowlist one accepted build, including exact resource names for that APK."""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess as sp
import sys
import zipfile

BASE = "56a17daef61a42a5478d3723dd509d58f014a22a"
ARCHIVE = "e9747ab0cd036a10ea870adca17fecd926d783f32d0455ee6f4e4a9945bf5f96"
APK = "c2d1a9442ed1e884cf3393e260a942b07f12ae9120a8e57021e0be50e0ee94a4"
PACKAGES = {"owner": "local.tdc.storage.owner", "reader": "local.tdc.storage.reader",
            "video": "local.tdc.storage.video", "player": "local.household.tvprobe"}
VIDEO_PERMISSIONS = {"android.permission.READ_MEDIA_VIDEO",
                     "android.permission.READ_MEDIA_VISUAL_USER_SELECTED"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def extract(work, archive):
    require(digest(archive) == ARCHIVE, "archive mismatch")
    with zipfile.ZipFile(archive) as source:
        name = "the-daily-cartoon-x86_64.apk"
        info = source.read("BUILD_INFO.txt").decode().splitlines()
        require(f"Commit: {BASE}" in info and "ABI: x86_64" in info, "wrong source")
        require([APK, name] in [line.split() for line in source.read("SHA256SUMS").decode().splitlines()],
                "checksum record mismatch")
        base = work / "base.apk"
        base.write_bytes(source.read(name))
    require(digest(base) == APK, "wrong base APK")
    with zipfile.ZipFile(base) as package:
        for resource, clip in (("wX", "bay"), ("oI", "night")):
            (work / f"{clip}.mp4").write_bytes(package.read(f"res/{resource}.mp4"))


def identities(work):
    certificates = set()
    hashes = {}
    for key, package in PACKAGES.items():
        path = work / (key + ".apk")
        cert = sp.check_output(["apksigner", "verify", "--print-certs", path], text=True)
        matches = re.findall(r"^(?:V3\.0 Signer:|Signer #1) certificate SHA-256 digest: ([0-9a-f]{64})$", cert, re.M)
        require(len(matches) == 1, "expected one signer")
        certificates.add(matches[0])
        manifest = sp.check_output(["aapt2", "dump", "badging", path], text=True)
        require(f"package: name='{package}'" in manifest, "package mismatch")
        if key == "video":
            lines = [line for line in manifest.splitlines() if line.startswith("uses-permission")]
            require(len(lines) == 2 and {line.split("'")[1] for line in lines} == VIDEO_PERMISSIONS,
                    "unexpected video permission")
        elif key != "player":
            require("uses-permission" not in manifest, "unexpected helper permission")
        hashes[key] = digest(path)
    require(len(certificates) == 1 and len(set(hashes.values())) == len(PACKAGES), "identity mismatch")
    require(digest(work / "base.apk") == APK, "base changed")
    return dict(base=BASE, archive=ARCHIVE, apk=APK, packages=PACKAGES,
                hashes=hashes, signer=certificates.pop(), clips={k: digest(work / (k + ".mp4"))
                                                               for k in ("bay", "night")})


if __name__ == "__main__":
    work = Path(sys.argv[1])
    if len(sys.argv) == 3:
        extract(work, Path(sys.argv[2]))
    else:
        (work / "identity.json").write_text(json.dumps(identities(work)))
