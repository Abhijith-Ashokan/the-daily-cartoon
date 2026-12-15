# Acceptance and test plan

See [handoff status](HANDOFF_STATUS.md) for measured results. Use **pass**, **partial**, **blocked**, **fail** and **not run** at the narrowest applicable scope.

## v0.0.2 Phase A

See [measured results](FEASIBILITY_V0.0.2.md) and [commands](ENVIRONMENT.md#phase-a-probe-runbook). Host tests and Android experiments are separate from Phase B acceptance. Read the Android probe output and inspect the screenshots. A zero exit alone does not establish a working picker, MediaStore operations, error screen or physical support.

| Failure or requirement | Phase A result | Remaining acceptance test |
|---|---|---|
| Offline direct play | Pass for scoped virtual-card file without Metro | Disconnect internet and LAN, cold boot the actual index, test long seeks, resume, replay, Restart, storage deltas and audio. |
| Storage loss during playback or import | Partial. Virtual eject with an open, synced 64 KiB stage lost writer state. Partial retained, ready count unchanged, three owned digests recovered after remount. Host I/O errors also injected | Detach during long unbuffered play, copy, verification, move and snapshot. No substitute, phantom completion or partial playback. Reopen after verified rebind. |
| Permission revocation | Partial. Provider read revocation produced focused playback error | Acquire a real tree, force-stop, reboot, revoke while idle and active, retry only after fresh grant. |
| Application termination | Partial. Abrupt host writer exit rolled back SQLite and retained stage | Kill Android app at every transition. Reopen idempotently with originals intact and one committed identity. |
| Space and interruptions | Partial. Injected ENOSPC, rejected excess request, bad digest and cut session | Exhaust a disposable volume, test unknown space, >4 GiB sizes where supported, cancellation, standby, expiry, retry and orphan reconciliation. |
| Duplicate content and collisions | Partial. Host hash uniqueness, exclusive open and HTTP 409 | Reimport renamed media, same episode with different bytes, repeated segments, ambiguous folders, case and normalization conflicts. No silent replacement. |
| Invalid names or media | Partial. Traversal request rejected and FFprobe rejected bad bytes | Malformed Unicode, absolute paths, links, overlong and reserved names, broken tracks, unsupported codecs, opaque or nonseekable sources. Route to review. |
| Database and portable recovery | Partial. 500 fixture rows, clean rebuild from snapshot and incomplete generation rejected | Corrupt DB and manifests, rollback migrations, restore actual portable IDs and verify every asset. Never reauthorize from a drive. |
| Same or different drive | Partial. Host identity mismatch and returning marker, virtual volume state changes and owned URI rereads | Swap drives and clones, rebind existing library, no write before match. |
| External media and metadata | Partial. FAT32 host enumeration, SHA-256 and full pipe decode passed. Android denied another package's ungranted rows. | Bound MediaStore indexing, navigate system consent by remote, hash the preseeded file and play that URI directly. Check JSON independently. |
| Interrupted FAT32 stages | Host pass. Missing image, partial, equal-size corruption, complete uncommitted bytes, truncated sidecar and case conflict left one verified active identity. Bad committed digest rejected. | Repeat reconciliation after an Android process loss and virtual unmount. Confirm no partial becomes playable, the original survives and retry is idempotent. |
| Reinstall and other TV | Blocked. Single-item grant and helper reinstall APKs prepared. Memory preflight refused startup. No real tree on this image. | Fresh authorization after uninstall and on another supported TV. Test independent recovery, stale grants and missing files. |
| Physical USB and LAN | Blocked | Record manufacturer, model, firmware, port current, filesystem, write and seek results, remote input and optional paired LAN session separately. |
| Apple TV | Generated target markers pass, native build and runtime blocked on Linux | Connected-mode milestone on Mac, simulator and physical TV. |

The [three standalone FAT32 tests](ENVIRONMENT.md#offline-fat32-probes) passed on December 15. Source CI checks their Python syntax through the existing check script. Runtime requires local SDK image tooling and mtools. See the [five proposed guest checks](PHASE_A_CLOUD_PROPOSAL.md#required-observations) for explicit pass and blocked criteria. A local draft now exists. [Offline review](PHASE_A_CLOUD_PROPOSAL.md#review-summary) records 19 additional host tests, three JVM interruption boundaries and the signed APK checks. The draft uses only PASS, FAIL and BLOCKED. Unreached or unsupported cases remain BLOCKED. There are no new guest results.

## Accepted infrastructure and additional local regression coverage

The [December 14 baseline](CLOUD_BUILDS.md) passed source CI (49399145169), x86_64 build (49401072480), ARM64 build (49401087281), Google TV playback (49403863181) and candidate validation (49404981555). Only the x86_64 APK ran. On December 15, checked the archived evidence locally without rerunning acceptance. The expanded local suite passed 7 fixture/manifest tests, 14 Node tests and 7 disposable ABI verifier cases (28 total), both decodes, full TypeScript, isolated types and ESLint. The ABI tests use mock badging and ZIP fixtures. The actual APK evidence is separate.

The scoped-storage follow-up recorded a failed JSON write through MediaStore.Files in Movies, successful owned JSON and MP4 rows together under Downloads, successful restart and remount digest checks and denied non-owner opens. Use a fresh read-only run with the two helper package names absent. Retain the authorization boundaries and see [detailed results](FEASIBILITY_V0.0.2.md) before approving any layout changes.

## Source CI

The [existing workflow](../.github/workflows/ci.yml) runs the full app check, independent frozen QA install and `bash scripts/check.sh`. Keep fast synthetic checks there. The manifest test requires distinct package identities, no shared UID, backup disabled, only INTERNET on the owner, no observer permissions and a non-exported provider. XML and syntax checks do not build APKs or establish OS enforcement. Repeat native tests separately using the [runbook](ENVIRONMENT.md#phase-a-probe-runbook).

## Foundation checks

From the repository root, `./scripts/check.sh` runs media generation and verification, six disposable host storage tests, the probe manifest permission check, AVD runner and preparation script syntax checks, the seven Node transport cases, seven simulated component cases, ESLint and strict checking of playback.ts. The independent JS DOM harness transpiles the actual TSX, substitutes React Native and Expo bindings and invokes focus, input and player callbacks. It lacks layout, platform types, a real remote and a decoder. Run the full app check separately with `./scripts/check-app.sh`.

## Native protocol · repeat on Android TV and tvOS

Record OS, hardware or simulator, toolchain, build result, time, observed behavior and sanitized logs for **each** run. Keep compilation and runtime as separate rows. Never record private media paths or credentials.

1. Prebuild and inspect TV targets per the [runbook](ENVIRONMENT.md#native-runbook). Build and launch on a TV target. Verify landscape safe margins, clear titles, no clipping or touch dependency, and a single strong initial focus. Confirm a directional press moves exactly once between tiles without trapping focus.
2. Select each tile. Observe matching motion and audio. Look for local debug entries with the TV probe prefix for status, playing and one-second time samples. Verify ready, start, progress, pause and resume. Idle while paused and check the playhead stays still. Test the dedicated Play/Pause key and Select separately.
3. Seek five seconds in both directions, including edges while paused. Compare against visible motion and subsequent samples. Record timestamp jitter, whether end is emitted on a seek to duration, and native buffering transitions. Check that buffering after pause does not start playback again. Never infer unique coverage from time deltas alone.
4. Back/Menu during play must stop audio, return to the same tile and leave the other tile's position untouched. Reopen to check in-memory resume. Home Back must be handed to the OS. Test repeated Back during loading.
5. Play to the end. Observe playToEnd, immediate replay and Restart several times. Confirm both programmes are still available. Restarting the process may clear probe resume positions.
6. Restart Metro with the empty flag and check the calm state. For a debug fault, substitute a broken **synthetic** clip locally and rebuild or reload. Confirm a distinct error, Back and retry after regeneration. Missing assets at bundle time are a build failure, not a runtime error test.
7. Test a real remote and long-session stability on each physical platform before MVP sign-off. A browser or keyboard pass can support layout review only.

## Future integrated acceptance · not run through the product

Use an injectable clock, isolated temporary databases and seeded selection. Do not change the host date. Exercise business logic, API authorization and real device integration separately.

| Cases | Required result |
|---|---|
| Import five synthetic shows with ten episodes each, repeat scan | 50 valid assets, stable IDs and order, verified organization with originals retained. Separate unsupported, broken and missing fixtures. |
| Approved show, missing or incomplete predecessor | First episode may be selected. Later episodes wait. No exposure without lineup selection. |
| First completion, before/exact delay, zero delay | Enforce documented boundary. Eligibility never expands today's lineup. |
| Season transition, gap, duplicate or ambiguous number | Correct progression or explicit parent correction. No silent skip. |
| Repeated segments, seek to end, short clips, credits, replay | Count unique played segments only. First completion timestamp is immutable. |
| Unfinished episode, missed days, long absence | Preserve resume and future first-viewing candidacy. No backlog or cascade of unlocks. |
| Daily counts, empty pools, duplicates, rerun rotation | Respect separate caps and total, handle shortage, verify fairness over many days. |
| Restart, concurrent requests, timezone, DST | Same persisted ordered selection within the household day. No additional slots. |
| All programmes completed or replayed | Unlimited replay remains possible during authorization. |
| Parent override, withdrawal, revocation and midnight | Apply agreed current vs next-day rules. Deny expired new sessions and test active session policy separately. |
| Direct locked or expired IDs, thumbnails, streams, child-to-admin access | No metadata or media disclosure. Enforce authentication and device revocation. |
| Folder traversal and symlink escape | Deny outside approved roots, including after index changes. |
| Future connected mode · full, partial, open-ended, suffix and unsatisfiable ranges | Correct MIME, byte bounds, lengths and 200/206/416 responses. Authorize every request. |
| Network loss, bad file, missing storage | Recover truthfully with no unauthorized substitute or false sign-off. |
| Internet and LAN disconnected | Standalone setup, imports, scheduling, playback and PIN administration work offline. Test optional Studio separately with LAN only. |
| Android TV emulator and physical TV, later Apple TV simulator and hardware | Record compilation and runtime independently. Verify focus, Back, channels, audio/video, LAN seeking, readable layout and stability. |

## Remediation checks and evidence

Run `python3 scripts/verify_tv.py` to validate declared dependencies, TV plugin settings, native pipeline names and landscape orientation. Flags `--installed`, `--android` and `--tvos` separately require real packages and generated target files. These checks do not compile a native project. Run `./scripts/check-app.sh` as described in [environment](ENVIRONMENT.md#native-runbook) before reporting full TypeScript or app reproducibility. The isolated suite can succeed while the app install fails.

The [initial log](evidence/remediation.txt) records the isolated QA install. The [app verification log](evidence/app-check.txt) covers the real dependency graph, focused media key regression and generated targets. See [Android TV results](evidence/android-tv.txt) for the emulator run. Audible output and physical remote tests remain open. The Apple TV protocol still requires a Mac. Use only a dedicated test emulator or approved test device with the synthetic app foregrounded. Never save unrelated screens, raw device identifiers or unfiltered logs.

| Evidence label | Required observation |
|---|---|
| 01-home, 02-right, 03-left | Launch on TV, exactly one highlighted tile, D-pad traverses and returns |
| 04-select, 05-playing | Select opens matching scene, progressing frames and audible pulse |
| 06-pause, 07-play | Media key and on-screen controls each toggle once, pause holds position |
| 08-seek, 09-rewind | +5 s and −5 s move the playhead, preserving pause |
| 10-back, 11-resume | Back restores last focus, reopen resumes there, other title independent |
| 12-end, 13-replay | At least two complete replay cycles plus Restart, both tiles retained |
| 14-empty, 15-error | Empty flag gives calm state. Invalid synthetic media gives distinct error with working Back and retry |

Use the [ADB screenshot and input tools](https://developer.android.com/tools/adb) after checking the selected serial and foreground on the host. For example, from the project root:

```sh
mkdir -p .local/android-evidence
adb -s "$ANDROID_SERIAL" shell input keyevent KEYCODE_DPAD_RIGHT
adb -s "$ANDROID_SERIAL" exec-out screencap -p > .local/android-evidence/02-right.png
adb -s "$ANDROID_SERIAL" shell input keyevent KEYCODE_DPAD_CENTER
adb -s "$ANDROID_SERIAL" shell input keyevent KEYCODE_MEDIA_PLAY_PAUSE
adb -s "$ANDROID_SERIAL" shell input keyevent KEYCODE_BACK
```

Record only probe events from React Native DevTools or the development console. If available, scope logcat to the app PID and filter for the literal probe prefix. No log output is inconclusive. Record expected vs observed positions and focus. Review every screenshot and log before attaching. A command returning zero alone is insufficient to pass any behavior.

## Publication review

After remediation, repeat the review on the exact candidate before requesting acceptance. Record its full commit ID, command results, relevant warnings, untested behavior and residual privacy findings. Use the [publication gate](DEVELOPMENT_PLAN.md#publication-gate).

- Inventory paths, modes, unique blobs and commit headers/messages across reachable history with `git rev-list --all`, `git ls-tree -r` and `git cat-file`. Check the proposed tree and untracked files too. Inspect matches locally without printing credentials. Include binary or embedded media, private keys, tokens, credential assignments, personal data and machine paths. Review the synthetic generator and any proposed evidence manually.
- Verify `git ls-files -ci --exclude-standard` is empty. Check sensitive and generated paths with `git check-ignore -v`. Confirm the example environment file, fixture instructions and both locks are trackable. Review lock integrity entries, direct versions, TV alias and changes since the last frozen install.
- Review historical identifiers with the owner. Never rewrite commits to remove them without a new owner decision. Keep unrelated local refs and ignored files out of publication.

## Standalone v0.0.1 acceptance

Use the [standalone workflow](ENVIRONMENT.md#standalone-android-tv-workflow) with the existing Android 16 Google TV AVD. Keep the two development and standalone results separate.

1. Verify the debug APK lacks the embedded JS and fixture set. Run `./scripts/build-tv.sh` without an emulator. Require a valid APK signature, a non-debuggable Leanback app, the selected ABI, a nonempty bundle and two MP4s and two JPEGs matching the generated synthetic fixtures by SHA-256.
2. With the development server stopped run `./scripts/test-tv.sh --verify`. Require no listener on 8081, no Metro reverse on that AVD, a matching installed APK digest and a cold activity launch. Target only HouseholdTV720. Check foreground before input and capture.
3. At 1280×720, confirm initial and restored focus on each tile. Check scene colours and two progressing frames per programme. Press the dedicated Play/Pause key, verify the frame holds, then press Back. The automated comparison excludes the controls and counts RGB channels changing by more than 25 at 160×70 resolution. Require at least 100 during playback and at most 10 while paused. Review the saved screenshots if layout or synthetic artwork changes.
4. Verify the standalone APK and archive copy with `apksigner verify`, `aapt2 dump badging`, `stat -c %s` and `sha256sum`. Check the ignored archive directory, both lockfiles, privacy findings and current history before approval.
5. Check that shutdown is idempotent and preserves unrelated ADB and Metro instances. Never stop another project’s server to make a test pass.

**Deferred by the owner** — physical remote operation, audible output, extended stability testing, and tvOS compilation and runtime. Revisit focus, transport and Menu on Apple TV separately. Emulator video motion and Android audio-session state cannot establish audible output.
