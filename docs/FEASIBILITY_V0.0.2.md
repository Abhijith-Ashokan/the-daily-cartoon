# v0.0.2 Phase A · owner review

14 December 2026 · **Stop for review. Conditional feasibility, no release candidate.**

**The main risk is obtaining a durable, parent-selected directory on a TV.** The Google TV emulator mounted a virtual removable card, accepted streamed writes and played an authorized file with the existing player. Its system folder picker returned no URI. On this image a household cannot complete the proposed library setup. Qualify an actual TV before adopting the storage design.

## Baseline and evidence boundary

At entry standard Git discovery through .local/git showed clean main. HEAD, cached origin/main and the peeled annotated v0.0.1 tag agreed at `fa4e9491d14df481f154f8d63fbb20df4815c92d`. Both configured origin URLs pointed to Abhijith-Ashokan/the-daily-cartoon on GitHub. The owner confirmed acceptance and private publication. Verification of remote state is separate from cached refs. See [handoff](HANDOFF_STATUS.md) for subsequent CI reconciliation. Git fsck succeeded with two dangling trees, left intact.

Reviewed [release evidence](RELEASE_READINESS.md), [native debug observations](evidence/android-tv.txt), app source, target generation, installed modules, tests, locks and guarded build/launch/stop scripts. Reverified the 30,365,150-byte x86_64 archive against SHA256SUMS, build output, signature, embedded JS, two generated clips and two images. Digest `99554113599482cb172c8cc50bbe1a79665ca7ff271e93cc802e34c549eb2c4a`. No app or lock changes. The accepted binary plays bundled fixtures only. The experiments below ran in a separate test copy or disposable host directories. See [exact commands](ENVIRONMENT.md#phase-a-probe-runbook).

## What was observed

| Level | Result and scope |
|---|---|
| 1 · Host | **Pass, fixture mechanics.** Six isolated Python tests. Indexed 500 small synthetic records on disk with UUIDs in temporary SQLite. Detected a duplicate digest, retained ID across rename, moved the fixture root, rejected a truncated generation and restored the prior JSON into a fresh DB. All rows and hashes matched. These are stand-in bytes, not 500 decoded films or a tested application index. |
| 1 · Faults | **Pass, controlled cases.** Exclusive open refused an occupied name. SHA-256 copy preserved source and target. Injected ENOSPC, EIO and EACCES left incomplete bytes. Simulated missing, wrong and returning root. A writer exited with code 23 before commit. SQLite reopened with integrity OK, staging state and an uncommitted partial file. FFprobe rejected bad bytes. No production recovery engine tested. |
| 2 · Volume | **Pass, virtual only.** Emulator 37.3.10, HouseholdTV720, Google TV Android 16 API 36, x86_64 KVM, two cores, 1,536 MiB, 1280×720. The AVD specifies SD support but had no default sdcard.img. Explicit 256 MiB FAT32 image gave one disk and a mounted public volume. Android reported primary emulated/nonremovable and secondary removable/nonemulated. The latter is a virtual SD card. App-specific usable space at probe start was 264,242,688 bytes. Wait for mount after boot. |
| 2 · Picker | **Fail on this image.** OPEN_DOCUMENT_TREE, OPEN_DOCUMENT and CREATE_DOCUMENT all resolved to `com.android.tv.frameworkpackagestubs/.Stubs$DocumentsStub`. No DocumentsUI package listed. ExternalStorageProvider package and media packages present. The app launched the tree intent, immediately regained focus, received RESULT_CANCELED (0), no data and zero persisted grants. No remote selection possible. [AOSP stub implementation](https://android.googlesource.com/device/google/atv/+/master/FrameworkPackageStubs/src/com/android/tv/frameworkpackagestubs/Stubs.java). |
| 2 · Persistent tree | **Blocked.** No SAF grant to take, reopen after process restart or reboot, revoke or recover after reinstall. No SAF enumeration, rename, cross-folder move, capacity or playback proven. Reinstall must be designed for a new grant. No privileged substitute. |
| 2 · Files | **Pass in narrower scopes.** Created stage and ready directories, listed entries, streamed to app-specific space on the removable volume, synced, reopened, hashed and moved between them. Separately inserted an owned pending MediaStore video on that volume, copied the synthetic clip, published, renamed and moved it between two Movies subfolders. Query verified changed name, parent and size (one updated row). No arbitrary tree, recovery sidecars, existing-file rights or atomicity proven. |
| 2 · Inspection | **Pass for one clip.** Native extractor reported video/avc and audio/mp4a-latm. Retriever reported 18,000 ms, 960×540 and returned a scaled frame. FFprobe and full host decode verified both MP4/H.264/AAC fixtures. Android container detection, corruption handling and broader codec support remain open. |
| 2 · Direct play | **Pass for a scoped test provider.** A separate helper granted the player a read-only content URI backed by the verified 585,520-byte file on the secondary volume. The original Player used expo-video with caching disabled and Metro absent. Provider logged a file open. RGB samples changed by 1,632 in motion, 0 paused, 2,153 across paused +5 s and 1,369 on resume. Inspected motion, paused seek, Back and restored focus. No full-file copy requested on the playback path. No long-file storage profiling, managed index or internet-isolation test. |
| 2 · Loss | **Partial.** After explicit provider revocation and player restart, Android logged SecurityException, the app displayed a playback failure with Back focused, and Back restored the first tile. The virtual public volume separately unmounted and remounted and the app observed both states. This was controlled ejection after the test, not mid-stream physical loss or persistent SAF revocation. |
| 3 · USB passthrough | **Option verified, mass storage blocked.** Installed emulator help exposes host passthrough by vendor/product and optional bus/port. [Emulator release notes](https://developer.android.com/studio/releases/emulator) describe platform-specific support. No hardware connected or host permissions changed. Host access, exclusive attachment, guest driver, mount, provider and eject behavior remain unverified. A physical disk would not fix this image's picker. |
| 4 · Television | **Blocked.** No physical TV, drive, real remote, port-power or OEM evidence. AVD verification cannot qualify a model. |

Early runs matter. The memory check rejected 2,568 and 3,060 MiB, then allowed guarded launches including the final one at 4,457 MiB. The first client expected a response after disconnect. ADB can close before a response, so the final run checked receiver state and a fresh retry instead. An early player force-stop after granting produced no provider open. A subsequent run with a bare descriptor logged opens but no motion and an ExoPlaybackException. The successful helper retained the verified file reference and returned an explicit offset and length. These changes were combined, so the precise cause is unisolated. Test unknown lengths and nonseekable descriptors as separate failure cases. Shutdown of the first dedicated ADB required a second scoped stop. Final run exited 0 and stopped both managed processes.

## Temporary transfer experiment

The isolated Java helper bound only guest loopback while its activity was visible. The Python client used a temporary [ADB forward](https://developer.android.com/tools/adb), a disposable private session secret and a fixed PUT endpoint. ADB run-as retrieved the test token. This is a development harness with a narrow HTTP subset. No browser, real LAN, permanent service or production pairing. [Emulator network topology](https://developer.android.com/studio/run/emulator-networking-address) differs from a household network.

| Stimulus | Receiver observation in final run |
|---|---|
| Wrong token, traversal request, declared 50,000,000 bytes | 403, 404, 413 respectively. No file staged. |
| Client closed after 4,096 bytes | 400 on receiver, one incomplete stage, zero ready. No reliance on returning a response to a closed client. |
| Wrong SHA-256 | 422, two staged, zero ready. |
| New complete request | 201. Verified 585,520 bytes by SHA-256 reread, one ready. Retry used a new file. |
| Existing output | 409, still one ready. No replacement. |
| 60 repetitions of the synthetic payload | 201. Verified 35,131,200 bytes. This is a bulk byte fixture, not a second playable video. |
| Activity stopped during another write | Active connection closed and no new response through the forward. Forward removed. Incomplete files left in disposable storage. |

One 65,536-byte payload buffer is reused for write and reread per serial request. The Android receiver never assembles a video in memory. This bounds the application copy loop only. No process heap profile, multi-gigabyte workload, sustained throughput, timeout expiry test, sleep test or interrupted offset resume. HTTP is unsuitable for production. See [security and Play constraints](SECURITY_MODEL.md) for Android 17 permissions, standby, pairing, trusted TLS, browser boundaries and parent guidance.

## Recommendation and risk register

Use [capability-tested SAF](MANAGED_STORAGE_SPEC.md) on qualified TVs and [private SQLite plus portable snapshots](LIBRARY_FORMAT.md). Propose a Kotlin Expo adapter for grants, volume events, capability checks, native streaming, hashing and media inspection. Keep expo-video, the remote UI, TV plugin and existing TS tools. The [portable core](ARCHITECTURE.md) can later serve a Node host. No FastAPI migration or external service. See the [decision record](ADR_STANDALONE_ARCHITECTURE.md).

| Severity | Risk | Required evidence or mitigation |
|---|---|---|
| Critical | TV advertises a nonfunctional picker | Test a real remote and durable read/write tree on a named model before supporting it. No broad access fallback. |
| Critical | Uninstall deletes app-specific media or interrupted writes lose originals | Never entrust household originals to app-specific storage. Verify no-replace operations, journal recovery, dual generations and a second-device restore. |
| High | Incompatible provider, read-only filesystem, insufficient power, stale space or swapped drive | Per-model matrix, test large seeks and induced faults. Fail closed on identity or space uncertainty. |
| High | Unsafe LAN exposure or bypass of parental controls | No shipping listener until authenticated transport and review. Restrict other players at OS level where supported. |
| High | Recovery imports forged metadata or private history | Strict validation, parent confirmation and no automatic authorization. Decide encryption and lost-key recovery separately. |
| Medium | ARM and vendor decoder differences, memory pressure | Cached release AARs contain arm64-v8a React Native and Hermes libraries and Gradle includes the ABI. No ARM build or run. Preserve guards, check final ABI slices and run on hardware. |

## Other targets · no new SDKs

- Android TV and Google TV share this candidate. Only the Google TV image above was exercised. Test other launchers, OS releases, USB, power and networking independently.
- Apple TV remains a future connected client. Generated target markers pass. No Xcode, simulator, device, USB or LAN proof. [Apple's tvOS guide](https://developer.apple.com/library/archive/documentation/General/Conceptual/AppleTV_PG/index.html) informs the storage distinction.
- Samsung documents [Tizen USB enumeration and notifications](https://developer.samsung.com/smarttv/develop/guides/data-handling/handling-usb-storages.html). Verify model, privileges, write support, playback and networking separately.
- LG [webOS TV API references](https://webostv.developer.lge.com/develop/references) require a separate public-API and store review. Third-party USB writes and inbound listeners are unverified.
- Amazon [Fire OS](https://developer.amazon.com/docs/fire-tv/fire-os-overview) is Android-based. Recheck document providers, device ports and lifecycle. [Vega OS](https://developer.amazon.com/docs/adbt/port-fire-os-app-to-vega) has its own runtime and porting path. No APK, Kotlin module, storage or listener compatibility assumed.

## Owner decisions before Phase B

1. Approve a capability-qualified Android TV / Google TV MVP, with unsupported-device messaging when scoped access fails. Decide whether to investigate a separate MediaStore layout for pickerless TVs before implementation. Recommend qualifying SAF first.
2. Approve the portable TS core, Kotlin adapter and internal SQLite proposal, with future host runtime deferred.
3. Approve the versioned directory layout, verified copy with originals retained and metadata-only recovery initially. Decide whether portable progress must follow later and what privacy and retention guarantees it needs.
4. Select a physical test model and an empty or expendable portable drive for the next authorized hardware test. Approve only the intended test directory and synthetic writes. No formatting, repartitioning or destructive tests implied.
5. Keep network delivery gated until an offline trust approach is approved. Decide whether a companion is acceptable if browser-only trusted pairing cannot be made safe.

[Implementation sequence and acceptance checks](V0.0.2_IMPLEMENTATION_PLAN.md) · [Test gaps](TEST_PLAN.md) · [Handoff](HANDOFF_STATUS.md). **No Phase B work until explicit approval.**
