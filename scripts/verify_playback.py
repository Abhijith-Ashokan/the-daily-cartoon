"""Check the two synthetic scenes on the dedicated 720p TV test AVD."""
import subprocess as sp
import time


def video_pixels(png):
    # Exclude the controls from motion detection. Decode only app screenshots.
    frame = sp.check_output([
        "ffmpeg", "-v", "error", "-threads", "1", "-i", "pipe:0", "-filter_threads", "1",
        "-vf", "scale=160:90,crop=160:70:0:0", "-threads", "1",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"
    ], input=png, timeout=10)
    if len(frame) != 160 * 70 * 3:
        raise SystemExit("Unexpected screenshot format.")
    return frame


def changes(a, b):
    # Ignore tiny decoder variations and count clearly changed colour channels.
    return sum(abs(x - y) > 25 for x, y in zip(a, b, strict=True))


def verify_playback(device, adb, package, state):
    def foreground():
        if not any(package + "/" in line and "mCurrentFocus=" in line
                   for line in device("shell", "dumpsys", "window").splitlines()):
            raise SystemExit("TV probe lost foreground. Stopping input and capture.")

    def key(button):
        foreground()
        device("shell", "input", "keyevent", "KEYCODE_" + button)

    def shot(name):
        foreground()
        png = sp.check_output([*adb, "exec-out", "screencap", "-p"], timeout=10)
        foreground()
        frame = video_pixels(png)
        (state / f"{name}.png").write_bytes(png)
        return frame

    def home(index, name):
        # The 720p probe's yellow focus fill spans the two caption strips.
        # Sample away from the titles and test both strips, including on Back.
        for _ in range(6):
            time.sleep(0.7)
            frame = shot(name)
            focused = []
            for x in (20, 93):
                pos = 3 * (68 * 160 + x)
                red, green, blue = frame[pos:pos + 3]
                focused.append(red > 220 and green > 180 and blue < 130)
            if focused == [index == 0, index == 1]:
                return
        raise SystemExit(f"Could not confirm expected tile focus for {name}.")

    for i, name in enumerate(("bay", "night")):
        if i:
            key("DPAD_RIGHT")
        home(i, name + "-home")
        key("DPAD_CENTER")
        time.sleep(2)
        first = shot(name + "-play")
        time.sleep(1.5)
        second = shot(name + "-progress")
        # Sky is coral on the boat clip and deep blue on the train clip.
        for frame in (first, second):
            red, _, blue = frame[3 * (10 * 160 + 32):][:3]
            if (red - blue if not i else blue - red) < 30:
                raise SystemExit(f"Unexpected scene for {name}.")
        key("MEDIA_PLAY_PAUSE")
        time.sleep(1)
        paused = shot(name + "-paused")
        time.sleep(1.5)
        held = shot(name + "-held")
        moving, still = changes(first, second), changes(paused, held)
        print(f"{name}: {moving} changed channels during playback, {still} during pause")
        if moving < 100 or still > 10:
            raise SystemExit("Could not verify motion and stable pause.")
        key("BACK")
        home(i, name + "-back")
