# Metadata G2 — проект стыка установщика, Recovery и Lifecycle R1

Авторский design only для `KIMI-ASTRA-PRODUCT-METADATA-G2-DESIGN-20261204-C1`. Кими ведёт интеграцию, original Sol рецензирует точный SHA. Independent design PASS и новый CONTROL обязательны до реализации. HOLD, RELEASE FREEZE и отдельные допуски не меняются. Текущие generation, совместимость и P0 для DEV по этому проекту не подтверждены.

## 1. Граница

Нужно доказать, что **тот же остановленный экземпляр и тот же срез**, которые защищены выбранной точкой P0, допускают **ровно выбранный переход**. Равенство версии, поле COMMITTED, успешное чтение архива и совпадение форматов этого не доказывают. Разделяем четыре идентичности R3: release content, logical generation, текущий физический контекст и restored provenance.

| Текущая опора | Граница |
|---|---|
| [Integrated R3](PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md) §3–9, [Metadata R2](PRODUCT-METADATA-ARCHITECTURE-R2.md) §3–11 | R3 владеет tagged-веткой и порядком J0/P0/J1. R2 владеет значениями, декларациями, raw/semantic digest и рёбрами. |
| `product_metadata.validate_release_data_format`, `validate_backup_observed_format(source, *, require_current=False)`, `evaluate_qualified_acceptance(facts)` | G1 валидирует закрытые v1 и предикат над нормализованными фактами, а не происхождение аттестаций, sealed P0 или совместимость. Сигнатуры, векторы и строгие отказы остаются. |
| `friday_install._release_dispatch` → `friday_release.cli`, `execute(lease, request, evidence, *, fault=None)` | Единственный вход. Изменяющие release-фазы сейчас возвращают `OFFLINE_ADMISSION_UNBOUND`. `_FixtureEvidence` и его STOP/P0/edge являются тестовыми входами. `verify_artifact` подтверждает байты, не личность издателя допуска. |
| `friday_lifecycle.observe_lifecycle`, `normalize_request`, `read/remove_start_permit` | Наблюдение не отправляет STOP, bool из JSON не замещает фактический fence. Исторический UNKNOWN запроса не превращается в успех при текущем READY. |
| `friday_recovery_format.inventory_roots/write_bundle/verify_bundle`, `friday_recovery.restore_bundle/readback_bundle` | Форматный `VERIFIED_RETRIEVABLE` не является operational P0/P1. Raw restore G2 не равен G3 semantic readback или праву START. Имеющаяся test-double ветка `_load_bundle` не принимает продуктовый wire. |

Только существующий coordinator, Recovery custody и чистые Metadata-проверки. Без параллельного CLI, сборщика, экспортёра, daemon/service manager, test framework или второго журнала. Raw данные по-прежнему читает владелец артефакта через принятый защищённый доступ. Metadata принимает ограниченные байты и проверенные проекции от этих владельцев.

## 2. Предлагаемый продуктовый wire

`RawSha` — SHA-256 исходных байтов, 64 строчных hex и не нулевой placeholder. `ReleaseId` — допустимый непрозрачный ID установщика (`release_id_valid`), не обязательно SHA. `ObservationId` — уникальный непрозрачный ID наблюдения на один `(instance_id, op_id, attempt_id, cut_id)`, не второй ID точки восстановления. Для payload применяются действующие Recovery point/backup/cut ID. Typed значения OBSERVED, UNKNOWN, PARTIAL и NOT_APPLICABLE имеют ровно значения и ключи R2 §4.1 с оговорёнными ниже новыми tagged полями. Отсутствие доказательства не заменяется пустой строкой, нулём или SHA от чужой записи.

`metadata/observed-format.json` продукта предлагается версионировать как `friday.product.backup-observed-format.v2`. Это ровно поля R2 §4.6 плюс `source_observation_id` и `source_binding`, с двумя закрытыми вариантами:

~~~text
TYPED_INSTALL:
  install_binding = exact R2 §4.6 install_binding
  source_binding = {
    kind: "TYPED_INSTALL",
    runtime_install_receipt_sha256: RawSha,
    legacy_source_binding_sha256: "NOT_APPLICABLE"
  }
  selected member: metadata/runtime-install-receipt.json

LEGACY_SOURCE_BINDING:
  install_binding = exact R2 §4.6 install_binding minus runtime_install_receipt_sha256
  source_binding = {
    kind: "LEGACY_SOURCE_BINDING",
    runtime_install_receipt_sha256: "NOT_APPLICABLE_LEGACY_SOURCE_BINDING",
    legacy_source_binding_sha256: RawSha,
    legacy_source_binding_member: "metadata/legacy-source-binding.json"
  }
  selected member: metadata/legacy-source-binding.json
~~~

В normal-ветке digest в `install_binding` имеет статус OBSERVED и равен raw SHA тега. Branch не определяется по отсутствию receipt. Ровно свой member, другой запрещён в каталоге и архиве. Прежняя closed v1 ветка G1 не изменяется и не обязана принимать v2.

Предлагаемые Recovery discriminator'ы — `friday.product-backup-bundle.v3` и `friday.product-backup-seal.v3` в существующем format module. Payload v2 и базовая структура архива сохраняются. Final manifest имеет поля Recovery bundle v2, кроме замены runtime-only SHA на точный `source_binding` выше и добавления `source_observation_id` в `source_cut`. В `release_selection` opaque release ID не притворяется хешем, неизвестная current attribution представима как `{status:"UNKNOWN",release_id:null,manifest_sha256:null}`, не как qualified pin. Для known branch используются те же ключи со `status:"OBSERVED"` и реальными значениями. Seal v3 имеет поля seal v2 за вычетом runtime-only SHA, привязывает тег через raw manifest SHA и roster через archive SHA. Это не второй seal. Выбор этих версий и exact branch closure подлежит совместному принятию, см. P1-B. Прежние format-only v2 файлы и валидаторы не изменяются.

| Observed | Обязательный join |
|---|---|
| `backup_id`, `backup_operation_id` | `payload.recovery_point_id`, `payload.backup_operation_id`. Это crosswalk, не пара новых aliases в JSON. |
| `backup_payload_manifest_sha256` | SHA точных payload bytes, равный final и seal. |
| `cut_id`, `source_observation_id` | `payload.source_cut_id = final.source_cut.cut_id`, тот же observation ID в ex ante STOPPED readback, second readback, final и descriptor. |
| `source_binding`, `same_cut_proof_sha256` | Тот же закрытый тег и raw SHA в final, exact member bytes внутри и снаружи архива. Same-cut proof закрывает источники, реальные границы и обе проверки одного среза. |
| `install_binding`, `deployment`, `cohorts` | Состояние из этого среза плюс принятая декларация источника. `binding_status=MATCH` и декларация сами не доказывают наблюдаемую generation. |

**Ex ante → финальная legacy-привязка.** После STOP и реально удерживаемых writer locks исходный coordinator фиксирует `STOPPED_SOURCE`: тот же `instance_id, op_id, attempt_id, cut_id, source_observation_id, boot_id, manager_epoch`, `STOPPED_FENCED`, complete writer roster, scope/topology SHA и не-null current/root/lock/CAS, первый raw readback SHA. Datestamps двух наблюдений могут отличаться. Сравнивается один и тот же scope и защищённая проекция идентичностей, содержимого и proven absence. До этой записи исходный срез копировать нельзя.

Предлагаемые exact keys объекта `friday.product.legacy-source-binding.v1`:

~~~text
schema, instance_id, op_id, attempt_id, cut_id, source_observation_id,
boot_id, manager_epoch, state = "STOPPED_FENCED",
staged_observation_sha256, first_readback_sha256, second_readback_sha256,
current_binding_sha256, root_identities_sha256, lock_identities_sha256,
source_cas_sha256, writer_roster_sha256, layout_absence_sha256,
handoff_id, handoff_evidence_sha256, owner_identity_ref,
legacy_native_receipt_sha256, legacy_source_receipt_sha256,
project_map_sha256, variant_id, runtime_unit_evidence_sha256, legacy_marker_sha256,
historical_release = {status:"OBSERVED", release_id:ReleaseId, manifest_sha256:RawSha}
                   | {status:"UNKNOWN", release_id:null, manifest_sha256:null}
~~~

SHA ссылаются на уже проверенные raw записи или закрытые semantic projections, включая scope и идентичности. Защищённый evidence roster связывает ссылки с экземпляром и handoff. Marker — read-only evidence, не receipt. Не публиковать binding до second observation. В record запрещены ссылки на будущие observed-format, payload/final manifest, archive, seal или IC2. Различные scope/boot/epoch, missing evidence, null CAS/root/lock или потеря удерживаемых OFD не создают допустимую привязку. Historical generation UNKNOWN сама по себе допустима. UNKNOWN исторического release/artifact оставляет конкретный upgrade HOLD.

~~~text
release source/provenance + payload tree/builder
  -> producer/reviewer attestations -> immutable artifact manifest -> detached admission

existing typed receipt OR staged stopped source -> protected payload copy
  -> detached semantic projection -> second same-cut readback
  -> finalize legacy binding only if legacy -> observed descriptor
  -> final manifest -> archive -> external seal -> verified sealed P0 -> IC2
  -> durable J1 -> placement -> target receipt + commit seal / terminal readback
~~~

Payload manifest фиксирует инвентарь raw custody до descriptor и не зависит от legacy binding. Поздний member привязки закрывается в metadata roster, final и архиве, не добавляется обратно в уже захешированный payload manifest. Protected copy отделена от semantic scratch. `declared_compatibility` v2 ссылается только на ранее выпущенную static qualification, не на будущий IC2 или его digest. Для backup без выбранной статической проверки предлагается `{status:"NOT_APPLICABLE",value:null}` для `compatibility_attestation_sha256` строго вместе с `target_release_id=NOT_APPLICABLE/null`. Если цель заявлена, но доказательство неизвестно, это UNKNOWN. P1-B требует принять это различие явно, не обходить G1 `require_current` подменой поля.

## 3. Минимальный Metadata API

Internal stdlib API в `scripts/product_metadata.py`, без файловых эффектов или CLI. `Verified*` и `Admitted*` — закрытые неизменяемые in-process результаты компонента-владельца, не JSON с флагом validated. Сам тип без доказательства происхождения не даёт полномочий. Каждый вызов принимает raw bytes именованного member либо связанный нормализованный факт. Не разрешает произвольный путь. Общий предел G1 (1 000 000 байт на record, depth 40, 100 000 nodes, 4096 элементов на контейнер и 16 384 байт на строку) действует и для нового raw intake. Duplicate keys, extra/missing keys, float, nonfinite, невалидные UTF-8/ASCII, oversized или null required proof отказываются до credit. Суммарная область и original deadline остаются у координатора.

~~~python
validate_producer_attestation(raw: bytes, *, family: VerifiedReleaseFamily,
                              admission: AdmittedReleaseAuthority) -> ValidatedProducer
validate_reviewer_attestation(raw: bytes, *, family: VerifiedReleaseFamily,
                              admission: AdmittedReleaseAuthority) -> ValidatedReviewer
validate_release_declaration(*, family: VerifiedReleaseFamily,
                             admission: AdmittedReleaseAuthority) -> QualifiedDeclaration
validate_runtime_install_receipt(raw: bytes, *, install: VerifiedInstallCommit) -> InstallBinding
validate_legacy_source_binding(raw: bytes, *, staged: StoppedSource,
                               cut: VerifiedCut,
                               handoff: AdmittedLegacyHandoff) -> ValidatedLegacyBinding
validate_observed_format_g2(raw: bytes, *, cut: VerifiedCut,
                            source_member: PinnedSourceMember) -> ValidatedObserved
normalize_upgrade_source(*, observed: ValidatedObserved, cut: VerifiedCut,
                         source_member: InstallBinding | ValidatedLegacyBinding,
                         declaration: QualifiedDeclaration) -> NormalizedUpgradeSource
validate_restore_provenance(raw: bytes, *, readback: VerifiedRestoreReadback,
                            external_raw: bytes | None = None) -> RestoreProvenanceRef
evaluate_upgrade(*, request: UpgradeRequest, source: NormalizedUpgradeSource,
                 target: QualifiedDeclaration, point: VerifiedP0) -> UpgradeDecision
~~~

1. **Producer/reviewer и qualification.** Ровно схемы R2 §4.4. Producer — `schema, release_id, source_commit, source_receipt_sha256, data_format_declaration_sha256, source_provenance_sha256, release_payload_tree_sha256, release_builder_receipt_sha256, producer_identity_ref, issued_at, result`. Reviewer — `schema, release_id, source_commit, data_format_declaration_sha256, source_provenance_sha256, release_payload_tree_sha256, reviewer_identity_ref, reviewer_role, subject_author_identity_ref, participated_in_authorship, reviewed_at, result`. Даты связаны с exact семейной работой, выбор не по newest. Сверить exact raw members, `release_id/commit/tree/variant`, SHA declaration/provenance, payload tree и admitted builder receipt. Producer source receipt тот же, что в release provenance. SHA final manifest покрывает эти exact bytes, никогда не включается в саму аттестацию. `VerifiedReleaseFamily` даёт exact raw members, verified payload tree и digest final manifest. `AdmittedReleaseAuthority` даёт exact ожидаемую family/роль/raw subject hash и разрешённые реально привязанные identities, не новый реестр и не значение из проверяемого JSON. Reviewer должен действительно быть independent non-author соответствующего subject, отличаться от author/issuer и producer, участие false. Exact факты подаются в неизменный `evaluate_qualified_acceptance`. Из ACCEPT следует `QualifiedDeclaration = (release_id, manifest_sha256, declaration_sha256, qualification_family_sha256, source_lineage_pins, declared_stores, qualified_edges)`. HOLD, stale, conflict, отсутствие provenance/identity или DRAFT/WITHDRAWN qualification не дают. Нет нового издателя, повторной подписи или присваивания generation.
2. **Runtime receipt.** Предпочтительный кандидат — одна receipt из exact R2 §4.5 при отделённом физическом доказательстве в уже существующем J, закреплённом тем же seal/terminal. Схема `friday.product.runtime-install-receipt.v1` содержит exact R2 keys от `install_operation_id` до `unknowns[]` и правила R2 §5.2 на generation bindings и historical refs. Физические поля не добавляются молча в v1. `VerifiedInstallCommit` создан существующим проверяющим J из readback actual op/attempt/instance, receipt SHA, seal SHA, pre-seal tip и terminal completion/final tip, active+retained inventory и exact decision. Сверить COMMITTED, ALLOW, native/project/config pins, declared generation roster и точный source backup/descriptor или доказанную fresh-absence. Записи historical refs не дают current credit. Один канонический J path `J/operations/<op>/receipt.json` и одна byte-identical Recovery копия. `InstallBinding` содержит safe receipt SHA, instance/operation, release triple, validated generation bindings и join к durable physical proof. Новый backup cut не записывается заново в старый receipt. Offline receipt `friday.release-offline.v1`, marker и restore genesis этим типом не являются. P1-C требует принять это разделение явно.
3. **Observed и нормализация.** `PinnedSourceMember=(canonical_relative_role,raw_bytes,raw_sha256)` предъявляется только владельцем verified custody. Проверяются union §2, source observation/cut, SHA и exact member roster, common closed R2 shape, counts, nested arrays, projection digest. Общее тело можно вынести в private function без изменения G1 public v1/strict current. G2 требует COMPLETE/PROVEN/MATCH, полный GLOBAL/PROFILE/SHARED и route/delivery coverage, observed exact counts, no unknown dependent facts/effects. Узкие N/A относятся только к selected branch/phase или proven-absent member. Legacy member валидируется до превращения в `ValidatedLegacyBinding` из protected source observation, обеих проверок и атрибуции, никогда не создаёт synthetic COMMITTED. Pure conversion возвращает `NormalizedUpgradeSource=(kind,instance_id,op_id,attempt_id,source_release_id,source_manifest_sha256,source_declaration_sha256,source_qualification_family_sha256,source_declared_stores,source_observation_id,source_cut_id,source_binding_sha256,observed_format_sha256,same_cut_proof_sha256,observed_store_bindings,cohort_effect_projection_sha256)`. Qualified roster и family SHA берутся из принятого `declaration`. Typed согласуется с immutable receipt roster, legacy с attributed historical artifact и квалифицированной декларацией. Observed generation берётся из доказательства этого среза, а не из совпадения schema/FTS, marker или скопированного DECLARED.
4. **Restore provenance.** Один raw record `friday.product-restored-state.v1` с closed top-level и nested keys Recovery R2 §9 и exact expected-record comparison `friday_recovery._validate_provenance`. Владелец schema и readback — Recovery. Metadata не публикует его повторно и не переносит private поля в свои records. `VerifiedRestoreReadback` подтверждает internal authoritative object, exact bundle/cut/point, target/effect admission/P1 relation, фактическое genesis/current/roots/locks/journal/seal и fresh non-null CAS/inventory, `origin_restore_id`, `previous=null` у genesis. Валидатор сверяет raw SHA, схему, ожидаемую проекцию и байты optional export при наличии. Возврат `RestoreProvenanceRef=(restore_id,recovery_point_id,restore_record_sha256,closed_target_inventory_sha256,start_eligible=false)`. Бумажный record, export-only или synthetic raw readback не дают START. Absolute path из protected authoritative record в результат Metadata не попадает.

Release family также закрывает точные R2 §4.3 `install-descriptor.json` и `release-provenance.json`. Из первого сверяются declaration/native/project/variant и exact required recovery roles/receipt schema. Fresh EMPTY требует `fresh_install_empty_cohort_allowed=true` в принятом descriptor и отдельной фактической EMPTY admission. Поле descriptor не может отменить stopped backup для existing data. Второй закрывает `release_id, source_commit, source_tree, source_receipt_sha256, project_map_sha256, variant_id, immutable_source_refs` и свой discriminator. Provider semantic digest считается над ограниченной, валидированной проекцией, а raw evidence SHA — над исходными байтами. Для legacy handoff принимает exact issued identity and custody refs существующего допуска, не имя из marker. Результат его валидации — `(raw_sha256,cut_id,source_observation_id,instance_id,op_id,attempt_id,attributed_release,binding_evidence_sha256)`. Scope/identity/readback HASH проекции не дают права на текущую generation без independently joined G3 facts.

Ошибки raw-границы — `MetadataError(code,path)` с безопасным schema-field path из фиксированного словаря. G2 не передаёт неизвестное имя поля, bytes, пользовательские значения, OS filename или строку исходного exception в CLI. На стыке операции это HOLD с закрытой причиной, а не traceback. JSON прямо из диска и G1 path overload не используются для G2 ingress, чтобы защита custody оставалась у владельца чтения. Raw SHA не заменяется semantic canonical digest. Для semantic digest сохраняются R2 §5–6, domain separator и значения UNKNOWN, уникальные ключи и порядок order-sensitive preconditions.

## 4. IC2 — единственное решение до placement

`UpgradeRequest` — ровно `{instance_id, op_id, attempt_id, tuple}`. `tuple`:

~~~text
{
  source_release_id, source_manifest_sha256, source_declaration_sha256,
  target_release_id, target_manifest_sha256, target_declaration_sha256,
  source_cut_id,
  p0_point: {recovery_point_id, payload_manifest_sha256, manifest_sha256,
             archive_sha256, seal_sha256, cut_id},
  operation: "EXISTING_UPGRADE"
}
~~~

`VerifiedP0` — in-process итог Recovery из **одной** проверенной custody snapshot, ровно `{p0_point, instance_id, op_id, attempt_id, backup_operation_id, source_observation_id, observed_format_sha256, source_binding_sha256, same_cut_proof_sha256, cohort_effect_projection_sha256, verification_receipt_sha256}`. Scope владельца исходной операции не подменяется `backup_operation_id`. Его появление требует готовых R3 input contracts и G4 sealed/retrievable/source cutoff proof. `verify_bundle` даёт только format credit, частичный `_point_for` не дополняется полями, присланными вызывающим JSON. Reopen надо исключить или повторно связать с теми же raw SHA/identity на том же fence. Нельзя собирать по отдельности совпавшие поля разных точек.

**Связки ALLOW.** Все шесть P0 pins, source_cut, descriptor, source observation, exact raw binding, original instance/op/attempt и квалификации сторон должны совпасть. Проверить accepted semantic и effect evidence по полному roster, включая все физические экземпляры в aggregated cohort. Для каждого обязательного `store_kind` ровно наблюдаемый current source endpoint `(store_kind, release_id, generation_id)` должен соответствовать declared qualified source. Target endpoint берётся из **qualified target declaration**, не из наблюдения ещё не размещённого store. Ребро берётся из qualified target declaration/evidence и покрывает exact direction и нужный store. R2 edge не имеет `store_kind`. Resolver связывает его только при уникальном совпадении endpoint membership с одним обязательным store на каждой стороне и одной exact role. Нет fan-out на совпавшие generation labels. При ambiguity/отсутствии edge — HOLD.

EXISTING_UPGRADE в запросе, UPGRADE в receipt и WRITE/MIGRATE/READ/RESTORE в edge — разные enum. Для минимальной placement ветки требуется WRITE/COMPATIBLE и точно выполненные известные preconditions каждого store. READ, обратное ребро и RESTORE_ONLY не подходят. MIGRATE/REQUIRES_MIGRATION и неизвестное precondition означают HOLD до отдельного точного migration contract с approved semantic mapping/readback. Этот дизайн не вводит migration runner/DSL и не обещает миграцию. Если нужный store не требует изменения формата, его explicit WRITE совместимость всё равно обязательна. Историческая legacy generation UNKNOWN не блокирует переход, когда доказаны current evidence, новая квалификация и directional edges.

~~~text
ALLOW = {decision:"ALLOW", evidence:{
  instance_id, op_id, attempt_id, tuple, backup_operation_id,
  source_observation_id, source_binding_sha256, observed_format_sha256,
  same_cut_proof_sha256, cohort_effect_projection_sha256,
  verification_receipt_sha256, source_qualification_family_sha256,
  target_qualification_family_sha256,
  source_generations:[{store_kind,release_id,generation_id}],
  target_generations:[{store_kind,release_id,generation_id}],
  selected_edges:[{store_kind,edge_id,edge_sha256}]
}, decision_sha256}
HOLD = {decision:"HOLD", reasons:[Reason]}
~~~

Digest решения — R2 canonical safe digest точной `evidence` без собственного digest. Roster отсортирован по `store_kind`, unique. `edge_sha256` — semantic digest полного закрытого accepted edge с сохранённым порядком preconditions. Для новой проекции используются её closed shape/sort, не общий fallback G1 canonical-dispatch. Reasons — bounded unique фиксированные коды без echo входа: DECLARATION_REJECTED, AUTHORITY_UNBOUND, SOURCE_IDENTITY_UNKNOWN, INVALID_CURRENT_CUT, CURRENT_GENERATION_UNKNOWN, MISMATCH, CONFLICT, P0_UNBOUND, P0_PIN_MISMATCH, EDGE_MISSING_OR_AMBIGUOUS, INCOMPATIBLE, MIGRATION_OR_PRECONDITION_UNBOUND, FENCE_OR_CAS_LOST, LATER_EFFECTS_UNKNOWN, ROLLBACK_FORBIDDEN, RESTORE_PROVENANCE_UNKNOWN. HOLD не содержит decision digest, годный для J1. Pure ALLOW не исполняет эффекта. Перед J1 coordinator сверяет original context, P0/decision pins и preimage.

Fresh EMPTY — отдельная preflight ветка координатора. Qualified target и точные admitted scope/absence/no-writer/no-permit/no-unsettled-attempt, затем J0/J1 с pinned EMPTY proof. Нет P0, source release/generation или фиктивного вызова `evaluate_upgrade`. Ветку нельзя выбрать при неизвестном содержимом или для повторного использования потраченного EMPTY.

## 5. Кто вызывает и что остаётся у Recovery G3/G4

| Durable граница | Вызов существующих компонентов и результат |
|---|---|
| Preflight → J0 | Existing release coordinator проверяет target family до допуска эффектов, original bounded clock/admission и exact protected scope. J0 LIFECYCLE_INTENT до удаления permit, STOP и любого custody write. В J0 привязаны исходные preimages, полный expected writer roster, unit/instance/boot/epoch и пустой H-write set. |
| J0 → STOPPED_SOURCE | Один разрешённый STOP не повторяется после UNKNOWN. STOPPED_CLEAN и settled jobs проверяются до захвата фактических writer locks. STOPPED_FENCED подтверждается после непрерывного захвата нужных source writers и сверки roster. Только тогда durable ex ante observation. Lifecycle не ждёт target receipt, P0 или writer proof, который ещё нельзя получить до STOP. |
| STOPPED_SOURCE → P0 | Existing backup path копирует raw layout и sidecars из этого cut, а typed receipt только при typed ветке. Семантика вычисляется только на detached protected copy. После second same-cut readback release coordinator формирует и валидирует legacy binding, если выбрана legacy ветка. Он передаёт этот поздний member в `seal_stopped_point`. Затем Recovery закрывает descriptor/final/archive/seal и проверяет retrievability. H не меняется. |
| Verified P0 → J1 | Coordinator передаёт точный verified P0 и обогащённый source в Metadata, получает exact IC2 decision. Повторно сверяет удерживаемый контекст/preimage и публикует durable J1 PREPLACEMENT_INTENT до создания H/stage/retire. J1 связывает approved decision bytes и original cut/custody. |
| J1 → терминал | Сохраняются штатные intent/effect/fsync/readback, native/managed roles и retained predecessor. Только после placement и full active+retained readback — target receipt и commit seal, COMMIT_COMPLETE с pre-completion tip и final tip readback. Иначе нет FILE_COMMITTED. |
| Терминал → возможный return | Точный target receipt/seal, fresh physical readback, recovery/meta conditions и durable `target_write_possible` **до** снятия fence/permit для target writer. Публикация permit и START — отдельный допуск, не побочный результат IC2 или restore. P0 не зависит от target receipt, который нужен лишь для последующей P1/return. |

Предлагаемые будущие стыки в существующем `friday_recovery.py`, без нового административного глагола:

~~~python
copy_stopped_source(*, lease: HeldSourceContext, staged: StoppedSource,
                    custody: AdmittedBackupTarget) -> CopiedSource
seal_stopped_point(*, lease: HeldSourceContext, copied: CopiedSource,
                   second: StoppedReobservation,
                   source_member: PinnedSourceMember) -> VerifiedP0
verify_point_for_upgrade(*, lease: HeldSourceContext, expected: P0Point,
                         staged: StoppedSource, custody: AdmittedBackupTarget) -> VerifiedP0
~~~

`CopiedSource` закрывает ровно point/backup/cut/source observation, immutable raw custody and manifest SHA и detached semantic input ref. `seal_stopped_point` получает проверенные семантические факты из того же backup (вызывает G3 как часть своей обычной работы, не отдельный sweep), формирует observed bytes через Metadata, верифицирует manifest/archive и публикует внешний seal только на согласованной durable границе. `verify_point_for_upgrade` — продолжение существующего verify на exact point под тем же контекстом, не повтор capture. Вторая полная проверка не нужна, если exact proof из seal уже удовлетворяет тому же пределу и не было reopen/drift. Возврат VerifiedP0 только после G4 evidence, иначе closed refusal через существующий `RecoveryG2Error.reason` или принятый successor reason, данные H не меняются. Сам Metadata не вызывает Recovery обратно. Архивируется исходный raw payload с WAL/SHM/journal/sidecars, а не заново прочитанный H и не semantic scratch.

Integrated `HeldSourceContext` заимствует **тот же** original coordinator и его проверенные OFD, scope/boot/epoch/op/attempt/deadline. Recovery проверяет живую пригодность на copy, reobserve, seal и verify. Он не делает acquire/release/reacquire и не принимает сериализованный токен за held lock. Standalone ordinary backup владеет своим acquisition: admission до STOP, actual writer locks после clean stop, fence до конца custody. Он использует тех же consumers и получает ту же форму evidence, но не подмешивается в integrated workflow. Нынешний Lease и original clock остаются опорой offline тестов, не объявляются эксплуатационным manager/clock договором.

**Зависимости, а не реализация.**

- **Recovery G3** предоставляет reviewed VerifiedCut: прямая связь first/second source observations, полный protected per-store manifest/absence mapping, fixed SQLite/FTS/schema/catalog/effect projections на detached copies, exact safe classes и qualified interpretation. Обязательные raw roles включают MAIN/WAL/SHM/JOURNAL и declared sidecars, с proven absences. Если один public cohort агрегирует несколько эквивалентных stores, representative row сверяется с **каждым** physical store через protected proof. Один пример не закрывает остальных. G3 также владеет semantic readback restored target и безопасной verified current-generation атрибуцией, если принятый источник позволяет её доказать. Никакого произвольного SQL, сырья в публичном descriptor, WAL checkpoint/rebuild, main-only или WAL-R2 credit.
- **Recovery G4** предоставляет exact distinct sealed P0/P1 pins, lineage/parent-cut, binding к пооперационному latch и полностью reconciled effect/attempt/delivery/ACK/resume roster. При PROVEN_NO_LATER_EFFECTS требуется настоящая scoped proof, не отрицание по timeout/тишине. При SEALED_P1_PRESENT — retrievable distinct custody и сверка effect/lineage, без P0 overlay. При unknown сохраняются journal/history и затронутый HOLD, ни START/ACK/delivery/resume, ни повтор старого эффекта. После возможной записи Source424 — никакого code-only Core315 возврата, сначала отдельная P1/custody/reconciliation; G2 raw restore и start_eligible=false сами ничего не разрешают.

Минимальный ожидаемый интерфейс данных от этих будущих пакетов:

~~~text
G3 -> VerifiedCut {
  recovery_point_id, backup_operation_id, source_observation_id, cut_id,
  instance_id, op_id, attempt_id, payload_manifest_sha256,
  first_readback_sha256, second_readback_sha256, same_cut_proof_sha256,
  protected_member_roster_sha256, cohort_effect_projection_sha256,
  observed_store_bindings:[{store_kind, release_id, generation_id, evidence_sha256}]
}
G4 -> VerifiedP0 (shape §4), only after accepted sealed-point verification
G4 -> verified effect proof for restore/return:
  exact selected_point, later_point_or_null, target_write_possible,
  disposition, lineage_and_cut_order_sha256, reconciliation_sha256
~~~

`observed_store_bindings` — unique и ordered по store kind только после per-store protected roster closure, иначе G3 сообщает typed отказ, не сворачивает неоднозначные физические stores в одно значение. G4 помечает UNKNOWN_HOLD, если disposition нельзя доказать. Ни эта проекция эффекта, ни raw restore G2 не выдаёт нового допуска. Новые публичные G3/G4 функции, семантическая версия SQLite, таблица классов и реализация acquisition остаются в их отдельном design. Здесь закреплена потребность потребителя в конкретных фактах, а не их новый источник.

## 6. Открытые согласования и стоп-условия реализации

| ID | Расхождение в точных входах и минимальный следующий шаг |
|---|---|
| **P1-A — qualification origin/lineage** | Закрытый release store v1 в `friday_release._manifest_rows` не содержит exact R2 immutable `provenance/{data-format,install-descriptor,release-provenance,release-producer-attestation,release-review-attestation}.json` и checked builder proof. Source-path `release/metadata` не второй runtime artifact. Принять один versioned product-roster с этими exact members и прежними native/project/runtime pins, сохранить v1 readers. У уже выпущенного исторического artifact новый legacy qualification не может появиться в его старом manifest. Для legacy нужны неизменный historical release/manifest и отдельно принятая новая qualification family с immutable cross-reference на исторические bytes. В IC2 source_manifest_sha256 остаётся исторический artifact, digest новой family идёт только в доказательстве. Если точного issuer/builder/identity source и допустимого места связки нет, соответствующая ветка HOLD. Не перезаписывать manifest/receipt, не добавлять второй release ID в S, не считать checksum authority и не создавать signing infrastructure в G2. |
| **P1-B — closed Recovery and Metadata wire** | Recovery G1 требует synthetic keys `recovery_point_id/payload_manifest_sha256` в observed, exact runtime-only metadata roster и SHA-shaped release ID. Metadata G1 требует `backup_id/backup_payload_manifest_sha256` и не принимает tag. Recovery raw G2 `_load_bundle` требует synthetic_test_double со свежим backup cut прямо в старом receipt. Ни один код не может читать предложенный product bundle как есть. Принять §2 crosswalk, две closed product версии/роли и typed opaque ID/UNKNOWN, без aliases и расширения G1. Также явно принять predecision N/A для optional static compatibility. Пока exact producer/consumer wire не принят совместно, этот переход HOLD, format-only credit не повышается. |
| **P1-C — single receipt and physical proof** | Offline `receipt.json` и fixed Metadata R2 `runtime-install-receipt.v1` не совпадают. Installer R2 требует H/physical/attempt/P0/active+retained evidence, Metadata receipt v1 не содержит этих ключей. Согласовать один canonical J path и точное дополнение существующим J physical proof, закрытым тем же seal+terminal tip, как в §3. Если Installer действительно требует эти ключи в самих receipt bytes, согласовать одну явную закрытую combined successor schema, не принимать одновременно две canonical receipts. Архивная копия остаётся byte-identical. До принятого producer/parser — HOLD на typed runtime binding. |
| **P1-D — actual fence/permit/custody** | В file-only execute флаг STOP synthetic, snapshot code-only, writer lock не подтверждает roster всех реальных writers. Имеются разные имена fixture `start.permit` и Lifecycle default `start-permit`. Перед любым integrated provider нужен один exact basename/location, привязанный к unit и текущему coordinator/status. Параметр существующего helper достаточен, если accepted unit это имя подтверждает. Реальные manager proof, authority и clock/coordination не выводятся из mock, existing 30s harness или systemd STOP configuration. До G3/G4 closed source/effects нет production P0. В этом scope никакого live retry. |
| **P1-E — exact logical endpoints** | R2 не задаёт текущий источник атрибуции generation legacy и не имеет store selector на edge. При отсутствии accepted same-cut bindings или при неоднозначном endpoint resolver HOLD, даже если project/native совпали. Минимум — повторно использовать existing declared endpoint lists при их однозначности и approved G3 mapping. Если одной uniquely resolved edge на store недостаточно, сначала узкое согласование явной store-атрибуции в qualification evidence, а не изменение G1/догадка. Миграция остаётся за отдельным принятым contract. |

Synthetic positive control подтверждает работоспособность **формы** при наличии всех exact inputs. Не закрывает P1-A–E в продукте. Противоречащий кусок не идёт в реализацию до согласования Кими и независимого PASS. Независимые pure parser/predicate tests возможны позже только по отдельному CONTROL.

## 7. Минимальные изменения после нового допуска

| Владелец | Предлагаемый существующий путь и граница |
|---|---|
| Metadata author | `scripts/product_metadata.py`, `tests/test_product_metadata.py` — G2 validators/normalization/IC2 с неизменными G1 API и vectors. Не добавлять Metadata CLI/daemon/collector. |
| Installer author | `scripts/friday_release.py`, `tests/test_friday_release.py` — exact integration контракты в текущем координаторе, не второй execution loop. Защищённый admission/roster/clock/checks сохраняются. `scripts/friday_install.py` только если закрытый direct-load seam требует узкой правки. Текущие protected sibling, `-B` и output clock обязательны. Для нового внутреннего вызова нельзя полагаться на случайный `scripts` из окружения. |
| Lifecycle owner | `scripts/friday_lifecycle.py`, `tests/test_product_lifecycle.py` — переиспользовать чистые наблюдения и parametrized permit helper. Не менять unit и не проектировать manager contact здесь. |
| Recovery owner | `scripts/friday_recovery_format.py`, `scripts/friday_recovery.py`, `tests/test_product_recovery_format.py`, `tests/test_product_recovery.py` — product wire, canonical member roster, proof seam и его отрицательные проверки только после принятого Recovery design. G3/G4 tests и реализация принадлежат отдельным Recovery пакетам. `readback_bundle` и форматный archiver не получают новый смысл по умолчанию. |

Порядок после design PASS: закрыть exact wire/ownership choices → pure validators и fixtures → изолированные provider/consumer contract joins → общий focused offline прогон на том же exact составе. Административные или продуктовые возможности не включаются самим прогоном. Результат исходного G1 и прежние reviewed snapshots не редактируются.

## 8. Обязательные focused synthetic проверки

| Группа | Минимальная матрица |
|---|---|
| Raw qualification / normal binding | Closed producer/reviewer positive. Extra/missing/duplicate key, raw digest, stale family/builder/receipt, issuer unresolved, reviewer=author/producer или participated, DRAFT/HOLD. Typed current с actual sealed receipt и observation cut вне immutable receipt. Missing durable terminal, previous receipt, synthetic marker или tampered rosters → HOLD. |
| R3 legacy и tags | Положительный historical-generation UNKNOWN + exact attributed release + current store bindings + qualified directed edges, а отдельно тот же fixture с UNKNOWN current/UNKNOWN release/edge отсутствует. Mixed tags, extra sibling, wrong member/raw SHA, marker-as-COMMITTED, forward digest/cycle, несовпадающие observation/cut, second readback drift, null roots/CAS/locks → отказ до seal/placement. Поля через checked sealed bytes, не echo автора. |
| Descriptor / scope | Wrong payload/hash/cut, COMPLETE с missing ledger или отсутствием доказанного JOURNAL/WAL/SHM/sidecar. Два физических stores в одном cohort, один incomplete при корректном representative → HOLD. OBSERVED zero не равно UNKNOWN/PARTIAL. POPULATED WAL raw сохранён, scratch/source digests раздельны, derived semantic projection не заменяет raw custody. |
| P0, IC2 и J0/J1 | По одному неверному/неполному pin из шести, другая op/attempt/instance, stale evidence, не тот observed binding SHA, смешение bytes после verify. Wrong store/declaration/generation даже при равных label; reverse/READ/RESTORE_ONLY/missing WRITE, ambiguous edge, неподтверждённое precondition или migration → HOLD. Explicit fresh EMPTY без P0 проходит, UNKNOWN/nonempty/unresolved и повтор EMPTY не проходят. JSON-as-lock, second flock/reacquire, writer до STOP, потерянный lease → без placement. |
| Терминал и эффекты | Сохранить шесть documented cuts, особенно после permit unlink и до J1, before rename и перед terminal readback. Нет эффектов H до J1 и auto-replay после uncertainty. Durable receipt+seal недостаточны без complete/final tip. P1 missing/wrong lineage/parent/cut, later UNKNOWN, incomplete reconciliation, возможная запись target и code-only/P0-over-P1 → HOLD, ноль новых attempts/ACK/resumes/START. |
| Restore / readback | Internal raw record + exact target/genesis/closure pass с start_eligible=false. Wrong instance/CAS/target/cut, export-only или differing bytes, semantic proof отсутствует → не operational PASS. Сохраняется raw G2 outcome и provenance. |

Будущая совместная команда **только** для допущенного exact candidate и существующего test-only интерпретатора:

~~~bash
TEST_PYTHON=/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python
PYTHONDONTWRITEBYTECODE=1 "$TEST_PYTHON" -B -m pytest -q -p no:cacheprovider -o addopts='' \
  tests/test_product_metadata.py tests/test_friday_release.py \
  tests/test_product_lifecycle.py tests/test_product_recovery_format.py \
  tests/test_product_recovery.py tests/test_installer_cli_diagnostics.py
~~~

Использовать credential-free inline pytest fixtures и `tmp_path`, без installed tree, native/VM/Gateway/manager, real capture/exposure/recovery и без новой среды. Не выдавать synthetic PASS за независимый design, production P0/P1, live update или восстановление. Девять старых installer regressions — NOT_RUN, внешняя зависимость от exact authorized Hermes composition и исходного pinned fixture/`cli_guard.py`. Четыре диагностики отдельны. Поиск этой оснастки и historical attestation не повторялся. Команда выше в этом design-only пакете **не запускалась**.
