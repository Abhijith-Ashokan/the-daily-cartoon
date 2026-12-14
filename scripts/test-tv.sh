#!/usr/bin/env bash
# The release variant is self-contained. Never start or stop a user's Metro.
set -euo pipefail
source "$(dirname "$0")/tv-env.sh"
[[ $# == 0 || ( $# == 1 && $1 == --verify ) ]] || die "Usage: ./scripts/test-tv.sh [--verify]"
if [[ ! -s "$apk" && -s "$archive/$artifact" ]]; then
  (cd "$archive" && sha256sum -c SHA256SUMS)
  apk="$archive/$artifact"
fi
check_apk "$apk" --embedded-only
export HOME="$local_dir/expo-home"
python3 scripts/tv_device.py "${1:---launch}" "$apk"
