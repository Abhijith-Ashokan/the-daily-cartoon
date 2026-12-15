# Phase A · Google TV storage experiment

**Phase A remains open.** [PR #10](https://github.com/Abhijith-Ashokan/the-daily-cartoon/pull/10) merged the [PR #9 review corrections](https://github.com/Abhijith-Ashokan/the-daily-cartoon/pull/9#pullrequestreview-6348179433) on the accepted infrastructure at `56a17daef61a42a5478d3723dd509d58f014a22a`. The original feasibility branch stays at `17c95f24184a72f595ef739067941f28085615f4`. The diagnostic changes below require independent review. A new dispatch and Phase B each require separate approval.

[Manual workflow](../.github/workflows/android-storage-feasibility.yml) · [Test sources](../scripts/feasibility/cloud/) · [Verdict rules](../scripts/feasibility/cloud/observations.py) · [Offline tests](../scripts/feasibility/cloud/test_cloud.py)

## Failed run on 15 December 2026

[Run 49515586674, job 152441297095](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49515586674/job/152441297095) ran attempt 1 at `878820368ae936b41b1f4fdecfd025d58ec0425c`. [Artifact 16867735655](https://github.com/Abhijith-Ashokan/the-daily-cartoon/actions/runs/49515586674/artifacts/16867735655) matched GitHub's SHA-256 `9f0bea89bff9c0d8e6dc629b6a2e64ba49e7a6f108e8cffa9c62b4c2efc01982`. The original ZIP, extracted observations, workflow log archive, matching standalone job log, metadata and checksums are preserved locally outside version control. Verify the retained copies with `(cd builds/phase-a-cloud/49515586674 && sha256sum -c SHA256SUMS)`.

| Observation | What the original evidence establishes |
|---|---|
| Startup and controls | Four consecutive readiness successes after 22 boot attempts and again after 13 reboot attempts. The boot ID changed and the same public card reached mounted state. Creation of the owned MP4/JSON pair, the no-grant reader control, the one-video offer (flags 65) and process restart passed. |
| Reboot access | The reader returned `unavailable`. The previous check short-circuited on a missing matching persisted read grant, including a missing saved reference. A security exception or file-not-found during open produced the same result. A byte mismatch would have produced an error. The report cannot distinguish a lost grant, changed reference, provider visibility or transient indexing. A mounted card alone cannot resolve these alternatives. |
| Scoped consent | No verified Select or Back. OPEN_DOCUMENT cancelled and the other selection attempts found no safe selection. External playback and tree authorization remain BLOCKED. The controlled grant says nothing about a user's ability to select a file on TV. |
| Writer | `result_init=initialized` and `last_action=hold_media`, with neither a terminal hold result nor `media_writer_before`. The driver failed before it could verify the original PID or issue unmount. The old report cannot distinguish launch status, guest progress, a missing log response or a host exception. There was no observed removal or recovery failure on the card. |
| Cleanup | The probe exited 1. Its teardown could supersede the guest exception. The independent audit caught a ValueError and recorded FAIL, then successfully emitted upload outputs. It did not identify a listener, ownership marker, process or key. The upload succeeded and the final gate rejected INCOMPLETE. The aggregate counters cannot identify a leaked resource. |

The original interruption exception stopped the subsequent probes. Readback sat after the failing block. Reinstall and staging therefore remained BLOCKED alongside external access. Permissions and interruptions failed.

### Diagnostic changes for review

- Compare the reader's saved URI SHA-256 with the offer. Keep grant enumeration, exact match, modes, removable volume, MediaStore registration, row visibility and exact byte access separate for each checkpoint. The owner also queries its original Downloads row and matching collection entry after reboot. A filtered query cannot prove deletion. A single delayed reader and owner comparison after failure does not replace the first verdict or issue another grant. Require a positive check immediately before revocation.
- Retain launch status and nonce-scoped progress through file creation, open, write, sync, verification and descriptor validation. Limit helper log parsing to the last 1,500 entries and 65,536 characters. Persist only bounded codes, counts, process IDs and digests. A partial response after a failed launch cannot authorize unmount. Require matching start and hold PIDs, the exact synced length, the live process and an open descriptor.
- Stop dependent staging work on failure. Before resuming independent controls, recheck managed processes, the original mounted card, installed APK hashes, stopped helpers and offline state. A missing remount supplies no remount evidence. Unsafe identity, card or deadline failures terminate guest work.
- Record guest, shutdown, image and audit failures independently. Check every monitored port, ownership marker and matching process class, including zombies. Audit signing-key absence separately. After verified shutdown and input identity checks, inspect both components of each pair even on guest failure. Without the post-install guest witness and verified private reset the image cannot establish survival. Failed cleanup remains failed even if a later audit finds no residue.

## How to read a future run

Automatic source CI runs offline checks. Its success cannot establish a working TV picker, access after reinstall, virtual unmount behavior or physical USB compatibility. A skipped dispatch, missing report or interrupted job supplies no success evidence.

The manual job initializes every check to **BLOCKED**. An observed violation is **FAIL** and takes precedence. **PASS** requires the evidence below. Unreached or unsupported cases stay BLOCKED. The [report aggregator](../scripts/feasibility/cloud/report.py) requires all mandatory checks in each of five investigations. A blocked optional picker variant can coexist with a successful alternative. Its own result remains BLOCKED. Any failed subcheck, incomplete investigation, failed execution or failed cleanup prevents a green job. The audit makes `observations.json` available for upload before the final gate.

| Investigation | Evidence required |
|---|---|
| External media | Before installing the apps, place Seed.mp4 and Seed.json on one disposable 256 MiB FAT32 card. Check access before consent, obtain a verified remote selection, inspect the exact synthetic video, demonstrate direct playback, revoke access and confirm the surviving pair. A filtered MediaStore query alone cannot establish indexing. |
| Reinstall | Create a different MP4 and JSON under Download/Probe. A separate reader gets the identifiers without grants, then a controlled one-video offer. Uninstall only helpers absent at startup and hash-matched immediately before removal. Verify the same signed APK after each reinstall, fresh private state and no stale access. Reauthorize a matching tree and verify both shared files. The independent shutdown readback needs a guest-written witness. If an overlay hides the witness, survival is unknown. |
| Interruptions | Logically unmount the verified public virtual volume at each of three synced boundaries. Require an observed writer exit or a failed write or sync on the original descriptor. |
| Staging | After remount, force fresh processes to recover twice at each boundary. Only the original committed entry may be ready. Check active media, metadata, source and incomplete stages, reject equal-size corruption, and retry under a separate name. |
| Persistent TV access | Send Back for cancellation and Select on a focused control for consent. Verify the expected tree, exact bytes and scratch writes. Repeat after force-stop, reboot and remount. Release the grant and verify lost access. |

### Picker evidence

[The driver](../scripts/feasibility/cloud/device.py) checks foreground package and focus and records the actual input separately for each attempt. A handler or cancellation before Back cannot pass cancellation. An unsolicited successful return, including temporary access, is an unexpected auto-selection and fails. A verified temporary item read can establish one selection only. An unavailable mechanism, unsupported layout or nonfunctional stub cannot pass. The English control allowlist may miss a usable OEM interface.

[The helper](../scripts/feasibility/cloud/Probe.java) requests OPEN_DOCUMENT, PICK_IMAGES, GET_CONTENT and OPEN_DOCUMENT_TREE. Returned read, write and persistable bits are 1, 2 and 64. Persistent evidence requires taking the grant, finding the corresponding modes in Android's persisted permissions and doing real I/O. A one-item grant cannot qualify a writable tree. Neither helper requests storage permissions. No shell grants, all-files access or user media.

### Player authorization and seek evidence

1. The owner hashes the selected content URI in UTF-8 with SHA-256. It verifies the seeded bytes, explicitly grants the player package read access to that URI, and launches MAIN/Leanback. Plain clipboard text transports a per-launch nonce and synthetic identifier. It cannot confer permission. The [temporary entry](../scripts/feasibility/cloud/entry.js) checks the prefix, clears it and disables caching. There is no bundled-video fallback.
2. [Temporary copies](../scripts/feasibility/cloud/instrument.py) of the pinned App and Player pass the same source to expo-video and a [player-process probe](../scripts/feasibility/cloud/evidence.js). The driver binds telemetry to the foreground player PID, launch nonce and independently computed URI digest. Only allowlisted observations enter the report. Raw identifiers, thrown messages, clipboard contents and guest log lines stay out of the report.
3. The player's native Expo filesystem module opens the content through Android. Its returned MD5 is compared with the seeded fixture as a byte check. SHA-256 pins the archive, APK and clip, and the owner compares the actual bytes. MD5 has no trust or signing role. Successful playback also requires the expected scene, motion, pause, focused +5 s Select, a 4,500–5,500 ms paused player-position increase, resumed motion and Back. The two samples bracket the real +5 s callback, with the second taken 750 ms later. Changed pixels alone cannot prove seek.
4. Only after that positive control, force-stop the player, revoke its read grant and relaunch with the same URI and a new nonce. Require a different player PID, matching digest, an explicit Android security exception or permission denial from the player-context open, the error UI, Back and a successful owner reread of the same bytes. An open after revocation fails. Generic errors, missing evidence or ambiguous provider wrappers are inconclusive. The negative control measures the explicit open alongside the player UI. It cannot diagnose every underlying decoder error.

### Writer evidence and limits

[Transaction.java](../scripts/feasibility/cloud/Transaction.java) uses **app-specific external files**. It pauses after 65,536 synced media bytes, nine synced metadata bytes or nine synced commit bytes after moving both candidate files. The helper logs the writer PID with an open descriptor. Before unmount, the driver checks the live owner PID and its process directory. After unmount, before any force-stop, it checks the process list and original PID directory. Zero in the after field means the original PID was confirmed absent. A replacement process cannot report I/O for that writer.

If the writer survives, the helper attempts a positional rewrite of the identical first byte and syncs the descriptor. Only an observed write or sync exception from the same PID qualifies. A missing descriptor, successful flush, short write or ambiguous PID cannot pass. Recovery is measured separately. This models a logical unmount at a known boundary. It cannot establish physical removal, power-loss durability, shared MediaStore or SAF transaction behavior, or a product recovery engine.

## Security and cost

- Manual dispatch on private main only, first attempt, explicit operator confirmation of owner approval, free minutes, storage and blocked overages. The confirmation does not query billing. One standard Ubuntu 24.04 hosted runner, estimated 10–20 minutes, 30-minute cap. No matrix, automatic native rebuild or retry.
- Read-only contents and actions access. Pinned actions and source-matched fixture inputs from build `49401072480`, artifact `16814032716` (scheduled expiry 21 December 2026 at 22:01:15 UTC). Stop on expiry, digest mismatch or source drift. No laptop APK upload. Derived apps use one ephemeral certificate per run. A derived test APK is ineligible for accepted playback or release evidence.
- Hosted-only KVM setup and disk reclamation. Require 3,072 MiB available RAM and 9 GiB disk headroom before launch. One loopback ADB server, SwiftShader and four consecutive readiness successes before installs and again after reboot. Verify shutdown, ports and signing-key removal. Keep only the bounded JSON report up to 10 MiB for three days. No LAN listener, physical devices, production keys or public distribution. Never run hosted provisioning on a laptop.
- The player retains its base manifest. Exported test activities and the clipboard transport belong only in this isolated guest. Clipboard availability, native error specificity, release logging, UI focus, card overlays and actual cleanup remain unverified. No physical TV, USB, household network or tvOS result.

## Offline validation

From the repository root with the pinned Node and pnpm versions, frozen app and QA dependencies, Python, FFmpeg and the project SDK available, run serially.

```bash
bash scripts/check.sh
python3 scripts/test_verify_apk.py
python3 -m py_compile scripts/feasibility/cloud/*.py
(cd tv-app && pnpm run typecheck && pnpm run lint)
actionlint -shellcheck "$(command -v shellcheck)" .github/workflows/android-storage-feasibility.yml
shellcheck scripts/check.sh scripts/feasibility/cloud/prepare.sh
git diff --check
```

For offline packaging only, use JDK 17, Android platform 37.0, build tools 37.0.0, mksdcard and mtools. Set `ARCHIVE` to the verified local copy of the exact accepted x86_64 archive and run `bash scripts/feasibility/cloud/prepare.sh "$ARCHIVE"`. The script uses an ignored temporary directory and never starts a guest. Do not run the hosted controller locally.

The December 15 offline run passed 30 harness tests (including the JS controls), 14 Node regressions and 7 APK verifier tests. The 11 additional harness tests exercise automatic picker results, missing input, process and digest binding, native denial versus generic failure, seek evidence, writer death and same-PID I/O. Static workflow, shell, Python, TypeScript, lint and archive checks passed. Clean preparation reused 464 cached packages with an unchanged lock, replayed all three stages twice on the host JVM, rejected five invalid states, compiled both helpers, bundled the instrumented player, verified signatures and read back the seed. No Android emulator was launched.

After run 49515586674, the same offline checks passed with 42 harness tests, 14 Node regressions and 7 APK verifier tests. The 12 new tests cover launch and descriptor evidence, grant and URI distinctions, delayed observations, safe continuation, combined exceptions, cleanup predicates and image trust. Clean preparation compiled and signed the disposable apps, exercised duplicate intent rejection and both replays per stage, rejected all five corrupt states and preserved the lock. The revised helpers have no guest runtime result yet.
