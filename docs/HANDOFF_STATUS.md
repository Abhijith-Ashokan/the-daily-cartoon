# v0.0.1 · foundation remediation · 14 December 2026

**Not accepted.** Continue remediation in a session with the required host access. No v0.0.2 work, tag, remote, push, external account, paid build or system installation.

## Latest retry · 14 December, 13:42 CET

Resumed from `6c01d72` on main with a clean working tree and preserved `10d9baf`. Git integrity passed, no remote was configured and the same .git read-only mount remained visible. See the [new command log](evidence/resume.txt) for the actual environment.

- This Codex shell denied IPv4 and IPv6 socket creation. Automatic approval review rejected the npm connectivity probe because the session cannot escalate. The normal install returned ERR_PNPM_META_FETCH_FAIL. The existing pnpm store contained the pinned TypeScript and React types, but lacked Expo, Expo Video, React 19.3.0, RN TV and config-tv at the requested versions.
- Added [check-app.sh](../scripts/check-app.sh) to run the real app installation, direct dependency checks, full TypeScript check, Expo checks and clean frozen install as a single command. It stops on the first failure. No lockfile was produced during the retry. The full project compiler was also run directly and exited 2 with missing dependencies.
- SDK, emulator and /dev/kvm remained unavailable. Preflight found 2,486 MiB available RAM, below the local 3 GiB launch margin. No APK, device run, playback log or screenshot was produced.

Resume within this milestone with `./scripts/check-app.sh` from the repository root in an environment with npm access. It can run before KVM access is resolved. Then follow the Android [build and device steps](ENVIRONMENT.md#android-cli-setup-and-build). Do not use the QA lock as the application lock.

The offline rerun passed all 12 tests, ESLint, isolated playback typing, source configuration and full FFmpeg decoding for both clips. This does not validate the native player.

## What changed

- Initial commit `10d9bafa977ffd11059f7ec78fd9900724a1188d` preserves the 33 foundation files on main, including the original handoff and independent QA lockfile. The owner-supplied GitHub noreply identity was set with repository-local user.name and user.email only. Git integrity and root path verified.
- Added `scripts/verify_tv.py` to check the declared TV configuration and separately check installed packages or generated native targets when present. Wired the source check into `scripts/check.sh`.
- Added `scripts/android-tv.sh` for preflight and low-memory launch of an already-created HouseholdTV720 AVD. The preflight failed here. No AVD was created or started.
- Updated README, environment, decisions, test plan, roadmap and changelog. Preserved all product rules, shared TV code and synthetic media workflow.

## Measured results

[Command output and exit codes](evidence/remediation.txt) were recorded at the initial commit during remediation. Additional setup attempts and recovery steps are summarized below.

| Check | Result | Evidence |
|---|---|---|
| Git | Partial | Explicit metadata path works, fsck exits 0, no remotes. Ordinary git status exits 128 because .git is a read-only tmpfs mount over a writable ext4 project. No host files were removed. |
| Source compatibility | Pass at configuration level | SDK 58.0.17 candidate, React 19.3.0, RN TV alias 0.88.0-0, config-tv 0.1.7 with isTV true, expo-video 58.0.14. Source check exits 0. [Version references](ENVIRONMENT.md#pinned-baseline-and-sources). |
| QA reproducibility | Pass after cache preparation | Initial cold frozen attempt lacked registry metadata for regexpp. Offline resolution in a separate directory reproduced the committed QA lock byte for byte. Fresh frozen install reused all 119 packages, exit 0. No app dependencies supplied by this lock. |
| Automated checks | Pass | Clean QA tree and project run each passed the same 12 tests with zero skips. Seven transport cases and five simulated React cases. ESLint and strict checking of playback.ts each exited 0. |
| Media | Pass | Regenerated and fully decoded both 18 s, 960×540 H.264 yuv420p MP4s with AAC 48 kHz. No TV decoder evidence. |
| Native dependency resolution | Blocked | Approved pnpm install failed with ERR_PNPM_META_FETCH_FAIL, exit 1. Offline install lacked config-tv metadata, exit 1. Store also lacked Expo, the TV fork and expo-video. No tv-app/pnpm-lock.yaml, clean app installation or executable Expo CLI. |
| Full application tsc | Failed, exit 2 | Missing expo/tsconfig.base, React, React Native and Expo types. Rerun after dependency installation to distinguish any remaining app errors. |
| Android TV | Blocked | SDK platform-tools only. OpenJDK 25 installed. JDK 17, Android SDK 37 build components, Gradle wrapper, emulator and TV image absent. VT-x and KVM modules visible, /dev/kvm absent. Preflight exit 1 with 2,416 MiB available. |
| Android behavior | Not run | No APK, launch, D-pad, focus, selection, native player, pause, seek, resume, replay, Back, empty or error-state result. No genuine screenshots or runtime log to attach. [Evidence checklist](TEST_PLAN.md#remediation-checks-and-evidence). |
| Apple TV | Source only | iOS pipeline declared with TV plugin. Generated Podfile and Xcode target unavailable. No native configuration pass, compilation, simulator launch or hardware test. [Mac setup and risks](ENVIRONMENT.md#apple-tv-readiness). |

## Blocking conditions and approvals

Both IPv4 and IPv6 socket creation returned EPERM. The request to allow an npm registry HEAD check was automatically rejected because this execution profile disables sandbox escalation. Subsequent ordinary npm, Google SDK and Adoptium requests failed. User approval for project-local downloads, build and TV emulator has been given. A new execution context with the appropriate access is required, not a repeat of that approval. No permission or system changes were authorized. Preserve interactive license review.

The owner plans a private repository named the-daily-cartoon. Request explicit approval before creating a remote or pushing.

## Reproduce from this laptop

```sh
cd /home/abhi/Projects/the-daily-cartoon
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$PWD/.local/bin:$PATH"
./scripts/check.sh
./scripts/android-tv.sh --check
git --git-dir=.local/git status --short --branch
git --git-dir=.local/git log -2 --oneline
git --git-dir=.local/git fsck --full
git --git-dir=.local/git remote -v
```

## Next actions within v0.0.1

1. Inspect the host's actual .git path and restore normal discovery without replacing existing metadata. See [Git recovery](ENVIRONMENT.md#local-git).
2. In a network-enabled development session resolve and inspect the app graph, create and commit its actual lock, verify a clean frozen installation, full type check and native target generation. Follow the [runbook](ENVIRONMENT.md#native-runbook).
3. Verify host KVM and memory, provision Android build tools and the TV target, then run the native protocol and capture genuine screenshots and logs. A suitable physical TV is an alternative if the emulator cannot fit.
4. Keep tvOS generated configuration, build and runtime findings separate. Return for review. The media server milestone stays on hold.
