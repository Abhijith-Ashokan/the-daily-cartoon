# Cloud Android test builds

## Accepted baseline · 14 December 2026

The owner accepted the private GitHub Actions infrastructure after PRs #1–#8 at `56a17daef61a42a5478d3723dd509d58f014a22a`. The table records the original accepted runs. The December 15 reconciliation preserved existing evidence without dispatching jobs. This commit contains the v0.0.1 fixture app. Local Phase A experiments have separate evidence.

| Workflow | Accepted run | Archived evidence |
|---|---|---|
| Source CI | [49399145169](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49399145169) · PASS | Source gate identified by the candidate report |
| Android x86_64 | [49401072480](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49401072480) · PASS | [16814032716](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49401072480/artifacts/16814032716) · test APK, build info, checksum |
| Android arm64-v8a | [49401087281](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49401087281) · PASS | [16813911958](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49401087281/artifacts/16813911958) · test APK, build info, checksum |
| Google TV x86_64 playback | [49403863181](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49403863181) · PASS | [16814921930](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49403863181/artifacts/16814921930) · PLAYBACK_INFO.json and 12 captures |
| Same-source candidate | [49404981555](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49404981555) · PASS | [16814988481](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49404981555/artifacts/16814988481) · CANDIDATE_EVIDENCE.json |

The candidate matched both debug-signed test builds to the same source, signatures, ABI/ELF checks, SHA-256 values and the playback run for the exact x86_64 APK. It grants no production signing, public distribution, physical USB, physical ARM64 TV, household LAN, tvOS or product milestone acceptance.

The separate [Phase A storage draft](PHASE_A_CLOUD_PROPOSAL.md) is local only. It has passed offline checks. Publication and hosted execution are gated separately. Keep the accepted playback workflow unchanged and reserve its evidence for the exact APK it verified.

## Local preservation

The four original ZIPs, filtered artifact metadata and local SHA256SUMS are under ignored `builds/cloud-acceptance/2026-12-14-56a17da/`. Each archive uses its artifact ID as basename. Downloaded through authenticated `gh api repos/Abhijith-Ashokan/the-daily-cartoon/actions/artifacts/ARTIFACT_ID/zip` before expiry, verified against GitHub's SHA-256 and checked with unzip. Compared embedded APK checksums with the candidate and matched the playback manifest. The playback archive was scheduled to expire on December 17 UTC, the other three on December 21 UTC. The local copies are independent of GitHub expiry. Keep this directory private and separate from the accepted v0.0.1 laptop APK.

| Artifact | Archive SHA-256 |
|---|---|
| 16814988481 | `fe1e8c1b9d553d78c48215c64748947863e75a55ab43dcbfcca0d0b1950bf675` |
| 16814921930 | `4b57498cdad153f65628e5c51fd2f9a93b8bf1c98b717813b56be307fafa457e` |
| 16814032716 | `e9747ab0cd036a10ea870adca17fecd926d783f32d0455ee6f4e4a9945bf5f96` |
| 16813911958 | `4e0904b3a72612fb15c81bce3f7470c1f8b48b47dcd950ee9dcfb246a7010e8e` |

```sh
(
  cd builds/cloud-acceptance/2026-12-14-56a17da || exit 1
  sha256sum -c SHA256SUMS
  unzip -p 16814988481.zip CANDIDATE_EVIDENCE.json
  unzip -p 16814921930.zip PLAYBACK_INFO.json
)
```

## Operating boundary

Keep the existing standard Ubuntu 24.04 jobs within GitHub Free minutes and storage. Use source CI for routine changes. Prefer the approved cloud path when native work is justified for available source. Reuse artifacts and retain the current three-day playback/diagnostic and seven-day build/report windows. Do not retrigger accepted jobs for documentation edits or to replace an expired historical reference. No larger runners, paid service or production signing without explicit approval.

The accepted playback job uses KVM, SwiftShader, the API 36 Google TV 720p image and one loopback ADB server on 5037. Disk reclamation and KVM preparation are restricted to disposable GitHub runners. Four consecutive boot, identity and package-manager checks precede the original installation and playback assertions. Bounded failure diagnostics and scoped teardown protect the runner. Never apply cloud cleanup or port changes to the laptop. It keeps ADB 5041, emulator 5580, resource checks and serial execution.

## Workflow usage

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
gh workflow run android-emulator.yml --ref main -f build_run_id=X86_RUN_ID
```

Replace the placeholder with a successful x86_64 manual build run from main
whose artifact has not expired. The emulator workflow checks out the matching
source, validates the APK checksum and exercises the existing Google TV
playback harness on a hardware-accelerated x86_64 runner. It does not rebuild
the application or silently use a phone image.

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

## Historical startup investigation · resolved by accepted run 49403863181

The first x86_64 build at 97c9d59 succeeded (49387588426). The first emulator attempt (49391297217) verified that APK but failed preflight with insufficient detail. The notes below record intermediate results before acceptance. They are historical, with no pending retry.

### Cloud emulator startup diagnostics

Attempt 49392704281 successfully downloaded the original APK, verified its
checksum, passed KVM and memory preflight, installed the API 36 Google TV
image and created the 720p AVD. The emulator process exited before boot;
the internal startup log was not retained, so the exact cause is unknown.

A later workflow revision adapted only the launch arguments of the
source-matched playback harness for headless CI: explicit SwiftShader
software graphics, no host audio and verbose startup logs. KVM CPU
acceleration, the exact TV image, offline APK verification, and the
existing playback assertions remain required. Those changes alone did not establish the root cause. Audio output remains
outside this test's scope.

Failed runs retain bounded emulator/ADB startup logs and host diagnostics
for three days. Review the failing step and these logs before another retry.
Do not enable a paid runner or substitute a phone image.

### Hosted runner storage correction

Emulator attempt 49394390497 identified the concrete startup failure:
2979.36 MB available for a userdata partition requiring 7372.80 MB.
The diagnostic log confirmed software rendering selection, KVM availability,
and successful TV image provisioning. This was a host storage failure before
Android boot, not an application playback failure.

The subsequent revision removed only unused NDK, .NET and Haskell toolchains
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
same-commit candidate evidence gate. Cloud emulator startup and playback were still open at that point.

### Cloud ADB readiness correction

Attempt 49396796640 passed disk cleanup and provisioning, with 20 GB
available and KVM usable. The emulator reported boot completed in 48601 ms.
The source-matched harness then failed before APK installation because the
ADB transport went offline during the package-manager query. Emulator and
ADB diagnostics showed transient transport disconnects. The exact reason for
the disconnect is not established.

The accepted revision uses one loopback ADB server on 5037 on the
disposable hosted runner. The laptop retains its dedicated server on 5041.
It starts the server before the emulator, requires four consecutive
successful boot, device-identity and package-manager probes within a
bounded five-minute readiness window, then calls the original source-matched
native installation and playback verifier without weakening assertions.
It captures bounded guest logcat before teardown when possible, stops only
the launched processes, and checks that no managed listener remains.
The final playback run passed after this change.
Local ADB isolation, APK contents, TV image, hardware acceleration and
test assertions are unchanged.
