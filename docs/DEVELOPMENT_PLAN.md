# Milestones and gates

| Version | Scope | Gate | Current state |
|---|---|---|---|
| v0.0.1 | Foundation and TV feasibility | Canonical docs, environment audit, shared TV probe, synthetic media, evidence and explicit blockers | Partial, ready for owner review |
| v0.0.2 | Media server | Scan authorized fixtures, stable metadata, protected streaming, MIME and Range tests including denial cases | Not started |
| v0.0.3 | Progression | Fake-clock coverage, immutable first completion, cooldown, ordered unlock and restart tests | Not started |
| v0.0.4 | Scheduler | Atomic persisted lineup, limits, rerun fairness, DST, concurrency and no accumulation | Not started |
| v0.0.5 | Shared TV integration | Real API, remote home, player, authorized channel switching, empty and error states, no leakage | Not started |
| v0.0.6 | Parent dashboard | Authenticated setup and policy, history, progression override/reset, device pairing/revocation, status | Not started |
| v0.1.0 | Integrated MVP | Local install, offline LAN operation, automated suites, native and physical tests on both platforms | Not started |

Review [actual evidence](HANDOFF_STATUS.md) before changing milestones. Pause after v0.0.1. If the owner accepts the documented native blockers, the next independent task is server fixture indexing and protected byte-range delivery. Keep unresolved TV validation visible while server work proceeds. Do not mark the shared stack proven until both runtime passes exist.

At every gate update decisions, tests, changelog and handoff. No release tag without a satisfied gate and explicit owner authorization.
