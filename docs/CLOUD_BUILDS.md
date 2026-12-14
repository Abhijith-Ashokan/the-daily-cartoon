# Cloud Android test builds

Cloud CI is separate from application milestone acceptance. The standard
Ubuntu hosted runner performs source checks on pushes to main and pull requests.
Native compilation and emulator validation are manually dispatched, never
automatic. Keep paid usage blocked and check remaining included minutes and
artifact storage before starting a native job.

## Build one ABI

From an authenticated GitHub CLI (a local checkout update is not required):

```sh
gh workflow run android-build.yml --ref main -f abi=x86_64
gh workflow run android-build.yml --ref main -f abi=arm64-v8a
```

These are independent builds; invoke only the one required for the next test.
x86_64 remains the default. ARM64 is for compatible physical TVs, not the
x86_64 emulator. A 64-bit SoC does not establish a 64-bit Android userspace:
check supported device ABIs first. Neither target is a store release.

Each successful run uploads an ABI-specific standalone test APK, SHA256SUMS
and BUILD_INFO.txt for seven days. The verifier checks the TV manifest marker,
embedded JavaScript and fixtures, native library directory and actual ELF
architecture. The build script verifies APK signing separately. The debug
key is ephemeral on hosted runners, so a later test APK may not be an in-place
upgrade; do not uninstall a device containing valuable application data.

The local build defaults to x86_64. With the documented local toolchain,
`TDC_ANDROID_ABI=arm64-v8a bash scripts/build-tv.sh` selects ARM64.
Both local builds use the generated release output path; preserve any previous
test artifact before switching ABIs. The accepted v0.0.1 archive is not modified.
The emulator and archive scripts remain x86_64-only.

## Validate an existing x86_64 build

```sh
gh workflow run android-emulator.yml --ref main -f build_run_id=49387588426
```

Replace the example ID with a successful x86_64 manual build run from main
whose artifact has not expired. The emulator workflow checks out the matching
source, validates the APK checksum and exercises the existing Google TV
playback harness on a hardware-accelerated x86_64 runner. It does not rebuild
the application or silently use a phone image.

The first x86_64 cloud build at 97c9d59 succeeded (run 49387588426);
source CI also passed. First emulator attempt 49391297217 downloaded and\nverified the exact APK, then failed at runner preflight before provisioning.\nThe original logs did not identify the failing prerequisite. Use GitHub's\ndocumented KVM setup and explicit prerequisite diagnostics on the next run.\nARM64 native compilation, cloud emulator runtime,
physical USB/LAN behavior and tvOS are separate gates, not established by
adding these workflows. The baseline uses only synthetic media and does not
contain unpublished v0.0.2 implementation. No production signing, public
release or additional paid infrastructure is authorized.
