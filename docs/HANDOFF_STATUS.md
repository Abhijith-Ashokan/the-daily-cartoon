# v0.0.2 Phase A · 14 December 2026

**Owner review gate.** [Findings and required decisions](FEASIBILITY_V0.0.2.md) · [architecture reconciliation](ADR_STANDALONE_ARCHITECTURE.md) · [next plan](V0.0.2_IMPLEMENTATION_PLAN.md) · [commands](ENVIRONMENT.md#phase-a-probe-runbook). No Phase B implementation, external server, new SDK, production listener, scheduling or progression. No tag or push.

The owner confirmed v0.0.1 acceptance and private publication. Started from clean main at `fa4e949`, equal to the accepted tag and locally cached origin/main. The archive, app, lockfiles, native configuration and memory guards are preserved. Phase A files are checkpointed locally on `codex/v0.0.2-feasibility`. See `git log -1 --oneline` and `git status --short --branch`.

## CI reconciled · 14 December 2026

The owner authenticated Git and fetched origin/main. Verified the full merge ID `c74f6e984b2089108ae6e1ce278966beb7ed28af`. The only new path since the tag was [the workflow](../.github/workflows/ci.yml). Fast-forwarded local main and merged it into the feasibility branch at `f7e55a9`, preserving `927d790` and both histories. No conflicts, reset, push or tag change. The earlier credential blocker is resolved.

The existing job invokes `bash scripts/check.sh`. Extended coverage through that entry point with disposable host fixtures, a check of the probe manifests and syntax checks for the AVD runner and preparation script. The workflow file and runner allocation are unchanged. Validated commands on the prepared local host, including the independent QA frozen install and the app frozen install in a clean temporary directory. No hosted job was dispatched.

```sh
git merge-base --is-ancestor 927d790 HEAD
git merge-base --is-ancestor c74f6e984b2089108ae6e1ce278966beb7ed28af HEAD
git diff --exit-code origin/main -- .github/workflows/ci.yml
git diff --exit-code v0.0.1 -- tv-app scripts/qa
git status --short --branch
```

## Current evidence

| Check | Result |
|---|---|
| Host | `./scripts/check.sh` passed two full synthetic decodes, 6 host storage tests, one probe manifest check, 7 transport and 7 simulated component tests, ESLint and isolated type check. Full `pnpm run typecheck` and `pnpm run lint` passed with the pinned dependencies. Both app type checks and the Expo compatibility check passed. The clean install reused 464 packages with zero downloads and a byte-identical lock. |
| Source and archive | Installed and generated Android and tvOS markers, Bash syntax, Python compilation, whitespace, both unchanged locks, ignored outputs, APK signature, SHA256SUMS, build comparison and embedded fixtures passed. |
| Android TV | Final read-only API 36 Google TV probe exited 0. Virtual FAT32 removable volume, MediaStore owned-video rename/move, native inspection, thumbnail, bounded ADB-forwarded test writes, scoped expo-video playback, paused seek, resume, Back, revoked access error and virtual eject/remount observed. Managed AVD and ADB stopped. |
| Android blockers | **No working system tree picker** on this image. No persisted grant proof, portable recovery in the app, actual USB, LAN, ARM build, audible output, physical remote, long session or installed-library offline acceptance. |
| Apple TV | Generated target markers only. Native compilation and runtime still blocked on Linux. Later platforms untested. |

Updated the root guidance, canonical documents, dedicated design proposals and [test matrix](TEST_PLAN.md). [Host fixtures](../scripts/feasibility/fixtures.py) are independent of TDC. The [AVD harness](../scripts/feasibility/avd.py), helper and preparation script are test-only. Test APKs, SD images and screenshots remain ignored. No personal media or physical drive used.

**Next gate** · Obtain explicit owner decisions on qualified TVs and pickerless support, core and persistence choices, recovery scope, physical test authorization and network trust before implementing the library. Existing v0.0.1 limitations follow for provenance.

## Historical v0.0.1 evidence

## Standalone release candidate

Resumed from `677a708` on main. The [release report](RELEASE_READINESS.md) gives the archive checksum, signing details, test results, privacy findings and proposed private repository configuration. The application code and both locks are unchanged. The original debug APK required Metro.

- Built and archived `builds/v0.0.1/android-tv/the-daily-cartoon-v0.0.1-x86_64.apk` and `SHA256SUMS`. The 30,365,150-byte non-debuggable release variant uses a local debug key. It is intended for x86_64 sideloading.
- Google TV API 36 passed cold launch, both synthetic scenes, motion, pause and Back with Metro stopped. The scripts reused the matching installed APK and AVD, and stopped only managed resources. No test emulator or Metro server was left running.
- **Deferred by the owner** — physical remote operation, audible output, extended stability and tvOS compilation/runtime. The shared stack still needs native Apple validation.

Run from the root with the [existing project tools](ENVIRONMENT.md#standalone-android-tv-workflow). Rebuild only when needed. The archive is preserved separately.

```sh
(cd builds/v0.0.1/android-tv && sha256sum -c SHA256SUMS)
./scripts/build-tv.sh
./scripts/test-tv.sh --verify
# For manual operation
./scripts/test-tv.sh
./scripts/stop-tv.sh
```

## Earlier development build results

Resumed from `06acd24` on main. Standard Git discovery works through the owner-restored pointer to .local/git. The project-specific .codex directory is now ignored. No Git recovery or isolated QA reinstall was needed. The [command log](evidence/app-check.txt) records this run. [Earlier QA evidence](evidence/remediation.txt) and the [previous network failure](evidence/resume.txt) are historical.

| Check | Result | Observation |
|---|---|---|
| Dependency resolution | Pass | Registry HTTP 200. Expo 58.1.3, TypeScript 6.0.3, React 19.3.0, RN TV 0.88.0-0, config-tv 0.1.7, Expo Video 58.0.14 and React types 19.3.3. Single RN TV alias. One transitive glob deprecation. |
| App reproducibility | Pass | `./scripts/check-app.sh` exited 0. Frozen install in a fresh directory reused 464 packages. Lock matched byte for byte. Both full type checks, Expo config, online Expo compatibility and seven transport tests passed. Both synthetic H.264/AAC clips decoded. |
| Focused regressions | Pass | Five simulated cases passed after media-key, replay and error focus fixes. ESLint passed. Other isolated tests retain their earlier results. |
| Android TV build | Pass | Verified project-local JDK and SDK with owner-approved Android SDK terms. Gradle 9.4.1 completed 175 tasks. APK signature, x86_64 libraries, Leanback launch and optional touch verified. |
| Android TV emulator | Partial | [Android evidence](evidence/android-tv.txt) covers Android 16 Google TV at 1280×720. The approved host context exposed KVM. Layout, D-pad focus, both titles, video motion, media and Select toggles, paused ±5 s seeks, Back, independent resume, two full replays, repeated Restart, empty state and error recovery passed. |
| Android limitations | Open | Android reported an active media audio track. Host PulseAudio failed, so audible sound is unverified. Software rendering, color-buffer warnings and two interrupted sessions limit stability evidence. No physical TV, real remote or launcher interaction. |
| Apple TV generation | Pass | Generated Podfile targets tvOS. Xcode project uses appletvos, device family 3 and deployment target 16.4. Expo and ExpoVideo declare tvOS 16.4. Hermes is configured. |
| Apple TV build and runtime | Blocked on Linux | No CocoaPods resolution, Xcode compilation, simulator or physical Apple TV run. Verify framework slices, linking, Menu and media behavior on Mac. |

## Reproduce the development checks

Run from the root. The [runbook](ENVIRONMENT.md#native-runbook) includes verified template generation, the local toolchain exports, build flags and device commands. Preserve existing native trees, caches and Git metadata.

```sh
ROOT="$PWD"
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$ROOT/.local/bin:$ROOT/.venv/bin:$PATH"
export XDG_CACHE_HOME="$ROOT/.local/cache" XDG_DATA_HOME="$ROOT/.local/data" EXPO_NO_TELEMETRY=1
./scripts/check-app.sh
python3 scripts/verify_tv.py --installed --android --tvos
(cd tv-app && pnpm run lint)
node --test --test-isolation=none --test-name-pattern='media key|end event|playback error' scripts/qa/smoke.test.cjs
git status --short --branch
```

The current checkout already contains the local toolchain and AVD. Do not recreate them. Follow the [AVD launch steps](ENVIRONMENT.md#tv-virtual-device-and-launch) only with adequate headroom. Local captures 01–15 under `.local/android-evidence/` are excluded from Git. Check audible output and clean stop on Back with working audio, then record physical remote and stability findings. Use the [Apple runbook](ENVIRONMENT.md#apple-tv-readiness) on a Mac. Keep the two runtime results separate.

## Review and publication

The [release audit](RELEASE_READINESS.md#privacy-review) expands the [earlier checks](evidence/app-check.txt) to the proposed release tree and history. No suspected credentials, third-party media or build artifacts were found in the candidate. **Earlier commits retain the owner name, local username, paths and GitHub noreply identity.** Redactions in the current files do not remove historical disclosures to anyone given repository access. Do not rewrite history.
