# Decision register · 2026-12-14

The [product specification](PRODUCT_SPEC.md) records approved behavior. The following defaults are **proposals**, not implemented policy or owner sign-off.

| Topic | Proposed starting point | Unresolved details |
|---|---|---|
| Household day | Midnight in a configurable IANA zone, initially Europe/Berlin. Generate lazily on the first authorized request in an atomic transaction. Store day, zone and stable order, return existing results on retry. | A lightweight proactive trigger may help later. Never depend on cron alone. Test DST, zone changes, restart and concurrent access. |
| Cooldown | Three days by default, configurable down to zero. A day means 24 elapsed UTC hours after first completion. Equality qualifies. | Calendar days remain an option. Newly eligible items wait until the next lineup unless explicitly overridden. |
| Selection | Up to two first viewings plus three reruns across enabled shows. Prefer unfinished first viewings. Fair stable rotation with no duplicates or automatic cross-fill. Report shortages to the parent. | Allow optional substitution only by explicit policy, never exceed the total. Define tie-breaking and fairness window with tests. |
| First completion | At least 90% unique coverage across validated authorized sessions. Merge intervals, exclude jumps, count repeats once, preserve first timestamp. Resume is separate. | Initially include credits and apply the same fraction to short clips without rounding up. Check end boundaries, seek discontinuities and event granularity on both TVs. A last-frame seek is insufficient. No claim of attention or DRM. |
| Midnight playback | Let an active authorized session finish one episode. Deny new starts against yesterday's expired lineup. | Define session lifetime, binding and Range renewal without creating a reusable access URL. No enforcement yet. |
| Changes | Parent changes normally apply next day. Explicit override may change today. Revoke a device, show or asset for new playback immediately. | Consider denying subsequent Range requests for active revocations. Already buffered bytes cannot be recalled. Decide active-session interruption separately from midnight. |
| Fixtures | Use two short generated scenes now. Later use five shows × ten episodes plus missing, corrupt and unsupported cases. | Use synthetic material only. |

## v0.0.2 owner direction · supersedes the earlier holds below

The owner confirms v0.0.1 acceptance and private publication. Begin standalone-first feasibility only. The [ADR](ADR_STANDALONE_ARCHITECTURE.md) records conflicts with the original brief. The TV is authoritative in standalone mode. Retain the single TS client, offline TV operation, parental PIN and only currently available programmes. Server mode and Apple TV integration follow the standalone MVP. No progression, scheduling, Studio, production network service or additional platform SDK this milestone.

Preserve existing GitHub CI and extend validation within free allowances. No release, push or tag authorization. See [handoff](HANDOFF_STATUS.md) for synchronization status. The [review report](FEASIBILITY_V0.0.2.md#owner-decisions-before-phase-b) lists pending choices. Neither the virtual SD card nor an intent resolver qualifies a TV for standalone use.

## Cloud infrastructure accepted · 14 December 2026

The owner accepted the four workflows on private main at `56a17da`. Keep source checks automatic and hosted native validation manual, scoped to free Linux minutes and available artifact storage. Reuse an existing ABI build when the source matches. Do not mix the local debug key with the cloud candidate evidence or infer release signing. Preserve the laptop's dedicated loopback ADB, AVD and memory limits. See [accepted runs and resource policy](CLOUD_BUILDS.md). Local evidence preservation and reconciliation completed December 15 without dispatching new jobs.

## Historical v0.0.1 technical choices

- Trial one Expo/React Native TV app with expo-video. The Android TV emulator ran the shared probe. Keep tvOS feasibility open until compilation and remote testing on Apple hardware or simulator. Native platform adapters and any split into separate apps require evidence and owner review for major changes.
- Use bundled generated clips instead of a temporary server to isolate local decoding and navigation. Use debug logging only with synthetic sources. Remove or replace the fixture provider during backend integration.
- Keep a separate pinned QA package to run without native dependencies. Its React DOM renderer and stubbed platform modules can expose state bugs but cannot validate the native focus engine, layout or decoder.
- The display name lives in app.json and tile artwork references in fixtures.ts. Launcher artwork is deferred. The namespace local.household.tvprobe is provisional. No trademark or distribution claim.
- Git uses a separate metadata path on this laptop. The owner restored standard discovery through a .git pointer to .local/git. Preserve both.

## Historical remediation review · 14 December 2026

- The owner withheld v0.0.1 acceptance. Keep work on this milestone until the native evidence has been reviewed. Do not start v0.0.2.
- Preserve the single main history under .local/git. Never clean the metadata with a recursive removal of .local or ignored files. Keep the approved author local to this repository.
- The [final step of v0.0.1](DEVELOPMENT_PLAN.md#publication-gate) is private publication to `Abhijith-Ashokan/the-daily-cartoon` with default branch `main` and tag `v0.0.1`. Require the validation report, owner acceptance and explicit final publication approval. Preserve the existing history and disclose historical identifiers before publication.
- Owner approved project-local dependency and build-tool downloads, Android build and emulator under the described resource limits. Execution still requires a network-enabled session, usable KVM for the AVD and license review. No system or permission changes, paid services or account setup authorized.
- After registry resolution, Expo's SDK 58 compatibility check and the [SDK 58 TypeScript template](https://registry.npmjs.org/expo-template-blank-typescript/58.0.39) agreed on Expo 58.1.3 and TypeScript 6.0.3. Pin those in the app only. Keep the TV alias at 0.88.0-0 and React at 19.3.0 per the [SDK family table](https://docs.expo.dev/versions/latest/). The QA graph stays separate.
- Require Leanback through the TV plugin as well as guarding mobile execution in JS. The plugin removes the explicit Android orientation attribute. Verify landscape on the actual TV.
- Let Expo Video’s Android media session handle the dedicated key. An additional JS toggle caused a pause and immediate restart on the emulator. On tvOS handle release or an actionless tap, normalizing the native numeric action despite the declared string type. Check this on Apple TV.
- Preserve Replay when Android reports idle after playToEnd. Request fresh Back focus when a loading player changes to an error. Specify both tile dimensions because the native image height otherwise clipped the 720p row.
- The owner reviewed and accepted the Android SDK license specifically for this local build. No other license or account action was authorized.
- Prefer a CLI-only 720p TV device with two cores and 1,536 MiB guest RAM, build first and run separately. The 3 GiB available-memory check is a local precaution. Use a physical TV or more capable host if the image cannot run within the budget.

## Historical release review · 14 December 2026

- The owner provisionally accepted the Android foundation and deferred physical remote operation, audible output, extended stability testing and tvOS compilation/runtime. Keep v0.0.2 on hold.
- Use the existing x86_64 Google TV target for standalone validation. Package the release variant with embedded synthetic assets, the template's debug key for local sideloading and minification disabled for the low-memory build. No distribution key is created.
- Keep the binary and checksum in the ignored versioned builds directory. The proposed private GitHub configuration and historical privacy exposure are recorded in [release readiness](RELEASE_READINESS.md). Owner acceptance and explicit publication approval are still required.
