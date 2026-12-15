"""Insert evidence hooks in temporary copies, never the tracked TV app."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def generate(folder):
    src = Path(__file__).parent
    target = Path(folder)
    for name in ("entry.js", "evidence.js"):
        shutil.copyfile(src / name, target / name)
    for name in ("App.tsx", "Player.tsx"):
        text = Path("tv-app/src", name).read_text()
        text = text.replace("'../app.json'", "'../../../app.json'")
        for module in ("fixtures", "FocusButton", "playback"):
            text = text.replace(f"'./{module}'", f"'../../../src/{module}'")
        if name == "Player.tsx":
            text = """import { requireOptionalNativeModule } from 'expo';
import { event, permissionProbe, position } from './evidence';
""" + text
            for needle, replacement in (
                ("const player = useVideoPlayer(item.video,", """const source = item.video;
  const player = useVideoPlayer(source,"""),
                ("const { status } = useEvent", """useEffect(() => {
    event(source, 'source');
    permissionProbe(source, requireOptionalNativeModule('ExponentFileSystem'))
      .then(detail => event(source, detail));
  }, [player, source]);
  const { status } = useEvent"""),
                ("seek(player, delta);", """if (delta === 5) position(item.video, player, 'before');
    seek(player, delta);
    if (delta === 5) setTimeout(() => position(item.video, player, 'after'), 750);""")
            ):
                if text.count(needle) != 1:
                    raise ValueError("unexpected player source")
                text = text.replace(needle, replacement)
        (target / name).write_text(text)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="tv-app/assets/generated", prefix="storage.") as folder:
        generate(folder)
        entry = Path(folder).resolve().relative_to(Path("tv-app").resolve()) / "entry.js"
        subprocess.run(["./node_modules/.bin/expo", "export:embed", "--entry-file", entry,
                        "--platform", "android", "--dev", "false", "--max-workers", "1",
                        "--bundle-output", sys.argv[1]], cwd="tv-app", check=True, timeout=180)
