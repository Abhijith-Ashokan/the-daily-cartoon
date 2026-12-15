# Milestones and gates

Owner's revised sequence. Scope describes goals. [Handoff](HANDOFF_STATUS.md) and the [Phase A report](FEASIBILITY_V0.0.2.md) describe measured results.

| Version | Scope and next gate |
|---|---|
| v0.0.1 | Foundation accepted and privately published per owner. Preserve tag, history, APK and [release evidence](RELEASE_READINESS.md). Audio, physical remote, stability and native tvOS remain open. |
| v0.0.2 | Managed storage and media library. **Stop after feasibility and architecture review materials.** Explicit approval before [Phase B](V0.0.2_IMPLEMENTATION_PLAN.md), separate validation before release. |
| v0.0.3 | Progression. Test independent order, immutable first completion, cooldown, gaps, replays and restart with an injected clock. |
| v0.0.4 | Daily programming. Persist atomic lineups, test variety counts, fair reruns, DST, concurrency and no accumulation. |
| v0.0.5 | Integrated TV experience. Remote navigation, authorized channels, playback, empty and error states, no leakage. |
| v0.0.6 | PIN-protected administration, TDC Studio, secure optional LAN pairing and streaming transfers. Offline TV controls remain sufficient. |
| v0.1.0 | Standalone Android TV / Google TV MVP. Validate household setup and offline operation with real portable drives, physical remotes, audio and stability per supported model. |
| v0.1.x | Stabilization, optional external server and Apple TV integration. Test authenticated media and pairing, macOS build, simulator and physical clients independently. |
| v0.2.0 | Samsung Tizen, LG webOS and Amazon Fire TV expansion subject to independent platform gates including separate Fire OS and Vega OS checks. |
| v1.0.0 | Public release subject to security review, production readiness, certification and separate authorization. |

## Accepted infrastructure · 14 December 2026

[GitHub Actions through PR #8](CLOUD_BUILDS.md) is the accepted baseline for source checks, per-ABI manual test builds, exact x86_64 emulator playback and same-source candidate validation. Preserve the existing workflows and short retention. Prefer reusing matching evidence and avoid rerunning accepted jobs. These runs cover the foundation commit only. Phase A still requires review, and later managed storage changes need their own runtime evidence. ARM64 hardware, actual USB, household LAN, tvOS, production signing and public release remain independent gates.

## Publication gate

Recheck the exact candidate, history, ignored artifacts, locks, privacy findings and unresolved evidence. Preserve prior commitments and disclosures. Acceptance does not authorize tagging, pushing, repository operations or store submission. Seek separate explicit approval for each release action.
