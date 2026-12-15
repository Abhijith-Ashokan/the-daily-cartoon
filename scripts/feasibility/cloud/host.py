"""Hosted-only process adapter. Never source laptop launch or shutdown scripts."""
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess as sp
import sys
import time

sys.path.insert(0, "scripts")
import descendants
import tv_device as tv
from inputs import identities, require
from report import Report

SERIAL = "emulator-5580"
PORTS = (5037, 5041, 5580, 5581, 8081)
TRANSIENT = (OSError, sp.SubprocessError, IndexError)


def hosted():
    env = os.environ
    require(env.get("RUNNER_ENVIRONMENT") == "github-hosted" and env.get("GITHUB_ACTIONS") == "true"
            and env.get("GITHUB_REPOSITORY") == "Abhijith-Ashokan/the-daily-cartoon"
            and env.get("GITHUB_REF") == "refs/heads/main"
            and env.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
            and Path(env["ANDROID_HOME"]).resolve() == Path("/usr/local/lib/android/sdk"),
            "hosted manual main only")
    for key in ("ADB_SERVER_SOCKET", "ANDROID_ADB_SERVER_PORT", "ANDROID_SERIAL"):
        os.environ.pop(key, None)


def clean(report=None, prefix="preflight", keys=False):
    # Evaluate every predicate, even if a listener or a corrupt marker is found.
    issues = []

    def record(field, value, bad):
        if report:
            report.note(prefix + "_" + field, value)
        if bad:
            issues.append(field)

    def inspect(field, predicate):
        try:
            value = predicate()
            record(field, value, bool(value))
        except (OSError, sp.SubprocessError, ValueError) as exc:
            record(field, type(exc).__name__, True)

    for port in PORTS:
        inspect("port_" + str(port), lambda: tv.listening(port))
    for name in ("emulator", "adb"):
        inspect("owned_" + name, lambda: tv.owned(name))
    if keys:
        inspect("signing_keys", lambda: len(list(Path(".local").glob("storage.*/ephemeral.jks"))))
    try:
        table = tv.output("ps", "-eo", "pid=,stat=,comm=").splitlines()
        require(table, "empty process table")
        counts_by_kind = {"qemu-system": 0, "emulator": 0, "adb": 0}
        zombies = 0
        for line in table:
            pid, state, command = line.split(None, 2)
            require(pid.isdigit(), "invalid pid")
            for kind in counts_by_kind:
                if command.startswith(kind):
                    if report and counts_by_kind[kind] == 0:
                        report.note(prefix + "_pid_" + kind, int(pid))
                        report.note(prefix + "_state_" + kind, state[0])
                    counts_by_kind[kind] += 1
                    zombies += int(state.startswith("Z"))
        for kind, count in counts_by_kind.items():
            record("process_" + kind, count, count > 0)
        record("zombies", zombies, zombies > 0)
    except (OSError, sp.SubprocessError, ValueError) as exc:
        record("process_table", type(exc).__name__, True)
    if report:
        report.note(prefix + "_first_issue", issues[0] if issues else "none")
    return not issues


def guard(work):
    mem = re.search(r"^MemAvailable:\s+(\d+) kB", Path("/proc/meminfo").read_text(), re.M)
    require(mem and int(mem[1]) >= 3145728, "insufficient memory")
    require(shutil.disk_usage(work).free >= 9 * 1024**3, "insufficient disk")
    require(os.access("/dev/kvm", os.R_OK | os.W_OK), "KVM unavailable")


def ready(report, procs, label):
    end = time.monotonic() + 300
    count = 0
    attempts = 0
    while time.monotonic() < end:
        require(all(p.poll() is None for p in procs), "managed process exited")
        attempts += 1
        try:
            ok = (tv.device(SERIAL, "get-state", timeout=5) == "device"
                  and tv.device(SERIAL, "shell", "getprop", "sys.boot_completed", timeout=5) == "1"
                  and tv.matches(SERIAL)
                  and tv.device(SERIAL, "shell", "pm", "path", "android", timeout=5).startswith("package:"))
            if ok:
                tv.device(SERIAL, "shell", "pm", "list", "packages", "-f", tv.APP, timeout=5)
        except TRANSIENT:
            ok = False
        count = count + 1 if ok else 0
        report.note(label + "_consecutive", count)
        report.note(label + "_attempts", attempts)
        if count == 4:
            break
        time.sleep(3)
    else:
        raise TimeoutError("unstable guest")
    for prop, required in (("ro.product.cpu.abi", "x86_64"), ("ro.build.version.sdk", "36")):
        require(tv.device(SERIAL, "shell", "getprop", prop) == required, "unexpected guest")
    require("feature:android.software.leanback" in tv.device(SERIAL, "shell", "pm", "list", "features"),
            "missing Leanback")
    tv.verify_offline(SERIAL)


def counts(data):
    lines = data[-65536:].lower().splitlines()[-400:]
    return {text: sum(text.encode() in line for line in lines)
            for text in ("error", "fatal", "timeout", "denied", "offline", "kvm", "swiftshader")}


def diagnostics(report):
    # Bound input and output. Record only counts from an allowlist, never log lines.
    for name in ("emulator", "adb"):
        path = tv.STATE / (name + ".log")
        if path.is_file():
            with path.open("rb") as f:
                f.seek(max(0, path.stat().st_size - 65536))
                summary = counts(f.read(65536))
            for text, value in summary.items():
                report.note(name + "_" + text, value)


def teardown(procs, report=None):
    guest = {}
    if len(procs) == 2 and all(p.poll() is None for p in procs):
        with contextlib.suppress(*TRANSIENT):
            if tv.matches(SERIAL):
                guest = counts(sp.check_output(["adb", "-s", SERIAL, "logcat", "-d", "-t", "300"],
                                               stderr=sp.DEVNULL, timeout=10))
        with contextlib.suppress(*TRANSIENT):
            if tv.matches(SERIAL):
                tv.device(SERIAL, "emu", "kill", timeout=10)
                procs[1].wait(timeout=20)
    stopped = True
    for name, proc in reversed(list(zip(("adb", "emulator"), procs))):
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=20)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=10)
        except TRANSIENT as exc:
            stopped = False
            if report:
                report.note("shutdown_" + name + "_error", type(exc).__name__)
        if report:
            report.note("shutdown_" + name + "_exit", proc.poll())
    if report:
        for field, value in guest.items():
            report.note("guest_log_" + field, value)
    if report and report.data["evidence"].get("subreaper"):
        # No wildcard kills. Preserve the initial snapshot and require both
        # complete descendant exit and the existing global leak checks.
        clean(report, "before_drain")
        if stopped and all(proc.poll() is not None for proc in procs):
            try:
                stopped = descendants.drain(report)
            except (OSError, ValueError, IndexError) as exc:
                report.note("descendants_error", type(exc).__name__)
                stopped = False
        else:
            stopped = False
    require(clean(report, "shutdown", keys=True) and stopped, "guest cleanup failed")
    for marker in ("emulator", "adb"):
        (tv.STATE / marker).unlink(missing_ok=True)


def finish(report, procs, work, identity):
    from device import readback
    try:
        teardown(procs, report)
        require(all(p.poll() is not None for p in procs), "live handle")
    except (Exception, SystemExit) as exc:
        report.note("shutdown_error", type(exc).__name__)
        report.check("cleanup", "FAIL", "shutdown_unverified")
        report.note("readback", "unsafe_shutdown")
        return
    if len(procs) != 2:
        report.note("readback", "no_guest")
        return
    try:
        require(identities(work) == identity, "APK changed")
        require(not work.is_symlink() and (work / "card.img").is_file()
                and not (work / "card.img").is_symlink(), "invalid image")
        readback(report, work)
        report.note("readback", "completed")
    except (Exception, SystemExit) as exc:
        report.note("readback_error", type(exc).__name__)
        report.check("execution", "FAIL", "readback_error")


def audit(report):
    try:
        ok = clean(report, "audit", keys=True)
        report.check("cleanup", "PASS" if ok else "FAIL",
                     "processes_ports_key_absent" if ok else "leak_or_unknown")
    except Exception as exc:
        report.note("audit_error", type(exc).__name__)
        report.check("cleanup", "FAIL", "audit_error")
    try:
        diagnostics(report)
    except Exception as exc:
        report.note("diagnostics_error", type(exc).__name__)
        report.check("cleanup", "FAIL", "diagnostics_error")


@contextlib.contextmanager
def guest_session(report, procs, work, identity, remaining):
    signal.alarm(remaining)
    try:
        yield
    except (Exception, SystemExit) as exc:
        report.note("guest_error", type(exc).__name__)
        report.check("execution", "FAIL", type(exc).__name__)
        raise
    finally:
        signal.alarm(0)
        finish(report, procs, work, identity)


def run(report):
    from device import Experiments
    name = os.environ["WORK"]
    require(re.fullmatch(r"storage\.[A-Za-z0-9]{8}", name), "unexpected work directory")
    work = Path(".local") / name
    require(not work.is_symlink() and (work / "card.img").is_file()
            and not (work / "card.img").is_symlink(), "invalid image")
    identity = identities(work)
    require(identity == json.loads((work / "identity.json").read_text()), "input drift")
    report.data["identity"] = identity
    for package in ("emulator", "system-images/android-36/google-tv/x86_64"):
        props = (Path(os.environ["ANDROID_HOME"]) / package / "source.properties").read_text()
        report.note(package.split("/")[0], re.search(r"^Pkg.Revision\s*=\s*([0-9.]+)", props, re.M)[1])
    require(clean(report), "existing managed state or listener")
    tv.STATE.mkdir(parents=True, exist_ok=True)
    procs = []
    remaining = int(os.environ["TDC_START"]) + 25 * 60 - int(time.time())
    require(remaining > 120, "no remaining time for launch")

    def expired(*_):
        raise RuntimeError("internal execution deadline")

    signal.signal(signal.SIGALRM, expired)
    signal.signal(signal.SIGTERM, expired)
    descendants.adopt()
    report.note("subreaper", True)
    with guest_session(report, procs, work, identity, remaining):
        procs.append(tv.start("adb", ["adb", "-L", "tcp:localhost:5037", "nodaemon", "server"]))
        for _ in range(20):
            require(procs[0].poll() is None, "ADB exited")
            if tv.listening(5037):
                break
            time.sleep(0.5)
        else:
            raise TimeoutError("ADB startup")
        guard(work)
        procs.append(tv.start("emulator", [
            "emulator", "-avd", tv.AVD, "-port", "5580", "-memory", "1536", "-cores", "2",
            "-no-snapshot", "-no-boot-anim", "-accel", "on", "-gpu", "swiftshader",
            "-no-window", "-noaudio", "-no-metrics", "-verbose", "-sdcard", str((work / "card.img").resolve())]))
        ready(report, procs, "boot")
        Experiments(report, work, identity, procs, lambda: ready(report, procs, "reboot")).run()
    require(report.data["checks"]["cleanup"][0] != "FAIL", "unsafe shutdown")
    require(report.data["checks"]["execution"][0] != "FAIL", "incomplete execution")
    report.check("execution", "PASS", "finished")


def main():
    hosted()
    action = sys.argv[1]
    folder = Path(os.environ["RUNNER_TEMP"]) / "tdc-storage-report"
    if action == "init":
        folder.mkdir(mode=0o700)
    report = Report(folder / "observations.json", action == "init")
    if action == "init":
        for key in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
            report.note(key, os.environ[key])
    elif action == "run":
        try:
            run(report)
        except (Exception, SystemExit) as exc:
            report.check("execution", "FAIL", type(exc).__name__)
            raise SystemExit("Storage experiment failed. See bounded report.") from None
    elif action == "audit":
        audit(report)
        require(report.path.stat().st_size <= 10 * 1024**2, "oversize evidence")
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("ready=yes", file=out)
            print("result=" + ("PASS" if report.passed() else "INCOMPLETE"), file=out)
        print(json.dumps(report.data["investigations"]))


if __name__ == "__main__":
    main()
