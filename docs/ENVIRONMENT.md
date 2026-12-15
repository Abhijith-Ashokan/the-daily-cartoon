# Development environment · 14 December 2026

## Initial observations in the project shell

| Check | Observation |
|---|---|
| pwd, ls, git status | $ROOT had no user project files or discoverable repository. No sibling TimeTV or ~/TimeTV was visible. |
| uname, /etc/os-release, lscpu | Ubuntu 26.04.1 LTS, Linux 7.0.0-48-generic, x86_64, Intel i7-8750H with VT-x. Owner-reported MSI GL63 8RC and GTX 1050 4 GB. nvidia-smi could not communicate with the driver here. |
| free -h, df -h . | At entry, 7.1 GiB RAM, 1.7 GiB available, 2.9 of 4.0 GiB swap used, 91 GiB disk free. Memory varied during the run. |
| python3 -V, python3 -m venv .venv | 3.14.4, isolated environment successfully created with pip 25.1.1. No pip dependencies required. |
| git --version | 2.53.0. Git author identity unavailable. See below. |
| ffmpeg -version, ffprobe -version | Both 8.0.1-3ubuntu2+esm5. librsvg, libx264, AAC and image codecs worked. |
| command -v node npm npx pnpm | None on normal PATH. Found bundled Node 24.24.0 and pnpm 11.25.0. App dependencies missing. |
| Registry | curl -I https://registry.npmjs.org/expo/latest and nodejs.org lookup failed with curl code 6. The external documentation search worked separately. Offline store contained QA packages but lacked Expo and TV modules. |
| java -version, javac | OpenJDK 25.0.5.1 and javac present. No JDK 17, standalone Gradle or existing wrapper. |
| adb version, SDK paths | ADB 1.0.41, version 34.0.5-debian. /usr/lib/android-sdk contains platform-tools only. ANDROID_HOME and ANDROID_SDK_ROOT unset. No sdkmanager, platforms, build tools, emulator or TV image found. No device connection assumed. |
| KVM | /dev/kvm absent in this restricted shell. Read/write check failed. Owner previously saw the device on the host. Check host access independently before any emulator attempt. |
| Apple | Linux, no Xcode, xcodebuild or Apple TV runtime. |
| Containers | Docker 29.1.3. docker compose version reported unknown command. No standalone docker-compose or Podman on PATH. No daemon needed or tested. |

Run one job at a time. Use one Metro worker and one Gradle worker, no persistent Gradle daemon and no simultaneous emulator on this memory budget. A physical Android TV development device is preferable if available.

## Local Git

The owner restored ordinary Git discovery with a .git pointer to .local/git. `git status --short --branch` works from the repository root. The sandbox mounts metadata read-only for ordinary commands. Preserve both paths and the existing local author. Never recursively remove .local or clean all ignored files. The owner’s .codex directory is ignored locally. No remote creation or push is authorized.

## Pinned baseline and sources

Rechecked on 14 December 2026. Expo's table verifies the SDK family and React version. The TV fork and plugin releases verify the specified tags, and Expo Video falls in the documented range. The app now has a verified frozen lock. The [SDK 58 TypeScript template](https://registry.npmjs.org/expo-template-blank-typescript/58.0.39) and online Expo check informed the exact app pins. See [measured results](HANDOFF_STATUS.md).

| Choice | Reason and source |
|---|---|
| Node 24.24.0 LTS, pnpm 11.25.0 | Available and used locally. [Expo SDK 58 release notes](https://expo.dev/changelog/sdk-58) require at least 24.3 on Node 24. [Node release lines](https://nodejs.org/en/about/previous-releases). |
| Expo 58.1.3, React 19.3.0, react-native alias npm:react-native-tvos@0.88.0-0 | [Expo SDK table](https://docs.expo.dev/versions/latest/) maps 58 to RN TV 0.88 and this React version. [TV fork releases](https://github.com/react-native-tvos/react-native-tvos/releases) include the chosen version. Exactly one RN runtime. No floating stable tag or mobile RN dependency. |
| @react-native-tvos/config-tv 0.1.7 | [TV guide](https://docs.expo.dev/guides/building-for-tv/) and [plugin releases](https://github.com/react-native-tvos/config-tv/releases). isTV is always true, so the iOS pipeline targets tvOS and Android receives TV manifest changes. Check generated projects before building. |
| expo-video 58.0.14 | [Versioned video API](https://docs.expo.dev/versions/v58.0.0/sdk/video/) and TV guide list support. Local asset IDs, VideoView, status, playing, timeUpdate and playToEnd are the intended probe surface. See [Android observations](evidence/android-tv.txt). Apple runtime testing is pending. |
| TypeScript 6.0.3, @types/react 19.3.3 | Full application check uses Expo’s strict base configuration with the installed TV types. Isolated QA retains 5.9.3. |
| JDK 17, Gradle wrapper 9.4.1, Android compile API 37 and target 36 | [RN setup](https://reactnative.dev/docs/set-up-your-environment), [Expo upgrade diff from 57 to 58](https://docs.expo.dev/bare/upgrade/) and SDK table. JDK major pinned in .java-version. Verify generated wrapper against this version before building. [Gradle can run on JDK 25 from 9.1](https://docs.gradle.org/current/userguide/compatibility.html), which alone cannot establish Android plugin or Expo compatibility. |
| Apple TV | Use macOS with Xcode 26.4 or newer per SDK 58, matching tvOS SDK and Apple TV simulator runtime, plus CocoaPods. The general TV guide's older minimum alone is insufficient. Verify the generated deployment target on Mac. |
| Isolated test tools | scripts/qa/pnpm-lock.yaml pins the complete separate test graph, including React DOM and React 19.3.1, JSDOM 31.0.1, ESLint 10.0.1 and typescript-eslint 8.74.0. Cached transitive revisions are constrained only here. Never use this graph to build the app. |

[TV fork input reference](https://github.com/react-native-tvos/react-native-tvos) documents Pressable focus and BackHandler for both remotes. [Android TV guidance](https://developer.android.com/training/tv) informs the TV-only launch and remote checks.

## Reproduce the offline run

Use normal PATH tools when available. On this machine the following enables the bundled runtime for the current shell without installing software. The existing QA install can run directly.

```sh
cd "$(git rev-parse --show-toplevel)"
RUNTIME="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node"
export PATH="$RUNTIME/bin:$PATH"
node -v
node "$RUNTIME/node_modules/pnpm/bin/pnpm.cjs" --version
./scripts/check.sh
```

For a clean checkout with a populated writable pnpm cache, run `(cd scripts/qa && pnpm install --offline --frozen-lockfile --ignore-scripts)` before checking. Omit --offline if the pinned packages must be fetched. This session used a temporary project-local copy of the pre-existing pnpm cache because the default SQLite store was read-only. Only the QA installation needs this cache. QA is never linked to the native package.

## Earlier sandbox findings (historical)

The [resumed Codex checks](evidence/resume.txt) reproduced the socket, read-only mount and KVM restrictions even with project-local downloads authorized. Check the actual shell before assuming the environment changed. A working DNS lookup and HTTPS connection to the npm registry enable app setup independently of the Android toolchain. Verify access to Android and Java distribution hosts before SDK setup. The project already contains the Git history and requires no new initialization.

- A Python socket creation check returned EPERM for both IPv4 and IPv6. No registry or proxy override was set in the shell environment. DNS lookup failed for npm, Google Android downloads and Adoptium. Automatic approval review rejected the escalated registry HEAD request because sandbox escalation is disabled. User consent for project-local downloads, build and emulator was obtained separately. This consent does not change the execution profile. Do not use a proxy or alternate process to evade it.
- 90–91 GiB free disk, 7.1 GiB usable RAM, 2.4 GiB available and 3.2 GiB swap in use during recorded checks. VT-x and kvm_intel/kvm modules are present. The kernel advertises 10:232 through sysfs but /dev/kvm is absent. Group 993 is kvm and is absent from the sandbox group list. This does not establish host group or ACL access. On the host check `id -G`, `ls -l /dev/kvm`, `test -r /dev/kvm && test -w /dev/kvm` and `emulator -accel-check`. If access fails, diagnose host ACLs and request separate permission before changing groups.
- The owner approved up to the proposed 15–25 GiB planning budget for a project-local JDK, CLI SDK, emulator, TV image, AVD and build caches. Actual sizes depend on SDK, native toolchain and Gradle artifacts. Android Studio plus Emulator has a [16 GB RAM minimum](https://developer.android.com/studio/install). Use CLI tools alone here, one build worker and a separate launch phase. No sudo, system installation, permission changes or blanket license acceptance.
- A clean QA install initially lacked full registry metadata for regexpp during offline policy checks. Resolving the same QA manifest in a separate empty directory with the cached packages regenerated a byte-identical lock. A second clean frozen install then passed with the policy verification cached. No policy settings or dependency versions were changed. For the recorded runs a local pnpm wrapper invoked the bundled pnpm.cjs through Node so pnpm child commands were available on PATH.

## Standalone Android TV workflow

Run the scripts from this checkout on Linux. For a fresh host, follow the [native runbook](#native-runbook) to provision Node, pnpm, Python, FFmpeg, Java 17, Android SDK 37, native targets and the HouseholdTV720 AVD. The existing laptop already has these in the ignored local tree. The scripts use Bash, flock, ss, Python 3.10+, FFmpeg, the pinned Node runtime and SDK tools. They prefer the project SDK and JDK. They do not install system tools, accept licenses, create AVDs or regenerate reviewed Android projects.

| Command | Behavior |
|---|---|
| `./scripts/build-tv.sh` | Check toolchain and pins, generate only the two synthetic fixtures and run the Gradle release task with one worker. Uses existing dependencies or a frozen app install if absent. Runs signature and content checks. |
| `./scripts/test-tv.sh` | Launch the current standalone APK on the dedicated x86_64 AVD. With no build output, try the checksum-protected local archive. Skip installation when the installed base APK already matches. |
| `./scripts/test-tv.sh --verify` | Require Metro port 8081 to be free and no Metro reverse on the test device. Launch cold, drive native remote events, verify both moving clips, stable pause and focus restoration. Stop a newly started test emulator on exit. |
| `./scripts/stop-tv.sh` | Shut down only a managed TV instance after checking its identity. Stop the managed local ADB server only when empty. Leave other servers and emulators alone. |

Use the same host context for startup and shutdown. Test output and managed process markers live in `.local/tv-run/`. The standalone commands use the dedicated ADB server on 5041 and emulator port 5580. The regular ADB server on 5037 is independent. A new launch needs KVM, a 720p TV image and at least 3 GiB available memory. Verification runs headless. For manual launch, use a graphical session. Do not start a build while an emulator is running. The build checks for 2 GiB available and serializes Gradle, Kotlin and JS bundling for this laptop. The first release build can fetch missing release dependencies.

The release task uses the generated application's local debug signing configuration with minification disabled for the low-memory probe. It still produces a non-debuggable APK. Keep keys local. Metro runs only as a bundler during the build. For the Metro-backed development app use the separate debug runbook below. Both variants use the same test package ID, so installing one replaces the other on the dedicated AVD.

## Native runbook

See the [app log](evidence/app-check.txt) for actual results. npm and SDK downloads now work. ADB, Metro and the emulator have separate device and resource requirements.

### Application dependencies and clean install

Run from the existing checkout in a development environment with npm access. This step can complete independently of KVM. `scripts/check-app.sh` prefers the bundled Node if it matches .node-version and falls back to the local pnpm launcher if pnpm is missing on PATH. It prints both versions. Use Node 24.24.0 and pnpm 11.25.0. It keeps pnpm data and Expo CLI state under .local. The local pnpm launcher requires the original HOME, so scope the temporary HOME to Expo itself.

```sh
cd "$(git rev-parse --show-toplevel)"
ROOT="$PWD"
./scripts/check-app.sh
```

With no app lock the script asks pnpm to resolve the actual TV package. With an existing lock it uses frozen mode. It verifies the installed package names and pins, regenerates the synthetic assets, type-checks the whole app and runs Expo's public config and compatibility checks. It then copies only the app inputs into a newly created temporary directory, installs from the frozen lock, compares the resulting lock byte for byte, and repeats type checking and the transport tests. The temporary directory is removed on exit. A network failure stops the sequence before semantic checks and is never a successful native result.

For the remaining commands in this runbook, keep using the same project-local paths in the parent shell. The exports inside the script last only for that process.

```sh
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$ROOT/.local/bin:$ROOT/.venv/bin:$PATH"
export EXPO_NO_TELEMETRY=1
export XDG_CACHE_HOME="$ROOT/.local/cache" XDG_DATA_HOME="$ROOT/.local/data"
```

Review peer warnings, alias resolution and the new tv-app/pnpm-lock.yaml before committing. The independent scripts/qa/pnpm-lock.yaml cannot substitute for it. If an SDK constraint conflicts, reconcile against the versioned Expo table before changing the direct pins.

### Generate the TV projects

For a fresh checkout after the app check, generate both targets from the pinned [bare SDK 58 template](https://registry.npmjs.org/expo-template-bare-minimum/58.0.39). This works without an npm executable. The current checkout already has both ignored trees. Inspect them before regenerating. Do not use a clean prebuild over unreviewed changes.

```sh
(
  set -e
  cd "$ROOT/tv-app"
  test ! -e android
  test ! -e ios
  f="$ROOT/.local/expo-template-bare-minimum-58.0.39.tgz"
  curl -fsS https://registry.npmjs.org/expo-template-bare-minimum/-/expo-template-bare-minimum-58.0.39.tgz -o "$f"
  test "$(openssl dgst -sha512 -binary "$f" | openssl base64 -A)" = 'dwIhfLcSRdSYlsCbxrrIwvilE+CBYaP0zHhuJGqYHZdRZXfx7ksbgVsmVnE+f49MW8OgN5oZfXbyQbIMx2ORBQ=='
  HOME="$ROOT/.local/expo-home" CI=1 ./node_modules/.bin/expo prebuild --no-install --template "$f" --skip-dependency-update react-native,react --platform all
  python3 ../scripts/verify_tv.py --installed --android --tvos
)
```

### Android CLI setup and build

The local toolchain is installed. On a new host use verified Linux x64 distributions from [Temurin 17](https://adoptium.net/temurin/releases/?version=17) and [Android command-line tools](https://developer.android.com/studio#command-tools). Verify the vendor SHA-256 values before extraction. Set JDK_ARCHIVE and TOOLS_ARCHIVE to their local paths, JDK_SHA256 and TOOLS_SHA256 to the published checksums. These commands assume fresh destinations and an existing unzip utility. Review all SDK terms interactively. Do not automatically accept licenses.

```sh
set -e
cd "$ROOT"
export JAVA_HOME="$ROOT/.local/jdk17" ANDROID_HOME="$ROOT/.local/android-sdk"
export ANDROID_USER_HOME="$ROOT/.local/android-user" ANDROID_AVD_HOME="$ROOT/.local/avd"
export GRADLE_USER_HOME="$ROOT/.local/gradle"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
export CMAKE_BUILD_PARALLEL_LEVEL=1 CMAKE_VERSION=3.30.5
```

Only for an empty tool directory, after setting the archive and checksum variables above, run the following. The exact revisions and digests are in the [verification log](evidence/app-check.txt).

```sh
printf '%s  %s\n' "$JDK_SHA256" "$JDK_ARCHIVE" "$TOOLS_SHA256" "$TOOLS_ARCHIVE" | sha256sum -c -
mkdir "$JAVA_HOME" "$ANDROID_HOME"
mkdir -p "$ANDROID_HOME/cmdline-tools" "$ANDROID_AVD_HOME" "$ANDROID_USER_HOME"
tar -xf "$JDK_ARCHIVE" --strip-components=1 -C "$JAVA_HOME"
unzip -q "$TOOLS_ARCHIVE" -d "$ANDROID_HOME/cmdline-tools"
mv "$ANDROID_HOME/cmdline-tools/cmdline-tools" "$ANDROID_HOME/cmdline-tools/latest"
java -version
sdkmanager --list
sdkmanager --install "platform-tools" "platforms;android-37.0" "build-tools;37.0.0" "ndk;27.1.12297006" "cmake;3.30.5"
```

Gradle also provisioned build-tools 36.0.0 and CMake 3.22.1 under the same local SDK and license. The cold build put significant pressure on RAM and swap. Wait for it to finish and recheck memory before starting the AVD. For a build from the existing setup use the exports above and run the following from the root. Keep the project-local HOME confined to this subshell.

```sh
(
  export HOME="$ROOT/.local/expo-home" CI=1 ANDROID_SDK_ROOT="$ANDROID_HOME"
  export JAVA_TOOL_OPTIONS="-Duser.home=$HOME -XX:ActiveProcessorCount=2"
  cd "$ROOT/tv-app/android"
  ./gradlew --no-daemon --no-parallel --max-workers=1 -Dorg.gradle.jvmargs="-Xmx1152m -XX:MaxMetaspaceSize=448m -XX:+UseSerialGC" -Pkotlin.compiler.execution.strategy=in-process -PreactNativeArchitectures=x86_64 :app:assembleDebug
)
```

Confirm available SDK package revisions against the generated Gradle project and [API 37 setup](https://developer.android.com/about/versions/17/setup-sdk). The TV plugin removes the explicit screen orientation from the Android manifest. Check the merged manifest for Leanback launch and optional touch, then verify landscape on TV. Verify the debug APK includes x86_64 libraries. No global Gradle is needed. Stop the build process before starting the emulator.

### TV virtual device and launch

The existing HouseholdTV720 AVD is provisioned. Skip creation on this host. For a new host choose an x86_64 TV image actually listed by [sdkmanager](https://developer.android.com/tools/sdkmanager) and a 720p TV profile from [avdmanager](https://developer.android.com/tools/avdmanager). Confirm the candidate IDs below. Never substitute a phone image. Avoid overwriting an existing AVD.

```sh
cd "$ROOT"
TV_IMAGE='system-images;android-36;google-tv;x86_64'
sdkmanager --list | grep -F "$TV_IMAGE"
avdmanager list device | grep -F 'tv_720p'
sdkmanager --install "emulator" "$TV_IMAGE"
avdmanager create avd -n HouseholdTV720 -k "$TV_IMAGE" -d tv_720p
```

On a host with KVM use `./scripts/android-tv.sh --start` for the windowed launcher. The measured headless run used the same guard and a dedicated local ADB port. Keep the ports free and the same environment in each terminal. Run the following in a subshell so the local HOME does not affect the pnpm launcher.

```sh
(
  set -e
  export HOME="$ROOT/.local/expo-home" ANDROID_SDK_ROOT="$ANDROID_HOME"
  export ANDROID_ADB_SERVER_PORT=5041 ADB_SERVER_SOCKET=tcp:localhost:5041
  ./scripts/android-tv.sh --check
  adb start-server
  emulator -avd HouseholdTV720 -memory 1536 -cores 2 -no-snapshot -accel on -gpu auto -no-window -no-boot-anim -port 5580
)
```

The launcher requests two virtual cores, 1,536 MiB guest RAM, automatic graphics and no snapshots. It checks [KVM acceleration](https://developer.android.com/studio/run/emulator-acceleration) and uses a conservative 3 GiB available-memory threshold for guest plus host overhead, chosen for this laptop. Recheck memory before opening Metro. The [emulator CLI](https://developer.android.com/studio/run/emulator-commandline) documents the RAM range and snapshot behavior. If the image needs more memory, use a physical TV or larger host. Do not launch an unaccelerated guest.

In a second terminal with the same paths, select the actual running emulator serial from `adb devices`. Use a debug build with the local packager. Confirm the TV's reported features before testing.

```sh
cd "$ROOT/tv-app"
export ANDROID_ADB_SERVER_PORT=5041 ADB_SERVER_SOCKET=tcp:localhost:5041
adb devices
# Set ANDROID_SERIAL to the dedicated emulator from the list before continuing.
adb -s "${ANDROID_SERIAL:?Select the test emulator}" emu avd name
adb -s "$ANDROID_SERIAL" shell getprop sys.boot_completed
adb -s "$ANDROID_SERIAL" shell pm list features | grep leanback
adb -s "$ANDROID_SERIAL" install -r android/app/build/outputs/apk/debug/app-debug.apk
adb -s "$ANDROID_SERIAL" reverse tcp:8081 tcp:8081
HOME="$ROOT/.local/expo-home" EXPO_OFFLINE=1 ./node_modules/.bin/expo start --localhost --port 8081 --max-workers 1
```

Leave CI unset for live edits. In another terminal with the dedicated ADB settings, launch with `adb -s "$ANDROID_SERIAL" shell am start -n local.household.tvprobe/.MainActivity` as measured. Separately check the TV launcher on a device. Follow the [native protocol](TEST_PLAN.md). If a physical TV is selected instead, build for its actual ABI and choose it explicitly. Do not run ADB against an unidentified target.

### Apple TV readiness

Use macOS, Xcode 26.4 or newer per the SDK 58 compatibility table, Xcode command-line tools, a compatible tvOS SDK and matching Apple TV simulator runtime, CocoaPods, the pinned Node and pnpm and a reviewed app lock. The general Expo TV guide lists tvOS SDK 17 or newer. The generated target, Expo and ExpoVideo podspecs specify tvOS 16.4. Verify the resolved pods and installed Xcode on Mac. Do not infer the tvOS minimum from the iOS column.

```sh
xcodebuild -version
xcodebuild -showsdks
xcrun simctl list devices available
pod --version
python3 scripts/generate_media.py
cd tv-app
export EXPO_NO_TELEMETRY=1
pnpm install --frozen-lockfile
pnpm exec expo config --type public
pnpm exec expo prebuild --platform ios
python3 ../scripts/verify_tv.py --installed --tvos
xcodebuild -list -workspace ios/*.xcworkspace
xcodebuild -workspace ios/*.xcworkspace -scheme "$TV_SCHEME" -sdk appletvsimulator -destination "platform=tvOS Simulator,id=$TV_UDID" -configuration Debug build
pnpm run tvos
```

Set TV_SCHEME and TV_UDID from the generated workspace and available Apple TV simulator list. Confirm the scheme is for tvOS and select the same simulator for the launch. Inspect the Podfile, deployment target, linked expo-video module, Hermes and React Native TV framework slices. Check real Select and Menu behavior, preferred focus after buffering, media key down/up variations, local MP4 loading and seek/end events. Physical Apple TV testing requires an appropriate signing setup and real remote. No cloud account, purchase or signing action has been initiated.

Generated directories must be reviewed before regeneration. Do not use destructive clean prebuild on a tree with unreviewed changes.

## Accepted GitHub Actions environment

Use [cloud build operations and archived evidence](CLOUD_BUILDS.md) for all four workflows, exact run IDs, retention and current limitations. The private main baseline is `56a17da`. Prefer existing cloud artifacts or a justified manual native job for available source within free allowances. No cloud job can validate unpublished local probes. Do not duplicate acceptance or publish to initiate testing.

The hosted Google TV job uses KVM, SwiftShader, one ADB server on 5037 and four consecutive readiness successes before installation. Its disk reclamation and KVM changes are for disposable hosted Linux runners only. The laptop uses the isolated ADB server on 5041, emulator console 5580, serial tasks and the 3 GiB launch check. Leave unrelated ADB instances intact. Local builds default to x86_64. The accepted scripts support a separate arm64-v8a build via TDC_ANDROID_ABI. Preserve existing build output first.

On December 15 the CLI launcher for the system snap could not start in this session. The existing Git credential helper pointed to a working GitHub CLI executable. Used it for read-only API requests without displaying credentials. Downloaded GitHub artifact ZIPs by ID into the ignored directory and compared each with its artifact metadata digest. No CLI or system configuration changes. Verify locally with:

```sh
(cd builds/cloud-acceptance/2026-12-14-56a17da && sha256sum -c SHA256SUMS)
(cd builds/v0.0.1/android-tv && sha256sum -c SHA256SUMS)
```

## Offline FAT32 probes

These three standalone tests require no emulator or mount. From the project root on Ubuntu 26.04 amd64, use the existing SDK and synthetic fixtures. For the December 15 run the Ubuntu archive package matched the SHA-256 from the local APT index. It was extracted only in ignored project storage. The package is specific to this host. Do not copy it to a hosted runner.

For a fresh setup, prepare the optional tool once in a new directory. On this checkout reuse the existing tool by setting `dest=.local/fat-probe.Ywne1JHG` instead.

```bash
set -euo pipefail
dest=$(mktemp -d .local/fat-probe.XXXXXXXX)
(
  cd "$dest"
  curl -q -fsSL --max-time 25 -o mtools.deb https://archive.ubuntu.com/ubuntu/pool/main/m/mtools/mtools_4.0.49-1_amd64.deb
  echo '28edc5a0eee3f74a15135ec90ae2dee79270931df1d0c6415ab736b7eed46ad3  mtools.deb' | sha256sum -c -
  dpkg-deb --extract mtools.deb tools
)
```

Run serially with `dest` set above. Each case creates its own temporary 256 MiB FAT32 image. No device or external image argument is accepted.

```bash
(
  set -euo pipefail
  source scripts/tv-env.sh
  export PATH="$PWD/${dest:?Select the local mtools folder}/tools/usr/bin:$PATH"
  mcopy -V
  python3 scripts/generate_media.py
  python3 scripts/feasibility/fat_fixture.py
)
```

Generated clips stay local. The tests use mtools on unmounted images, FFmpeg and temporary SQLite. Moving a closed backing file simulates a temporarily unavailable path between operations. See [evidence limits](FEASIBILITY_V0.0.2.md) and the [proposed separate cloud job](PHASE_A_CLOUD_PROPOSAL.md).

## Phase A probe runbook

Use the existing checkout from the project root. No cloud services or additional SDKs. The shell blocks below are separate so the TV operation lock is released between jobs. The local archive and generated targets are prerequisites for the native experiment only. Do not fetch or upload an APK.

```bash
git status --short --branch
git rev-parse --git-dir
git rev-parse HEAD origin/main 'v0.0.1^{commit}'
git fsck --full
git ls-files -ci --exclude-standard
git diff --check
(
  set -euo pipefail
  source scripts/tv-env.sh
  node -v
  pnpm -v
  python3 -V
  ./scripts/check.sh
  python3 scripts/test_verify_apk.py
  (cd tv-app && pnpm run typecheck && pnpm run lint)
  python3 scripts/verify_tv.py --installed --android --tvos
  python3 -m py_compile scripts/*.py scripts/feasibility/*.py
  for f in scripts/*.sh scripts/feasibility/*.sh; do bash -n "$f"; done
  (cd "$archive" && sha256sum -c SHA256SUMS)
  check_apk "$archive/$artifact"
  cmp "$archive/$artifact" "$apk"
  aapt2 dump permissions "$archive/$artifact"
  git diff --exit-code v0.0.1 -- tv-app/pnpm-lock.yaml scripts/qa/pnpm-lock.yaml
  emulator -version
  emulator -help-sdcard
  emulator -help-usb-passthrough
  ./scripts/android-tv.sh --check
)
```

For the six storage cases and manifest check after generating synthetic clips, use `.venv/bin/python scripts/feasibility/fixtures.py`. On this laptop use Node 24.24.0, pnpm 11.25.0, isolated Python 3.14.4, JDK 17, SDK 37.0, build tools 37.0.0 and the existing API 36 Google TV image. The ordinary restricted shell lacks /dev/kvm. Use the approved host context for preflight, launch and shutdown. Never lower the 3,072 MiB available guard.

```bash
bash scripts/feasibility/prepare.sh
# Set RUN to the fresh phase-a.XXXXXXXX basename printed by prepare.sh.
(
  set -euo pipefail
  source scripts/tv-env.sh
  export HOME="$local_dir/expo-home"
  python3 -u scripts/feasibility/avd.py "${RUN:?Use the prepared basename}"
)
# Only if managed resources remain
./scripts/stop-tv.sh
```

The December 15 helper APKs are already prepared. Both attempts stopped during preflight before guest startup. To resume on this checkout, skip preparation, set `RUN=phase-a.zZf3EMdR` and run the subshell above with sufficient headroom. It includes the existing synthetic storage checks, then tests a separate app receiving a one-item offer and compares access after fresh helper installations. Do not treat this as a SAF tree or cross-device recovery pass. The local guest is necessary for these unpublished changes. No cloud dispatch is needed.

The original player experiment used `RUN=phase-a.rVXmsow5`. Use a fresh preparation for the expanded probe. Preparation uses javac, d8, aapt2, zip, zipalign, the generated template debug key, apksigner and [mksdcard](https://developer.android.com/tools/mksdcard). It verifies the archive, generates an isolated Metro entry temporarily under ignored assets, changes only the first source in the new bundle, and signs a new copy outside the native build. No change to the archived APK. Allow about 350 MiB per run under .local. The [emulator CLI](https://developer.android.com/studio/run/emulator-commandline) attaches the new 256 MiB FAT32 file at boot. An early read-only `fsck.fat -n` on a fresh SDK image warned about the volume label and free cluster summary. No repairs. Guest mount and usable-byte observations are reported separately.

Only run this on a dedicated, idle HouseholdTV720. The harness requires free 5041, 5580, 5581 and 8081, verifies Leanback and API 36 and starts its own headless read-only AVD instance. It temporarily installs two synthetic helpers with distinct package identities and a same-package player copy inside that instance. The reinstall experiment rejects pre-existing helpers and checks each helper APK hash before removing and reinstalling only that disposable package. It never uninstalls the TV player. No physical input devices or disks are forwarded. It uses sm list-disks/list-volumes, package resolution, a real activity result, ADB dynamic TCP forwarding, foreground-checked key events and screenshots. It unmounts and remounts only the single public virtual disk. It removes the forward and uses the managed shutdown checks. Never install these APKs on household devices or ship the test handler. Review the focused Back, denial and return screenshots under the ignored run folder and compare tagged observations with the [report](FEASIBILITY_V0.0.2.md). No credentials or raw device logs belong in Git.

## Cloud draft offline checks

The [Phase A workflow](../.github/workflows/android-storage-feasibility.yml) and [review](PHASE_A_CLOUD_PROPOSAL.md) are local. Do not execute hosted setup, disk reclamation, launch or ADB steps here. The following commands run only static checks and test preparation. Use the existing pinned project toolchain, generated media and preserved archive. Run the separate [offline FAT32 checks](#offline-fat32-probes) with the laptop package as before.

The ignored tool directory below contains actionlint 1.7.9 (linux_amd64 archive SHA-256 `233b280d05e100837f4af1433c7b40a5dcb306e3aa68fb4f17f8a7f45a7df7b4`), ShellCheck 0.11.0 (Ubuntu package SHA-256 `06990eaf21b5dfa3d855e492f7ca2d6fcacf63b490a73a545850c50cf7af2bce`) and the same verified Ubuntu Noble mtools 4.0.43 package as the workflow. Tools were unpacked locally without a system install. The YAML parsing check uses the system Python's existing PyYAML.

```bash
(
  set -euo pipefail
  source scripts/tv-env.sh
  tools="$PWD/.local/storage-lint.q5IByxOJ"
  export PATH="$tools/tools/usr/bin:$PATH" CI=true
  workflow=.github/workflows/android-storage-feasibility.yml
  "$tools/actionlint" -shellcheck "$tools/tools/usr/bin/shellcheck" "$workflow"
  shellcheck scripts/check.sh scripts/feasibility/cloud/prepare.sh
  /usr/bin/python3 - "$workflow" <<'PY'
import subprocess, sys, yaml
with open(sys.argv[1]) as source:
    workflow = yaml.load(source, Loader=yaml.BaseLoader)
assert list(workflow["on"]) == ["workflow_dispatch"]
assert list(workflow["jobs"]) == ["storage"]
for step in workflow["jobs"]["storage"]["steps"]:
    if "run" in step:
        subprocess.run(["bash", "-n"], input=step["run"], text=True, check=True)
PY
  bash scripts/check.sh
  python3 scripts/test_verify_apk.py
  python3 -m py_compile scripts/*.py scripts/feasibility/*.py scripts/feasibility/cloud/*.py
  (cd tv-app && pnpm run typecheck && pnpm run lint)
  python3 scripts/verify_tv.py --installed --android --tvos
  (cd builds/cloud-acceptance/2026-12-14-56a17da && sha256sum -c SHA256SUMS)
  bash scripts/feasibility/cloud/prepare.sh builds/cloud-acceptance/2026-12-14-56a17da/16814032716.zip
  git diff --exit-code 56a17da -- .github/workflows/{ci,android-build,android-emulator,android-candidate}.yml
  git diff --exit-code aa5e66a -- tv-app scripts/qa scripts/{android-tv.sh,tv-env.sh,stop-tv.sh,tv_device.py}
  git diff --check
)
```

Preparation creates about 387 MiB in a fresh ignored storage directory on this machine. It leaves no signing keystore. The December 15 clean-room check copied tracked tv-app sources and only the generator, verifier and new helpers to an empty temporary directory, ran `pnpm install --offline --frozen-lockfile --ignore-scripts` in the copied app, regenerated both fixtures and ran preparation with the absolute path to the saved archive. All 464 packages were reused, with zero downloads and an unchanged lock. No generated Android project or laptop signing key was required.

For the additional negative checks, compared the two generated identity files and re-ran the identity verifier with one APK from the other preparation. The mixed-certificate set was rejected. In a separate temporary copy of a preseeded image, tested readback first without a guest marker, then with a simulated marker and missing owned JSON, then with both synthetic pairs intact. These are host-only controls. Never modify the archived input or access a guest's live backing image.
