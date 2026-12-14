# Product specification

The owner's v0.0.2 standalone brief supersedes conflicting assumptions in the [original handoff](INITIAL_HANDOFF.md). See the [decision record](ADR_STANDALONE_ARCHITECTURE.md) and [provisional defaults](DECISIONS.md). The working name remains configurable. Start with one household progression profile and episodic programming.

## What the family sees

A parent installs TDC on a compatible Android TV or Google TV, connects a dedicated portable drive, grants a library directory and initializes it without erasing files. In PIN-protected TV settings the parent imports household cartoons, corrects uncertain matches, enables shows and sets rules. After setup the TV handles local storage, persistence, progression, scheduling and native playback. No server, other computer, network, internet or account is required. A temporary LAN session for parent administration and transfers is optional.

Home shows only artwork and titles for today's playable programmes, with clear remote focus. Select begins or resumes playback. Playback supports pause, rewind, seeking, resume and unlimited replay. Channel-style switching stays within the lineup. Back returns to the prior tile. An empty day is calm. A technical fault has its own recoverable message.

## Programming invariants

1. A parent-enabled show's first episode is eligible. Later episodes require the immediate predecessor's first completion and expiration of a configurable wait. Progress is independent per show and spans seasons. Ambiguous order or missing predecessors require review.
2. Eligibility never grants visibility or playback by itself. A persisted daily lineup selects up to configured counts for first viewings and reruns. It stays fixed through refresh, restart, completion and replay. Only an explicit parent override changes the selection. Revocation can remove access immediately.
3. Completed episodes enter a fairly rotating rerun pool. Shows can disappear for entire days. Replays never move the first-completion timestamp. Completed items remain playable during authorization.
4. Partial play retains a resume point and can be selected again. Missed days never accumulate content. Waiting without completing the next episode cannot unlock further episodes.
5. The authoritative engine on the TV (on the host in future connected mode) validates caller rights, current lineup and media access on every applicable request. Guessing an ID or requesting a file directly must never reveal other titles or streams. Parents alone control settings, history, pairing and revocation.

## MVP boundary

Standalone Android TV / Google TV with managed storage, portable recovery, stable episode ordering, parent correction, artwork, MP4/H.264/AAC direct play, persistent history and scheduling, PIN controls, optional local Studio administration and documented local deployment. Report incompatible media without conversion. TDC controls its own experience. Parents must use supported OS controls for other apps and USB browsers. See [family guidance](SECURITY_MODEL.md#household-guidance).

Later connected mode moves the library and engine to an external computer or NAS for Apple TV, unsuitable USB hosts and possible multi-TV synchronization. See the [platform sequence](DEVELOPMENT_PLAN.md).

**Excluded** — screen-time enforcement, total-minute tracking, quotas, one-view locks and forced sign-off. No permanent child-accessible library, future or locked titles, previews, countdowns, calendar, EPG, search, recommendations, child settings, ads, tracking, telemetry, rewards or promotional notifications. No online scraping, content downloads, bundled commercial media, cloud accounts, multiple independent profiles, live transcoding, continuous broadcast or store publication. Scheduling movies or specials requires a separate decision. The library may retain specials for parent review.
