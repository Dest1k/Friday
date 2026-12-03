# Product candidate — metadata and data-generation architecture R2

**Статус:** `PROPOSED_R2_AWAITING_FOCUSED_NON_AUTHOR_REVIEW`.

**Supersession:** для будущей реализации R2 заменяет `PRODUCT-METADATA-ARCHITECTURE-R1.md`, SHA-256 `a45e67b3c23dcd8ff6abf159acdbb8527fa2bd6775243d7b393a6bfc46589e83`. R1 и `PRODUCT-METADATA-ARCHITECTURE-REVIEW-R1.json`, SHA-256 `51c971fb611ade47ef65e363567849663a433bad7c01d4f271f25f9491d0b821`, остаются неизменными historical artifacts. R2 не переписывает их verdicts.

**Область:** architecture-only. Нет кода, live/VM/DEV/Gateway/product/native/integrated execution, backup/capture/restore/install или migration. OR7 immutable. DeepSeek/Grok не используются.

**Полномочия:** `live_effects=0`, `execution_authority=NONE`, `release_freeze=true`.

## 1. Correction diff

| R1 finding | Нормативное исправление R2 |
| --- | --- |
| `P1_QUALIFIED_DECLARATION_REVIEW_RESULT_NOT_CLOSED` | Qualified statuses требуют producer PASS и independent non-author reviewer PASS, resolved identities и полное совпадение release/declaration/provenance/payload digests. DRAFT, WITHDRAWN, HOLD, missing/stale/mismatch/ambiguous identity отклоняются до exposure/write. Добавлены pure acceptance tests. |
| `P1_OFFLINE_ACCEPTANCE_INCLUDES_PRODUCT_INTEGRATION` | Initial phase ограничен двумя named validators, canonical digest, normalized pure acceptance predicate, DRAFT legacy inputs и pytest tests. Raw attestation/receipt/restore validators и existing-command integration требуют отдельной позднейшей implementation design+acceptance. |
| `P2_CANONICAL_ARRAY_AND_OBJECT_RULES_UNBOUND` | Все objects closed с exact key sets; additional keys отклоняются до hashing. Каждый array классифицирован и имеет exact sort/uniqueness rule. Добавлены фиксированные digest vectors. |
| `P2_CONDITIONAL_DIGEST_AND_UNKNOWN_VALUES_UNBOUND` | Migration refs, generation refs, member digests и counts имеют typed conditional representations. Нет fake zero, placeholder SHA или null как неформального default. Absent backup members входят в same-cut roster явно. |
| `P2_TEST_CONVENTION_MISMATCH` | Только существующий pytest function style, `tmp_path`/`monkeypatch`, inline synthetic fixtures. `unittest.TestCase`, `unittest.main` и fixture framework запрещены. |

Контролирующие safety inputs не меняются:

- minimum metadata request SHA-256 `fead0e3477a37fe880649fa73f0f69f9a876ed775cefce94df800927ceaf66c5`;
- IC2 cohort contract SHA-256 `08751aa6ce9616ee51ca9ff9bd126937624e1cbc56f8f5036b419f03f35d7049`;
- IC2 generation/recovery contract SHA-256 `247c81ee83d05637eddc6bc97d6094aa3f7e0a1f64d58204181b3eeb7539a066`.

Повторный поиск отсутствующего historical attestation не выполняется и не требуется.

## 2. Архитектурные факты и штатные источники

R2 разделяет:

1. **Declared release format** — release producer declarations и compatibility edges.
2. **Installed release binding** — runtime install receipt.
3. **Observed stopped data** — один ordinary stopped product backup cut.
4. **Restored provenance** — новый restore receipt со ссылками на sealed sources.

Schema 31, FTS 3, source receipt number, OR7 A/B/C label и synthetic generation не являются product data generation.

| Сведение | Authoritative источник | Когда возникает |
| --- | --- | --- |
| Release identity/source/project/variant | Source-controlled install/provenance descriptors и exact release receipts | При release build |
| Generation/format/migration/compatibility | Source-controlled `release/metadata/data-format.json` + producer/reviewer PASS attestations | Вместе с release |
| Current installed release | Runtime install receipt | Штатный install/upgrade |
| Current schema/catalog/WAL/ledger/cohorts | `metadata/observed-format.json` как byproduct ordinary stopped backup verify | На одном future separately admitted cut |
| Recovery/effect/install-state classes | Ordinary backup manifest | Тот же cut |
| Restored lineage | Restore provenance receipt | Отдельный будущий restore |

Metadata остаётся побочным результатом supported release/install/backup operations. Ни initial, ни deferred phase не создаёт parallel CLI, daemon, exporter, collector или periodic inventory process.

Install receipt без backup не описывает последующие writes. Backup без install receipt не доказывает release binding. Только exact digests, install identity и общий `cut_id` связывают их. Несвязанные по времени records нельзя объединять в current state.

## 3. Qualified declaration acceptance

### 3.1 Ациклический lineage

Порядок неизменен:

1. Source declarations/provenance и builder receipt связывают source inputs и payload tree.
2. Producer/reviewer attestations ссылаются на уже известные source/declaration/provenance/payload digests, но не на final outer manifest.
3. Final artifact manifest последним закрепляет source JSON, payload tree и attestations по raw SHA-256.
4. Runtime receipt ссылается на готовый final manifest и declaration.

Ни source JSON, ни attestation не содержит digest финального manifest, который их включает.

### 3.2 Обязательное acceptance relation

`QUALIFIED_DECLARATION` и `LEGACY_NEWLY_QUALIFIED_DECLARATION` принимаются только при одновременном выполнении всех условий:

- producer attestation существует, validated и имеет `result=PASS`;
- reviewer attestation существует, validated и имеет `result=PASS`;
- reviewer имеет `reviewer_role=INDEPENDENT_NON_AUTHOR`, `participated_in_authorship=false`;
- `reviewer_identity_ref` отличается от declaration issuer и producer identity;
- issuer, producer, reviewer identity refs resolved, nonempty и unambiguous;
- `release_id`, `source_commit`, `data_format_declaration_sha256`, `source_provenance_sha256`, `release_payload_tree_sha256` совпадают во всех общих source/producer/reviewer records;
- producer `source_receipt_sha256` совпадает exact release provenance/receipt;
- final artifact manifest содержит именно эти source JSON, payload и attestation bytes, и все raw SHA-256 совпадают;
- declaration и attestations не являются stale к другой версии artifact family;
- для legacy дополнительно выполнены §4.2.

`DRAFT_UNATTESTED`, `WITHDRAWN`, producer/reviewer `HOLD`, отсутствие любого required attestation, reviewer non-independence, unresolved/ambiguous identity, wrong/stale release/declaration/provenance/payload hash или manifest mismatch дают `DECLARATION_REJECTED` до selector exposure или data write. Наличие attestation без positive PASS не является acceptance.

Initial phase проверяет это relation только как pure predicate над normalized synthetic facts. Raw attestation/receipt JSON parsing и validators относятся к deferred phase; synthetic predicate не создаёт qualified declaration и не читает release artifacts.

## 4. Exact records и source lineage

### 4.1 Общие typed values

Все objects во всех схемах closed. Каждый ключ, показанный в schema, обязателен, если только отдельная строка явно не называет его optional. В initial two schemas optional keys нет: conditional values используют typed objects. Additional keys отклоняются, а не удаляются перед hashing.

```text
Sha256 = lowercase 64-character hexadecimal ASCII

GenerationValue =
  {status: DECLARED, value: nonempty ASCII string} |
  {status: UNKNOWN, value: null}

HistoricalValue =
  {status: KNOWN, value: nonempty ASCII string} |
  {status: UNKNOWN, value: null}

NullableMigration =
  {status: PRESENT, value: Sha256} |
  {status: NOT_APPLICABLE, value: null} |
  {status: UNKNOWN, value: null}

ObservedDigest =
  {status: OBSERVED, value: Sha256} |
  {status: UNKNOWN, value: null}

MemberDigest =
  {status: OBSERVED, value: Sha256} |
  {status: NOT_APPLICABLE, value: null} |
  {status: UNKNOWN, value: null}

ObservedText =
  {status: OBSERVED, value: nonempty ASCII string} |
  {status: UNKNOWN, value: null}

ObservedInt =
  {status: OBSERVED, value: nonnegative signed-64 integer} |
  {status: UNKNOWN, value: null}

CountValue =
  {status: OBSERVED, value: nonnegative signed-64 integer} |
  {status: PARTIAL, minimum: nonnegative integer,
                   maximum: nonnegative integer | null} |
  {status: UNKNOWN, value: null}

ReleaseReference =
  {status: OBSERVED, value: nonempty ASCII release_id} |
  {status: NOT_APPLICABLE, value: null} |
  {status: UNKNOWN, value: null}
```

Для `PARTIAL`, если maximum не null, обязателен `minimum<=maximum`. PARTIAL не является exact count и не даёт equality/compatibility PASS. `OBSERVED value=0` означает доказанный ноль; UNKNOWN никогда не кодируется нулём.

### 4.2 `release/metadata/data-format.json`

```text
schema = friday.product.release-data-format.v1
declaration_id
status = DRAFT_UNATTESTED | QUALIFIED_DECLARATION |
         LEGACY_NEWLY_QUALIFIED_DECLARATION | WITHDRAWN
issued_at
issuer = {role, identity_ref}

release = {
  product, release_id, source_commit, source_tree,
  native_receipt_sha256, project_map_sha256, variant_id
}

provenance = {
  declaration_origin,
  historical_generation_discovered,
  historical_generation_value = HistoricalValue,
  supersedes[],
  source_refs[] = {path, sha256, role},
  migration_evidence_refs[] = {path, sha256, role}
}

stores[] = {
  store_kind,
  scope_classes[],
  generation_id = GenerationValue,
  format_projection = {
    sqlite_schema_class,
    fts_storage_class,
    catalog_classes[] = {class_name, class_value},
    occurrence_class,
    display_trigger_class,
    display_cache_class,
    uid_cohort_class,
    ledger_contract_class,
    ack_column_class,
    origin_marker_class,
    durable_sidecar_classes[]
  },
  migration_declaration = NullableMigration
}

compatibility[] = {
  edge_id,
  source_release_id, source_generation_id = GenerationValue,
  target_release_id, target_generation_id = GenerationValue,
  operation = READ | WRITE | MIGRATE | RESTORE,
  result = COMPATIBLE | INCOMPATIBLE | REQUIRES_MIGRATION |
           RESTORE_ONLY | UNKNOWN,
  migration_required = true | false,
  preconditions[] = {condition_class, requires_migration = true | false},
  migration_declaration = NullableMigration,
  evidence_refs[] = {path, sha256, role}
}

unknowns[]
```

`historical_generation_discovered=true` требует `HistoricalValue=KNOWN`; `false` требует `UNKNOWN/value=null`. Qualified statuses требуют `DECLARED` generation values для каждого store и всех compatibility endpoints. Initial DRAFT legacy inputs могут использовать `{status:UNKNOWN,value:null}` без присваивания ID/number.

Migration grammar:

- Нормативная формула: `migration_required = (operation==MIGRATE) OR (result==REQUIRES_MIGRATION) OR any(precondition.requires_migration)`.
- Если формула даёт true, требуется `migration_declaration={status:PRESENT,value:Sha256}`.
- Если формула даёт false для non-migration `READ/WRITE/RESTORE` с `COMPATIBLE`, `INCOMPATIBLE` или `RESTORE_ONLY`, используется `{status:NOT_APPLICABLE,value:null}`.
- Любое несоответствие boolean формуле или precondition flags — `SCHEMA_MISMATCH`.
- `{status:UNKNOWN,value:null}` допустим в DRAFT и блокирует dependent qualified decision.
- Placeholder zero/empty SHA запрещён.
- `stores[].migration_declaration` описывает intrinsic store-level migration contract: PRESENT при его наличии, NOT_APPLICABLE/null только когда такого contract нет, UNKNOWN/null в DRAFT. Operation-specific edge digests не требуют выдумывать store-level value.

Для `LEGACY_NEWLY_QUALIFIED_DECLARATION` обязательны:

- `declaration_origin=NEW_SOURCE_QUALIFIED_DECLARATION`;
- `historical_generation_discovered=false`;
- `historical_generation_value={status:UNKNOWN,value:null}`;
- exact historical release commit/receipt/artifact source refs;
- accepted static evidence refs;
- release-attached producer/reviewer PASS по §3.

Это новая declaration о старом release, не historical discovery. R2 не назначает generation IDs/numbers.

### 4.3 Source-controlled install/provenance descriptors

`release/metadata/install-descriptor.json`:

```text
schema = friday.product.install-descriptor.v1
data_format_declaration_sha256
native_receipt_sha256
project_map_sha256
variant_id
required_recovery_roles[]
fresh_install_empty_cohort_allowed
upgrade_requires_stopped_backup
required_install_receipt_schema
```

`release/metadata/provenance.json`:

```text
schema = friday.product.release-provenance.v1
release_id
source_commit
source_tree
source_receipt_sha256
project_map_sha256
variant_id
immutable_source_refs[] = {path, sha256, role}
```

### 4.4 Build-time attestations

`release-producer-attestation.json`:

```text
schema = friday.product.release-producer-attestation.v1
release_id
source_commit
source_receipt_sha256
data_format_declaration_sha256
source_provenance_sha256
release_payload_tree_sha256
release_builder_receipt_sha256
producer_identity_ref
issued_at
result = PASS | HOLD
```

`release-review-attestation.json`:

```text
schema = friday.product.release-review-attestation.v1
release_id
source_commit
data_format_declaration_sha256
source_provenance_sha256
release_payload_tree_sha256
reviewer_identity_ref
reviewer_role = INDEPENDENT_NON_AUTHOR
subject_author_identity_ref
participated_in_authorship = false
reviewed_at
result = PASS | HOLD
```

Builder receipt связывает source inputs и payload tree, не final outer manifest. Final manifest закрывает lineage после attestations.

### 4.5 Runtime install receipt

```text
schema = friday.product.runtime-install-receipt.v1
install_operation_id
install_instance_id
operation = FRESH_INSTALL | UPGRADE | FORWARD_RECOVERY
started_at
completed_at
result = COMMITTED | REFUSED | FAILED | UNKNOWN
release_artifact_manifest_sha256
release_declaration_sha256
release_id
variant_id
source_backup_id = value | NOT_APPLICABLE
source_backup_descriptor_sha256 = value | NOT_APPLICABLE
compatibility_decision = ALLOW | HOLD
compatibility_decision_digest
selected_generation_bindings[] = {store_kind, release_id, generation_id}
previous_install_receipt_sha256 = value | NOT_APPLICABLE
safe_config_projection_sha256
safe_project_role_map_sha256
native_receipt_match = MATCH | MISMATCH | UNKNOWN
writer_exclusion_evidence_sha256 = value | NOT_APPLICABLE
historical_evidence_refs[]
unknowns[]
```

Только `COMMITTED` receipt даёт install binding. Raw validator для этого receipt относится к deferred phase.

### 4.6 `metadata/observed-format.json`

```text
schema = friday.product.backup-observed-format.v1
backup_id
backup_operation_id
cut_id
cut_kind = ORDINARY_STOPPED_PRODUCT_BACKUP
cut_status = COMPLETE | PARTIAL | UNKNOWN
observed_at
writer_exclusion = PROVEN | NOT_PROVEN | UNKNOWN
same_cut_proof_sha256
backup_payload_manifest_sha256

install_binding = {
  runtime_install_receipt_sha256 = ObservedDigest,
  release_artifact_manifest_sha256 = ObservedDigest,
  release_declaration_sha256 = ObservedDigest,
  release_id = ObservedText,
  generation_bindings[] = {
    store_kind, release_id = ObservedText, generation_id = ObservedText
  },
  binding_status = MATCH | MISMATCH | UNKNOWN
}

deployment = {
  release_class = CORE315 | OTHER | UNKNOWN,
  project_pin_match = MATCH | MISMATCH | UNKNOWN,
  expected_role_relation_counts = {
    saved_equal = CountValue,
    expected_variant = CountValue,
    missing = CountValue,
    unexpected_or_different = CountValue,
    unknown = CountValue
  },
  safe_project_role_map_sha256 = ObservedDigest,
  native_receipt_match = MATCH | MISMATCH | UNKNOWN,
  variant_id = ObservedText
}

cohorts[] = {
  scope_class = GLOBAL | PROFILE | SHARED,
  store_kind,
  equivalent_store_count = CountValue,
  observation_status = OBSERVED | PARTIAL | UNKNOWN,
  format_projection = {
    sqlite_schema_version = ObservedInt,
    fts_storage_version = ObservedInt,
    occurrence_column = PRESENT | ABSENT | UNKNOWN,
    display_trigger_class = ObservedText,
    display_cache_class = ObservedText,
    uid_cohort_class = ObservedText,
    ledger_contract_class = ObservedText,
    ack_column_class = ObservedText,
    origin_marker_class = ObservedText,
    wal_class = ABSENT | EMPTY | POPULATED | UNKNOWN,
    shm_present = ABSENT | PRESENT | UNKNOWN,
    durable_sidecar_classes[],
    catalog_classes[] = {class_name, class_value = ObservedText}
  },
  format_descriptor_sha256,
  source_backup_members[] = {
    member_class,
    presence = PRESENT | ABSENT | UNKNOWN,
    raw_digest = MemberDigest,
    observation_class
  }
}

recovery_role_counts = {
  workspace_cache_runtime[] = {class_name, count = CountValue},
  effect_receipt_classes[] = {class_name, count = CountValue},
  protected_install_state_class = ObservedText,
  route_ledger_classes[] = {class_name, count = CountValue},
  delivery_ledger_classes[] = {class_name, count = CountValue},
  unknown_effect_classes[]
}

declared_compatibility = {
  compatibility_attestation_sha256 = ObservedDigest,
  source_release_id = ObservedText,
  target_release_id = ReleaseReference
}

unknowns[]
```

Conditional rules:

- `presence=PRESENT` требует `raw_digest={status:OBSERVED,value:Sha256}`.
- `presence=ABSENT` требует `{status:NOT_APPLICABLE,value:null}`; это proven absence и member остаётся в full same-cut roster.
- `presence=UNKNOWN` требует `{status:UNKNOWN,value:null}` и блокирует dependent decision.
- `source_backup_members` включает present и proven-absent main/WAL/SHM/sidecar members; неизвестные absences не удаляются из record.
- `observation_status=OBSERVED` требует exact observed counts/values; PARTIAL/UNKNOWN не разрешает подставлять zero.
- `format_descriptor_sha256` вычисляется над `format_projection`, исключая само digest field. UNKNOWN values остаются в canonical bytes, но fully observed equality из них не следует.

`backup_payload_manifest_sha256` относится к manifest, созданному до descriptor. Verify receipt и final backup manifest создаются после descriptor и ссылаются на него; descriptor не ссылается на финальный containing manifest. Позднейший compatibility decision — отдельный immutable record, не rewrite observed descriptor.

Все GLOBAL/PROFILE/SHARED и SESSION_STATE/ROUTE_LEDGER/DELIVERY_LEDGER cohorts обязательны. Три session DB не закрывают route/delivery ledgers. POPULATED WAL сохраняется без checkpoint/regenerate или WAL-R2 credit.

## 5. Closed objects и per-field array ordering

### 5.1 Object keys

- Каждый named object имеет ровно перечисленные в §4 required keys. Optional keys в initial two schemas отсутствуют.
- Nested value objects (`GenerationValue`, `HistoricalValue`, `NullableMigration`, `ObservedDigest`, `MemberDigest`, `ObservedText`, `ObservedInt`, `CountValue`, `ReleaseReference`) также имеют ровно перечисленные keys для выбранного status.
- Additional keys, missing keys и duplicate JSON keys дают `SCHEMA_MISMATCH` до canonicalization.
- Произвольные maps запрещены. Бывшие `catalog_classes{}` и recovery maps заменены arrays of closed `{class_name,...}` entries.
- Deferred receipt/attestation/restore schemas используют тот же closed-object принцип при их отдельном future design.

### 5.2 Array table

Сортировка выполняется по указанным ASCII/UTF-8 byte tuples после type validation. Set-like arrays не сохраняют входной порядок. Exact duplicate entries отклоняются; более строгие uniqueness keys указаны отдельно.

| Field | Semantics | Exact ordering/uniqueness |
| --- | --- | --- |
| `provenance.supersedes` | set-like | declaration_id ASCII ascending; unique |
| `provenance.source_refs` | set-like | `(path,sha256,role)` ascending |
| `provenance.migration_evidence_refs` | set-like | `(path,sha256,role)` ascending |
| `provenance.immutable_source_refs` | set-like | `(path,sha256,role)` ascending |
| `stores` | set-like | `store_kind` ascending; unique store_kind |
| `stores[].scope_classes` | set-like | enum ASCII ascending; unique |
| `stores[].format_projection.catalog_classes` | set-like | `class_name` ascending; unique |
| `stores[].format_projection.durable_sidecar_classes` | set-like | class ASCII ascending; unique |
| `compatibility` | set-like | `edge_id` ascending; unique |
| `compatibility[].preconditions` | **order-sensitive** | Входной semantic order сохраняется; не сортировать |
| `compatibility[].evidence_refs` | set-like | `(path,sha256,role)` ascending |
| release `unknowns` | set-like | dotted field_path ASCII ascending; unique |
| install descriptor `required_recovery_roles` | set-like | role ASCII ascending; unique |
| runtime `selected_generation_bindings` | set-like | `(store_kind,release_id)` ascending; unique pair |
| runtime `historical_evidence_refs` | set-like | raw digest ASCII ascending; unique |
| runtime `unknowns` | set-like | field_path ascending; unique |
| observed `install_binding.generation_bindings` | set-like | `(store_kind, canonical release_id)`; unique `(store_kind,release_id)` |
| observed `cohorts` | set-like | `(scope_class,store_kind)`; unique pair |
| observed `cohorts[].format_projection.catalog_classes` | set-like | `class_name`; unique |
| observed `cohorts[].format_projection.durable_sidecar_classes` | set-like | class ASCII; unique |
| observed `cohorts[].source_backup_members` | set-like | `(member_class,presence,observation_class,canonical raw_digest)`; exact duplicates rejected |
| `recovery_role_counts.workspace_cache_runtime` | set-like | `class_name`; unique |
| `recovery_role_counts.effect_receipt_classes` | set-like | `class_name`; unique |
| `recovery_role_counts.route_ledger_classes` | set-like | `class_name`; unique |
| `recovery_role_counts.delivery_ledger_classes` | set-like | `class_name`; unique |
| `recovery_role_counts.unknown_effect_classes` | set-like | class ASCII; unique |
| observed `unknowns` | set-like | field_path ASCII; unique |

Любой array, отсутствующий в этой таблице, не принадлежит accepted schema и отклоняется как additional field.

## 6. Canonical safe digest и fixed vectors

Raw SHA-256 custody и safe semantic digest — разные домены.

Canonical safe digest:

- UTF-8 JSON, sorted object keys, separators `,`/`:` без whitespace/trailing newline;
- `ensure_ascii=false`, `allow_nan=false`; floats запрещены, integers signed 64-bit;
- field names, enums, digest-bearing IDs, timestamps и digests — ASCII; free text передаётся отдельной raw digest reference;
- duplicate keys и additional keys отклоняются до hashing;
- arrays обрабатываются строго по §5.2;
- UNKNOWN/PARTIAL/null-object representations включаются в bytes;
- digest input = ASCII `friday.product.metadata.digest.v1\0` + canonical JSON bytes;
- self-digest fields не входят в собственный projection input;
- semantic digest не является подписью/current attestation.

Ниже `D(bytes)=SHA256(domain_separator || bytes)`.

| Vector | Input/rule | Canonical bytes или error | Expected |
| --- | --- | --- | --- |
| V1 set-like | Inputs `{"scope_classes":["PROFILE","GLOBAL"]}` и `{"scope_classes":["GLOBAL","PROFILE"]}` | `{"scope_classes":["GLOBAL","PROFILE"]}` | Оба `50607c2455bad8d97e48e07134ed235ff08880ca0e3e5e2f8426d68a7fd7d01d` |
| V2 order-sensitive | `{"preconditions":[{"condition_class":"A","requires_migration":false},{"condition_class":"B","requires_migration":false}]}` | Object keys сортируются, array order сохраняется | `31724c4074f87333c77e097db6ac0bed68fa55480f00476f6468ee0ac63c9d71`; reversed array обязан дать другой digest |
| V3 additional key | Closed test object разрешает только `scope_classes`; input `{"scope_classes":["GLOBAL"],"extra":1}` | Нет canonical bytes | `ADDITIONAL_KEY`; digest не выпускается |
| V4 UNKNOWN retained | `{"count":{"status":"UNKNOWN","value":null}}` | Те же canonical bytes | `42a303f10981768555307f690f8c41f7ce7a4096dc987b493c88c2a5f069485e` |

Vectors входят inline в initial pytest. Raw SHA-256 тестируется отдельно от safe semantic digest.

## 7. Current stopped-backup acquisition

После отдельного будущего admission выполняется один stopped writer-excluded ordinary product backup. Это не metadata-only sweep и не запрос maintenance сейчас.

1. Backup доказывает stopped/writer exclusion, complete root/store roster и общий `cut_id`.
2. Сохраняются payload, WAL/SHM/sidecars, release/install descriptors и install receipt ref.
3. Backup verify на protected backup copies вычисляет aggregate schema/catalog/format/ledger classes.
4. Descriptor заполняет present и proven-absent members, typed UNKNOWN/PARTIAL без placeholders.
5. Final backup manifest/receipt запечатывает descriptor после его создания.
6. Offline join с install receipt/declarations создаёт отдельный compatibility decision record.

Original DB metadata readback не выполняется. Будущий real cut обязан использовать separately admitted protected-copy method с nofollow/noatime custody, detached copy-only safe reads, source identity/hash before/after и отсутствием sidecar creation at source.

Raw rows, credentials, live/absolute paths, account/profile names и protected values в safe descriptor не попадают. Backup становится P0 только при полном P0 contract и отдельном acceptance.

До такого cut release declarations могут быть подготовлены, но current install_binding/deployment/cohorts/compatibility остаются UNKNOWN и existing-data upgrade остаётся HOLD.

## 8. Equality, compatibility, provenance и failure outcomes

- **Equality:** равные canonical projections при fully observed fields. Не доказывает WRITE/MIGRATE/rollback compatibility.
- **Compatibility:** только explicit directional edge с exact release+generation, preconditions и positive qualification. READ ≠ WRITE; forward MIGRATE ≠ backward write; RESTORE_ONLY ≠ START.
- **Restored provenance:** новый restore receipt с новой target/operation identity и неизменными source refs. Не меняет source generations/current original install identity.

| Состояние | Outcome |
| --- | --- |
| Missing/stale/unbound required value | UNKNOWN; dependent HOLD |
| Authentic sources conflict | CONFLICT; сохранить все, не выбирать newest |
| Observed differs from expected | MISMATCH/HOLD |
| DRAFT/WITHDRAWN/HOLD/missing/wrong-hash attestation | DECLARATION_REJECTED до exposure/write |
| Explicit incompatible edge | INCOMPATIBLE; operation rejected |
| Partial cut/writer exclusion not proven | INVALID_CURRENT_CUT |
| Digest mismatch | DIGEST_MISMATCH/HOLD |
| Additional key/noncanonical array | SCHEMA_MISMATCH до digest |
| Nonmigration edge | NullableMigration NOT_APPLICABLE/null, не placeholder SHA |
| Proven absent backup member | PRESENT=ABSENT + MemberDigest NOT_APPLICABLE/null |
| PARTIAL/UNKNOWN count | Typed count; не zero и не exact equality |
| Populated WAL | Сохранить class/bytes; нет WAL-R2/main-only credit |
| Possible target write без backward-write edge | ROLLBACK_FORBIDDEN; P1 + separately admitted recovery |
| Incomplete restore provenance | RESTORE_PROVENANCE_UNKNOWN; no START |

`NOT_APPLICABLE` допустимо только при genuine absence операции/member/migration. Оно не заменяет UNKNOWN.

## 9. Logical installer/recovery interfaces, не initial implementation

`validate_release_declaration` в будущем release pipeline проверяет schema и полный §3 acceptance relation, включая positive PASS/independence и artifact-family hashes. Он отклоняет invalid declaration до exposure/write и никогда не редактирует выпущенную declaration: новое решение = новый digest + supersedes + новый review.

`evaluate_upgrade` требует:

1. Valid qualified target declaration.
2. Committed runtime install binding.
3. Complete existing-data stopped backup или explicit fresh-install empty-cohort branch.
4. Exact compatibility/migration edge и complete cohorts/effects.
5. Все P0/exposure/recovery gates.

`evaluate_recovery` сохраняет sealed points/P1/UNKNOWN, отличает forward recovery от full restore, создаёт новый provenance receipt и не выполняет P0 overlay/replay/code-only post-write rollback. START остаётся отдельным admission.

Эти interfaces описывают safety contract, но их raw validators и command integration не входят в initial phase. OR7 не изменяется.

## 10. Exact initial versus deferred implementation boundary

### 10.1 Initial G1 — только после focused R2 acceptance

Разрешены исключительно:

1. `validate_release_data_format` для точного schema `release/metadata/data-format.json`.
2. `validate_backup_observed_format` для точного schema `metadata/observed-format.json`.
3. `canonical_json_bytes` и `canonical_safe_digest` по §5–6.
4. Pure `evaluate_qualified_acceptance` над normalized synthetic facts по §3; это не raw attestation validator.
5. `DRAFT_UNATTESTED` Core315/Source424 declaration inputs с exact accepted source lineage, UNKNOWN generation values и draft classes/edges для product-owner/reviewer decisions.
6. Pure/synthetic pytest tests по §11.

Static source-derived classes/edges не являются current compatibility или migration approval.

Запрещены в G1:

- raw receipt/attestation/restore-provenance validators;
- changes/integration в existing release/install/backup commands;
- install/backup/capture/restore/migration/product execution;
- installed-tree или real-user-row reads;
- parallel CLI, daemon, exporter, collector, fixture framework;
- присваивание generation IDs/numbers или выпуск qualified declarations.

### 10.2 Deferred G2 — separate later implementation design+acceptance

Требуют отдельного design и acceptance:

- raw producer/reviewer attestation validators;
- runtime install receipt и restore-provenance validators;
- release artifact/signing pipeline integration;
- existing installer/upgrade command integration;
- existing backup command/descriptor byproduct integration;
- recovery command integration.

Даже после G2 real stopped cut, exposure/write/migration/restore/install требуют своих отдельных admissions. Ни G1, ни G2 не разрешают parallel CLI/daemon/exporter/collector.

## 11. Minimal paths и focused pytest plan

Artifact-relative paths сохранены:

```text
Source release tree:
  release/metadata/data-format.json
  release/metadata/install-descriptor.json
  release/metadata/provenance.json

Immutable release family:
  provenance/data-format.json
  provenance/install-descriptor.json
  provenance/release-provenance.json
  provenance/release-producer-attestation.json
  provenance/release-review-attestation.json

Existing install metadata root:
  receipts/<install_operation_id>.json

Ordinary product backup:
  manifest.json
  metadata/observed-format.json
  metadata/runtime-install-receipt.json
  metadata/restore-provenance.json       # restored artifact family only
```

Initial implementation использует Python stdlib `json`, `hashlib`, `pathlib` и существующий pytest runner. Единственный planned test file: `tests/test_product_metadata.py`.

Tests — existing pytest function style с `tmp_path` и `monkeypatch`, где полезны; inline credential-free synthetic fixtures. Не использовать `unittest.TestCase`, `unittest.main` или новый fixture framework. До acceptance tests не запускать; после acceptance — только focused scope штатной pytest command репозитория.

### 11.1 Initial pure tests

- V1–V4 fixed vectors, reversed order-sensitive array и self-digest exclusion.
- Exact required keys, additional/duplicate/missing key rejection для каждого nested object.
- Каждый set-like array ordering/uniqueness и precondition order preservation.
- READ/COMPATIBLE без migration и INCOMPATIBLE без migration используют NOT_APPLICABLE/null.
- MIGRATE/REQUIRES_MIGRATION/migration precondition требуют PRESENT digest; UNKNOWN остаётся HOLD.
- Present/absent/unknown backup member и sidecar grammar; absence не имеет fake SHA.
- OBSERVED zero отличается от PARTIAL и UNKNOWN count; PARTIAL bounds валидируются.
- DRAFT legacy input сохраняет historical UNKNOWN и не получает generation ID.
- Full cohort roster, populated WAL и writer-exclusion/cut failures.
- Raw SHA и safe digest остаются разными доменами.

### 11.2 Pure qualified-acceptance tests над normalized facts

- valid producer PASS + independent reviewer PASS + all matching hashes => ACCEPT;
- reviewer HOLD => REJECT;
- producer HOLD => REJECT;
- WITHDRAWN и DRAFT_UNATTESTED => REJECT;
- missing producer или reviewer attestation => REJECT;
- wrong declaration/provenance/payload/release/source-receipt hash => REJECT;
- stale artifact family/final manifest mismatch => REJECT;
- unresolved identity, reviewer=author/producer или participated_in_authorship=true => REJECT;
- valid legacy PASS chain требует new-qualified provenance и не сообщает historical discovery.

Эти tests не добавляют attestation JSON validator и не создают release artifacts.

## 12. Offline legacy qualification и решения владельцев

После G1 acceptance можно подготовить DRAFT declarations из accepted Core315/Source424 sources без installed-tree/user-row reads:

- exact source commit/receipt/project/variant refs;
- static schema/catalog/trigger/cache/ledger/migration classes;
- accepted IC1 evidence и draft directional edges;
- явный DRAFT/UNKNOWN status до owner/producer/reviewer решений.

Product owner определяет generation ID policy и compatibility/rollback policy. Release producer создаёт release declaration/artifact и producer PASS. Independent non-author reviewer проверяет exact bytes/evidence и выдаёт PASS/HOLD. Installer/backup maintainers работают только в deferred G2 после отдельного acceptance.

Будущий stopped snapshot нужен только для current binding/cohorts/WAL/ledger/effects. Он сейчас не запрашивается. Offline validators/drafts не доказывают current state или migration.

## 13. Traceability и independent re-review questions

| IC2 remainder | R2 source |
| --- | --- |
| Attribution/current deployment | Backup cut proof + committed runtime install receipt |
| Cohorts/schema/format/WAL/sidecars | Observed descriptor на protected backup copies |
| Recovery/effect/install classes | Ordinary backup manifest |
| Generation declarations | Release declaration + positive producer/reviewer attestations |
| Compatibility attestation | Exact declaration/edge evidence + separate decision record |
| Restored lineage | New restore provenance receipt |

Focused re-review R2 должен ответить:

1. Требуют ли оба qualified statuses producer PASS и independent reviewer PASS со всеми matching hashes?
2. Отклоняются ли WITHDRAWN, HOLD, missing/stale/wrong-hash и ambiguous identity до exposure/write?
3. Сохранён ли ациклический source→attestation→final-manifest lineage?
4. Ограничен ли initial phase ровно двумя named schema validators, canonical digest, DRAFT inputs и pure pytest без product integration?
5. Отложены ли raw receipt/attestation/restore validators и existing-command integration в separate design+acceptance?
6. Закрыты ли exact object key sets и additional-key rejection?
7. Однозначен ли порядок каждого array, включая nested arrays и единственный order-sensitive precondition list?
8. Воспроизводимы ли V1–V4 и исключены ли self-digest inputs?
9. Разрешены ли nonmigration edges без fake digest?
10. Представлены ли absent members и UNKNOWN/PARTIAL counts без fake zero/SHA?
11. Используются ли pytest functions, `tmp_path`/`monkeypatch`, без unittest/new framework?
12. Сохранены ли full cohorts/WAL/UNKNOWN/no-replay/P0/P1/rollback/restore gates?
13. Остаётся ли current state UNKNOWN до separately admitted stopped backup?
14. Не создаются ли historical generation values, parallel CLI/daemon/exporter/collector или OR7 changes?
15. Требует ли следующий SHA focused non-author re-review перед любой реализацией?

## 14. Acceptance boundary

R2 требует focused independent non-author re-review нового exact SHA. PASS разрешит только bounded initial G1: два named validators, canonical digest, normalized pure acceptance predicate, DRAFT legacy inputs и pure pytest tests.

Product integration, raw receipt/attestation/restore validators, real backup/capture/restore/install/migration и current-state collection этим PASS не разрешаются. Исторические evidence не переписываются. `live_effects=0`, `execution_authority=NONE`, `release_freeze=true`.
