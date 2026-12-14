#!/bin/sh
# Install and verify the actual TV package separately from the offline QA suite.
set -eu
cd "$(dirname "$0")/.."
root=$PWD
export EXPO_NO_TELEMETRY=1
export XDG_DATA_HOME="$root/.local/data" XDG_CACHE_HOME="$root/.local/cache"
runtime="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node"
if [ -x "$runtime/bin/node" ] && [ "$("$runtime/bin/node" --version)" = "v$(cat tv-app/.node-version)" ]; then
  export PATH="$runtime/bin:$PATH"
fi
if ! command -v pnpm >/dev/null && [ -x "$root/.local/bin/pnpm" ]; then
  export PATH="$root/.local/bin:$PATH"
fi

cd tv-app
node --version
pnpm --version
python3 ../scripts/verify_tv.py
if [ -f pnpm-lock.yaml ]; then
  pnpm install --frozen-lockfile
else
  pnpm install --no-frozen-lockfile
fi
python3 ../scripts/verify_tv.py --installed
python3 ../scripts/generate_media.py
pnpm run typecheck
(
  # Keep the Expo CLI cache local without changing HOME for the pnpm launcher.
  export HOME="$root/.local/expo-home" CI=1
  mkdir -p "$HOME"
  ./node_modules/.bin/expo config --type public
  ./node_modules/.bin/expo install --check
)

# Use an empty sibling of the tool caches, never delete an existing install.
clean=$(mktemp -d "$root/.local/verify-app.XXXXXXXX")
trap 'rm -rf -- "$clean"' EXIT
cp package.json pnpm-lock.yaml tsconfig.json app.json index.ts "$clean/"
cp -R src assets tests "$clean/"
(
  cd "$clean"
  pnpm install --frozen-lockfile
  cmp "$root/tv-app/pnpm-lock.yaml" pnpm-lock.yaml
  pnpm run typecheck
  node --test --test-isolation=none tests/*.test.mts
)
echo 'TV dependency, lockfile and TypeScript checks passed. Device tests are separate.'
