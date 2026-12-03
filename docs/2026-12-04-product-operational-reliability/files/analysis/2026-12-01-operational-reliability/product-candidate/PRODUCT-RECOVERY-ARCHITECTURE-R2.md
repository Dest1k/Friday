# Product candidate — recovery architecture R2

**Status:** `CORRECTED_STANDALONE_PENDING_FOCUSED_NON_AUTHOR_REVIEW`  
**Supersedes:** `PRODUCT-RECOVERY-ARCHITECTURE-R1.md` only for future implementation. R1 remains byte-preserved history.  
**R1 SHA-256:** `8bb649361088da79daea8b08b2b259103c57670622729a9162317f80c3b92eb2`  
**Exact independent R1 review:** `PRODUCT-RECOVERY-ARCHITECTURE-REVIEW-R1.json`  
**Review SHA-256:** `a8a90da1cc54885b47b1eb9b619be0a76907ea2ffb3ca775c429421aee898c50`  
**Phase:** architecture correction only; no code, tests or execution.  
**`live_effects`:** `0`  
**`execution_authority`:** `NONE`  
**`release_freeze`:** `true`

## 1. Decision and correction scope

R2 retains the accepted product direction: one stopped-installation, product-specific local backup facility with exactly four operations:

```text
backup -> verify -> restore -> readback
```

Restore after complete source-filesystem loss preserves release content, logical data and immutable historical evidence, while creating fresh local physical objects and one canonical restored-state provenance record. It neither adopts old OR7 inode-bound history nor rewrites old current/receipts/journals/CAS.

R2 closes all three P1 and three P2 findings from the exact review. It is a complete replacement contract, not an addendum requiring the reader to merge R1 text.

### 1.1 Correction diff

| Exact review finding | R2 correction | Coordinates |
| --- | --- | --- |
| `P1_SOURCE_AND_GENESIS_CAS_NULL_EQUALITY_NOT_REFUSED` | Typed non-null source current/binding/live CAS/root/lock observations are required before backup and again before seal. Null/missing export is never equality. Genesis must return actual non-null install/current/locks/fresh CAS; only `previous=null` is valid. | §4, §5, §7, §10, §16 |
| `P1_EXTERNAL_AND_INTERNAL_RESTORE_PROVENANCE_ARE_NOT_BOUND` | One schema, one authoritative internal file and one publication owner. Optional export is byte-identical. Readback joins both copies and every target/genesis pin. Post-publication closure hashes avoid self-digest cycles. | §9, §10, §16 |
| `P1_LATER_EFFECTS_AND_P1_RECONCILIATION_ARE_NOT_FAIL_CLOSED` | Required typed effect admission with three dispositions, exact selected/later point pins and mandatory reconciliation before any target payload effect. Optional `--preserve-p1` is removed. | §8, §10–12, §16 |
| `P2_BACKUP_ID_IS_NOT_NORMATIVELY_A_UNIQUE_RECOVERY_POINT_ID` | Unique `recovery_point_id` and `backup_operation_id` are explicit UUIDs in the first payload manifest and are distinct from every content digest. `backup_id=payload_digest` is abolished. | §6, §8–10, §16 |
| `P2_TEST_CONVENTION_MISMATCH` | Existing pytest function style with `tmp_path`/`monkeypatch`; no `unittest`, new fixture framework or test execution before acceptance. | §15–16 |
| `P2_UNACCEPTED_DRAFTS_ARE_PRESENTED_AS_SETTLED_INTERFACES` | Installer R2 and metadata R2 accepted path/SHA/review pins are explicitly UNBOUND. Lifecycle R1 PASS is a pinned base only; new recovery-specific fields require joint acceptance. No silent schema inheritance. | §2, §5, §14–15 |

### 1.2 Strong scope retained without dilution

- Full same-cut inventory and explicit absences, including all DB sidecars, workspaces/caches/artifacts and effect/UNKNOWN roles.
- Versioned local tar/manifest/seal artifacts, bounded streaming, complete member retrievability and acyclic digest ordering.
- Explicit empty non-exposed restore target, fresh installer genesis and separate byte-exact history namespace.
- Independent whole-inventory and detached protected-copy semantic readback.
- P0 before exposure, separate P1 after possible writes/UNKNOWN, no P0-over-P1, no post-Source424-write Core315 rollback/START.
- Exactly four recovery verbs. Forward recovery is a separate installer operation, not a fifth verb.
- No universal backend/plugin framework, scheduler, cloud service, arbitrary include/exclude language, automatic cleanup, auto-start, replay, redelivery, ACK or resume.

## 2. Controlling inputs and conditional external interfaces

### 2.1 Stable accepted boundaries

- B6 identity recovery STOP, SHA-256 `90ea3ab3a4a36c8cafa3bb73bc6416e74bc6bf6ee54a90ea5fe519ff2000b651`: unchanged OR7 cannot adopt fresh-inode history. R2 does not reopen that source audit.
- IC2 generation/recovery contract, SHA-256 `247c81ee83d05637eddc6bc97d6094aa3f7e0a1f64d58204181b3eeb7539a066`: authoritative generation/compatibility, P0/P1, forward/full restore, UNKNOWN and no-replay semantics.
- Accepted integrated recovery scenario, SHA-256 `39aa2ac7d8cc1c8f807debb9419d0b6aa8e3984b457a97b69e06026e6bdb93b8`: complete inventory, protected SQLite copies, stopped readback and operational prohibitions.
- Exact R1 independent review pinned above: accepted strengths remain; its HOLD is cleared only by focused non-author acceptance of this R2 SHA.

### 2.2 Exact pin state; drafts are not accepted interfaces

| Dependency | Accepted subject pin now | Acceptance review pin now | R2 rule |
| --- | --- | --- | --- |
| Installer corrected architecture | `UNBOUND_ACCEPTED_INSTALLER_R2_PATH_AND_SHA256` | `UNBOUND_INSTALLER_ACCEPTANCE_REVIEW_SHA256` | Do not implement against installer R1/addendum or a draft R2. Re-pin the exact accepted R2 before genesis/raw-restore integration. |
| Metadata corrected architecture | `UNBOUND_ACCEPTED_METADATA_R2_PATH_AND_SHA256` | `UNBOUND_METADATA_ACCEPTANCE_REVIEW_SHA256` | Do not silently inherit metadata R1 observed-format/canonical rules. Re-pin accepted R2 before product bundle/semantic integration. |
| Lifecycle base architecture | `PRODUCT-LIFECYCLE-ARCHITECTURE-R1.md`, SHA-256 `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823` | `PRODUCT-LIFECYCLE-ARCHITECTURE-REVIEW-R1.json`, SHA-256 `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`, verdict `PASS_ARCHITECTURE` | Base STOPPED_FENCED/permit/non-exposure semantics are accepted. The non-null source export and selected-point/later-effect admission fields in R2 are downstream conditional obligations and require joint interface acceptance. Re-pin any accepted successor exactly. |

Before the corresponding implementation phase, an integration record must bind exact subject path+SHA, review SHA and every field consumed by recovery. `latest`, a branch name or an unreviewed working-tree file is not a pin. Any field/schema difference requires a focused recovery compatibility review; recovery must not duplicate installer release/current policy or metadata generation/canonicalization logic.

### 2.3 Conditional logical interfaces

These are recovery requirements, not claims that the capability already exists:

```text
Installer accepted R2:
  export_recovery_layout()
  verify_release_identity()
  export_source_live_observation()
  materialize_restored_genesis()
  export_local_genesis_observation()

Metadata accepted R2:
  validate_observed_format()
  evaluate_recovery()
  fixed approved semantic projections and canonical safe digest

Lifecycle accepted base/successor:
  stopped-cut source observation/writer exclusion
  non-exposed target admission with absent start permit
  authoritative selected-point/later-effect disposition
```

No recovery code may manufacture these facts or invoke systemd/product runtime to obtain them.

## 3. Complete backup inventory

One recovery point is one coherently stopped logical cut across every root. Several artifacts may represent that cut; unrelated dates/states may not be joined. The installer-exported fixed product layout enumerates every present and required-absent role. There are no broad excludes named `cache`, `tmp` or `generated`.

### 3.1 Stable topology and code/data separation

Bind:

- global home, every profile, shared storage and each declared redirected root;
- profile/session/store/workspace linkage, root membership and required empty directories;
- stable global/profile/shared mutable data separately from replaceable code projections;
- physical `home/hermes-agent`, `home/plugins`, adjacent native/source/project/provenance receipts and install stamps;
- versioned release store outside stable home, selected/previous pins and every journal-referenced release;
- real administrative current/locks/journal roots separately from Gateway-writable data.

Archive role IDs and normalized relative paths are portable. Source absolute paths and device/inode observations are attribution, not fresh-target equality requirements.

### 3.2 SQLite and all durable sidecars

For every global, profile and shared DB, separately record:

- main DB;
- `-wal` and `-shm` as `ABSENT`, `PRESENT_EMPTY` or `PRESENT_POPULATED`, with exact bytes/hash when present;
- rollback/super-journal and backend-required durable sidecars;
- maintenance, FTS, quarantine, ownership/lease and DB-specific support records;
- association to the exact global/profile/shared/session/route/delivery cohort.

No checkpoint, compaction, migration, repair or regeneration is performed to simplify backup. Session DBs do not substitute for route/delivery ledgers. Main-only integrity is insufficient.

### 3.3 User content

Include all global/profile/redirected:

- workspaces and received/generated/pending artifacts;
- document caches, indexes/metadata and reopen linkage;
- materialized objects referenced by sessions, routes, obligations or receipts;
- declared empty directories and required absences.

No document cache is disposable by naming convention.

### 3.4 Sessions, routes and effects

Preserve exact bytes and fixed semantic classes for:

- sessions, route scopes, ownership and workspace references;
- channel directories, pairing/rate-limit/pending records and active-session records;
- ingress dedup, receipt leases, delivery obligations, attempts and referenced payloads;
- ACK/acknowledgments, original timestamps and authority/clock records;
- delivered, uncertain and turn-owned UNKNOWN as separate classes;
- pending resume and STOP_UNCONFIRMED/UNKNOWN evidence.

Restore does not settle UNKNOWN or authorize resume.

### 3.5 Config, install and logical generation

Include effective non-secret config/private overrides/provider references, install identity, source/project/variant pins, installer receipts/stamps, bundled plugin/skills state, interpreter/dependency origins and authoritative generation/format/ledger declarations.

Recovery never invents a generation from SQLite schema 31, FTS 3, OR7 A/B/C, a receipt number or a fixture label. Secret-bearing config requires separately authorized protected custody; it is not ordinary plaintext tar payload.

### 3.6 Protected X02

The ordinary archive contains only presence/absence, owning home/profile, same-home/principal binding class and approved custody reference/digest. It contains no X02 key/quote material or raw protected value.

A present protected role creates an explicit external custody dependency. Until separately restored and verified, readback returns `PROTECTED_CUSTODY_HOLD` and cannot claim complete recovery. The minimal credential-free VM synthetic case needs no encryption/key manager.

### 3.7 Gateway/runtime records

Include exact stopped `gateway_state.json`, clean-shutdown/heartbeat/host/rendezvous records, durable locks/leases/receipt metadata, declared runtime sidecars and diagnostic cursors.

PID/boot/job/InvocationID/cgroup/socket records are historical evidence only. Live processes, listeners, endpoints, enablement, start permit and held locks are not restored runtime authority.

### 3.8 Release/update history and supported metadata

Preserve as immutable historical evidence:

- current/previous release pins and all selected/retained/journal-referenced release content;
- physical placement inventories and retained previous trees;
- original current, intents/events, commit seals, nullable historical CAS and fixture/root binding;
- update/writer lock files as bytes/metadata, never held locks;
- inhibition/mask records and exact applicable real unit/drop-ins/env definitions;
- operation/attempt IDs, clocks, authority epoch, source/target correspondence and review pins.

Present entries carry normalized path, type, bytes/hash, mode, numeric UID/GID, nlink and mtime. Source device/inode/ctime are observations only. Unsupported ACL/xattr/type/link topology is refused rather than normalized.

## 4. Four identities and non-null source-cut admission

### 4.1 Identity model

| Identity | Content | Fresh-target rule |
| --- | --- | --- |
| Release content identity | Release ID, manifest/member hashes, source/project/variant and runtime/dependency pins | Re-materialize exact content; fresh inode/device/path is valid. |
| Logical data/generation identity | Global/profile/shared cohorts, authoritative generation/format/ledger declarations, exact data/effect/content state | Preserve bytes and logical generation; no migration or generation assignment by recovery. |
| Source live physical transaction identity | Existing-install current/binding, local CAS, roots, lock objects, physical journals/seals | Required non-null to authenticate a normal source P0/P1 cut; afterwards archived as opaque historical evidence. |
| Restored-state provenance | Unique restore/point/operation IDs, bundle/target/effect pins and non-null fresh local genesis | New canonical record joins old content/logical identity to new local physical state without rewriting history. |

### 4.2 Required typed source observation

For a normal existing-installation P0/P1 backup, `stopped-cut.json` must contain a typed `source_live` object with all of the following present and non-null:

```text
source_install_id: non-empty installed-instance identity
current: {schema, sha256, bytes, release_identity, actual_current_record}
binding: {schema, sha256, actual_binding_record}
live_cas: {schema, canonical_value_sha256, actual_typed_CAS_object}
roots[]: {root_id, path, identity:[st_dev,st_ino,st_uid,st_gid], supported_metadata}
locks: {
  update: {path, identity:[st_dev,st_ino,st_uid,st_gid], custody_state},
  writer: {path, identity:[st_dev,st_ino,st_uid,st_gid], custody_state}
}
writer_exclusion: {status=PROVEN, evidence_sha256}
cut_id, recovery_point_id, point_kind, observed_at, authority_epoch
```

Arrays/objects must pass closed-schema validation. Empty maps/lists where roots or two locks are required, null nested identity values, malformed hashes and unavailable current/binding/CAS export are refusals, not values that can compare equal.

### 4.3 Two mandatory observations

Backup obtains a fresh typed observation from the conditional installer interface:

1. **Before any archive payload write:** require valid non-null current, binding, live CAS, every root and both lock identities; require exact equality to the admitted stopped cut and actual writer exclusion.
2. **Immediately before seal:** repeat the complete typed non-null observation and require equality to both the pre-backup observation and stopped cut.

Comparison is defined only after validation. In particular:

```text
null == null             -> SOURCE_CUT_DRIFT, never MATCH
missing current/export   -> SOURCE_CUT_DRIFT / SOURCE_CURRENT_UNAVAILABLE
one-sided null           -> SOURCE_CUT_DRIFT
missing root/lock        -> SOURCE_CUT_DRIFT / SOURCE_LOCK_CUSTODY_CHANGED
stale pre-seal value     -> SOURCE_CUT_DRIFT
```

The output remains unsealed and is not P0/P1.

### 4.4 Nullable historical evidence

A legacy/current-history artifact may contain `historical_live.CAS=null` or a missing historical value with an explicit source-admission reason. That value is opaque evidence only. It cannot authenticate a normal existing-installation P0/P1, substitute for the required `source_live` observation or make two absent fresh states equivalent. Fresh-install-without-existing-data belongs to the installer's separate FRESH_INSTALL contract, not to this backup admission path.

## 5. Fresh installer genesis and history namespace

### 5.1 Separation of historical and active state

```text
<TARGET>/.friday-recovery/history/<recovery_point_id>/...
    original current/CAS/journal/seals/locks/unit observations, byte-exact

<TARGET>/<accepted-installer-live-layout>/...
    new current, new active lock objects, new physical role roots,
    new genesis journal and newly calculated local CAS
```

Old current/journal/seals never occupy active installer endpoints. Old lock files are not extracted into active lock paths. Previous release content and retained trees remain retrievable in store/history.

### 5.2 Non-null genesis success contract

`materialize_restored_genesis` is a conditional installer-R2 interface. It receives the sealed restore context, verified exact selected release, empty live-state namespace, target inventory and target admission. On success it must return:

```text
status=GENESIS_COMMITTED
new_install_id: non-null UUID/typed install identity
genesis_operation_id: non-null unique operation identity
genesis_current: {
  non-null current object and durable file,
  current_sha256, bytes, schema,
  origin_restore_id=<restore_id>,
  previous=null
}
active_locks: {
  update: {actual path, non-null identity, descriptor_verified=true},
  writer: {actual path, non-null identity, descriptor_verified=true}
}
fresh_local_cas: {
  non-null typed object, canonical_value_sha256,
  current_sha256, binding_sha256, role_identities,
  active_lock_identities, target_root_identity,
  restored_payload_inventory_sha256
}
genesis_journal/seal pins: non-null and durably sealed
```

Recovery independently opens and verifies actual current bytes, active lock object identities and a fresh `export_local_genesis_observation`; a returned digest of absent/null state is invalid. Every non-null field above is required. `previous=null` is the only valid nullable current relation. `historical_previous` remains provenance/history evidence and is not a live rollback edge.

The fresh CAS binds the new current/binding, active lock identities, target root and restored payload inventory. It is used to reject stale later local live transactions.

### 5.3 No old/new CAS comparison as restore proof

Restore correctness does **not** require `fresh_local_cas == historical_CAS` and does **not** require inequality. Coincidental equality or inequality has no provenance meaning. Restore proof comes from exact bundle/member retrievability, target raw inventory, canonical provenance joins, non-null actual genesis and independent semantic readback.

A subsequent installer operation must present the current fresh local CAS; stale/missing/null CAS refuses under the installer's normal live-transaction rules.

## 6. Acyclic bundle and unique recovery-point identity

### 6.1 Bundle layout

```text
<bundle>/
  payload-manifest.json
  metadata/observed-format.json
  metadata/runtime-install-receipt.json
  manifest.json
  archive.tar
  seal.json
```

`archive.tar` is uncompressed PAX tar and contains exact copies of the JSON files plus:

```text
payload/<role_id>/<normalized-relative-path>
```

There is no compression/encryption/deduplication requirement and no new metadata or provenance record family. Archive bytes need not be deterministic across backup attempts; exact archive SHA binds the delivered artifact.

### 6.2 Unique point and operation identities

Before creating the payload manifest, the admitted stopped cut supplies a unique `recovery_point_id`; backup generates a unique `backup_operation_id` for this capture attempt.

```text
recovery_point_id = rp-<uuid>
backup_operation_id = backup-<uuid>
source_cut_id = lifecycle cut identity, distinct from both
payload_manifest_sha256 = content digest only
```

The payload manifest begins with:

```text
schema=friday.product-backup-payload.v2
format_version=2
recovery_point_id, backup_operation_id
source_cut_id, point_kind=P0|P1
parent_p0=null | {
  recovery_point_id, payload_manifest_sha256, manifest_sha256
}
layout_sha256, roots[], entries[], absences[], source_observations, limits
```

Therefore identical payload bytes observed at different cuts still have different recovery-point identities. A retry of an unsealed capture on the same admitted cut may retain its `recovery_point_id` but requires a new `backup_operation_id`; only one accepted primary seal may represent that point. Byte-identical storage copies are exports of the same bundle, not new recovery points.

All parent, seal, effect-admission, restore-provenance and readback references use at least:

```text
{recovery_point_id, payload_manifest_sha256, manifest_sha256}
```

`backup_id` is not a recovery-owned alias. If accepted metadata R2 retains a field named `backup_id`, joint review must require its value to equal `recovery_point_id`; a payload digest is forbidden as point identity.

### 6.3 Acyclic derivation

```text
1. payload-manifest.json, including unique point/operation/cut/parent IDs
   -> payload_manifest_sha256
2. metadata/observed-format.json
   -> references recovery_point_id, backup_operation_id and payload_manifest_sha256
   -> observed_format_sha256
3. final manifest.json
   -> references payload, observed-format and runtime-install-receipt hashes
   -> manifest_sha256
4. archive.tar containing payload and JSON files
   -> archive_sha256
5. external seal.json
   -> references all identities/hashes and archive_sha256
```

Final manifest fields:

```text
schema=friday.product-backup-bundle.v2
recovery_point_id, backup_operation_id
payload_manifest_sha256, observed_format_sha256,
runtime_install_receipt_sha256, semantic_contract_sha256
source_cut: {cut_id, cut_sha256, point_kind, stopped_at,
             source_live_observation_sha256, writer_exclusion_sha256}
parent_p0
release_selection: {current, previous, journal_referenced[]}
logical_data: {cohort_descriptor_sha256, generation_declaration_sha256}
protected_roles[], historical_live
```

The observed descriptor references payload identity, never final manifest/archive identity. The final manifest references the observed descriptor, never the reverse. The seal remains outside the archive because it contains `archive_sha256`. There are no self-hashes or duplicate point/provenance records.

### 6.4 Entry classes and closure

`comparison_class` is:

- `RELEASE_CONTENT`: exact bytes/mode/inventory; fresh physical timestamps/inodes allowed;
- `MUTABLE_STATE`: exact bytes and supported mode/UID/GID/nlink/mtime/topology;
- `HISTORICAL_RECORD`: exact bytes/supported metadata in history only;
- `PROTECTED_DESCRIPTOR`: custody/presence only.

Every declared path is exactly present or absent. `ABSENT`, `PRESENT_EMPTY` and `PRESENT_POPULATED` differ. Every archive member maps to one payload entry; duplicate/extra/missing members refuse. Source roots are completely enumerated. Target closure includes declared new genesis/history/provenance entries and rejects unexplained extras.

### 6.5 Fixed limits and retrievability

Streaming uses chunks no larger than 1 MiB. Fixed v2 safety caps remain:

| Limit | Value |
| --- | --- |
| JSON manifests/descriptors combined | 64 MiB |
| Present entries plus absences | 250,000 |
| Single regular file | 4 GiB |
| Total present payload | 64 GiB |
| UTF-8 normalized relative path | 4,096 bytes |

No absolute/`.`/`..`/empty component, NUL, symlink component or duplicate normalized path is accepted. `statvfs` preflight requires payload/archive overhead and declared reserve; readback requires detached DB-copy space plus 1 GiB. These are design limits, not measured VM capacity.

`verify` reads every actual tar member and checks bytes, metadata policy, absence/closure data, JSON copies, point/operation joins and seal. Hashing only `seal.json` is not retrievability.

## 7. Backup integrity and protected semantic observation

### 7.1 Source coherence

Under lifecycle writer exclusion, backup:

1. validates accepted layout/cut and the §4 typed non-null source observation;
2. acquires existing installer update/writer locks without creating missing source locks;
3. inventories and streams every role with no-follow/no-atime semantics;
4. writes the payload manifest with unique point/operation identity;
5. creates the accepted metadata observed descriptor from protected copies;
6. repeats the full typed non-null source current/binding/CAS/root/lock observation before final manifest/archive/seal publication.

Any change, missing export or null produces `SOURCE_CUT_DRIFT` or a more specific refusal and leaves no valid seal. Before/after hashing does not replace continuous writer exclusion.

### 7.2 Protected SQLite copies

Neither source nor restored original DB files are opened by SQLite. Use the accepted protected-copy method:

- exact regular/non-symlink source, no-atime/no-follow exclusive copy;
- separate fresh `0700` scratch hierarchy;
- approved `sqlite3 -batch -bail -safe -readonly -nofollow` on detached copies only;
- no `immutable=1`; copy-side SHM effects remain in scratch;
- source bytes/identity/mode/size/atime/mtime/ctime compared before/after.

Raw payload is copied first; a separate semantic copy is queried before final archive/seal publication. Missing required observed-format data leaves the bundle unsealed for P0/P1.

### 7.3 Fixed semantic projections

The accepted metadata contract, not arbitrary administrator SQL, defines normalized schema/cohort facts, counts and sorted safe digests for:

- latest committed global/profile/shared user-record classes;
- occurrence/cache classes and document/artifact linkage;
- routes/account/workspace/session associations;
- obligations, attempts, ACK/receipt states and original timestamps;
- delivered, uncertain and turn-owned UNKNOWN separately;
- pending resume and no-replay classes.

No raw rows, document/free-text content, credentials, live absolute paths or secret values enter the descriptor. Populated WAL is preserved as a fact without WAL-R2 credit.

## 8. Mandatory selected-point and later-effect admission

### 8.1 Target admission remains mandatory

`target-admission.json` binds:

```text
target_admission_id, restore_id
exact target path and initial empty root identity
owning UID/GID/mode=0700 and local filesystem
non_exposed=true, start_permit_absent=true, writers_absent=true
selected recovery_point_id + payload_manifest_sha256 + manifest_sha256
accepted layout/genesis interface pins
```

The restore ID is preallocated in this admission so a copied record cannot substitute another restore ID. Target root device/inode must remain the admitted object even though its children change.

### 8.2 New required input: effect admission

Restore always requires:

```text
--effect-admission <restore-effect-admission.json>
```

Schema `friday.product-restore-effect-admission.v1`:

```text
effect_admission_id, restore_id, target_admission_sha256
selected_point: {recovery_point_id, payload_manifest_sha256, manifest_sha256}
disposition = PROVEN_NO_LATER_EFFECTS | SEALED_P1_PRESENT | UNKNOWN_HOLD
disposition_proof: {
  proof_sha256,
  proof: {actual authoritative typed disposition descriptor}
}
source_later_relationship: {
  same_installation_lineage, cut_order, source_point, later_point,
  parent_p0_relation
}
sealed_p1=null | {
  bundle_path,
  recovery_point_id, payload_manifest_sha256, manifest_sha256,
  archive_sha256, observed_format_sha256, seal_sha256,
  full_verification_receipt_sha256
}
effect_reconciliation: {
  record_sha256,
  record: {
    schema=friday.product-effect-reconciliation.v1,
    status, selected_point, later_point,
    review_or_admission_sha256,
    obligations, attempts_ACK_receipts, UNKNOWN_classes,
    pending_resume, no_replay, source_later_relationship,
    protected_dependencies
  }
}
```

`proof_sha256` is calculated over the nested actual proof object; `record_sha256` is calculated over the nested actual reconciliation record. Neither object contains its wrapper's hash, so there is no self-digest cycle. Restore validates both actual objects and hashes rather than trusting unresolved references.

There is no optional `--preserve-p1` argument and no omitted-field default meaning “no later effects”.

### 8.3 Three fail-closed dispositions

| Disposition | Required proof before target payload effect | Restore decision |
| --- | --- | --- |
| `PROVEN_NO_LATER_EFFECTS` | Authoritative proof tied to selected cut/installation that no later exposure/write/effect/UNKNOWN exists, plus an explicit reconciliation record with `status=NO_LATER_EFFECTS_VERIFIED` and all effect classes evaluated | Permitted for the selected stopped point; no assumed empty proof. |
| `SEALED_P1_PRESENT` | Exact sealed P1/later point, full internal verification equivalent to `verify`, valid P1 parent/lineage/cut order, and `status=RECONCILED_FOR_SELECTED_POINT` reconciliation covering every later effect | Permitted stopped restore. If selected P0 predates P1, mark `INSPECTION_ONLY`; P1 is never deleted or overwritten. |
| `UNKNOWN_HOLD` | No adequate proof, missing/unsealed/unrelated P1, unresolved later-effect classification or missing/invalid reconciliation | `LATER_EFFECTS_UNKNOWN` or specific refusal before target payload effect; target remains empty. |

When later effects or unresolved UNKNOWN exist, sealed P1 is mandatory. Omission is not `PROVEN_NO_LATER_EFFECTS`.

### 8.4 Mandatory effect reconciliation

Both permitted dispositions require an explicit immutable reconciliation record. It must account for:

- source point, later point/P1 and same-installation/parent/cut relationship;
- all delivery obligations and referenced payloads;
- attempts, ACK/receipt sequencing and original timestamps;
- delivered, uncertain and turn-owned UNKNOWN without clearing or merging classes;
- pending resume and no-replay/no-redelivery/no-new-ACK/no-new-obligation conclusions;
- protected custody dependencies and unresolved limitations;
- the exact admitted reason the selected point may be materialized without discarding later facts.

Reconciliation is an admission/evaluation input, not permission to perform an external effect. Restore never performs reconciliation by deleting writes or dispatching work.

There is no sealed `RESTORED_STOPPED_PENDING_RECONCILIATION` success. Reconciliation must be complete before the first target payload effect. Otherwise restore refuses and the empty target can await a corrected admission.

## 9. One canonical restored-state provenance record

### 9.1 Authority and publication owner

The only restored-state provenance schema is:

```text
friday.product-restored-state.v1
```

The authoritative object is exactly:

```text
<TARGET>/metadata/restore-provenance.json
```

The **recovery restore orchestrator** is its only durable publication owner. Installer genesis returns its own current/CAS/lock receipt but does not publish a second restore-provenance object. Readback and export code never mutate or independently seal provenance.

The record is canonical UTF-8 JSON with closed schema, exclusive creation/atomic durable publication and directory fsync. It does not contain its own SHA.

### 9.2 Record content

```text
schema, restore_id, created_at, tool_version
recovery_point_id, backup_operation_id
payload_manifest_sha256, manifest_sha256, archive_sha256,
observed_format_sha256
source_cut_id, source_cut_sha256, logical_data_declaration_sha256
source_release_identity
historical_live: {current_sha256, journal_tree_sha256, nullable_CAS_evidence}
target: {
  target_admission_id, target_admission_sha256,
  path, admitted_root_identity, target_layout_sha256
}
effect: {
  effect_admission_sha256, disposition,
  source_later_relationship_sha256,
  sealed_p1_pins_or_null,
  effect_reconciliation_sha256
}
restored_payload_inventory_sha256
restore_mode=STOPPED_FULL | INSPECTION_ONLY
protected_dependencies[]
new_local: {
  new_install_id, genesis_operation_id,
  genesis_current_sha256, genesis_current_bytes,
  genesis_journal_sha256, genesis_seal_sha256,
  active_lock_identities,
  fresh_local_CAS_canonical_value_sha256,
  fresh_local_CAS_object_sha256,
  target_inventory_sha256
}
optional_external_export: null | {
  path, role=PROVENANCE_EXPORT, byte_identical_required=true
}
outcome=RESTORED_STOPPED_PENDING_SEMANTIC_READBACK
start_eligible=false
```

Every `new_local` field is required and non-null except no field named `previous` is permitted to substitute for current. The actual genesis current separately has `previous=null` as defined in §5.

### 9.3 Optional external export

`restore` accepts an optional `--export-restore-record PATH`. After the internal record is durably published, the same recovery owner reads its exact bytes and writes the requested export as a byte-identical copy with fsync. The export:

- has the same schema and bytes, not a second envelope or independent seal;
- is outside the restored target and bundle;
- declares its path in the internal record before either is published;
- never changes `restore_id`, target, point or new_local values.

If a requested export fails, return `RESTORE_PROVENANCE_EXPORT_FAILED`, preserve the valid authoritative internal record and leave `start_eligible=false`. Readback may proceed from the internal record; no export-only/fifth operation is introduced.

### 9.4 Whole-inventory closure without self-digest

Define two digests:

1. `restored_payload_inventory_sha256` is computed before provenance publication over all restored payload/history/genesis objects, with exactly one declared pending slot for `metadata/restore-provenance.json`. Genesis CAS binds this value.
2. After publication, readback computes `restore_record_sha256=SHA256(internal bytes)` and a separate `closed_target_inventory_sha256` over:

```text
restored_payload_inventory_sha256
internal provenance {path, bytes, restore_record_sha256}
declared generated parent directories
external export role, if supplied {path, bytes, computed_external_sha256}
```

The closure digest belongs in the readback result, not inside the provenance record. The internal record is therefore included in whole-inventory closure without hashing itself into its own bytes. An external export is a separately declared evidence role and cannot appear as an unexplained target extra.

### 9.5 Mandatory joins before READBACK_PASS

Before any SQLite semantic query, readback must:

1. read and validate the authoritative internal record and recompute its SHA;
2. if `--restore-record` is supplied, read external bytes and require exact byte equality and equal hashes with internal; otherwise record `external_export=NOT_SUPPLIED`;
3. require record restore ID/target/point to equal the CLI bundle, target admission and effect admission;
4. join recovery point, backup operation, payload/final manifest, archive and observed-format pins to the verified bundle;
5. recompute target root identity and `restored_payload_inventory_sha256`, then verify the closed target/export roles;
6. join effect disposition, P1/later relationship and reconciliation pins to the exact admitted records;
7. obtain actual installer genesis observation and verify new install ID, genesis operation/current bytes/hash, journal/seal, active lock identities and fresh typed non-null local CAS against every `new_local` pin;
8. require the genesis current `origin_restore_id` to equal record restore ID and `previous=null`;
9. leave `start_eligible=false` regardless of success.

Missing/divergent internal/external records, wrong target/restore/point, wrong genesis current/CAS/locks/install ID or inventory mismatch produce `RESTORE_PROVENANCE_MISMATCH` (or the more specific raw refusal) and no `READBACK_PASS`.

## 10. Exactly four administrative operations

The future command is `friday-recovery`, run as the product owner. It emits one versioned JSON result and nonzero exit on refusal/failure. No raw rows or secrets are printed.

### 10.1 `backup`

```text
friday-recovery backup \
  --layout <product-layout.json> \
  --cut <stopped-cut-with-typed-source-live.json> \
  --semantic-contract <accepted-release-specific-contract.json> \
  --output <new-bundle-directory> \
  [--parent-p0 <sealed-P0-bundle>]
```

P0 requires cut `pre_exposure=true` and no parent. P1 requires a sealed parent P0, unique later recovery-point ID and all post-P0/UNKNOWN state.

Success:

```text
outcome=BACKUP_SEALED
recovery_point_id, backup_operation_id
payload_manifest_sha256, manifest_sha256, archive_sha256,
observed_format_sha256
point_kind, source_cut_id, parent_p0, entries, payload_bytes
start_calls=0, external_effects=0
```

Failures include:

```text
SOURCE_NOT_STOPPED
SOURCE_CURRENT_UNAVAILABLE
SOURCE_BINDING_UNAVAILABLE
SOURCE_CAS_UNAVAILABLE
SOURCE_LOCK_CUSTODY_CHANGED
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
RECOVERY_POINT_ID_CONFLICT
BACKUP_UNSEALED
```

An unsealed partial output is never P0/P1 and is never overwritten by retry.

### 10.2 `verify`

```text
friday-recovery verify \
  --bundle <sealed-bundle> \
  --output <new-verification-result.json>
```

Success `VERIFIED_RETRIEVABLE` includes recovery-point/operation IDs, all hashes and full member counts. Failures include `BUNDLE_NOT_SEALED`, `RECOVERY_POINT_IDENTITY_MISMATCH`, `MANIFEST_INVALID`, `ARCHIVE_INTEGRITY_FAILED`, `ARCHIVE_MEMBER_MISSING`, `ARCHIVE_MEMBER_EXTRA`, `ARCHIVE_METADATA_MISMATCH`, `RETRIEVABILITY_FAILED`, `INPUT_UNAVAILABLE`.

Verify never opens SQLite payload.

### 10.3 `restore`

```text
friday-recovery restore \
  --bundle <sealed-and-verified-bundle> \
  --target <explicit-empty-target> \
  --target-admission <target-admission.json> \
  --effect-admission <restore-effect-admission.json> \
  [--export-restore-record <new-byte-identical-export.json>]
```

Before payload effect, restore validates both admissions, selected point, effect reconciliation and required P1 with full retrievability. The target must be an existing empty owned `0700` directory on the admitted local FS, with no unit/socket/permit/writer, symlink components, live installer state or output/bundle inside it.

After an `INCOMPLETE` marker, restore materializes payload/history, invokes non-null genesis, repeats raw inventory and publishes the one internal provenance record. Optional export follows §9.

Success:

```text
outcome=RESTORED_STOPPED_PENDING_SEMANTIC_READBACK
restore_id, recovery_point_id, backup_operation_id
restored_payload_inventory_sha256
new_install_id, genesis_operation_id
genesis_current_sha256, fresh_local_CAS_sha256
effect_disposition, effect_reconciliation_sha256
restore_mode=STOPPED_FULL|INSPECTION_ONLY
start_eligible=false, start_calls=0, external_effects=0
```

Pre-effect refusals:

```text
TARGET_NOT_EMPTY
TARGET_ADMISSION_INVALID
TARGET_EXPOSED_OR_SHARED
TARGET_PATH_UNSUPPORTED
BUNDLE_NOT_VERIFIED
EFFECT_ADMISSION_REQUIRED
EFFECT_ADMISSION_INVALID
LATER_EFFECTS_UNKNOWN
P1_REQUIRED
P1_NOT_SEALED_OR_RETRIEVABLE
P1_LINEAGE_MISMATCH
EFFECT_RECONCILIATION_MISSING
EFFECT_RECONCILIATION_INVALID
PROTECTED_CUSTODY_REQUIRED
INSUFFICIENT_SPACE
RESTORE_ID_CONFLICT
```

Post-effect failures:

```text
RESTORE_FAILED_INCOMPLETE
RESTORE_INVENTORY_MISMATCH
RESTORE_PROVENANCE_UNSEALED
LOCAL_GENESIS_FAILED
LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED
RESTORE_PROVENANCE_EXPORT_FAILED
```

Except for `RESTORE_PROVENANCE_EXPORT_FAILED` (where §9.3 preserves the sealed authoritative internal record and permits internal-only readback), a post-effect failure leaves stopped unsealed/owned custody and no readback/START credit. Export failure always leaves `start_eligible=false`. Otherwise there is no overlay/retry in the same target and no automatic deletion.

### 10.4 `readback`

```text
friday-recovery readback \
  --bundle <sealed-bundle> \
  --target <restored-stopped-target> \
  --target-admission <target-admission.json> \
  --effect-admission <restore-effect-admission.json> \
  [--restore-record <optional-external-export.json>] \
  --evidence-output <new-readback-result-directory>
```

Readback first performs all §9 provenance/target/genesis joins and whole raw inventory, including byte-exact `gateway_state.json`. Only then does it create detached DB copies and execute accepted fixed projections.

Success:

```text
outcome=READBACK_PASS_STOPPED_NO_START_AUTHORITY
restore_id, recovery_point_id
restore_record_sha256, external_record_sha256_or_NOT_SUPPLIED
restored_payload_inventory_sha256, closed_target_inventory_sha256
semantic_result_sha256
gateway_state_byte_exact=true
unknown_classes_preserved=true
new_delivery_attempts=0, new_ACKs=0, new_resume_dispatches=0
start_eligible=false
```

Failures include `RESTORE_PROVENANCE_MISMATCH`, `RESTORE_RECORD_EXPORT_MISMATCH`, `LOCAL_GENESIS_MISMATCH`, `RAW_INVENTORY_MISMATCH`, `GATEWAY_STATE_MISMATCH`, `SQLITE_SIDECAR_MISMATCH`, `SEMANTIC_MISMATCH`, `UNKNOWN_OR_EFFECT_CLASS_CHANGED`, `PROTECTED_CUSTODY_HOLD`, `READBACK_UNAVAILABLE`, `TARGET_NOT_STOPPED`.

Readback never imports product runtime, modifies provenance or performs delivery/ACK/resume/migration/startup.

### 10.5 No fifth operation

Forward recovery is not `friday-recovery forward`. It is a separately admitted installer operation against the restored genesis's current fresh local CAS and actual P1 cohort, with a new installer operation ID and exact compatibility declaration. It preserves P1 and old history and has its own review/admission.

## 11. P0/P1, forward/full restore and custody

### P0

Capture after actual STOPPED_FENCED/source non-null validation and before selector/current/physical exposure, first START or writable open. Seal and independently verify retrievability before exposure. Missing/unsealed P0 means `NO_P0_NO_EXPOSURE`.

### P1

After possible writes/UNKNOWN, establish a new stopped fenced cut with unique recovery-point identity, parent P0 and all later data/effects. P0 remains sealed. P1 has its own operation ID, observed descriptor, semantic oracle and seal.

### Restore selection

- Empty target alone never proves later-effect safety; §8 admission is mandatory.
- A selected P0 with later P1 is `INSPECTION_ONLY`; it cannot become a forward-recovery/START base and cannot delete or overwrite P1.
- A selected P1 full restore preserves its actual Source424/current/data/effect state.
- Any possible Source424 writable open/START forbids code-only Core315 rollback and Core315 START on that data for this transition, regardless of a generic compatibility list.
- Compatible forward recovery uses P1 and the separate installer operation described in §10.5.
- UNKNOWN remains non-dispatchable after restore/readback; future START requires its own lifecycle admission and no-replay proof.

### Cleanup/custody

There is no cleanup verb. Successful readback removes only owned SQLite scratch after results are durable. Failed backup/restore/readback preserves owned partial/custody paths for review. P0/P1 have no automatic garbage collection. Manual deletion requires exact ownership, no dependent HOLD/UNKNOWN and separate custody authorization.

## 12. Ordinary-admin procedure

All steps are future documentation after the relevant implementation/admissions; none is executed now.

### Create P0

1. Obtain the lifecycle stopped fenced cut with complete typed non-null source current/binding/CAS/root/lock observations.
2. Obtain accepted installer layout and accepted metadata semantic contract by exact pins.
3. Run `backup`, then `verify`; copy the sealed bundle to protected storage and run `verify` on that actual copy.
4. Preserve point ID, operation ID and every hash. No exposure is permitted before these checks pass.

### Create P1

After possible writes/UNKNOWN, obtain a later stopped fenced cut and run backup with a new output and `--parent-p0`. Never reuse the P0 directory or recovery-point ID.

### Restore after FS loss

1. Verify the selected bundle on actual recovery media.
2. Prepare the empty non-exposed target and exact target admission.
3. Obtain authoritative later-effect disposition and a complete effect reconciliation record. If later effects/UNKNOWN exist, ensure the sealed P1 passes full verification and has correct parent/lineage.
4. Run `restore` with both mandatory admission files; optionally request a byte-identical provenance export.
5. Have an independent operator run `readback`, supplying the same bundle/admissions and optional export.
6. Preserve the bundles, authoritative internal provenance, export if any and readback result. Leave the target stopped.

No LLM/neural team, network service or recovery controller is required.

## 13. Portability and support matrix

| Area | Supported candidate | Refused/not claimed |
| --- | --- | --- |
| OS/FS | Tested Linux local ext4 semantics, no-follow/no-atime observation and file/directory fsync | NFS/FUSE/network FS, Windows/macOS/BSD/WSL, arbitrary FS portability |
| User | Owning product account and approved numeric UID/GID; no root requirement | Foreign ownership or arbitrary privileged UID/GID restore |
| Types | Regular files/dirs, approved modes, single-link files, exact empty dirs | Symlinks/hardlinks, devices/FIFO/sockets, ACL/xattrs/foreign topology |
| Runtime | Exact release runtime/dependency contract and pinned recovery tool/SQLite | Cross-architecture native credit or silent system runtime substitution |
| SQLite | Main/WAL/SHM absent/empty/populated raw state; fixed projections on copies | Main-only PASS, arbitrary SQL, checkpoint/regeneration/migration |
| Relocation | Byte-exact explicit target; future START only after accepted path validation | Config rewrite, symlink/bind/path impersonation |
| Secrets/X02 | Credential-free case or explicit external protected-custody dependency | Plaintext secret bundle, foreign-home key clone/regeneration |
| Integrity | SHA-256, full tar readback, protected custody and sealed immutable points | Authenticity against malicious host admin without separate signing/custody |
| Scale | §6.5 streaming caps and verified free space | Unbounded archives or unmeasured VM capacity claims |
| Effects | None in four recovery operations | START, permit/enablement restore, systemd mutation, delivery/ACK/resume |

Raw tooling targets pinned CPython 3.12+ stdlib on the accepted Linux image. Semantic readback requires the exact approved SQLite binary/contract; without it, target remains stopped and no semantic/future-START credit is given. Minimal synthetic operation needs no encryption/signing subsystem.

## 14. Minimum implementation ownership and proposed paths

### 14.1 Reuse without adopting drafts

Recovery reuses proven algorithms for canonical strict JSON, SHA-256, normalized relative paths, descriptor/no-follow inventory, exclusive durable writes/fsync and tar/member verification. It never imports OR7 from `.cache`, mutates OR7 or uses its fixture binding/A/B/C/synthetic generation as product behavior.

Release verification, real layout, active current/locks/CAS and genesis are installer-owned capabilities. Their implementation path and schema remain UNBOUND until accepted installer R2 is pinned. Metadata canonicalization/observed-format/compatibility remains metadata-owned until accepted metadata R2 is pinned. Recovery does not create parallel implementations to bypass those HOLDs.

### 14.2 Recovery-owned proposed files

```text
scripts/friday_recovery.py
scripts/friday_recovery_format.py
scripts/friday_recovery_readback.py

tests/test_product_recovery_format.py
tests/test_product_recovery_file_only.py
tests/test_product_recovery_readback.py
tests/test_product_recovery_installer_contract.py
```

These follow flat repository conventions and exactly four CLI verbs. Installer files/entrypoints are whatever accepted installer R2 pins; R2 does not presuppose that installer R1/addendum or a draft `friday_release.py` is accepted. No second installer, metadata daemon, common-utility stack or backend abstraction is created.

Minimum dependencies remain pinned Python stdlib, reviewed stock tar/coreutils and exact approved SQLite for detached readback. No third-party Python package, backup daemon, object storage client, network installer or LLM dependency.

## 15. Exact initial offline implementation scope after R2 acceptance

### G0 — required now

Obtain focused independent non-author review of this exact R2 SHA against all three P1 and three P2 findings. This document itself grants no implementation authority. The owner's post-acceptance offline implementation allowance remains bounded by the following phases and external pins.

### G1 — first package: recovery-owned format only

After G0 PASS, the initial implementation is limited to:

- strict closed JSON and unique point/operation identity handling;
- product inventory/absence/entry classes from synthetic layout fixtures;
- payload/final manifest dependency ordering and acyclic seal;
- bounded streaming PAX archive creation and full member verification;
- metadata/type/path/limit/corruption refusals;
- `tests/test_product_recovery_format.py` only, with inline credential-free synthetic fixtures and pytest `tmp_path`.

No installed-tree or real-user-data reads, product/import execution, genesis, restore, semantic SQLite or valid operational P0/P1 claim occurs. Synthetic metadata/lifecycle values are explicitly test doubles, not accepted external interfaces. Product bundle integration waits for exact accepted metadata/lifecycle pins.

### G2 — raw restore/genesis contract

Before implementation, pin accepted installer R2 and jointly accepted lifecycle source/target/effect fields by exact path+SHA+review SHA. Then implement only synthetic empty-`tmp_path` raw restore/genesis/provenance with non-null current/CAS/locks, immutable history and canonical export. No real restore or product import.

### G3 — semantic readback

Before implementation, pin accepted metadata R2, exact SQLite binary and approved projections. Use only temporary synthetic DBs and detached copies. No arbitrary SQL, main-only PASS, WAL-R2 or operational no-replay credit.

### G4 — P0/P1/effect reconciliation

Use synthetic effects only to test sealed P0, distinct P1, all later-effect dispositions, reconciliation and provenance joins. No delivery/ACK/resume, downgrade or START.

### G5 — real operations remain separate

Real stopped backup, protected production custody, actual restore/readback, installation, native/integrated/systemd/Gateway/DEV/VM activity and future START each require separate exact admissions and independent evidence review.

## 16. Required pytest coverage after acceptance

All tests use existing pytest function style, `tmp_path` and `monkeypatch` where useful. Do not introduce `unittest.TestCase`, `unittest.main`, a fixture framework or replacement suites. Preserve current installer/recovery tests. Run nothing before G0; afterward use the normal focused pytest command only for the admitted phase.

### 16.1 Source and genesis non-null tests

- Both descriptor and fresh export have null CAS: `SOURCE_CUT_DRIFT`, never match/seal.
- One-sided null CAS, null current, null binding and null root/lock identities.
- Missing current file/export, unavailable `export_source_live_observation`, missing update/writer lock.
- Valid non-null pre-backup observation becoming null/stale before seal: unsealed output.
- Valid non-null current/binding/CAS/roots/locks passing both observations.
- Valid genesis `previous=null` together with non-null install ID, current, active lock objects and calculated local CAS.
- Genesis digest over absent/null current/CAS/locks refuses.
- Fresh CAS bound to wrong target inventory/root refuses.
- No test asserts old/new CAS equality or inequality as correctness.
- A later local installer operation with stale/missing/null fresh CAS refuses; current fresh CAS succeeds only in the synthetic admitted case.

### 16.2 Canonical provenance tests

- Valid internal record and byte-identical external export reach the provenance gate.
- One-byte external/internal divergence: `RESTORE_PROVENANCE_MISMATCH`.
- Missing internal record, missing supplied export or wrong schema/publication owner.
- Same bundle but different restore ID, target path/root or recovery-point ID.
- Wrong new install ID, genesis operation/current bytes/hash, current origin, active lock identity or fresh local CAS.
- Genesis current with non-null previous or wrong `origin_restore_id`.
- Raw target inventory/extra/missing provenance parent entry refusal.
- Internal provenance and declared external role included in closure; record contains no self-hash and no digest cycle.
- Readback result may contain computed record/closure hashes without mutating provenance.
- Every failure leaves `start_eligible=false` and performs no SQLite open.

### 16.3 Later effects/P1 tests

- Omitted `--effect-admission` refuses before target effect.
- Omitted P1 is not interpreted as no later effects.
- `UNKNOWN_HOLD`, later UNKNOWN without reconciliation and missing reconciliation record refuse with empty target.
- Unsealed/corrupt/unrelated P1, wrong-parent P1 and wrong installation/cut order refuse.
- Later effects with valid sealed P1 but invalid/no full verification receipt refuse.
- Valid `SEALED_P1_PRESENT` plus complete reconciliation produces stopped `INSPECTION_ONLY` P0 copy while preserving P1.
- Valid selected-P1 restore preserves all post-P0 effects and UNKNOWN.
- Valid `PROVEN_NO_LATER_EFFECTS` still requires explicit `NO_LATER_EFFECTS_VERIFIED` reconciliation covering obligations/ACK/UNKNOWN/no replay.
- Reconciliation with cleared UNKNOWN, omitted ACK/obligation or wrong selected/later point refuses.
- No outcome permits P0 overlay, P1 deletion, post-write Core315 downgrade/START or automatic replay.

### 16.4 Point identity, format and readback tests

- Identical synthetic payload bytes on two cut IDs produce different recovery-point IDs and different joined bundle identities.
- Retry on one cut uses the same point ID but a new backup operation ID; duplicate accepted primary seal refuses.
- Parent, seal, effect admission, provenance and readback all reject point/digest substitution.
- Complete roots/absences, empty/populated WAL/SHM, sidecars, path/type/metadata/size and tar corruption cases.
- Every-member retrievability and no manifest/observed/final/archive/seal cycle.
- Detached-copy SQLite preserves source bytes/timestamps; copy SHM stays in scratch.
- Latest committed data, occurrence/cache, route/session/artifact links, ACK/attempt/UNKNOWN/pending resume match accepted synthetic projections.
- Missing/corrupt required WAL/SHM and main-only loss refuse without WAL-R2 credit.

## 17. Focused non-author re-review questions

1. Does §4 make null==null, one-null, missing current/export and missing root/lock unambiguously non-admissible both before backup and before seal?
2. Does §5 require actual non-null install/current/locks/fresh CAS while preserving valid `previous=null`, without old/new CAS equality or inequality as restore proof?
3. Is one internal `friday.product-restored-state.v1` record with one publication owner and optional byte-identical export sufficient to eliminate divergent provenance?
4. Do the pre-provenance payload digest and post-publication closure digest include provenance/export roles without self-digest cycles?
5. Are all restore/point/bundle/target/effect/new_local joins required before any semantic READBACK_PASS?
6. Do the three mandatory later-effect dispositions and unconditional reconciliation record close omitted-P1, wrong-lineage and UNKNOWN_HOLD branches before payload effect?
7. Are unique recovery-point/backup-operation IDs distinct from payload digest and used consistently without adding another record family?
8. Are installer R2/metadata R2 pins explicitly UNBOUND and lifecycle base PASS correctly limited pending joint acceptance of new recovery fields?
9. Is forward recovery clearly outside the four recovery verbs and implemented only as a separate installer operation against fresh local CAS?
10. Does the phased pytest/tmp_path plan cover every required negative while preserving the accepted inventory, streaming/retrievability and no-live-effects scope?

Requested outcome: focused independent non-author acceptance or specific remaining mismatch against this exact R2 SHA, not a repeat of the old OR7 audit.

## 18. Final status

```text
verdict=CORRECTED_STANDALONE_PENDING_FOCUSED_NON_AUTHOR_REVIEW
supersedes_R1_for_future_implementation=true
R1_or_review_or_accepted_inputs_modified=false
recovery_verbs=backup,verify,restore,readback
source_null_null_match=forbidden
source_non_null_recheck_before_seal=required
fresh_genesis_non_null_current_locks_CAS=required
previous_null_valid=true
canonical_restore_provenance_records=1
authoritative_internal_restore_provenance=metadata/restore-provenance.json
external_restore_export=optional_byte_identical_copy
later_effect_admission=required
reconciliation_before_restore_payload_effect=required
recovery_point_id_distinct_from_payload_digest=true
forward_recovery_hidden_recovery_verb=false
test_convention=pytest_functions_tmp_path_monkeypatch
code_or_tests_run_now=false
real_capture_restore_install_start_authority=false
live_effects=0
execution_authority=NONE
release_freeze=true
```
