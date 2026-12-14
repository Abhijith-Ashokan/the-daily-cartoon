# The Daily Cartoon

A private TV app for a small daily selection of household videos. Today's programmes can be watched as often as the child likes. The name is provisional.

**v0.0.1 · remediation in progress, not accepted** — one shared Android TV and Apple TV experiment. Two generated scenes, a remote-first home row and an instrumented player. Everything is local. No server, scheduling, accounts or real household media.

Start with [the handoff status](docs/HANDOFF_STATUS.md) for actual results, [environment](docs/ENVIRONMENT.md) for pins and setup, and [test plan](docs/TEST_PLAN.md) for what still requires a TV.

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

In the restricted session the standard Git metadata path is read-only. The initial local commit is on main. From the project root use `GIT_DIR="$PWD/.local/git" git status --short`. Preserve that directory. See the [Git recovery note](docs/ENVIRONMENT.md#local-git).
