"""Offline harness checks. No cloud API calls, emulator, APK installation or real device."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock, call
from xml.etree import ElementTree

import host
import device
from inputs import PACKAGES, extract
from report import CASES, Report, aggregate, blank

SRC = Path(__file__).parent
WORKFLOW = Path(".github/workflows/android-storage-feasibility.yml")


class Offline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.report = Report(self.work / "observations.json", True)
        self.run_guest = device.Experiments(self.report, self.work, {}, [], None)

    def test_manual_single_job_limits(self):
        yml = WORKFLOW.read_text()
        self.assertIn("on:\n  workflow_dispatch:", yml)
        self.assertNotRegex(yml, r"(?m)^  (pull_request|push|schedule|workflow_call|workflow_run):")
        self.assertEqual(yml.count("runs-on:"), 1)
        self.assertIn("runs-on: ubuntu-24.04", yml)
        self.assertIn("timeout-minutes: 30", yml)
        self.assertIn("permissions:\n  contents: read\n  actions: read", yml)
        self.assertNotIn("secrets.", yml)
        self.assertIn("inputs.allowance_confirmed", yml)
        self.assertIn("github.ref == 'refs/heads/main'", yml)
        self.assertIn("retention-days: 3", yml)
        self.assertNotIn("self-hosted\n", yml)
        self.assertEqual(yml.count("actions/upload-artifact@"), 1)
        self.assertIn("tdc-storage-report/observations.json", yml)
        for line in yml.splitlines():
            if line.strip().startswith("uses:"):
                self.assertRegex(line, r"@[a-f0-9]{40} ")
        baseline = Path(".github/workflows/android-emulator.yml").read_text()
        for line in baseline.splitlines():
            if any(k in line for k in ("sudo rm", "sudo udevadm", "sudo tee", "create avd -n",
                                        "image='system-images", "available < 9")):
                self.assertIn(line, yml)
        self.assertLess(yml.index('test "$RUNNER_ENVIRONMENT"'), yml.index("sudo "))

    def test_helper_scope(self):
        manifest = ElementTree.parse(SRC / "Manifest.xml")
        self.assertEqual(manifest.getroot().get("package"), PACKAGES["owner"])
        self.assertFalse(any(n.tag.startswith("uses-permission") for n in manifest.iter()))
        self.assertEqual(manifest.find("application").get("{http://schemas.android.com/apk/res/android}allowBackup"),
                         "false")
        self.assertEqual(len(set(PACKAGES.values())), 3)

    def test_reject_wrong_input_before_extraction(self):
        fake = self.work / "bad.zip"
        fake.write_bytes(b"fixture")
        with self.assertRaisesRegex(ValueError, "archive mismatch"):
            extract(self.work, fake)
        self.assertFalse((self.work / "base.apk").exists())

    def test_no_local_launch(self):
        with patch.dict(host.os.environ, {}, clear=True), patch.object(host.tv, "start") as start:
            with self.assertRaises(ValueError):
                host.hosted()
            start.assert_not_called()

    def test_low_memory_and_disk_refuse(self):
        with patch.object(Path, "read_text", return_value="MemAvailable: 3145727 kB"):
            with self.assertRaisesRegex(ValueError, "memory"):
                host.guard(self.work)
        with patch.object(Path, "read_text", return_value="MemAvailable: 3145728 kB"), \
                patch.object(host.shutil, "disk_usage", return_value=Mock(free=9*1024**3-1)):
            with self.assertRaisesRegex(ValueError, "disk"):
                host.guard(self.work)

    def test_readiness_resets_after_package_failure(self):
        attempts = 0

        def query(serial, *args, **kwargs):
            nonlocal attempts
            if args[0] == "get-state":
                attempts += 1
                return "device"
            if "sys.boot_completed" in args:
                return "1"
            if "path" in args:
                return "package:android"
            if "packages" in args and attempts == 3:
                raise host.sp.TimeoutExpired("pm", 5)
            if "features" in args:
                return "feature:android.software.leanback"
            return "36" if "ro.build.version.sdk" in args else "x86_64"

        with patch.object(host.tv, "matches", return_value=True), patch.object(host.time, "sleep"), \
                patch.object(host.tv, "verify_offline"), patch.object(host.tv, "device", side_effect=query):
            host.ready(self.report, [], "fake")
        self.assertEqual(attempts, 7)

    def test_unmanaged_or_unequal_apk_never_removed(self):
        run = self.run_guest
        run.managed = Mock()
        with patch.object(device, "adb") as adb:
            for name in PACKAGES:
                with self.assertRaisesRegex(ValueError, "unsafe uninstall"):
                    run.install(name, True)
            run.installed.add("owner")
            run.identity = {"hashes": {"owner": "abc"}}
            with patch.object(device, "shell", side_effect=["package:/data/app/test/base.apk", "changed"]):
                with self.assertRaisesRegex(ValueError, "bytes"):
                    run.install("owner", True)
            adb.assert_not_called()

    def test_reinstall_exact_same_package_bytes(self):
        run = self.run_guest
        run.managed = Mock()
        run.installed.add("reader")
        run.verify_install = Mock(return_value="matching")
        run.call = Mock(return_value="fresh")
        with patch.object(device, "shell", return_value=""), patch.object(device, "adb", return_value="Success") as adb:
            run.install("reader", True)
        self.assertEqual(run.verify_install.call_count, 2)
        self.assertEqual(adb.call_args_list, [call("uninstall", PACKAGES["reader"], timeout=60),
                                             call("install", str(self.work / "reader.apk"), timeout=90)])

    def test_missing_blocked_failed_and_success(self):
        checks = blank()["checks"]
        self.assertEqual(len(CASES), 5)
        self.assertEqual(set(aggregate(checks).values()), {"BLOCKED"})
        for key in checks:
            self.report.check(key, "PASS", "synthetic")
        self.assertTrue(self.report.passed())
        self.report.check("tree_select", "BLOCKED", "unsupported")
        self.assertFalse(self.report.passed())
        self.report.check("tree_restart", "FAIL", "lost")
        self.report.check("tree_restart", "PASS", "late")
        self.assertEqual(self.report.data["investigations"]["permissions"], "FAIL")
        with self.assertRaises(ValueError):
            self.report.note("raw", "content://example")
        with self.assertRaises(ValueError):
            self.report.check("execution", "SKIP", "missing")

    def test_picker_denial_is_not_authorization(self):
        for result in device.UNSUPPORTED:
            self.assertEqual(device.outcome(result, {"writable"}), "BLOCKED")
        self.assertEqual(device.outcome("error_IOException", {"writable"}), "FAIL")
        self.run_guest.response = Mock(return_value="cancelled")
        self.run_guest.start = Mock(return_value="nonce")
        with patch.object(device.time, "sleep"), patch.object(device, "key") as key:
            self.assertEqual(self.run_guest.picker("tree"), "cancelled")
            self.assertNotIn("handler_tree", self.report.data["evidence"])
            key.assert_not_called()

    def test_only_focused_known_picker_controls(self):
        picker = "com.android.documentsui"
        node = ElementTree.fromstring(f'<node package="{picker}" enabled="true" focused="true" text="Seed.mp4"/>')
        self.assertTrue(device.button(node, picker, False))
        self.assertFalse(device.button(node, picker, True))
        node.set("focused", "false")
        self.assertFalse(device.button(node, picker, False))

    def test_volume_swap_refused(self):
        with patch.object(device, "volume", return_value=(("disk:1,0", "public:1,1", "1234-AAAA"), "mounted")):
            with self.assertRaisesRegex(ValueError, "volume changed"):
                device.wait_card(("disk:1,0", "public:1,1", "1234-BBBB"))

    def test_three_eject_order_and_replays(self):
        run = self.run_guest
        run.card = ("disk:1,0", "public:1,1", "1234-ABCD")
        run.managed = run.stop = Mock()
        run.call = Mock(side_effect=["initialized"] + ["holding", "lost_writer", "active_only", "active_only"] * 3)
        with patch.object(device, "wait_card"), patch.object(device, "adb") as adb, \
                patch.object(device, "volume", side_effect=[(run.card, s) for s in ("mounted", "unmounted")] * 3):
            run.interrupts()
        self.assertEqual([x.args[2] for x in adb.call_args_list], ["unmount", "mount"] * 3)
        for stage in device.STAGES:
            self.assertEqual(run.call.call_args_list.count(call("recover_" + stage)), 2)
        self.assertEqual(self.report.data["investigations"]["staging"], "PASS")

    def test_no_card_witness_blocks_readback(self):
        (self.work / "night.mp4").write_bytes(b"synthetic")
        with patch.object(device.sp, "check_output", return_value=b"wrong"):
            device.readback(self.report, self.work)
        for key in ("seed_survived", "owned_survived"):
            self.assertEqual(self.report.data["checks"][key], ["BLOCKED", "no_guest_witness"])

    def test_stub_does_not_skip_independent_controls(self):
        run = self.run_guest
        run.managed = run.ready = run.stop = run.install = Mock()
        run.picker = Mock(return_value="cancelled")
        run.interrupts = Mock()
        run.playback = Mock()
        values = {"scan": "denied", "create": "created", "control": "denied", "offer": "unsupported",
                  "return_refs": "denied", "marker": "marked"}
        run.call = Mock(side_effect=lambda action, *args: values[action])
        with patch.object(device, "wait_card"), patch.object(device.time, "sleep"), \
                patch.object(device, "adb"), patch.object(device, "shell", side_effect=["old", "new"]), \
                patch.object(device.tv, "verify_offline"):
            run.run()
        run.playback.assert_not_called()
        run.interrupts.assert_called_once()
        for key in ("seed_consent", "tree_cancel", "tree_select", "reader_grant_reset", "owned_reauthorized"):
            self.assertEqual(self.report.data["checks"][key][0], "BLOCKED")
        self.assertEqual(self.report.data["checks"]["owned_pair"][0], "PASS")
        self.assertFalse(self.report.passed())

    def test_broken_replay_fails_and_stops_before_next_stage(self):
        run = self.run_guest
        run.card = ("disk:1,0", "public:1,1", "1234-ABCD")
        run.managed = run.stop = Mock()
        run.call = Mock(side_effect=["initialized", "holding", "lost_writer", "error_IOException"])
        with patch.object(device, "wait_card"), patch.object(device, "adb"), \
                patch.object(device, "volume", side_effect=[(run.card, "mounted"), (run.card, "unmounted")]):
            with self.assertRaisesRegex(ValueError, "unsafe recovery"):
                run.interrupts()
        self.assertEqual(self.report.data["investigations"]["staging"], "FAIL")
        self.assertEqual(self.report.data["checks"]["eject_metadata"][0], "BLOCKED")

    def test_teardown_only_owned_handles_with_timeout(self):
        adb, emu = Mock(), Mock()
        adb.poll.return_value = emu.poll.return_value = None
        emu.wait.side_effect = [host.sp.TimeoutExpired("emu", 20), 0]
        with patch.object(host.tv, "STATE", self.work), patch.object(host.tv, "matches", return_value=False), \
                patch.object(host.tv, "device") as command, patch.object(host, "clean", return_value=True):
            host.teardown([adb, emu])
        command.assert_not_called()
        emu.kill.assert_called_once()
        adb.terminate.assert_called_once()

    def test_diagnostics_limit_and_filter(self):
        (self.work / "adb.log").write_text("fatal\n" * 800 + "private-placeholder\n")
        with patch.object(host.tv, "STATE", self.work):
            host.diagnostics(self.report)
        self.assertEqual(self.report.data["evidence"]["adb_fatal"], 399)
        self.assertNotIn("placeholder", self.report.path.read_text())

    def test_cleanup_rejects_leaked_process_and_listener(self):
        with patch.object(host.tv, "listening", side_effect=lambda p: p == 5037):
            self.assertFalse(host.clean())
        with patch.object(host.tv, "listening", return_value=False), patch.object(host.tv, "owned", return_value=False), \
                patch.object(host.tv, "output", return_value="qemu-system-x86\n"):
            self.assertFalse(host.clean())


if __name__ == "__main__":
    unittest.main(verbosity=2)
