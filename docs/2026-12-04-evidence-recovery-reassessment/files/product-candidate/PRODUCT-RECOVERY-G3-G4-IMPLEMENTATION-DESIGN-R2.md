# FRIDAY Product Recovery G3/G4 — integrated implementation design R2

**Date:** 2026-12-04  
**Status:** AUTHOR INTEGRATED DESIGN ONLY; supersedes R1 for future implementation after focused original-Sol joint review. No implementation or execution CONTROL is granted.  
**Scope:** credential-free synthetic product wire, semantic producer before P0/P1 seal, restored readback, real-format Core315→Source424 fixture contract, strengthened P0/P1/effect reconciliation and post-MIGRATE projection verification. Live/native/integrated/real operations remain separately admitted.

## 0. Integrated decision

R1 established the detached-copy custody, fixed query runner, durable evidence, semantic verifier and G4 reconciliation details. R2 retains those mechanisms and corrects the integration boundary:

1. Recovery owns new product observed-v2/bundle-v3/seal-v3 support in `friday_recovery_format.py` and its tests. Accepted format-only payload/bundle/seal v2 functions and bytes remain unchanged; product v3 is explicit, never an automatic upgrade or fallback.
2. Both `TYPED_INSTALL` and `LEGACY_SOURCE_BINDING` product branches are supported. Legacy P0 followed by typed P1 is joined by stable `instance_id`, not by an operation-specific install ID and never by a fabricated COMMITTED receipt.
3. A semantic **producer** runs on detached stopped-source copies before observed-format/final manifest/archive/seal. It does not require an already sealed semantic observation. Restore readback remains a verifier.
4. One closed `semantic_projection` root in observed v2 carries per-physical-store record/effect facts. Existing logical cohorts repeat raw MAIN/WAL/SHM/JOURNAL rosters per `physical_store_id`. Final v3 binds the same projection through `logical_data.cohort_descriptor_sha256`; there is no second semantic member or digest cycle.
5. Two named constants are allowed in the same recovery module: the R1 toy unit contract and one `CORE315_SOURCE424_REAL_FORMAT_SYNTHETIC_DATA` contract. There is no registry, SQL DSL, universal engine or caller-supplied SQL.
6. The real contract covers exactly four physical DBs and their proposed synthetic logical mappings, fixed real-shaped schema/message/route/ledger queries and the supplied ACK/pending-resume/no-replay ORACLE. Unconfirmed current deployment/generation and uncovered occurrence cases remain scoped HOLD.
7. MIGRATE receives an explicit post-P1 Metadata consumer check of actual target projections against the qualified target declaration and selected-edge expectations. Restore equality proves preservation only. Recovery never performs migration.
8. Host synthetic semantic PASS remains scoped to exact `/usr/bin/sqlite3` 3.46.1. Integrated credit requires a future exact admitted guest executable/full-version/contract pin, independent of the locked target runtime. Absence of a 3.53.1 CLI is not treated as an inherent integrated blocker.

No new subsystem, service, administrative verb, migration runner, plugin framework or trust authority is needed.

## 1. Exact inputs and retained baseline

### 1.1 Design inputs verified for R2

| Input | SHA-256 |
| --- | --- |
| Recovery G3/G4 design R1 | `517d32491e8a7d790d70994e7bb063b0dc4a42093afdacf9da0fe39c582e9044` |
| Astra Metadata/integration R1 | `4385dd9e34254d649ff9f381cc62f184cc070d72fa85c265cfa779284c5f75ee` |
| Core315→Source424 integrated scenario R1 | `609eb15cb2049b22e81b89312bdd744fc75f5577eb564ef3fcbcd8497b0f529b` |
| Real-format synthetic descriptor `IC2-SYNTHETIC-FIXTURE.json` | `8cb63b4df6b23e0f8ee9854d51be04eb7c11f18cfef03e1e94b8b486e1fae05f` |
| Real-format synthetic tar, only three named `cache/schema_columns.json` members read | `8f2e79166030b9e73bc794c86df872d1bafa98f3915ca9a0c253a7e85a1ce065` |
| No-replay `ORACLE.sql` | `8c8001dab349ef32cfb33690a2b6b3410352d451df6fac1ead7bf680326ed4dc` |
| No-replay `SEED.sql` | `b106e6490880de5680739a83ba7073cd6532223e70bd3e85771d52c8ff48a5c7` |
| No-replay `SEEDS.json` | `4afef618ca06a8f1b2a9f05e73ee5131e289e689d778419f68e45619e348b55e` |
| Addressed no-replay `ORACLE-READBACK.txt` | `3c310197256c0660ec9a52cdda2f06c2639ce5cf10af24825402f25abfc33575` |
| Addressed cohort contract | `08751aa6ce9616ee51ca9ff9bd126937624e1cbc56f8f5036b419f03f35d7049` |
| Addressed row-preservation projection | `459e8c1f383274ca995749d04ae2bf31049af66cd14ad3edb0c9f8dfa9deb861` |

The additional JSON/SQL files are static synthetic evidence only. No real user DB, credentials, installed tree or protected source was opened. The tar was not extracted to disk; only its three schema-column JSON members were streamed to the author. The nine legacy fixtures were not searched.

Astra R1 §§2–5 supplies the tagged source member, observed-v2/bundle-v3/seal-v3 baseline, `VerifiedCut`/`VerifiedP0` consumer fields and held-context boundary. Scenario R1 supplies the I0–I7 ordering and native-startup MIGRATE case. Its current primary integrated branch is typed normal Core315 fresh-install baseline without Core315 START; tagged legacy and legacy P0→typed P1 remain mandatory focused offline branches and require separate evidence/control before any legacy DEV handoff. Astra's parallel R2 is not awaited, edited or assumed; any successor requires exact re-pinning.

### 1.2 Accepted architecture/code pins retained

The R1 controlling pins remain normative:

- Integrated R3 `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`;
- Recovery R2 `de332a6fcea100e84ca6a358648311fadcdfa67a952a21ec875e0dd4b92ba808`;
- Metadata R2 `c7bfa169f2fe3fc14057448c22c977a3a52b1fe602be82dfd73b91690283f390`;
- accepted Recovery G2 `c35cb9678f575983633f9421d8ab0fd6bd3c562ea73dde606b832d1e302f3cdb`, tests `428d7273e73bf83613b1198456406c34673be0e911cd195ee810af509f46e881`;
- accepted shared format `8c04b8a985e887aec40dc2f5955959c261b23d833280e670d95f2c69e351f9f3`, tests `aef88850690ee0d1909516fc49bd98a07a2ea88b2994762b44ab8639289e4cd3`;
- Metadata G1 pure implementation `74727228c5bb5906e51e706038f7ab7c5dcad6b82fde0c83a6eed739c542fde8`.

R1 §§5–6 and 9 remain the detailed baseline for the toy schema/query constants, copy custody, runner limits, semantic mismatches, no-replay result fields and original test matrix. Where R2 adds product arguments or replaces `install_id` lineage with `instance_id`, R2 controls. Nothing in the historical R1/result bytes is edited.

### 1.3 Confirmed fixture facts and limits

The real-shaped synthetic inputs confirm:

- four DBs: `state.db`, `profiles/ic2-alpha/state.db`, `profiles/ic2-beta/state.db`, `shared-state.db`;
- root and profile session tables, schema marker 31 and FTS marker 3; root has no occurrence column, both profiles have `messages.display_occurrence_uid TEXT`;
- root `delivery_obligations`, `gateway_routing` and `sessions`; the no-replay seed adds nullable `delivery_obligations.managed_completion_ack TEXT`;
- shared DB hosted-room tables, not evidence for an actual current deployment binding;
- all four fixture WALs are empty, SHM files are fresh idle sidecars and JOURNAL is absent; no combined populated-WAL proof is claimed;
- after the no-replay seed: 5 obligations, sum(attempts)=5, 3 delivered, 1 uncertain, 1 turn-owned UNKNOWN, 1 managed completion ACK;
- exactly one pending-resume route, no active turn token/start, open session and zero obligations for its seeded pending session key;
- the exact seeded ACK and consumed inbound receipt are preserved; neither licenses a new outbound ACK, attempt, obligation or resume.

Current deployment, authoritative current generation, migration/START/write and real P0/P1 remain unproven by those fixtures. Empty-string occurrence UID, compacted duplicate of the same proven UID and tool/receipt-versus-plain-assistant UID cases are explicitly uncovered. They produce scoped `SEMANTIC_SCOPE_HOLD`, never invented identities or generalized PASS.

## 2. Ownership and exact public API

### 2.1 Files

Recovery author owns, only after separate implementation CONTROL:

- `scripts/friday_recovery.py`;
- `scripts/friday_recovery_format.py`;
- `tests/test_product_recovery.py`;
- `tests/test_product_recovery_format.py`.

Metadata author separately owns `scripts/product_metadata.py` and `tests/test_product_metadata.py`, including observed-v2 validation and the post-MIGRATE consumer. Installer/lifecycle authors separately own their coordinator, receipt/held-context and affected tests. This design implements none of their code.

### 2.2 Shared format: old API stable, new product API explicit

Keep these accepted functions and their v2 behavior byte-compatible:

```python
inventory_roots(...)
validate_payload_manifest(...)
validate_final_manifest(...)
build_final_manifest(...)
write_bundle(...)
verify_bundle(...)
```

Add:

```python
def build_product_final_manifest(
    payload, observed_bytes, source_member_bytes, *,
    semantic_contract_sha256, source_cut, release_selection, logical_data,
    protected_roles=(), historical_live=None,
):
    ...

def write_product_bundle(
    directory, payload, observed_bytes, source_member_bytes, *,
    semantic_contract_sha256, source_cut, release_selection, logical_data,
    protected_roles=(), historical_live=None,
):
    ...

def verify_product_bundle(directory):
    ...
```

`verify_product_bundle` returns the accepted verification fields plus closed product fields:

```text
format_version=3
source_binding,source_binding_sha256,source_observation_id
semantic_contract_sha256,cohort_effect_projection_sha256
```

Raw format verification does not assign current/install authority. Recovery later adds `instance_id,op_id,attempt_id` only after the Metadata `VerifiedCut`/validated-source-member join. Old `verify_bundle` never accepts product v3 as format-only v2; product code never falls back to old verification after a v3 error.

### 2.3 Recovery producer/verifier API

Keep `restore_bundle` and `export_restore_record` signatures unchanged. Extend readback only for explicit semantic operation:

```python
def readback_bundle(*, bundle, target, target_admission, effect_admission,
                    genesis_factory, external_record=None,
                    semantic_contract=None, sqlite_executable=None,
                    evidence_output=None):
    ...
```

- All three new arguments are `None` only for the accepted G2 compatibility tests and its raw-only result.
- Future product backup/readback commands always supply all three.
- Exactly one/two omitted is `SEMANTIC_CONFIGURATION_INVALID` before scratch or SQLite.
- `semantic_contract` must equal one of the two named constants by canonical bytes; arbitrary dictionaries/query text are rejected.

Add the producer and product-point functions:

```python
def copy_stopped_source(*, lease, staged, custody, semantic_contract,
                        sqlite_executable):
    ...

def observe_stopped_source(*, lease, copied, observed_store_bindings):
    ...

def seal_stopped_point(*, lease, copied, cut_facts, second,
                       observed_bytes, source_member_bytes):
    ...

def verify_point_for_upgrade(*, lease, expected, staged, custody):
    ...

def verify_post_migrate_point(*, point, migration_decision,
                              target_declaration):
    ...
```

`copy_stopped_source` returns an opaque in-process `CopiedSource`; `observe_stopped_source` returns closed `VerifiedCutFacts`; `seal_stopped_point` returns `VerifiedPoint`; `verify_point_for_upgrade` returns `VerifiedP0` only for a fully joined upgrade-eligible P0. These are not JSON flags that create authority. Their paths/descriptors remain protected in-process custody and are not emitted into semantic evidence.

`verify_post_migrate_point` calls the Metadata seam in §10 and returns `VerifiedMigrationReadback`; it has no START or migration effect.

### 2.4 One private runner

Both producer and readback call the same private `_run_fixed_sqlite_query(executable, scratch_main_path, contract, query_id, scratch_environment_dir)`. `query_id` is resolved only inside the selected named contract. There is no public SQL runner, runner class, callback registry or executable search.

## 3. Product observed/final/seal wire

### 3.1 Observed v2

Product `metadata/observed-format.json` is `friday.product.backup-observed-format.v2`. It has Metadata R2 §4.6 fields, Astra R1 `source_observation_id` and `source_binding`, and the single additional root field `semantic_projection` defined in §5. It does **not** contain the R1 synthetic-only root aliases `recovery_point_id` or `payload_manifest_sha256`, nor `synthetic_metadata_test_double`.

The crosswalk is:

```text
backup_id = payload.recovery_point_id
backup_operation_id = payload.backup_operation_id
backup_payload_manifest_sha256 = SHA256(exact payload bytes)
cut_id = payload.source_cut_id = final.source_cut.cut_id
source_observation_id = staged/second/final source_cut observation ID
```

`source_binding` is exactly one closed branch:

```text
TYPED_INSTALL {
  kind=TYPED_INSTALL
  runtime_install_receipt_sha256=RawSha
  legacy_source_binding_sha256=NOT_APPLICABLE
}
selected member=metadata/runtime-install-receipt.json

LEGACY_SOURCE_BINDING {
  kind=LEGACY_SOURCE_BINDING
  runtime_install_receipt_sha256=NOT_APPLICABLE_LEGACY_SOURCE_BINDING
  legacy_source_binding_sha256=RawSha
  legacy_source_binding_member=metadata/legacy-source-binding.json
}
selected member=metadata/legacy-source-binding.json
```

Normal `install_binding` retains R2's runtime receipt field and requires OBSERVED equality with the tag. Legacy `install_binding` omits only that runtime receipt field; the other R2 fields remain closed. Branch absence never chooses legacy. Marker bytes remain evidence, not a receipt.

### 3.2 Exact member roster

```text
<bundle>/
  payload-manifest.json              # accepted payload v2
  manifest.json                      # product bundle v3
  archive.tar
  seal.json                          # product seal v3, external to archive
  metadata/
    observed-format.json             # product observed v2
    runtime-install-receipt.json     # TYPED_INSTALL only
    legacy-source-binding.json       # LEGACY_SOURCE_BINDING only
```

Exactly one source member exists. The other is forbidden in both directory and archive. The archive contains exact copies of payload/observed/final and selected source member plus every payload member. `semantic_projection` is inside observed bytes; no additional semantic file or seal is allowed.

### 3.3 Final bundle v3

Exact fields:

```text
schema=friday.product-backup-bundle.v3
recovery_point_id,backup_operation_id,payload_manifest_sha256
observed_format_sha256
source_binding                         # exact same closed object as observed
semantic_contract_sha256
source_cut={
  cut_id,cut_sha256,point_kind,stopped_at,
  source_live_observation_sha256,writer_exclusion_sha256,
  source_observation_id
}
parent_p0
release_selection={current,previous,journal_referenced[]}
logical_data={cohort_descriptor_sha256,generation_declaration_sha256}
protected_roles[],historical_live
```

`cohort_descriptor_sha256 = D(closed semantic cohort/effect projection in §5)` and is returned as `cohort_effect_projection_sha256`. `generation_declaration_sha256` refers to the separately qualified declaration; neither field is computed from SQLite generation-like values.

Release pins are typed:

```text
OBSERVED {status=OBSERVED,release_id=opaque ReleaseId,manifest_sha256=RawSha}
UNKNOWN  {status=UNKNOWN,release_id=null,manifest_sha256=null}
```

`current` may be UNKNOWN for sealable historical custody but dependent upgrade/IC2 remains HOLD. `previous` is null or a typed pin; `journal_referenced[]` contains only OBSERVED pins. Format validates nonempty bounded ASCII opaque IDs and rejects SHA-only assumptions/path impersonation; the installer/Metadata `ValidatedReleaseFamily` must separately prove `release_id_valid` and exact family membership. No fake SHA release ID is manufactured.

### 3.4 Seal v3 and acyclic closure

Exact seal fields are accepted seal v2 minus `runtime_install_receipt_sha256`:

```text
schema=friday.product-backup-seal.v3
recovery_point_id,backup_operation_id,source_cut_id,point_kind,parent_p0
payload_manifest_sha256,observed_format_sha256,manifest_sha256
archive_sha256,archive_bytes,payload_entries,payload_bytes
```

The raw manifest SHA binds the tag/source observation; archive SHA binds the selected member and exact roster. There is no second source seal.

```text
raw stopped source + staged observation
  -> protected raw payload + payload manifest
  -> detached semantic facts (no final refs)
  -> second same-cut observation
  -> final legacy binding only for legacy (no observed/final/archive/seal/IC2 refs)
  -> observed v2 -> observed_format_sha256
  -> final v3 -> manifest_sha256
  -> archive -> archive_sha256
  -> external seal v3 -> full product verification -> IC2 or custody
```

Observed/payload/legacy/semantic records reject `manifest_sha256`, `archive_sha256`, `seal_sha256`, future IC2/J1 refs and self-digest fields recursively. Final v3 never appears in legacy binding. The old v2 readers and their accepted acyclic behavior remain separate.

### 3.5 Release-byte retrievability after SOURCE loss

For this minimal package every OBSERVED `release_selection.current`, `previous` and `journal_referenced[]` release must have its complete immutable artifact tree in archive payload, not only a reference back to mutable/old S. Use fixed payload root IDs:

```text
release-current
release-previous                 # when previous is OBSERVED
release-journal-0001,...         # exact journal_referenced array order
```

Those roots use `RELEASE_CONTENT` comparison and are full manifest-verified trees supplied by the installer's `ValidatedReleaseFamily`. Product seal/verify checks the deterministic pin↔root mapping and exact artifact manifest/tree through the existing installer/Metadata consumer seam; Recovery does not reimplement release policy. UNKNOWN historical current has no fabricated root/pin and remains dependent-upgrade HOLD.

Before fresh-filesystem restore with SOURCE offline, `_load_product_bundle` and target admission must prove every required release tree retrievable from archive and its full manifest join. A missing member/tree, wrong opaque ID/manifest SHA or dependency on an old S path is `BUNDLE_NOT_VERIFIED`/`PROTECTED_CUSTODY_REQUIRED` before target payload effect. This chooses the scenario's archive option and deliberately adds no external content-addressed storage subsystem; a future external CUSTODY alternative requires separate exact design.

## 4. Semantic producer before seal

### 4.1 `copy_stopped_source`

Inputs are a real held context, staged stopped observation, new owned custody target, one named contract and pinned executable. The function:

1. validates `instance_id,op_id,attempt_id,boot_id,manager_epoch,cut_id,source_observation_id`, STOPPED_FENCED, complete writer roster, non-null roots/locks/CAS and first readback;
2. requires `lease.acquisition_mode=INTEGRATED_HELD|STANDALONE_OWNED` and actual live held descriptors compatible with that mode; serialized JSON is not a lock;
3. inventories/copies the complete admitted raw layout into new custody, including all physical DB MAIN/WAL/SHM/JOURNAL/durable sidecars and proven absences;
4. builds payload v2 and its raw SHA before semantic descriptor/final manifest;
5. creates separate fresh semantic scratch and runs §7/§8 fixed projections only on detached copies;
6. rechecks every source identity/hash/mode/size/atime/mtime/ctime and held lease;
7. returns `CopiedSource` with point/backup/cut/observation IDs, payload manifest/SHA, protected roster SHA, first readback, fixed semantic projection and owned scratch/custody handles.

Raw payload is retained from the first protected copy; semantic scratch is never archived as a substitute. Failure leaves unsealed owned custody and no P0/P1 credit.

### 4.2 `observe_stopped_source`

This is a pure join over `CopiedSource` and `observed_store_bindings`; it does not reopen SQLite and does not require any sealed observation. It returns:

```text
VerifiedCutFacts {
  recovery_point_id,backup_operation_id,source_observation_id,cut_id,
  instance_id,op_id,attempt_id,payload_manifest_sha256,
  first_readback_sha256,protected_member_roster_sha256,
  semantic_contract_sha256,cohort_effect_projection_sha256,
  physical_stores[],effect_projection,
  observed_store_bindings[]
}
```

Each observed store binding is:

```text
{store_kind,release_id,generation_id,evidence_sha256,physical_store_ids[]}
```

It comes from exact same-cut typed receipt/legacy binding plus qualified declaration, never from `schema_version`, FTS, trigger SQL, `state_meta.db_file_generation`, `store_instance_id`, fixture generation or timestamps. The staged pre-copy source identity contains no future semantic facts. `observe_stopped_source` checks only that the externally proven bindings cover the fixed physical roster uniquely; it does not create them.

### 4.3 Second observation and `seal_stopped_point`

The existing coordinator obtains the second full same-cut observation while the same fence remains held. For legacy it then finalizes `friday.product.legacy-source-binding.v1` with staged/first/second hashes and Astra R1's exact keys. That binding has no future semantic/descriptor/final/archive/seal digest.

`seal_stopped_point`:

1. revalidates lease and copied raw/semantic custody;
2. compares first/second complete scope, identities, content/proven absence, non-null current/root/lock/CAS, boot/epoch and writer roster; drift is `SOURCE_CUT_DRIFT`;
3. constructs `VerifiedCut` from copied facts, second readback and same-cut proof;
4. calls Metadata `validate_observed_format_g2(raw=observed_bytes,cut=verified_cut,source_member=pinned_member)`;
5. requires observed semantic fields to equal `CopiedSource` facts exactly and source tag/member bytes to match;
6. calls `write_product_bundle`, then `verify_product_bundle` from a fresh descriptor/read path while retaining/rebinding the same held context;
7. publishes the existing backup `verify` result as a new durable no-replace `custody.verification_output`, fsyncs its file+parent and reads it back;
8. only after that durable verification result removes the producer's owned semantic scratch; failure preserves remaining scratch and all raw custody;
9. returns `VerifiedPoint` only after exact semantic and full member retrievability.

```text
VerifiedPoint {
  point={recovery_point_id,payload_manifest_sha256,manifest_sha256,
         archive_sha256,seal_sha256,cut_id},
  instance_id,op_id,attempt_id,backup_operation_id,source_observation_id,
  observed_format_sha256,source_binding_sha256,same_cut_proof_sha256,
  cohort_effect_projection_sha256,verification_receipt_sha256,
  source_member_kind,semantic_contract_sha256,source_cut_sequence
}
```

A historically UNKNOWN release can produce sealed custody but not upgrade-eligible `VerifiedP0`. `verify_point_for_upgrade` rechecks exact expected point and held source context without recapture; Metadata still decides IC2. No H/stage/retire/permit/START effect occurs in any function.

Private `_load_product_bundle` has two explicit consumers of the same verified bytes: `SEALED_HISTORICAL` for restore/readback/P1 after source offline and `UPGRADE_CURRENT` for `verify_point_for_upgrade`. Both validate closed observed semantics through Metadata against a `VerifiedCut` reconstructed from sealed first/second/same-cut evidence. Only UPGRADE_CURRENT additionally requires the live held context/current-generation admission. Restore never pretends that a sealed historical cut is a fresh current observation.

### 4.4 Integrated versus standalone

Integrated mode borrows the coordinator's existing OFD/context and never acquires/releases/reacquires a second flock. Standalone ordinary backup acquires stable admission before STOP and actual writer locks only after clean stop, then owns the fence through second readback/seal. Both call the same producer functions but cannot mix acquisition modes, source identities, clocks or evidence. Loss of continuity is HOLD, never replay.

## 5. One joint semantic projection in observed v2

### 5.1 Recommended concrete joint contract

Adopt exactly one additional observed root field, not a new bundle member:

```text
semantic_projection={
  schema=friday.product-recovery-semantic-projection.v1,
  contract_id,contract_sha256,
  physical_stores[],
  effect_projection
}
```

Each physical store is closed and sorted by `physical_store_id`:

```text
physical_store_id
role_id
main_path                           # fixed contract-relative path, never live absolute
logical_cohorts[]={scope_class,store_kind}
format_projection                   # exact Metadata R2 closed shape
format_descriptor_sha256=D(format_projection)
record_projection                   # contract-specific closed safe counts/digests
```

Each existing logical `cohorts[]` entry remains R2-shaped except that every `source_backup_members[]` item gains one required key:

```text
physical_store_id
member_class=MAIN|WAL|SHM|JOURNAL|declared durable sidecar
presence=PRESENT|ABSENT|UNKNOWN
raw_digest=ObservedDigest|MemberDigest
observation_class=RAW_PAYLOAD
```

There is exactly one entry per `(physical_store_id,member_class)` for each mapped logical cohort. If one physical DB closes three logical cohorts, its raw roster is repeated in all three and must be identical. If two profile DBs close one logical PROFILE/SESSION_STATE cohort, both complete rosters are present; representative-only observation is invalid.

`equivalent_store_count` equals the number of distinct physical IDs for that logical key. Every physical/logical mapping is unique and closed in both directions. For an OBSERVED logical cohort all mapped physical format projections must equal the logical projection; divergence becomes PARTIAL/UNKNOWN and blocks product P0/P1 semantic seal rather than choosing a representative.

### 5.2 Fixed effect facts and digest closure

`effect_projection` is the R1 closed safe aggregate:

```text
obligations=DigestCount
attempts_ACK_receipts=DigestCount
UNKNOWN_classes={classes[],sha256=D(classes)}
pending_resume=DigestCount
```

`recovery_role_counts` remains in its Metadata R2 root location and must equal counts derived from the same physical/effect rows. `D` is accepted Metadata canonical safe digest. Digest inputs contain fixed safe normalized rows tagged by physical/logical cohort, including original timestamps converted to canonical text, but public observed/evidence values contain only counts/classes/digests.

```text
semantic_cohort_effect_value={
  physical_stores,
  logical_cohorts_with_physical_raw_rosters,
  recovery_role_counts,
  effect_projection
}
cohort_descriptor_sha256=D(semantic_cohort_effect_value)
```

Observed v2 binds the value directly; final v3 repeats only its digest. Metadata raw validation, Recovery producer, archive verification and restore readback therefore check the same facts. There is no `semantic_observation` test-double root in product v2, no separate semantic member, no self-hash and no final/observed cycle.

### 5.3 Concrete joint decision required

Original Sol is asked to accept this exact v2 extension: root `semantic_projection` plus `physical_store_id` in each logical raw member, with final v3 `cohort_descriptor_sha256` as the single projection join. If rejected, product v3 semantic seal is HOLD; the R1 toy unit contract and old format-only v2 remain usable only in their existing synthetic scopes. No alternate wire should be implemented in parallel.

## 6. Two named contracts, no framework

### 6.1 Toy unit contract

`SYNTHETIC_G3_FIXED_V1` retains R1's three-DB toy schema, ten query IDs (`FORMAT`, `SCHEMA_OBJECTS`, `SCHEMA_COLUMNS`, `LATEST_COMMITTED`, `OCCURRENCES_CACHE_ARTIFACTS`, `ROUTES`, `SESSIONS`, `OBLIGATIONS`, `ATTEMPTS_ACK_RECEIPTS`, `PENDING_RESUME`), fixed normalization and test expectations exactly as detailed in R1 §5. It is a unit contract only and is never advertised as Core315/Source424 coverage.

### 6.2 Real-format contract identity

The second constant is exactly:

```text
schema=friday.product-recovery-semantic-contract.v1
contract_id=CORE315_SOURCE424_REAL_FORMAT_SYNTHETIC_DATA
query_set=CORE315_SOURCE424_REAL_FORMAT_SYNTHETIC_DATA_V1
fixture_descriptor_sha256=8cb63b4df6b23e0f8ee9854d51be04eb7c11f18cfef03e1e94b8b486e1fae05f
fixture_tar_sha256=8f2e79166030b9e73bc794c86df872d1bafa98f3915ca9a0c253a7e85a1ce065
oracle_sha256=8c8001dab349ef32cfb33690a2b6b3410352d451df6fac1ead7bf680326ed4dc
seed_sha256=b106e6490880de5680739a83ba7073cd6532223e70bd3e85771d52c8ff48a5c7
seeds_sha256=4afef618ca06a8f1b2a9f05e73ee5131e289e689d778419f68e45619e348b55e
physical_stores=[four fixed entries below]
coverage=[fixed covered/HOLD class list]
```

Only direct `if contract_id == toy` / `elif contract_id == real` selection is allowed. A third contract requires a new accepted design; a runtime registry is forbidden.

## 7. Exact real-format synthetic contract

### 7.1 Fixed physical/logical roster

The recommended synthetic mapping is:

| physical_store_id | Fixed main path | Logical cohort mappings |
| --- | --- | --- |
| `ic2-global` | `state.db` | `(GLOBAL,SESSION_STATE)`, `(GLOBAL,ROUTE_LEDGER)`, `(GLOBAL,DELIVERY_LEDGER)` |
| `ic2-alpha` | `profiles/ic2-alpha/state.db` | `(PROFILE,SESSION_STATE)` |
| `ic2-beta` | `profiles/ic2-beta/state.db` | `(PROFILE,SESSION_STATE)` |
| `ic2-shared` | `shared-state.db` | `(SHARED,SESSION_STATE)` |

This is an explicit fixture contract, not a claim about actual deployment correspondence. Root demonstrates one physical store closing three logical cohorts; alpha+beta demonstrate two physical stores closing one logical cohort. Every logical mapping repeats the full raw roster. The shared mapping is part of the single joint-review contract in §5.3; if Metadata rejects it, only that SHARED current-cohort claim is HOLD and no full product current PASS is emitted. No extra `SHARED_STATE` alias is invented.

Every physical store has fixed sibling names `<main>-wal`, `<main>-shm`, `<main>-journal`. Base fixture expectations are EMPTY/PRESENT/ABSENT respectively. The no-replay root adds the receipt file `telegram_update_receipts_910800001.json` as a fixed raw role; its consumed update map is normalized to count/digest and is not an outbound ACK.

### 7.2 Common fixed queries

Every query is prefixed with:

```sql
PRAGMA query_only=ON;
PRAGMA temp_store=MEMORY;
PRAGMA trusted_schema=OFF;
```

Common query IDs:

```sql
-- INTEGRITY
SELECT * FROM pragma_integrity_check;

-- FOREIGN_KEYS
SELECT * FROM pragma_foreign_key_check;

-- SCHEMA_OBJECTS
SELECT type AS object_type,name AS object_name,tbl_name AS table_name
FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'
ORDER BY type,name,tbl_name;

-- SCHEMA_COLUMNS
SELECT m.name AS table_name,p.cid AS column_id,p.name AS column_name,
       p.type AS declared_type,p."notnull" AS not_null,p.pk AS primary_key
FROM sqlite_schema AS m JOIN pragma_table_xinfo(m.name) AS p
WHERE m.type='table' AND m.name NOT LIKE 'sqlite_%'
ORDER BY m.name,p.cid;

-- TRIGGER_DEFINITIONS (DDL only; public output is digest/class)
SELECT name,tbl_name,sql FROM sqlite_schema
WHERE type='trigger' ORDER BY name,tbl_name,sql;

-- SCHEMA_VERSION
SELECT version FROM schema_version;

-- STATE_META_SAFE (values only enter internal safe digest, never generation binding)
SELECT key,value FROM state_meta
WHERE key IN ('db_file_generation','fts_storage_version','last_auto_prune',
              'message_uid_backfill','store_created_at_utc','store_instance_id')
ORDER BY key,value;
```

INTEGRITY must be exactly one `ok`; FOREIGN_KEYS must be empty. `SCHEMA_VERSION` and `STATE_META_SAFE` are absent for `ic2-shared` by contract, not silently zero. Root/profiles require marker 31 and FTS marker 3. Format classes include occurrence column, exact trigger SHA/class and managed-ACK column state; they do not imply release generation.

Fixed `TABLE_COUNT_<name>` queries are static `SELECT count(*) AS row_count FROM <allowed_table>` constants for the descriptor roster. Session DB table names are exactly those listed in `IC2-SYNTHETIC-FIXTURE.json`; shared names are exactly `hosted_room_events`, `hosted_room_legacy_imports`, `hosted_room_links`, `hosted_room_peer_reservations`, `hosted_room_policy_cursors`, `hosted_room_policy_events`, `hosted_room_policy_publications`, `hosted_room_policy_threads`, `hosted_room_policy_transcript`, `hosted_room_policy_transcript_state`, `hosted_room_policy_watermarks`, `hosted_room_remote_runs`, `hosted_room_retired_ids`, `hosted_room_revoked_grants`, `hosted_rooms`. Extra ordinary tables fail schema closure; SQLite internal shadow tables are compared through the fixed schema/catalog projection, not ignored arbitrarily.

### 7.3 Safe real message/session projections

Root uses `MESSAGE_SAFE_ROWS_LEGACY`; profiles use `MESSAGE_SAFE_ROWS_OCCURRENCE`. Neither selects document content, API payloads, reasoning, credentials, cwd, origin JSON or billing fields into output.

```sql
-- MESSAGE_SAFE_ROWS_LEGACY
SELECT id,session_id,role,CAST(timestamp AS TEXT) AS timestamp_text,
       active,compacted,display_order,hex(display_identity) AS identity_hex,
       display_kind,message_uid,tool_call_uid,tool_name,
       'COLUMN_ABSENT' AS occurrence_class,
       NULL AS display_occurrence_uid
FROM messages ORDER BY session_id,id;

-- MESSAGE_SAFE_ROWS_OCCURRENCE
SELECT id,session_id,role,CAST(timestamp AS TEXT) AS timestamp_text,
       active,compacted,display_order,hex(display_identity) AS identity_hex,
       display_kind,message_uid,tool_call_uid,tool_name,
       CASE WHEN display_occurrence_uid IS NULL THEN 'NULL'
            WHEN display_occurrence_uid='' THEN 'EMPTY_UNCOVERED'
            WHEN display_occurrence_uid=message_uid THEN 'SELF'
            ELSE 'NON_SELF' END AS occurrence_class,
       display_occurrence_uid
FROM messages ORDER BY session_id,id;
```

Public record projections store `DigestCount` only. Raw IDs/UIDs are transient safe-normalization inputs. `EMPTY_UNCOVERED`, a tool/receipt row requiring plain-assistant UID interpretation, or an ambiguous compacted duplicate of one proven UID causes scoped HOLD. No occurrence identity is inferred for NULL/non-self/legacy rows beyond the accepted legacy tuple fallback.

Two fixed `DISPLAY_GROUPS_*` queries use the same selected real columns and this normalization:

- consider rows with non-null `display_order`;
- for SELF with nonempty UID equal to `message_uid`, partition by `(session_id,proven_uid)`;
- otherwise partition by `(session_id,role,content,timestamp)` internally, without outputting content;
- output only `session_id,group_class,row_count,compacted_rows,ordered_member_ids,representative_id,display_order,identity_hex`;
- representative is `active DESC,id ASC` within the group; output is sorted by `(session_id,display_order,representative_id)`;
- SQL window/grouping is a fixed constant for each schema variant, not generated from discovered columns.

The implementation must use the following exact grouped shape (the legacy variant replaces the normalized UID expressions with constant `LEGACY_TUPLE`/NULL):

```sql
WITH normalized AS (
  SELECT id,session_id,role,content,timestamp,active,compacted,
         display_order,display_identity,message_uid,
         CASE WHEN display_occurrence_uid IS NOT NULL
                   AND display_occurrence_uid<>''
                   AND display_occurrence_uid=message_uid
              THEN 'PROVEN_UID'
              WHEN display_occurrence_uid='' THEN 'EMPTY_UNCOVERED'
              ELSE 'LEGACY_TUPLE' END AS group_class,
         CASE WHEN display_occurrence_uid IS NOT NULL
                   AND display_occurrence_uid<>''
                   AND display_occurrence_uid=message_uid
              THEN display_occurrence_uid ELSE NULL END AS proven_uid
  FROM messages WHERE display_order IS NOT NULL
),
grouped AS (
  SELECT session_id,group_class,proven_uid,role,content,timestamp,
         count(*) AS row_count,sum(compacted) AS compacted_rows,
         group_concat(id ORDER BY id) AS member_ids
  FROM normalized
  GROUP BY session_id,group_class,proven_uid,role,content,timestamp
),
ranked AS (
  SELECT g.*,n.id,n.active,n.display_order,
         hex(n.display_identity) AS identity_hex,
         row_number() OVER (
           PARTITION BY g.session_id,g.group_class,g.proven_uid,
                        g.role,g.content,g.timestamp
           ORDER BY n.active DESC,n.id ASC
         ) AS representative_rank
  FROM grouped AS g
  JOIN normalized AS n
    ON n.session_id=g.session_id AND n.group_class=g.group_class
   AND n.proven_uid IS g.proven_uid AND n.role=g.role
   AND n.content IS g.content AND n.timestamp=g.timestamp
)
SELECT session_id,group_class,row_count,compacted_rows,member_ids,
       id AS representative_id,display_order,identity_hex
FROM ranked WHERE representative_rank=1
ORDER BY session_id,display_order,representative_id;
```

`SESSION_SAFE_ROWS` selects only `id,session_key,source,created_source,chat_type,transport_profile,profile_name,archived,hidden` and canonical text forms of `started_at,last_activity_at,ended_at`, ordered by ID. `ROUTE_SAFE_ROWS` selects `scope,session_key,CAST(updated_at AS TEXT)` plus fixed boolean/class JSON extracts for `resume_pending,suspended,expiry_finalized`, session ID and active-turn presence, ordered by scope/session key. Public output is count/digest only.

Covered fixture occurrence oracles include legacy no-column, target distinct equal text/time, NULL/non-self fallback and transitional stale keys. Source alpha's stale stored grouping and the post-MIGRATE expected target projection are different records; neither is substituted for the other.

### 7.4 Exact no-replay ORACLE allowlist

These queries are fixed adaptations of supplied `ORACLE.sql`; all row values enter only internal canonical safe digests:

```sql
-- OBLIGATION_TOTALS
SELECT count(*) AS obligations,coalesce(sum(attempts),0) AS attempts,
       coalesce(sum(state='delivered'),0) AS delivered,
       coalesce(sum(state='uncertain'),0) AS uncertain,
       coalesce(sum(state='uncertain_turn_owned'),0) AS turn_owned_unknown,
       coalesce(sum(managed_completion_ack IS NOT NULL),0) AS managed_acks
FROM delivery_obligations;

-- MANAGED_ACK_ROWS
SELECT obligation_id,session_key,state,attempts,owner_started_at,
       json_extract(managed_completion_ack,'$.completion_ref') AS completion_ref,
       json_extract(managed_completion_ack,'$.bot_user_id') AS bot_user_id,
       json_extract(managed_completion_ack,'$.message_ids[0]') AS first_message_id,
       json_array_length(managed_completion_ack,'$.message_ids') AS message_id_count
FROM delivery_obligations
WHERE managed_completion_ack IS NOT NULL ORDER BY obligation_id;

-- PENDING_ROUTE_ROWS
SELECT r.scope,r.session_key,s.id,
       json_extract(r.entry_json,'$.resume_pending') AS resume_pending,
       json_extract(r.entry_json,'$.suspended') AS suspended,
       json_extract(r.entry_json,'$.resume_reason') AS resume_reason,
       json_extract(r.entry_json,'$.last_resume_marked_at') AS last_resume_marked_at,
       json_extract(r.entry_json,'$.transport_profile') AS transport_profile,
       json_extract(r.entry_json,'$.origin.user_id') AS origin_user_id,
       json_extract(r.entry_json,'$.active_turn_token') IS NULL AS no_active_token,
       json_extract(r.entry_json,'$.active_turn_started_at') IS NULL AS no_active_start,
       s.ended_at IS NULL AS session_open
FROM gateway_routing AS r
JOIN sessions AS s
  ON s.id=json_extract(r.entry_json,'$.session_id')
 AND s.session_key=r.session_key
WHERE json_extract(r.entry_json,'$.resume_pending')=1
ORDER BY r.scope,r.session_key;

-- PENDING_ROUTE_OBLIGATIONS (exact synthetic contract key)
SELECT count(*) AS obligation_count FROM delivery_obligations
WHERE session_key='agent:main:telegram:dm:910810303';

-- DURABLE_ATTEMPT_ROSTER
SELECT obligation_id,state,attempts
FROM delivery_obligations ORDER BY obligation_id;
```

For the supplied seeded fixture the normalized expected facts are exactly `(5,5,3,1,1,1)`, one managed ACK, one pending route, zero pending-route obligations and the exact five-row attempt roster. `effect_projection.obligations.count=5`; `attempts_ACK_receipts.count=6` (five attempts plus one managed ACK); UNKNOWN classes are `DELIVERY_UNCERTAIN` and `TURN_OWNED_UNKNOWN`; pending-resume count is one. The consumed inbound receipt projection has one update and remains separate from managed outbound ACK.

Before/after comparisons for P0/P1 are against each point's own sealed projection. No static ORACLE output is treated as current production evidence. Any dropped ACK, incremented attempts, cleared pending route, new obligation for the pending key or consumed-receipt drift is `SEMANTIC_MISMATCH`/`EFFECT_RECONCILIATION_INVALID`; no dispatch occurs.

### 7.5 Shared store and raw non-DB roles

`ic2-shared` uses only fixed INTEGRITY/FOREIGN_KEYS/schema/trigger/table-count queries and raw workspace/artifact/effect roles. It does not acquire fabricated session/message columns. Shared table count/digest coverage is sufficient for this synthetic fixture's unchanged hosted-room state; a migration edge requiring hosted-room row transformation without a qualified expected projection is HOLD.

Workspaces, document/artifact links, caches, `gateway_state.json` and the inbound consumed receipt are joined by fixed raw role mappings and safe count/digest normalization. Protected install state remains custody-only; no credential/provider bytes or secret values enter semantic output.

### 7.6 Exact closed real `record_projection` and fixture oracles

The real contract uses exactly three physical record shapes. Every field is a `DigestCount`; an absent table/capability is not emitted as an OBSERVED zero.

Root `ic2-global`:

```text
messages,display_groups,sessions,routes,table_counts,raw_roles,
obligations,attempts_ACK_receipts,managed_ACKs,
delivered,uncertain,turn_owned_UNKNOWN,pending_resume,consumed_receipts
```

Each profile `ic2-alpha`/`ic2-beta`:

```text
messages,display_groups,sessions,routes,table_counts,raw_roles
```

Shared `ic2-shared`:

```text
table_counts,raw_roles
```

`table_counts` digests the fixed `{table_name,row_count}` roster. `raw_roles` digests fixed relative workspace/cache/artifact/receipt roles and raw SHA values; it proves their preservation, not an unconfirmed foreign-key relationship. `consumed_receipts` digests the closed inbound update map. `managed_ACKs` digests the fixed ACK rows including `owner_started_at`; `pending_resume` digests the fixed pending-route rows including original route timestamps.

For the real fixture `attempts_ACK_receipts.sha256` is `D({attempt_roster,managed_ACK_rows})` and count is `sum(attempts)+len(managed_ACK_rows)=6`. The supplied schema has an aggregate attempts counter, not a per-attempt history table. Recovery must not invent per-attempt IDs/timestamps. Any consumer requiring per-attempt original timestamps beyond the confirmed roster/ACK fields receives scoped `SEMANTIC_SCOPE_HOLD`; aggregate fixture reconciliation can still use the exact sealed roster. Likewise raw artifact preservation must not be promoted to semantic document linkage without a separate confirmed mapping.

Fixed covered occurrence oracles are:

```text
legacy_no_occurrence_column (root):
  distinct_occurrences=1,visible_timeline=2,representatives=[1,2]
transitional_stale_populated_keys (alpha source):
  raw_stored_visible_identity_groups=3
transitional_stale_populated_keys (qualified post-MIGRATE target expectation):
  visible_timeline=4,representatives=[1,2,3,5]
target_format_distinct_equal_text_time (beta session a):
  visible_timeline=4,representatives=[1,2,3,5]
target_format_null_and_indistinct_legacy (beta session b):
  visible_timeline=3,representatives=[10,11,13]
```

These are fixture test oracles, not current product observations. A post-MIGRATE expected projection must pin the applicable exact value in the qualified target/edge package. The mixed source/target marker shapes in one static archive do not prove a coherent actual release generation or current deployment.

## 8. Detached-copy custody and executable runner

### 8.1 Common producer/readback custody

R1 §6 remains normative and is restated at the integration boundary:

1. Validate held/stopped source or all restored raw/provenance/genesis/effect joins **before any SQLite open**.
2. Validate contract, exact member roster and executable pin.
3. Create one fresh owned `0700` scratch hierarchy outside source, restored target, bundle/P1 and active H/S/J.
4. For every required original member, open through existing O_NOATIME/O_NOFOLLOW descriptors; compare pre-open/open identities and record `(dev,inode,mode,uid,gid,nlink,size,atime_ns,mtime_ns,ctime_ns)` plus SHA-256.
5. Copy MAIN and every declared present WAL/SHM/JOURNAL/durable sidecar with bounded streaming, exclusive `0600` creation, fsync and exactly one close. Use fixed scratch sibling names so SQLite sees the complete triplet.
6. Verify copied bytes and source before/after-copy custody before the first query. MAIN-only copying is forbidden when any required sidecar is present.
7. Run fixed queries only on scratch MAIN. Original source/restored/bundle DB paths never appear in SQLite argv. Never use `immutable=1`, URI filenames, backup API, checkpoint, VACUUM, recovery/regeneration or source-side SHM creation.
8. After queries, re-read/hash/stat originals and require bytes, identity, mode, size and all timestamps unchanged; repeat raw target inventory/root identity for restored readback.
9. Require exact safe projection equality. On failure preserve owned scratch/custody and return no PASS.
10. Write safe result records no-replace, fsync files+parent and read back exact bytes. Only after durable results remove the one owned scratch hierarchy. Cleanup failure preserves remaining scratch and never deletes any other custody.

O_NOATIME denial has no fallback and no `utime` repair. Copy-side SHM effects are allowed only in scratch. Populated WAL must be copied with its declared sidecars and its committed facts must appear in projections; this remains raw preservation evidence, never WAL-R2/main-only/operational compatibility credit.

For restored readback the exact pre-SQLite sequence is unchanged: product bundle verify → target/effect admission and full P1 → mapping/INCOMPLETE → internal canonical provenance → raw inventory → genesis/current/binding/locks/journal/seal/CAS → provenance/export/closure → semantic contract/observation → executable/copy. Every earlier accepted error reason retains precedence and SQLite call count must remain zero on those failures.

### 8.2 Host synthetic executable

Exact host-only pin:

```text
path=/usr/bin/sqlite3
sha256=40dc30c573e5bd89d3578f4b89adb9ebd92c9216f3347aae5c1821e7d4ca0ff2
version=3.46.1 2024-08-13 09:16:08 c9c2ab54ba1f5f46360f1b4f35d849cd3f080e6fc2b6c60e91b16c63f69aalt1 (64-bit)
```

Argv is exactly:

```text
/usr/bin/sqlite3 -batch -bail -safe -readonly -nofollow -json <owned-scratch>/main.db
```

Direct subprocess only: `shell=False`, no PATH lookup, fixed SQL stdin, no dot commands, sanitized minimal environment, 16 MiB stdout/stderr bound and 30-second query timeout. Nonzero/signal/timeout/malformed/oversized output is typed failure. Raw stdout/stderr, SQL text, canaries and paths never enter evidence or public exceptions; at most lengths/SHA are retained in memory.

Recovery product code never imports Python `sqlite3` and has no library fallback. Tests may use the locked interpreter to construct synthetic fixtures only. Executable identity/SHA is checked before version execution and before DB queries; complete version equality is required.

### 8.3 Future integrated executable

Recovery-tool executable is separate from locked target CPython/SQLite runtime. Existing guest static compatibility already supports the required flags/common queries for guest SQLite 3.45.1; no guest readback is performed in this design. A future integrated CONTROL must:

- identify the actual guest executable path and SHA-256;
- read back and pin its complete `--version` output;
- bind the exact accepted semantic contract/query set;
- exercise its read-only detached-copy readback under that CONTROL;
- record no target-runtime-equivalence claim.

Offline semantic PASS remains `SYNTHETIC_G3_G4_SQLITE_3_46_1_ONLY`. Integrated semantic credit belongs only to the future admitted guest pin. There is no automatic selection of 3.46.1/3.45.1/3.53.1 by PATH or runtime version.

## 9. Product G4 lineage, dispositions and reconciliation

### 9.1 Stable instance lineage across wire kinds

Replace R1's operation-specific `selected_install_id/later_install_id` proof fields with:

```text
selected_instance_id,later_instance_id
selected_cut_id,later_cut_id
selected_cut_sha256,later_cut_sha256
selected_cut_sequence,later_cut_sequence
```

Each point independently validates its own `op_id/attempt_id/install_operation_id`; those operation-specific IDs need not be equal across P0/P1. `instance_id` must be equal and comes from normalized validated typed/legacy evidence.

Supported lineage includes:

```text
LEGACY_SOURCE_BINDING P0 (Core315 source member)
  -> TYPED_INSTALL P1 (Source424 runtime receipt)
same instance_id, P1.parent_p0=P0, later cut sequence, distinct point/cut IDs
```

Legacy P0 never synthesizes COMMITTED. Typed P1 validates its own actual receipt/seal/terminal proof. Source member kinds may differ; mixed fields within either point remain forbidden.

### 9.2 Three dispositions and restore selection

Before `INCOMPLETE` or any payload effect:

- `PROVEN_NO_LATER_EFFECTS`: exact selected point/cut/instance proof, `sealed_p1=null`, explicit `NO_LATER_EFFECTS_VERIFIED` reconciliation and all effect classes evaluated; mode STOPPED_FULL.
- `SEALED_P1_PRESENT`: full product P1 verification and all six full pins/receipt, valid parent/instance/cut sequence and complete reconciliation against later P1 projection. Selected P0→later P1 is INSPECTION_ONLY. Selected P1 requires all selected full pins to equal verified P1 full pins and is STOPPED_FULL.
- `UNKNOWN_HOLD`: `LATER_EFFECTS_UNKNOWN` before target payload effect; omitted P1 never means no later effects.

Selected-P0 inspection cannot become a forward/START base. Selected-P1 full restore preserves post-P0 effects and UNKNOWN. No P0-over-P1, P1 deletion/GC, overlay, migration, replay, ACK, resume, START or code-only Core315 rollback exists.

### 9.3 Complete reconciliation joins

Keep `friday.product-effect-reconciliation.v1` fields and require exact joins to the selected/later product observed `effect_projection`:

```text
obligations.status=ACCOUNTED
obligations.count/sha256 = effect_projection.obligations.count/sha256
attempts_ACK_receipts.status=ACCOUNTED
attempts_ACK_receipts.count/sha256 = effect_projection.attempts_ACK_receipts.count/sha256
UNKNOWN_classes.status=PRESERVED
UNKNOWN_classes.classes/sha256 = effect_projection.UNKNOWN_classes.classes/sha256
pending_resume.status=NO_DISPATCH
pending_resume.sha256 = effect_projection.pending_resume.sha256
no_replay.new_delivery_attempts/new_ACKs/new_resume_dispatches/new_obligations=0
```

Protected dependencies are the canonical-bytes-sorted unique union of selected and later P1 `protected_roles`. Relation, points, review/admission SHA and nonempty reason remain exact. Original attempt/ACK/receipt sequencing and timestamps are inside safe digest inputs; delivered, uncertain and turn-owned UNKNOWN remain distinct. Pending-resume count may be nonzero while dispatch remains zero.

All raw/provenance/genesis joins still precede verifier SQLite. `unknown_classes_preserved=true` requires actual semantic and reconciliation equality, not a constant claim.

## 10. Post-MIGRATE target projection verification

### 10.1 Explicit Metadata consumer seam

Metadata author owns this pure API addition:

```python
def evaluate_post_migrate_projection(*, decision, target, actual, point):
    ...
```

Inputs are closed in-process `UpgradeDecision`, `QualifiedDeclaration`, `ValidatedObserved` and Recovery `VerifiedPoint`. Metadata resolves the exact selected MIGRATE edges from `decision`, obtains their accepted `migration_declaration.expected_projections` from the qualified target declaration and compares actual P1 physical/logical format+record+effect projections.

Before J1, a MIGRATE edge with missing/UNKNOWN/ambiguous expected projection is `MIGRATION_OR_PRECONDITION_UNBOUND` HOLD. READ/WRITE/RESTORE_ONLY equality does not substitute for a MIGRATE expectation.

The returned closed decision is:

```text
MATCH {
  decision=MIGRATION_PROJECTION_MATCH,
  recovery_point_id,observed_format_sha256,
  target_declaration_sha256,selected_edge_ids[],
  expected_projection_sha256,actual_projection_sha256
}
HOLD {
  decision=HOLD,
  reasons=[MIGRATION_PROJECTION_MISMATCH|MIGRATION_EXPECTATION_UNKNOWN|
           MIGRATION_POINT_OR_EDGE_MISMATCH|MIGRATION_SCOPE_UNKNOWN]
}
```

No absolute target path/raw row enters the result. MATCH is not START authority.

### 10.2 Recovery orchestration

`verify_post_migrate_point`:

1. fully verifies the product P1 bundle and its original IC2 point/edge identity;
2. validates actual P1 observed v2 through Metadata;
3. requires `point.point_kind=P1`, typed target source member and same normalized instance lineage to P0;
4. calls `evaluate_post_migrate_projection(decision=migration_decision,target=target_declaration,actual=validated_observed,point=verified_p1)`;
5. returns `VerifiedMigrationReadback` only for MATCH.

P1 producer already queried the stopped post-write target on detached copies before P1 seal. Therefore this check verifies actual post-P1 target facts, not an old P0 expectation and not restore equality. A fresh semantic recopy is unnecessary only when exact P1 bytes/observation/receipt are fully verified and unchanged.

In scenario order it occurs after I5 P1 and before overall operational recovery PASS. Mismatch preserves P1 and creates operational HOLD. It never triggers Core315 rollback/START, another Source424 START, migration retry or P1 deletion. The separately admitted ordinary Source424 START in I4 remains distinct; this post-P1 check neither performs nor retroactively rewinds it.

Restore readback may prove that selected P1 was preserved exactly while this separate check has failed. Such restore remains stopped and cannot clear the migration HOLD.

## 11. Readback result and durable evidence

Product semantic mode retains R1's two files in a new owned `0700` evidence directory:

```text
semantic-result.json
readback-result.json
```

`semantic-result.json` now uses product observed v2 facts:

```text
schema=friday.product-recovery-semantic-result.v2
recovery_point_id,source_cut_id,source_observation_id
semantic_contract_sha256,observed_format_sha256
physical_stores[]
logical_cohorts_with_physical_raw_rosters[]
recovery_role_counts,effect_projection
source_custody[]={physical_store_id,members[]={member_class,bytes,sha256,
                  identity_and_timestamps_unchanged=true}}
```

No self-hash, raw row, content, secret, SQL, stderr, scratch path or live absolute path is present. `semantic_result_sha256` is raw SHA-256 of exact canonical bytes.

Product restore keeps the canonical `friday.product-restored-state.v1` schema and one publication owner. Its `source_release_identity` is the exact typed OBSERVED/UNKNOWN release pin from product final v3; the product genesis test double/future installer interface must preserve that typed value rather than manufacturing an old SHA-shaped release ID. The accepted G2 compatibility branch continues to use its old synthetic release pin. All other provenance/current/genesis/CAS/closure fields and no-self-hash rules remain unchanged.

`readback-result.json` is exactly the returned closed result:

```text
outcome=READBACK_PASS_STOPPED_NO_START_AUTHORITY
credit=SYNTHETIC_G3_G4_SQLITE_3_46_1_ONLY
semantic_readback=PASS_FIXED_PROJECTIONS_DETACHED_COPY
restore_id,recovery_point_id
restore_record_sha256,external_record_sha256,export_evidence,expected_export
restored_payload_inventory_sha256,closed_target_inventory_sha256
semantic_result_sha256,semantic_contract_sha256,cohort_effect_projection_sha256
sqlite_cli_sha256,sqlite_cli_version
gateway_state_byte_exact=true,unknown_classes_preserved=true,wal_r2_credit=false
new_delivery_attempts=0,new_ACKs=0,new_resume_dispatches=0,new_obligations=0
start_calls=0,external_effects=0,start_eligible=false
```

Both results are durable and read back before scratch cleanup. On any pre-cleanup semantic/custody failure no final PASS file is emitted and scratch remains for review. The raw compatibility branch returns no semantic/product credit and is never wired into future product commands.

## 12. Focused implementation delta

### 12.1 `friday_recovery_format.py`

Add product-only validators/builders beside accepted code:

- closed observed-v2 tag/member/projection helpers used by Recovery ingress (Metadata remains semantic schema authority);
- product final/seal v3 validators with typed opaque release pins;
- exact selected source member roster and archive inclusion;
- `build_product_final_manifest`, `write_product_bundle`, `verify_product_bundle`;
- product verification receipt fields and forward-ref rejection.

Do not change payload v2, old final/seal v2 schemas, old member roster, existing strict JSON vectors, archive algorithms, accepted failure reasons or old public return shape.

### 12.2 `friday_recovery.py`

Add:

- two named contract constants and fixed query constants;
- private fixed runner/copy/custody/normalization helpers;
- product `_load_product_bundle` beside accepted G2 `_load_bundle`;
- producer functions and closed `VerifiedCut`/`VerifiedPoint` joins;
- product observed/effect/G4 validation using `instance_id`;
- semantic verifier branch and durable evidence;
- post-MIGRATE Metadata consumer call.

Reuse accepted raw extraction, inventory, genesis, provenance and closure without redesign. Metadata is called only through its accepted pure seam and never calls Recovery back. Installer/lifecycle code remains outside this package.

### 12.3 Tests

`tests/test_product_recovery_format.py` adds product wire cases while preserving all 85 accepted shared G1 cases. `tests/test_product_recovery.py` preserves all 60 accepted G2 cases and R1's full toy/G3/G4 matrix, adding product producer/real-format/MIGRATE cases below. Existing pytest function/`tmp_path`/`monkeypatch` style remains; no fixture framework.

Metadata and affected installer/lifecycle tests are owned and changed by their authors only. Nine legacy installer regressions remain NOT_RUN and are not rediscovered or substituted.

## 13. Exact combined test matrix

Every case uses credential-free temporary synthetic copies. Product semantic calls use explicit contract+executable+evidence arguments. Every negative asserts no semantic PASS, preserved P0/P1/source/target custody as applicable, no SQLite call before raw gates and zero external effects.

### 13.1 Product wire and archive closure

| Test family | Exact required cases |
| --- | --- |
| Typed/legacy positive | Product typed P0 and P1; legacy P0; legacy P0→typed P1; opaque non-SHA release IDs; historical UNKNOWN release with sealed custody but IC2 HOLD |
| Roster | Exactly one selected member; missing selected; forbidden sibling in directory; forbidden sibling in archive; duplicate/missing/extra observed/final/payload member; wrong member raw SHA |
| Tag joins | Mixed kind/install_binding; wrong runtime/legacy SHA; wrong source observation/cut; wrong final tag; marker-as-COMMITTED; fake legacy typed receipt |
| Opaque/typed releases | Known/UNKNOWN current; null previous; bad empty/path-like ID; UNKNOWN journal-referenced pin; SHA-only policy substitution |
| Release-byte closure | Complete current/previous/journal payload trees pass; missing/truncated tree, wrong manifest/pin↔root or old-S-only reference fails before seal/restore; SOURCE-offline restore has no S dependency |
| Acyclic references | Observed→final/archive/seal/IC2 ref; payload future ref; legacy binding observed/final/archive/seal/IC2 ref; semantic self-hash; final/observed digest cycle |
| Version isolation | Old v2 reader rejects v3 without mutation; product reader rejects synthetic test double; no v3→v2 fallback; all old v2 vectors/results unchanged |

### 13.2 Producer-before-seal and held context

| Test family | Exact required cases |
| --- | --- |
| Positive producer | `copy_stopped_source` creates raw+semantic facts with no observed/final/seal present; `observe_stopped_source` returns cut facts; second observation; typed/legacy source member; observed v2; final/archive/seal; full verify |
| Producer durability | No scratch cleanup after copy/observe; cleanup only after durable seal+verification-output fsync/readback; injected pre-durable failure preserves scratch; post-durable cleanup failure preserves remainder |
| Digest-cycle negatives | Semantic input requires future observed hash; legacy binding future hash; observed requires final hash; payload requires archive hash; seal inside archive; semantic scratch substituted for raw payload |
| Semantic refusal | Oracle nonzero/mismatch/missing physical store prevents observed/seal; main-only/sidecar loss prevents seal; source drift after semantic prevents seal; unsealed partial output never becomes P0/P1 |
| Second readback | Null current/root/lock/CAS, changed scope/writer roster/boot/epoch, stale CAS, lost lease, changed raw absence or source timestamp refuses before seal |
| Acquisition | Integrated borrowed lease passes without acquire/release/reacquire; second flock/JSON-as-lock fails; standalone admission-before-STOP and locks-after-STOP passes; writer lock before STOP/mixed modes fail |
| Generation attribution | SQL schema/FTS/state_meta values cannot create observed generation; valid same-cut typed/legacy+declaration joins pass; unknown/mismatch/extra physical binding fails |
| Legacy→typed lineage | Same `instance_id` with different op/attempt/install operation passes; different instance, wrong parent/cut order, fake COMMITTED or unchanged-operation-ID requirement fails |

### 13.3 Real-format synthetic IC2/no-replay fixture

| Test family | Exact required cases |
| --- | --- |
| Four-store happy producer | Static fixture copy under `tmp_path`; all four DBs; schema 31/FTS 3 where applicable; root no occurrence column; two profile occurrence columns; shared hosted tables; EMPTY WAL/PRESENT SHM/ABSENT JOURNAL; no WAL-R2 claim |
| Logical mappings | Root closes GLOBAL SESSION/ROUTE/DELIVERY; alpha+beta close PROFILE SESSION; shared closes proposed SHARED SESSION; full repeated raw rosters and equivalent counts verified |
| Message/display | Covered legacy no-column, target distinct equal text/time, NULL/non-self fallback and transitional stale source cases; expected representatives/order/counts and safe digests |
| ORACLE happy | `(5,5,3,1,1,1)`, one exact managed ACK, one pending route, zero pending-key obligations, exact attempt roster and one consumed inbound receipt; no replay counters zero |
| ORACLE negatives | Dropped/changed ACK; attempts +1; delivered/uncertain/turn-owned merged or cleared; pending route removed/token populated/session ended; new pending-key obligation; receipt update map changed |
| Readback verifier | Restored real-format P1 raw+provenance/genesis joins precede SQLite; actual projection equals sealed observed; `gateway_state_byte_exact`, UNKNOWN/pending preservation and durable evidence before cleanup |

### 13.4 Many-to-many failures and scoped UNKNOWN

Parametrize exactly:

```text
missing_alpha_in_profile_cohort
missing_beta_in_profile_cohort
wrong_profile_equivalent_count
representative_only_profile
missing_root_roster_in_ROUTE_LEDGER
missing_root_roster_in_DELIVERY_LEDGER
root_repeated_roster_digest_mismatch
physical_store_id_unknown
physical_store_id_duplicate
logical_mapping_extra
logical_mapping_missing
shared_mapping_omitted
shared_mapping_unbound_for_current_decision
physical_format_divergence_collapsed_to_representative
unknown_member_converted_to_absent
```

All fail before semantic seal/PASS. Separately parametrize `empty_string_occurrence_uid`, `compacted_duplicate_same_proven_uid`, `tool_receipt_plain_assistant_uid`, `unknown_current_generation`, `unknown_actual_current_deployment`, `unqualified_shared_mapping`; expected result is scoped `SEMANTIC_SCOPE_HOLD`/Metadata HOLD, not invented identity or global success. The base fixture's four empty WALs must never satisfy the separate populated-WAL test.

### 13.5 MIGRATE expected projection

| Test | Expected result |
| --- | --- |
| `test_migrate_ic2_requires_expected_projection_before_j1` | Missing/UNKNOWN/ambiguous selected-edge expectation → HOLD before J1 |
| `test_post_p1_actual_target_projection_matches_selected_edge` | Actual alpha transitional case reaches qualified Source424 expected visible representatives/order; closed MATCH bound to P1/target/edge |
| `test_post_p1_migration_projection_mismatch_holds` | Wrong count, representative, order, occurrence class, ACK/pending/effect projection or target declaration → operational HOLD |
| `test_restore_equality_does_not_clear_migration_hold` | Exact P1 restore readback passes preservation but cannot turn mismatch into MIGRATE MATCH or START authority |
| `test_migration_mismatch_preserves_p1_and_forbids_rollback` | P1 seal/archive unchanged; no migration retry, repeated START, Core315 rollback/START or P1 deletion |
| `test_write_edge_does_not_substitute_for_migrate_expectation` | WRITE/READ/RESTORE_ONLY cannot approve a required MIGRATE projection |

### 13.6 R1 toy semantic/G4 matrix retained

The complete R1 §9 matrix remains mandatory, including:

- absent/empty/populated WAL happy paths and raw identity/byte/atime/mtime/ctime preservation;
- all raw/provenance/genesis failures before SQLite;
- actual cut/instance/full-pin P1 lineage and all reconciliation digest/count/zero-effect failures;
- every semantic observation/record/effect/recovery-count mismatch;
- closed observation/output, sidecar loss, source race, executable/version/hash, CLI timeout/malformed/oversized output;
- no arbitrary SQL/original DB argv/Python SQLite fallback/sensitive output;
- failed semantic scratch preservation and durable-results-before-cleanup ordering;
- no replay/ACK/resume/START/delete/Core315 rollback;
- export-failure internal-only semantic readback.

Toy populated WAL remains the mechanism test only; real-format full-cohort populated WAL remains unclaimed unless a separate admitted fixture is later added.

## 14. Combined focused offline command

After separate implementation CONTROL and only for the exact affected candidate:

```bash
TEST_PYTHON=/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python
PYTHONDONTWRITEBYTECODE=1 "$TEST_PYTHON" -B -m pytest -q -p no:cacheprovider -o addopts='' \
  tests/test_product_recovery_format.py tests/test_product_recovery.py \
  tests/test_product_metadata.py tests/test_friday_release.py \
  tests/test_product_lifecycle.py
```

Recovery+shared+Metadata are required for this joint wire. `friday_release`/lifecycle are included only because their accepted source/held-context seams are affected; if their exact implementation diff does not touch one, its author may document why it is excluded rather than running unrelated suites. `test_installer_cli_diagnostics.py` is added only if the installer direct-load/CLI seam is actually changed. Nine legacy installer regressions are not included or rediscovered.

The author must report actual counts/output/warnings and exact new SHAs. Shared old cases and Metadata G1 vectors remain as necessary joint regression, not a broad archive rerun. Independent non-author code review/reproduction follows. This command was not run in the design package.

## 15. Non-goals, risks and stop conditions

### 15.1 Non-goals

- No live, VM, DEV, Gateway, manager, systemd, native or integrated execution; no guest readback now.
- No real capture/P0/P1/restore/install/migration/START and no baseline materialization authority.
- No real user DB/path/credentials, protected source reads or nine-legacy-fixture search.
- No Metadata/installer/lifecycle implementation by Recovery author; their exact APIs are consumed only after their own acceptance.
- No universal SQL engine, arbitrary caller SQL, dynamic discovered-column query generation, migration DSL/runner, registry, plugin system, new CLI/verb/daemon/service manager or second journal/seal/receipt.
- No original DB argv, Python SQLite fallback, raw-row/secret/live-path evidence, main-only PASS, WAL-R2 or current generation from SQLite.
- No P0 overlay/P1 deletion/replay/ACK/resume/redelivery/Core315 post-write rollback or automatic START.
- No semantic cleanup before durable results and no P0/P1/failed-custody GC.

### 15.2 P0 risks

1. Original DB access/mutation or later-effect loss remains release-blocking. Custody/argv/timestamp tests and pre-effect G4 checks are mandatory.
2. Any migration/replay/rollback side effect would exceed Recovery trust. The post-MIGRATE seam is pure verification; mismatch preserves P1 and HOLD.

### 15.3 P1 risks

1. Wire incompatibility can create an unverifiable semantic claim. Implement only the single accepted observed-v2 extension and v3 roster; no parallel alternatives.
2. Representative-only physical cohort aggregation can hide drift. Every physical store and repeated raw roster must close independently.
3. Producer digest cycles can make seal impossible or falsely authoritative. The exact DAG and forward-ref tests are required.
4. SQLite schema/FTS/state_meta can be mistaken for current generation. Only same-cut typed/legacy+qualified declaration evidence binds generations.
5. Restore preservation can be mistaken for correct migration. Separate post-P1 Metadata MATCH is required.
6. Host/guest executable versions can be conflated. Credit is bound to exact executable+full-version+contract only.
7. Raw rows/paths can leak through ORACLE output. Only fixed safe normalized counts/digests/classes are published.

### 15.4 P2 risks

1. The shared `SESSION_STATE` mapping is a proposed synthetic contract, not current deployment proof. Rejection scopes that current-cohort branch to HOLD without changing toy/old format readers.
2. Real fixture coverage remains partial for the three named occurrence cases and populated WAL. Scoped HOLD is preferable to generalized logic without evidence.
3. Two explicit contract branches add code but avoid a framework. A third contract requires reconsideration rather than silently growing a registry.

### 15.5 Concrete STOP conditions

No requirement needs a new subsystem or trust change. Stop only the affected branch if:

- original-Sol rejects the §5.3 joint wire: product semantic v3 seal is P1 HOLD; implement no competing wire;
- Metadata cannot supply validated same-cut generation/qualified MIGRATE expectations: corresponding IC2/MIGRATE branch is P1 HOLD;
- shared mapping cannot be semantically accepted: SHARED current-cohort and dependent full current PASS are P1 HOLD;
- a required query would need arbitrary SQL/dynamic schema discovery or expose content: that projection is P1 scoped HOLD, not a new SQL engine;
- integrated held-context/source identity cannot be proven: operational P0/P1 is P0 STOP for that operation, while offline synthetic tests remain separate.

## 16. Focused original-Sol joint-review questions

1. **Single joint wire:** Do you accept observed v2 with exactly one root `semantic_projection`, `physical_store_id` in every logical raw member, and final v3 `logical_data.cohort_descriptor_sha256` as the only cohort/effect projection join? This is the recommended concrete contract; no second semantic member is proposed.
2. Do observed v2/bundle v3/seal v3, exact typed/legacy member roster, typed opaque release pins and unchanged old v2 readers close Astra P1-B without aliases or forward references?
3. Is the proposed four-DB mapping acceptable for this synthetic fixture, including root's three logical cohorts, alpha+beta aggregation and `shared-state.db` as proposed SHARED/SESSION_STATE? If not, is the HOLD correctly scoped to that current-cohort claim?
4. Does `copy_stopped_source → observe_stopped_source → second readback/final legacy binding → seal_stopped_point` produce semantic facts before seal without requiring a pre-sealed observation or creating a digest cycle?
5. Are current generation and legacy→typed P0/P1 lineage correctly bound only through same-cut evidence+qualified declarations and stable `instance_id`, without fake COMMITTED or operation-specific install-ID equality?
6. Do the fixed real-shaped queries and safe normalization cover the supplied ORACLE ACK/attempt/pending/no-replay facts without raw rows/content/secrets/live paths or unsupported occurrence claims?
7. Do repeated physical raw rosters and bidirectional logical/physical closure prevent representative-only/many-to-many false PASS?
8. Does the explicit `evaluate_post_migrate_projection` seam require actual post-P1 target projection MATCH against qualified target/selected-edge expectations, while restore equality alone cannot clear migration HOLD?
9. Are all R1 raw/provenance/genesis/custody gates before SQLite, durable-results-before-scratch-cleanup, populated-WAL/no-WAL-R2 and prohibited-effect invariants preserved?
10. Is host 3.46.1 credit correctly isolated, with future integrated credit bound to an exact admitted guest executable/full-version/contract rather than locked-runtime equivalence?

Only after focused joint design PASS may separate CONTROLs authorize Recovery and Metadata/installer/lifecycle implementation. Real baseline and integrated/recovery execution require their own exact CONTROLs and independent evidence review.
