"""Linux only. The dedicated hosted controller adopts orphaned SDK helpers."""
import ctypes
from dataclasses import dataclass
import os
from pathlib import Path
import signal
import time

from inputs import require


def adopt():
    # PR_SET_CHILD_SUBREAPER applies only to this short-lived controller.
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.prctl(36, 1, 0, 0, 0) == 0, "cannot track descendants")
    require(hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal"), "pidfd unavailable")


@dataclass(frozen=True)
class Child:
    pid: int
    start: int
    executable: Path

    @property
    def kind(self):
        name = self.executable.name
        if name in ("emulator", "emulator-crash-service", "crashpad_handler"):
            return name
        if name.startswith("qemu-system-"):
            return "qemu"
        return "unknown"


def identify(pid):
    proc = Path("/proc") / str(pid)
    try:
        # Field 2 (comm) can contain spaces and closing parentheses.
        fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
        if int(fields[1]) != os.getpid() or proc.stat().st_uid != os.getuid():
            return None
        return Child(pid, int(fields[19]), (proc / "exe").resolve(strict=True))
    except (ProcessLookupError, FileNotFoundError):
        return None


def children():
    # Called after the two tracked Popen handles have been waited. A process
    # name alone never establishes ancestry or permits a signal.
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            child = identify(int(entry.name))
            if child:
                yield child


def send(child, sdk, sig):
    if child.kind == "unknown" or not child.executable.is_relative_to(sdk):
        return False
    try:
        fd = os.pidfd_open(child.pid)
        try:
            if identify(child.pid) != child:
                return False
            signal.pidfd_send_signal(fd, sig)
            return True
        finally:
            os.close(fd)
    except ProcessLookupError:
        return False


def require_adoption():
    # PR_GET_CHILD_SUBREAPER, before waiting for any adopted child.
    enabled = ctypes.c_int()
    require(ctypes.CDLL(None).prctl(37, ctypes.byref(enabled), 0, 0, 0) == 0 and enabled.value == 1,
            "controller is not a child subreaper")


def drain(report):
    """Bounded grace, TERM and KILL. Only ECHILD proves no descendants remain."""
    require_adoption()
    sdk = (Path(os.environ["ANDROID_HOME"]) / "emulator").resolve(strict=True)
    reaped, seen = 0, set()
    for phase, sig, polls in (("grace", None, 12), ("term", signal.SIGTERM, 20),
                              ("kill", signal.SIGKILL, 12)):
        sent = 0
        for attempt in range(polls):
            # Bound even the number of short-lived adopted children.
            for _ in range(64):
                try:
                    pid, _ = os.waitpid(-1, os.WNOHANG)
                except ChildProcessError:
                    report.note("descendants_reaped", reaped)
                    report.note("descendants_closed", phase)
                    return True
                if pid == 0:
                    break
                reaped += 1
            if attempt == 0:
                for child in children():
                    if child not in seen and len(seen) < 8:
                        seen.add(child)
                        prefix = "child_" + str(len(seen))
                        report.note(prefix + "_pid", child.pid)
                        report.note(prefix + "_start", child.start)
                        report.note(prefix + "_kind", child.kind)
                        report.note(prefix + "_sdk", child.executable.is_relative_to(sdk))
                    if sig and send(child, sdk, sig):
                        sent += 1
                report.note("descendants_" + phase + "_signals", sent)
            time.sleep(0.25)
    report.note("descendants_closed", "unverified")
    return False
