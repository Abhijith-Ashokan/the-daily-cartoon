"""Reject a development APK or a TV package missing the bundled fixtures."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("apk", type=Path)
parser.add_argument("--abi", choices=("x86_64", "arm64-v8a"), default="x86_64")
parser.add_argument("--embedded-only", action="store_true")
args = parser.parse_args()
apk = args.apk
fixtures = Path(__file__).resolve().parents[1] / "tv-app/assets/generated"
badging = subprocess.check_output(["aapt2", "dump", "badging", apk], text=True)
for marker in ("name='local.household.tvprobe'", "versionName='0.0.1'",
               "leanback-launchable-activity:", f"native-code: '{args.abi}'"):
    if marker not in badging:
        sys.exit(f"Unexpected APK, missing {marker}")
if "application-debuggable" in badging:
    sys.exit("Expected a non-debuggable release variant")
with ZipFile(apk) as package:
    # Reject mixed-ABI packages, and check the actual ELF machine of packaged libraries.
    libraries = [entry for entry in package.infolist()
                 if entry.filename.startswith("lib/") and entry.filename.endswith(".so")]
    actual_abis = {entry.filename.split("/")[1] for entry in libraries}
    if actual_abis != {args.abi}:
        sys.exit(f"Expected only {args.abi} native libraries, found {actual_abis}")
    machine = {"x86_64": 62, "arm64-v8a": 183}[args.abi]
    for entry in libraries:
        with package.open(entry) as library:
            header = library.read(20)
        if (len(header) != 20 or header[:6] != b"\x7fELF\x02\x01"
                or int.from_bytes(header[18:20], "little") != machine):
            sys.exit(f"Unexpected ELF architecture: {entry.filename}")
    if not package.read("assets/index.android.bundle"):
        sys.exit("Empty JavaScript bundle")
    for extension in (".mp4", ".jpg"):
        files = [entry for entry in package.infolist()
                 if entry.filename.endswith(extension) and entry.file_size]
        if len(files) != 2:
            sys.exit(f"Expected two embedded {extension} assets")
        if not args.embedded_only:
            actual = {sha256(package.read(entry)).digest() for entry in files}
            expected = {sha256((fixtures / (name + extension)).read_bytes()).digest()
                        for name in ("bay", "night")}
            if actual != expected:
                sys.exit(f"Embedded {extension} files differ from synthetic fixtures")
print(f"PASS standalone {args.abi} Leanback APK, embedded JS, two clips and two images")
