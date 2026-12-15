# Standalone architecture decision record · v0.0.2 Phase A

14 December 2026. **Owner direction received. Implementation design proposed for review.** This record reconciles the new brief before experiments. The original handoff and release report describe the earlier milestone. The owner confirms v0.0.1 acceptance and private publication. The old hold is replaced by a stop after Phase A. No release, external server or programme engine is authorized here.

| Earlier assumption | Current requirement and consequence |
|---|---|
| Linux server and LAN required, thin client on two MVP platforms | Standalone Android TV / Google TV first. The TV owns persistence, authorization, programming and playback offline. Apple TV follows via an optional external host. Keep one TS client and validate platforms independently. |
| Only the server can decide | Preserve a single authoritative engine per library. In standalone it lives in the TV application, in connected mode on the server. Treat UI state, IPC, browser, drive metadata and device reports as untrusted. Never let a screen authorize itself. |
| Scan in place without copies, FFprobe on Linux, HTTP Range playback | Parent grants a dedicated directory. Use verified staged copies for organization, retain originals, inspect locally and play directly through scoped sources. Keep FFprobe for fixtures. Defer authenticated Range delivery to connected mode. |
| Separate always-available web dashboard | TV PIN setup and controls must work without connectivity. Optional time-limited local Studio management belongs to v0.0.6. No listener in the product now. |
| v0.0.2 implements a media server | Managed storage and recovery first. Only isolated probes and design here. The old 50-file integration smoke test is distinct from the 500-entry index target. Specials may be represented without scheduling them. |

## Recommendation pending approval

Use pure TypeScript use cases with explicit adapters as outlined in [architecture](ARCHITECTURE.md). Preserve Expo, RN TV and expo-video. Keep volume handles, native streams, codecs and SQLite connections outside the portable core. Avoid a local HTTP dependency on the playback path. Running an in-process engine avoids a separate daemon on a suspended TV. It does mean the UI and engine share an OS identity. Enforce the application boundary in code and test it, without claiming protection from a compromised process.

No Python service exists to migrate. FastAPI has mature validation and migration options for a future Linux host but would require a language boundary or a second rules implementation. Evaluate a Node/TypeScript host with the same core, clock and conformance suite when connected mode starts. That choice still needs secure transport, pairing, revocation, byte ranges, multi-TV consistency and independent host persistence tests. Do not mix Node APIs into TV code or operate two writers against the same snapshot. Keep the existing isolated Python tooling.
