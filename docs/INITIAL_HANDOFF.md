# The Daily Cartoon | Codex development handoff

**Status:** Approved product direction; initial implementation not yet verified  
**Working name:** The Daily Cartoon (TDC), subject to change  
**Target release:** v0.1.0 MVP  
**Local repository:** `$ROOT`
**Owner:** [redacted]
**Handoff date:** 2026-12-14

> The owner name and local checkout path are redacted in this copy. The original remains in local history.

## 1. Assignment to Codex

Act as the implementation engineer for this project. Establish a clean local Git repository, write the authoritative engineering documentation, assess the development environment, and complete the initial cross-platform technical feasibility milestone. Carry out safe, repo-local work rather than merely returning a plan. The subsequent milestones are described here for context; do not implement the entire MVP in the first run.

Inspect the target directory before creating or modifying anything. If it already contains a repository, inspect its status and existing work, reconcile non-conflicting files, and preserve the owner's changes. Do not initialize a nested repository. If an earlier `TimeTV` directory exists, report it without moving, deleting, or modifying it. Use a local repository only; no remote creation, publication, paid builds, external account setup, system-level installations or destructive changes without explicit approval. Work only in the project directory except for read-only environment checks and ordinary tool-managed caches. Do not use sudo. Never expose secrets or real personal media in logs, test artifacts, or commits.

## 2. Product vision and decisions

Create a private, local-first television experience for children. It should evoke old cable TV programming, where a limited selection of shows and reruns was available on a given day. Unlike a conventional streaming service, the child cannot browse an entire media library. Unlike a parental control application, the child is not confronted with timers, quotas or locked content.

The parent's configuration determines what is available; the child sees only immediately playable programmes. All content is supplied by the household from its own local storage. Do not implement content downloading, scraping, or bundled commercial cartoons.

### Non-negotiable product requirements

- **Finite daily lineup:** An automatic scheduler selects a configurable number of first-viewing episodes and reruns each day. The selection is persisted and does not expand on refresh, restart, or completion of a programme.
- **Sequential progression:** The first episode of a parent-enabled show is eligible initially. Every subsequent episode becomes eligible only after its predecessor has been completed for the first time and the configured waiting period has passed. Progression is independent for each show and spans season boundaries. Missing or ambiguous episode order must not silently unlock later episodes.
- **Eligibility is not availability:** An eligible episode is not automatically visible. It must also belong to the currently authorized lineup. Previously completed episodes enter the rerun pool; they are not a permanent on-demand library.
- **Rotating reruns:** Previously completed episodes and entire shows can appear and disappear on different days. Reruns should rotate fairly rather than show the same few episodes indefinitely. Replaying a completed episode never restarts its original completion timestamp or changes progression.
- **Unlimited replay during availability:** Children can watch, pause, rewind, seek, resume or replay a currently available episode as often as they like. Completed episodes remain in today's lineup. No single-viewing limit, screen-time timer, total-minute tracking, or forced sign-off after completion. The finite lineup limits available variety, not actual viewing duration.
- **No accumulation:** Missed days do not stack up content or daily allowances. Unfinished episodes may be scheduled again in future, but the prior day's entire lineup is not carried forward. The waiting period alone does not unlock multiple unwatched future episodes.
- **TV-first experience:** The home screen contains only currently playable programme tiles, with simple artwork/title and a clearly visible focus state. Select starts the programme (or resumes it where applicable). Channel-style switching among available programmes is desirable; no calendar, EPG, previews, countdowns, future/locked episodes, search of the full library, settings, or recommendations. The empty-lineup screen is calm and non-promotional. A technical error is not presented as a scheduled sign-off.
- **Parent-only administration:** Separate authenticated web dashboard, reachable from a phone or desktop. Media selection, schedules, history and all rules stay out of the child client. Server-side authorization must prevent a child client from enumerating or streaming unauthorized content by directly requesting IDs or URLs.
- **Local-first:** Ordinary operation requires only the household LAN and local server/storage, not a cloud account or an internet connection. No telemetry, advertising, engagement incentives or promotional notifications.
- **Branding:** Use The Daily Cartoon for now, but centralize display names and artwork references. Do not hard-code branding into business logic. App identifiers may use a stable, provisional namespace; no trademark clearance has been performed.

## 3. MVP scope

| Area | Included in v0.1.0 |
|---|---|
| Television clients | Apple TV (tvOS) and Android TV / Google TV, shared client codebase |
| Server | Linux-hosted, local network service, one child/household progression profile initially |
| Media | Scan parent-approved folders on internal/external storage; parse show/season/episode numbering; manual metadata correction; local thumbnails; no copies of source videos |
| Supported video | MP4, H.264 video, AAC audio as initial compatibility baseline; inspect with FFprobe; do not silently convert files |
| Progression | Persistent first-completion history, configurable cooldown, partial playback/resume, sequential unlocking |
| Scheduler | Persistent daily lineups; configurable first-viewing and rerun counts; fair rerun rotation; parent override; no carryover accumulation |
| Child app | Home, player, empty state and recoverable error states; remote navigation; play/pause/seek/resume/replay; channel-style navigation |
| Parent dashboard | Login, storage/media management, show authorization, programming rules, history, progression override/reset, device pairing/revocation, basic system status |
| Distribution | Local development builds and documented local deployment; store publishing is not required |

**Explicit exclusions:** screen-time authorization, playback quotas, permanent child-accessible catalogue, future-content previews, advertising, recommendations, cloud accounts, multiple independent child profiles, continuous linear broadcasting, full programme guide, online metadata scraping, live transcoding, and app-store publication. Movies and one-off specials may be designed for later; do not expand initial scheduling beyond episodic content without approval. Use cable-inspired presentation with on-demand playback of the finite daily lineup, not a continuously running channel stream.

## 4. Proposed architecture

One monorepo. The backend is the source of truth for progression, daily scheduling, authentication, and media authorization. The TV app is a thin presentation/playback client; it must not receive the full library or make eligibility decisions. The parent dashboard is separate from the TV client and calls administrative endpoints.

```text
Parent-approved local media folders
                 |
                 v
       Python / FastAPI server <---- Authenticated parent web dashboard
       SQLite + media index          HTML / HTMX + CSS
       Progression + scheduler
       Playback event validation
       Authorization + media delivery
                 |
          LAN API + video
                 |
       Shared TypeScript TV client
       React Native TV + Expo
             /          \
       Android TV       tvOS
```

Preferred stack (provisional until verified):

- Python + FastAPI, SQLAlchemy, SQLite, schema migrations (e.g. Alembic), Pytest and HTTPX.
- React Native TV (`react-native-tvos`) + Expo + TypeScript, shared between both TV targets; `expo-video` if TV playback and events are proven. Use minimal platform-specific adapters where required. No independent Android and Apple app codebases unless the shared approach fails feasibility and the owner approves a change.
- Server-rendered HTML/HTMX for administration; simple CSS; no separate heavyweight web framework unless justified.
- FFprobe/FFmpeg for inspection, thumbnails and synthetic test media; Git and reproducible dependency lockfiles. Native execution first, Docker Compose for documented deployment later.
- Prefer direct play with HTTP Range requests for the initial MP4 media baseline. Do not build an IPTV/HLS transcoding service or integrate Jellyfin/Tunarr by default.

Conceptual entities: show, season/episode (stable IDs and order), media asset, policy/configuration, playback progress (coverage and resume position), first completion timestamp, daily lineup and lineup entry, parent identity and authorized TV device. Keep progression state independent of scheduling state. Use versioned API contracts; child and admin endpoints must be logically separated and authorized on every request.

Suggested repository structure (adjust only with a documented reason):

```text
the-daily-cartoon/
  AGENTS.md
  README.md
  CHANGELOG.md
  .gitignore
  .env.example
  docs/
    PRODUCT_SPEC.md
    ARCHITECTURE.md
    DEVELOPMENT_PLAN.md
    TEST_PLAN.md
    DECISIONS.md
    ENVIRONMENT.md
    HANDOFF_STATUS.md
  server/
    app/
    tests/
  tv-app/
    src/
    tests/
  parent-dashboard/
    templates/
    static/
  scripts/
  test-media/            # generated fixtures, ignored except instructions
```

No empty architecture scaffolding solely for appearances. Add actual modules as needed. Keep virtual environments, node_modules, generated media, databases, secrets, build output and emulator images out of Git.

## 5. Proposed rules to document as provisional decisions

These defaults were suggested during product planning, not all explicitly approved by the owner. Keep them configurable or easy to change; record them in `docs/DECISIONS.md` and distinguish them from agreed requirements.

- Daily reset: midnight in a configurable household IANA timezone (initial development default `Europe/Berlin`). A daily lineup is generated lazily on the first authorized request or proactively if a lightweight scheduler exists; generation must be atomic, idempotent and safe under concurrent requests. Store the date/timezone and stable lineup order. Do not rely on a midnight cron job alone.
- Cooldown: a configurable nonnegative number of days (example default 3); initially define one cooldown day as 24 elapsed hours, using UTC timestamps. Local calendar-day semantics can be revisited. Eligibility changes take effect at the next daily selection, not by inserting additional programmes into an existing lineup. A parent override is the only explicit exception.
- Example programming policy: up to 2 new episodes and 3 reruns per day across all approved shows. Treat partly watched, not-yet-completed episodes as first-viewing candidates; prefer giving an unfinished episode another opportunity. No substitute reruns when new slots cannot be filled unless the parent opts in. Keep separate counts; never exceed the configured total automatically. Use stable, fair ordering, avoid duplicates in a lineup, and report when eligible pools are insufficient.
- First completion: initially 90% unique content playback coverage accumulated across authorized sessions, rather than merely reaching the end timestamp. Repeated segments count once, seeking over footage does not count as played, and replay events do not change the first completion timestamp. Track resume position separately from coverage. This is reasonable progression tracking, not proof of attention or tamper-proof DRM. Never add cumulative daily watch-time enforcement. Document the treatment of credits/short clips and verify real video event semantics in the feasibility spike.
- Playback at midnight: proposed policy is to let an already authorized active session finish its episode, while denying new playback of yesterday's expired lineup. Do not allow this exception to become an unrestricted reusable media URL. If not implemented yet, mark it as a pending policy/technical decision rather than claiming enforcement.
- Parent setting changes normally apply to the next lineup; explicit administrative override may change today's lineup. Revoking a show/device or withdrawing a media asset must deny new playback immediately. Document active-session revocation behavior and limitations.
- Use synthetic media fixtures: five short sample shows with ten ordered episodes each for MVP integration tests, with selected missing/corrupt/unsupported fixtures in separate test cases. Do not use copyrighted TV episodes in the repository.

## 6. Known local environment

User-reported Ubuntu laptop state on 2026-12-14 (verify before acting):

| Item | Observed |
|---|---|
| Machine | MSI GL63 8RC, Intel i7-8750H, GTX 1050 4 GB |
| Memory | 7.1 GiB usable; 2.3 GiB available; 4 GiB swap, 1.5 GiB used |
| Root storage | 91 GB available at time of check |
| Virtualization | VT-x; `/dev/kvm` exists, user permissions not yet verified |
| Python | 3.14.4 |
| Git | 2.53.0 |
| Java | OpenJDK 25.0.5.1; do not assume Android Gradle compatibility |
| FFmpeg | 8.0.1 |
| Docker | 29.1.3 installed; daemon/Compose permissions not verified |
| Podman | Not installed; not required |
| Node/npm, Android SDK/ADB | Not verified |
| Apple hardware/Xcode | Not available locally; Ubuntu cannot run the tvOS simulator |

Inspect `node`, `npm`, `npx`, `python3`, venv creation, Git, FFmpeg/FFprobe, Java, Android SDK/ADB/emulator, KVM read/write permissions, Docker Compose (if relevant), available memory and disk. Prefer current supported compatible versions over arbitrary latest versions. Use repo-local tools and isolated Python venv; do not change system Python/Java or install packages globally. Record exact versions, command results, resource constraints and any blocked steps. Do not launch a heavy emulator if available memory is inadequate. No hardware purchases are required to start.

The owner has professional iOS/tvOS experience. Preserve the cross-platform direction so native Swift/Objective-C knowledge can be used if an Apple-specific adapter is needed. A Mac/remote macOS environment and/or physical Apple TV will be needed later for real tvOS validation. An optional cloud build does not prove runtime correctness and must not be initiated without approval where accounts, signing, remote upload or charges are involved.

## 7. Implementation roadmap and release gates

| Version | Deliverable | Gate |
|---|---|---|
| v0.0.1 | Foundation and TV feasibility spike | Canonical docs, environment audit, shared TV scaffold, synthetic playback/navigation probe and actual evidence or explicit blockers |
| v0.0.2 | Media server | Scan fixtures, stable metadata, protected streaming and Range tests |
| v0.0.3 | Progression engine | Fake-clock tests, first completion, coverage, ordered unlocking, persistence |
| v0.0.4 | Scheduler | Daily selection, fairness, caps, no accumulation, atomic restart-safe lineup |
| v0.0.5 | Shared television app | Real backend integration, remote-first focus and player, no hidden library leakage |
| v0.0.6 | Parent dashboard | Authenticated configuration, device authorization, media and progression controls |
| v0.1.0 | Integrated MVP | Local install/deployment, automated tests and real platform validation |

Do not treat version labels as proof of delivery. Use pass/partial/blocked/not-run statuses and evidence. Only tag a release when its acceptance gate is actually met and the owner authorizes release tagging if desired.

## 8. First Codex run: v0.0.1 foundation and feasibility only

1. Inspect the destination and current tools. Create or safely adopt the local repository on `main` and add a sensible `.gitignore`.
2. Convert this handoff into the canonical files in `docs/` and a concise root `AGENTS.md`. Copy this original handoff into `docs/INITIAL_HANDOFF.md` for traceability. Ensure all documents agree; explicitly note proposals, assumptions and unresolved issues. `AGENTS.md` should instruct future agents to read the product spec, architecture, development plan, test plan, decisions and handoff status before implementing changes, and to preserve the excluded features list.
3. Check current official Expo and React Native TV guidance. Determine a mutually compatible Node LTS, Expo SDK, `react-native-tvos`, TV config plugin, TypeScript, Gradle/JDK and video package. Pin versions and record sources and reasoning. Verify support for both TV targets rather than assuming ordinary mobile Expo support implies TV support.
4. If the necessary tooling is available, create a minimal TV-oriented shared client with a small 16:9 programme grid, focus-visible navigation, select/back actions and an empty state. Use local mock data only. Generate one or two synthetic H.264/AAC MP4 fixtures. Prove playback events, play/pause/seek/resume and replay on the available runtime(s). A tiny local fixture server is allowed if needed; it is not the final backend. Browser preview is an optional low-cost fallback, not proof of native TV playback or focus. Avoid permanent throwaway code: isolate the spike and document its limits.
5. Run feasible type checks, lint/test checks and Android build/emulator tests if the toolchain and resources permit. Capture reproducible commands, exit codes, actual screenshots/log excerpts where helpful, and clearly label platform-specific tests not run. If Android SDK installation, a different JDK, Node installation, or additional system configuration is necessary, provide exact proposed changes and ask before doing system-level work. Do not let a blocked emulator prevent completion of repo/docs/available tests. Do not fake TV verification.
6. Update `docs/HANDOFF_STATUS.md` with completed work, precise pass/fail/blocked results, changed paths, outstanding decisions, and the next milestone. Provide exact local run commands and `git status --short`. Create an initial local commit if repository state and Git identity permit, without overwriting existing changes or changing global identity. No remote/push.
7. Stop after the feasibility milestone or its documented blockers. Do not implement the full server, scheduling engine, admin dashboard or production TV application in this run. Return the summary and any specific owner decisions needed to proceed to v0.0.2.

Official starting references (recheck compatibility against the chosen versions):

- https://docs.expo.dev/guides/building-for-tv/
- https://github.com/react-native-tvos/react-native-tvos
- https://docs.expo.dev/versions/latest/sdk/video/
- https://docs.expo.dev/build/introduction/
- https://developer.android.com/training/tv
- https://fastapi.tiangolo.com/

## 9. MVP acceptance tests

Use an injectable clock and temporary database, not changes to the host system date. Use deterministic synthetic fixtures and seeded selection where useful. Test business rules without a UI; test API contracts separately; test remote input and native media behavior on appropriate runtimes.

| Test | Expected |
|---|---|
| First episode of approved show | Eligible for selection, not automatically visible unless selected |
| Predecessor absent/incomplete | Successor ineligible; cooldown has not begun |
| First completion + delay not elapsed | Successor remains ineligible |
| Exact cooldown boundary / zero delay | Eligibility changes according to documented policy; daily selection stays fixed |
| Season transition / missing numbering | Correct order or explicit admin resolution, never silent skip |
| Seeking and repeated playback | Skipped segments do not count as watched; duplicate coverage not double counted |
| Replaying completed episode | Original first-completion timestamp unchanged |
| Unfinished episode | Resume preserved; eligible for later first-viewing selection |
| Daily first-viewing/rerun caps | Limits respected; duplicate episodes absent; shortage handled by configured policy |
| Rerun fairness | Over successive days the eligible pool rotates, subject to settings |
| Restart / concurrent lineup requests | Same persisted daily lineup; no additional slots |
| Multiple days missed / timezone / DST | Correct household day boundary; no accumulated allowance |
| Completing or replaying all today's programmes | All remain playable for the rest of the authorized day |
| Expired or locked item requested directly | No new playback or metadata disclosure; access denied |
| Child accessing admin routes or other asset paths | Denied; no directory traversal or symlink escape outside approved roots |
| Local video Range requests | Correct partial responses, seeking, supported MIME type, authorization |
| Missing/corrupt media / network loss | Recoverable UI, truthful errors; no unauthorized substitute content |
| Internet disconnected with LAN working | Media, scheduling and dashboard continue locally |
| Five shows / fifty valid fixtures | Imported with stable identifiers and correct ordering |
| Keyboard/browser preview | Basic layout/navigation tested, not a native TV pass |
| Android TV emulator | Real remote-style focus, back, playback and API integration verified |
| tvOS build / runtime | Compilation and actual focus/playback validation recorded separately |
| Physical TVs or streaming boxes | Both Android TV and Apple TV remote navigation, readability, decoding, LAN behavior and stability verified before declaring fully validated MVP |

## 10. Engineering workflow

Prefer test-driven development for policy logic and small, reviewable changes. Use type checking and linting for TypeScript, reproducible isolated dependencies for Python, and migrations rather than ad hoc database resets. Log technical errors locally without exposing sensitive data. Implement authentication with standard libraries; never rely on hidden UI or permanent unrestricted file URLs for authorization. Separate debug-only networking allowances from production configuration. Do not expose the server directly to the internet by default. Document the LAN security model and any limits of local HTTP testing before distribution.

At each milestone, update the changelog, architecture decisions when needed, acceptance-test status and next-run handoff. Preserve the owner's existing files. Do not introduce excluded features as unsolicited improvements. If a substantial architecture or product decision changes, describe the alternatives and obtain approval before committing to the new direction.

**Definition of MVP success:** A parent connects a local cartoon collection, authorizes shows and sets simple programming rules once. Each day a child opens the TV app and sees only a small, rotating selection of immediately playable episodes. New episodes appear only through completion-based progression and the scheduler. The child can replay today's content freely. Everything operates locally, without daily parental intervention, and with no screen-time enforcement or unrestricted catalogue.
