# Metadata G2 — стык продукта, Recovery и Lifecycle R2

Авторский design only для `KIMI-ASTRA-PRODUCT-METADATA-G2-DESIGN-R2-20261204-C1`. Кими — интегратор. Original-Sol joint design PASS и новый CONTROL обязательны до правок реализации. HOLD и RELEASE FREEZE сохраняются. Этот документ не подтверждает текущую совместимость Core315 → Source424 и не открывает окно работ.

## 1. Закреплённые решения

Исходный [R1](PRODUCT-METADATA-G2-INTEGRATION-IMPLEMENTATION-DESIGN-R1.md) SHA `4385dd9e34254d649ff9f381cc62f184cc070d72fa85c265cfa779284c5f75ee` сохраняется. R2 наследует только closed типы/legacy record из R1 §2, границы raw-валидаторов и нормализации из §3, exact IC2 tuple из §4 и инварианты §8, с явными дельтами ниже. Blanket HOLD для MIGRATE, открытые альтернативы P1-A–P1-E и будущий список без CLI не наследуются. Reviewed [Integrated R3](PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md), [Metadata R2](PRODUCT-METADATA-ARCHITECTURE-R2.md), [Recovery R2](PRODUCT-RECOVERY-ARCHITECTURE-R2.md) и G1 сохраняются. Сопоставленный [Recovery G3/G4 R1](PRODUCT-RECOVERY-G3-G4-IMPLEMENTATION-DESIGN-R1.md) SHA `517d32491e8a7d790d70994e7bb063b0dc4a42093afdacf9da0fe39c582e9044` является **отдельным synthetic design**, не доказательством producer product capture или operational P0.

| R1 | Решение R2 |
|---|---|
| P1-A | Один закрытый product release manifest v2, byte-exact family и protected authority, historical Core315 и новая qualification family разделены. Если авторитетный вход отсутствует — STOP-TRUST, не новый издатель. |
| P1-B | Product observed-format v2, bundle/seal v3, payload v2. Одно точное сопоставление тегов/членов. Поздняя legacy-привязка. Recovery owner отдельно реализует product capture, synthetic G3/G4 не расширяется. |
| P1-C | Одна canonical Metadata R2 receipt v1 и physical proof в существующем журнале J. Продвижение только после терминального joined readback, без combined successor и второй receipt. |
| P1-D | Единственный `J/start.permit` и explicit parameter принятого helper. Product provider получает actual bounded stock observations и живые locks, а не fixture authority. Нет second flock или тайного live допуска. |
| P1-E | Pre-copy identity отделена от observed generation. Exact per-store WRITE или MIGRATE только после sealed P0. Незавершённый product mapping — STOP-GENERATION, а не копирование declared label. |

`RawSha` и opaque `ReleaseId` из R1. Конечный closed JSON, без duplicate/extra keys, float или fictitious SHA. Semantic digest — Metadata R2 domain/canonical rules. Raw SHA по фактическим bytes. Тестовые фабрики не являются полями product request и не создают настоящий допуск.

## 2. Qualification family и lineage

Product `MANIFEST.json` сохраняет root keys `kind,product,release_id,allocation_sha256,provenance,managed_plugins,entries`, переключается только по `kind="friday.product.release-manifest.v2"`. Сохраняются текущие type/mode/path/raw SHA и roster для native и managed plugins. Ровно следующие поля `provenance` и file members:

| Ключ | File member |
|---|---|
| `source_commit,source_tree,variant` | Строгие значения v1, не отдельные файлы |
| `native_receipt_sha256,project_sha256,runtime_lock_sha256` | `metadata/native-receipt.json`, `metadata/project.json`, `metadata/runtime-lock.json` |
| `stamp_sha256,source_receipt_sha256` | `hermes-agent/install-stamp.json`, `hermes-agent.source.json` |
| `declaration_sha256,install_descriptor_sha256,release_provenance_sha256` | `provenance/data-format.json`, `provenance/install-descriptor.json`, `provenance/release-provenance.json` |
| `producer_attestation_sha256,review_attestation_sha256,builder_receipt_sha256` | `provenance/release-producer-attestation.json`, `provenance/release-review-attestation.json`, `provenance/release-builder-receipt.json` |
| `migration_declaration_sha256` | `provenance/migration-declaration.json`, обязателен при qualified migration edges. Иначе null **и файла нет**. |

Никакого wildcard в этих каталогах, v1 reader и bytes остаются. Source tree `release/metadata` не является второй runtime-копией. Manifest inventory перечисляет оба разрешённых служебных каталога вместе с точными file entries. R2 attestation/install/provenance record keys и independence остаются закрытыми. Builder receipt берётся из existing independently admitted build evidence. Его raw SHA, проверенный payload tree, source/commit/tree/variant, release source receipt и producer/reviewer subject должны согласоваться **до** выбора артефакта. Payload tree hash не включает собственную аттестацию/final manifest. Detached `ADMISSION.json` сохраняет closed v1 envelope и привязывает v2 final manifest/qualification by raw digest. SHA не аутентифицирует издателя. В `release-add` и при выборе target требуется exact admitted family с resolved producer, независимым reviewer и trusted authority из §6.

**Legacy.** Не переупаковывать и не переприсваивать Core315. Положительная атрибуция historical release ID, manifest SHA, byte-exact source/native receipts, marker и project/runtime proof приходит из принятого handoff. Новая immutable family для `LEGACY_NEWLY_QUALIFIED_DECLARATION` хранится как отдельное защищённое qualification evidence того же operator custody под raw manifest SHA, не под вторым release ID в S. На исторический artifact ссылаются exact `source_refs` R2 (fixed role `HISTORICAL_RELEASE_MANIFEST` и source receipt). Release triple в IC2 содержит historical `source_manifest_sha256`, новая `source_qualification_family_sha256` идёт только в exact decision evidence. Оба provenance chains проверяются, один не замещает другой. `historical_generation_discovered=false` и UNKNOWN/null сохраняются. Это не присвоение фактов текущему поколению.

Если нет уже признанного operator custody/producer/reviewer identity и точного authoritative build evidence, **STOP-TRUST(P1)** до release admission. Минимальный внешний шаг — предъявить уже разрешённый trusted root и точных издателей/проверенные pins на один переход. Если такого субъекта/границы нет, Кими возвращает владельцу узкий выбор trust boundary. Этот design не расширяет прежние права и не переносит индивидуальный Source424 допуск в product pipeline.

## 3. Tagged wire и производитель P0

Один product discriminator `friday.product.backup-observed-format.v2`, Recovery `friday.product-backup-bundle.v3` / `friday.product-backup-seal.v3` и неизменный payload v2. В observed v2 exact root R2 §4.6 плюс `source_observation_id,source_binding`. В normal `install_binding` остаётся exact R2. В legacy это те же поля без runtime-only ключа. Точный union `source_binding`:

~~~text
{kind:"TYPED_INSTALL", runtime_install_receipt_sha256:RawSha,
 legacy_source_binding_sha256:"NOT_APPLICABLE"}
  -> metadata/runtime-install-receipt.json
{kind:"LEGACY_SOURCE_BINDING",
 runtime_install_receipt_sha256:"NOT_APPLICABLE_LEGACY_SOURCE_BINDING",
 legacy_source_binding_sha256:RawSha,
 legacy_source_binding_member:"metadata/legacy-source-binding.json"}
  -> metadata/legacy-source-binding.json
~~~

Для typed raw SHA тега равен OBSERVED digest в install_binding. У обоих вариантов ровно один branch member и same tag в final. Закрытый каталог product bundle имеет `payload-manifest.json,metadata/,manifest.json,archive.tar,seal.json`, а `metadata/` — только `observed-format.json` и selected member. Exact JSON roster в tar такой же без вложенных `archive.tar/seal.json`, плюс полный inventory payload, включая declared absence. Payload identity формируется раньше descriptor. Late legacy member входит в final+archive bindings, не в уже sealed digest payload manifest. Final v3 — ключи v2 с заменой runtime-only SHA на `source_binding`, добавлением `source_observation_id` в existing `source_cut`, закрытым `release_selection` ниже и полем `parent_p0_full`. Seal v3 — ключи v2 минус runtime-only SHA, tag/roster/full parent связываются через actual final SHA и archive SHA. Никакого дополнительного seal.

~~~text
observed.backup_id               = payload.recovery_point_id = final/seal.recovery_point_id
observed.backup_operation_id     = payload.backup_operation_id = final/seal.backup_operation_id
observed.backup_payload_manifest_sha256 = raw(payload) = final/seal.payload_manifest_sha256
observed.cut_id                  = payload.source_cut_id = final.source_cut.cut_id = seal.source_cut_id
observed.source_observation_id   = final.source_cut.source_observation_id = staged/second observation id
observed.source_binding          = final.source_binding
raw(observed)                    = final/seal.observed_format_sha256
raw(selected member)             = exact RawSha in source_binding (same inside and outside archive)
raw(final), raw(archive)         = seal.manifest_sha256, seal.archive_sha256
~~~

`release_selection={current,previous,journal_referenced[]}`. `current` и каждый сохранённый ref — закрытые `{status:"OBSERVED",release_id:ReleaseId,manifest_sha256:RawSha}` либо `{status:"UNKNOWN",release_id:null,manifest_sha256:null}`. `previous` той же формы либо null при доказанном отсутствии predecessor. UNKNOWN не даёт ALLOW. Journal refs сортируются unique по canonical value. В P0 `parent_p0_full=null`. В P1 это весь six-field P0Point с actual verify; существующий `payload/final/seal.parent_p0` — ровно трёхполевая проекция `{recovery_point_id,payload_manifest_sha256,manifest_sha256}` этого full pin, а не самостоятельное разрешение. Full pin вошёл в seal через SHA final, не требуется менять payload v2. Не добавлять aliases `recovery_point_id/payload_manifest_sha256` в descriptor для G1. `declared_compatibility` перед IC2 может ссылаться на уже существующую qualification, но не на будущий IC2 digest. Backup без selected target имеет одновременно `target_release_id=NOT_APPLICABLE/null` и `compatibility_attestation_sha256=NOT_APPLICABLE/null` только в product v2. Missing required facts — UNKNOWN/HOLD. Synthetic v2 outer и v1 Metadata не принимают новый ключ и не выбирают branch по отсутствию файла.

### Обязательный split

~~~text
J0 -> settled STOP -> borrow source writer fence -> STOPPED_SOURCE(staged, non-semantic)
   -> Recovery raw copy and detached pre-seal projections/per-physical-store facts
   -> second same-cut readback -> legacy binding only now (typed receipt unmodified)
   -> observed v2 -> final v3 -> archive -> external seal -> full verified P0
   -> enriched source + target qualification -> IC2 -> durable J1 -> placement
~~~

Staged source содержит closed `{instance_id,op_id,attempt_id,boot_id,manager_epoch,cut_id,source_observation_id,state,source_attribution,current_binding_sha256,root_identities_sha256,lock_identities_sha256,source_cas_sha256,writer_roster_sha256,layout_absence_sha256,first_readback_sha256}`. State STOPPED_FENCED. `source_attribution` — ровно source union запроса, сопоставленный с actual protected bytes/expected scope. Никаких current generation, synthetic store_id, target edge, P0/descriptor digest. Existing `_expected_source` остаётся fixture-only, product ветка **не вызывает** её как pre-copy provider.

Raw copy содержит тот же layout/absence/sidecar roster и существующий typed member **только** при typed; legacy member ещё нет. Per-store semantic evidence получает G3 на detached scratch, закрывая **все** физические stores, а не representative из aggregate cohort. Second проверяет тот же scope, actual byte/identity и original OFD, не требует побайтного равенства разных timestamp. Coordinator только тогда формирует закрытый legacy record R1 §2 и проверяет его against staged/second/handoff. Payload/final/archive/seal/IC2 digest в нём запрещены. Seal возвращает результат после re-observation, fsync/readback и полной retrievability. Metadata normalizes only **after** matching VerifiedP0. Намерение seal не зависит от будущего ALLOW.

Public internal стык **Recovery owner**, всё под тем же borrowed lease:

~~~python
copy_stopped_source(*, lease: HeldSourceContext, staged: StoppedSource,
                    custody: AdmittedBackupTarget) -> CopiedSource
validate_stopped_cut(*, lease: HeldSourceContext, staged: StoppedSource,
                     copied: CopiedSource, second: StoppedReobservation) -> VerifiedCut
seal_stopped_point(*, lease: HeldSourceContext, copied: CopiedSource, cut: VerifiedCut,
                   source_member: PinnedSourceMember) -> VerifiedP0
verify_point_for_upgrade(*, lease: HeldSourceContext, expected: P0Point,
                         staged: StoppedSource, custody: AdmittedBackupTarget) -> VerifiedP0
~~~

`CopiedSource` закрытый `{point_id,backup_operation_id,cut_id,source_observation_id,payload_manifest_sha256,raw_copy_ref,pre_seal_semantic_facts}`. Facts — verified per-physical-store input без final/seal/restore dependency. `StoppedReobservation` — closed staged shape с заменой `first_readback_sha256` на `staged_observation_sha256,second_readback_sha256`, те же scope/physical bindings, proof checked against initial. Closed roster `VerifiedCut` берётся **ровно из R1 §5**. Recovery собирает его в `validate_stopped_cut` после второго readback из staged proof, exact copied bytes/semantic facts и second observation под тем же lease, **до** legacy validation, descriptor и seal. В нём нет будущих observed/final/seal/P0 SHA. Coordinator передаёт этот cut валидатору legacy, затем Recovery с тем же cut закрывает точку. Повторно привязывать к позднему verified P0 необходимо тот же pre-seal cut, не другой copy. `VerifiedP0` ровно R1 §4 с source instance/op/attempt, six-field point, observation/descriptor/source-binding/semantic/effect hashes и verification receipt SHA из **одной** custody snapshot. Если повторно открываются raw member bytes, заново join identity/SHA того же проверенного bundle. Возвращать fixed HOLD при loss/mixed pin, не принимать format-only verify. Integrated путь не захватывает locks второй раз и не release/reacquire. Standalone ordinary backup сначала берёт собственный admission, затем STOP и writer fence, не смешивая режимы.

Синтетический Recovery G3/G4 R1 сохраняет shared format/tests и raw restore signatures, не обращается к этому capture API. Его synthetic `readback_bundle` требует восстановленную цель и не может стать источником pre-P0 семантики. Product v3 — отдельная additive дельта того же Recovery owner после joint PASS. **STOP-CAPTURE(P1)** для реальной операции, пока нет этой exact branch, reviewed real semantic mapping и operational pinned tool/custody. Синтетический SQLite 3.46.1 не доказывает runtime 3.53.1 и реальные generation.

## 4. Одна receipt и один physical terminal

Выбор — **exact Metadata R2 §4.5** `friday.product.runtime-install-receipt.v1` в `J/operations/<op>/receipt.json`. Для Recovery typed member только её byte-identical копия. Никаких добавочных physical keys в receipt и separate canonical pointer в `receipts/`. Ключи, nullable и enum R2 §4.5/5.2 сохраняются. Source backup descriptor SHA в UPGRADE — observed-format raw SHA выбранной точки, ID равен recovery point, весь P0 живёт в J1. Compatibility decision digest равен exact IC2, а для FRESH_INSTALL — digest exact durable EMPTY admission. Ни source backup, ни P0 для fresh не создаются. COMMITTED в файле не означает terminal success.

Для product branch metadata record и физическое доказательство соединяются тем же J и seal:

~~~text
PLACEMENT_VERIFIED.details = {
  op,attempt,instance,home_identity_sha256,target_release_id,target_manifest_sha256,
  runtime_sha256,native_receipt_sha256,project_map_sha256,source_cut_id,
  decision_sha256,j1_tip_sha256,inventory,inventory_sha256
}
inventory = exact existing active/retained/stage inventory shape
            {live,retained,stage_identity,stage_plugins,retained_identity,retained_plugins,roles}
~~~

`source_cut_id=null` только для допущенной fresh EMPTY. `inventory_sha256` вычисляется из сохранённых полных canonical roster bytes, не ссылается на отсутствующее содержимое. После durable placement row публикуется точная receipt. Seal связывает её raw SHA, instance/op/manifest/cut и pre-seal tip, который уже содержит physical row и J1. COMMIT_COMPLETE связывает receipt/seal/inventory и **предшествующий** seal readback tip. FINAL_READBACK проверяет новый tip и actual active+retained inventory. После этого внутренний `VerifiedInstallCommit` имеет exact `{op,attempt,instance,receipt_sha256,seal_sha256,file_final_tip_sha256,placement_verified_sha256,inventory_sha256,target_release_id,target_manifest_sha256,decision_sha256}` и удерживаемое/проверенное физическое наблюдение. Любой raw receipt/previous scope неверен без этих joins. Возврат к продукту не переписывает placement log. Existing file-only fixture reader/writer, history и статус сохранены. Новая product branch распознаётся по exact receipt kind и полному product journal proof, без fallback `friday.release-offline.v1 -> COMMITTED`.

## 5. IC2, WRITE и MIGRATE

Raw API R1 §3 остаётся, в том числе exact R2 producer/reviewer validators, canonical normal/legacy conversion, runtime receipt/provenance checks и reuse G1 evaluator после проверки identity. Metadata сохраняет безопасные bounded reasons. В design R2 typed source не нормализуется, пока verified prior commit относится к читаемому stopped instance и raw receipt совпадает с tagged member. Legacy нормализуется после проверки handoff, second observation, exact sealed point и отдельно принятой qualification family. Зависимость односторонняя: `Installer -> Recovery producer -> verified evidence -> Metadata IC2 -> Installer J1`. Recovery не выдаёт решения по ребру.

~~~python
normalize_upgrade_source(*, observed: ValidatedObserved, cut: VerifiedCut,
                         source_member: InstallBinding | ValidatedLegacyBinding,
                         declaration: QualifiedDeclaration, point: VerifiedP0) -> NormalizedUpgradeSource
evaluate_upgrade(*, request: UpgradeRequest, source: NormalizedUpgradeSource,
                 target: QualifiedDeclaration, point: VerifiedP0) -> UpgradeDecision
~~~

Exact `UpgradeRequest={instance_id,op_id,attempt_id,tuple}`.

~~~text
tuple = {source_release_id, source_manifest_sha256, source_declaration_sha256,
         target_release_id, target_manifest_sha256, target_declaration_sha256,
         source_cut_id, p0_point, operation:"EXISTING_UPGRADE"}
p0_point = {recovery_point_id,payload_manifest_sha256,manifest_sha256,archive_sha256,
            seal_sha256,cut_id}
~~~

Проверять scope, полный tuple, exact raw descriptor/binding, полный per-store cohort/effect/sidecar/absence proof и verified P0. Для каждого обязательного store source endpoint берётся из фактически наблюдённой current generation и сверяется с independently qualified declaration исходного релиза. Target endpoint берётся только из qualified target declaration, не из ещё отсутствующего target-store readback. Точное рёбро принадлежит принятой target family. R2 edge не носит store selector. Выбор возможен только при единственном совпадении endpoint membership с нужным store на обеих сторонах. Нельзя расходиться по представителям одного cohort, выбирать первое совпадение, переносить один label на другой store или брать обратное ребро. При missing/ambiguous current attribution, включая несуществующую авторитетную привязку legacy generation к защищённому срезу, **STOP-GENERATION(P1)** до J1. Минимальный следующий вход — accepted G3 mapping per-physical-store и exact qualification, не вывод из версии SQLite/FTS, marker или DECLARED label. Historical generation UNKNOWN с полной current proof не является STOP.

| Выбранное ребро для store | Решение |
|---|---|
| WRITE / COMPATIBLE, `migration_required=false` | ALLOW для store только при доказанных preconditions и ровно observed исходных class/projections. |
| MIGRATE / REQUIRES_MIGRATION, `migration_required=true` | ALLOW для **file placement** только при exact PRESENT migration declaration, unique per-store directional endpoints, known preconditions, fixed source/target semantic projections и exact runtime/effect gate. |
| READ, RESTORE_ONLY, обратное, неоднозначное, неподтверждённое либо INCOMPATIBLE | HOLD до J1. Не конвертировать в WRITE или MIGRATE. |

Product manifest v2 несёт ровно один conditional `provenance/migration-declaration.json` при наличии MIGRATE. Exact schema:

~~~text
{
 schema:"friday.product.release-migration-declaration.v1",
 target_release_id,
 runtime_completion_contract_sha256,
 rows:[{source_release_id,store_kind,edge_id,source_generation_id,target_generation_id,
        pre_projection_sha256,post_projection_sha256,
        effect_rule:"PRESERVE_OBLIGATIONS_ATTEMPTS_ACK_UNKNOWN_NO_REPLAY"}]
}
~~~

Rows sorted unique по `(source_release_id,store_kind,edge_id)`. Every MIGRATE edge PRESENT digest — SHA точных байтов этого member, role соответствует своей единственной row. У декларации нет back reference к own declaration/manifest или будущему P0. Projection SHA — accepted recovery/metadata safe semantic specification для данного store, не caller SQL, никак не запускает миграцию. Preconditions из qualified edge фиксированы, известны и проверены по protected pre-P0 semantics с теми же `G3` contracts. Original P0 raw evidence задаёт фактическую базу conservation, expected post projection статична и не подгоняется по результату. Runtime completion contract — reviewed evidence о штатной версии и завершении, включая no-replay boundary и невозможность неявного повторного запуска миграции после принятого completion. Неизвестный digest/projection/condition/runtime gate — HOLD. Текущий Source424 draft с UNKNOWN endpoints/migration digest и DRAFT_REVIEW_REQUIRED не проходит это условие.

~~~text
ALLOW = {decision:"ALLOW", evidence:{
  instance_id,op_id,attempt_id,tuple,backup_operation_id,
  source_observation_id,source_binding_sha256,observed_format_sha256,
  same_cut_proof_sha256,cohort_effect_projection_sha256,verification_receipt_sha256,
  source_qualification_family_sha256,target_qualification_family_sha256,
  source_generations:[{store_kind,release_id,generation_id}],
  target_generations:[{store_kind,release_id,generation_id}],
  selected_edges:[{store_kind,edge_id,edge_sha256,handling,
                   migration_rule}],
  handling:"WRITE"|"MIGRATE"
},decision_sha256}

selected row handling="WRITE": migration_rule=null
selected row handling="MIGRATE":
  migration_rule={declaration_sha256,pre_projection_sha256,post_projection_sha256,
                  runtime_completion_contract_sha256,effect_rule}
HOLD = {decision:"HOLD",reasons:[fixed_reason]}
~~~

Sort rows/generations unique by store_kind; overall handling MIGRATE iff any selected row MIGRATE. Canonical decision digest по R2 над exact evidence, не над собой. Pure ALLOW не даёт permit, START, release-return или migration execution. До J1 coordinator сверяет original context/preimage/P0 и фиксирует exact decision bytes. FRESH доказывает separate EMPTY, целевую qualification и permitted descriptor, записывает J0/J1 без source/P0 и не вызывает IC2.

Фактическую миграцию выполняет **штатный Source424 runtime** при отдельно разрешённом START, не installer/recovery. Никакого нового migration runner, SQL или DSL. Текущий READY лишь сигнал доступности, а не доказательство завершения миграции. Сохранение effect/UNKNOWN и P1/readback после возможной записи обязательны по §7.

## 6. Соединённые команды и concrete provider

Один existing CLI `friday_install.py <phase> --input <private-json>`, один текущий release coordinator. Добавляется bounded product branch, а не second entrypoint. `release-verify/release-status` сохраняют CLI keys, exit codes, shapes и old semantics из `friday.release-offline.v1`. Existing protected exact-sibling load, no-pyc/обычный `-B`, unmasked alarm guard, original output clock и короткие записи остаются. В новом cold lane внутренние модули грузятся только через тот же проверенный checkout/source policy, без доверия ambient `scripts`.

### Request, result и issuer

Product request имеет exact общий набор `{schema,op,instance,home,store,journal,target}`, `schema="friday.product.release-command.v1"`, `target={release_id,manifest_sha256,admission_sha256}`. Поля home/store/journal — exact matching canonical absolute paths, открываемые no-follow от уже принятого deployment context, не выбирают trust. Op уникален в J. Phase из CLI должен совпасть с grant. Ровно следующие добавления:

| Phase | Дополнительные поля | Единственный успешный результат |
|---|---|---|
| release-add | `artifact_dir`, exact pre-authorized disjoint source directory | `{state:"ARTIFACT_STORED",op,release_id,manifest_sha256,admission_sha256}` после same-filesystem exclusive staged publication, fsync/readback. Только S, H/manager не трогать. |
| release-install | `preimage_sha256` | `{state:"FILE_COMMITTED",op,release_id,receipt_sha256,seal_sha256,inventory_sha256}` после proved EMPTY, J0/J1 и exact product terminal. Permit отсутствует. |
| release-update | `preimage_sha256,source` | Тот же FILE_COMMITTED shape, только через valid P0/IC2 и exact typed/legacy join. Permit отсутствует. |
| release-return | `install_op,receipt_sha256,seal_sha256,terminal_tip_sha256,return_mode,post_migration_proof_sha256` | §7, отдельная операция, не часть J1. |

Closed `source`:

~~~text
{kind:"TYPED_INSTALL", prior_op, receipt_sha256, seal_sha256,
 release_id,manifest_sha256,declaration_sha256}
| {kind:"LEGACY_SOURCE_BINDING", handoff_id,binding_evidence_sha256,
   qualification_family_sha256,release_id,manifest_sha256,declaration_sha256}
~~~

Legacy request с UNKNOWN historical attribution нельзя использовать для update. Backup evidence может сохранять UNKNOWN, но отдельный product request требует exact known source. Из запроса не берутся generation, writer roster, edge, manager argv, permit filename или authority. Request читается один раз в owned immutable bytes, strict UTF-8 no-follow intake не более действующих 64 KiB, raw digest сверяется до эффектов. Default отказ для unadmitted запроса — `{state:"HOLD",phase,reason}`. Если durable стадия или эффект не доказаны — `{state:"HOLD_UNKNOWN",phase,reason}`, read-only reconcile. Фиксированный ASCII reason, без paths/diagnostic exception. Code 0 только canonical success, ASCII string fields в stdout, code 2 refusal в stderr. Потерянный stdout после возможного эффекта не разрешает повтор. Readback показывает durable outcome отдельно.

**Привязка authority.** Источник grant — один уже доверенный protected operator custody в deployment context. Он открывается из фактически защищённой конфигурации запуска, а не из JSON/argv, не из S и не из path, который может переименовать исполнитель/Gateway. Минимальный lookup в том же custody по уже принятому owner/admin authority — exact names `operations/<phase>/<op>.json` и `release/<release_id>/<manifest_sha256>.json`. Это отдельные существующие по смыслу scoped evidence, не сервис, uploader, signing framework или registry. Если такой источник на конкретной установке не существует/не защищён, STOP-TRUST, в том числе при same-EUID Gateway без доказанной изоляции S/J/permit. 0700 и совпадающий owner недостаточны. Никакого изменения UID/ACL/andbox ради прохождения.

~~~text
ProductOperationGrant =
 {schema:"friday.product.operation-admission.v1", phase, op, attempt_id, instance,
  request_sha256, issuer_ref, operator_uid, operator_gid, deployment_sha256,
  boot_id, issued_mono_ns, expires_mono_ns, max_seconds, scope, physical}

physical ADD =
 {store_root_identity_sha256, journal_root_identity_sha256, artifact_input_identity_sha256}
physical INSTALL/UPDATE/RETURN =
 {home_parent_identity_sha256, store_root_identity_sha256, journal_root_identity_sha256,
  effective_unit_sha256, manager_epoch, writer_roster_sha256,
  custody_root_identity_sha256}

ProductReleaseGrant =
 {schema:"friday.product.release-authority.v1", product:"friday", release_id,
  manifest_sha256, admission_sha256, builder_receipt_sha256, provenance_sha256,
  producer_attestation_sha256, reviewer_attestation_sha256,
  declaration_issuer_ref, producer_identity_ref, reviewer_identity_ref, operator_issuer_ref}
~~~

Scope — ровно `ADD_ARTIFACT | PLACE_EMPTY | QUIESCE_P0_PLACE | EXPOSE_AND_START_ONCE` в той же последовательности фаз. `effective_unit_sha256=null` разрешён только для PLACE_EMPTY с положительно доказанным отсутствием unit/permit/writers в exact manager scope. При return effective unit уже обязателен. Grant защищён и фактически издан доверенным субъектом. Raw request SHA связывает source/target pins, preimage (где применимо) и return mode, не содержится обратная ссылка request→grant. `deployment_sha256` фиксирует существующий effective context, roots, exact user manager/unit/permit и eligible member policy. Writer scope bytes и остальные identity sources читаются из этого защищённого scope. Missing trusted raw record, identity mismatch, expired/rebooted clock, wrong issuer или stage UNKNOWN → отказ. Artifact grant не авторизует размещение или START. Authority на legacy new family читается из тех же protected admitted evidence по exact family SHA, не порождается по historical ID.

Single original monotonic clock берётся до parse. Базовые 30 с остаются verify/status и максимумом bounded intake для мутаций до чтения grant. После exact grant фиксируется absolute deadline `min(expires_mono_ns, original_started_mono_ns + max_seconds * 10^9)`,  `1<=max_seconds<=7200` (внешний жёсткий потолок из штатного installer диапазона, не выдача бюджета). Same boot, issued <= now < expiration. На входе gate нужен достаточный остаток для admitted stock/unit window. Re-arm того же уже проверенного таймера под остаток этого absolute deadline, не новый clock и не повтор эффекта. Нельзя объявить file-only 30 с достаточным live budget. Оригинальный срок проходит в loader/provider/subprocess/lease/J/readback/output, не суммируется с дочерними лимитами и не выдаётся обратно. Нет реального issuer позади fake flag. Offline тесты используют точные synthetic protected fixture roots и in-process manager stubs, не реальные grants.

### Единственный concrete provider

Будущий product entry разбирает request и вызывает `open_product_grant(phase,raw_request,*,deployment,started) -> VerifiedOperationGrant`, затем `execute_product(phase,request,*,grant,started) -> ReleaseResult` внутри `friday_release.py`. Это одна product ветка существующего coordinator, общие physical/store/J/permit primitives переиспользуются, нет второго executor loop. Provider создаётся там из `grant,deployment,held_context`, не выбирается request. Ни `_FixtureEvidence` echo, ни fixture-only `_FixtureReleaseApproval` не принимаются продуктовым входом.

| Seam одного provider | Exact действия / выдаваемый факт |
|---|---|
| `pre_quiesce(*,admission,request,admission_lock,prior,preimage) -> VerifiedPreQuiesce` | Сверяет immutable roots, effective name/unit, writer/job/permit preimages и current/legacy attribution. Read-only stock observations. Синтетический source generation не читается. J0 LIFECYCLE_INTENT закрывает scope до permit/STOP/Recovery custody. |
| `source(*,held,staged_scope,stopped) -> StoppedSource` | После J0 exact no-follow `remove_start_permit(J,expected,name='start.permit')`. Уже запускаемые jobs settled/reconciled, не повторяются. При допустимых idle/clean checks — максимум один stock STOP с durable consumed intent. Сначала STOPPED_CLEAN, затем реальные source writer OFD и STOPPED_FENCED через accepted normalization, finally durable staged §3. |
| `copy(*,held,staged,custody) -> CopiedSource`, `seal(*,held,copied,second,member) -> VerifiedP0`, `custody(*,held,expected,staged,custody) -> VerifiedP0` | Соответственно calls Recovery §3. При sealed exact proof не делать второй copy. Повторный verify только для изменившегося/reopened доказательства. Полностью один borrowed held lease до J1. |
| `admit(*,held,request,qualified_target,verified_p0) -> UpgradeDecision` | Metadata validates exact selected member, source/target and full P0; normalizes enriched source и выбирает per-store edges. ALLOW закрывает J1 file placement, HOLD — без H/stage/retire. Не копирует echo из тестового provider. |

Fresh использует no-writer/permit/EMPTY proof, собственный J0 и отдельный J1, без STOP/P0. Add валидирует qualification до S, пишет intent/result в существующем защищённом J под scoped branch `J/store/<op>/`, не новый history head установки. Same-name conflicting store object или незакрытый stage → HOLD без пересоздания. Известный совершившийся add проверяется read-only, не исполняется повторно.

**Один permit.** `J/start.permit` — единственное protected имя для product installer, status и Lifecycle helpers. Все lifecycle read/publish/remove вызовы с `name='start.permit'`. Existing unit template остаётся прежним. Renderer подставляет exact absolute `@START_PERMIT@ = <trusted J>/start.permit`, а provider подтверждает effective `AssertPathExists` и approved activation graph. Если текущий effective unit не соответствует, HOLD до отдельно разрешённой согласованной конфигурации. Не создавать альтернативный `start-permit`, запасной unit или daemon-reload из install/update/return.

**Единственный минимальный внешний contact.** Stock `systemctl --user show` и bounded список относящихся jobs для exact unit/scope, existing pinned `hermes gateway status` для того же release/process, один admitted `stop` или `start` только в соответствующем цикле и после durable intent. Фиксированные argv templates, no shell/override/redirected unit, продуктовые health/runtime facts и known shutdown/cgroup/roster hooks присоединяются к существующему `observe_lifecycle`/ `normalize_request`. Stop/Start exit code не доказывает clean shutdown/READY, missing hook/epoch/roster означает HOLD. Client timeout не отменяет manager job и не доказывает отсутствие эффекта. Без нового B8/IC5 требования причинности job→первая InvocationID или наблюдателя; manager reply и current state раздельны. Во всех будущих offline tests этот runner injected synthetic only, никаких фактических stock вызовов здесь.

## 7. Release-return, P1 и административный путь

Выбор — **`release-return` в том же dispatcher**, отдельный lifecycle для завершённого file op. Обычному администратору не нужен ручной Python, вспомогательный service manager или LLM для перехода. Добавить только это имя в обе release allowlists, не пропускать через legacy dispatcher и не выдавать release-return из receipt J1.

File phase закрывается только после durable FINAL_READBACK с **отсутствующим effective permit**, settled writers и защищёнными committed/retained bytes. До этого original writer OFD непрерывен. Между командами lock не объявляется живым. Claim для нового return — одновременно защищённый durable terminal, structurally excluded writers/activation с absent effective permit, непрерывно закрытая область без competing operations и fresh stop/CAS/roots/unit readback под **новым** admitted return coordination. Одного файла или двух разнесённых samples недостаточно доказать отсутствие иных writers. Если какой-либо required writer route не исключён на всей границе, **STOP-RETURN(P1)** до publish/START. Минимальный следующий шаг — доказать, что все admitted writers защищены действующей границей, а не добавлять серийный lock-cookie/observer или перемещать ответственность на администратора.

### Точный отдельный допуск и запись

`release-return` принимает common product keys и §6 exact commit fields. В `return_mode=INITIAL` поле `post_migration_proof_sha256=null`. В `return_mode=AFTER_P1` поле — raw SHA independently verified `PostMigrationProof` ниже. `op` — новый return id (не `install_op`). Grant EXPOSE_AND_START_ONCE связывает raw request, exact completed file terminal, receipt/seal, unit, boot/manager epoch и fresh attempt scope. Один ещё не завершённый или неизвестный return данного набора не даёт начать новый dispatch. В new grant не переносятся права actual старого flock и старый deadline.

Храним append-only scoped return events в том же J, `J/returns/<install_op>/<op>/`, existing no-replace/ordered event writer и один admission lock. Это side branch доказательств операции, **не** второй источник истины о product current. В `J/operations/<install_op>/` нельзя дописать чужой файл или событие после file terminal — текущий closed reader и proof tail сломаются. Все current proof consumers join exact return branch отдельно. Incomplete return препятствует попытке провозгласить clean new historical head/новый upgrade. Legacy status ABI и прежние readers не меняются. Product read-only status трактует present permit только через exact committed target+return intent/latch и соответствующие permit bytes, иначе HOLD. Ни file status, ни наличие permit не означают READY.

**Порядок одного return:**

1. Повторно read-only связать receipt/seal/file final tip, exact active+retained inventory/physical CAS/roots, absent permit, fresh effective unit and expected process/writer/activation evidence, applicable recovery/metadata gates. В INITIAL требуется actual sealed P0+IC2 или свежая EMPTY proof. AFTER_P1 требует G3/G4 evidence из п. ниже, не token старого grant.
2. Durable RETURN_INTENT в scoped branch до любого target exposure. Exact details `{op,attempt_id,instance,install_op,target_release_id,manifest_sha256,receipt_sha256,seal_sha256,file_final_tip_sha256,unit_sha256,boot_id,manager_epoch,return_mode,post_migration_proof_sha256,target_write_possible:true}`. Это monotone latch, не подтверждение actual write. Связать durable bytes с точным one-shot grant, fsync/readback.
3. Publish permit как closed canonical JSON `{schema:"friday.product.start-permit.v1",instance,install_op,return_op,receipt_sha256,seal_sha256,return_intent_sha256}` через existing `publish_start_permit(J,raw,name='start.permit')`. Atomic no-replace + fsync/readback. Только тогда разрешена граница target writer. Reboot не воспроизводит consumed return: effective unit читает тот же protected permit, current ownership и resulting state подлежат отдельному readback.
4. Fresh job/current observation: если exact expected unit уже активируется по сохранённому штатному enablement или уже active, только bounded observe/adopt. Pending или ambiguous state подавляет explicit START. Если proved stopped/idle job scope, сохранить consumed START_INTENT **до** самого dispatch. Exact details `{op,return_intent_sha256,permit_sha256,dispatch:"START_ONCE",unit_sha256,scope_observation_sha256}`. Затем не более одного stock START указанной unit. Установка permit не даёт гарантии нулевого race с обычным enablement. При возникновении уже известной активации её читают, не добавляют второй start. Один допущенный explicit dispatch и verify exact current — не причинное first InvocationID proof.
5. Append request evidence и fresh current evidence раздельно. Closed `RETURN_REQUEST_OUTCOME={op,return_intent_sha256,dispatch_intent_sha256,request_state,request_evidence_sha256}`; dispatch intent SHA null только при доказанном отсутствии dispatch, при consumed possible effect он ненулевой. Closed `RETURN_CURRENT_OBSERVATION={op,return_intent_sha256,scope_observation_sha256,current_state,current_evidence_sha256}`. Оба используют enums ниже, каждый reference привязан к своей bounded evidence (при неизвестности — к точному timeout/partial observation, не к фиктивному успешному proof). `START_RESPONSE_UNKNOWN` не переименовывать в CONFIRMED даже при current READY. При потерянном ответе, permit uncertainty или повторном прочтении consumed intent — read-only reconcile, никаких автоматических STOP/START/rollback/revoke/retry. Reason fixed. У очередного эффекта отдельный reviewed scope и положительное основание того, что это не повтор прошлого.

Closed result — `{state,op,install_op,request_state,current_state,migration_state,target_write_possible,reason}`. `request_state=NOT_DISPATCHED|CONFIRMED|REFUSED_NO_EFFECT|RESPONSE_UNKNOWN`. `current_state=READY|ACTIVE_NOT_READY|STOPPED|TRANSITION_UNKNOWN|HOLD` (STOPPED — только наблюдение, не clean cut credit). `migration_state=NOT_APPLICABLE|AWAITING_P1|VERIFIED|HOLD`. `target_write_possible=YES|NO|UNKNOWN` — safe strings из latch/readback. State RETURN_OBSERVED и code 0 только при current READY и доказанном CONFIRMED либо корректном adoption NOT_DISPATCHED. Migration AWAITING_P1 может сопровождать это наблюдение, не является qualification. В иных случаях code 2 и HOLD/HOLD_UNKNOWN со строго раздельными полями. Все result values строки (совместимость текущего bounded output), reason NONE только для успешного сообщения.

### P1 после возможной записи, без цикла повторного START

После `target_write_possible` сохраняются P0, target receipt/terminal, raw later data/effects и UNKNOWN. Для MIGRATE accepted result требует **отдельную** обычную Recovery operation под новым admission: clean stopped/writer-fenced distinct P1 по §3 через existing backup path, exact archive/point verification и G3 semantic + G4 effect readback. Текущий READY из первого return и stopped P1 нельзя выдать одним атомарным verdict. Если остановка forced/unknown, допустима только separately authorised raw custody, без clean P1/PASS. Ни fast re-START, ни возвращение Core315 с кодом поверх изменённых данных не допускаются.

Эта P1 операция должна закрыть **именно permit от INITIAL**. Под отдельным admission сверить его exact raw SHA, RETURN_INTENT и target receipt/scope, сохранить durable P1 lifecycle intent и затем снять тем же `remove_start_permit(J, expected, name='start.permit')`. Подтвердить durable отсутствие и effective unit gate **до** settlement/STOP. Только потом clean STOP, actual writer fence, copy/seal/readback. В `writer_exposure_reconciled_sha256` входят exact INITIAL permit SHA, P1 lifecycle intent SHA, permit-absence readback SHA и same-cut stopped/writer-exclusion proof, связанные с той же target lineage. Через sealed P1 до AFTER_P1 сохраняется структурное исключение остальных writer/activation routes при отсутствующем permit. Неизвестный или чужой permit, неразрешимая activation либо утрата этой границы дают STOP-RETURN, не новое автоматическое право снятия или START.

Product P1 lineage **не** требует одного synthetic install_id на legacy P0 и typed P1. Сверяются exact source P0 tags/cut/parent, evidence оригинального install op/attempt и authoritative admitted cut order, target sealed typed receipt и file terminal, same installed instance + first return/latch, новый stopped/reconciled target writer scope. P0/P1 point IDs и cut identities различны, P1.parent_p0 совпадает с исходным protected point, весь P1 six-field point verify. Per-store P1 readback подтверждает fixed target post-projections и actual effects от той же lineage. G4 обязан дать proof preservation/reconciliation для obligations, ACK/receipts, delivery attempts, pending resume и UNKNOWN, no replay. Недоступные fitted proof/compatibility — HOLD. Нет P0 overlay поверх P1, удаления P1, code-only Core315 возврата, replay, ACK/resume/redelivery или START из restored state. Для WRITE post-write recovery подчиняется тем же P1/no-downgrade ограничениям, не превращая наблюдение READY в доказательство отсутствия эффекта.

~~~text
PostMigrationProof = {
 schema:"friday.product.post-migration-proof.v1",
 instance, install_op, install_attempt_id, first_return_op, write_latch_sha256,
 target_receipt_sha256, target_seal_sha256, parent_p0, sealed_p1,
 p1_verification_sha256, semantic_readback_sha256, effect_reconciliation_sha256,
 migration_decision_sha256, completed_runtime_contract_sha256,
 writer_exposure_reconciled_sha256
}
~~~

Both point refs — exact six-field verified pins. Recovery выдаёт protected readback факты через собственный accepted product backup/verify/readback seam. `PostMigrationProof` — нормализация этих **уже проверенных** связок для потребителя, а не новый файл допуска и не fake verdict по raw Recovery G2. Его SHA разрешается в том же protected scope, входное значение не может удовлетвориться произвольным JSON. После подтверждения завершения миграции и отдельного readiness допуска обычный администратор использует **тот же** release-return с AFTER_P1 новым op. Это возврат уже мигрировавшего Source424 из доказанной новой остановленной фазы, не повтор исходного START/не новая попытка старой миграции. Не выдавать его после unaccounted UNKNOWN. Если current READY был при историческом UNKNOWN, прежде доказать exact causal scope reconciled без перезаписи исторического ответа. AFTER_P1 требует actual runtime completion и positive evidence, что normal START не запускает эту миграцию повторно и approved no-replay boundary действует. Иначе **STOP-MIGRATION-RETURN(P1)**. P1 покрывает завершённую migration write phase. Последующие обычные записи не получают rollback credit на старый P1 и нуждаются в новой custody перед зависимым recovery, не в бесконечном цикле pre-start P1.

**Будущий интегрированный CONTROL для администратора:** release-add → release-update (или release-install) → отдельно admitted release-return INITIAL → для MIGRATE отдельно admitted штатные Recovery backup(P1)/verify/readback и reconciliation → при требуемом Gateway READY новый release-return AFTER_P1 после принятого proof. Не требуется владеющий сессией нейроархитектор, ручной Python или передача OFD между процессами. Пока product capture/verify/migration readback отсутствуют, последующие шаги этого пути конкретно STOP-CAPTURE, не заявка на текущую установку. Разработка synthetic seams в будущем новом CONTROL может идти независимо.

## 8. Ownership, минимальная реализация и тесты

| Исполнитель | Изменения после joint PASS и отдельного CONTROL |
|---|---|
| Metadata author | Только `scripts/product_metadata.py` / `tests/test_product_metadata.py`: closed G2 raw validators, qualified family/migration checks, normalized source и exact IC2 decision. Восстановление не публикует второй provenance. Public G1 shape/canonical vectors сохраняются. |
| Installer author | `scripts/friday_release.py` / `tests/test_friday_release.py`: одна product branch, admission, provider, J0/J1, closed receipt+terminal и return join. Narrow dispatcher change в `scripts/friday_install.py` для phase/clock/load только по §6–7. При необходимости narrow stock runner/permit parameterization в согласовании с Lifecycle owner, без переписывания pure accepted `friday_lifecycle.py` или unit template. |
| Recovery owner, отдельно | `scripts/friday_recovery.py`, `scripts/friday_recovery_format.py` и соответствующие тесты — только его отдельный product capture/verify контракт и new branch §3. Его же отдельный G3/G4 synthetic package сохраняет exact shared format/test bytes и свои fixture APIs. Его G3/G4 product readback/projections/effect proof supplies `PostMigrationProof`. Metadata author не правит recovery files. |
| Кими / original Sol | Кими сводит exact dependency SHAs и owner scopes. Sol делает joint independent review этого R2 и exact Recovery G3/G4 design; проверяет, что synthetic-only G3/G4 и product v3/legacy не подменяют друг друга. Отдельная принятая product Recovery дельта обязательна для положительного end-to-end wire. |

Порядок после нового CONTROL: pure qualification/IC2 и exact statements tests параллельно с Recovery-owner форматом → protected dispatcher/return file protocol на synthetic stubs → совместные existing component calls с declared offline scopes → один итоговый offline прогон. Все соответствующие owners фиксируют exact hashes до общей проверки. Нет добавления второй CLI, нового backup/manager/collector, signing framework, migration DSL, новых queries по caller input или нового fixture framework. No live/VM/DEV/Gateway/manager/native/integrated/real capture, restore или install в design или будущей ограниченной offline реализации. Actual release issuance, deployment isolation, loaded unit и START/STOP/capture/readback имеют отдельные допуски.

| Проверка | Positive и отрицательные условия |
|---|---|
| release-add и проверка trust | Product v2 exact qualified member roster и external exact issuer. Duplicate/extra/wrong-hash member, stale producer, reviewer не independent, locator подменён, caller authority flag, operation grant reused или stage UNKNOWN → отказ. No S replay. Legacy verify/status byte/ABI regression. |
| install, update и receipts | Fresh true EMPTY без STOP/P0, nonempty/missing permit judgement/unsettled phase → HOLD. Normal/legacy exact member/discriminator и source receipt без нового cut поля. No copy до J0/staged; post-copy second readback до legacy binding и observed/final/seal. Mixed tag, foreign member/SHA, divergent same-cut и one missing point pin → HOLD. Durable J1 до H effects. Receipt-alone/offline fixture/marker не COMMITTED. Тесты при всех шести стандартных cut, в том числе after permit unlink и before terminal readback. |
| Source, WRITE, MIGRATE | Historical UNKNOWN + current known + qualified directional MIGRATE accepted for placement (и отдельный WRITE positive). Pre-copy source input без generation, ввод generation только из exact protected all-store cut. UNKNOWN current, unqualified/ambiguous per-store edge, wrong release/manifest, reverse READ, wrong migration member/hash/projection, no runtime contract, unknown precondition, rotation of admitted scope → HOLD. Ни одного runtime write/START на этапе J1. |
| Release-return | Exact file terminal/no exposed writers → monotone latch before permit/readback, then stock-mock START once or adopt. No grant, wrong unit/permit/roots, terminal mismatch, drift in gap, job already pending и ambiguous reply → соответствующий no-dispatch/HOLD. Reopen consumed intent preserves UNKNOWN; current READY separately, no duplicate START. Existing unmasked output, bounded original clock, short write and final expiry remain. |
| Recovery G3/G4 & no replay | Legacy P0 and typed P1 bridged by actual install lineage and latest latch, не synthetic shared ID. Six-field parent mismatch при равном three-field tuple, missing P1, stale cut, effects UNKNOWN, invalid reconciliation, hidden auto-resume, no proof runtime completed → HOLD. Exact accepted P1 proof enables separately admitted AFTER_P1 for already migrated runtime only. Никакого P0-over-P1, code-only Core315 возврата, synthetic credit, duplicate START/ACK/delivery/resume, START restored state. |

Будущая совместная команда на итоговом exact candidate. Только существующий test-only interpreter, credential-free `tmp_path`, без cache/pyc и без manager contact:

~~~bash
TEST_PYTHON=/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python
PYTHONDONTWRITEBYTECODE=1 "$TEST_PYTHON" -B -m pytest -q -p no:cacheprovider -o addopts='' \
  tests/test_product_metadata.py tests/test_friday_release.py \
  tests/test_product_lifecycle.py tests/test_product_recovery_format.py \
  tests/test_product_recovery.py tests/test_installer_cli_diagnostics.py
~~~

Сохраняются существующие G1 vectors/negative cases, 85 shared-format G1 и 60 raw G2 Recovery cases как baseline в своей области; итоговая combined suite только позже и на exact accepted code. Девять старых installer regressions — NOT_RUN по прежнему confirmed missing authorized Hermes/fixture/cli_guard. Четыре диагностики отдельны. Поиск этой оснастки и historical attestation не повторялся. В данном design-only пакете ничего не запускалось.
