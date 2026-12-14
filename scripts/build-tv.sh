#!/usr/bin/env bash
# Build the embedded, debug-key-signed release variant for local TV testing.
set -euo pipefail
source "$(dirname "$0")/tv-env.sh"
[[ $# == 0 ]] || die "Usage: ./scripts/build-tv.sh"
if port_in_use 5580 || [[ -e "$state/emulator" ]]; then
  die "Stop the TV emulator before building. Use ./scripts/stop-tv.sh for a managed run."
fi
available=$(awk '/^MemAvailable:/ {print int($2/1024)}' /proc/meminfo)
(( available >= 2048 )) || die "Less than 2 GiB available for the serial build."
[[ -x "$ANDROID_HOME/build-tools/37.0.0/apksigner" ]] || die "See docs/ENVIRONMENT.md for the Android SDK."
[[ $(node -v) == "v$(cat tv-app/.node-version)" ]] || die "Use the pinned Node version."
[[ -x tv-app/android/gradlew ]] || die "Generate the Android target per docs/ENVIRONMENT.md."
if [[ ! -x tv-app/node_modules/.bin/expo ]]; then
  (cd tv-app && pnpm install --frozen-lockfile)
fi
python3 scripts/verify_tv.py --installed --android
# Only use the two original synthetic fixtures. Generation is local and deterministic.
python3 scripts/generate_media.py
export HOME="$local_dir/expo-home" CI=1 NODE_ENV=production EXPO_OFFLINE=1
export EXPO_NO_DOTENV=1 EXPO_PUBLIC_EMPTY_LINEUP=0
export CMAKE_BUILD_PARALLEL_LEVEL=1 CMAKE_VERSION=3.30.5
export JAVA_TOOL_OPTIONS="-Duser.home=$HOME -XX:ActiveProcessorCount=2"
mkdir -p "$HOME"
# Keep the release bundler serial without editing the generated Android tree.
cat > "$state/bundle.gradle" <<'GRADLE'
beforeProject { project ->
    project.pluginManager.withPlugin("com.facebook.react") {
        project.extensions.getByName("react").extraPackagerArgs.addAll(["--max-workers", "1"])
    }
}
GRADLE
(
  cd tv-app/android
  ./gradlew --init-script "$state/bundle.gradle" --no-daemon --no-parallel --max-workers=1 \
    -Dorg.gradle.jvmargs="-Xmx1152m -XX:MaxMetaspaceSize=448m -XX:+UseSerialGC" \
    -Pkotlin.compiler.execution.strategy=in-process -PreactNativeArchitectures=x86_64 \
    -Pandroid.enableMinifyInReleaseBuilds=false :app:assembleRelease
)
check_apk "$apk"
sha256sum "$apk"
echo "Local test build ready. Run ./scripts/test-tv.sh --verify before archiving."
