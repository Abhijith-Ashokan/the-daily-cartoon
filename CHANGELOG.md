# Changelog

## Unreleased · v0.0.2 Phase A · 2026-12-15

- Drafted a separate manual Google TV storage experiment locally after approval. Added 19 offline harness checks, isolated signed helper preparation, three interruption boundaries and explicit PASS, FAIL and BLOCKED reporting. [Review and limits](docs/PHASE_A_CLOUD_PROPOSAL.md). No remote execution.
- Added three offline FAT32 probes for preseeded media and JSON, interrupted staging and verified recovery. Recorded the [manual cloud proposal](docs/PHASE_A_CLOUD_PROPOSAL.md) for owner review. No workflow created or dispatched.
- Integrated the [accepted cloud workflows](docs/CLOUD_BUILDS.md) through PR #8 with the preserved local feasibility history. Archived and verified the candidate report, playback evidence and both cloud test builds outside tracked source. The v0.0.1 archive and tag remain unchanged.
- Confirmed app-owned MP4 and JSON coexistence under Downloads on virtual removable storage. Documented denied non-owner reads, process loss during virtual eject and checksum recovery after remount. Added checks for synthetic helper permission scope, restart and reinstall behavior.
- Retained the architecture review gate. No production storage changes or cloud jobs.

## Unreleased · v0.0.2 Phase A · 2026-12-14

- Recorded owner acceptance and private publication of v0.0.1. Reconciled the standalone Android TV direction with the original server-first brief.
- Added six disposable host checks to the local suite and isolated Google TV virtual-card, scoped playback and loopback transfer probes. No change to the client or locks.
- Documented the failed directory picker, hardware and security limits, proposed storage and recovery contracts and [owner review gate](docs/FEASIBILITY_V0.0.2.md). Phase B remains on hold. Earlier status entries are historical.

## v0.0.1 · 2026-12-14 · feasibility review, untagged

- Established local Git metadata, project instructions, canonical specification, proposed architecture, decisions, roadmap and verification records.
- Added a TV-only shared Expo probe with two generated programmes, remote focus and Back, session resume, playback controls, replay, empty and playback-error states.
- Added synthetic scene generation, FFprobe validation, full decoding, isolated QA tooling and transport and simulated component tests.
- Open gates include native dependency resolution, full TypeScript compilation, both TV builds and platform validation. See [status](docs/HANDOFF_STATUS.md).

## v0.0.1 · 2026-12-14 · remediation, unaccepted

- Created initial local commit `10d9baf` with repository-only author settings. Verified Git integrity and identified the standard metadata path as a read-only sandbox mount.
- Reproduced the separate 119-package QA lock in a fresh directory, verified a clean frozen install and reran all 12 tests, lint, isolated TypeScript and synthetic media checks.
- Added TV source and generated-target verification, a memory-aware Android emulator launcher, the [diagnostic log](docs/evidence/remediation.txt) and platform-specific validation instructions.
- Native dependency downloads remain blocked by sandbox network policy. No native lock, Android runtime evidence or Apple build is claimed. No remote or v0.0.2 work.

## v0.0.1 · 2026-12-14 · resumed environment check

- Preserved both local commits and the application. Added a single [app verification command](scripts/check-app.sh) for dependency resolution, full TypeScript, Expo and clean frozen installation checks.
- [Retry log](docs/evidence/resume.txt) confirms the network and device restrictions persisted. The app install stopped at registry access. Full project compilation failed on missing dependencies. The 12 offline tests, lint, isolated type check and synthetic clip decoding passed. Android TV runtime validation remains open.

## v0.0.1 · 2026-12-14 · local validation, awaiting review

- Verified the actual TV dependency lock and clean frozen installation with Expo 58.1.3, TypeScript 6.0.3 and the TV fork. Fixed local Expo cache handling and strengthened generated TV configuration checks.
- Built and inspected the x86_64 Android debug APK. Tested it on the Android 16 Google TV emulator with synthetic media. Fixed 720p clipping, duplicate media-key toggles, unavailable Replay after end and missing Back focus on errors. Added regression coverage.
- Verified Apple TV target generation on Linux. Audible output, physical devices, Apple compilation and tvOS runtime remain open. See [validation status](docs/HANDOFF_STATUS.md).
- Added ignore rules for local settings and build artifacts. Redacted personal paths and the handoff name in the current tree. Preserved previous commits and documented the remaining historical identifiers.
- Added private GitHub publication as the last v0.0.1 step after acceptance and explicit final approval. No repository creation, tag, push or v0.0.2 work.

## v0.0.1 · 2026-12-14 · release candidate, local only

- Produced a self-contained, locally debug-key-signed x86_64 release APK with embedded JavaScript, synthetic clips and artwork. Verified both titles on Google TV with Metro stopped. Archived the APK and checksum outside source control.
- Added local build, test and stop commands. Verified cold launch, motion, pause, Back, reuse without reinstallation, low-memory refusal and scoped shutdown.
- Recorded the private GitHub configuration and [privacy review](docs/RELEASE_READINESS.md). All existing commits remain intact. Final acceptance and publication approval are pending.
- Deferred physical remote operation, audible output, extended stability and tvOS compilation/runtime. No v0.0.2 work.
