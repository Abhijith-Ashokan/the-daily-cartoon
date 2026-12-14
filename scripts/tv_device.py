"""Manage this checkout's Google TV emulator and check real, embedded playback."""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

STATE = Path(".local/tv-run")
AVD = "HouseholdTV720"
APP = "local.household.tvprobe"
PORT = 5580
ADB = ["adb"]
os.environ.pop("ANDROID_SERIAL", None)
os.environ.update(ADB_SERVER_SOCKET="tcp:localhost:5041", ANDROID_ADB_SERVER_PORT="5041")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def output(*args, timeout=15):
    return sp.check_output(args, timeout=timeout, text=True).strip()


def listening(port):
    return bool(output("ss", "-H", "-ltn", f"sport = :{port}"))


def start(name, command):
    # Record process identity as well as PID so stale state cannot stop another run.
    with (STATE / f"{name}.log").open("ab") as log:
        proc = sp.Popen(command, start_new_session=True, stdin=sp.DEVNULL,
                        stdout=log, stderr=sp.STDOUT)
    (STATE / name).write_text(str(proc.pid))
    return proc


def owned(name):
    marker = STATE / name
    if not marker.exists():
        return False
    pid = int(marker.read_text())
    try:
        if (Path(f"/proc/{pid}/fd/1")).samefile(STATE / f"{name}.log"):
            return True
    except FileNotFoundError:
        pass
    return False


def device(serial, *args, timeout=15):
    return output(*ADB, "-s", serial, *args, timeout=timeout)


def matches(serial):
    return device(serial, "emu", "avd", "name").splitlines()[0] == AVD


def stop():
    serial = f"emulator-{PORT}"
    if owned("emulator"):
        require(listening(5041) and matches(serial), "Cannot confirm managed AVD identity.")
        device(serial, "emu", "kill")
        for _ in range(30):
            if not listening(PORT):
                break
            time.sleep(1)
        require(not listening(PORT), "Emulator is still stopping.")
        (STATE / "emulator").unlink(missing_ok=True)
        print("Stopped managed Google TV emulator.")
    if owned("adb") and listening(5041):
        devices = output(*ADB, "devices").splitlines()[1:]
        if not devices:
            output(*ADB, "kill-server")
            (STATE / "adb").unlink(missing_ok=True)
            print("Stopped dedicated ADB server.")
    for name in ("adb", "emulator"):
        if not owned(name):
            (STATE / name).unlink(missing_ok=True)


def connect(headless):
    if not listening(5041):
        start("adb", ["adb", "-L", "tcp:localhost:5041", "nodaemon", "server"])
        time.sleep(1)
        require(listening(5041), "Dedicated ADB failed to start.")
    # Allow discovery before choosing a device. Never target a phone or another AVD.
    time.sleep(1)
    for line in output(*ADB, "devices").splitlines()[1:]:
        fields = line.split()
        if len(fields) >= 2 and fields[0].startswith("emulator-") and fields[1] == "device":
            if matches(fields[0]):
                print("Reusing the dedicated TV AVD.")
                return fields[0]
    require(not listening(PORT) and not listening(PORT + 1) and not owned("emulator"),
            "The TV port or AVD is busy. Check the existing instance.")
    require(sp.call(["./scripts/android-tv.sh", "--check"]) == 0, "TV preflight failed.")
    command = ["emulator", "-avd", AVD, "-port", str(PORT), "-memory", "1536",
               "-cores", "2", "-no-snapshot", "-no-boot-anim", "-accel", "on", "-gpu", "auto"]
    if headless:
        command.append("-no-window")
    proc = start("emulator", command)
    serial = f"emulator-{PORT}"
    for _ in range(120):
        require(proc.poll() is None, "AVD stopped. Inspect .local/tv-run/emulator.log.")
        if f"{serial}\tdevice" in output(*ADB, "devices"):
            if device(serial, "shell", "getprop", "sys.boot_completed") == "1":
                require(matches(serial), "Unexpected emulator identity.")
                return serial
        time.sleep(1)
    raise SystemExit("TV boot timed out. Use scripts/stop-tv.sh after checking the log.")


def installed_hash(serial):
    paths = device(serial, "shell", "pm", "list", "packages", "-f", APP).splitlines()
    paths = [line.removesuffix("=" + APP) for line in paths if line.endswith("=" + APP)]
    if not paths:
        return None
    path = paths[0].removeprefix("package:")
    require(re.fullmatch(r"/data/app/[\w./=~+-]+/base\.apk", path), "Unexpected package path.")
    return device(serial, "shell", "sha256sum", path).split()[0]


def verify_offline(serial):
    require(not listening(8081), "Stop Metro on port 8081 before verification.")
    require("tcp:8081" not in device(serial, "reverse", "--list"), "Remove the old Metro reverse first.")


def launch(serial, apk, verify):
    features = device(serial, "shell", "pm", "list", "features")
    require("feature:android.software.leanback" in features, "Expected a TV system image.")
    require(device(serial, "shell", "getprop", "ro.product.cpu.abi") == "x86_64", "Wrong ABI.")
    if verify:
        verify_offline(serial)
    digest = sha256(apk.read_bytes()).hexdigest()
    if installed_hash(serial) != digest:
        device(serial, "install", "-r", str(apk), timeout=120)
        require(installed_hash(serial) == digest, "Installed APK checksum mismatch.")
        print("Installed and verified the standalone APK.")
    else:
        print("Installed APK already matches.")
    result = device(serial, "shell", "am", "start", "-S", "-W", "-n", APP + "/.MainActivity",
                    timeout=45)
    require("Status: ok" in result, "Activity failed to start.")
    if verify:
        from verify_playback import verify_playback
        verify_playback(lambda *args: device(serial, *args), [*ADB, "-s", serial], APP, STATE)
        verify_offline(serial)
        require(sha256(apk.read_bytes()).hexdigest() == digest, "APK changed during verification.")
        print(f"PASS Metro-independent playback, SHA-256 {digest}")
    else:
        print("TV probe started. Run ./scripts/stop-tv.sh when finished.")


if __name__ == "__main__":
    if sys.argv[1] == "--stop":
        stop()
    else:
        verify = sys.argv[1] == "--verify"
        if verify:
            require(not listening(8081), "Stop Metro before running --verify.")
        was_running = owned("emulator")
        succeeded = False
        try:
            target = connect(verify or not os.environ.get("DISPLAY"))
            launch(target, Path(sys.argv[2]), verify)
            succeeded = True
        finally:
            if (verify or not succeeded) and not was_running:
                stop()
