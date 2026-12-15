"""Offline harness checks. No cloud API calls, emulator, APK installation or real device."""
from pathlib import Path
import tempfile
import subprocess
import instrument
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

    def test_auto_selection_never_authorizes(self):
        run = self.run_guest
        run.start = Mock(return_value="nonce")
        for value in ("temporary", "persisted", "writable", "read_only", "restored"):
            with self.subTest(value=value), patch.object(device.time, "sleep"), patch.object(device, "key") as key:
                run.response = Mock(return_value=value)
                result = run.picker("open")
                self.assertEqual(result, "unexpected_auto_selection")
                self.assertEqual(device.outcome(result, {"temporary", "persisted"}), "FAIL")
                key.assert_not_called()
        self.assertNotIn("temporary", device.UNSUPPORTED)
        self.assertEqual(device.outcome("temporary", {"persisted"}), "BLOCKED")

    def test_picker_completion_during_focus_check(self):
        run = self.run_guest
        run.start = Mock(return_value="nonce")
        picker = "com.android.documentsui"
        for cancel, result, expected in ((True, "cancelled", "unsolicited_cancel"),
                                         (False, "temporary", "unexpected_auto_selection")):
            run.response = Mock(side_effect=[None, result])
            with patch.object(device.time, "sleep"), patch.object(device, "key") as key, \
                    patch.object(device, "focus", return_value=picker), patch.object(device, "hierarchy"):
                self.assertEqual(run.picker("tree" if cancel else "open", cancel), expected)
                key.assert_not_called()
        self.assertEqual(self.report.data["evidence"]["input_tree_cancel"], "none")
        self.assertEqual(device.outcome("unsolicited_cancel", {"back_cancelled"}), "BLOCKED")

    def test_picker_requires_focused_select_or_explicit_back(self):
        run = self.run_guest
        run.start = Mock(return_value="nonce")
        picker = "com.android.documentsui"
        root = ElementTree.fromstring(f'<node package="{picker}" enabled="true" focused="true" text="Seed.mp4"/>')
        for cancel, result, expected, button in ((True, "cancelled", "back_cancelled", "BACK"),
                                                 (False, "temporary", "temporary", "DPAD_CENTER")):
            run.response = Mock(side_effect=[None, None, result])
            with patch.object(device.time, "sleep"), patch.object(device, "key") as key, \
                    patch.object(device, "focus", return_value=picker), patch.object(device, "hierarchy", return_value=root):
                self.assertEqual(run.picker("tree" if cancel else "open", cancel), expected)
                key.assert_called_once_with(picker, button)
                self.assertEqual(self.report.data["evidence"]["input_tree_cancel" if cancel else "input_open"], button)

    def test_player_js_digest_permission_and_redaction(self):
        subprocess.run(["node", SRC / "test_evidence.mjs"], check=True, timeout=15)

    def test_evidence_instrumentation_is_isolated(self):
        instrument.generate(self.work)
        player = (self.work / "Player.tsx").read_text()
        self.assertIn("useVideoPlayer(source,", player)
        self.assertIn("const source = item.video", player)
        self.assertIn("requireOptionalNativeModule('ExponentFileSystem')", player)
        self.assertIn("delta === 5", player)
        self.assertIn("from './Player'", (self.work / "App.tsx").read_text())
        self.assertIn("from './App'", (self.work / "entry.js").read_text())
        self.assertNotIn("permissionProbe", Path("tv-app/src/Player.tsx").read_text())

    def test_player_digest_nonce_and_process_binding(self):
        uri_hash = "e" * 64
        line = "TDCPlayer current " + uri_hash + " android_denied"
        self.assertEqual(device.player_events(line, "other", uri_hash), [])
        with self.assertRaisesRegex(ValueError, "source mismatch"):
            device.player_events(line, "current", "d" * 64)
        with patch.object(device, "shell", return_value="32"), patch.object(device, "adb") as adb:
            with self.assertRaisesRegex(ValueError, "process changed"):
                self.run_guest.player_trace("31", "current", uri_hash, "negative")
            adb.assert_not_called()
            adb.return_value = line
            self.assertEqual(self.run_guest.player_trace("32", "current", uri_hash, "negative"), ["android_denied"])
            self.assertIn("--pid=32", adb.call_args.args)

    def test_generic_failure_cannot_prove_revocation(self):
        for evidence in ([], ["source"], ["source", "inconclusive"], ["android_denied"]):
            self.assertEqual(device.playback_verdict(evidence, True, "abc", True)[0], "BLOCKED")
        negative = ["source", "android_denied"]
        self.assertEqual(device.playback_verdict(negative, True, "abc", False)[0], "BLOCKED")
        self.assertEqual(device.playback_verdict(negative, True, "abc", True)[0], "PASS")
        self.assertEqual(device.playback_verdict(negative + ["opened abc"], True, "abc", True)[0], "FAIL")

    def test_seek_focus_and_paused_position_evidence(self):
        root = ElementTree.fromstring('<node enabled="true" focused="true" content-desc="+5 s" package="test"/>')
        self.assertTrue(device.focused_seek(root, "test"))
        self.assertFalse(device.focused_seek(root, "other"))
        root.set("focused", "false")
        self.assertFalse(device.focused_seek(root, "test"))
        good = ["source", "opened abc", "before 3000 paused", "after 8000 paused"]
        verdict = lambda events: device.playback_verdict(events, False, "abc", True)[0]
        self.assertEqual(verdict(good), "PASS")
        self.assertEqual(verdict(good[:2]), "BLOCKED")
        self.assertEqual(verdict(good[:-1] + ["after 8000 moving"]), "BLOCKED")
        self.assertEqual(verdict(good[:-1] + ["after 3200 paused"]), "FAIL")
        self.assertEqual(verdict(["source", "opened other"] + good[2:]), "FAIL")
        self.assertEqual(verdict(["source"] + good[2:]), "BLOCKED")

    def test_writer_presence_without_failed_io_is_inconclusive(self):
        run = self.run_guest
        for pid, io, status in ((42, "no_descriptor", "BLOCKED"), (42, "write_synced", "BLOCKED"),
                                (42, "short_write", "BLOCKED"), (43, "write_failed", "BLOCKED"),
                                (42, "write_failed", "PASS"), (42, "sync_failed", "PASS")):
            run.call = Mock(return_value=io)
            run.writer_pid = pid
            with patch.object(device, "shell", return_value="PID NAME\n1 init\n42 " + PACKAGES["owner"]):
                self.assertEqual(run.writer_outcome("media", 42)[0], status)
                run.call.assert_called_once_with("detached", "owner", "detached_media")
                self.assertEqual(self.report.data["evidence"]["media_writer_io"], io)
                self.assertEqual(self.report.data["evidence"]["media_writer_after"], pid)

    def test_missing_process_table_or_pid_reuse_cannot_prove_death(self):
        with patch.object(device, "shell", return_value="PID NAME"):
            with self.assertRaisesRegex(ValueError, "incomplete process list"):
                self.run_guest.writer_outcome("metadata", 42)
        with patch.object(device, "shell", return_value="PID NAME\n1 init\n42 different"):
            self.assertEqual(self.run_guest.writer_outcome("metadata", 42)[0], "BLOCKED")
        with patch.object(device, "shell", side_effect=["PID NAME\n1 init", "present"]):
            self.assertEqual(self.run_guest.writer_outcome("metadata", 42)[0], "BLOCKED")

    def test_playback_driver_requires_all_controls_before_denial_pass(self):
        run = self.run_guest
        selected = "a" * 64
        (self.work / "bay.mp4").write_bytes(b"fixture")
        expected = device.md5(b"fixture", usedforsecurity=False).hexdigest()
        frame = bytearray(160 * 70 * 3)
        frame[3 * (10 * 160 + 32)] = 200
        offset = 3 * (68 * 160 + 20)
        frame[offset:offset+3] = bytes([245, 220, 48])
        ui = ElementTree.fromstring(f'<node package="{device.tv.APP}" focused="true" enabled="true" '
                                    'content-desc="+5 s" text="Playback failed"/>')
        for opened, denied, survival, target, direct, revoked in (
            ("opened " + expected, "android_denied", "intact", selected, "PASS", "PASS"),
            ("opened " + expected, "inconclusive", "intact", selected, "PASS", "BLOCKED"),
            ("opened " + expected, "android_denied", "unavailable", selected, "PASS", "BLOCKED"),
            ("opened " + expected, "android_denied", "intact", "b" * 64, "PASS", "FAIL"),
            ("inconclusive", "android_denied", "intact", selected, "BLOCKED", "BLOCKED"),
        ):
            run.report = Report(self.report.path, True)
            run.stop = Mock()

            def command(action):
                run.observed_uri = target if action == "play_denied" else selected
                run.token = action
                return survival if action == "survival" else "started"

            run.call = Mock(side_effect=command)
            run.player_trace = Mock(side_effect=[["source", opened, "before 3000 paused", "after 8000 paused"],
                                                 ["source", denied]])
            with self.subTest(opened=opened, denied=denied, survival=survival, target=target), \
                    patch.object(device, "shell", side_effect=["42", "43"]), patch.object(device.time, "sleep"), \
                    patch.object(device, "key"), patch.object(device, "hierarchy", return_value=ui), \
                    patch.object(device, "focus", return_value=device.tv.APP), patch.object(device.sp, "check_output"), \
                    patch.object(device, "video_pixels", return_value=frame), \
                    patch.object(device, "changes", side_effect=[0, 1000, 1000, 1000]):
                run.playback(selected)
                self.assertEqual(run.report.data["checks"]["direct_playback"][0], direct)
                self.assertEqual(run.report.data["checks"]["revoked_playback"][0], revoked)
                if direct != "PASS":
                    run.call.assert_called_once_with("play")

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
        run.writer_pid = 203
        run.call = Mock(side_effect=["initialized"] + ["holding", "active_only", "active_only"] * 3)
        with patch.object(device, "wait_card"), patch.object(device, "adb") as adb, \
                patch.object(device, "shell", side_effect=["203", "present", "PID NAME\n1 init", "absent"] * 3), \
                patch.object(device, "volume", side_effect=[(run.card, s) for s in ("mounted", "unmounted")] * 3):
            run.interrupts()
        self.assertEqual([x.args[2] for x in adb.call_args_list], ["unmount", "mount"] * 3)
        for stage in device.STAGES:
            for attempt in ("first", "second"):
                action = "recover_" + stage
                run.call.assert_any_call(action, "owner", action + "_" + attempt)
            self.assertEqual(self.report.data["evidence"][stage + "_writer_before"], 203)
            self.assertEqual(self.report.data["evidence"][stage + "_writer_after"], 0)
            self.assertEqual(self.report.data["checks"]["eject_" + stage], ["PASS", "writer_exited"])
        self.assertEqual(self.report.data["investigations"]["staging"], "PASS")

    def test_no_card_witness_blocks_readback(self):
        (self.work / "night.mp4").write_bytes(b"synthetic")
        (self.work / "bay.mp4").write_bytes(b"synthetic")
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
        run.writer_pid = 203
        run.call = Mock(side_effect=["initialized", "holding", "write_failed", "error_IOException"])
        with patch.object(device, "wait_card"), patch.object(device, "adb"), \
                patch.object(device, "shell", side_effect=["203", "present", "PID NAME\n1 init\n203 " + PACKAGES["owner"]]), \
                patch.object(device, "volume", side_effect=[(run.card, "mounted"), (run.card, "unmounted")]):
            with self.assertRaisesRegex(ValueError, "unsafe recovery"):
                run.interrupts()
        self.assertEqual(self.report.data["investigations"]["staging"], "FAIL")
        self.assertEqual(self.report.data["checks"]["eject_metadata"][0], "BLOCKED")

    def test_launch_timeout_retains_writer_phase_without_accepting_hold(self):
        token = "1" * 16
        logs = "\n".join([token + " diag phase stage_sync", token + " diag started_pid 303",
                          token + " diag phase private_placeholder", token + " diag unknown arbitrary",
                          token + " diag exception IOException", "other diag phase holding",
                          token + " pid 303", token + " holding"])
        with patch.object(device.secrets, "token_hex", return_value=token), \
                patch.object(device, "adb", side_effect=["Status: timeout", logs]):
            with self.assertRaises(ValueError):
                self.run_guest.call("hold_media")
        evidence = self.report.data["evidence"]
        self.assertEqual(evidence["phase_hold_media"], "stage_sync")
        self.assertEqual(evidence["started_pid_hold_media"], 303)
        self.assertEqual(evidence["launch_hold_media"], "timeout")
        self.assertEqual(evidence["partial_hold_media"], "holding")
        self.assertNotIn("result_hold_media", evidence)
        for text in ("private_placeholder", "arbitrary", token):
            self.assertNotIn(text, self.report.path.read_text())

    def test_writer_no_result_and_inconsistent_descriptor(self):
        token = "2" * 16
        partial = token + " diag phase intent_create"
        with patch.object(device.secrets, "token_hex", return_value=token), patch.object(device.time, "sleep"), \
                patch.object(device, "adb", side_effect=["Status: ok"] + [partial] * 30):
            with self.assertRaises(TimeoutError):
                self.run_guest.call("hold_media")
        evidence = self.report.data["evidence"]
        self.assertEqual(evidence["failure_hold_media"], "no_result_TimeoutError")
        self.assertEqual(evidence["phase_hold_media"], "intent_create")
        for stage, size in (("metadata", 8), ("finalize", 9)):
            logs = "\n".join(token + " " + s for s in ("diag phase holding", "diag started_pid 22",
                             "diag synced_bytes " + str(size), "pid 22", "holding"))
            with patch.object(device.secrets, "token_hex", return_value=token), \
                    patch.object(device, "adb", side_effect=["Status: ok", logs]):
                if size == 8:
                    with self.assertRaises(ValueError):
                        self.run_guest.call("hold_" + stage)
                else:
                    self.assertEqual(self.run_guest.call("hold_" + stage), "holding")

    def test_persisted_grant_uri_volume_query_and_open_are_independent(self):
        token = "3" * 16
        original = "a" * 64
        self.report.note("uri_sha256_item_offer", original)
        base = dict(reference="content", grant_count="1", grant_match="true", grant_read="true",
                    grant_write="false", volume="mounted", volume_match="true", registered="true",
                    row="visible", read="exact")
        cases = [
            (dict(grant_match="false", grant_count="0"), "no_matching_grant"),
            (dict(grant_match="query_error"), "grant_query_error"),
            (dict(grant_read="false"), "no_read_grant"),
            (dict(reference="missing_or_invalid"), "missing_reference"),
            (dict(volume="unavailable"), "volume_unavailable"),
            (dict(volume_match="false"), "volume_mismatch"),
            (dict(registered="false"), "volume_unregistered"),
            (dict(row="empty", read="not_found"), "read_not_found"),
            (dict(row="security", read="security"), "read_security"),
            (dict(read="mismatch"), "read_mismatch"),
            ({}, "reference_changed"),
        ]
        for number, (overrides, reason) in enumerate(cases):
            with self.subTest(reason=reason):
                fields = {**base, **overrides}
                label = "item_sample_" + str(number)
                uri = "b" * 64 if reason == "reference_changed" else original
                lines = [token + " uri " + uri, token + " persisted"]
                lines.extend(token + " diag " + k + " " + v for k, v in fields.items())
                self.report.note("last_action", label)
                with patch.object(device, "adb", return_value="\n".join(lines)):
                    self.run_guest.response(token)
                evidence = self.report.data["evidence"]
                self.assertEqual(device.permission_issue(evidence, label), reason)
                self.assertEqual(evidence["row_" + label], fields["row"])
                self.assertEqual(evidence["read_" + label], fields["read"])

    def test_late_recovery_never_promotes_failed_reboot_or_revoke(self):
        run = self.run_guest
        self.report.note("uri_sha256_item_offer", "a" * 64)

        def reply(action, name, label):
            if action == "check_owner":
                return "owner_exact"
            if action == "revoked":
                return "denied"
            self.report.note("uri_sha256_" + label, "a" * 64)
            for field, value in (("volume", "mounted"), ("read", "exact"), ("grant_read", "true"),
                                 ("grant_match", "true" if label == "item_restart" else "false")):
                self.report.note(field + "_" + label, value)
            return "persisted"

        run.call = Mock(side_effect=reply)
        run.grants("restart", True, False, False)
        with patch.object(device.time, "sleep"):
            run.grants("reboot", True, False, False)
        run.call.assert_any_call("check_owner", "owner", "owner_reboot")
        run.call.assert_any_call("check_item", "reader", "reader_reboot_late")
        run.stop = Mock()
        run.call.side_effect = lambda *a: "revoked" if a == ("revoke",) else reply(*a)
        run.revoke(False)
        checks = self.report.data["checks"]
        self.assertEqual(checks["item_restart"][0], "PASS")
        for key in ("item_reboot", "item_revoke"):
            self.assertEqual(checks[key], ["FAIL", "no_matching_grant"])

    def test_permission_error_does_not_skip_other_permissions(self):
        run = self.run_guest
        run.resume_safe = Mock()
        run.observe = Mock(side_effect=[subprocess.TimeoutExpired("adb", 15), True, True])
        run.grants("restart", True, True, True)
        run.resume_safe.assert_called_once()
        self.assertEqual([x.args[0] for x in run.observe.call_args_list],
                         ["item_restart", "external_restart", "tree_restart"])
        self.assertEqual(self.report.data["checks"]["item_restart"], ["FAIL", "TimeoutExpired"])

    def test_missing_writer_never_ejects_but_reinstall_and_marker_run(self):
        run = self.run_guest
        card = ("disk:1,0", "public:1,1", "1234-ABCD")
        run.installed = set(PACKAGES)
        run.verify_install = Mock()
        run.managed = run.ready = run.stop = Mock()
        run.install = Mock()
        run.picker = Mock(return_value="cancelled")
        run.grants = Mock()
        run.revoke = Mock()
        values = {"scan": "denied", "create": "created", "control": "denied", "offer": "persisted",
                  "init": "initialized", "return_refs": "denied", "marker": "marked"}

        def reply(action, *args):
            if action == "hold_media":
                raise TimeoutError("no response")
            return values[action]

        run.call = Mock(side_effect=reply)
        with patch.object(device, "wait_card", return_value=card), patch.object(device.time, "sleep"), \
                patch.object(device, "adb") as adb, patch.object(device, "shell", side_effect=["old", "new"]), \
                patch.object(device, "volume", return_value=(card, "mounted")), patch.object(device.tv, "verify_offline"):
            run.run()
        adb.assert_called_once_with("reboot", timeout=20)
        self.assertEqual(run.verify_install.call_count, len(PACKAGES))
        run.revoke.assert_called_once_with(False)
        run.install.assert_any_call("owner", True)
        run.install.assert_any_call("reader", True)
        run.call.assert_any_call("marker")
        self.assertEqual([x.args[0] for x in run.grants.call_args_list], ["restart", "reboot"])
        checks = self.report.data["checks"]
        self.assertEqual(checks["eject_media"], ["FAIL", "hold_TimeoutError"])
        self.assertEqual(checks["execution"][0], "FAIL")
        for key in ("eject_metadata", "replay_media", "item_remount", "owned_reauthorized"):
            self.assertEqual(checks[key][0], "BLOCKED")

    def test_changed_card_or_apk_blocks_continuation(self):
        run = self.run_guest
        run.managed, run.stop = Mock(), Mock()
        run.installed = set(PACKAGES)
        run.card = ("disk:1,0", "public:1,1", "1234-ABCD")
        run.verify_install = Mock(side_effect=ValueError("changed APK"))
        for card in (None, run.card):
            with patch.object(device, "volume", return_value=(card, "mounted")), self.assertRaises(ValueError):
                run.resume_safe()
        run.verify_install.assert_called_once()
        run.stop.assert_not_called()

    def test_cleanup_collects_all_causes_without_raw_process_data(self):
        with patch.object(host.tv, "listening", side_effect=lambda p: p in (5037, 8081)), \
                patch.object(host.tv, "owned", side_effect=[True, ValueError("private_marker")]), \
                patch.object(host.tv, "output", return_value="1 S init\n2 Z adb\n3 S qemu-system-x86\n4 S private_name"), \
                patch.object(Path, "glob", return_value=[Path("private_key")]):
            host.audit(self.report)
        evidence = self.report.data["evidence"]
        self.assertTrue(evidence["audit_port_5037"] and evidence["audit_port_8081"])
        self.assertTrue(evidence["audit_owned_emulator"])
        self.assertEqual(evidence["audit_owned_adb"], "ValueError")
        for field in ("process_qemu-system", "process_adb", "zombies", "signing_keys"):
            self.assertEqual(evidence["audit_" + field], 1)
        self.assertNotIn("private_", str(evidence))
        self.assertEqual(self.report.data["checks"]["cleanup"][0], "FAIL")

    def test_guest_exception_survives_finalization_with_or_without_cleanup_failure(self):
        (self.work / "card.img").touch()
        for safe in (True, False):
            report = Report(self.work / "case.json", True)
            procs = [Mock(), Mock()]
            for proc in procs:
                proc.poll.return_value = 0
            with patch.object(host.signal, "alarm") as alarm, patch.object(host.tv, "STATE", self.work), \
                    patch.object(host, "clean", return_value=safe), patch.object(host, "identities", return_value={}), \
                    patch.object(device, "readback") as readback:
                with self.assertRaises(TimeoutError), host.guest_session(report, procs, self.work, {}, 120):
                    raise TimeoutError("private_probe")
                self.assertEqual(alarm.call_args_list, [call(120), call(0)])
                self.assertEqual(readback.call_count, int(safe))
            saved = Report(report.path)
            self.assertEqual(saved.data["checks"]["execution"], ["FAIL", "TimeoutError"])
            self.assertEqual(saved.data["evidence"]["guest_error"], "TimeoutError")
            if not safe:
                self.assertEqual(saved.data["evidence"]["shutdown_error"], "ValueError")
            self.assertNotIn("private_probe", report.path.read_text())

    def test_failed_emulator_stop_still_closes_adb_and_fails_cleanup(self):
        adb, emu = Mock(), Mock()
        adb.poll.return_value = emu.poll.return_value = None
        emu.wait.side_effect = subprocess.TimeoutExpired("emu", 20)
        with patch.object(host.tv, "matches", return_value=False), patch.object(host, "clean", return_value=True), \
                self.assertRaises(ValueError):
            host.teardown([adb, emu], self.report)
        adb.terminate.assert_called_once()
        self.assertEqual(self.report.data["evidence"]["shutdown_emulator_error"], "TimeoutExpired")

    def test_failed_probe_readback_requires_clean_shutdown_and_original_input(self):
        procs = [Mock(), Mock()]
        for proc in procs:
            proc.poll.return_value = 0
        (self.work / "card.img").touch()
        self.report.check("execution", "FAIL", "TimeoutExpired")
        with patch.object(host, "teardown") as shutdown, patch.object(host, "identities", return_value={}), \
                patch.object(device, "readback") as readback:
            host.finish(self.report, procs, self.work, {})
            readback.assert_called_once()
            host.finish(self.report, procs, self.work, {"changed": True})
            procs[-1].poll.return_value = None
            host.finish(self.report, procs, self.work, {})
            shutdown.side_effect = ValueError("private_shutdown")
            host.finish(self.report, procs, self.work, {})
            readback.assert_called_once()
        with patch.object(host, "clean", return_value=True):
            host.audit(self.report)
        self.assertEqual(self.report.data["checks"]["execution"], ["FAIL", "TimeoutExpired"])
        self.assertEqual(self.report.data["checks"]["cleanup"][0], "FAIL")
        self.assertEqual(self.report.data["evidence"]["shutdown_error"], "ValueError")
        self.assertNotIn("private_shutdown", self.report.path.read_text())

    def test_readback_checks_all_components_even_without_witness(self):
        night = b"night"
        meta = ('{"id":"owned","sha256":"' + device.sha256(night).hexdigest() + '"}').encode()
        (self.work / "night.mp4").write_bytes(night)
        (self.work / "bay.mp4").write_bytes(b"bay")
        self.report.check("private_reset", "PASS", "fresh")
        for witness, expected in ((b"stale", "BLOCKED"), (meta, "FAIL")):
            with patch.object(device.sp, "check_output", side_effect=[
                    witness, b"bay", b"{}", subprocess.CalledProcessError(1, "mcopy"), b"bad"]):
                device.readback(self.report, self.work)
            evidence = self.report.data["evidence"]
            self.assertEqual(evidence["image_owned_video"], "missing_or_unreadable")
            self.assertEqual(evidence["image_owned_metadata"], "mismatch")
            self.assertEqual(self.report.data["checks"]["owned_survived"][0], expected)
        self.assertEqual(self.report.data["checks"]["seed_survived"][0], "PASS")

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
        with patch.object(host.tv, "listening", side_effect=lambda p: p == 5037), \
                patch.object(host.tv, "owned", return_value=False), \
                patch.object(host.tv, "output", return_value="1 S init"):
            self.assertFalse(host.clean())
        with patch.object(host.tv, "listening", return_value=False), patch.object(host.tv, "owned", return_value=False), \
                patch.object(host.tv, "output", return_value="123 S qemu-system-x86\n"):
            self.assertFalse(host.clean())


if __name__ == "__main__":
    unittest.main(verbosity=2)
