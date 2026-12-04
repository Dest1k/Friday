# FRIDAY Product Recovery G3/G4 — implementation design R1

**Date:** 2026-12-04  
**Status:** AUTHOR DESIGN ONLY; pending original-Sol independent acceptance and a separate implementation CONTROL.  
**Scope:** minimal credential-free synthetic G3 semantic readback and G4 P0/P1/effect reconciliation in the existing recovery module and test file. This document grants no execution, installation, capture, restore, START or integration authority.

## 0. Decision summary

Implement the package only in:

- `scripts/friday_recovery.py`;
- `tests/test_product_recovery.py`.

Keep `scripts/friday_recovery_format.py` and `tests/test_product_recovery_format.py` byte-identical. The accepted G1 verifier already supplies full archive/member verification, raw sidecar preservation, canonical JSON and descriptor/no-follow primitives. No shared-format change is necessary. If implementation finds such a change necessary, stop and re-review this design rather than silently expanding the package.

The design adds four things and nothing else:

1. one fixed synthetic semantic contract whose SQL is a closed constant in `friday_recovery.py`;
2. one sealed `semantic_observation` extension of the existing synthetic observed-format test double;
3. detached-copy, pinned-CLI execution and durable safe evidence in `readback_bundle`;
4. actual P0/P1 cut/install/full-pin joins and reconciliation-to-observed-effect joins in `_validate_effect`.

The accepted raw restore, extraction, inventory, genesis and provenance formats remain intact. `restore_bundle` and `export_restore_record` signatures do not change. `readback_bundle` receives only two optional keyword arguments; omitting both preserves the explicitly raw-only G2 compatibility branch for the existing tests, never a future product-command semantic bypass.

There is no new module, runner class, plugin interface, CLI, daemon, fixture framework, metadata producer, installer interface or wrapper subsystem.

## 1. Exact controlling inputs and observed runtime

### 1.1 Required architecture/code pins

The author verified the following SHA-256 values before designing:

| Input | Path | SHA-256 |
| --- | --- | --- |
| Integrated R3 | `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md` | `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd` |
| Recovery R2 | `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-RECOVERY-ARCHITECTURE-R2.md` | `de332a6fcea100e84ca6a358648311fadcdfa67a952a21ec875e0dd4b92ba808` |
| Metadata R2 | `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-METADATA-ARCHITECTURE-R2.md` | `c7bfa169f2fe3fc14057448c22c977a3a52b1fe602be82dfd73b91690283f390` |
| Recovery G2 | `scripts/friday_recovery.py` | `c35cb9678f575983633f9421d8ab0fd6bd3c562ea73dde606b832d1e302f3cdb` |
| Recovery G2 tests | `tests/test_product_recovery.py` | `428d7273e73bf83613b1198456406c34673be0e911cd195ee810af509f46e881` |
| Shared format | `scripts/friday_recovery_format.py` | `8c04b8a985e887aec40dc2f5955959c261b23d833280e670d95f2c69e351f9f3` |
| Shared format tests | `tests/test_product_recovery_format.py` | `aef88850690ee0d1909516fc49bd98a07a2ea88b2994762b44ab8639289e4cd3` |
| G2 independent PASS | `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-RECOVERY-G2-CODE-REVIEW-R3.json` | `3298dc28752f94137474f4c5fce28aaa588c181ac8cdc67ab03f8d7735dd4a03` |

The controlling rules are Recovery R2 §§7–11 and 15–17 plus Integrated R3 §§3–6 and 9. In particular:

- the integrated wire remains explicitly tagged `TYPED_INSTALL | LEGACY_SOURCE_BINDING`; this package still accepts only the existing synthetic `TYPED_INSTALL` branch and refuses `LEGACY_SOURCE_BINDING` before target effects or SQLite;
- P0/IC2, J0/J1, held-lock handoff, target receipts and product commands are not reimplemented here;
- restore creates fresh genesis and preserves historical state, with no replay or return-to-service authority;
- raw/provenance/genesis/effect joins precede every SQLite open;
- populated WAL is raw evidence, not WAL-R2, migration, compatibility or operational recovery credit.

Metadata R2 is used only for the exact observed `format_projection`, `source_backup_members`, `recovery_role_counts`, array ordering and safe-digest rules. The existing accepted pure functions may be reused, without modification, at these exact pins:

- `scripts/product_metadata.py`, SHA-256 `74727228c5bb5906e51e706038f7ab7c5dcad6b82fde0c83a6eed739c542fde8`;
- independent G1 PASS `PRODUCT-METADATA-G1-CODE-REVIEW-R3.json`, SHA-256 `be788d2df4168cca76fc46ff792f2534e44512a134d5e09ea8c5438c04014b7d`.

Only `product_metadata.canonical_safe_digest` is required by this design. This is not Metadata G2 integration and does not duplicate Astra's separate normal/legacy conversion, descriptor validation or product-command design. If that pure API or its accepted bytes change, re-pin and review the dependency; do not copy its implementation into recovery.

### 1.2 Addressed installer/lifecycle boundary

The existing `SyntheticGenesis` remains the only genesis implementation in these tests. The addressed inspection of `scripts/friday_install.py` found no accepted `materialize_restored_genesis`/`export_local_genesis_observation` product implementation to adopt. Therefore this package neither invents one nor modifies installer/lifecycle code. The accepted G2 factory interface and all current/genesis/CAS/lock checks are reused unchanged.

### 1.3 Runtime facts and proposed tool pin

Locked test interpreter:

```text
/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python
CPython 3.14.7
built-in SQLite library 3.53.1
```

The author invoked only version/introspection commands, not product runtime or recovery. The locked venv has no `bin/sqlite3` executable.

The available stock CLI is:

```text
path=/usr/bin/sqlite3
sha256=40dc30c573e5bd89d3578f4b89adb9ebd92c9216f3347aae5c1821e7d4ca0ff2
version=3.46.1 2024-08-13 09:16:08 c9c2ab54ba1f5f46360f1b4f35d849cd3f080e6fc2b6c60e91b16c63f69aalt1 (64-bit)
```

Its addressed `--version`/`-help` output confirms `-batch`, `-bail`, `-safe`, `-readonly` and `-nofollow`.

**Proposed synthetic G3 executable pin:** exactly `/usr/bin/sqlite3`, the above SHA and complete version string. This is an explicit recovery-tool pin, not a substitution for, or claim of equivalence with, the locked SQLite 3.53.1 library. The locked 3.53.1 interpreter creates simple synthetic fixtures; the separately pinned 3.46.1 CLI reads only their detached copies. The semantic contract is deliberately limited to their common, tested SQL/format subset.

**Concrete remaining blocker:** no exact SQLite 3.53.1 CLI was found at the authorized locked-runtime location. Consequently locked-runtime-equivalent semantic execution, native/integrated credit and every real operation remain blocked/deferred. If independent review rejects the explicit 3.46.1 synthetic tool pin, offline implementation can proceed only up to the semantic boundary, but no executed G3 semantic test or PASS may be claimed until an exact approved CLI is supplied. No PATH search, Python `sqlite3` fallback or silent use of 3.46.1 is permitted.

## 2. What G2 already implements and the remaining gaps

| Concern | Already accepted in G2 | G3/G4 gap only |
| --- | --- | --- |
| Bundle verification | `_load_bundle` calls full `g1.verify_bundle`; final manifest/seal/archive/member closure and typed-normal binding joins are checked | Add the sealed synthetic semantic observation and fixed-contract join; do not add another archive verifier |
| Legacy wire | Explicit `LEGACY_WIRE_DEFERRED` before target effects | No change; Astra owns separate Metadata/integration design |
| Target | Closed target admission, empty `0700` root, UID/GID/root identity, no target/bundle overlap and no overlay | No change |
| Dispositions | Required effect admission, `PROVEN_NO_LATER_EFFECTS`, `SEALED_P1_PRESENT`, `UNKNOWN_HOLD`; nested actual-object hashes are checked | Join proof to actual bundle cut/install facts; retain all three pre-effect branches |
| P1 retrieval | P1 is fully loaded through `g1.verify_bundle`; all advertised pins and full verification receipt hash are recomputed | Require all six full P1 pins to equal the selected P1 pins in the selected-P1 branch, not only the three-point tuple |
| P0/P1 lineage | Point kind, P1 parent P0 and relation labels are checked | Verify actual install ID, cut IDs/hashes and strictly increasing/equal admitted cut sequence; do not trust `cut_order` text alone |
| Reconciliation shape | Closed records for obligations, attempts/ACK/receipts, UNKNOWN, pending resume, no-replay zeros, relation, protected deps and reason | Join count/digest/class values to the selected/later sealed semantic observation; include later-P1 protected dependencies |
| Restore mode | Selected P0 with later P1 becomes `INSPECTION_ONLY`; selected P1 is `STOPPED_FULL` | Preserve behavior and strengthen its proof inputs |
| Pre-effect refusal | Target/effect/P1 checks precede `INCOMPLETE` and payload extraction | Keep order; new proof/observation failures must use the same order |
| Raw restore | Byte-exact extraction, sidecars/absences, metadata and closed target inventory | No change |
| Genesis | Non-null current/binding/locks/CAS, `previous=null`, origin restore ID, journal/seal and inventory joins | No change |
| Provenance | One canonical internal record, optional byte-identical export, no self-digest and closure joins | No schema/path/ownership change; update only tool/credit labels |
| Readback raw joins | Bundle, target, effect, raw inventory, genesis, provenance, export and closure all precede the current raw result | Run semantic work only after this entire existing sequence succeeds |
| Read-only descriptors | O_NOATIME/O_NOFOLLOW and typed open/read/close failures, including no fallback/utime repair | Reuse the same primitives for DB copies; do not weaken existing errors |
| Semantic readback | None; result says `DEFERRED_G3` | Add fixed projections, detached copies, pinned CLI, safe durable evidence and fail-closed comparison |

`gateway_state_byte_exact=True` remains justified only by the existing full raw-member comparison. `unknown_classes_preserved=True` becomes justified by actual semantic/effect-projection equality, rather than merely by raw bytes plus a constant result field.

## 3. Exact public API and compatibility

Keep these signatures exactly:

```python
def restore_bundle(*, bundle, target, target_admission, effect_admission,
                   genesis_factory, export_path=None):
    ...

def export_restore_record(target, export_path, target_admission):
    ...
```

Change only `readback_bundle` to:

```python
def readback_bundle(*, bundle, target, target_admission, effect_admission,
                    genesis_factory, external_record=None,
                    sqlite_executable=None, evidence_output=None):
    ...
```

Rules:

- `sqlite_executable is None and evidence_output is None`: existing synthetic raw-only branch, returning `RAW_READBACK_PASS_STOPPED_NO_START_AUTHORITY` with `credit=SYNTHETIC_RAW_G4_ONLY` and `semantic_readback=NOT_REQUESTED_RAW_ONLY`;
- exactly one is `None`: `SEMANTIC_CONFIGURATION_INVALID` before scratch creation or SQLite execution;
- both supplied: full G3/G4 path, returning `READBACK_PASS_STOPPED_NO_START_AUTHORITY` only after every check below;
- the future product `readback` command must always supply both; the raw compatibility branch is not a product-command option;
- no public argument accepts SQL, query text, table names, DB paths, environment overrides or a semantic contract object;
- keep `RecoveryG2Error` as the stable public exception type/name for accepted callers. New reasons use it; do not leak raw `OSError`, `subprocess` or JSON parser exceptions.

Set `TOOL_VERSION='G4_SYNTHETIC_RAW_AND_EFFECT_ONLY'`. Restore still returns `RESTORED_STOPPED_PENDING_SEMANTIC_READBACK`, never semantic or START credit. Its credit label becomes `SYNTHETIC_RAW_G4_ONLY`.

Module constants are exactly:

```python
SQLITE_EXECUTABLE = '/usr/bin/sqlite3'
SQLITE_EXECUTABLE_SHA256 = '40dc30c573e5bd89d3578f4b89adb9ebd92c9216f3347aae5c1821e7d4ca0ff2'
SQLITE_VERSION = '3.46.1 2024-08-13 09:16:08 c9c2ab54ba1f5f46360f1b4f35d849cd3f080e6fc2b6c60e91b16c63f69aalt1 (64-bit)'
SEMANTIC_OUTPUT_LIMIT = 16 * 1024**2
SEMANTIC_PROCESS_TIMEOUT_SECONDS = 30
```

`SYNTHETIC_SEMANTIC_CONTRACT` and its raw canonical SHA are also constants. Tests import these constants; they do not maintain a second independently edited contract.

## 4. Closed records

### 4.1 Fixed synthetic semantic contract

The only accepted contract in this package is:

```text
schema = friday.product-recovery-synthetic-semantic-contract.v1
contract_id = SYNTHETIC_G3_FIXED_V1
query_set = SYNTHETIC_SAFE_PROJECTIONS_V1
stores[] = {
  role_id = global | profile | shared,
  scope_class = GLOBAL | PROFILE | SHARED,
  store_kind = SESSION_STATE,
  main_path = state.db,
  wal_path = state.db-wal,
  shm_path = state.db-shm,
  journal_path = state.db-journal
}
```

`stores` is sorted by `role_id` and contains exactly those three entries. All paths are fixed relative POSIX names, not input. The contract contains no SQL field. `query_set` selects the private constant query allowlist in §5. `semantic_contract_sha256` in the final manifest and semantic observation must equal `SHA256(g1.strict_json_bytes(SYNTHETIC_SEMANTIC_CONTRACT))`; otherwise refuse `SEMANTIC_CONTRACT_UNAVAILABLE` before target effects.

This is a synthetic test contract, not a release declaration or a real Core315/Source424 compatibility claim.

### 4.2 Sealed synthetic semantic observation

Extend the existing `observed-format.json` **test double** with exactly one additional root field, `semantic_observation`. Do not add a file to the bundle and do not alter shared G1 validation. This extension is explicitly marked by the existing `synthetic_metadata_test_double=true`; it is not a proposed real Metadata R2 schema extension.

The nested record is closed:

```text
schema = friday.product-recovery-synthetic-semantic-observation.v1
semantic_contract_sha256
recovery_point_id
source_cut_id
cohorts[]
recovery_role_counts
effect_projection
```

Point/cut values must equal the payload. Each `cohorts[]` entry is closed and sorted by `role_id`:

```text
role_id, scope_class, store_kind
equivalent_store_count = 1
format_projection
format_descriptor_sha256
source_backup_members[]
record_projection
```

`format_projection` has exactly the Metadata R2 keys:

```text
sqlite_schema_version = {status=OBSERVED,value=nonnegative integer}
fts_storage_version = {status=OBSERVED,value=nonnegative integer}
occurrence_column = PRESENT | ABSENT
display_trigger_class = ObservedText(OBSERVED only)
display_cache_class = ObservedText(OBSERVED only)
uid_cohort_class = ObservedText(OBSERVED only)
ledger_contract_class = ObservedText(OBSERVED only)
ack_column_class = ObservedText(OBSERVED only)
origin_marker_class = ObservedText(OBSERVED only)
wal_class = ABSENT | EMPTY | POPULATED
shm_present = ABSENT | PRESENT
durable_sidecar_classes[] = sorted unique ASCII class names
catalog_classes[] = sorted unique {class_name,class_value=ObservedText(OBSERVED only)}
```

For this contract, `durable_sidecar_classes=['SHM','WAL']`; `catalog_classes` contains exactly one `SCHEMA_SAFE_DIGEST` entry. `format_descriptor_sha256` equals `product_metadata.canonical_safe_digest(format_projection)`.

Each `source_backup_members[]` entry is closed:

```text
member_class = MAIN | WAL | SHM | JOURNAL
presence = PRESENT | ABSENT
raw_digest = {status=OBSERVED,value=sha256} |
             {status=NOT_APPLICABLE,value=null}
observation_class = RAW_PAYLOAD
```

Exactly one entry per member class is required. MAIN is always PRESENT. Presence/digest must agree with the payload entry or declared absence at the contract path. WAL size zero means EMPTY; nonzero means POPULATED. SHM and JOURNAL presence must agree independently. Raw mismatch is `SQLITE_SIDECAR_MISMATCH` or the earlier accepted G1 raw reason; it is never converted to an empty/default observation.

`record_projection` has exactly these `DigestCount` fields:

```text
latest_committed
occurrences
display_cache
document_artifact_links
route_account_workspace
session_associations
obligations
attempts_ACK_receipts
delivered
uncertain
turn_owned_UNKNOWN
pending_resume
```

Where:

```text
DigestCount = {count=nonnegative integer, sha256=lowercase SHA-256}
sha256 = D(projected safe rows)
D(value) = product_metadata.canonical_safe_digest(value)
```

The digest covers safe rows including applicable original integer timestamps; the resulting observation stores only count/digest, not rows or timestamps.

Top-level `effect_projection` is closed:

```text
obligations = DigestCount
attempts_ACK_receipts = DigestCount
UNKNOWN_classes = {classes[]=sorted unique enum, sha256=D(classes)}
pending_resume = DigestCount
```

Allowed UNKNOWN class strings are exactly `DELIVERY_UNCERTAIN`, `START_RESPONSE_UNKNOWN` and `TURN_OWNED_UNKNOWN`. Delivered remains a separate `record_projection.delivered` class and is never merged into UNKNOWN. Aggregate row digests include `(scope_class,store_kind)` in every safe row so equal rows in different cohorts cannot collapse.

`recovery_role_counts` has exactly the Metadata R2 keys and closed forms:

```text
workspace_cache_runtime[] = {class_name,count=CountValue}
effect_receipt_classes[] = {class_name,count=CountValue}
protected_install_state_class = ObservedText
route_ledger_classes[] = {class_name,count=CountValue}
delivery_ledger_classes[] = {class_name,count=CountValue}
unknown_effect_classes[] = sorted unique classes
```

For this fully observed synthetic contract every count is `{status=OBSERVED,value=integer}`. Arrays are sorted by `class_name`, duplicates are forbidden, and counts are recomputed from the same safe rows. `protected_install_state_class` is exactly `ObservedText('SYNTHETIC_PROTECTED_ROLES_ACCOUNTED')`; it gives no real install-state observation credit.

### 4.3 Strengthened disposition proofs

Retain the existing wrapper:

```text
disposition_proof = {proof_sha256,proof}
proof_sha256 = SHA256(canonical proof)
```

For the synthetic normal-wire runtime receipt, require exactly `synthetic_test_double=true`, `source_observation_id`, `cut_id` and nonempty TOKEN `install_id`; existing source-observation/cut joins remain unchanged. This closes the G2 fixture's currently unchecked `install_id` field without defining a real installer receipt.

For `PROVEN_NO_LATER_EFFECTS`, the closed proof becomes:

```text
schema = friday.product-no-later-effects-proof.v1
status = PROVEN_NO_LATER_EFFECTS
selected_point
cut_id
cut_sha256
install_id
no_later_effects = true
evidence_sha256
```

`cut_id`, `cut_sha256` and `install_id` must equal the selected bundle's actual payload/final-cut/runtime test-double values.

For `SEALED_P1_PRESENT`, the closed proof becomes:

```text
schema = friday.product-sealed-p1-proof.v1
status = SEALED_P1_PRESENT
selected_point,later_point
p1_seal_sha256
evidence_sha256
selected_install_id,later_install_id
selected_cut_id,later_cut_id
selected_cut_sha256,later_cut_sha256
selected_cut_sequence,later_cut_sequence
```

Sequences are nonnegative signed-64 integers supplied by the authoritative synthetic lifecycle admission. The code does not infer chronology from UUIDs or timestamps:

- selected P0/later P1: `later_cut_sequence > selected_cut_sequence`, distinct cut IDs, same nonempty install ID, exact cut hashes, P1 parent pin and `P0_BEFORE_P1`/`PARENT_OF_LATER` relation;
- selected P1: the P1 full pins must equal all selected full pins, sequences/cut/install values must be equal, and relation remains `SAME_AS_SELECTED_P1`/`SAME_AS_SELECTED_LATER`;
- all P1 full archive/observed/seal/receipt pins are still recomputed through `_load_bundle`;
- mismatches are `P1_LINEAGE_MISMATCH`; unsealed/unretrievable P1 remains `P1_NOT_SEALED_OR_RETRIEVABLE`.

`UNKNOWN_HOLD` still refuses `LATER_EFFECTS_UNKNOWN` before payload or SQLite effects. No omitted-P1 default is introduced.

### 4.4 Exact reconciliation joins

Keep `friday.product-effect-reconciliation.v1` and its existing keys unchanged. Strengthen validation as follows.

Let `effect_bundle` be the selected bundle for `PROVEN_NO_LATER_EFFECTS`, and the verified later P1 bundle for `SEALED_P1_PRESENT`. Its sealed `effect_projection` is authoritative for this synthetic test:

```text
record.obligations = {
  status=ACCOUNTED,
  count=effect_projection.obligations.count,
  sha256=effect_projection.obligations.sha256
}
record.attempts_ACK_receipts = {
  status=ACCOUNTED,
  count=effect_projection.attempts_ACK_receipts.count,
  sha256=effect_projection.attempts_ACK_receipts.sha256
}
record.UNKNOWN_classes = {
  status=PRESERVED,
  classes=effect_projection.UNKNOWN_classes.classes,
  sha256=effect_projection.UNKNOWN_classes.sha256
}
record.pending_resume = {
  status=NO_DISPATCH,
  sha256=effect_projection.pending_resume.sha256
}
record.no_replay = {
  new_delivery_attempts=0,new_ACKs=0,
  new_resume_dispatches=0,new_obligations=0
}
```

The digest inputs include obligation/payload safe references, attempt/ACK/receipt sequencing and original integer timestamps. Pending resume may have a nonzero count; `NO_DISPATCH` is an effect prohibition, not a false claim that no pending record exists.

Protected dependencies are the canonical-bytes-sorted unique union of selected and later-P1 `final.protected_roles`. For selected P1/no-later this naturally reduces to one bundle's roles. The existing exact relation, selected/later point, review/admission hash and nonempty reason checks remain. Any omission, cleared UNKNOWN, dropped protected dependency or value mismatch is `EFFECT_RECONCILIATION_INVALID` before target effects.

### 4.5 Safe semantic evidence and final result

`evidence_output` is a new owned `0700` directory outside target, selected bundle and P1 bundle. Success contains exactly:

```text
semantic-result.json
readback-result.json
```

`semantic-result.json` is closed:

```text
schema = friday.product-recovery-semantic-result.v1
recovery_point_id,source_cut_id
semantic_contract_sha256,observed_format_sha256
cohorts[]                 # actual safe cohort projections in §4.2 form
recovery_role_counts
effect_projection
source_custody[] = {
  role_id,
  members[] = {
    member_class,bytes,sha256,
    identity_and_timestamps_unchanged=true
  }
}
```

It contains no self-hash. `semantic_result_sha256` is SHA-256 of its exact canonical bytes.

`readback-result.json` is exactly the returned public result, with closed keys:

```text
outcome=READBACK_PASS_STOPPED_NO_START_AUTHORITY
credit=SYNTHETIC_G3_G4_SQLITE_3_46_1_ONLY
semantic_readback=PASS_FIXED_PROJECTIONS_DETACHED_COPY
restore_id,recovery_point_id
restore_record_sha256,external_record_sha256
export_evidence,expected_export
restored_payload_inventory_sha256,closed_target_inventory_sha256
semantic_result_sha256,semantic_contract_sha256
sqlite_cli_sha256,sqlite_cli_version=SQLITE_VERSION
gateway_state_byte_exact=true
unknown_classes_preserved=true
wal_r2_credit=false
new_delivery_attempts=0,new_ACKs=0,new_resume_dispatches=0,new_obligations=0
start_calls=0,external_effects=0,start_eligible=false
```

Neither evidence file contains raw rows, payload text, secrets, scratch paths, live absolute paths, SQL text, stderr or source timestamps. Scratch/evidence absolute paths are also not added to the returned result.

## 5. Fixed approved projections and SQL allowlist

### 5.1 Minimal synthetic DB shape

Each global/profile/shared `state.db` uses the same small schema, with different safe values:

```text
format_control(
  fts_storage_version INTEGER,
  display_cache_class TEXT,
  uid_cohort_class TEXT,
  ledger_contract_class TEXT,
  origin_marker_class TEXT
)
user_records(
  record_seq INTEGER,commit_seq INTEGER,record_class TEXT,
  origin_marker_class TEXT,safe_payload_sha256 TEXT,payload_text TEXT
)
occurrences(
  record_seq INTEGER,occurrence_seq INTEGER,cache_class TEXT,
  safe_artifact_sha256 TEXT
)
display_cache(
  record_seq INTEGER,occurrence_seq INTEGER,cache_class TEXT,
  safe_value_sha256 TEXT
)
routes(route_seq INTEGER,account_class TEXT,safe_workspace_sha256 TEXT)
sessions(session_seq INTEGER,route_seq INTEGER,safe_session_sha256 TEXT)
obligations(
  obligation_seq INTEGER,state_class TEXT,safe_payload_sha256 TEXT,
  original_ns INTEGER
)
attempts(
  attempt_seq INTEGER,obligation_seq INTEGER,outcome_class TEXT,
  original_ns INTEGER
)
acks(attempt_seq INTEGER,receipt_class TEXT,original_ns INTEGER)
pending_resume(obligation_seq INTEGER,resume_class TEXT,original_ns INTEGER)
```

A real trigger named `display_cache_trigger` maintains display-cache invalidation. `payload_text` receives a unique secret/document canary in tests and is deliberately never selected. Integer sequence values are synthetic ordinals, not user/account identifiers. All `safe_*` values are digests of synthetic content, not content.

### 5.2 Exact query constants

The runner may execute only these ten query IDs per cohort. Every statement is prefixed with `PRAGMA query_only=ON; PRAGMA trusted_schema=OFF;`. No other SQL is accepted.

`FORMAT`:

```sql
SELECT
  (SELECT user_version FROM pragma_user_version) AS sqlite_schema_version,
  f.fts_storage_version AS fts_storage_version,
  CASE WHEN EXISTS (
    SELECT 1 FROM pragma_table_info('occurrences') WHERE name='occurrence_seq'
  ) THEN 'PRESENT' ELSE 'ABSENT' END AS occurrence_column,
  CASE WHEN EXISTS (
    SELECT 1 FROM sqlite_schema
    WHERE type='trigger' AND name='display_cache_trigger'
  ) THEN 'DISPLAY_CACHE_INVALIDATE_V1' ELSE 'ABSENT' END AS display_trigger_class,
  f.display_cache_class AS display_cache_class,
  f.uid_cohort_class AS uid_cohort_class,
  f.ledger_contract_class AS ledger_contract_class,
  CASE WHEN EXISTS (
    SELECT 1 FROM pragma_table_info('acks') WHERE name='receipt_class'
  ) AND EXISTS (
    SELECT 1 FROM pragma_table_info('acks') WHERE name='original_ns'
  ) THEN 'RECEIPT_CLASS_ORIGINAL_NS_V1' ELSE 'ABSENT' END AS ack_column_class,
  f.origin_marker_class AS origin_marker_class
FROM format_control AS f;
```

`SCHEMA_OBJECTS`:

```sql
SELECT type AS object_type,name AS object_name,tbl_name AS table_name
FROM sqlite_schema
WHERE name NOT LIKE 'sqlite_%'
ORDER BY type,name,tbl_name;
```

`SCHEMA_COLUMNS`:

```sql
SELECT m.name AS table_name,p.cid AS column_id,p.name AS column_name,
       p.type AS declared_type,p."notnull" AS not_null,p.pk AS primary_key
FROM sqlite_schema AS m
JOIN pragma_table_xinfo(m.name) AS p
WHERE m.type='table' AND m.name NOT LIKE 'sqlite_%'
ORDER BY m.name,p.cid;
```

`LATEST_COMMITTED`:

```sql
WITH ranked AS (
  SELECT record_seq,commit_seq,record_class,origin_marker_class,
         safe_payload_sha256,
         max(commit_seq) OVER (PARTITION BY record_seq) AS latest_commit
  FROM user_records
)
SELECT record_seq,commit_seq,record_class,origin_marker_class,safe_payload_sha256
FROM ranked
WHERE commit_seq=latest_commit
ORDER BY record_seq,commit_seq,record_class,origin_marker_class,safe_payload_sha256;
```

`OCCURRENCES_CACHE_ARTIFACTS`:

```sql
SELECT o.record_seq,o.occurrence_seq,
       o.cache_class AS occurrence_class,o.safe_artifact_sha256,
       d.cache_class AS display_cache_class,d.safe_value_sha256
FROM occurrences AS o
LEFT JOIN display_cache AS d
  ON d.record_seq=o.record_seq AND d.occurrence_seq=o.occurrence_seq
ORDER BY o.record_seq,o.occurrence_seq,o.cache_class,
         o.safe_artifact_sha256,d.cache_class,d.safe_value_sha256;
```

`ROUTES`:

```sql
SELECT route_seq,account_class,safe_workspace_sha256
FROM routes
ORDER BY route_seq,account_class,safe_workspace_sha256;
```

`SESSIONS`:

```sql
SELECT session_seq,route_seq,safe_session_sha256
FROM sessions
ORDER BY session_seq,route_seq,safe_session_sha256;
```

`OBLIGATIONS`:

```sql
SELECT obligation_seq,state_class,safe_payload_sha256,original_ns
FROM obligations
ORDER BY obligation_seq,state_class,safe_payload_sha256,original_ns;
```

`ATTEMPTS_ACK_RECEIPTS`:

```sql
SELECT 'ATTEMPT' AS entry_class,attempt_seq AS entry_seq,
       obligation_seq AS parent_seq,outcome_class AS state_class,original_ns
FROM attempts
UNION ALL
SELECT 'ACK_RECEIPT' AS entry_class,attempt_seq AS entry_seq,
       NULL AS parent_seq,receipt_class AS state_class,original_ns
FROM acks
ORDER BY entry_class,entry_seq,parent_seq,state_class,original_ns;
```

`PENDING_RESUME`:

```sql
SELECT obligation_seq,resume_class,original_ns
FROM pending_resume
ORDER BY obligation_seq,resume_class,original_ns;
```

Each result is parsed from `-json` into the exact expected list of closed row objects for that query ID. Extra/missing keys, floats, non-ASCII class values, invalid digest fields, duplicate identities, out-of-order rows or more than one FORMAT row are `SEMANTIC_OUTPUT_INVALID`. Empty result sets are valid only where the projection count is zero; an empty FORMAT result is invalid.

### 5.3 Normalization and comparison

For each cohort:

1. FORMAT supplies the non-sidecar fields of `format_projection`; raw payload supplies WAL/SHM state and member digests.
2. `D({objects=SCHEMA_OBJECTS rows,columns=SCHEMA_COLUMNS rows})` supplies `SCHEMA_SAFE_DIGEST` and the format descriptor.
3. LATEST_COMMITTED supplies `latest_committed` directly; ties for one `record_seq` are invalid rather than silently choosing a row.
4. OCCURRENCES_CACHE_ARTIFACTS supplies occurrence rows; non-null display fields form `display_cache`; `(record_seq,occurrence_seq,safe_artifact_sha256)` forms `document_artifact_links`. A link missing its required artifact digest is invalid.
5. ROUTES and SESSIONS supply their respective safe association rows. Session route references must resolve to exactly one projected route.
6. OBLIGATIONS supplies `obligations`; exact `state_class='DELIVERED'`, `'UNCERTAIN'` and `'TURN_OWNED_UNKNOWN'` subsets supply the three separate projections. `START_RESPONSE_UNKNOWN` may be represented only by that explicit state and contributes to UNKNOWN, not delivered/uncertain.
7. ATTEMPTS_ACK_RECEIPTS supplies its same-named projection. Every attempt obligation reference must resolve; every ACK parent attempt must resolve. Sequencing and original timestamps remain in digest inputs.
8. PENDING_RESUME supplies `pending_resume`; every obligation reference must resolve. It never causes dispatch.
9. Aggregate safe rows include scope/store tags before calculating top-level `effect_projection`; recovery class counts and UNKNOWN classes are recomputed from the same rows.

The entire actual closed `cohorts`, `recovery_role_counts` and `effect_projection` value must equal the sealed semantic observation. Any difference is `SEMANTIC_MISMATCH`; there is no partial, main-only, subset or unknown-as-zero PASS.

## 6. Detached-copy SQLite algorithm

### 6.1 Ordered readback sequence

The order is normative and testable:

1. Execute the existing `_load_bundle`, target/effect admission and P1 verification.
2. Execute all existing mapping, `INCOMPLETE`, internal provenance, raw inventory, genesis, canonical provenance, export and closure joins.
3. Validate the fixed contract and sealed semantic observation against payload/final/raw member facts. These are pure JSON/raw checks.
4. Validate the exact CLI path/hash/version and both semantic arguments. No DB has been opened by SQLite before this point.
5. Create one fresh owned `0700` scratch directory inside the new evidence-output directory, with a random unique name. Target/bundle/P1 paths and their subdirectories are forbidden.
6. Snapshot every required original restored DB member, then copy MAIN/WAL/SHM/JOURNAL and every declared durable sidecar to fixed scratch names using no-atime/no-follow/exclusive writes.
7. Verify copied bytes against the raw payload before any CLI DB open. MAIN-only copying is forbidden when WAL/SHM/JOURNAL is declared present.
8. Run fixed queries only on the scratch MAIN copy. All original DB paths remain absent from every SQLite argv.
9. Re-open/hash/stat every original member and repeat raw target inventory/root identity. Require byte, device/inode, mode, size, UID/GID/nlink and atime/mtime/ctime equality with the pre-copy state.
10. Normalize and require exact semantic equality. On any failure, preserve scratch and evidence partials for review; do not return PASS.
11. Build both safe result records, write them no-replace, fsync files and evidence directory and read back exact bytes. Both results are now durable.
12. Only after step 11 remove the one owned scratch hierarchy. Never remove source/restored originals, bundle/P1, provenance, evidence, target or unowned paths. Cleanup failure raises `READBACK_SCRATCH_CLEANUP_FAILED` and preserves whatever scratch remains.
13. Return the already durable public result. No validation or external effect occurs after cleanup.

### 6.2 Copy and custody details

For each original member:

- resolve only through the already validated target/mapping and fixed relative contract path; reject symlink components and non-regular files;
- `lstat`/dirfd-stat before open, open with the existing O_NOATIME/O_NOFOLLOW primitive, `fstat` and require the same object;
- record `(st_dev,st_ino,st_mode,st_uid,st_gid,st_nlink,st_size,st_atime_ns,st_mtime_ns,st_ctime_ns)` and SHA-256;
- create the scratch destination with `O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW`, mode `0600`; stream in existing bounded chunks, fsync and close exactly once;
- use fixed scratch names `main.db`, `main.db-wal`, `main.db-shm`, `main.db-journal`, so SQLite can consume WAL/SHM without touching originals;
- compare copied length/SHA to the raw entry and verify source pre/post-copy identity/timestamps before continuing;
- never use `immutable=1`, URI filenames, backup API, checkpoint, VACUUM, recovery command, journal regeneration or source-side SHM creation;
- copy-side main/WAL/SHM changes are allowed only after copied-byte verification and remain inside scratch.

O_NOATIME denial is a typed refusal, not permission to read with atime updates or repair timestamps with `utime`; O_NOFOLLOW has no fallback.

### 6.3 Minimal direct runner

Use one private helper, not a class/subsystem. Its input is only `(executable, scratch_main_path, query_id, scratch_environment_dir)`; `query_id` indexes the fixed constants.

Argv is exactly:

```text
/usr/bin/sqlite3 -batch -bail -safe -readonly -nofollow -json <scratch>/main.db
```

- `shell=False`; absolute executable; no PATH lookup;
- fixed SQL on stdin, no dot commands and no caller text;
- a minimal sanitized environment (`LC_ALL=C`, `LANG=C`, scratch HOME/history), not the process's credential-bearing environment;
- bounded stdout/stderr of 16 MiB and 30-second timeout per query; terminate a timed-out child and preserve scratch;
- nonzero exit, timeout, malformed/oversized output or signal is `SEMANTIC_ORACLE_FAILED`/`SEMANTIC_OUTPUT_INVALID`;
- do not return raw stderr/stdout in errors or evidence. At most retain their lengths and SHA-256 in the in-memory exception evidence if needed for review;
- executable identity/SHA is checked before version execution and again before DB queries; `--version` must equal the complete pinned string. Wrong path/hash/version is `SQLITE_EXECUTABLE_MISMATCH`/`SQLITE_VERSION_MISMATCH` before any DB open.

`friday_recovery.py` must not import Python `sqlite3`; tests use the locked interpreter's built-in module only to create fixtures. This prevents an accidental library fallback and makes every product-module DB open auditable as the pinned CLI on a copy.

## 7. G4 decision and effect algorithm

`restore_bundle` retains its current structure, with these exact decisions before `INCOMPLETE`:

```text
load and fully verify selected bundle
validate target admission and empty root
validate fixed semantic contract and selected semantic observation
validate effect admission wrapper/hashes
if UNKNOWN_HOLD: refuse LATER_EFFECTS_UNKNOWN
if PROVEN_NO_LATER_EFFECTS:
    require sealed_p1=null and actual selected cut/install proof
    require NO_LATER_CUT/NO_LATER_EFFECTS relation
    require complete reconciliation against selected effect_projection
    mode=STOPPED_FULL
if SEALED_P1_PRESENT:
    fully verify P1 and every full pin/receipt
    validate P1 semantic observation
    require actual same install, parent, cut IDs/hashes and admitted cut order
    if selected=P0:
        require P1.parent_p0=selected and later sequence>P0 sequence
        mode=INSPECTION_ONLY
    if selected=P1:
        require every selected full pin=P1 full pin and same sequence
        mode=STOPPED_FULL
    require complete reconciliation against later P1 effect_projection
require no-replay counters all zero and protected-dependency union exact
only then create INCOMPLETE and run unchanged extraction/genesis/provenance
```

There is no P0-over-P1 code path. Nonempty/second-restore targets still refuse. P0/P1 bytes and seals are never deleted, truncated, renamed or overwritten. Restore/readback do not import product runtime and contain no delivery, ACK, resume, redelivery, START, enable, permit or rollback call. In particular, no possible Source424 write can lead to code-only Core315 rollback/START; this package has no downgrade branch at all.

A successful selected-P0/P1 inspection copy remains `start_eligible=false`; it is not a forward-recovery base. A selected-P1 full restore preserves all post-P0 raw/effect/UNKNOWN facts and also remains stopped. Forward recovery remains a separate future installer operation, not a recovery verb.

## 8. Focused implementation delta

In `scripts/friday_recovery.py`:

1. add stdlib `json`/`subprocess`/`tempfile` (and only narrowly needed helpers) imports; do not import product runtime or Python SQLite;
2. add the fixed contract, query constants and pin constants;
3. add `_validate_semantic_observation(bundle)` for closed expected facts/raw member joins;
4. extend `_validate_effect` only with §4.3–4.4 actual proof/projection joins;
5. retain `_extract_payload`, `_scan`, `_inventory`, `_verify_genesis`, `_provenance`, `_validate_provenance`, `_closure` and their formats without redesign;
6. add private copy/custody/query/projection/evidence helpers in this same file;
7. append semantic work after the existing readback closure joins, leaving all earlier error reasons and descriptor behavior unchanged.

In `tests/test_product_recovery.py`:

1. replace fake `state.db` bytes with temporary synthetic SQLite fixtures created by the locked test interpreter;
2. build semantic expectations from independent fixed test facts, seal them through the existing `write_bundle`, and derive reconciliation from those expected facts;
3. update proof helpers with actual install/cut/sequence fields;
4. retain every existing G2 test, changing only helper data/expected credit labels where necessary;
5. add the matrix below using existing pytest functions, `tmp_path` and `monkeypatch` only.

No changes to `friday_recovery_format.py`, its tests, installer/lifecycle/metadata code, accepted architecture, historical evidence or legacy fixtures are authorized.

## 9. Exact test matrix

All DBs, bundles, targets, exports, evidence and scratch are under `tmp_path`. No legacy fixture search or real path is used. Every semantic negative asserts no final PASS, `start_eligible=false` where a result exists, zero external effects and original custody preservation.

### 9.1 Semantic happy paths and raw custody

| Test | Cases/assertions |
| --- | --- |
| `test_semantic_happy_absent_wal_durable_evidence_and_scratch_cleanup` | Three cohorts, absent WAL/SHM/JOURNAL; full PASS; two exact evidence files; scratch gone; semantic SHA joins |
| `test_semantic_happy_empty_wal` | Zero-length WAL raw entry preserved/classified EMPTY; no WAL-R2 credit |
| `test_semantic_populated_wal_is_preserved_and_projected_without_wal_r2_credit` | Static copied fixture contains committed WAL-only obligation/attempt/UNKNOWN; actual WAL+SHM copied; projection includes WAL-only facts; original main/WAL/SHM bytes unchanged; `wal_r2_credit=false` |
| `test_semantic_copy_preserves_source_identity_bytes_and_all_timestamps` | Before/after dev/inode/mode/size/UID/GID/nlink/atime/mtime/ctime and SHA for every original member; set old atime before snapshot |
| `test_semantic_selected_p0_with_p1_is_inspection_only` | Full semantic PASS, P1 preserved byte-for-byte, no START/forward authority |
| `test_semantic_selected_p1_full_restore_preserves_unknown_and_pending_resume` | STOPPED_FULL; post-P0 obligations, ACK/attempts, separate UNKNOWN and pending resume projections all match |
| `test_raw_g2_compatibility_branch_has_no_sqlite` | Both new args omitted; existing raw outcome; CLI spy call count zero |

The populated-WAL fixture may be produced by committing a temporary synthetic DB, copying its quiet main/WAL/SHM bytes while a test connection keeps them present, closing that fixture writer, and thereafter treating only the static copies as stopped input. It is not a live/product capture and no source is queried during the tested readback.

### 9.2 Required pre-SQLite gates

`test_all_raw_provenance_genesis_failures_precede_sqlite` is parametrized exactly over:

```text
raw_member_drift
extra_target_file
missing_declared_absence
internal_provenance_divergence
external_export_divergence
wrong_restore_id
wrong_recovery_point
wrong_genesis_current
non_null_previous
wrong_genesis_lock_or_CAS
incomplete_marker
stale_target_root
```

Each case supplies both semantic arguments, injects the fault after an otherwise valid restore where applicable, and asserts the existing specific raw/provenance/genesis reason plus `sqlite_calls=0` and `scratch_created=false`.

`test_p1_full_verification_failure_precedes_target_and_sqlite` is parametrized over `corrupt_archive`, `missing_seal`, `wrong_full_verification_receipt`; expected reason is `P1_NOT_SEALED_OR_RETRIEVABLE`, target remains empty and SQLite is never called.

`test_unknown_hold_and_missing_effect_precede_target_and_sqlite` covers `UNKNOWN_HOLD`, `effect_admission=None`, `sealed_p1=None`; existing `LATER_EFFECTS_UNKNOWN`/`EFFECT_ADMISSION_REQUIRED`/`P1_REQUIRED` reasons and empty target are required.

### 9.3 Actual P0/P1 and reconciliation joins

`test_p1_lineage_requires_actual_cut_install_and_full_pins` is parametrized exactly over:

```text
wrong_selected_install
wrong_later_install
different_selected_and_later_install
non_increasing_cut_sequence
same_cut_id_for_p0_and_p1
wrong_selected_cut_hash
wrong_later_cut_hash
wrong_parent
selected_p1_archive_substitution
selected_p1_observed_substitution
selected_p1_seal_substitution
```

Expected reason is `P1_LINEAGE_MISMATCH` before target payload effects. Valid strictly later P0→P1 and equal selected-P1 controls must pass.

`test_reconciliation_joins_later_effect_projection` is parametrized over:

```text
obligations_count
obligations_digest
attempts_ACK_count
attempts_ACK_digest
UNKNOWN_classes
UNKNOWN_digest
pending_resume_digest
protected_dependencies_drop_selected
protected_dependencies_drop_later
selected_point
later_point
reason
```

After each mutation, recompute only the outer `record_sha256` so the test reaches semantic reconciliation validation; all must refuse `EFFECT_RECONCILIATION_INVALID` with empty target.

`test_reconciliation_requires_zero_effects` is parametrized over `new_delivery_attempts`, `new_ACKs`, `new_resume_dispatches`, `new_obligations`; value `1` must refuse. A nonzero pending-resume count with correct digest and zero dispatch counters remains valid.

`test_selected_and_later_protected_dependencies_are_unioned` uses distinct non-secret synthetic protected roles on P0/P1 and proves neither can be omitted or duplicated.

### 9.4 Semantic mismatch and closed-output matrix

`test_semantic_mismatch_fails_closed` builds a validly sealed but wrong expected observation, and is parametrized over:

```text
format_schema_version
format_catalog_digest
format_descriptor
latest_committed_count
latest_committed_digest
occurrences
display_cache
document_artifact_links
route_account_workspace
session_associations
obligations
attempts_ACK_receipts
delivered
uncertain
turn_owned_UNKNOWN
pending_resume
effect_obligations
effect_attempts_ACK
effect_UNKNOWN
effect_pending_resume
recovery_role_counts
```

Reconciliation is generated from the mutated expectation so execution reaches the semantic comparison. Expected reason is `SEMANTIC_MISMATCH`; scratch is preserved and no `readback-result.json` PASS is emitted.

`test_semantic_observation_is_closed` covers exactly `root_extra`, `root_missing`, `cohort_extra`, `cohort_missing`, `format_extra`, `member_extra`, `member_duplicate`, `record_projection_extra`, `effect_projection_extra`, `wrong_contract_sha`, `wrong_point`, `wrong_cut`; all fail before target effects or SQLite.

`test_semantic_oracle_output_is_closed` injects `extra_row_key`, `missing_row_key`, `float_value`, `invalid_digest`, `duplicate_latest_identity`, `out_of_order_rows`, `multiple_format_rows`, `unresolved_route`, `unresolved_attempt`, `unresolved_ACK`, `unresolved_resume`; expected reason is `SEMANTIC_OUTPUT_INVALID` without PASS.

### 9.5 Sidecar/copy/runner failures

`test_sqlite_copy_sidecar_loss_fails_before_cli` uses populated WAL and is parametrized over `omit_MAIN`, `omit_WAL`, `omit_SHM`, `omit_JOURNAL`, `truncate_WAL_copy`, `corrupt_MAIN_copy`; expected `SQLITE_SIDECAR_MISMATCH`/`SQLITE_COPY_FAILED`, no query execution and no main-only credit.

`test_sqlite_source_race_fails_closed` is parametrized over `content`, `inode`, `mode`, `size`, `atime`, `mtime`, `ctime`; the injected before/after difference produces `SQLITE_SOURCE_CUSTODY_CHANGED`, with no timestamp repair.

`test_sqlite_executable_pin` covers `wrong_path`, `wrong_sha256`, `wrong_version`, `changed_identity_before_query`; all fail before DB open. The valid control asserts the complete SHA/version and exact argv flag sequence.

`test_sqlite_cli_faults` is parametrized over `nonzero`, `signal`, `timeout`, `malformed_json`, `oversized_stdout`, `oversized_stderr`; expected typed semantic failure, no raw OS/subprocess exception, preserved scratch and no PASS.

`test_no_arbitrary_sql_or_original_db_path` captures every invocation and asserts: ten fixed query IDs only; exact approved flags; `shell=false`; no original target/bundle/P1 path in argv; no caller-controlled SQL; no Python `sqlite3` connect in recovery.

`test_no_raw_rows_secrets_or_live_paths_in_evidence` embeds canaries in document text, obligation payload and process environment; asserts their absence from both JSON files, returned values and exception evidence. Only safe counts/digests/classes are present.

### 9.6 Durability, cleanup and prohibited effects

`test_failed_semantic_preserves_scratch_and_evidence_has_no_pass` is parametrized over `semantic_mismatch`, `cli_error`, `source_race`; scratch remains owned under evidence output, final PASS result is absent and originals remain unchanged.

`test_durable_result_precedes_cleanup` records the order of file fsync, directory fsync, exact evidence readback and scratch removal. Injected pre-durability failure means zero cleanup; injected cleanup failure means both results were already durable and remaining scratch is preserved.

`test_no_replay_ack_resume_start_delete_or_core315_rollback` uses spies around the synthetic factory and P0/P1 custody, selected-P0 inspection and selected-P1 full cases. Assert no factory/product START, delivery, ACK, resume, permit or rollback method is called; P0/P1 seal/archive bytes and target history remain; no new obligation/attempt/ACK/resume counters appear.

`test_export_failure_internal_only_semantic_readback` extends the accepted export-failure case to semantic mode: internal provenance can pass with `ADMITTED_EXPORT_NOT_PRESENT_INTERNAL_ONLY`, still with no START authority; a supplied divergent export fails before SQLite.

## 10. Joint offline verification command

From `/home/jericho/jericho/Friday_rework`, after separate implementation CONTROL:

```bash
PYTHONDONTWRITEBYTECODE=1 /home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python -B -m pytest -q -p no:cacheprovider -o addopts='' tests/test_product_recovery.py tests/test_product_recovery_format.py tests/test_product_metadata.py
```

Requirements:

- the exact 60 accepted G2 cases and 85 shared G1 cases remain present and pass, in addition to new G3/G4 and unchanged Metadata G1 tests;
- zero warnings, no cache/pyc and no network/venv/toolchain creation;
- verify the shared format and Metadata G1 SHAs remain the accepted pins after the run;
- author results report actual counts/output, not a predicted count; original Sol then performs independent non-author review and reproduction;
- semantic PASS is limited to exact new code/test SHAs, fixed contract and `/usr/bin/sqlite3` pin. It is not locked-3.53.1, WAL-R2, current-generation, operational P0/P1 or real restore credit.

## 11. Explicit non-goals

- No live, VM, DEV, Gateway, manager, systemd, native or integrated execution.
- No real stopped cut, backup/capture, P0/P1 seal, restore, readback, installation or START.
- No search/requalification of the nine legacy fixtures and no real user DB/path/secret access.
- No Metadata G2/normal-or-legacy integration, observed-format producer, compatibility evaluation or release declaration work; Astra owns that separate design.
- No installer/lifecycle API redesign, real genesis implementation, J0/J1 integration, IC2 issuance or held-lock acquisition.
- No arbitrary administrator SQL, raw-row evidence, secret export, source/restored-original SQLite open, main-only PASS or WAL-R2 claim.
- No migration, checkpoint, WAL regeneration, P0-over-P1, P1 deletion/GC, replay, ACK, resume, redelivery, forward verb or post-write Core315 rollback.
- No new recovery verb, CLI/main, service manager, backup framework, adapter family, wrapper subsystem, fixture framework or shared-format rewrite.
- No automatic scratch cleanup before durable results and no cleanup of failed custody, P0/P1 or target.

## 12. Design risks

### P0 — must be closed by implementation and tests

1. **Original DB access or source mutation.** A single original path in SQLite argv or an atime/ctime change invalidates the package. Closed path mapping, O_NOATIME/O_NOFOLLOW copies, pre/post identity+timestamp+hash checks and argv spies are mandatory.
2. **Later-effect loss or replay.** P0-over-P1, P1 deletion, automatic ACK/resume/START or post-write downgrade is forbidden. Actual lineage/reconciliation joins and zero-effect spies must remain pre-effect and fail closed.

### P1 — correctness/credit risks

1. **SQLite version substitution.** 3.46.1 must never be reported as locked 3.53.1. Hash/full-version checks and `SYNTHETIC_G3_G4_SQLITE_3_46_1_ONLY` credit are required. Missing 3.53.1 CLI remains a runtime-equivalence blocker.
2. **Main-only/WAL loss.** Required sidecars must be copied and joined before queries; populated-WAL-only facts must appear in projections. No WAL-R2 or compatibility inference is allowed.
3. **Self-attested lineage/reconciliation.** Relation labels and arbitrary count/digest strings are insufficient. Join install/cut/full pins and every effect count/digest/class to verified bundle observations.
4. **Semantic mismatch or raw error converted to PASS.** Actual closed projection equality is required; all pre-SQLite existing reasons retain precedence and no unknown/partial value becomes zero.
5. **Premature cleanup.** Both safe results must be durable and read back before owned scratch removal; failures before that point preserve scratch.
6. **Sensitive output.** SQL excludes content columns; evidence/errors contain no raw rows, canaries, stderr, SQL or live paths.

### P2 — bounded residual/design debt

1. The synthetic schema proves mechanism, not real FRIDAY format coverage. Real release-specific contracts require separate accepted metadata design and admissions.
2. Ten small CLI calls per cohort favor auditability over performance. Fixed cohort/query/output/time limits prevent this package becoming a general SQL service; optimize only with new evidence.
3. The optional raw-only branch exists solely to preserve accepted G2 tests. Product integration must not expose it as a semantic bypass.
4. The explicit 3.46.1 tool is adequate only for the common synthetic subset after independent acceptance. Any integrated/runtime-equivalent claim remains unverified and blocked without the exact 3.53.1 CLI and separate CONTROL.

## 13. Independent-review finish line

Original Sol should review the exact design SHA and later exact implementation diff, focusing on:

1. no original SQLite path or atime/identity/timestamp mutation;
2. every existing raw/provenance/genesis join before the first SQLite call;
3. fixed safe projections and exact Metadata R2 digest/observed-field compatibility without entering Astra's G2 scope;
4. populated WAL preservation and no WAL-R2 credit;
5. actual P0/P1 install/cut/full-pin lineage and all three dispositions;
6. obligations/attempts/ACK/UNKNOWN/pending-resume/no-replay/protected-dependency reconciliation against the later effect facts;
7. selected-P0 inspection versus selected-P1 full restore and every prohibited effect;
8. durable evidence before scratch cleanup and preservation on failure;
9. explicit 3.46.1 synthetic pin without silent 3.53.1 substitution or invented runtime credit;
10. unchanged shared-format/accepted inputs and no new subsystem.

Only after independent design PASS may a separate CONTROL authorize the bounded offline code/test package. Code implementation, real operations and independent code acceptance are distinct later steps.
