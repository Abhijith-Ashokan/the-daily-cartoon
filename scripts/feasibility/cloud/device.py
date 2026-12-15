"""Single-guest synthetic observations. No permission grants through the shell."""
from hashlib import md5, sha256
import re
import secrets
import subprocess as sp
import time
from xml.etree import ElementTree

import tv_device as tv
from inputs import PACKAGES, digest, require
from observations import (eject_verdict, focused_seek, picker_result, playback_verdict,
                          player_events, seek_delta)
from report import STAGES
from verify_playback import changes, video_pixels

SERIAL = "emulator-5580"
PICKERS = {"com.android.documentsui", "com.google.android.documentsui",
           "com.android.providers.media.module", "com.google.android.providers.media.module"}
UNSUPPORTED = {"unsupported", "cancelled", "wrong_folder", "read_only", "no_safe_selection",
               "denied", "unavailable", "unsolicited_cancel", "no_ui"}


def adb(*args, timeout=15):
    return tv.device(SERIAL, *args, timeout=timeout)


def shell(*args):
    return adb("shell", *args)


def focus():
    for line in shell("dumpsys", "window").splitlines():
        if "mCurrentFocus=" in line:
            match = re.search(r" ([A-Za-z0-9._]+)/", line)
            if match:
                return match[1]
    return None


def key(target, name):
    require(focus() == target, "unexpected input target")
    shell("input", "keyevent", "KEYCODE_" + name)


def hierarchy():
    data = adb("exec-out", "uiautomator", "dump", "/dev/tty", timeout=10)
    if "<hierarchy" not in data or "</hierarchy>" not in data:
        return None
    return ElementTree.fromstring(data[data.index("<hierarchy"):data.index("</hierarchy>") + 12])


def button(root, picker, tree):
    if root is None:
        return False
    allowed = {"use this folder", "allow"} if tree else {"seed", "seed.mp4"}
    for node in root.iter("node"):
        if (node.get("focused") == "true" and node.get("enabled") == "true"
                and node.get("package") == picker):
            return any((child.get(attr) or "").lower() in allowed
                       for child in node.iter("node") for attr in ("text", "content-desc"))
    return False


def outcome(value, expected):
    if value in expected:
        return "PASS"
    return "BLOCKED" if value in UNSUPPORTED or value == "temporary" else "FAIL"


def volume():
    disks = shell("sm", "list-disks").splitlines()
    volumes = shell("sm", "list-volumes", "public").splitlines()
    require(len(disks) <= 1 and len(volumes) <= 1, "ambiguous card")
    if len(disks) == len(volumes) == 1:
        fields = volumes[0].split()
        if (len(fields) == 3 and re.fullmatch(r"disk:\d+,\d+", disks[0])
                and re.fullmatch(r"public:\d+,\d+", fields[0])
                and re.fullmatch(r"[a-fA-F0-9]{4}-[a-fA-F0-9]{4}", fields[2])):
            return (disks[0], fields[0], fields[2]), fields[1]
    return None, None


def wait_card(expected=None, state="mounted"):
    for _ in range(60):
        card, status = volume()
        if card:
            require(expected is None or card == expected, "volume changed")
            if status == state:
                return card
        time.sleep(0.5)
    raise TimeoutError("no matching volume")


def readback(report, work):
    # Only after verified emulator shutdown. Never infer deletion from a stale base.
    def get(name):
        return sp.check_output(["mcopy", "-i", work / "card.img", "::/" + name, "-"],
                               timeout=15, stderr=sp.DEVNULL)

    night = (work / "night.mp4").read_bytes()
    meta = ('{"id":"owned","sha256":"' + sha256(night).hexdigest() + '"}').encode()
    try:
        witness = get("Download/Probe/Guest.json")
    except sp.CalledProcessError:
        witness = None
    if witness != meta:
        for name in ("seed_survived", "owned_survived"):
            report.check(name, "BLOCKED", "no_guest_witness")
        return
    for name, folder, video, metadata in (
        ("seed_survived", "Movies/Incoming/Seed", (work / "bay.mp4").read_bytes(), b"{}"),
        ("owned_survived", "Download/Probe/Owned", night, meta)
    ):
        try:
            ok = get(folder + ".mp4") == video and get(folder + ".json") == metadata
        except sp.CalledProcessError:
            ok = False
        report.check(name, "PASS" if ok else "FAIL", "pair_exact" if ok else "missing_or_changed")


class Experiments:
    def __init__(self, report, work, identity, procs, readiness):
        self.report, self.work, self.identity = report, work, identity
        self.procs, self.ready = procs, readiness
        self.installed = set()
        self.card = None
        self.observed_uri = self.writer_pid = self.token = None

    def managed(self):
        require(all(p.poll() is None for p in self.procs) and tv.owned("emulator")
                and tv.owned("adb") and tv.matches(SERIAL), "unexpected process identity")

    def verify_install(self, name):
        path = shell("pm", "path", PACKAGES[name]).removeprefix("package:")
        require(re.fullmatch(r"/data/app/[\w./=~+-]+/base\.apk", path), "unexpected APK path")
        sha = shell("sha256sum", path).split()[0]
        require(sha == self.identity["hashes"][name] == digest(self.work / (name + ".apk")),
                "package bytes or signer changed")
        return sha

    def install(self, name, again=False):
        self.managed()
        pkg = PACKAGES[name]
        if again:
            require(name in ("reader", "owner") and name in self.installed, "unsafe uninstall")
            self.report.note(name + "_before", self.verify_install(name))
            require(adb("uninstall", pkg, timeout=60) == "Success", "uninstall failed")
        require("package:" + pkg not in shell("pm", "list", "packages", "-u", pkg).splitlines(),
                "unexpected existing package")
        require("Success" in adb("install", str(self.work / (name + ".apk")), timeout=90), "install failed")
        sha = self.verify_install(name)
        self.installed.add(name)
        self.report.note(name + ("_after" if again else "_initial"), sha)
        if again:
            require(self.call("fresh", name) == "fresh", "unexpected retained state")
            self.report.check(name + "_identity", "PASS", "same_signed_apk_fresh_state")

    def stop(self, name):
        pkg = PACKAGES[name]
        shell("am", "force-stop", pkg)
        require(pkg not in shell("ps", "-A", "-o", "NAME").splitlines(), "process still alive")

    def start(self, action, name):
        nonce = secrets.token_hex(8)
        self.observed_uri = self.writer_pid = None
        self.token = nonce
        out = adb("shell", "am", "start", "-W", "-n", PACKAGES[name] + "/local.tdc.storage.Probe",
                  "-a", action, "--es", "token", nonce, timeout=25)
        require("Status: ok" in out, "helper launch failed")
        return nonce

    def response(self, nonce):
        lines = adb("logcat", "-d", "-t", "150", "-v", "raw", "TDCStorage:I", "*:S")
        for field, regex in (("uri", "[0-9a-f]{64}"), ("pid", "[1-9][0-9]*")):
            values = re.findall(f"^{nonce} {field} ({regex})$", lines, re.M)
            if values:
                require(len(set(values)) == 1, "conflicting helper observations")
                if field == "uri":
                    self.observed_uri = values[0]
                else:
                    self.writer_pid = int(values[0])
        flags = re.search("^" + nonce + r" flags (\d+)$", lines, re.M)
        if flags:
            self.report.note("grant_flags_" + self.report.data["evidence"]["last_action"], int(flags[1]))
        match = re.search("^" + nonce + r" ([A-Za-z0-9_]+)$", lines, re.M)
        return match[1] if match else None

    def call(self, action, name="owner"):
        self.report.note("last_action", action)
        token = self.start(action, name)
        for _ in range(30):
            result = self.response(token)
            if result:
                self.report.note("result_" + action, result)
                return result
            time.sleep(0.25)
        raise TimeoutError("missing observation")

    def observe(self, check, action, expected, name="owner"):
        result = self.call(action, name)
        status = outcome(result, {expected})
        if result == "unavailable" and expected in ("persisted", "writable"):
            status = "FAIL"
        self.report.check(check, status, result)
        return result == expected

    def picker(self, action, cancel=False):
        label = "tree_cancel" if cancel else action
        self.report.note("last_action", label)
        token = self.start(action, "owner")
        pressed = None

        def finish(result):
            self.report.note("input_" + label, pressed or "none")
            return picker_result(result, cancel, pressed)

        for i in range(10):
            time.sleep(0.45)
            result = self.response(token)
            if result:
                return finish(result)
            current = focus()
            if current == "com.android.tv.frameworkpackagestubs":
                self.report.note("stub_" + action, True)
            if current not in PICKERS:
                continue
            self.report.note("handler_" + label, current)
            if cancel:
                if not pressed:
                    result = self.response(token)
                    if result:
                        return finish(result)
                    key(current, "BACK")
                    pressed = "BACK"
                continue
            try:
                root = hierarchy()
            except (sp.SubprocessError, ElementTree.ParseError):
                break
            result = self.response(token)
            if result:
                return finish(result)
            if button(root, current, action.endswith("tree")):
                key(current, "DPAD_CENTER")
                pressed = "DPAD_CENTER"
            elif focus() == current:
                key(current, "DPAD_DOWN" if i % 3 != 2 else "DPAD_RIGHT")
        current = focus()
        if current in PICKERS:
            key(current, "BACK")
        self.stop("owner")
        return finish("no_safe_selection")

    def player_trace(self, pid, token, selected, label):
        require(shell("pidof", tv.APP) == pid, "player process changed")
        lines = adb("logcat", "--pid=" + pid, "-d", "-t", "400", "-v", "raw", "ReactNativeJS:W", "*:S")
        events = player_events(lines, token, selected)
        if "source" in events:
            self.report.note(label + "_uri_sha256", selected)
        self.report.note(label + "_native_denial", "android_denied" in events)
        for detail in events:
            if detail.startswith("opened "):
                self.report.note(label + "_opened_md5", detail.split()[1])
            elif detail.startswith(("before ", "after ")):
                step, ms, state = detail.split()
                self.report.note("seek_" + step + "_ms", int(ms))
                self.report.note("seek_" + step + "_state", state)
        self.report.note(label + "_pid", int(pid))
        return events

    def playback(self, selected):
        def shot():
            require(focus() == tv.APP, "lost player")
            data = sp.check_output(["adb", "-s", SERIAL, "exec-out", "screencap", "-p"], timeout=10)
            require(focus() == tv.APP, "lost player")
            return video_pixels(data)

        def home():
            for _ in range(8):
                time.sleep(0.7)
                if focus() != tv.APP:
                    continue
                frame = shot()
                tiles = []
                for x in (20, 93):
                    pos = 3 * (68 * 160 + x)
                    r, g, b = frame[pos:pos + 3]
                    tiles.append(r > 220 and g > 180 and b < 130)
                if tiles == [True, False]:
                    return
            raise ValueError("home focus absent")

        def press(name, wait=1):
            key(tv.APP, name)
            time.sleep(wait)

        try:
            require(selected and re.fullmatch("[0-9a-f]{64}", selected), "missing selection digest")
            self.report.note("selected_uri_sha256", selected)
            # Expo's native getInfoAsync returns MD5. Compare this fixture checksum
            # alongside the pinned SHA-256, exact helper reads and URI SHA-256.
            expected = md5((self.work / "bay.mp4").read_bytes(), usedforsecurity=False).hexdigest()
            self.report.note("expected_fixture_md5", expected)
            self.stop("player")
            started = self.call("play")
            if started in ("unsupported", "denied"):
                self.report.check("direct_playback", "BLOCKED", "cannot_delegate")
                return
            require(started == "started", "unexpected playback launch")
            require(self.observed_uri == selected, "grant target mismatch")
            token = self.token
            home()
            pid = shell("pidof", tv.APP)
            require(pid.isdigit(), "ambiguous player PID")
            press("DPAD_CENTER", 3)
            first = shot()
            time.sleep(1.5)
            later = shot()
            for frame in (first, later):
                p = 3 * (10 * 160 + 32)
                require(frame[p] - frame[p + 2] >= 30, "unexpected scene")
            press("MEDIA_PLAY_PAUSE")
            paused = shot()
            time.sleep(1.5)
            hold = changes(paused, shot())
            press("DPAD_RIGHT", 0.3)
            if not focused_seek(hierarchy(), tv.APP):
                self.report.check("direct_playback", "BLOCKED", "plus_five_focus_unconfirmed")
                return
            self.report.note("seek_focus", "plus_five")
            press("DPAD_CENTER", 1.25)
            seek = changes(paused, shot())
            press("MEDIA_PLAY_PAUSE")
            resume = shot()
            time.sleep(1)
            progress = changes(resume, shot())
            motion = changes(first, later)
            for k, v in zip(("motion", "pause", "seek", "resume"), (motion, hold, seek, progress)):
                self.report.note(k, v)
            require(min(motion, seek, progress) >= 100 and hold <= 10, "playback controls failed")
            events = self.player_trace(pid, token, selected, "positive")
            delta = seek_delta(events)
            if delta is not None:
                self.report.note("seek_delta_ms", delta)
            status, reason = playback_verdict(events, False, expected, True)
            press("BACK")
            home()
            self.report.check("direct_playback", status, reason)
            if status != "PASS":
                return
            self.stop("player")
            require(self.call("play_denied") == "started", "denial launch")
            require(self.observed_uri == selected, "revoked target mismatch")
            token = self.token
            home()
            cold_pid = shell("pidof", tv.APP)
            require(cold_pid.isdigit() and cold_pid != pid, "missing fresh player")
            press("DPAD_CENTER", 6)
            ui = hierarchy()
            events = self.player_trace(cold_pid, token, selected, "negative")
            require(ui is not None and any("Playback failed" in str(n.attrib) for n in ui.iter("node")),
                    "missing denied UI")
            press("BACK")
            home()
            intact = self.call("survival") == "intact"
            require(self.observed_uri == selected, "survival target mismatch")
            self.report.note("owner_bytes_intact_after_denial", intact)
            self.report.check("revoked_playback", *playback_verdict(events, True, expected, intact))
        except (ValueError, SystemExit, sp.SubprocessError, ElementTree.ParseError) as error:
            failed = ("revoked_playback" if self.report.data["checks"]["direct_playback"][0] == "PASS"
                      else "direct_playback")
            self.report.check(failed, "FAIL", type(error).__name__)
        finally:
            self.stop("player")

    def writer_outcome(self, stage, before):
        # Observe before any force-stop or relaunch. A changed helper field
        # alone does not establish that the previously identified PID died.
        rows = shell("ps", "-A", "-o", "PID,NAME").splitlines()
        require(rows and rows[0].split() == ["PID", "NAME"] and
                any(line.split()[:1] == ["1"] for line in rows[1:]), "incomplete process list")
        procs = {int(fields[0]): fields[1] for line in rows[1:]
                 if len(fields := line.split()) == 2 and fields[0].isdigit()}
        if before not in procs and self.proc_state(before) == "absent":
            after, io = 0, "original_pid_absent"
        elif procs.get(before) != PACKAGES["owner"]:
            after, io = before, "pid_reused"
        else:
            io = self.call("detached")
            after = self.writer_pid
            require(after and io in ("no_descriptor", "short_write", "write_failed",
                                     "sync_failed", "write_synced"), "no writer I/O observation")
        self.report.note(stage + "_writer_after", after)
        self.report.note(stage + "_writer_io", io)
        return eject_verdict(before, after, io)

    @staticmethod
    def proc_state(pid):
        require(isinstance(pid, int) and pid > 0, "invalid PID")
        return shell("test", "-d", f"/proc/{pid}", "&&", "echo", "present", "||", "echo", "absent")

    def interrupts(self):
        require(self.call("init") == "initialized", "transaction setup")
        for stage in STAGES:
            check = "eject_" + stage
            try:
                self.managed()
                require(volume() == (self.card, "mounted"), "card identity")
                require(self.call("hold_" + stage) == "holding", "write was not held")
                before = self.writer_pid
                require(before and str(before) == shell("pidof", PACKAGES["owner"])
                        and self.proc_state(before) == "present", "unverified writer")
                self.report.note(stage + "_writer_before", before)
                adb("shell", "sm", "unmount", self.card[1], timeout=60)
                wait_card(self.card, "unmounted")
                verdict = self.writer_outcome(stage, before)
                self.stop("owner")
                self.managed()
                require(volume() == (self.card, "unmounted"), "wrong detached volume")
                adb("shell", "sm", "mount", self.card[1], timeout=60)
                wait_card(self.card)
                self.report.check(check, *verdict)
                check = "replay_" + stage
                for _ in range(2):
                    self.stop("owner")
                    require(self.call("recover_" + stage) == "active_only", "unsafe recovery")
                self.report.check(check, "PASS", "verified_active_only_twice")
            except Exception:
                self.report.check(check, "FAIL", "interrupted_or_invalid_state")
                raise

    def run(self):
        self.card = wait_card()
        for name in PACKAGES:
            self.install(name)
        # A non-owner query can be filtered. An empty result alone says nothing
        # about byte survival or indexing. Keep the system's view separate.
        for _ in range(10):
            scan = self.call("scan")
            if scan != "not_visible":
                break
            time.sleep(1)
        self.report.note("preconsent_scan", scan)
        safe = scan in ("not_visible", "denied", "visible_denied")
        self.report.check("preconsent", "PASS" if safe else "FAIL", scan)
        require(safe, "unexpected preconsent access")
        selected = durable = False
        for action in ("open", "pick", "get"):
            result = self.picker(action)
            self.report.check(action, outcome(result, {"temporary", "persisted"}), result)
            if not selected and result in ("temporary", "persisted"):
                selected = True
                selected_uri = self.observed_uri
                self.report.note("playback_source", action)
                self.report.check("seed_consent", "PASS", "remote_verified_seed_tracks_and_seek")
                self.report.note("postconsent_scan", self.call("scan"))
                self.playback(selected_uri)
            durable |= result == "persisted"

        result = self.picker("tree", cancel=True)
        self.report.check("tree_cancel", outcome(result, {"back_cancelled"}), result)
        result = self.picker("tree")
        self.report.check("tree_select", outcome(result, {"writable"}), result)
        tree = result == "writable"
        if not selected and tree:
            selected_uri = self.observed_uri
            self.report.note("playback_source", "tree")
            self.report.check("seed_consent", "PASS", "tree_verified_seed_tracks_and_seek")
            self.report.note("postconsent_scan", self.call("scan"))
            self.playback(selected_uri)
        elif not selected:
            self.report.check("seed_consent", "BLOCKED", "no_scoped_video_selection")
        created = self.observe("owned_pair", "create", "created")
        item = False
        if created:
            require(self.observe("ungranted_control", "control", "denied"), "ungranted read")
            item = self.observe("item_offer", "offer", "persisted")
        self.stop("owner")
        self.stop("reader")

        def grants(label):
            if item:
                self.observe("item_" + label, "check_item", "persisted", "reader")
            if durable:
                self.observe("external_" + label, "check_external", "persisted")
            if tree:
                self.observe("tree_" + label, "check_tree", "writable")

        grants("restart")
        self.managed()
        boot_id = shell("cat", "/proc/sys/kernel/random/boot_id")
        adb("reboot", timeout=20)
        time.sleep(8)
        self.ready()
        require(boot_id and shell("cat", "/proc/sys/kernel/random/boot_id") != boot_id, "missing reboot")
        wait_card(self.card)
        grants("reboot")
        self.interrupts()
        grants("remount")
        if tree:
            require(self.call("release_tree") == "released", "tree grant release failed")
            self.stop("owner")
            self.observe("tree_revocation", "tree_denied", "denied")
        if item:
            require(self.call("revoke") == "revoked", "control grant revoke failed")
            self.stop("reader")
            self.observe("item_revoke", "revoked", "denied", "reader")
        if created:
            # Give the reader an actual grant before its uninstall. Fresh state
            # must be empty even when the certificate and APK are identical.
            offer = self.call("offer")
            self.report.note("offer_before_removal", offer)
            self.report.check("reader_grant_reset", "BLOCKED" if offer == "persisted"
                              else outcome(offer, set()), "awaiting_reinstall" if offer == "persisted" else offer)
            for name in ("reader", "owner"):
                try:
                    self.install(name, True)
                    if name == "reader":
                        require(self.call("control") == "denied", "grant survived reader reinstall")
                        if offer == "persisted":
                            self.report.check("reader_grant_reset", "PASS", "persistent_grant_removed")
                except Exception:
                    self.report.check(name + "_identity", "FAIL", "reinstall_or_access_mismatch")
                    if name == "reader" and offer == "persisted":
                        self.report.check("reader_grant_reset", "FAIL", "reset_unverified")
                    raise
            self.report.check("private_reset", "PASS", "no_grants_index_or_private_stage")
            # URI strings come back from the independent reader without flags.
            stale = self.call("return_refs", "reader")
            self.report.check("old_refs", "PASS" if stale == "denied" else "FAIL", stale)
            result = self.picker("restore_tree")
            self.report.check("owned_reauthorized", outcome(result, {"restored"}), result)
            require(self.call("marker") == "marked", "missing post-install witness")
        tv.verify_offline(SERIAL)
