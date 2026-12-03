# Product candidate — recovery architecture R1

**Status:** `ARCHITECTURE_PROPOSED_PENDING_INDEPENDENT_ACCEPTANCE`  
**Phase:** architecture only; no implementation and no execution authority.  
**`live_effects`:** `0`  
**`execution_authority`:** `NONE`  
**`release_freeze`:** `true`  
**`operator_action_now`:** `null`

## 1. Product decision

Build one small, product-specific FRIDAY/Hermes backup/restore facility for a stopped installation. It must restore useful state after **complete loss of the source filesystem**, without pretending that fresh directories are the old physical transaction.

The candidate has exactly four administrative operations:

```text
backup -> verify -> restore -> readback
```

The central design decision is:

> Restore preserves release content, logical data and historical evidence, while creating new local physical objects and a new immutable restored-state record. Historical receipts, journals and CAS are never rewritten and are never used as the target's live transaction identity.

The facility is deliberately not a general backup platform: no backend plugin API, scheduler, cloud protocol, deduplication service, database, arbitrary user include/exclude language, automatic START, automatic rollback or automatic deletion of recovery points.

OR7 remains an unchanged accepted file-only prototype. Its reusable algorithms are sources for small product primitives; its fixture binding and A/B/C operator are not product dependencies.

## 2. Accepted inputs and boundary

| Input | Exact identity | Use here |
| --- | --- | --- |
| `analysis/2026-12-01-operational-reliability/OR8-B6-IDENTITY-RECOVERY-ENGINEERING-R2.md` | SHA-256 `90ea3ab3a4a36c8cafa3bb73bc6416e74bc6bf6ee54a90ea5fe519ff2000b651` | Accepted boundary: unchanged OR7 cannot adopt fresh-inode history. No repeated source audit. |
| Original-Sol B5/B6 STOP review | SHA-256 `e42d2f3812212e2a50c1db1342352766316e30606d542749ee05a40d15c4a6d2` | Confirms the old-component STOP; does not prohibit this separately authorized product candidate. |
| Accepted integrated recovery scenario, especially §5 and §6 | `OR8-FRW-OR8-QUAL-INTEGRATED-RECOVERY-SCENARIO.md`, SHA-256 `39aa2ac7d8cc1c8f807debb9419d0b6aa8e3984b457a97b69e06026e6bdb93b8` | Full inventory, P0/P1 placement, protected-copy readback and no-replay requirements. |
| IC2 generation/recovery contract | `/home/jericho/.cache/FRW-ASTRA-OR8-INTEGRATED-STATIC-IC2-R2-1203.F5PHI1gw/IC2-GENERATION-RECOVERY.json`, SHA-256 `247c81ee83d05637eddc6bc97d6094aa3f7e0a1f64d58204181b3eeb7539a066` | Real generation remains authoritative metadata; forward/full restore and UNKNOWN rules. |
| Product installer architecture assignment | `ASTRA-PRODUCT-INSTALLER-ARCHITECTURE-20261203.md`, SHA-256 `f608f435b656db59818b9c0125668da3ec843081234280398b2ffa119ded7c3e` | Stable code/data layout, version-independent release artifacts and fresh live transaction ownership. |
| Product installer R1 and controlling addendum | `PRODUCT-INSTALLER-ARCHITECTURE-R1.md`, SHA-256 `b379f8089c66bcb663be91171b55f2946b5d83bd673a51bc1035402fd738176e`; addendum SHA-256 `9c0cc307561380cf3b7d8dea750bd3160e1b3634e4dee31f71185fce582b9d0e` | Existing `friday_install.py` dispatcher, one import-safe `friday_release.py`, real H/S/J roots and fresh local binding/CAS. |
| Product metadata R1 | `PRODUCT-METADATA-ARCHITECTURE-R1.md`, SHA-256 `a45e67b3c23dcd8ff6abf159acdbb8527fa2bd6775243d7b393a6bfc46589e83` | Exact observed-format schema, safe canonical digest, no-cycle ordering, declarations and recovery decision interface. |
| Product lifecycle R1 | `PRODUCT-LIFECYCLE-ARCHITECTURE-R1.md`, SHA-256 `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823` | `STOPPED_FENCED` handoff, absent restored start permit and separate future runtime authority. |
| OR7 accepted package | Manifest SHA-256 `737a0ff4a6697c0b7e8e68703acc563aba940b416dddf1adf623be4f61cefa3e` | Primitive reuse only; package and evidence remain unchanged. |

This proposal does not close actual P0/P1 capture, real restore, installation, causal START, B8 lifecycle, WAL R2 or integrated qualification. Those remain separately admitted operations.

## 3. Owned scope and component boundaries

### Recovery owns

- a fixed product layout descriptor consumed from the installer;
- stopped raw inventory, complete absence accounting and bundle sealing;
- local tar archive integrity and full member retrievability;
- materialization into an explicitly admitted empty target;
- immutable restored-state provenance;
- raw and approved semantic readback on detached protected copies.

### Installer owns

- real stable layout: versioned release store outside stable home, physical `home/hermes-agent`, `home/plugins`, stable global/profile/shared data;
- release ID/manifest/runtime/provenance verification;
- fresh local installation ID, active current, physical CAS, lock files and future live transaction journal;
- a restore-origin genesis operation which references `restore_id` but does not copy an old operation ID.

### Metadata/IC2 owns

- authoritative cohort/data-generation/format/ledger descriptors;
- release-to-data compatibility declarations;
- version-pinned semantic readback contract and approved SQL projections.

### Lifecycle/B8 owns

- actual STOP, start inhibition, writer exclusion and stopped-cut evidence;
- proof that a restore target is non-exposed and has no unit/socket/writer;
- every future START, fresh InvocationID/process/socket identity and runtime no-replay reconciliation.

Recovery never calls systemd, starts Gateway, opens a listener or dispatches an effect.

## 4. Minimum full-backup inventory

One backup is one coherently stopped logical cut across every root. Multiple physical tar members are fine; joining observations from unrelated cuts is not. The installer-generated `friday.product-recovery-layout.v1` descriptor enumerates every role below, including verified absences. There are no broad excludes named `cache`, `tmp` or `generated`.

### 4.1 Stable topology and code/data separation

The descriptor binds:

- global home, every configured profile, shared storage and each declared redirected root;
- profile/session/store/workspace linkage and all required empty directories;
- versioned release store, selected and previous release pins and every journal-referenced release;
- physical `home/hermes-agent`, `home/plugins`, source/project/provenance receipt and install-stamp paths;
- stable mutable data separately from replaceable physical code projections.

The archive preserves logical role IDs and normalized relative paths. Source absolute paths and source device/inode observations are attribution, not requirements for target equality.

### 4.2 SQLite and durable sidecars

For every global, profile and shared database, inventory separately records:

- `state.db` main file;
- `-wal` and `-shm` as `ABSENT`, `PRESENT_EMPTY` or `PRESENT_POPULATED` with exact bytes/hash when present;
- rollback/super-journal, maintenance, FTS, quarantine, ownership/lease and other backend-required durable sidecars;
- association to the correct global/profile/shared cohort.

There is no checkpoint, compaction, migration, repair or regeneration to simplify backup. Main-only integrity is never a full readback.

### 4.3 User content

Include all global/profile/redirected:

- workspaces and received/generated/pending artifacts;
- document caches, cache indexes/metadata and reopen linkage;
- materialized objects referenced by sessions, routes, obligations or receipts;
- declared empty directories and required absences.

No document cache is considered disposable merely because of its name.

### 4.4 Sessions, routes and effects

Preserve exact bytes and semantic classes for:

- sessions, route scopes, ownership and workspace references;
- channel directories, pairing/rate-limit/pending records and active-session records;
- ingress dedup, receipt leases, delivery obligations, attempts and referenced payloads;
- ACK, acknowledgments, original timestamps and authority/clock records;
- delivered, uncertain and turn-owned UNKNOWN as distinct classes;
- pending resume state and existing STOP_UNCONFIRMED/UNKNOWN evidence.

Restoring these records does not settle UNKNOWN or authorize resume.

### 4.5 Config, install and logical generation

Include:

- effective global/profile config, non-secret private overrides and provider references;
- install ID, source/project/variant pins, installer markers/stamps and relevant bundled plugin/skills state;
- interpreter/dependency origin and selected release/data compatibility binding;
- authoritative logical data/generation/format/ledger descriptor and its SHA.

The tool never invents a numeric generation from SQLite schema 31, FTS 3, OR7 A/B/C or a fixture label.

### 4.6 Protected X02 and secret-bearing roles

The ordinary manifest contains only:

- `PRESENT`/`ABSENT` and owning global/profile role;
- same-home/principal binding class;
- protected custody reference and approved digest, when supplied by an authorized protected-custody source.

The ordinary archive does **not** contain X02 key material, raw protected values or secret-bearing evidence. If such a role is present, the bundle names an external protected-custody dependency. Restore cannot claim that role recovered until that dependency is separately restored and verified. The minimal VM synthetic case uses X02 absence or credential-free descriptors and needs no encryption/key manager.

### 4.7 Gateway/runtime records

Include exact stopped `gateway_state.json`, clean-shutdown/heartbeat/host/rendezvous records, durable locks/leases/receipt metadata, declared runtime sidecars and relevant diagnostic cursors.

Old PID, boot, manager job, InvocationID, cgroup and socket records are historical evidence only. Executable processes, listeners, socket endpoints and held locks are not archive payload.

### 4.8 Release/update history and supported metadata

Include as immutable historical evidence:

- current and previous release pins;
- release store/manifests and all selected/retained/journal-referenced release content;
- original physical placement inventories and retained previous trees;
- original current, intent/event chains, commit seals, current CAS and fixture/root binding;
- update/writer lock files as bytes/metadata, not held locks;
- inhibition/mask records and exact applicable real unit/drop-ins/env definitions;
- source/target correspondence, operation/attempt IDs, clocks, authority epoch and independent-review pins.

Present entries record normalized path, type, bytes/hash, mode, numeric UID/GID, link count and mtime. Source device/inode/ctime and live CAS may be recorded as observations. Target comparison does not require these old physical values. Unsupported ACL/xattr/type/link topology is refused, not normalized away.

## 5. Four explicit identities

| Identity | Content | Survives full FS loss? | Restore rule |
| --- | --- | --- | --- |
| **Release content identity** | Release ID, manifest SHA, source/project/variant pins, member hashes/modes, runtime/dependency identity | Yes, as exact retrievable content | Re-materialize and independently verify exact bytes. New inode/device/path is acceptable. |
| **Logical data/generation identity** | Global/profile/shared cohort descriptor, authoritative generation/format/ledger declaration, DB/sidecar bytes, sessions/effects and user content | Yes, as stopped logical state | Preserve bytes and logical generation. Recovery assigns no generation and performs no migration. |
| **Live physical transaction identity** | Local current object, role device/inode inventory, CAS, lock descriptors, physical operation journal/seals and installation-local binding | Not as live target identity | Archive as opaque historical evidence. Never require old CAS equality on a fresh target and never copy old locks into active lock paths. |
| **Restored-state provenance** | New restore ID, backup/source-cut pins, raw inventory result, old history digests, new target/install/operation IDs and fresh local state pins | Created by each restore | New immutable record links old logical/content identity to new physical objects without changing history. |

A source backup verifies the live physical CAS at its stopped cut to prove source coherence. A fresh target is admitted through restored-state provenance and a newly calculated local CAS. These are intentionally different admission paths.

### 5.1 Historical versus active update state

The target uses two namespaces:

```text
<TARGET>/.friday-recovery/history/<backup_id>/...
    original current/CAS/journal/seals/locks/unit observations, byte-exact

<TARGET>/<installer-live-layout>/...
    new current, new locks, new physical role roots, new CAS and new genesis journal
```

Old current/journal files are never placed at the installer's active current/journal endpoints. The installer verifies and projects the selected release from exact content, then creates a new genesis record:

```text
operation = restore-<new-uuid>
origin_restore_id = <new-restore-id>
release = archived selected release identity
previous = null
historical_previous = referenced only through restored-state provenance
```

`previous=null` is important: no live A→B transition occurred on this filesystem. Previous releases remain retrievable in the store and old retained trees remain in history, but an old previous is not silently turned into a live rollback edge. A later rollback is a new, separately admitted operation with current compatibility checks.

## 6. Versioned local bundle format

### 6.1 Bundle layout

Envelope schema: `friday.product-backup-bundle.v1`.

```text
<bundle>/
  payload-manifest.json                 canonical complete logical inventory
  metadata/observed-format.json         metadata-owned safe observations/digests
  metadata/runtime-install-receipt.json exact source install receipt copy
  manifest.json                        final cut/release/provenance envelope
  archive.tar                          uncompressed PAX tar, self-contained payload
  seal.json                            immutable integrity/retrievability seal
```

`archive.tar` contains exact copies of all JSON files above plus:

```text
payload/<role_id>/<normalized-relative-path>
```

No compression, encryption, deduplication or sparse-file-specific encoding is required in v1. Archive bytes need not be reproducible across repeated backups; the exact archive SHA identifies the delivered artifact, while canonical manifest/inventory hashes identify logical content.

Derived identities, in dependency order:

```text
payload_manifest_sha256 = SHA256(exact payload-manifest.json bytes)
backup_id = payload_manifest_sha256
observed_format_sha256 = SHA256(exact metadata/observed-format.json bytes)
manifest_sha256 = SHA256(exact final manifest.json bytes)
archive_sha256 = SHA256(exact archive.tar bytes)
seal = {backup_id, payload_manifest_sha256, observed_format_sha256,
        manifest_sha256, archive_sha256, archive_bytes,
        payload_entries, payload_bytes}
```

The payload manifest is created first. `metadata/observed-format.json` then references `backup_id` and `backup_payload_manifest_sha256=payload_manifest_sha256`. The final manifest references the observed descriptor and install receipt, never the reverse. This is the metadata R1 no-cycle rule. `seal.json` remains external to the tar to avoid a circular archive hash.

Bundle creation uses exclusive create and a temporary sibling directory. Only after complete archive readback and observed-format creation is the directory sealed and made read-only. Existing P0/P1 bundles are never overwritten.

SHA protects integrity under protected custody; it is not a signature against a malicious administrator who can replace the entire bundle. v1 does not claim that stronger threat model.

### 6.2 Manifest fields

The formats have fixed product schemas, not arbitrary backup plugins.

`payload-manifest.json`, schema `friday.product-backup-payload.v1`:

```text
schema, format_version, layout_sha256
roots[]: {role_id, role_kind, source_path, target_role}
entries[]: {role_id, path, entry_kind, bytes, sha256,
            mode, uid, gid, nlink, mtime_ns, comparison_class}
absences[]: {role_id, path, absence_class}
source_observations, limits
```

Final `manifest.json`, schema `friday.product-backup-bundle.v1`:

```text
schema, format_version, created_at, tool_version
backup_id, payload_manifest_sha256
observed_format_sha256, runtime_install_receipt_sha256
semantic_contract_sha256
source_cut: {cut_id, cut_sha256, point, stopped_at, writer_exclusion_sha256,
             source_live_CAS_sha256, source_roots}
parent_p0: null | {backup_id, manifest_sha256}
release_selection: {current, previous, journal_referenced[]}
logical_data: {cohort_descriptor_sha256, generation_declaration_sha256}
protected_roles[]: {role_id, presence, custody_class, custody_reference?}
historical_live: {current_sha256, journal_tree_sha256, CAS_sha256}
```

`metadata/observed-format.json` uses the metadata candidate's exact `friday.product.backup-observed-format.v1` schema. Its `backup_id`, cut status, writer exclusion, install binding, cohort/WAL/SHM/sidecar and recovery/effect classes remain attributable observations; later compatibility decisions are separate immutable records.

`comparison_class` is one of:

- `RELEASE_CONTENT`: exact release member bytes/mode/inventory; physical timestamps and inode are fresh;
- `MUTABLE_STATE`: exact bytes plus supported mode/UID/GID/nlink/mtime and topology;
- `HISTORICAL_RECORD`: exact bytes/supported metadata in the history namespace only;
- `PROTECTED_DESCRIPTOR`: presence/custody metadata only, no secret bytes.

`source_identity` and source ctime can be kept in a separate source-observation block, but are not target comparison fields. Atime is preserved during source reads where supported and is not a restored equality field.

### 6.3 Complete absence and closure rules

- Every declared role/path appears exactly once as present or absent.
- `ABSENT`, `PRESENT_EMPTY` and `PRESENT_POPULATED` are distinct.
- Every present archive member maps to exactly one payload-manifest entry; duplicate names are refused.
- Every source root is fully enumerated. An unexpected file, directory or unsupported type fails backup.
- After restore, the union of expected restored entries and the explicitly declared new recovery/installer genesis entries must equal the actual target inventory. Unexpected extras fail readback.
- Required absences include transient sockets/live endpoints and declared absent DB sidecars. An absent sidecar is not created merely to simplify SQLite opening.

### 6.4 Size, path and resource limits

Fixed v1 safety limits, streamed in bounded chunks rather than loaded into RAM:

| Limit | v1 value | Failure |
| --- | --- | --- |
| JSON manifests/descriptors combined | 64 MiB | `SIZE_LIMIT_EXCEEDED` |
| Present entries plus absences | 250,000 | `SIZE_LIMIT_EXCEEDED` |
| Single regular file | 4 GiB | `SIZE_LIMIT_EXCEEDED` |
| Total present payload | 64 GiB | `SIZE_LIMIT_EXCEEDED` |
| UTF-8 relative path | 4,096 bytes, normalized POSIX components | `PATH_UNSUPPORTED` |
| Hash/copy chunk | 1 MiB maximum | implementation constant |

Paths may contain spaces and Unicode, but no absolute path, empty/`.`/`..` component, NUL, symlink component or duplicate normalized spelling. The archive format and CLI use null-delimited stock tar file lists or equivalent stdlib-safe handling; newline-containing names require a focused test before being admitted.

Backup and restore preflight use `statvfs` and require payload space plus manifest/archive overhead and a declared reserve. Semantic readback additionally requires one detached copy of all DB roles plus 1 GiB scratch reserve. These are design caps, not an observed VM capacity claim.

## 7. Integrity, source-cut attribution and semantic oracle

### 7.1 Backup source coherence

Required input `stopped-cut.json` is signed/authorized by the existing admission process or, at minimum, pinned by exact SHA in that admission. It contains cut ID, P0/P1 kind, roots, live CAS observation, stopped/inhibited/writer-exclusion evidence and clocks.

During backup, the tool:

1. verifies the exact layout, cut descriptor and source root ownership/types;
2. acquires existing installer update/writer locks without creating missing ones, while lifecycle maintains global writer exclusion;
3. compares root identities and current live CAS to the stopped cut;
4. hashes/copies every role with no-follow/no-atime semantics;
5. repeats source identity, size, timestamps and live CAS observation before sealing.

Any drift produces `SOURCE_CUT_DRIFT`; an unsealed output is not P0/P1. No before/after hash check alone substitutes for lifecycle writer exclusion.

### 7.2 Protected SQLite copies and oracle

Original source or restored DB files are never opened by SQLite. For the semantic oracle/readback, the tool uses the accepted IC4-style method:

- exact regular/non-symlink source and `dd iflag=noatime,nofollow conv=fsync,excl` or the equivalent reviewed primitive;
- separate fresh `0700` scratch hierarchy;
- stock `sqlite3 -batch -bail -safe -readonly -nofollow` on the detached copy only;
- no `immutable=1`; copy-side SHM changes are allowed only in scratch;
- source bytes/identity/mode/size/atime/mtime/ctime compared before/after.

To create a source oracle without contaminating archived bytes, raw payload members are copied and hashed first; a separate semantic copy is then used for approved queries before final archive/seal publication. Raw-only output with no required semantic oracle remains `BACKUP_UNSEALED` for P0/P1 purposes.

The version-pinned metadata semantic contract contains fixed approved projections, not administrator-supplied arbitrary SQL. `metadata/observed-format.json` stores only normalized schema/cohort facts, counts and sorted cryptographic digests for:

- latest committed global/profile/shared user-record classes;
- occurrence/cache classes and document/artifact linkage;
- routes/account/workspace/session associations;
- obligations, attempts, ACK/receipt states and original timestamps;
- delivered, uncertain and turn-owned UNKNOWN separately;
- pending resume and no-replay oracle classes.

The projections are represented in `cohorts[].format_projection.catalog_classes` and the metadata descriptor's route/delivery/recovery/UNKNOWN maps, using metadata R1 canonical safe-digest rules. It does not store raw user rows, free-text content, live absolute paths or credentials.

### 7.3 Verify means retrievability

`verify` hashes the external files, opens the actual tar and reads every member. It checks exact member closure, bytes, metadata policy, all JSON descriptor copies and seal. A seal-only hash match without reading payload is not `VERIFIED`.

## 8. Exact admin CLI and outcomes

Future installed command name: `friday-recovery`. It runs as the owning product user, prints one versioned JSON result and uses nonzero exit for any refusal/failure. Secret values and raw rows are never printed.

### 8.1 `backup`

```text
friday-recovery backup \
  --layout <product-layout.json> \
  --cut <stopped-cut.json> \
  --semantic-contract <release-specific-semantic-contract.json> \
  --output <new-bundle-directory> \
  [--parent-p0 <sealed-P0-bundle>]
```

- P0 requires no parent and cut attestation `pre_exposure=true`.
- P1 requires a sealed parent P0, a later stopped cut and all post-P0/UNKNOWN records.
- Output must not exist; no overwrite or in-place append.

Success:

```text
outcome=BACKUP_SEALED
backup_id, manifest_sha256, archive_sha256, observed_format_sha256
point, source_cut_id, parent_p0, entries, payload_bytes
start_calls=0, external_effects=0
```

Failure outcomes:

```text
SOURCE_NOT_STOPPED
SOURCE_CUT_DRIFT
SOURCE_LAYOUT_MISMATCH
INVENTORY_INCOMPLETE
REQUIRED_ABSENCE_VIOLATED
UNSUPPORTED_METADATA
PROTECTED_CUSTODY_REQUIRED
SEMANTIC_CONTRACT_UNAVAILABLE
SEMANTIC_ORACLE_FAILED
SIZE_LIMIT_EXCEEDED
INSUFFICIENT_SPACE
OUTPUT_EXISTS
BACKUP_UNSEALED
```

A write/readback failure leaves a clearly unsealed owned partial directory for diagnosis. It is never renamed into a valid P0/P1.

### 8.2 `verify`

```text
friday-recovery verify \
  --bundle <sealed-bundle> \
  --output <new-verification-result.json>
```

Success: `VERIFIED_RETRIEVABLE`, with backup ID, all hashes, entry/byte counts and source-cut attribution.

Failures: `BUNDLE_NOT_SEALED`, `MANIFEST_INVALID`, `ARCHIVE_INTEGRITY_FAILED`, `ARCHIVE_MEMBER_MISSING`, `ARCHIVE_MEMBER_EXTRA`, `ARCHIVE_METADATA_MISMATCH`, `RETRIEVABILITY_FAILED`, `INPUT_UNAVAILABLE`.

Verify is read-only on the bundle and never opens its SQLite members.

### 8.3 `restore`

```text
friday-recovery restore \
  --bundle <sealed-and-verified-bundle> \
  --target <explicit-empty-target> \
  --target-admission <non-exposed-target-admission.json> \
  --restore-record <new-external-restore-record.json> \
  [--preserve-p1 <sealed-P1-bundle>]
```

Target requirements:

- existing empty local filesystem directory, owned by the current product user, mode `0700`, with an owned existing parent;
- exact path and initial root identity bound in target admission;
- no unit/socket exposure, writers, mount sharing or symlink components;
- no live installer current/locks/journal and no pre-existing P0/P1 data;
- enough free space and no bundle/output path inside the target.

Restore writes an `INCOMPLETE` marker before payload effects. It verifies the bundle again, materializes data/history/releases, asks the installer library to project exact selected code and create fresh local state, then independently re-enumerates the complete target before publishing final provenance.

Success:

```text
outcome=RESTORED_STOPPED_PENDING_SEMANTIC_READBACK
restore_id, backup_id, source_cut_id
restored_raw_inventory_sha256
new_local_install_id, new_local_operation_id
new_current_sha256, new_local_CAS_sha256
historical_CAS_sha256
start_eligible=false, start_calls=0, external_effects=0
```

Failures before target payload effect:

```text
TARGET_NOT_EMPTY
TARGET_ADMISSION_INVALID
TARGET_EXPOSED_OR_SHARED
TARGET_PATH_UNSUPPORTED
BUNDLE_NOT_VERIFIED
P0_OVER_P1_REFUSED
PROTECTED_CUSTODY_REQUIRED
INSUFFICIENT_SPACE
RESTORE_RECORD_EXISTS
```

Failures after a target effect:

```text
RESTORE_FAILED_INCOMPLETE
RESTORE_INVENTORY_MISMATCH
RESTORE_PROVENANCE_UNSEALED
LOCAL_GENESIS_FAILED
```

After any post-effect failure, the target remains stopped/unsealed and cannot be reused or overlaid. A future attempt needs a newly admitted empty target. There is no automatic cleanup of ambiguous custody.

### 8.4 `readback`

```text
friday-recovery readback \
  --bundle <sealed-bundle> \
  --target <restored-stopped-target> \
  --restore-record <sealed-restore-record.json> \
  --evidence-output <new-readback-result-directory>
```

Readback requires target admission to remain valid and first repeats whole-inventory raw comparison, including byte-exact `gateway_state.json`. Only then does it make detached DB copies and execute the pinned semantic contract.

Success:

```text
outcome=READBACK_PASS_STOPPED_NO_START_AUTHORITY
restore_id, backup_id, raw_inventory_sha256, semantic_result_sha256
gateway_state_byte_exact=true
unknown_classes_preserved=true
new_delivery_attempts=0, new_ACKs=0, new_resume_dispatches=0
start_eligible=false
```

Failures: `RESTORE_PROVENANCE_MISMATCH`, `RAW_INVENTORY_MISMATCH`, `GATEWAY_STATE_MISMATCH`, `SQLITE_SIDECAR_MISMATCH`, `SEMANTIC_MISMATCH`, `UNKNOWN_OR_EFFECT_CLASS_CHANGED`, `PROTECTED_CUSTODY_HOLD`, `READBACK_UNAVAILABLE`, `TARGET_NOT_STOPPED`.

Readback never imports product runtime code and never performs delivery, ACK, resume, migration or startup. Successful readback does not modify the immutable restore record to imply START permission; a future lifecycle admission consumes both records separately.

## 9. Restored-state provenance schema

Internal target record:

```text
<TARGET>/metadata/restore-provenance.json
```

Schema `friday.product-restored-state.v1` contains:

```text
restore_id, created_at, tool_version
backup_id, manifest_sha256, archive_sha256, observed_format_sha256
source_cut_id, source_cut_sha256
source_release_identity, logical_data_declaration_sha256
historical_live: {current_sha256, journal_tree_sha256, CAS_sha256}
target_layout_sha256, target_root
raw_inventory_sha256, protected_dependencies[]
new_local: {install_id, genesis_operation_id,
            current_sha256, physical_CAS_sha256}
outcome=RESTORED_STOPPED_PENDING_SEMANTIC_READBACK
start_eligible=false
```

The record references historical values by digest; it does not alter them. Target device/inode/ctime are expected to be new. Fresh physical CAS/locks now protect future local live transactions, while restore admission is based on bundle integrity, source-cut attribution, raw inventory and this provenance record.

If final provenance cannot be durably published and fsynced, the restore is not sealed and is not eligible for readback credit.

## 10. Installer and IC2 contract

### 10.1 Required installer interface

The installer candidate must expose a small library/CLI boundary equivalent to:

```text
export_recovery_layout(installed_root) -> product-layout.json
verify_release_identity(release_pin, runtime_contract) -> verified release content
materialize_restored_genesis(restore_context) -> fresh current/CAS/locks/genesis receipt
export_live_CAS(installed_root) -> current local observation
```

`materialize_restored_genesis` is not general activation and never starts a unit. It requires the sealed restore context, exact empty live-state namespace and raw restored release/data inventory. Its current record has `origin_restore_id`; it does not copy old current bytes or old role identities.

Future normal update/activate operations continue to use exclusive physical locks, current CAS comparison, durable per-role journal/seals and retained previous. Recovery does not weaken those live checks.

### 10.2 Full restore

Minimum supported v1 full restore selects:

- the archived current release content identity;
- the same authoritative logical cohort/generation;
- the same semantic contract and approved protected dependencies.

No migration or generation rewrite occurs. Readback must pass before any separate future START is considered.

### 10.3 Forward recovery

Forward recovery uses P1 byte/effect custody and a separately admitted release whose metadata explicitly accepts the actual P1 cohort. It creates a new installer operation against the restored genesis CAS and preserves the original P1 bundle. A successful OR7 manifest check or equal schema/FTS version is insufficient.

### 10.4 Post-write downgrade prohibition

For the Core315→Source424 transition, any possible Source424 writable open/START permanently excludes code-only Core315 rollback for that data in this case. The candidate encodes a policy input from the admitted cut:

```text
post_source424_write_downgrade=FORBIDDEN
```

Recovery cannot override it with a release manifest compatibility list.

## 11. P0/P1, no-replay and custody gates

### P0 before exposure

- Capture after actual stopped/writer exclusion and before selector/current/physical exposure, first START or any writable open.
- Seal and independently verify retrievability before target exposure.
- Missing or unsealed P0 means `NO_P0_NO_EXPOSURE`.

### P1 after possible writes/UNKNOWN

- Re-establish stopped/writer exclusion and capture a new complete cut with parent P0 pin.
- Include every post-P0 write, receipt sequence, ACK/attempt/artifact and unresolved UNKNOWN.
- P0 remains sealed and retrievable; P1 has its own backup ID and semantic oracle.

### Full restore and no P0-over-P1

Restore is empty-target only. If P1 or any possible later effect exists, a P0 restore additionally requires `--preserve-p1` and separate effect reconciliation. Even then, success is a stopped P0 copy for inspection/recovery planning, not permission to discard P1 or start old code.

No operation in this candidate:

- overlays P0 onto P1;
- deletes later writes or clears UNKNOWN;
- retries ambiguous STOP/START;
- emits delivery, ACK or resume;
- automatically activates or starts restored state.

### Cleanup and custody refusal

There is no recovery `cleanup` verb in v1. Successful readback removes only owned SQLite scratch after hashes/results are durable. Failed backup/restore/readback preserves the owned partial/custody path for review. P0/P1 have no automatic garbage collection. Manual removal requires proof that the objects are tool-owned, no unresolved HOLD/UNKNOWN depends on them and the applicable custody admission permits deletion.

## 12. Simple ordinary-admin runbook

All steps below are future documentation after implementation and their own admissions; none is executed now.

### 12.1 Create P0

1. As the product user, obtain a separately admitted stopped cut and `stopped-cut.json` from the ordinary lifecycle procedure.
2. Obtain `product-layout.json` and the release-specific semantic contract from installed product metadata.
3. Run:

```bash
friday-recovery backup --layout product-layout.json \
  --cut stopped-cut.json --semantic-contract semantic-contract.json \
  --output /protected/friday-backups/P0
friday-recovery verify --bundle /protected/friday-backups/P0 \
  --output P0.verify.json
```

4. Copy the sealed bundle to separate protected storage and run `verify` there. Preserve the result and exact bundle SHA.

### 12.2 Create P1 when necessary

After possible writes or UNKNOWN, obtain a new stopped cut and run the same commands with a new output and:

```text
--parent-p0 /protected/friday-backups/P0
```

Never reuse the P0 directory.

### 12.3 Recover after FS loss

1. Prepare a local empty target with no product unit/socket exposure and obtain its separate target-admission record.
2. Verify the bundle on the actual recovery media.
3. Run `restore` with explicit target and new external restore-record path.
4. Have an independent operator run `readback` against the sealed bundle, target and restore record.
5. Preserve the P0/P1 bundles, restore record and readback report. Leave the target stopped. A later START or update is a new administrative admission, not the next implicit command.

No LLM, neural team member, network service or external recovery controller is part of this runbook.

## 13. Portability and support matrix

| Area | Supported v1 candidate | Refused / not claimed |
| --- | --- | --- |
| OS/filesystem | Linux with tested local ext4 semantics, descriptor/no-follow/no-atime reads, file and directory fsync | NFS/FUSE/network FS, Windows/macOS/BSD/WSL, arbitrary filesystem portability |
| Execution identity | Owning product user; same numeric UID/GID for source private state; no root requirement | Foreign ownership, privileged arbitrary UID/GID restore |
| Object types | Regular files and directories with layout-approved modes, single-link regular files, exact empty dirs | Symlinks/hardlinks, devices/FIFO/sockets, ACL/xattrs and foreign link topology |
| Platform/runtime | Exact release runtime/dependency contract; raw tools use pinned supported Python and stock utilities | Cross-architecture native execution, silent system-Python/SQLite substitution |
| SQLite | Main/WAL/SHM absent/empty/populated raw preservation; pinned semantic contract on detached copies | Main-only PASS, checkpoint/regeneration, arbitrary admin SQL, automatic migration |
| Layout relocation | Byte-exact restore to explicit target; future START only if product path validation proves the declared home/redirected roots valid | Config rewriting, symlink/bind/path impersonation, silent redirected-root retargeting |
| Secrets/X02 | Credential-free synthetic case or external provider/protected-custody references; presence/digest in ordinary manifest | Plaintext secret bundle, X02 cloning into a foreign home/principal, automatic key regeneration |
| Integrity | SHA-256, full tar readback, protected custody and immutable sealed P0/P1 | Authenticity against a malicious host administrator without separately admitted signing/custody |
| Scale | Streaming within §6.4 caps and verified free space | Unbounded archives or proven VM capacity before execution |
| Runtime effects | None in backup/verify/restore/readback | START, socket exposure, delivery/ACK/resume, systemd mutation |

The raw backup/verify/restore implementation targets CPython 3.12+ stdlib on the supported Linux image. Semantic readback uses the exact approved stock SQLite binary/version from the product runtime contract; if it is unavailable, raw recovery can remain stopped but semantic PASS and future START eligibility are withheld.

No encryption or signing component is introduced for the minimal credential-free VM case. Real secret-bearing production backup needs a separate protected-custody decision before it can be called supported; this candidate does not silently classify plaintext secrets as ordinary tar payload.

## 14. Minimum reuse versus genuinely new code

### Reuse as small product primitives

From accepted OR7 algorithms, through import-safe functions in existing product modules and the installer-owned `scripts/friday_release.py`, never through imports from `.cache`:

- SHA-256 and canonical JSON encoding;
- normalized safe relative paths and complete role inventory comparison;
- no-follow descriptor-based observation and ownership/mode checks;
- exclusive file creation, durable file writes, rename and directory fsync;
- immutable release header/member verification and source/project lineage checks;
- live locks/CAS/journal/seal patterns for the installer's future transactions only.

Do not reuse as product behavior:

- `/home/jericho/.cache` workspace guard or fixed interpreter path;
- inert `UNIT`, synthetic generation 1 or A/B/C catalog;
- `physical/<role>` as the real installed layout;
- `FileActivator.initialize` or old fixture binding as restore admission;
- old current/CAS equality on a fresh target;
- OR7 file size limit as the product backup limit.

### New code that is genuinely necessary

1. Product topology/export and complete absence roster from the real installer.
2. Versioned backup manifest/bundle/seal and source-cut attribution.
3. Role mapping which separates historical live state from fresh active installer state.
4. Restore provenance and installer restore-origin genesis.
5. Protected-copy semantic oracle/readback using the metadata-owned fixed contract.
6. Four-verb administrative CLI and fail-closed empty-target handling.

These are direct implementations of the missing product function, not another abstraction layer.

## 15. Exact proposed candidate paths

Following the repository's flat `scripts/` and `tests/` conventions:

```text
scripts/friday_install.py               existing single installer dispatcher; installer-owned changes only
scripts/friday_release.py               installer-owned import-safe release/store/current/CAS/genesis boundary
scripts/friday_recovery.py              recovery-owned thin four-verb CLI
scripts/friday_recovery_format.py       recovery-owned inventory/manifest/tar/seal/raw restore/provenance
scripts/friday_recovery_readback.py     recovery-owned protected-copy fixed semantic readback

tests/test_friday_release.py             installer-owned release/genesis tests
tests/test_product_recovery_format.py
tests/test_product_recovery_file_only.py
tests/test_product_recovery_readback.py
tests/test_product_recovery_installer_contract.py
```

This follows installer R1 plus its addendum: one existing installer dispatcher and at most one import-safe `friday_release.py`, not a second installer or common-utility stack. Recovery calls only the import-safe release/layout/genesis interface; it does not add installer subcommands or duplicate release verification. Any later path change requires focused integration review before code.

Recovery modules must not import Gateway runtime, lifecycle/systemd controllers or OR7's cache-resident package. Subprocess use is limited to the pinned stock tar/coreutils/SQLite operations described above.

## 16. Focused offline implementation tests after acceptance

No test or synthetic restore is run now. After independent architecture acceptance, use only temporary synthetic files/DBs and `unittest`, with no systemd/Gateway/native/integrated execution.

### `test_product_recovery_format.py`

- Global + two profiles + shared inventory, workspace/cache/artifact and session/effect roles.
- Main/WAL/SHM absent, empty and populated classifications; required sidecars and absences.
- Complete root closure, empty dirs, path normalization and duplicate/extra member refusal.
- Manifest/seal/archive corruption and every-member retrievability.
- Exact size caps and unsupported type/owner/mode/link/xattr refusal.

### `test_product_recovery_file_only.py`

- Seal P0 and a distinct parent-linked P1; overwrite refusal.
- Restore each into a new empty temporary target and assert fresh inode/device observations are not compared to old CAS.
- Verify exact mutable bytes/metadata and historical current/journal/seals in the history namespace.
- Verify new restore ID/install ID/genesis operation, active current `previous=null` and fresh locks/CAS.
- Historical bytes remain unchanged; old previous remains retrievable but is not a live rollback edge.
- Non-empty/exposed/admission-mismatched target refusal before payload effect.
- Interrupted extraction/provenance publication leaves an unsealed target and no readback eligibility.
- P0-over-P1 and missing required P1 preservation refusal.

### `test_product_recovery_readback.py`

- Source and restored original DB bytes/timestamps remain unchanged while scratch-side SQLite may create SHM.
- Latest committed records, route/session/artifact links, ACK/attempt/delivered/uncertain/turn-owned UNKNOWN and pending resume match the fixed oracle.
- Missing/corrupt populated WAL or SHM required by the fixture produces a refusal; main-only loss is detected.
- No product import and no delivery/ACK/resume/obligation attempt occurs.
- These are candidate unit tests only and grant no WAL R2 or operational no-replay credit.

### `test_product_recovery_installer_contract.py`

- Exact release/runtime mismatch and missing release bytes refusal.
- Missing/unbound logical generation and incompatible full restore refusal.
- Separately declared forward-compatible case creates a new operation; no history rewrite.
- Possible Source424 write followed by Core315 downgrade always refuses in this transition.
- Fresh local CAS protects a subsequent live transaction and stale CAS still refuses.

## 17. Minimum dependencies

- Linux local filesystem and the owning ordinary product account.
- Pinned CPython with stdlib: `argparse`, `fcntl`, `hashlib`, `json`, `os`, `pathlib`, `shutil`, `stat`, `subprocess`, `tarfile`, `tempfile`, `uuid`.
- Stock GNU tar/coreutils for reviewed archive/copy operations where used; no network installer.
- Exact approved stock `sqlite3` for detached semantic readback.
- The import-safe installer/`friday_release.py` release-verification and genesis interface, plus the metadata-owned semantic contract.

No third-party Python package, database service, object storage client, backup daemon, LLM API or neural reviewer is a runtime dependency.

## 18. Independent reviewer questions

1. Does the history namespace plus fresh installer genesis with `previous=null` fully preserve retrievability without fabricating a live transaction or rollback edge?
2. Is `RESTORED_STOPPED_PENDING_SEMANTIC_READBACK` correctly non-startable until an independent readback and a separate lifecycle admission?
3. Does the fixed layout descriptor cover every real global/profile/shared/redirected root and every required absence without arbitrary include/exclude escape?
4. Are the semantic projections sufficient for latest committed data, occurrence/cache classes, artifacts, ACK/attempt/UNKNOWN and pending resume, including populated-WAL negatives?
5. Is presence/custody-only X02 handling acceptable for the minimal synthetic case, with an explicit external dependency/HOLD whenever protected state exists?
6. Are v1 metadata restrictions, fixed size caps and local-ext4 support proportionate, or does any accepted synthetic input violate them?
7. Is target admission from lifecycle sufficient proof of non-exposure without giving recovery systemd authority?
8. Does the installer/IC2 interface prevent fabricated generation, incompatible forward recovery and every post-Source424-write Core315 downgrade?
9. Are the proposed shared file paths aligned with the independently accepted installer and metadata architectures, with exactly one owner for each component?
10. Is deferring encryption/signing acceptable under the stated credential-free protected-custody threat model, with no production-secret support implied?

## 19. Acceptance boundary

Architecture acceptance should approve or reject this exact scope before code. After independent acceptance, only the owner-authorized limited offline implementation and focused synthetic file-only tests may proceed; this document grants no real capture/restore/install/START authority.

```text
verdict=ARCHITECTURE_PROPOSED_PENDING_INDEPENDENT_ACCEPTANCE
implementation_now=false
OR7_modified=false
historical_receipts_journals_CAS_modified=false
restore_provenance_replaces_old_CAS_equality=true
restore_auto_start=false
real_capture_restore_install_start_authority=false
live_effects=0
execution_authority=NONE
release_freeze=true
```
