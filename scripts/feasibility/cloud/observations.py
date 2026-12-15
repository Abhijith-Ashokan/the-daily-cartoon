"""Classify bounded observations. Missing evidence cannot confirm a capability."""
import re

PICKED = {"temporary", "persisted", "writable", "read_only", "restored"}


def picker_result(value, cancel, pressed):
    if value in PICKED and (cancel or pressed != "DPAD_CENTER"):
        return "unexpected_auto_selection"
    if value == "cancelled" and cancel:
        return "back_cancelled" if pressed == "BACK" else "unsolicited_cancel"
    return value


def focused_seek(root, package):
    return root is not None and any(
        node.get("package") == package and node.get("focused") == "true"
        and node.get("enabled") == "true" and node.get("content-desc") == "+5 s"
        for node in root.iter("node"))


def player_events(lines, nonce, expected):
    events = []
    for line in lines.splitlines():
        if not line.startswith(f"TDCPlayer {nonce} "):
            continue
        parts = line.split(" ", 3)
        if len(parts) != 4 or parts[2] != expected:
            raise ValueError("player source mismatch")
        if re.fullmatch(r"source|opened [a-f0-9]{32}|android_denied|inconclusive|"
                        r"(?:before|after) [0-9]{1,5} (?:paused|moving)", parts[3]):
            events.append(parts[3])
    return events


def seek_delta(events):
    samples = [e.split() for e in events if e.startswith(("before ", "after "))]
    if len(samples) != 2 or [s[0] for s in samples] != ["before", "after"]:
        return None
    if not all(s[2] == "paused" for s in samples):
        return None
    return int(samples[1][1]) - int(samples[0][1])


def playback_verdict(events, denied, expected_md5, intact):
    if "source" not in events:
        return "BLOCKED", "no_player_source"
    opens = [e for e in events if e.startswith("opened ")]
    if denied:
        if opens:
            return "FAIL", "still_readable"
        if not intact:
            return "BLOCKED", "no_surviving_byte_control"
        if "android_denied" not in events or "inconclusive" in events:
            return "BLOCKED", "no_android_denial"
        return "PASS", "same_uri_android_denial"
    if "android_denied" in events or any(e != "opened " + expected_md5 for e in opens):
        return "FAIL", "positive_control_mismatch"
    if not opens or "inconclusive" in events:
        return "BLOCKED", "no_player_open"
    delta = seek_delta(events)
    if delta is None:
        return "BLOCKED", "missing_paused_seek"
    if abs(delta - 5000) > 500:
        return "FAIL", "seek_delta_mismatch"
    return "PASS", "verified_open_seek_and_controls"


def eject_verdict(before, after, io):
    if before > 0 and after == 0 and io == "original_pid_absent":
        return "PASS", "writer_exited"
    if before > 0 and before == after and io in ("write_failed", "sync_failed"):
        return "PASS", io
    return "BLOCKED", "writer_loss_unconfirmed"
