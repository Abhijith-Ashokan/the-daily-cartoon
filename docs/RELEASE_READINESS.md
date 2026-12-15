# v0.0.1 release review

> Historical pre-publication record. The owner subsequently confirmed acceptance and private publication. See [current handoff](HANDOFF_STATUS.md). The gates below describe the original review only.

The Android TV foundation has provisional owner acceptance. Final milestone acceptance and approval to publish are separate gates. The local APK is for the x86_64 test emulator. No app-store distribution or GitHub attachment is planned.

## Proposed GitHub configuration

| Setting | Value |
|---|---|
| Owner | `Abhijith-Ashokan` |
| Repository | `the-daily-cartoon` |
| Visibility | Private |
| Default branch | `main` |
| Release tag | `v0.0.1` on the exact accepted commit |
| Initial contents | Empty repository, no generated README, license or ignore file |
| Publication scope | Existing main history and the approved tag only. No APK, local refs, build outputs or extra branches. |

This table records the configuration for review. No repository, remote or tag has been created. After acceptance, request explicit approval to create the private repository, tag and push. Check the destination is available before creating it. Verify private visibility before sending code. Stop if an unexpected repository already exists. Confirm the remote branch, default branch, tag target and visibility after publication. Do not start v0.0.2.

## Privacy review

Severity reflects exposure to anyone who can read the planned private repository. Earlier versions remain accessible in Git. Redacting the latest files does not remove that history.

| Severity | Location | Finding and handling |
|---|---|---|
| Moderate | `docs/INITIAL_HANDOFF.md` in 10d9baf, 6c01d72 and 06acd24 | Owner name and nickname, home-directory username and absolute checkout path. Redacted in 677a708. |
| Moderate | `docs/ENVIRONMENT.md` and `docs/HANDOFF_STATUS.md` in those same three commits | Home-directory username and absolute checkout paths in observations and commands. Redacted in 677a708. |
| Moderate | `docs/evidence/remediation.txt` in 6c01d72 and 06acd24, and `docs/evidence/resume.txt` in 06acd24 | Local paths in command output and diagnostics. Replaced with placeholders in 677a708. |
| Low | Author and committer fields in Git history | The approved author name and GitHub noreply address identify the account. The same identity is retained. |
| Low | `docs/INITIAL_HANDOFF.md`, `docs/ENVIRONMENT.md`, `docs/evidence/remediation.txt` and `docs/evidence/resume.txt` | Host hardware, OS, memory, filesystem or permission details. Useful for reproducing build and emulator constraints. |
| Informational | `docs/DECISIONS.md`, `docs/DEVELOPMENT_PLAN.md` and this file | Intended GitHub account and destination. |
| Informational | `tv-app/pnpm-lock.yaml` | A public upstream maintainer address is embedded in the glob deprecation message. Keep the verified lock intact. |

**Owner review is required.** Preserving all prior commits will share the historical identifiers with repository readers. If that exposure is unacceptable, keep publication on hold. No history was rewritten.

## Scope of the local audit

The review covered tracked and proposed files, reachable commit headers and messages, paths, modes and distinct blobs. Local checks included credentials, private keys, authenticated URLs, local paths, email addresses, embedded data, media, SDK and dependency directories, and build or cache files. The app and QA locks matched all 13 direct pins and contained SHA-512 integrity records for 484 and 119 resolutions respectively. Both locks are unchanged from 677a708. The ignore checks covered 20 exclusions, four intended inclusions and the new local archive. The two synthetic scenes originate in `scripts/generate_media.py`.

No suspected credentials, private keys, personal or commercial media, SDK binaries, vendored dependency trees, native builds, local Codex settings or unnecessary generated artifacts were identified in the proposed publication. The two dependency locks are intentional. The APK, checksum, signing material, test screenshots and local tools remain ignored. Pattern matching and manual review cannot guarantee the absence of every possible secret.

## Standalone artifact

| Field | Verified value |
|---|---|
| Local archive | `builds/v0.0.1/android-tv/the-daily-cartoon-v0.0.1-x86_64.apk` |
| Package | `local.household.tvprobe`, version 0.0.1, code 1 |
| Target | x86_64, Android TV Leanback, compile SDK 37, target 36 |
| Signing | Release variant, non-debuggable, Android Debug certificate, APK Signature Scheme v2, one signer. Local sideloading only. |
| Size | 30,365,150 bytes |
| SHA-256 | `99554113599482cb172c8cc50bbe1a79665ca7ff271e93cc802e34c549eb2c4a` |
| Embedded content | `assets/index.android.bundle` (1,273,184 bytes), two synthetic MP4s and two JPEGs. All four media hashes matched their source files. |

Only the Metro-dependent debug APK existed before this review. The standalone build took 5 min 21 s with 275 Gradle tasks, including 33 up to date. Gradle reported deprecated APIs. The original implementation and dependency pins were retained. This artifact’s checksum identifies this particular build. A fresh build may have a different checksum.

Physical remote operation, audible output, extended stability and tvOS compilation/runtime remain deferred. The emulator ABI does not cover ARM devices.

## Verification results · 14 December 2026

| Check | Result |
|---|---|
| `./scripts/build-tv.sh` | Pass. Assembled the release APK with cached project tools and a single Gradle worker. The old debug APK failed the standalone check as expected. |
| Memory guard | Pass. Refused launch at 3,035 MiB. The subsequent headless run started at 4,545 MiB with host KVM. The threshold stayed at 3,072 MiB. |
| `./scripts/test-tv.sh --verify` | Pass. Dedicated Google TV API 36 x86_64 AVD, 1280×720. The installed base APK matched the archive digest. Cold launch succeeded with no Metro listener or port 8081 reverse, checked before and after playback. |
| Sunset Sail | Pass. The boat moved, paused and returned to the first tile. 1,765 RGB channel samples changed between moving frames and zero while paused. |
| Moonlight Express | Pass. The train moved, paused and returned to the second tile. 1,300 samples changed between moving frames and zero while paused. |
| Start, reuse and stop | Pass. Two headless manual-mode launches skipped installation and reused the same emulator process. Two stop calls succeeded. The managed emulator and dedicated server closed. The separate ADB server on 5037 stayed available. |
| Source checks | Pass. ESLint, full application TypeScript, generated target markers, Bash syntax, Python compilation and Git whitespace checks. |
| Archive | Pass. Compared the copied file byte for byte, reverified signature, bundle and all four assets, and checked SHA256SUMS. Both archive files are ignored. |

The frame checks exclude the control bar. Twelve local screenshots from the two selections were visually reviewed. They remain under `.local/tv-run/` and are excluded from Git. The earlier [debug report](evidence/android-tv.txt) separately records seeking, independent resume, repeated replay, Restart, empty state and recovery from invalid synthetic media. The standalone run tested the normal lineup.

## Next gate

Present the final commit ID and results to the owner. Confirm acceptance of the deferred checks and historical disclosures. Obtain explicit final permission before creating the private repository, tagging the accepted commit or pushing. No release tag or v0.0.2 work is authorized by this report.
