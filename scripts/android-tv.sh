#!/bin/sh
# CLI-only launcher for an already provisioned Android TV AVD. Never installs tools.
set -eu
cd "$(dirname "$0")/.."
export ANDROID_HOME="${ANDROID_HOME:-$PWD/.local/android-sdk}"
export ANDROID_AVD_HOME="${ANDROID_AVD_HOME:-$PWD/.local/avd}"
emulator="$ANDROID_HOME/emulator/emulator"
avd=HouseholdTV720
failed=0
if ! [ -c /dev/kvm ] || ! [ -r /dev/kvm ] || ! [ -w /dev/kvm ]; then
  echo 'KVM device unavailable or inaccessible to this user.' >&2
  failed=1
fi
if ! [ -x "$emulator" ]; then
  echo 'Android emulator executable missing.' >&2
  failed=1
else
  "$emulator" -accel-check || failed=1
  "$emulator" -list-avds | grep -Fxq "$avd" || { echo "Missing $avd AVD." >&2; failed=1; }
fi
free_mib=$(awk '/^MemAvailable:/ {print int($2/1024)}' /proc/meminfo)
echo "Host memory available: $free_mib MiB"
# Local operating margin for a 1536 MiB guest plus Metro and host processes.
if [ "$free_mib" -lt 3072 ]; then
  echo 'Low headroom. Close heavy apps or use a physical TV.' >&2
  failed=1
fi
[ "$failed" -eq 0 ] || exit 1
case "${1:---check}" in
  --check) echo 'Prerequisites present. No emulator launched.' ;;
  --start) exec "$emulator" -avd "$avd" -memory 1536 -cores 2 -no-snapshot -accel on -gpu auto ;;
  *) echo 'Usage: android-tv.sh [--check|--start]' >&2; exit 2 ;;
esac
