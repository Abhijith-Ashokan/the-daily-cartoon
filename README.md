# The Daily Cartoon

A private TV app for a small daily selection of household videos. Today's programmes can be watched as often as the child likes. The name is provisional.

**v0.0.1 · Android foundation provisionally accepted, release awaiting review** — one shared Android TV and Apple TV experiment. Two generated scenes, a remote-first home row and an instrumented player. Everything is local. No server, scheduling, accounts or real household media.

Start with [the handoff status](docs/HANDOFF_STATUS.md) for actual results, [environment](docs/ENVIRONMENT.md) for pins and setup, and [test plan](docs/TEST_PLAN.md) for what still requires a TV.

See [release readiness and privacy findings](docs/RELEASE_READINESS.md) before considering private publication. Physical remotes, audible output, extended stability and tvOS compilation and runtime are deferred. Publication requires final acceptance and separate approval.

## Standalone Android TV workflow

On the prepared Linux host, run the following from the repository root. See the [toolchain and AVD setup](docs/ENVIRONMENT.md#standalone-android-tv-workflow) for a new checkout.

```sh
./scripts/build-tv.sh
./scripts/test-tv.sh --verify
```

For manual use, run `./scripts/test-tv.sh` and later `./scripts/stop-tv.sh`. The scripts reuse the dedicated Google TV emulator and matching installed app. No Metro server is needed. The standalone release variant embeds both synthetic clips and uses a debug key for local sideloading. It targets x86_64. Physical ARM TVs need a separate build.

Keep the local APK and checksum under `builds/v0.0.1/android-tv/`. This directory is excluded from Git. The [debug evidence](docs/evidence/android-tv.txt) separately covers playback controls, replay and error handling with Metro.

## Run the low-memory checks

From the repository root with Node 24.24.0, pnpm 11.25.0, Python 3 and FFmpeg with librsvg, libx264 and AAC:

```sh
(cd scripts/qa && pnpm install --frozen-lockfile --ignore-scripts)
./scripts/check.sh
```

With the QA dependencies already installed, only the second command is needed. It regenerates two small clips, probes and decodes each one, runs Node tests and a simulated React render, lints the TV code and type-checks its transport logic. For the seven dependency-free checks alone run `node tv-app/tests/playback.test.mts`. No browser or TV emulator is needed.

## Run on a TV development target

With npm access run `./scripts/check-app.sh` from the project root to install the TV app, check its full types and verify its lock in a clean directory. This step does not require the Android SDK or KVM. For subsequent TV builds, follow [the native runbook](docs/ENVIRONMENT.md#native-runbook). Use a TV development build. The mobile Expo Go app cannot validate this client.

Navigate with Left/Right and Select. On the player, choose rewind, Play/Pause, forward, Restart or Back. Back/Menu returns to the selected tile. Resume survives returning home within the running app. To exercise the empty state, set `EXPO_PUBLIC_EMPTY_LINEUP=1` before starting Metro. Change the display name in `tv-app/app.json` and the fixture artwork in `tv-app/src/fixtures.ts`.

## Repository

- [Product](docs/PRODUCT_SPEC.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [roadmap](docs/DEVELOPMENT_PLAN.md)
- [Agent instructions](AGENTS.md), [original brief](docs/INITIAL_HANDOFF.md), [changes](CHANGELOG.md)
- [Fixture instructions](test-media/README.md), shared client in `tv-app/`, offline checks in `scripts/qa/`

Use `git status --short --branch` normally. The local .git pointer refers to .local/git. Preserve both when cleaning build caches. See [local Git](docs/ENVIRONMENT.md#local-git).
