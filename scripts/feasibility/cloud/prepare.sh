#!/usr/bin/env bash
# No launch or device access. Input must be the exact original accepted archive.
set -euo pipefail
umask 077
src="$PWD/scripts/feasibility/cloud"
mkdir -p .local
out=$(mktemp -d "$PWD/.local/storage.XXXXXXXX")
echo "Preparing $(basename "$out")"
python3 "$src/inputs.py" "$out" "${1:?accepted archive required}"
apksigner verify "$out/base.apk"
python3 scripts/verify_apk.py "$out/base.apk" --embedded-only
test "$(node -v)" = "v$(cat tv-app/.node-version)"
export HOME="$out/home" CI=1 NODE_ENV=production EXPO_OFFLINE=1 EXPO_NO_TELEMETRY=1 EXPO_NO_DOTENV=1
mkdir "$HOME" "$out/classes" "$out/assets" "$out/test"
export JAVA_TOOL_OPTIONS="-Duser.home=$HOME -XX:ActiveProcessorCount=2 -Xmx512m"
sdk="$ANDROID_HOME/platforms/android-37.0/android.jar"
javac --release 11 -d "$out/test" "$src"/Transaction{,Test}.java
java -cp "$out/test" local.tdc.storage.TransactionTest "$out"
javac --release 11 -classpath "$sdk" -d "$out/classes" "$src"/{Transaction,Probe}.java
d8 --lib "$sdk" --min-api 36 --output "$out" "$out"/classes/local/tdc/storage/*.class
cp "$out"/{bay,night}.mp4 "$out/assets/"
for name in owner reader; do
  sed "s/package=\"local.tdc.storage.owner\"/package=\"local.tdc.storage.$name\"/" "$src/Manifest.xml" > "$out/AndroidManifest.xml"
  aapt2 link -I "$sdk" --manifest "$out/AndroidManifest.xml" --min-sdk-version 36 \
    --target-sdk-version 36 -o "$out/$name.zip"
  (cd "$out" && zip -q "$name.zip" classes.dex assets/bay.mp4 assets/night.mp4)
done
(
  cd tv-app
  entry=$(mktemp assets/generated/storage.XXXXXXXX.js)
  trap 'unlink "$entry"' EXIT
  cp "$src/entry.js" "$entry"
  ./node_modules/.bin/expo export:embed --entry-file "$entry" --platform android --dev false \
    --max-workers 1 --bundle-output "$out/assets/index.android.bundle"
)
(
  cd "$out"
  cp base.apk player.zip
  zip -q -0 player.zip assets/index.android.bundle
  # The same per-run certificate covers both installations of each package.
  export STORE_PASS
  STORE_PASS=$(openssl rand -hex 24)
  trap 'if [[ -f ephemeral.jks ]]; then unlink ephemeral.jks; fi; unset STORE_PASS' EXIT
  keytool -genkeypair -alias probe -keyalg RSA -keysize 2048 -validity 2 -dname CN=Disposable \
    -keystore ephemeral.jks -storepass:env STORE_PASS -keypass:env STORE_PASS >/dev/null
  for name in owner reader player; do
    zipalign -P 16 4 "$name.zip" "$name.aligned"
    apksigner sign --ks ephemeral.jks --ks-pass env:STORE_PASS --out "$name.apk" "$name.aligned"
  done
)
test ! -e "$out/ephemeral.jks"
python3 "$src/inputs.py" "$out"
python3 scripts/verify_apk.py "$out/player.apk" --embedded-only
mksdcard 256M "$out/card.img"
(
  cd "$out"
  mmd -i card.img ::/Movies ::/Movies/Incoming
  mcopy -i card.img bay.mp4 ::/Movies/Incoming/Seed.mp4
  printf '{}' | mcopy -i card.img - ::/Movies/Incoming/Seed.json
  mcopy -i card.img ::/Movies/Incoming/Seed.mp4 - | cmp bay.mp4 -
  test "$(mcopy -i card.img ::/Movies/Incoming/Seed.json -)" = '{}'
)
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
  printf 'work=%s\n' "$(basename "$out")" >> "$GITHUB_OUTPUT"
fi
echo "Prepared $(basename "$out")"
