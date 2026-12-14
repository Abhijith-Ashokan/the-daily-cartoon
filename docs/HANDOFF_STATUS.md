# v0.0.1 handoff · 14 December 2026

**Partial · stopped for review.** Foundation files and the shared television probe are present. Local synthetic decoding and 12 automated checks passed. Native dependency installation, full type checking and both TV builds and runtimes remain open. No v0.0.2 implementation, release tag, external publication or system change.

## Changed paths

| Paths | Work |
|---|---|
| AGENTS.md, README.md, .gitignore, .env.example, CHANGELOG.md | Agent contract, run instructions, exclusions, public debug flag and changes |
| docs/INITIAL_HANDOFF.md | Original brief preserved, 219 lines and 23,523 bytes |
| docs/PRODUCT_SPEC.md, ARCHITECTURE.md, DECISIONS.md, DEVELOPMENT_PLAN.md, ENVIRONMENT.md, TEST_PLAN.md, HANDOFF_STATUS.md | Canonical direction, technical references, candidates and evidence |
| tv-app/ | Node and Java versions, exact direct dependencies, Expo TV config, shared entry, app, fixture registry, focus button, player, transport and unit tests |
| scripts/generate_media.py, test-media/README.md | Original scenes, verification and instructions. Generated files ignored inside tv-app/assets/generated/ |
| scripts/check.sh, scripts/qa/ | Serial checks, isolated lock, lint configuration and mock interaction tests |
| .local/git, .venv, scripts/qa/node_modules | Local Git metadata and isolated tools only. Ignored. |

No real media was scanned. No backend or administration components were added.

## Evidence

| Status | Command or check | Observed result |
|---|---|---|
| Pass | python3 -m venv .venv, .venv/bin/python -m pip --version | Exit 0, Python 3.14.4 and pip 25.1.1 |
| Pass | scripts/qa → pnpm install --offline --frozen-lockfile --ignore-scripts | Exit 0. QA dependencies installed from cache. Separate lock from the native app. |
| Pass | python3 scripts/generate_media.py | Exit 0, both clips verified by FFprobe and fully decoded by FFmpeg with -xerror. Both poster frames inspected. |
| Pass | Independent FFprobe and FFmpeg frame samples | Both 18.000 s, 432 H.264 frames at 24 fps, 960×540 yuv420p, AAC 48 kHz. Distinct video frame checksums at 1, 6 and 16 s within each clip. |
| Pass | node --test --test-isolation=none tv-app/tests/*.test.mts scripts/qa/smoke.test.cjs | Exit 0. 12 passed, 0 failed, 0 skipped. Seven transport cases and five React component cases with JSDOM and substituted platform APIs. |
| Pass | scripts/qa → pnpm run lint and pnpm run typecheck | Both exit 0. ESLint covers TV source, entry and transport tests. Strict tsc covers playback.ts only. |
| Pass | ./scripts/check.sh | Exit 0. Serial regeneration, full decoding, Node tests, ESLint and isolated TypeScript check. |
| Partial | Stack compatibility | Expo SDK 58, React 19.3 and RN TV 0.88 match upstream families. Version candidates and sources in [environment](ENVIRONMENT.md). Actual peer graph and native support remain unverified. |
| Blocked | tv-app → pnpm install --offline --ignore-scripts | Exit 1, ERR_PNPM_NO_OFFLINE_META for @react-native-tvos/config-tv. Expo and RN TV packages also absent from cache. |
| Blocked | tv-app → pnpm install --lockfile-only --fetch-retries=0 --ignore-scripts | Exit 1, ERR_PNPM_META_FETCH_FAIL. Registry DNS unavailable in shell. No verified tv-app/pnpm-lock.yaml. |
| Blocked | tv-app → ../scripts/qa/node_modules/.bin/tsc --noEmit | Exit 2, TS6053 missing expo/tsconfig.base, TS2307 missing expo, react, react-native and expo-video. No full semantic type pass. |
| Blocked | Expo configuration and prebuild | pnpm exec expo config --type public stopped before Expo ran. The bundled pnpm launcher could not spawn the install command on PATH. Native packages unresolved independently. No Metro bundle or prebuild. |
| Blocked | Optional headless browser | Playwright launch exited 1, browser reported setsockopt operation not permitted. No keyboard, layout or browser video pass. |
| Not run | Android TV build and runtime | Only ADB platform tools, no SDK platforms, Gradle wrapper, JDK 17, emulator or visible KVM. Low RAM. No Android device validation. |
| Not run | tvOS compilation | Ubuntu lacks macOS, Xcode and Apple TV SDK. |
| Not run | tvOS runtime | No Apple TV simulator or device test. A future build alone cannot close this gate. |

The tests verify component callbacks, preferred-focus requests, focus styling, Back cleanup, independent resume, pause, replay, loading and errors. They cannot establish D-pad traversal, native media key semantics, remote focus restoration, audible output, decoding by expo-video, timing accuracy or actual end-event behavior. No synthetic results are counted as native evidence.

## Reproduce from this laptop

```sh
cd /home/abhi/Projects/the-daily-cartoon
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$PATH"
./scripts/check.sh
GIT_DIR="$PWD/.local/git" git status --short
```

See the [native runbook](ENVIRONMENT.md#native-runbook) for exact dependency, build and launch commands and the [TV protocol](TEST_PLAN.md) for runtime evidence.

## Git state

Plain `git status --short` returned 128. The standard .git location is read-only and `git init -b main` could not write hooks. Separate local metadata now points to the requested root. `GIT_DIR="$PWD/.local/git" git status --short --branch` returned 0:

```text
## No commits yet on main
?? .env.example
?? .gitignore
?? AGENTS.md
?? CHANGELOG.md
?? README.md
?? docs/
?? scripts/
?? test-media/
?? tv-app/
```

No remote. No initial commit because `git var GIT_AUTHOR_IDENT` returned 128 with unknown identity. No credentials or identity were inferred. Use the [Git note](ENVIRONMENT.md#local-git) before restoring normal Git discovery on a writable host. Never reinitialize over this work.

## Review and next gate

1. Decide whether to proceed to **v0.0.2 media server** with both TV validations explicitly outstanding. Its gate is stable fixture indexing plus protected streaming and Range tests. No scheduler, dashboard or production client yet.
2. On a registry-enabled environment, resolve the app graph, review the alias and peers, retain the generated lock, check full TypeScript, prebuild and inspect both native targets. A JDK or SDK system install requires separate owner approval. Prefer a physical Android TV if possible. Use an Apple environment for tvOS.
3. For an initial local commit, supply or configure a repository-local Git author name and email and reconcile the standard metadata path. No remote is needed.
4. Keep [policy questions](DECISIONS.md) provisional until their milestones. Timezone, cooldown, counts, coverage and active-session behavior are not prerequisites for starting the media server.
