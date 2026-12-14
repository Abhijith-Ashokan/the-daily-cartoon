# Architecture and trust boundaries

## Present in v0.0.1

`tv-app/index.ts` registers one TypeScript entry. Expo's Android and iOS build pipelines become Android TV and tvOS through the TV fork and the always-enabled config plugin. The TV guard rejects mobile execution. App configuration holds the display name and provisional package IDs. The two synthetic assets in `src/fixtures.ts` model an already authorized list, never a library.

`App` owns the current tile and in-memory positions keyed by fixture ID. `FocusButton` delegates D-pad movement to native Pressable, asks for preferred focus once, and highlights actual focus. `Player` owns a single expo-video instance, observes status, playing, time and end events, and handles Back/Menu. Android delegates the media key to Expo Video’s native session. The tvOS handler accepts key release and actionless taps. `playback.ts` isolates transport commands. Time samples are debug evidence only. They do not measure viewing or mark completion. Process exit loses resume state.

Generated assets live inside Metro's project root. `scripts/qa` has an independent lock and simulated renderer so lint, isolated TypeScript and interaction checks remain possible offline. It is never imported into the TV bundle. No empty server or dashboard folders exist. Create real modules at their milestones.

## Proposed MVP design

| Component | Responsibility |
|---|---|
| Linux server in server/app with tests in server/tests | Python, FastAPI, SQLAlchemy, SQLite, Alembic, Pytest and HTTPX. Source of truth for approved roots, media order, device identity, policies, progress, lineup and delivery. |
| Parent dashboard in parent-dashboard/templates and static | Server-rendered HTML, HTMX and CSS. Parent login, folder/show management, overrides, reset, history, pairing and status. |
| Shared TV client | Fetch only today's authorized entries and art, request scoped playback, send validated playback events, render recoverable errors. Use a small native adapter only if testing requires it. |
| Media | Index in place. Resolve paths under approved roots, inspect via FFprobe, generate local thumbnails and support authenticated direct play with HTTP byte ranges. Unsupported files need parent attention. |

Use stable show and ordered episode IDs independent of paths. Store asset metadata separately from history, first completion, merged played intervals and resume position. Persist policy, parent and revocable device records. A dated lineup contains ordered references and policy context. Transactions must protect selection and first completion from races. Use migrations and a replaceable clock.

## Future request boundaries

Version child and admin APIs separately. Authenticate before enumeration. For each metadata, artwork, stream and Range request, recheck role, pairing, revocation, scope and authorized media. Reject direct IDs, path traversal and symlinks outside roots. Do not send raw filesystem paths or unrestricted URLs. Validate playback reports against authorized sessions. Never rely on client UI filtering.

Use established authentication libraries, protected credentials and short-lived scoped sessions. LAN membership alone cannot establish trust. Plain HTTP can expose credentials and video to network observers. Keep any cleartext exception debug-only, document transport and pairing protections before distribution, and keep public internet exposure off. Prefer native local deployment first. Docker Compose can follow. No streaming backend or enforcement is present in this probe.
