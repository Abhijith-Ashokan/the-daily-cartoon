# Architecture and trust boundaries

## Present in v0.0.1

`tv-app/index.ts` registers one TypeScript entry. Expo's Android and iOS build pipelines become Android TV and tvOS through the TV fork and the always-enabled config plugin. The TV guard rejects mobile execution. App configuration holds the display name and provisional package IDs. The two synthetic assets in `src/fixtures.ts` model an already authorized list, never a library.

`App` owns the current tile and in-memory positions keyed by fixture ID. `FocusButton` delegates D-pad movement to native Pressable, asks for preferred focus once, and highlights actual focus. `Player` owns a single expo-video instance, observes status, playing, time and end events, and handles Back/Menu. Android delegates the media key to Expo Video’s native session. The tvOS handler accepts key release and actionless taps. `playback.ts` isolates transport commands. Time samples are debug evidence only. They do not measure viewing or mark completion. Process exit loses resume state.

Generated assets live inside Metro's project root. `scripts/qa` has an independent lock and simulated renderer so lint, isolated TypeScript and interaction checks remain possible offline. It is never imported into the TV bundle. No empty server or dashboard folders exist. Create real modules at their milestones.

## Standalone proposal · owner review required

See the [ADR](ADR_STANDALONE_ARCHITECTURE.md) for conflicts and alternatives. The parent TV surface and the child presentation call different use cases in one authoritative TypeScript core. A network transfer, if enabled later, can submit staged bytes to the parent import flow only. No management server is needed to watch.

| Boundary | Proposed contract |
|---|---|
| Storage | Open authorized root, report capabilities and space, enumerate opaque children, create exclusively, stream and verify, relocate within root when safe. Return typed denied, offline, changed, full and unsupported results. Native handles stay local. |
| Library | Parent-only initialize, reconnect, inspect jobs, correct identities and approve recovery. Child reads only a current programme projection. Never send the index to a screen to filter. |
| Persistence | Transaction over typed records, schema migration, consistent snapshot, validated restore. Use internal private SQLite behind the adapter. Evaluate [expo-sqlite](https://docs.expo.dev/versions/latest/sdk/sqlite/) against the pinned SDK before adding anything. |
| Inspection | Given a scoped asset handle, return tracks, dimensions, duration, checksum, size, optional artwork and compatibility evidence. Hash and decode off the JS thread. |
| Playback | Resolve authorized programme ID to a short-lived source for the native player after checking the active library and asset. Report typed failures. Keep programme metadata separate from locators. |
| Import and transfer | Import owns durable job IDs, transitions and idempotent retry. An optional receiver consumes a bounded native byte stream into a job, returning byte count, digest or cancellation. No filename-to-path API. |
| Future programming | Inject clock, timezone, selection seed and transactions. Progression records immutable first completion and separate resume state per episode. Daily selection consumes eligibility and persists ordered references. Neither engine ships in v0.0.2. |

Keep contracts small and introduce them as tested uses appear. Domain types contain IDs, metadata and results only. Android URIs, Expo modules, paths, SQL and Node APIs stay in adapters. The [storage proposal](MANAGED_STORAGE_SPEC.md) and [library format](LIBRARY_FORMAT.md) specify persistence and failure handling. The [security model](SECURITY_MODEL.md) covers caller trust, transport and recovery.

For future connected mode, separate versioned child and admin APIs. Recheck pairing, role, revocation, lineup and asset for metadata, artwork, playback and every Range request. Validate event sessions. Resolve approved roots without traversal or symlink escape. Never expose raw paths, permanent playback URLs or an unrestricted catalogue. The server becomes authoritative for that library. No external service has been built.
