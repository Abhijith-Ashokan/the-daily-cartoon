#!/bin/sh
# Run from any directory. Keep CPU and memory use serial on small machines.
set -eu
cd "$(dirname "$0")/.."
python3 scripts/verify_tv.py
bash -n scripts/feasibility/prepare.sh
bash -n scripts/feasibility/cloud/prepare.sh
node --check scripts/feasibility/cloud/entry.js
python3 scripts/feasibility/cloud/test_cloud.py
python3 -m py_compile scripts/feasibility/avd.py scripts/feasibility/fat_fixture.py
python3 scripts/generate_media.py
python3 scripts/feasibility/fixtures.py
node --test --test-isolation=none tv-app/tests/*.test.mts scripts/qa/smoke.test.cjs
cd tv-app
../scripts/qa/node_modules/.bin/eslint --config ../scripts/qa/eslint.config.mjs src index.ts tests
../scripts/qa/node_modules/.bin/tsc --noEmit --strict --target es2022 --module esnext --skipLibCheck src/playback.ts
echo 'Media, tests, lint and isolated playback type check passed. Native checks are separate.'
