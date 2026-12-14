# v0.0.1 · TV feasibility remediation · 14 December 2026

**Not accepted. Android TV emulator checks are partial.** Stay on v0.0.1. No server work, v0.0.2, release tag, remote, push or external account.

## Current results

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

## Reproduce and continue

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

The preliminary [audit](evidence/app-check.txt) covered the three preserved commits, working files, ignore rules and both lockfiles. No suspected credentials, third-party media or build artifacts were found in the candidate. **Earlier commits retain the owner name, local username, paths and GitHub noreply identity.** Redactions in the current files do not remove historical disclosures to anyone given repository access. Do not rewrite history.

Present the validation report and these limitations for owner review. Complete the [final publication checks](TEST_PLAN.md#publication-review) on the accepted candidate. After acceptance request separate final approval for private repository creation, tagging and push per the [milestone plan](DEVELOPMENT_PLAN.md#final-v001-gate). No GitHub operation has been performed. Do not start v0.0.2.
