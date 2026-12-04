# Product candidate — metadata and data-generation architecture R1

**Статус:** `PROPOSED_R1_AWAITING_ARCHITECTURE_ACCEPTANCE`.

**Область:** architecture-only. Код, миграции, install, backup/capture/restore, native/integrated execution и обращения к live/VM/DEV/Gateway/product не выполняются. OR7 immutable и не меняется этой архитектурой.

**Полномочия:** `live_effects=0`, `execution_authority=NONE`, `release_freeze=true`.

## 1. Решение организационного тупика

Больше не требуется найти или повторно запросить historical saved attestation, которого нет. Документ `OR8-IC2-MINIMUM-METADATA-REQUEST-2026-12-03.md`, SHA-256 `fead0e3477a37fe880649fa73f0f69f9a876ed775cefce94df800927ceaf66c5`, остаётся перечнем необходимых сведений, но его ожидание готового historical record не является будущей зависимостью архитектуры.

`IC2-COHORT-CONTRACT.json`, SHA-256 `08751aa6ce9616ee51ca9ff9bd126937624e1cbc56f8f5036b419f03f35d7049`, и `IC2-GENERATION-RECOVERY.json`, SHA-256 `247c81ee83d05637eddc6bc97d6094aa3f7e0a1f64d58204181b3eeb7539a066`, остаются controlling для cohort roster, P0/P1, no-replay, post-write rollback и recovery boundaries. R1 меняет только архитектуру получения metadata, не эти safety semantics.

Архитектура разделяет четыре разных факта:

1. **Declared release format:** какие format/generation и migration semantics выпускает release producer.
2. **Installed release binding:** какой exact release/declaration выбран текущей установкой.
3. **Observed stopped data:** какие schema/catalog/WAL/ledger/cohort classes фактически находятся в одном stopped backup cut.
4. **Restored provenance:** из какого backup/cut и через какую операцию получен restored target.

Ни один из этих фактов не подменяет другой. Schema 31, FTS 3, receipt number, OR7 A/B/C label и synthetic generation не становятся product data generation.

До будущего отдельно допущенного stopped backup текущие deployment/cohort binding остаются `UNKNOWN`. Это больше не останавливает выпуск source-controlled release declarations и подготовку offline validators/tests после acceptance архитектуры.

## 2. Штатные источники и их lineage

| Необходимое сведение | Authoritative источник | Когда создаётся | Что доказывает |
| --- | --- | --- | --- |
| Release identity, source commit/tree, native/project/variant pins | Source-controlled `release/metadata/install-descriptor.json` и `provenance.json`, затем неизменные копии в release artifact | При сборке release | Идентичность выпуска, не current deployment |
| Product data generations, format classes, directional compatibility/migration/rollback | Source-controlled `release/metadata/data-format.json`, release commit/receipt, producer/reviewer attestations | Вместе с release | Новую authoritative declaration и её основания |
| Exact release выбран установкой | Runtime install receipt в существующем install metadata root | Штатным install/upgrade operation | Binding release artifact ↔ declaration ↔ install operation |
| Current stopped schema/catalog/format/WAL/ledger/cohort | `metadata/observed-format.json` внутри обычного product backup; при соблюдении всех P0 требований тот же cut может быть отдельно принят как P0 | Как побочный результат supported stopped backup и его verify pass | Фактическое состояние одного cut |
| Workspaces, caches, runtime/effect receipts, protected install-state classes | Ordinary backup manifest и его role inventory | Во время того же backup cut | Aggregate recovery inventory без protected bytes |
| Current release ↔ cohort compatibility | Join runtime install receipt + backup descriptor + release declarations/compatibility edges | После backup, offline | Решение для конкретной установки/cut |
| Restored lineage | Restore receipt, добавленный к новому target/evidence, со ссылками на исходные sealed artifacts | При будущем отдельно допущенном restore | Происхождение копии, не новое historical generation |

Metadata acquisition является частью release/install/backup operations. Отдельного collector, exporter, operator metadata CLI или периодического inventory process нет.

### 2.1 Почему runtime receipt и backup оба необходимы

Install receipt может быть полностью authentic, но не описывать последующие data writes. Backup descriptor описывает данные, но без install receipt не доказывает, какой release их создавал/читал. Только совпадающий `release_declaration_sha256`, install identity и `cut_id` связывают оба домена.

Исторические descriptors можно сохранять как evidence. Нельзя объединять release из одного времени, cohort из другого и WAL из третьего в один `current` record.

## 3. Release-time authoritative declaration

### 3.1 Происхождение

Product owner определяет compatibility/rollback policy. Release producer помещает declaration в source tree и выпускает её вместе с exact release. Reviewer проверяет source lineage и migration claims. Producer attestation связывает reviewed source с release artifact; reviewer attestation не является наблюдением установленной системы.

Declaration обязана ссылаться на:

- source commit/tree и exact native/project/variant receipts;
- конкретные schema/catalog/migration/ledger source files и их SHA-256;
- migration declaration с preconditions, write boundary и failure semantics;
- pure/synthetic qualification evidence и независимый review;
- явный directional compatibility map.

Compatibility не выводится из одинакового SQLite/FTS version, успешного parse или одинаковых имён колонок.

### 3.2 Legacy Core315/Source424

Если старого authoritative numeric product generation нет, поле historical value остаётся `UNKNOWN`. После source review release producer может выпустить **новую квалифицированную declaration** для exact historical release commit/receipt со статусом:

`LEGACY_NEWLY_QUALIFIED_DECLARATION`.

Такая declaration обязана содержать:

- `provenance.historical_generation_discovered=false`;
- `provenance.historical_generation_value=null`;
- `provenance.declaration_origin=NEW_SOURCE_QUALIFIED_DECLARATION`;
- exact historical release commit/receipt/artifact pins;
- список accepted static evidence; release family отдельно добавляет новые reviewer/producer attestations по ациклической схеме §4.2;
- `supersedes` только на прежние declarations, а не на «обнаруженные старые значения».

Это новая декларация о старом release, а не утверждение, что значение существовало исторически. R1 не присваивает числа, токены или generation IDs.

## 4. Minimal exact schemas

Все обязательные поля должны присутствовать. `null` не заменяет отсутствующее поле; допустимое неизвестное значение кодируется явным `UNKNOWN` в enum/status и перечисляется в `unknowns[]`.

### 4.1 `release/metadata/data-format.json`

```text
schema = friday.product.release-data-format.v1
declaration_id
status = DRAFT_UNATTESTED | QUALIFIED_DECLARATION |
         LEGACY_NEWLY_QUALIFIED_DECLARATION | WITHDRAWN
issued_at
issuer = {role, identity_ref}

release = {
  product, release_id, source_commit, source_tree,
  native_receipt_sha256, project_map_sha256,
  variant_id
}

provenance = {
  declaration_origin,
  historical_generation_discovered,
  historical_generation_value,
  supersedes[],
  source_refs[] = {path, sha256, role},
  migration_evidence_refs[] = {path, sha256, role}
}

stores[] = {
  store_kind,
  scope_classes[],
  generation_id,
  format_projection = {
    sqlite_schema_class,
    fts_storage_class,
    catalog_classes{},
    occurrence_class,
    display_trigger_class,
    display_cache_class,
    uid_cohort_class,
    ledger_contract_class,
    ack_column_class,
    origin_marker_class,
    durable_sidecar_classes[]
  },
  migration_declaration_sha256
}

compatibility[] = {
  edge_id,
  source_release_id, source_generation_id,
  target_release_id, target_generation_id,
  operation = READ | WRITE | MIGRATE | RESTORE,
  result = COMPATIBLE | INCOMPATIBLE | REQUIRES_MIGRATION |
           RESTORE_ONLY | UNKNOWN,
  preconditions[],
  migration_declaration_sha256,
  evidence_refs[] = {path, sha256, role}
}

unknowns[]
```

`generation_id` — stable product-owned identifier внутри declaration; R1 не предписывает numeric representation. Release ID и generation ID разрешены в edge только при exact match соответствующих release receipts/declarations во время decision. Дублирующиеся или противоречивые edges дают `CONFLICT`, а не выбор последнего значения.

### 4.2 Source-controlled install/provenance descriptors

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

Build-time `release-producer-attestation.json`:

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
```

Build-time `release-review-attestation.json`:

```text
schema = friday.product.release-review-attestation.v1
release_id
source_commit
data_format_declaration_sha256
source_provenance_sha256
release_payload_tree_sha256
reviewer_identity_ref
reviewed_at
result = PASS | HOLD
```

Release artifact содержит неизменные копии source JSON, payload и build-time attestations. Builder receipt связывает source inputs и payload tree, не финальный outer manifest. Финальный artifact manifest последним закрепляет source JSON, payload tree и attestations по raw-byte SHA-256. Ни source JSON, ни attestation не содержит digest финального manifest, который его включает. Это исключает self-digest cycles; runtime receipt ссылается на уже готовый final manifest и declaration.

### 4.3 Runtime install receipt

Receipt записывается в существующий install metadata root как `receipts/<install_operation_id>.json`:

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

Receipt подтверждает install binding только при `COMMITTED`. `REFUSED/FAILED/UNKNOWN` не даёт current release PASS.

### 4.4 `metadata/observed-format.json` в product backup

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
  runtime_install_receipt_sha256 = sha256 | UNKNOWN,
  release_artifact_manifest_sha256 = sha256 | UNKNOWN,
  release_declaration_sha256 = sha256 | UNKNOWN,
  release_id = value | UNKNOWN,
  generation_bindings[] = {store_kind, generation_id = value | UNKNOWN},
  binding_status = MATCH | MISMATCH | UNKNOWN
}

deployment = {
  release_class,
  project_pin_match = MATCH | MISMATCH | UNKNOWN,
  expected_role_relation_counts = {
    saved_equal, expected_variant, missing,
    unexpected_or_different, unknown
  },
  safe_project_role_map_sha256,
  native_receipt_match = MATCH | MISMATCH | UNKNOWN,
  variant_id
}

cohorts[] = {
  scope_class = GLOBAL | PROFILE | SHARED,
  store_kind,
  equivalent_store_count,
  observation_status = OBSERVED | PARTIAL | UNKNOWN,
  format_projection = {
    sqlite_schema_version,
    fts_storage_version,
    occurrence_column,
    display_trigger_class,
    display_cache_class,
    uid_cohort_class,
    ledger_contract_class,
    ack_column_class,
    origin_marker_class,
    wal_class = ABSENT | EMPTY | POPULATED | UNKNOWN,
    shm_present = ABSENT | PRESENT | UNKNOWN,
    durable_sidecar_classes[],
    catalog_classes{}
  },
  format_descriptor_sha256,
  source_backup_members[] = {member_class, raw_sha256, observation_class}
}

recovery_role_counts = {
  workspace_cache_runtime{},
  effect_receipt_classes{},
  protected_install_state_class,
  route_ledger_classes{},
  delivery_ledger_classes{},
  unknown_effect_classes[]
}

declared_compatibility = {
  compatibility_attestation_sha256 = sha256 | UNKNOWN,
  source_release_id = value | UNKNOWN,
  target_release_id = value | NOT_APPLICABLE | UNKNOWN
}

unknowns[]
```

`backup_payload_manifest_sha256` относится к payload/cut manifest, созданному до descriptor. Backup verify receipt и финальный backup manifest создаются после descriptor и ссылаются на его raw SHA-256, а не наоборот. Позднейший compatibility decision — отдельный immutable record, ссылающийся на descriptor и release declarations; observed descriptor после него не переписывается. Это исключает backup self-digest cycles и сохраняет наблюдение отдельно от решения.

Все stores одного scope class и `store_kind`, включая `SESSION_STATE`, `ROUTE_LEDGER`, `DELIVERY_LEDGER`, обязаны быть представлены. Три session DB не закрывают route/delivery ledger. `POPULATED` WAL сохраняется как факт; это не WAL-R2 credit и не разрешение checkpoint/regenerate.

## 5. Canonical safe digest

Есть два разных digest:

1. **Raw SHA-256** конкретного JSON/backup member для custody.
2. **Safe semantic digest** нормализованной projection без запрещённых данных.

Для safe semantic digest после acceptance используется только stdlib-совместимая каноническая форма:

- UTF-8 JSON, object keys сортированы, separators `,` и `:`, без whitespace и trailing newline;
- `ensure_ascii=false`, `allow_nan=false`; floats запрещены, integers ограничены signed 64-bit;
- field names, enums, digest-bearing identifiers, timestamps и digest values — ASCII; произвольный free text не входит в semantic projection, а передаётся отдельной raw digest reference; digest — lowercase SHA-256 hex;
- duplicate keys запрещены;
- set-like arrays сортированы по каноническим element bytes; порядок order-sensitive arrays сохраняется;
- `UNKNOWN` включается в bytes, а не опускается;
- digest input = ASCII domain separator `friday.product.metadata.digest.v1\0` + canonical JSON bytes;
- `format_descriptor_sha256` вычисляется над `format_projection`, не содержащим само digest field;
- semantic digest не является подписью, producer attestation или proof of current binding.

В canonical projection запрещены raw rows, document/log content, credentials, tokens, profile/account names, live/absolute paths, key/quote material и runtime socket details. Backup member refs используют class + raw digest, не live pathname.

## 6. Получение согласованного current состояния

После отдельного будущего admission выполняется **один остановленный writer-excluded ordinary product backup**. Это не metadata-only operator sweep и не запрос maintenance сейчас.

Порядок:

1. Штатный backup подтверждает stopped state, writer exclusion, полный root/store roster и единый `cut_id`.
2. Тот же backup сохраняет payload, sidecars, release/install descriptors и runtime install receipt ref.
3. Backup verify pass на protected backup copies вычисляет aggregate schema/catalog/format/ledger classes и помещает их в `metadata/observed-format.json`.
4. Все global/profile/shared stores, WAL/SHM и sidecar absences принадлежат тому же `cut_id`.
5. Backup manifest и observed descriptor получают raw SHA-256 и independent review.
6. Только затем offline join с install receipt и release compatibility map даёт current decision.

Original DB не открывается для metadata readback. Protected copies не содержат в descriptor raw rows/credentials/live paths. Если backup соответствует полному P0 contract и отдельно принят, его можно использовать как P0; обычный backup автоматически P0 не становится.

До такого cut:

- release declarations могут быть готовы;
- legacy source compatibility может быть reviewed;
- `deployment.*`, current `install_binding`, observed cohorts и actual current compatibility остаются `UNKNOWN`;
- activation/upgrade решение, требующее current data, остаётся HOLD.

Нельзя собрать current record из несвязанных historical descriptors.

## 7. Equality, compatibility и restored provenance

### Exact equality

Два safe projections равны, если их canonical bytes/digests равны и все обязательные поля observed. Equality подтверждает одинаковую format projection. Оно не доказывает directional write/migration/rollback compatibility и не связывает projection с current deployment без install receipt/cut proof.

### Declared compatibility

Compatibility существует только как explicit directional edge с exact source/target release+generation, operation, preconditions, migration evidence и producer/reviewer attestation. `READ` не означает `WRITE`; successful `MIGRATE` forward не означает backward write; `RESTORE_ONLY` не разрешает START.

### Restored provenance

Restore создаёт новый restore receipt с новым target/operation identity и неизменными ссылками на source backup/cut/install receipt/declarations. Он не меняет historical values и не делает restored target текущей исходной установкой. После restore требуются whole-inventory readback и отдельный causal START admission.

## 8. Installer и recovery interfaces

Это логические интерфейсы существующих release/install/backup/recovery commands, не новые CLI.

### 8.1 Release producer

`validate_release_declaration`:

- проверяет schema, exact release pins, attestations, unique stores/edges и digest refs;
- отклоняет `DRAFT_UNATTESTED`, missing lineage, conflicting edges и неподписанную legacy declaration;
- включает declaration только в immutable release artifact;
- никогда не меняет уже выпущенную declaration: новое решение = новый digest + `supersedes` + новый review.

### 8.2 Installer/upgrade preflight

`evaluate_upgrade(target_release, runtime_receipt, stopped_backup_descriptor)`:

1. Проверить release declaration до selector exposure или data write.
2. Проверить committed install binding и один complete stopped backup cut.
3. Проверить exact source/target release+generation и explicit compatibility/migration edge.
4. Проверить all cohorts, sidecars, ledger/effect UNKNOWN и recovery prerequisites.
5. Только `ALLOW` разрешает последующий отдельно допущенный transition.

Fresh install без существующих данных требует explicit `FRESH_INSTALL` + `fresh_install_empty_cohort_allowed=true`; отсутствие backup не должно маскироваться под UNKNOWN upgrade.

Missing/invalid/unreviewed/incompatible declaration отклоняется **до exposure/write**. Missing current backup для existing-data upgrade также HOLD до exposure/write.

### 8.3 Backup

Supported backup сохраняет release declaration и install receipt refs вместе с payload. Он не переписывает declaration под наблюденные данные. Observed mismatch сохраняется как факт и блокирует dependent transition.

### 8.4 Recovery

`evaluate_recovery(point, candidate_release, restored_provenance)`:

- проверяет sealed backup/P0/P1, writer exclusion, complete custody и declarations;
- отличает compatible forward recovery от full stopped restore;
- сохраняет P1 и UNKNOWN после possible writes;
- не использует P0 overlay или code-only rollback;
- создаёт новый restore provenance receipt без изменения source generations;
- не разрешает dispatch/START без отдельных gates.

OR7 не модифицируется. Будущий product envelope может предоставлять declarations существующему компоненту только через отдельно принятый interface; эта архитектура не обходит его текущие refusals.

## 9. UNKNOWN/MISMATCH/failure outcomes

| Состояние | Класс | Обязательный результат |
| --- | --- | --- |
| Required field отсутствует, stale или не bound к cut | `UNKNOWN` | Dependent decision HOLD; не подставлять default |
| Authentic sources противоречат друг другу | `CONFLICT` | Сохранить все; не выбирать удобное/newest |
| Exact observed value отличается от expected | `MISMATCH` | HOLD до отдельного reviewed решения |
| Declaration отсутствует/invalid/unattested | `DECLARATION_REJECTED` | Reject до exposure/write |
| Explicit edge запрещает operation | `INCOMPATIBLE` | Reject operation; generations не переписывать |
| Backup partial или writer exclusion не доказан | `INVALID_CURRENT_CUT` | Не использовать как current/P0 |
| Safe/raw digest mismatch | `DIGEST_MISMATCH` | HOLD и сохранить evidence |
| Populated WAL | `POPULATED` | Сохранить bytes/class; нет WAL-R2/main-only credit |
| Restore provenance incomplete | `RESTORE_PROVENANCE_UNKNOWN` | Не активировать restored target |
| Possible target write без backward-write edge | `ROLLBACK_FORBIDDEN` | P1 + forward recovery/full restore только по отдельному admission |
| Legacy historical value отсутствует | `UNKNOWN` historical fact | Разрешена только новая явно qualified declaration, не «discovery» |

`NOT_APPLICABLE` допустимо только для действительно отсутствующей операции/роли, например source backup у fresh install. Оно не заменяет UNKNOWN.

## 10. Offline реализация после architecture acceptance

Без installed-tree и user-row reads можно:

1. Добавить stdlib validators для двух JSON schemas, canonical digest и decision functions.
2. Из accepted Core315/Source424 source commits/receipts подготовить `DRAFT_UNATTESTED` legacy declarations с exact source lineage.
3. Статически описать schema/catalog/trigger/cache/ledger/migration classes из exact sources и accepted IC1 evidence.
4. Подготовить compatibility/migration/rollback edges для reviewer/product-owner решения; не назначать generation IDs самостоятельно.
5. Проверить legacy declarations как `LEGACY_NEWLY_QUALIFIED_DECLARATION` только после producer/reviewer attestations.
6. Подготовить integration changes для существующих release/install/backup commands, не запуская product.

Нельзя offline установить current deployment binding, actual cohort/WAL/effect state или фактическую миграцию текущих данных.

### Чьи решения нужны

- **Product owner:** generation ID policy, directional compatibility/rollback policy, legacy declaration approval.
- **Release producer:** source-controlled declarations, release artifact integration и producer attestation.
- **Reviewer:** source/evidence/migration correctness и отсутствие historical-value fabrication.
- **Installer/backup maintainers:** byproduct receipt/descriptor integration в supported commands после acceptance.
- **Будущий stopped snapshot:** только current install binding, observed cohort/WAL/ledger/effect classes и actual current compatibility.

Ни maintenance window, ни stopped snapshot сейчас не запрашиваются.

## 11. Minimal paths, stdlib и tests после acceptance

### Fixed artifact-relative paths

```text
Source release tree:
  release/metadata/data-format.json
  release/metadata/install-descriptor.json
  release/metadata/provenance.json

Immutable release artifact:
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
  metadata/restore-provenance.json       # only for a restored artifact family
```

Implementation добавляется в существующие release/install/backup modules по месту, выбранному product owner; нового metadata daemon/CLI/exporter нет. JSON обрабатывается Python stdlib `json`, `hashlib`, `unicodedata` при необходимости, `pathlib`; tests — `unittest`, `tempfile`. Внешняя JSON-Schema библиотека не предполагается.

Минимальный test file после acceptance: `tests/test_product_metadata.py`, с inline synthetic fixtures, без нового fixture framework.

Focused pure/synthetic tests:

- canonical digest не зависит от key/set ordering и отклоняет duplicate keys, float/NaN, invalid enum и non-canonical digest;
- missing required field не превращается в compatible/default;
- UNKNOWN, MISMATCH, CONFLICT и INCOMPATIBLE имеют разные outcomes;
- equality не даёт write/rollback compatibility;
- explicit directional edge разрешает только указанную operation/preconditions;
- missing/unattested/incompatible declaration rejected before simulated exposure/write;
- fresh install не требует fake source backup, existing-data upgrade требует complete cut;
- all global/profile/shared + session/route/delivery cohorts обязательны;
- populated WAL сохраняется без SQL/WAL-R2 credit;
- restored provenance создаёт новый receipt и не меняет source declarations;
- legacy declaration требует new-qualified provenance и не сообщает discovered historical value;
- install receipt/backup/digest tampering отклоняется;
- same-cut/writer-exclusion failure блокирует current decision;
- никакие tests не открывают installed tree, real user rows или product runtime.

## 12. Traceability к минимальному IC2 remainder

| IC2 remainder | R1 источник |
| --- | --- |
| `attestation.*` | Backup operation/cut proof + install/review receipts |
| `deployment.*` | Runtime install receipt + same-cut backup manifest safe projection |
| `cohorts[].format_*` | Observed descriptor из backup protected copies |
| WAL/SHM/sidecars | Ordinary backup same-cut inventory |
| Recovery/effect/install counts | Ordinary backup manifest role inventory |
| `generation.source_real/target_real` | Release declarations; current applicability только через install receipt + backup join |
| `compatibility_attestation_sha256` | Producer/reviewer-backed declaration/compatibility evidence |
| Restored lineage | Restore provenance receipt, не generation rewrite |

Historical Core315/Source424 native/project/static evidence остаётся accepted input. OR7 A/B/C и synthetic fixtures не становятся current attestation.

## 13. Independent architecture-review questions

1. Достаточно ли release commit/receipt/artifact + producer/reviewer attestations связывают declaration с exact bytes?
2. Явно ли отличены new qualified legacy declarations от discovered historical values?
3. Не появляется ли скрытый collector/exporter или новый maintenance prerequisite?
4. Все ли release/install/backup metadata возникают как byproduct supported operations?
5. Доказывает ли один `cut_id` весь global/profile/shared/session/route/delivery/WAL/sidecar roster?
6. Невозможно ли получить current PASS из несвязанных historical descriptors?
7. Различены ли equality, directional compatibility и restored provenance во всех decision branches?
8. Отклоняются ли missing/incompatible declarations до earliest exposure/write?
9. Невозможно ли переписать generation ради rollback или стереть historical evidence?
10. Сохраняет ли descriptor populated WAL/UNKNOWN без незаслуженного credit?
11. Исключает ли canonical safe digest raw rows, credentials, live paths и protected values?
12. Остаётся ли OR7 immutable и не обходятся ли его admissions?
13. Можно ли реализовать validators/tests stdlib-only и без product runtime?
14. Остаются ли P0/P1, post-write rollback и restore/START gates неизменными?
15. Не требуется ли повторно запрашивать заведомо отсутствующий historical attestation?

## 14. Acceptance boundary

После architecture acceptance следующий шаг — ограниченная offline реализация validators/canonical digest и draft declarations с focused pure/synthetic tests. Это не разрешение на install/backup/capture/restore/migration или current-state collection.

До отдельного будущего stopped backup current deployment/cohort state остаётся UNKNOWN. Исторические evidence не переписываются. `live_effects=0`, `execution_authority=NONE`, `release_freeze=true`.
