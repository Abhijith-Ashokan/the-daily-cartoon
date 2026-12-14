"""Exercise APK verifier architecture gates using disposable synthetic ZIP files.

These are deliberately not installable APKs. The aapt2 response is mocked;
real APK signature, build and runtime checks remain separate.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

VERIFIER = Path(__file__).with_name("verify_apk.py").resolve()


class VerifyAbiTests(unittest.TestCase):
    def run_verifier(self, requested, libs, reported, expected_ok, debuggable=False):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            apk = root / "synthetic.apk"
            with ZipFile(apk, "w") as archive:
                archive.writestr("assets/index.android.bundle", b"fixture")
                for name in ("bay", "night"):
                    for ext in (".mp4", ".jpg"):
                        archive.writestr("assets/" + name + ext, b"fixture")
                for index, (abi, machine) in enumerate(libs):
                    header = bytearray(20)
                    header[:6] = b"\x7fELF\x02\x01"
                    header[18:20] = machine.to_bytes(2, "little")
                    archive.writestr(f"lib/{abi}/libfixture{index}.so", header)
            aapt = root / "aapt2"
            aapt.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$MOCK_BADGING\"\n"
            )
            aapt.chmod(0o700)
            env = dict(os.environ)
            env["PATH"] = str(root) + os.pathsep + env["PATH"]
            env["MOCK_BADGING"] = (
                "package: name='local.household.tvprobe' versionName='0.0.1'\n"
                "leanback-launchable-activity: fixture\n"
                f"native-code: '{reported}'\n"
                + ("application-debuggable\n" if debuggable else "")
            )
            command = [sys.executable, str(VERIFIER), str(apk), "--embedded-only"]
            if requested is not None:
                command += ["--abi", requested]
            result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode == 0, expected_ok, result.stdout + result.stderr)

    def test_default_x86_64(self):
        self.run_verifier(None, [("x86_64", 62)], "x86_64", True)

    def test_arm64(self):
        self.run_verifier("arm64-v8a", [("arm64-v8a", 183)], "arm64-v8a", True)

    def test_arm64_is_not_default(self):
        self.run_verifier(None, [("arm64-v8a", 183)], "arm64-v8a", False)

    def test_mixed_abis(self):
        self.run_verifier("arm64-v8a", [("arm64-v8a", 183), ("x86_64", 62)], "arm64-v8a", False)

    def test_wrong_elf_machine(self):
        self.run_verifier("arm64-v8a", [("arm64-v8a", 62)], "arm64-v8a", False)

    def test_missing_libraries(self):
        self.run_verifier("arm64-v8a", [], "arm64-v8a", False)

    def test_debuggable_is_rejected(self):
        self.run_verifier(None, [("x86_64", 62)], "x86_64", False, debuggable=True)


if __name__ == "__main__":
    unittest.main()
