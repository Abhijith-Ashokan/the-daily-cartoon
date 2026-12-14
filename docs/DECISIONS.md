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

## Technical choices for this spike

- Trial one Expo/React Native TV app with expo-video. Compatibility is based on upstream documentation and source review. Revisit after actual builds and remote testing. Native platform adapters and any split into separate apps require evidence and owner review for major changes.
- Use bundled generated clips instead of a temporary server to isolate local decoding and navigation. Use debug logging only with synthetic sources. Remove or replace the fixture provider during backend integration.
- Keep a separate pinned QA package to run without native dependencies. Its React DOM renderer and stubbed platform modules can expose state bugs but cannot validate the native focus engine, layout or decoder.
- The display name lives in app.json and tile artwork references in fixtures.ts. Launcher artwork is deferred. The namespace local.household.tvprobe is provisional. No trademark or distribution claim.
- Git uses a separate metadata path because the standard path is mounted read-only here. This is a local workaround, not a repository convention for future machines.

## Remediation review · 14 December 2026

- The owner withheld v0.0.1 acceptance. Keep work on this milestone until the native evidence has been reviewed. Do not start v0.0.2.
- Preserve the single main history under .local/git. A read-only sandbox mount at .git prevents conventional discovery in this session. Use a standard Git pointer only after checking the actual host path. Never clean the metadata with a recursive removal of .local or ignored files. Keep the approved author local to this repository.
- Future private GitHub name reserved in planning only, `the-daily-cartoon`. Obtain explicit approval before remote creation or push. No remote action is authorized by the local commit.
- Owner approved project-local dependency and build-tool downloads, Android build and emulator under the described resource limits. Execution still requires a network-enabled session, usable KVM for the AVD and license review. No system or permission changes, paid services or account setup authorized.
- Retain the current direct pins until registry and installed-peer checks are possible. Keep the independently reproducible QA graph separate. A missing app lock must remain visible.
- Prefer a CLI-only 720p TV device with two cores and 1,536 MiB guest RAM, build first and run separately. The 3 GiB available-memory check is a local precaution. Use a physical TV or more capable host if the image cannot run within the budget.
