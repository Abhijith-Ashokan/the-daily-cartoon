"""Generate two original moving 16:9 scenes using FFmpeg with librsvg."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tv-app/assets/generated"
DURATION = 18
FF = ["ffmpeg", "-nostdin", "-v", "error", "-filter_complex_threads", "1"]


def svg(body, width=960, height=540):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
            + body + '</svg>')


def sky(top, horizon, sun, x, y):
    return f"""
    <defs><linearGradient id="sky" x2="0%" y2="100%">
    <stop stop-color="#{top}"/><stop offset="1" stop-color="#{horizon}"/>
    </linearGradient></defs>
    <rect width="960" height="540" fill="url(#sky)"/>
    <circle cx="{x}" cy="{y}" r="112" fill="#{sun}" opacity=".13"/>
    <circle cx="{x}" cy="{y}" r="88" fill="#{sun}"/>"""


def bay():
    background = sky("FF837B", "FFE7A3", "FFF4BD", 690, 188) + """
    <path d="M0 250Q100 135 240 246T570 276L960 250V400H0" fill="#CB6473"/>
    <path d="M0 290Q120 235 220 296Q360 356 600 295T960 240V400H0" fill="#8A547E"/>
    <path d="M0 326H960V540H0" fill="#11899A"/>
    <path d="M0 430Q150 380 370 436T960 409V540H0" fill="#096681"/>
    <path d="M0 500Q240 540 500 485T960 490V540H0" fill="#134562"/>
    <path d="M180 110q18 -8 34 8q12 -23 34 -20M250 145q12 -6 22 6q9 -17 22 -13"
          stroke="#75446D" stroke-width="6" fill="none" stroke-linecap="round"/>"""
    for i in range(25):
        x, y = (i * 197) % 894, 337 + (i * 31) % 188
        background += f'<rect x="{x}" y="{y}" width="54" height="5" rx="3" fill="#98EEE2" opacity=".58"/>'
    boat = """
    <path d="M113 12V202" stroke="#293452" stroke-width="8"/>
    <path d="M116 9l51 11 -51 16" fill="#EF434C"/>
    <path d="M101 42L19 173H101" fill="#FFD65D"/>
    <path d="M124 44Q208 112 209 173H124" fill="#FFFCE7"/>
    <path d="M4 187H230L195 225H37" fill="#D83551"/>
    <path d="M4 187H230L219 199H14" fill="#FFFAE3"/>
    <path d="M5 225H229" stroke="#CBFFF1" stroke-width="8" stroke-linecap="round"/>"""
    return svg(background), svg(boat, 240, 240), "142+4*sin(2*t)", 523


def night():
    background = sky("23215C", "9960C1", "FFE6A5", 242, 154)
    for i in range(43):
        x, y = (i * 139 + 20) % 956, 18 + (i * 41) % 213
        background += f'<path d="M{x} {y}l2 6 5 2 -5 2 -2 6 -2 -6 -5 -2 5 -2" fill="#FFF7C6"/>'
    background += """
    <path d="M0 366L203 232L360 360L682 177L960 355V540H0" fill="#443778"/>
    <path d="M0 287L385 415L941 225L960 245V540H0" fill="#282758"/>
    <path d="M0 390H960V540H0" fill="#14193D"/>
    <path d="M0 389H960" stroke="#ADA1DF" stroke-width="8"/>"""
    for x in range(0, 960, 120):
        background += f'<path d="M{x+14} 540v-64a46 46 0 0 1 92 0v64" fill="#37336D"/>'
    train = """
    <rect x="5" y="146" width="226" height="71" rx="18" fill="#F36A55"/>
    <path d="M13 146H162V92H217V146" fill="#EF555E"/>
    <rect x="153" y="82" width="73" height="14" rx="6" fill="#FCD566"/>
    <path d="M5 191H231" stroke="#FFBE4B" stroke-width="10"/>
    <rect x="172" y="106" width="33" height="34" rx="5" fill="#FFF2BA"/>"""
    for x in [18, 54, 90, 126]:
        train += f'<rect x="{x}" y="157" width="24" height="20" rx="4" fill="#FFF2BA"/>'
    for x in [38, 84, 150, 196]:
        train += f'<circle cx="{x}" cy="217" r="15" fill="#25224C" stroke="#B8AAE1" stroke-width="6"/>'
    return svg(background), svg(train, 240, 240), "150", 392


def verify(path):
    meta = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path
    ]))
    video, audio = meta["streams"]
    if not (video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"
            and (video["width"], video["height"]) == (960, 540)
            and audio["codec_name"] == "aac" and audio["sample_rate"] == "48000"
            and abs(float(meta["format"]["duration"]) - DURATION) < 0.1):
        raise ValueError(f"Unexpected media format in {path.name}")
    subprocess.run([*FF, "-xerror", "-threads", "1", "-i", path, "-f", "null", "-"], check=True)
    print(f"{path.name}: H.264 960x540 yuv420p + AAC 48 kHz, {DURATION}s, full decode OK")


def generate(name, scene, folder):
    background, subject, y, pitch = scene()
    for layer, drawing in (("sky", background), ("subject", subject)):
        source = folder / f"{name}-{layer}.svg"
        source.write_text(drawing)
        subprocess.run([*FF, "-i", source, "-frames:v", "1", "-threads", "1",
                        folder / f"{name}-{layer}.png"], check=True)
    video = folder / f"{name}.mp4"
    subprocess.run([
        *FF, "-loop", "1", "-framerate", "24", "-i", folder / f"{name}-sky.png",
        "-i", folder / f"{name}-subject.png", "-f", "lavfi", "-i",
        f"sine=frequency={pitch}:sample_rate=48000:duration={DURATION}",
        "-filter_complex", f"[0:v][1:v]overlay=x='40+35*t':y='{y}'",
        "-af", "volume=0.25,tremolo=f=2:d=0.95,afade=t=out:st=17:d=1",
        "-t", str(DURATION), "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
        "-g", "24", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac",
        "-b:a", "96k", "-movflags", "+faststart", video
    ], check=True)
    verify(video)
    subprocess.run([*FF, "-ss", "9", "-i", video, "-frames:v", "1",
                    "-threads", "1", folder / f"{name}.jpg"], check=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        folder = Path(tmp)
        for name, scene in (("bay", bay), ("night", night)):
            generate(name, scene, folder)
        for pattern in ("*.jpg", "*.mp4"):
            for file in folder.glob(pattern):
                file.replace(OUT / file.name)
