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


# Accept only fixed vocabulary from the current invocation. Keep the last
# progress event even when no terminal result makes it out of the guest.
_BOOLEAN = "true false"
_OPEN = "exact security not_found invalid null_stream mismatch io_error provider_error"
_FIELDS = {
    "phase": ("volume assets root_create intent_create intent_open intent_write intent_sync "
              "intent_synced intent_verify stage_create stage_open stage_write stage_sync "
              "stage_synced stage_verify move_media move_metadata descriptor holding "
              "grants query open scratch"),
    "exception": "IOException SecurityException FileNotFoundException IllegalArgumentException "
                 "IllegalStateException NullPointerException SyncFailedException UnsupportedOperationException",
    "grant_match": _BOOLEAN + " query_error", "grant_read": _BOOLEAN, "grant_write": _BOOLEAN,
    "volume": "mounted unavailable", "registered": _BOOLEAN + " query_error",
    "volume_match": _BOOLEAN + " invalid", "reference": "content missing_or_invalid",
    "row": "visible empty security null_cursor query_error invalid",
    "inventory": "same_row different_row ambiguous empty security null_cursor query_error",
    "read": _OPEN, "inventory_read": _OPEN, "video_open": _OPEN, "metadata_open": _OPEN,
    "scratch": "exact",
}


_RESULTS = set("""
    no_descriptor short_write write_failed sync_failed write_synced initialized holding active_only
    marked created unsupported denied persisted temporary both video_only json_only fresh released
    still_readable revoked intact unavailable started writable owner_exact not_visible readable
    visible_denied wrong_folder restored read_only cancelled
""".split())


def helper_result(value):
    if value in _RESULTS or (value.startswith("error_") and value[6:] in _FIELDS["exception"].split()):
        return value
    return "unknown_result"


def helper_details(lines, nonce):
    details = {}
    for field, value in re.findall(r"^" + re.escape(nonce) + r" diag (\w{1,24}) (\w{1,48})$", lines, re.M):
        if field in ("started_pid", "synced_bytes", "grant_count") and re.fullmatch(r"[0-9]{1,9}", value):
            details[field] = int(value)
        elif value in _FIELDS.get(field, "").split():
            details[field] = value
        elif field == "exception":
            details[field] = "other"
    return details


def permission_issue(evidence, label):
    def field(name):
        return evidence.get(name + "_" + label)

    if field("reference") == "missing_or_invalid":
        return "missing_reference"
    if label.startswith("item_"):
        original = evidence.get("uri_sha256_item_offer")
        if not original or not field("uri_sha256"):
            return "reference_unverified"
        if original != field("uri_sha256"):
            return "reference_changed"
    if field("grant_match") == "query_error":
        return "grant_query_error"
    if field("grant_match") == "false":
        return "no_matching_grant"
    if field("grant_read") == "false":
        return "no_read_grant"
    if label.startswith("tree_") and field("grant_write") == "false":
        return "no_write_grant"
    if field("volume") == "unavailable":
        return "volume_unavailable"
    if field("volume_match") in ("false", "invalid"):
        return "volume_mismatch"
    if field("registered") == "false":
        return "volume_unregistered"
    if field("read") and field("read") != "exact":
        return "read_" + field("read")
    if (field("grant_match") != "true" or field("grant_read") != "true" or
            field("read") != "exact" or field("volume") != "mounted" or
            (label.startswith("tree_") and (field("grant_write") != "true" or field("scratch") != "exact"))):
        return "incomplete_evidence"
    return None
