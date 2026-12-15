"""Missing observations are BLOCKED. All five investigations must pass."""
import json
from pathlib import Path
import re

STAGES = ("media", "metadata", "finalize")
CASES = {
    "external": ("preconsent", "seed_consent", "direct_playback", "revoked_playback", "seed_survived"),
    "reinstall": ("owned_pair", "ungranted_control", "reader_identity", "owner_identity",
                  "private_reset", "old_refs", "owned_survived", "owned_reauthorized",
                  "snapshot_write", "snapshot_rebuilt", "snapshot_survived"),
    "interruptions": tuple("eject_" + s for s in STAGES),
    "staging": tuple("replay_" + s for s in STAGES),
    "permissions": ("tree_cancel", "tree_select", "tree_restart", "tree_reboot",
                    "tree_remount", "tree_revocation"),
}
VIDEO = ("video_baseline", "video_consent", "video_restart", "video_reboot", "video_remount")
ADDITIONAL = ("open", "pick", "get", "item_offer", "item_restart", "item_settled", "item_reboot",
              "item_remount", "item_revoke", "external_restart", "external_reboot",
              "external_remount", "reader_grant_reset", "cleanup", "execution")
VERDICTS = ("PASS", "FAIL", "BLOCKED")


def blank():
    return {"checks": {key: ["BLOCKED", "no_observation"]
                       for key in [k for keys in CASES.values() for k in keys] + list(ADDITIONAL + VIDEO)},
            "evidence": {}}


def aggregate(checks):
    result = {}
    for case, keys in CASES.items():
        statuses = [checks.get(k, ["BLOCKED"])[0] for k in keys]
        result[case] = ("FAIL" if "FAIL" in statuses else
                        "PASS" if all(s == "PASS" for s in statuses) else "BLOCKED")
    for group, optional in (("external", ("open", "pick", "get") + VIDEO),
                            ("permissions", ADDITIONAL[3:-2])):
        if any(checks.get(k, ["BLOCKED"])[0] == "FAIL" for k in optional):
            result[group] = "FAIL"
    return result


class Report:
    def __init__(self, path, create=False):
        self.path = Path(path)
        self.data = blank() if create else json.loads(self.path.read_text())
        self.save()

    def save(self):
        self.data["investigations"] = aggregate(self.data["checks"])
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, indent=2, sort_keys=True))
        temp.replace(self.path)

    def check(self, key, status, reason):
        if (key not in self.data["checks"] or status not in VERDICTS or
                not re.fullmatch(r"[a-zA-Z0-9_]{1,80}", reason)):
            raise ValueError("invalid result")
        if self.data["checks"][key][0] != "FAIL":
            self.data["checks"][key] = [status, reason]
        self.save()

    def note(self, key, value):
        if not re.fullmatch(r"[\w.-]{1,100}", str(value)):
            raise ValueError("invalid diagnostic")
        self.data["evidence"][key] = value
        self.save()

    def passed(self):
        return (all(s == "PASS" for s in self.data["investigations"].values())
                and all(self.data["checks"][k][0] == "PASS" for k in ("execution", "cleanup"))
                and not any(s == "FAIL" for s, _ in self.data["checks"].values()))
