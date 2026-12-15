#!/usr/bin/env bash
# Build test-only inputs outside the app. No Gradle changes, downloads or installs.
set -euo pipefail
source "$(dirname "$0")/../tv-env.sh"
if port_in_use 5580 || [[ -e "$state/emulator" ]]; then die "AVD busy"; fi
(( $(awk '/MemAvailable/ {print $2}' /proc/meminfo) >= 2097152 )) || die "Low memory"
[[ "$(node -v)" == "v$(cat tv-app/.node-version)" ]] || die "Use pinned Node"
(cd "$archive" && sha256sum -c SHA256SUMS)
check_apk "$archive/$artifact"
src="$root/scripts/feasibility"
out=$(mktemp -d "$local_dir/phase-a.XXXXXXXX")
export HOME="$local_dir/expo-home" CI=1 NODE_ENV=production EXPO_OFFLINE=1 EXPO_NO_DOTENV=1
export JAVA_TOOL_OPTIONS="-Duser.home=$HOME -XX:ActiveProcessorCount=2 -Xmx512m"
sdk="$ANDROID_HOME/platforms/android-37.0/android.jar"
mkdir "$out/classes" "$out/assets"
javac --release 11 -classpath "$sdk" -d "$out/classes" "$src/Spike.java"
d8 --lib "$sdk" --min-api 36 --output "$out" "$out"/classes/local/tdc/spike/*.class
aapt2 link -I "$sdk" --manifest "$src/AndroidManifest.xml" --min-sdk-version 36 \
  --target-sdk-version 36 -o "$out/probe.zip"
(cd "$out" && zip -q probe.zip classes.dex)
aapt2 link -I "$sdk" --manifest "$src/ObserverManifest.xml" --min-sdk-version 36 \
  --target-sdk-version 36 -o "$out/observer.zip"
(cd "$out" && zip -q observer.zip classes.dex)
# Change only the first synthetic source in an isolated JS bundle. Keep Metro
# resolution in the project root and write nothing to the native project.
(
  cd tv-app
  entry=$(mktemp assets/generated/entry.XXXXXXXX.js)
  trap 'unlink "$entry"' EXIT
  cat > "$entry" <<'JS'
import { lineup } from '../../src/fixtures';
import { registerRootComponent } from 'expo';
import App from '../../src/App';
lineup[0].video = { uri: 'content://local.tdc.spike.clip/bay.mp4', useCaching: false };
registerRootComponent(App);
JS
  ./node_modules/.bin/expo export:embed --entry-file "$entry" --platform android --dev false \
    --max-workers 1 --bundle-output "$out/assets/index.android.bundle"
)
(
  cd "$out"
  cp "$archive/$artifact" player.zip
  zip -q -0 player.zip assets/index.android.bundle
  for name in probe observer player; do
    zipalign -P 16 4 "$name.zip" "$name.aligned"
    # Public Android template debug key only.
    printf '%s\n' android | apksigner sign --ks "$root/tv-app/android/app/debug.keystore" \
      --ks-pass stdin --out "$name.apk" "$name.aligned"
    apksigner verify "$name.apk"
  done
  mksdcard 256M card.img
  file card.img
)
echo "Prepared $(basename "$out")"
