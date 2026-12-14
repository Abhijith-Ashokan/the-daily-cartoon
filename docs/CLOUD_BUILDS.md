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

## Cloud test candidate evidence gate

The manual `android-candidate.yml` workflow accepts three successful run IDs:
an x86_64 build, an arm64-v8a build from the exact same main commit, and a
Google TV playback run for that x86_64 artifact. The corresponding push CI
must also have passed. All referenced artifacts must still be available.

```sh
gh workflow run android-candidate.yml --ref main \
  -f x86_build_run=X86_RUN_ID \
  -f arm64_build_run=ARM64_RUN_ID \
  -f playback_run=PLAYBACK_RUN_ID
```

Replace the placeholders with numeric run IDs. Playback evidence must include
PLAYBACK_INFO.json, introduced by this workflow change, which binds the
tested source, build attempt artifact and exact APK SHA-256 to the successful
emulator run and its screenshots. Earlier playback reports without this
manifest cannot qualify. Do not mix artifacts from different source commits.
The gate downloads and checks the existing artifacts but neither recompiles
nor repeats the emulator test. It uploads only a small JSON report with
checksums, artifact references, expiry dates and outstanding limitations.
The original APK and playback artifacts retain their own expiry dates.

A successful gate identifies a cloud-tested Android candidate for owner
review. It does not establish physical TV compatibility, complete the storage
feasibility gate, approve a product milestone, provision signing keys,
create a tag, publish a GitHub Release, or authorize store distribution.
Those actions require separate owner approval and applicable device/privacy
validation. Preserve the existing v0.0.1 tag and local archive.

## Cloud emulator startup diagnostics

Attempt 49392704281 successfully downloaded the original APK, verified its
checksum, passed KVM and memory preflight, installed the API 36 Google TV
image and created the 720p AVD. The emulator process exited before boot;
the internal startup log was not retained, so the exact cause is unknown.

The next workflow revision adapts only the launch arguments of the
source-matched playback harness for headless CI: explicit SwiftShader
software graphics, no host audio and verbose startup logs. KVM CPU
acceleration, the exact TV image, offline APK verification, and the
existing playback assertions remain required. These options are a
hypothesis to test, not a confirmed root-cause fix. Audio output remains
outside this test's scope.

Failed runs retain bounded emulator/ADB startup logs and host diagnostics
for three days. Review the failing step and these logs before another retry.
Do not enable a paid runner or substitute a phone image.

## Hosted runner storage correction

Emulator attempt 49394390497 identified the concrete startup failure:
2979.36 MB available for a userdata partition requiring 7372.80 MB.
The diagnostic log confirmed software rendering selection, KVM availability,
and successful TV image provisioning. This was a host storage failure before
Android boot, not an application playback failure.

The next revision removes only unused NDK, .NET and Haskell toolchains
from the disposable GitHub-hosted playback runner, guarded by runner
environment and SDK path checks. It retains the normal virtual TV userdata
partition size, preserves the Android emulator and SDK tools needed for
verification, and requires at least 9 GiB available after image provisioning.
It also disables emulator metrics explicitly. The owner's laptop and all
build workflows are unaffected. Do not retry on a paid larger runner.

The first ARM64 cloud compilation succeeded at commit 9706cf1
(run 49392689198). The artifact passed build-time verification; physical
ARM64 runtime remains untested. The original x86_64 build and this ARM64
build refer to different commits, so they cannot jointly qualify for the
same-commit candidate evidence gate. Cloud emulator startup and playback
remain pending validation of the storage correction.

## Cloud ADB readiness correction

Attempt 49396796640 passed disk cleanup and provisioning, with 20 GB
available and KVM usable. The emulator reported boot completed in 48601 ms.
The source-matched harness then failed before APK installation because the
ADB transport went offline during the package-manager query. Emulator and
ADB diagnostics showed transient transport disconnects. The exact reason for
the disconnect is not established.

The next revision uses one default loopback ADB server (5037) on the
disposable hosted runner, rather than the laptop's dedicated 5041 server.
It starts the server before the emulator, requires four consecutive
successful boot, device-identity and package-manager probes within a
bounded five-minute readiness window, then calls the original source-matched
native installation and playback verifier without weakening assertions.
It captures bounded guest logcat before teardown when possible, stops only
the launched processes, and checks that no managed listener remains.
This is a targeted corrective hypothesis, not a confirmed runtime pass.
Local ADB isolation, APK contents, TV image, hardware acceleration and
test assertions are unchanged.
