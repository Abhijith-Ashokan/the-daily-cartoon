# Milestones and gates

| Version | Scope | Gate | Current state |
|---|---|---|---|
| v0.0.1 | Foundation and TV feasibility | Native evidence, validation report, owner acceptance and separately approved private publication | Standalone Android emulator checks passed. Provisional acceptance, pending final review and publication approval. |
| v0.0.2 | Media server | Scan authorized fixtures, stable metadata, protected streaming, MIME and Range tests including denial cases | Not started |
| v0.0.3 | Progression | Fake-clock coverage, immutable first completion, cooldown, ordered unlock and restart tests | Not started |
| v0.0.4 | Scheduler | Atomic persisted lineup, limits, rerun fairness, DST, concurrency and no accumulation | Not started |
| v0.0.5 | Shared TV integration | Real API, remote home, player, authorized channel switching, empty and error states, no leakage | Not started |
| v0.0.6 | Parent dashboard | Authenticated setup and policy, history, progression override/reset, device pairing/revocation, status | Not started |
| v0.1.0 | Integrated MVP | Local install, offline LAN operation, automated suites, native and physical tests on both platforms | Not started |

Review [actual evidence](HANDOFF_STATUS.md) before changing milestones. See the [release report](RELEASE_READINESS.md) for standalone Android verification and the owner-deferred checks. Do not mark the shared stack proven until both runtime passes exist.

## Final v0.0.1 gate

1. Complete applicable acceptance tests. Report compilation and runtime separately for each platform. Identify any remaining limitations.
2. Audit the final candidate and reachable history for credentials, personal information, copyrighted media and unnecessary files. Verify ignore rules and both dependency locks. Preserve all commits.
3. Update README, decisions, tests, changelog and handoff. Present the commit ID, validation report and audit findings for owner review.
4. Wait for milestone acceptance. Then request explicit final approval for repository creation, tagging and push. Acceptance alone does not authorize publication.
5. Only after approval, create the empty **private** GitHub repository `Abhijith-Ashokan/the-daily-cartoon`. Verify visibility before uploading. Tag the accepted commit `v0.0.1`, push only `main` and that tag, and verify default branch, visibility and commit IDs. Stop for review before v0.0.2.
