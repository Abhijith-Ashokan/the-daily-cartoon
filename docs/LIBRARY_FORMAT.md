# Portable library proposal · format 1

Draft for Phase B review. No shipping parser or migration exists. The host experiment's three-column JSON array is a disposable fixture, **not** this format.

## Layout

Use a parent-authorized folder named TDC_LIBRARY by convention. On providers supporting these names:

```text
TDC_LIBRARY/
  Incoming/
  Library/Series Name/Season 01/Series Name - S01E01.mp4
  Needs Review/
  Artwork/
  Recovery/
  .tdc/
    manifest.json
    backups/
    staging/
```

Names aid people. They never convey identity or permission. Parent selects the actual root. Refuse initialization over unknown contents, including existing reserved names. Offer reconnect or a new empty directory. Never rename or erase pre-existing files to make room. Review can reference an untouched original without moving it. Prove dot directories and JSON round-trip. If a provider filters hidden entries, propose a visible TDC Metadata directory with the layout named in the bootstrap. Never silently create a second collection.

## Two stores

Internal private SQLite is the proposed transactional index. Use foreign keys, constraints, a single import writer and transactional, numbered migrations with a rollback plan. Keep progress and authorization independent from replaceable media. A removable live database risks detach during transactions, non-file-backed providers, locking and lost sidecars. Do not copy an open database file in isolation. Use a single read transaction for a logical snapshot or a [consistent SQLite backup](https://www.sqlite.org/backup.html) for internal rollback.

| Record | Minimum proposed fields and invariants |
|---|---|
| Library | Random library UUID, format version, generation, creation time, last verified snapshot. One active writer. |
| Storage volume binding | Private binding ID, library ID, local opaque root grant reference, optional volume hint, provider, capabilities and last verification. Rebind per installation. |
| Series | UUID, library ID, display title and parent correction. Display title need not be unique. |
| Season | UUID, series ID, optional season number, display order and kind including special. |
| Episode | UUID, series ID, nullable season ID, optional ordinal, title, explicit sequence and review status. Support seasonless and specials. Do not infer sequence through gaps. |
| Media asset | UUID, library ID, relative component array, byte size, SHA-256, container, codecs, dimensions, duration, compatibility status and optional artwork reference. Local URI cache is disposable. |
| Episode asset link | Episode ID, asset ID, segment order, optional bounded start/end and version preference. Multiple segments per file and alternative versions per episode. |
| Import job | UUID, source reference, stage handle, expected size/digest, state, candidate destination, verified output, error and checkpoint. Keep local handles private. |
| Review item | UUID, job and candidate IDs, reason, conflicting IDs and parent resolution. Never infer approval from a manifest. |

Use UUIDs generated once and retained across rename, reindex and restore. Index local content digests independently from episode keys. Exact hash matches can share an asset after verification. Conflicting identities require a decision even if bytes match. Same episode with different bytes could be a replacement or alternate version. Never overwrite. Future history uses profile and episode IDs, first completion, validated intervals and resume separately. Future lineup entries reference episode IDs and selection context. No history policy, scheduler or tracking implementation here.

## Snapshot and recovery contract

- Candidate bootstrap contains format major/minor, library UUID and layout. Each immutable generation has library UUID, sequence, parent generation, UTC creation time, schema version, record counts, metadata records and relative component arrays. Reference media and artwork by checksum. No absolute paths, platform URIs, PIN, pairing keys, API tokens, private source paths or executable SQL. Propose metadata-only portability initially. Progress recovery needs a separate privacy decision before v0.0.3.
- Export a consistent generation to a new name. Close, reread and verify byte count, SHA-256 and schema. Write a matching completion record last in Recovery. Retain prior good generations in backups. A bootstrap pointer can be stale. Never depend on atomic replace or overwrite. On removal, ignore incomplete generations. Define retention and consent before cleanup.
- On reinstall or another TV, obtain a fresh parent grant. Verify root identity before writes. Enumerate complete generations, reject malformed, oversized, escaping, cyclic, conflicting or unknown-major data, duplicate IDs and invalid links. Use the newest verified compatible generation. Show stale or divergent copies for review. Checksums cannot prove authorship or prevent rollback. Treat a cloned library as a possible fork.
- Restore into a fresh private database, validate references and migrations transactionally, resolve each relative path beneath the grant, verify size and digest, and quarantine missing, changed or duplicate matches. Rebind only unique verified assets after parent confirmation. Activate only after validation, preserving the previous store. Never infer episode identity or authorization from a filename. With no valid snapshot, offer a parent-reviewed salvage scan. Do not promise lost IDs or history.
- Keep SQL schema revisions independent from portable format versions. Read known older formats into a new generation through tested sequential transforms. Unknown required features or newer major versions stay read-only. Keep previous snapshots recoverable and migrate only with owner-approved tests for interruption.
