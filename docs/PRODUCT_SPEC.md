# Product specification

Approved direction from [the initial handoff](INITIAL_HANDOFF.md). [Proposed defaults](DECISIONS.md) remain open to revision. The working name is configurable. The MVP supports one household progression profile and episodic programming.

## What the family sees

A parent connects approved local folders, corrects metadata, enables shows and sets rules through a separate authenticated phone or desktop dashboard. Each day the child sees a small selection of immediately playable programmes on Android TV / Google TV or Apple TV. The daily selection evokes cable programming while each item starts on demand. Normal use works on the household LAN with the internet disconnected.

Home shows only artwork and titles for today's playable programmes, with clear remote focus. Select begins or resumes playback. Playback supports pause, rewind, seeking, resume and unlimited replay. Channel-style switching stays within the lineup. Back returns to the prior tile. An empty day is calm. A technical fault has its own recoverable message.

## Programming invariants

1. A parent-enabled show's first episode is eligible. Later episodes require the immediate predecessor's first completion and expiration of a configurable wait. Progress is independent per show and spans seasons. Ambiguous order or missing predecessors require review.
2. Eligibility never grants visibility or playback by itself. A persisted daily lineup selects up to configured counts for first viewings and reruns. It stays fixed through refresh, restart, completion and replay. Only an explicit parent override changes the selection. Revocation can remove access immediately.
3. Completed episodes enter a fairly rotating rerun pool. Shows can disappear for entire days. Replays never move the first-completion timestamp. Completed items remain playable during authorization.
4. Partial play retains a resume point and can be selected again. Missed days never accumulate content. Waiting without completing the next episode cannot unlock further episodes.
5. The server validates device rights, current lineup and media access on every applicable request. Guessing an ID or requesting a file directly must never reveal other titles or streams. Parents alone control settings, history, pairing and revocation.

## MVP boundary

Local Linux service, in-place folder indexing, episode ordering and manual correction, thumbnails, direct MP4/H.264/AAC playback, persistent history and scheduling, TV client, authenticated administration, device management and status, local installation and deployment. Inspect formats and surface errors without silently converting source files.

**Excluded** — screen-time enforcement, total-minute tracking, quotas, one-view locks and forced sign-off. No permanent child-accessible library, future or locked titles, previews, countdowns, calendar, EPG, search, recommendations, child settings, ads, telemetry, rewards or promotional notifications. No online scraping, content downloads, bundled commercial media, cloud accounts, multiple independent profiles, live transcoding, continuous broadcast or store publication. Movies and specials require a separate decision.
