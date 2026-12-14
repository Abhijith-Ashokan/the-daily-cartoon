"""Reject a development APK or a TV package missing the bundled fixtures."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

apk = Path(sys.argv[1])
fixtures = Path(__file__).resolve().parents[1] / "tv-app/assets/generated"
badging = subprocess.check_output(["aapt2", "dump", "badging", apk], text=True)
for marker in ("name='local.household.tvprobe'", "versionName='0.0.1'",
               "leanback-launchable-activity:", "native-code: 'x86_64'"):
    if marker not in badging:
        sys.exit(f"Unexpected APK, missing {marker}")
if "application-debuggable" in badging:
    sys.exit("Expected a non-debuggable release variant")
with ZipFile(apk) as package:
    if not package.read("assets/index.android.bundle"):
        sys.exit("Empty JavaScript bundle")
    for extension in (".mp4", ".jpg"):
        files = [entry for entry in package.infolist()
                 if entry.filename.endswith(extension) and entry.file_size]
        if len(files) != 2:
            sys.exit(f"Expected two embedded {extension} assets")
        if "--embedded-only" not in sys.argv:
            actual = {sha256(package.read(entry)).digest() for entry in files}
            expected = {sha256((fixtures / (name + extension)).read_bytes()).digest()
                        for name in ("bay", "night")}
            if actual != expected:
                sys.exit(f"Embedded {extension} files differ from synthetic fixtures")
print("PASS standalone x86_64 Leanback APK, embedded JS, two clips and two images")
