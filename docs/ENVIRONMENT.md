# Development environment · 14 December 2026

## Observed in the project shell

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

The session mounts .git read-only. Plain `git init -b main` could not create hooks. The project root is the **only working tree**. A separate metadata directory was initialized on main and configured with core.bare=false and core.worktree=../.. under .local/git. No remote, global configuration change, staged content or commit.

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

Never overwrite an existing .git. Verify root, branch and status again. Configure a repository-only identity with the owner's chosen name and email before an initial commit. Avoid global identity changes.

## Pinned baseline and sources

These are integration candidates. Only the QA tree was installed. Dates reflect documentation reviewed on 14 December 2026.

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

## Native runbook

**Pending prerequisites** — allow access to the npm registry and native dependency repositories in a suitable development environment. Use the pinned Node and pnpm locally. If system setup is needed, request approval first. For Android propose JDK 17 selected via project-shell JAVA_HOME, Android SDK command-line tools, platform-tools, platforms;android-37 and build-tools;37.0.0 under a user SDK directory, with ANDROID_HOME pointing there. Confirm NDK and CMake revisions from the generated build before adding them. If resources permit later, add the emulator and an available x86_64 Android TV image (API 31 or newer) after checking KVM. No such setup was made here.

Run these in a shell with the pinned tools available. Generate the missing app lock only after successful resolution. Review peer warnings and exact TV alias before retaining it. Use frozen installs thereafter.

```sh
cd /home/abhi/Projects/the-daily-cartoon
python3 scripts/generate_media.py
cd tv-app
export EXPO_NO_TELEMETRY=1
pnpm install
pnpm list --depth 0
pnpm exec expo install --check
pnpm exec expo config --type public
pnpm run typecheck
pnpm exec expo prebuild --platform android --no-install
grep 'gradle-9.4.1-bin.zip' android/gradle/wrapper/gradle-wrapper.properties
grep 'LEANBACK_LAUNCHER' android/app/src/main/AndroidManifest.xml
```

Inspect the merged manifest for TV launcher, landscape and no touch requirement. Reconcile any wrapper drift before building. Use a configured development target and select a TV explicitly.

```sh
export GRADLE_OPTS="-Dorg.gradle.workers.max=1 -Dorg.gradle.daemon=false"
(cd android && ./gradlew --no-daemon --max-workers=1 :app:assembleDebug)
pnpm run android
```

On macOS, regenerate the assets, install the reviewed app lock with `pnpm install --frozen-lockfile` inside tv-app, and run:

```sh
export EXPO_NO_TELEMETRY=1
pnpm exec expo prebuild --platform ios
grep -i tvos ios/Podfile
grep -iE 'appletvos|TVOS_DEPLOYMENT_TARGET' ios/*.xcodeproj/project.pbxproj
pnpm run tvos
```

Choose an Apple TV simulator. Record build and launch separately. For an already installed development build, run `pnpm start` or `EXPO_PUBLIC_EMPTY_LINEUP=1 pnpm start` with a fresh Metro process. Do not clean generated trees containing unreviewed changes. No cloud build or account is required for these local simulator checks.
