# Acceptance and test plan

See [handoff status](HANDOFF_STATUS.md) for measured results. Use **pass**, **partial**, **blocked**, **fail** and **not run** at the narrowest applicable scope.

## Foundation checks

From the repository root, `./scripts/check.sh` runs media generation and verification, the seven Node transport cases, five simulated component cases, ESLint and strict checking of playback.ts. The independent JS DOM harness transpiles the actual TSX, substitutes React Native and Expo bindings and invokes focus, input and player callbacks. It lacks layout, platform types, a real remote and a decoder. Run the full app check separately with `cd tv-app && pnpm run typecheck`.

## Native protocol · repeat on Android TV and tvOS

Record OS, hardware or simulator, toolchain, build result, time, observed behavior and sanitized logs for **each** run. Keep compilation and runtime as separate rows. Never record private media paths or credentials.

1. Prebuild and inspect TV targets per the [runbook](ENVIRONMENT.md#native-runbook). Build and launch on a TV target. Verify landscape safe margins, clear titles, no clipping or touch dependency, and a single strong initial focus. Confirm a directional press moves exactly once between tiles without trapping focus.
2. Select each tile. Observe matching motion and audio. Look for local debug entries with the TV probe prefix for status, playing and one-second time samples. Verify ready, start, progress, pause and resume. Idle while paused and check the playhead stays still. Test the dedicated Play/Pause key and Select separately.
3. Seek five seconds in both directions, including edges while paused. Compare against visible motion and subsequent samples. Record timestamp jitter, whether end is emitted on a seek to duration, and native buffering transitions. Check that buffering after pause does not start playback again. Never infer unique coverage from time deltas alone.
4. Back/Menu during play must stop audio, return to the same tile and leave the other tile's position untouched. Reopen to check in-memory resume. Home Back must be handed to the OS. Test repeated Back during loading.
5. Play to the end. Observe playToEnd, immediate replay and Restart several times. Confirm both programmes are still available. Restarting the process may clear probe resume positions.
6. Restart Metro with the empty flag and check the calm state. For a debug fault, substitute a broken **synthetic** clip locally and rebuild or reload. Confirm a distinct error, Back and retry after regeneration. Missing assets at bundle time are a build failure, not a runtime error test.
7. Test a real remote and long-session stability on each physical platform before MVP sign-off. A browser or keyboard pass can support layout review only.

## Future MVP acceptance · all not run

Use an injectable clock, isolated temporary databases and seeded selection. Do not change the host date. Exercise business logic, API authorization and real device integration separately.

| Cases | Required result |
|---|---|
| Import five synthetic shows with ten episodes each, repeat scan | 50 valid assets, stable IDs and order, no source copies. Separate unsupported, broken and missing fixtures. |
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
| Full, partial, open-ended, suffix and unsatisfiable ranges | Correct MIME, byte bounds, lengths and 200/206/416 responses. Authorize every request. |
| Network loss, bad file, missing storage | Recover truthfully with no unauthorized substitute or false sign-off. |
| Internet disconnected, LAN available | Scheduling, playback, pairing and administration remain usable locally. |
| Android TV emulator, Apple TV simulator and both physical devices | Record compilation and runtime independently. Verify focus, Back, channels, audio/video, LAN seeking, readable layout and stability. |
