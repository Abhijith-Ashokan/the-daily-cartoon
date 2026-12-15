"""One disposable, headless run on the repository's Google TV AVD only."""
import hashlib
from pathlib import Path
import re
import socket
import subprocess as sp
import sys
import time

sys.path.insert(0, "scripts")
import tv_device as tv
from verify_playback import changes, video_pixels

SERIAL = "emulator-5580"
PROBE = "local.tdc.spike"
OBSERVER = "local.tdc.observer"
require = tv.require


def adb(*args, **kwargs):
    return tv.device(SERIAL, *args, **kwargs)


def shell(*args):
    return adb("shell", *args)


def activity(action):
    out = shell("am", "start", "-W", "-n", PROBE + "/.Spike", "-a", action)
    require("Status: ok" in out, "probe activity failed")
    time.sleep(0.6)


def exchange(port, token, expect, path="/fixture", repeats=1, bad=False, cut=False, declared=None):
    data = Path("tv-app/assets/generated/bay.mp4").read_bytes()
    h = hashlib.sha256()
    for _ in range(repeats):
        h.update(data)
    sha = "0" * 64 if bad else h.hexdigest()
    length = declared or len(data) * repeats
    with socket.create_connection(("127.0.0.1", port), timeout=12) as client:
        client.sendall((f"PUT {path} HTTP/1.1\r\nHost: localhost\r\nAuthorization: Bearer {token}\r\n"
                        f"Content-Length: {length}\r\nX-SHA256: {sha}\r\n\r\n").encode())
        if expect not in (403, 404, 413):
            if cut:
                client.sendall(data[:4096])
                time.sleep(0.5)
                print("disconnect after 4096 bytes")
                return
            else:
                for _ in range(repeats):
                    client.sendall(data)
        reply = client.makefile("rb").readline(128)
        require(reply.startswith(f"HTTP/1.1 {expect} ".encode()), f"Expected HTTP {expect}")
        print("HTTP", expect, "declared bytes", length, "cut", cut)


def transfer():
    activity("receive")
    token = shell("run-as", PROBE, "cat", "files/session")
    require(re.fullmatch("[0-9a-f-]{36}", token), "session not started")
    port = int(adb("forward", "tcp:0", "tcp:18452"))
    try:
        exchange(port, "invalid", 403)
        exchange(port, token, 404, path="/../outside")
        exchange(port, token, 413, declared=50000000)
        exchange(port, token, None, cut=True)
        time.sleep(0.5)
        exchange(port, token, 422, bad=True)
        exchange(port, token, 201)
        exchange(port, token, 409)
        exchange(port, token, 201, repeats=60)
        # Keep a write open while moving the receiver out of the foreground.
        with socket.create_connection(("127.0.0.1", port), timeout=5) as client:
            client.sendall(("PUT /fixture HTTP/1.1\r\nHost: localhost\r\n"
                            f"Authorization: Bearer {token}\r\nContent-Length: 500000\r\n"
                            f"X-SHA256: {'0'*64}\r\n\r\nx").encode())
            time.sleep(0.3)
            activity("grant")
            try:
                require(not client.recv(1), "expected shutdown without response")
            except ConnectionResetError:
                pass
            print("lifecycle closed active write")
        with socket.create_connection(("127.0.0.1", port), timeout=5) as client:
            try:
                client.sendall(b"GET / HTTP/1.1\r\n\r\n")
                require(not client.recv(1), "listener remained active")
            except ConnectionResetError:
                pass
            print("listener unavailable through ADB after stop")
    finally:
        adb("forward", "--remove", f"tcp:{port}")


def playback(out):
    def foreground():
        require(any(tv.APP + "/" in line and "mCurrentFocus=" in line
                    for line in shell("dumpsys", "window").splitlines()), "player lost foreground")

    def key(button):
        foreground()
        shell("input", "keyevent", "KEYCODE_" + button)

    def shot(name):
        foreground()
        png = sp.check_output(["adb", "-s", SERIAL, "exec-out", "screencap", "-p"], timeout=10)
        foreground()
        (out / (name + ".png")).write_bytes(png)
        return video_pixels(png)

    def launch():
        tv.verify_offline(SERIAL)
        result = shell("am", "start", "-W", "-n", tv.APP + "/.MainActivity")
        require("Status: ok" in result, "player launch failed")
        time.sleep(3)
        key("DPAD_CENTER")
        time.sleep(3)

    launch()
    for _ in range(6):
        first = shot("playing")
        if first[3 * (10 * 160 + 32)] > 150:
            break
        time.sleep(1)
    time.sleep(1.5)
    delta = changes(first, shot("later"))
    key("MEDIA_PLAY_PAUSE")
    time.sleep(1)
    paused = shot("pause")
    time.sleep(1.5)
    hold = changes(paused, shot("held"))
    print("URI motion", delta, "pause", hold)
    require(delta >= 100 and hold <= 10, "motion/pause inconclusive")
    key("DPAD_RIGHT")
    key("DPAD_CENTER")
    time.sleep(1)
    jump = changes(paused, shot("seek"))
    key("MEDIA_PLAY_PAUSE")
    time.sleep(1)
    resume = shot("resume")
    time.sleep(1)
    progress = changes(resume, shot("progress"))
    print("URI seek", jump, "resume", progress)
    require(jump >= 100 and progress >= 100, "seek/resume inconclusive")
    key("BACK")
    time.sleep(1)
    shot("back")
    shell("am", "force-stop", tv.APP)
    activity("revoke")
    launch()
    time.sleep(7)
    shot("denied")
    key("BACK")
    time.sleep(1)
    shot("return")
    tv.verify_offline(SERIAL)


def recovery():
    # Discard all process state, retaining only this app's private fixture references.
    shell("am", "force-stop", PROBE)
    require(PROBE not in shell("ps", "-A", "-o", "NAME").splitlines(), "helper still running")
    activity("restart")
    # Only the single synthetic SD image on our read-only emulator. No USB passthrough.
    public = shell("sm", "list-volumes", "public").splitlines()
    require(len(public) == 1 and len(shell("sm", "list-disks").splitlines()) == 1, "unexpected volume count")
    volume = public[0].split()[0]
    require(re.fullmatch(r"public:[0-9]+,[0-9]+", volume) and " mounted " in public[0], "unexpected SD")
    activity("hold")
    require("open stage synced=65536" in adb("logcat", "-d", "TDCSpike:I", "*:S"),
            "expected one durable stage chunk before eject")
    for command, state in (("unmount", "unmounted"), ("mount", "mounted")):
        adb("shell", "sm", command, volume, timeout=60)
        for _ in range(60):
            if volume + " " + state + " " in shell("sm", "list-volumes", "public"):
                break
            time.sleep(0.5)
        else:
            sys.exit("SD " + command + " inconclusive")
        print("virtual SD", state)
        activity("inspect")
        activity("detached" if command == "unmount" else "remount")
    activity("observe")
    time.sleep(1)


def single_item_access(out, proc):
    """Only newly installed synthetic helpers in this session's ephemeral guest."""
    def observe(action):
        response = shell("am", "start", "-W", "-n", OBSERVER + "/local.tdc.spike.Spike\\$Observer",
                         "-a", action)
        require("Status: ok" in response, "observer launch failed")
        time.sleep(1)

    def reinstall(package, source):
        require(package in (OBSERVER, PROBE) and proc.poll() is None and tv.owned("emulator")
                and tv.matches(SERIAL), "unexpected fixture target")
        path = shell("pm", "path", package).removeprefix("package:")
        require(re.fullmatch(r"/data/app/[\w./=~+-]+/base\.apk", path), "unexpected helper APK path")
        require(shell("sha256sum", path).split()[0] == hashlib.sha256(source.read_bytes()).hexdigest(),
                "helper differs from this test build")
        require(adb("uninstall", package, timeout=60) == "Success", "fixture removal failed")
        require("Success" in adb("install", str(source), timeout=90), "fixture reinstall failed")
        print("reinstalled test helper", package)

    activity("offer")
    time.sleep(1)
    shell("am", "force-stop", OBSERVER)
    observe("grantRestart")
    reinstall(OBSERVER, out / "observer.apk")
    activity("afterInstall")
    time.sleep(1)
    reinstall(PROBE, out / "probe.apk")
    observe("returnRefs")
    time.sleep(1)


def run(out):
    for port in (5041, 5580, 5581, 8081):
        require(not tv.listening(port), f"busy port {port}")
    require(not tv.owned("adb") and not tv.owned("emulator"), "existing TV run")
    sp.run(["./scripts/android-tv.sh", "--check"], check=True)
    tv.start("adb", ["adb", "-L", "tcp:localhost:5041", "nodaemon", "server"])
    time.sleep(1)
    require(tv.owned("adb") and tv.listening(5041), "ADB unavailable")
    proc = tv.start("emulator", [
        "emulator", "-avd", tv.AVD, "-port", "5580", "-memory", "1536", "-cores", "2",
        "-no-snapshot", "-no-boot-anim", "-accel", "on", "-gpu", "auto", "-no-window",
        "-read-only", "-sdcard", str((out / "card.img").resolve())])
    for _ in range(150):
        require(proc.poll() is None, "emulator exited")
        if SERIAL + "\tdevice" in tv.output("adb", "devices") and shell("getprop", "sys.boot_completed") == "1":
            break
        time.sleep(1)
    else:
        sys.exit("boot timed out")
    require(tv.matches(SERIAL) and "feature:android.software.leanback" in shell("pm", "list", "features")
            and shell("getprop", "ro.build.version.sdk") == "36", "unexpected TV image")
    tv.verify_offline(SERIAL)
    print("API 36 TV, disks", len(shell("sm", "list-disks").splitlines()))
    for _ in range(12):
        volumes = shell("sm", "list-volumes", "all")
        if re.search(r"public:\S+ mounted ", volumes):
            break
        time.sleep(1)
    for line in volumes.splitlines():
        print("volume", line.split(":")[0].split()[0], line.split()[1])
    for action in ("OPEN_DOCUMENT_TREE", "OPEN_DOCUMENT", "CREATE_DOCUMENT"):
        print(action, shell("cmd", "package", "resolve-activity", "--brief", "-a",
                            "android.intent.action." + action, *([] if action.endswith("TREE") else ["-t", "video/mp4"])))
    for package in ("documentsui", "externalstorage", "providers.media"):
        print(package, shell("pm", "list", "packages", package))
    for action, mime in (("android.intent.action.GET_CONTENT", "video/mp4"),
                         ("android.provider.action.PICK_IMAGES", "video/*")):
        print(action, shell("cmd", "package", "resolve-activity", "--brief", "-a", action, "-t", mime))
    for package in (PROBE, OBSERVER):
        require("package:" + package not in shell("pm", "list", "packages", "-u", package).splitlines(),
                "refusing to replace a pre-existing helper")
    for name in ("probe", "observer", "player"):
        require("Success" in adb("install", "-r", str(out / (name + ".apk")), timeout=90), "install failed")
    try:
        activity("tree")
        time.sleep(1)
        focus = shell("dumpsys", "window")
        print("probe regained focus after tree", any("mCurrentFocus=" in l and PROBE + "/" in l for l in focus.splitlines()))
        activity("inspect")
        transfer()
        activity("media")
        try:
            playback(out)
        finally:
            recovery()
        single_item_access(out, proc)
    finally:
        log = adb("logcat", "-d", "-v", "brief", "TDCSpike:I", "*:S")
        print(log)
        pid = shell("pidof", tv.APP, "||", "true")
        if pid.isdigit():
            errors = adb("logcat", "-d", "--pid=" + pid, "*:W")
            print("causes", sorted(set(re.findall(r"Caused by: ([A-Za-z0-9.$_]+)", errors))))
            for kind in ("SecurityException", "FileNotFoundException", "Permission Denial",
                         "ExoPlaybackException", "NullPointerException", "IllegalStateException"):
                if kind in errors:
                    print("player log contains", kind)
    for marker in ("sink removable=true", "MediaStore updated=1 renamed and moved=true",
                   "remounted partial bytes=65536 ready count=2", "grantRestart persisted=",
                   "afterInstall persisted=0", "afterInstall video unavailable",
                   "reinstalled owner cached rows=0", "ownerReinstalled video "):
        require(marker in log, "Missing AVD evidence: " + marker)
    for label in ("video", "downloadsJson", "downloadsVideo", "moviesJson"):
        if label != "video" and label + " write failed " in log:
            print("unsupported write:", label)
            continue
        if label != "video":
            require(label + " expected folder=true" in log, "unexpected placement for " + label)
        for marker in (f"restart {label} digest=true", f"detached {label} unavailable",
                       f"remount {label} digest=true", f"observer {label} unavailable"):
            require(marker in log, "Missing AVD evidence: " + marker)


if __name__ == "__main__":
    require(len(sys.argv) == 2 and re.fullmatch(r"phase-a\.[a-zA-Z0-9]{8}", sys.argv[1]), "expected prepare.sh output name")
    work = Path(".local") / sys.argv[1]
    require(all((work / f).is_file() for f in ("card.img", "probe.apk", "observer.apk", "player.apk")),
            "missing probe inputs")
    require(not tv.owned("emulator") and not tv.owned("adb"), "stop existing test first")
    try:
        run(work)
    finally:
        tv.stop()
        if tv.owned("adb"):
            time.sleep(2)
            tv.stop()
