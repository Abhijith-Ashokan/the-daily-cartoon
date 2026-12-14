#!/usr/bin/env bash
# Only release resources started by this checkout.
set -euo pipefail
source "$(dirname "$0")/tv-env.sh"
[[ $# == 0 ]] || die "Usage: ./scripts/stop-tv.sh"
export HOME="$local_dir/expo-home"
python3 scripts/tv_device.py --stop
