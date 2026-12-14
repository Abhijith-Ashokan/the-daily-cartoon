# Changelog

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
