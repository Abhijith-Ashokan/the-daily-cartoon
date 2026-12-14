# Shared by the Linux TV workflow. Source from Bash with strict mode enabled.
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
local_dir="$root/.local"
state="$local_dir/tv-run"
mkdir -p "$state"
die() { echo "TV: $*" >&2; exit 1; }

# Prefer the existing project toolchain. Never install or change a host SDK.
if [[ -x "$local_dir/android-sdk/platform-tools/adb" ]]; then
  export ANDROID_HOME="$local_dir/android-sdk"
fi
export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$local_dir/android-sdk}}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_USER_HOME="$local_dir/android-user" ANDROID_AVD_HOME="$local_dir/avd"
export GRADLE_USER_HOME="$local_dir/gradle"
export XDG_DATA_HOME="$local_dir/data" XDG_CACHE_HOME="$local_dir/cache"
export EXPO_NO_TELEMETRY=1
if [[ -x "$local_dir/jdk17/bin/java" ]]; then
  export JAVA_HOME="$local_dir/jdk17"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
runtime="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node"
if [[ -x "$runtime/bin/node" ]]; then export PATH="$runtime/bin:$PATH"; fi
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/build-tools/37.0.0:$local_dir/bin:$root/.venv/bin:$PATH"
apk="$root/tv-app/android/app/build/outputs/apk/release/app-release.apk"
archive="$root/builds/v0.0.1/android-tv"
artifact=the-daily-cartoon-v0.0.1-x86_64.apk

# One Gradle job or emulator startup at a time, including across terminals.
exec 9>"$state/operation.lock"
flock -n 9 || die "Another TV workflow command is active."
port_in_use() { ss -H -ltn "sport = :$1" | grep -q .; }
check_apk() {
  [[ -s "$1" ]] || die "Missing standalone APK. Run ./scripts/build-tv.sh first."
  apksigner verify "$1"
  python3 "$root/scripts/verify_apk.py" "$@"
}
