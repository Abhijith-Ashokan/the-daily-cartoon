# Development environment · 14 December 2026

## Initial observations in the project shell

| Check | Observation |
|---|---|
| pwd, ls, git status | /home/abhi/Projects/the-daily-cartoon had no user project files or discoverable repository. No sibling TimeTV or ~/TimeTV was visible. |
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

Remediation confirmed with `findmnt -T .git` that .git is a read-only tmpfs mount. The parent checkout is writable ext4. The sandbox restricts this path independently of ownership, so chmod and chown cannot solve the mount restriction. Do not remove the mount or change permissions here. Plain `git init -b main` could not create hooks. The project root is the **only working tree**. A separate metadata directory was initialized on main and configured with core.bare=false and core.worktree=../.. under .local/git. Initial commit `10d9baf` uses the owner-supplied GitHub noreply identity, configured with `git --git-dir=.local/git config --local` for user.name and user.email. No remote or global changes. The owner requires separate approval before creating a private GitHub repository or pushing.

```sh
cd /home/abhi/Projects/the-daily-cartoon
GIT_DIR="$PWD/.local/git" git rev-parse --show-toplevel
GIT_DIR="$PWD/.local/git" git status --short --branch
GIT_DIR="$PWD/.local/git" git remote -v
```

Preserve .local/git. On an unrestricted host first inspect `ls -ld .git` and `git status`. If a real repository appears, reconcile it before doing anything. Only if .git is genuinely absent, a standard Git pointer file can connect this same metadata without moving it. From the project root:

```sh
test -f .local/git/HEAD && test ! -e .git && test ! -L .git && (set -C; printf 'gitdir: .local/git\n' > .git)
```

Never overwrite an existing .git. Verify root, branch and status again. Confirm the root commit with `git rev-list --max-parents=0 HEAD` and run `git fsck --full`. The repository-local identity is already configured. Never delete .local/git when cleaning caches.

## Pinned baseline and sources

Rechecked on 14 December 2026. Expo's table verifies the SDK family and React version. The TV fork and plugin releases verify the specified tags, and Expo Video falls in the documented range. Expo patch 58.0.17 remains a candidate pending registry resolution. Only the QA tree was installed. Source checks cannot verify transitive dependencies or native builds.

| Choice | Reason and source |
|---|---|
| Node 24.24.0 LTS, pnpm 11.25.0 | Available and used locally. [Expo SDK 58 release notes](https://expo.dev/changelog/sdk-58) require at least 24.3 on Node 24. [Node release lines](https://nodejs.org/en/about/previous-releases). |
| Expo 58.0.17, React 19.3.0, react-native alias npm:react-native-tvos@0.88.0-0 | [Expo SDK table](https://docs.expo.dev/versions/latest/) maps 58 to RN TV 0.88 and this React version. [TV fork releases](https://github.com/react-native-tvos/react-native-tvos/releases) include the chosen version. Exactly one RN runtime. No floating stable tag or mobile RN dependency. |
| @react-native-tvos/config-tv 0.1.7 | [TV guide](https://docs.expo.dev/guides/building-for-tv/) and [plugin releases](https://github.com/react-native-tvos/config-tv/releases). isTV is always true, so the iOS pipeline targets tvOS and Android receives TV manifest changes. Check generated projects before building. |
| expo-video 58.0.14 | [Versioned video API](https://docs.expo.dev/versions/v58.0.0/sdk/video/) and TV guide list support. Local asset IDs, VideoView, status, playing, timeUpdate and playToEnd are the intended probe surface. Device-specific event and remote behavior is unverified. |
| TypeScript 5.9.3, @types/react 19.3.3 | Available stable compiler for offline QA, matching React type family. Use strict mode and Expo's base config. RN 0.88 strict definitions still require the real dependency check. |
| JDK 17, Gradle wrapper 9.4.1, Android compile API 37 and target 36 | [RN setup](https://reactnative.dev/docs/set-up-your-environment), [Expo upgrade diff from 57 to 58](https://docs.expo.dev/bare/upgrade/) and SDK table. JDK major pinned in .java-version. Verify generated wrapper against this version before building. [Gradle can run on JDK 25 from 9.1](https://docs.gradle.org/current/userguide/compatibility.html), which alone cannot establish Android plugin or Expo compatibility. |
| Apple TV | Use macOS with Xcode 26.4 or newer per SDK 58, matching tvOS SDK and Apple TV simulator runtime, plus CocoaPods. The general TV guide's older minimum alone is insufficient. Verify the generated deployment target on Mac. |
| Isolated test tools | scripts/qa/pnpm-lock.yaml pins the complete separate test graph, including React DOM and React 19.3.1, JSDOM 31.0.1, ESLint 10.0.1 and typescript-eslint 8.74.0. Cached transitive revisions are constrained only here. Never use this graph to build the app. |

[TV fork input reference](https://github.com/react-native-tvos/react-native-tvos) documents Pressable focus and BackHandler for both remotes. [Android TV guidance](https://developer.android.com/training/tv) informs the TV-only launch and remote checks.

## Reproduce the offline run

Use normal PATH tools when available. On this machine the following enables the bundled runtime for the current shell without installing software. The existing QA install can run directly.

```sh
cd /home/abhi/Projects/the-daily-cartoon
RUNTIME="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node"
export PATH="$RUNTIME/bin:$PATH"
node -v
node "$RUNTIME/node_modules/pnpm/bin/pnpm.cjs" --version
./scripts/check.sh
```

For a clean checkout with a populated writable pnpm cache, run `(cd scripts/qa && pnpm install --offline --frozen-lockfile --ignore-scripts)` before checking. Omit --offline if the pinned packages must be fetched. This session used a temporary project-local copy of the pre-existing pnpm cache because the default SQLite store was read-only. Only the QA installation needs this cache. QA is never linked to the native package.

## Remediation findings

The [resumed Codex checks](evidence/resume.txt) reproduced the socket, read-only mount and KVM restrictions even with project-local downloads authorized. Check the actual shell before assuming the environment changed. A working DNS lookup and HTTPS connection to the npm registry enable app setup independently of the Android toolchain. Verify access to Android and Java distribution hosts before SDK setup. The project already contains the Git history and requires no new initialization.

- A Python socket creation check returned EPERM for both IPv4 and IPv6. No registry or proxy override was set in the shell environment. DNS lookup failed for npm, Google Android downloads and Adoptium. Automatic approval review rejected the escalated registry HEAD request because sandbox escalation is disabled. User consent for project-local downloads, build and emulator was obtained separately. This consent does not change the execution profile. Do not use a proxy or alternate process to evade it.
- 90–91 GiB free disk, 7.1 GiB usable RAM, 2.4 GiB available and 3.2 GiB swap in use during recorded checks. VT-x and kvm_intel/kvm modules are present. The kernel advertises 10:232 through sysfs but /dev/kvm is absent. Group 993 is kvm and is absent from the sandbox group list. This does not establish host group or ACL access. On the host check `id -G`, `ls -l /dev/kvm`, `test -r /dev/kvm && test -w /dev/kvm` and `emulator -accel-check`. If access fails, diagnose host ACLs and request separate permission before changing groups.
- The owner approved up to the proposed 15–25 GiB planning budget for a project-local JDK, CLI SDK, emulator, TV image, AVD and build caches. Actual sizes depend on SDK, native toolchain and Gradle artifacts. Android Studio plus Emulator has a [16 GB RAM minimum](https://developer.android.com/studio/install). Use CLI tools alone here, one build worker and a separate launch phase. No sudo, system installation, permission changes or blanket license acceptance.
- A clean QA install initially lacked full registry metadata for regexpp during offline policy checks. Resolving the same QA manifest in a separate empty directory with the cached packages regenerated a byte-identical lock. A second clean frozen install then passed with the policy verification cached. No policy settings or dependency versions were changed. For the recorded runs a local pnpm wrapper invoked the bundled pnpm.cjs through Node so pnpm child commands were available on PATH.

## Native runbook

Run in a session permitted to access package hosts, Android build repositories and the relevant local devices. The commands below are pending, except for the recorded attempts in [the evidence log](evidence/remediation.txt). ADB and Metro also need socket access.

### Application dependencies and clean install

Run from the existing checkout in a development environment with npm access. This step can complete independently of KVM. `scripts/check-app.sh` uses Node and pnpm on PATH, falling back to this machine's bundled Node and project-local pnpm launcher when missing. It prints both versions. Use Node 24.24.0 and pnpm 11.25.0. It keeps pnpm data and caches in .local.

```sh
cd /home/abhi/Projects/the-daily-cartoon
ROOT="$PWD"
./scripts/check-app.sh
```

With no app lock the script asks pnpm to resolve the actual TV package. With an existing lock it uses frozen mode. It verifies the installed package names and pins, regenerates the synthetic assets, type-checks the whole app and runs Expo's public config and compatibility checks. It then copies only the app inputs into a newly created temporary directory, installs from the frozen lock, compares the resulting lock byte for byte, and repeats type checking and the transport tests. The temporary directory is removed on exit. A network failure stops the sequence before semantic checks and is never a successful native result.

For the remaining commands in this runbook, keep using the same project-local paths in the parent shell. The exports inside the script last only for that process.

```sh
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$ROOT/.local/bin:$PATH"
export EXPO_NO_TELEMETRY=1
export XDG_CACHE_HOME="$ROOT/.local/cache" XDG_DATA_HOME="$ROOT/.local/data"
./scripts/check.sh
```

Review peer warnings, alias resolution and the new tv-app/pnpm-lock.yaml before committing. The independent scripts/qa/pnpm-lock.yaml cannot substitute for it. If an SDK constraint conflicts, reconcile against the versioned Expo table before changing the direct pins.

### Android CLI setup and build

Use verified Linux x64 distributions from [Temurin 17](https://adoptium.net/temurin/releases/?version=17) and [Android command-line tools](https://developer.android.com/studio#command-tools). Verify the vendor SHA-256 values before extraction. Set JDK_ARCHIVE and TOOLS_ARCHIVE to their local paths, JDK_SHA256 and TOOLS_SHA256 to the published checksums. These commands assume fresh destinations and an existing unzip utility. Review all SDK terms interactively. Do not automatically accept licenses.

```sh
set -e
cd "$ROOT"
export JAVA_HOME="$ROOT/.local/jdk17" ANDROID_HOME="$ROOT/.local/android-sdk"
export ANDROID_USER_HOME="$ROOT/.local/android-user" ANDROID_AVD_HOME="$ROOT/.local/avd"
export GRADLE_USER_HOME="$ROOT/.local/gradle"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
printf '%s  %s\n' "$JDK_SHA256" "$JDK_ARCHIVE" "$TOOLS_SHA256" "$TOOLS_ARCHIVE" | sha256sum -c -
mkdir "$JAVA_HOME" "$ANDROID_HOME"
mkdir -p "$ANDROID_HOME/cmdline-tools" "$ANDROID_AVD_HOME" "$ANDROID_USER_HOME"
tar -xf "$JDK_ARCHIVE" --strip-components=1 -C "$JAVA_HOME"
unzip -q "$TOOLS_ARCHIVE" -d "$ANDROID_HOME/cmdline-tools"
mv "$ANDROID_HOME/cmdline-tools/cmdline-tools" "$ANDROID_HOME/cmdline-tools/latest"
java -version
sdkmanager --list
sdkmanager --install "platform-tools" "platforms;android-37" "build-tools;37.0.0" "emulator"
cd tv-app
pnpm exec expo prebuild --platform android --no-install
python3 ../scripts/verify_tv.py --installed --android
(cd android && ./gradlew --no-daemon --max-workers=1 -PreactNativeArchitectures=x86_64 :app:assembleDebug)
```

Confirm available SDK package revisions against the generated Gradle project and [API 37 setup](https://developer.android.com/about/versions/17/setup-sdk). Install the matching NDK and CMake with `sdkmanager --install "ndk;$NDK_VERSION" "cmake;$CMAKE_VERSION"` when required. Check the merged manifest for Leanback launch, landscape and no touchscreen requirement. Verify the debug APK includes x86_64 libraries. No global Gradle is needed. Stop the build process before starting the emulator.

### TV virtual device and launch

Choose an x86_64 TV image actually listed by [sdkmanager](https://developer.android.com/tools/sdkmanager) and a 720p TV profile from [avdmanager](https://developer.android.com/tools/avdmanager). Confirm the candidate IDs below. Never substitute a phone image. Avoid overwriting an existing AVD.

```sh
cd "$ROOT"
TV_IMAGE='system-images;android-36;google-tv;x86_64'
sdkmanager --list | grep -F "$TV_IMAGE"
avdmanager list device | grep -F 'tv_720p'
sdkmanager --install "$TV_IMAGE"
avdmanager create avd -n HouseholdTV720 -k "$TV_IMAGE" -d tv_720p
./scripts/android-tv.sh --check
./scripts/android-tv.sh --start
```

The launcher requests two virtual cores, 1,536 MiB guest RAM, automatic graphics and no snapshots. It checks [KVM acceleration](https://developer.android.com/studio/run/emulator-acceleration) and uses a conservative 3 GiB available-memory threshold for guest plus host overhead, chosen for this laptop. Recheck memory before opening Metro. The [emulator CLI](https://developer.android.com/studio/run/emulator-commandline) documents the RAM range and snapshot behavior. If the image needs more memory, use a physical TV or larger host. Do not launch an unaccelerated guest.

In a second terminal with the same paths, select the actual running emulator serial from `adb devices`. Use a debug build with the local packager. Confirm the TV's reported features before testing.

```sh
cd "$ROOT/tv-app"
adb devices
adb -s "$ANDROID_SERIAL" shell pm list features | grep leanback
adb -s "$ANDROID_SERIAL" install -r android/app/build/outputs/apk/debug/app-debug.apk
adb -s "$ANDROID_SERIAL" reverse tcp:8081 tcp:8081
pnpm start
```

Launch from the TV launcher and follow the [native protocol](TEST_PLAN.md). If a physical TV is selected instead, build for its actual ABI and choose it explicitly. Do not run ADB against an unidentified target.

### Apple TV readiness

Use macOS, Xcode 26.4 or newer per the SDK 58 compatibility table, Xcode command-line tools, a compatible tvOS SDK and matching Apple TV simulator runtime, CocoaPods, the pinned Node and pnpm and a reviewed app lock. The general Expo TV guide lists tvOS SDK 17 or newer. The actual generated deployment target, dependencies and installed Xcode must agree. Do not infer the tvOS minimum from the iOS column.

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
