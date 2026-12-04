# Deferred product gates — joint integration addendum R2

**Статус:** focused correction после original-Sol HOLD `7690b2fea73c30915836817de2edc18f795947158a31b320d4c88231cba6c01d`; design only до нового independent PASS и implementation CONTROL.

**Сохраняемые subjects:** Metadata R2 `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`, Recovery R2 `0dada9e4745e4ed39c9ffaf1e7fd4d512cda2d5a0029aa1b0c543077359fd55d`, addendum R1 `35a390588aa77c713e49c724ce87694d6ed4efa2c0eb7609c1f4cf84f9cd6673`. R2 исправляет только перечисленные пересечения; остальные accepted boundaries и старые G1/G2 scopes неизменны.

## 1. F1 — closed refs, order и journal roster

1. Отменяется generic recursive запрет по имени `manifest_sha256`. Closed product schemas явно разрешают уже существующие historical/parent refs:
   - `payload.parent_p0.manifest_sha256`;
   - `final.parent_p0_full.manifest_sha256`;
   - `legacy.historical_release.manifest_sha256`;
   - `release_selection.current/previous/journal_referenced[].manifest_sha256`;
   - accepted historical `source_refs`/`immutable_source_refs`.
   Каждый ref связывается с проверенными historical bytes. Запрещены refs на **будущие containing final/archive/seal/IC2/J1 текущей создаваемой точки** и любые не входящие в closed schema digest fields. Это path/subject-scoped правило, не фильтр по имени ключа.
2. Внутри каждого logical cohort product-v2 raw rows сортируются по `(physical_store_id,member_class)` и имеют unique pair. Canonical digest и validator используют тот же порядок; G1 ordering не меняется.
3. `release_selection.journal_referenced[]` в проверяемом product release roster содержит только OBSERVED pins с полными archive release trees. UNKNOWN historical ref сохраняется отдельно в `final.historical_live.unresolved_journal_refs[]`, не подменяется OBSERVED и блокирует dependent upgrade или release-dependent restore genesis. Historical custody без dependent transition может сохранять UNKNOWN.

## 2. F2 — явный verified full parent

Exact builder/writer signatures получают keyword-only nullable `parent_p0_full`:

```python
build_product_final_manifest(..., parent_p0_full=None,
                             protected_roles=(), historical_live=None)
write_product_bundle(..., parent_p0_full=None,
                     protected_roles=(), historical_live=None)
```

- P0 требует `parent_p0_full=null`, `parent_p0=null`.
- P1 требует independently verified historical P0 six-field P0Point; `payload/final.parent_p0` равен его exact three-field projection, а `final.parent_p0_full` равен всем шести полям, включая archive/seal/cut.
- Builder не вычисляет недостающие поля из трёх. Raw final+seal закрывают full parent. Format verifier возвращает structural facts; G4 отдельно сравнивает их с реально verified P0/P1. Различие full parent при одинаковых трёх полях отказывает до target effect.
- `verify_product_bundle` и `VerifiedPoint` возвращают `point_kind,parent_p0_full` без создания current authority.

## 3. F3 — cut_facts transport и provisional→final generation

Единый API:

```python
observe_stopped_source(*, lease, copied,
                       observed_store_bindings) -> VerifiedCutFacts
validate_stopped_cut(*, lease, copied, cut_facts, second) -> VerifiedCut
seal_stopped_point(*, lease, copied, cut,
                   observed_bytes, source_member_bytes) -> VerifiedPoint
```

1. `cut_facts` — immutable opaque result `observe_stopped_source`; `validate_stopped_cut` обязан получить именно его и сверить raw SHA/identity с `CopiedSource`, staged, second и held context. Вызов без cut_facts или с reconstructed caller dict отказывает.
2. До second generation evidence является **provisional same-cut attribution**, не финальным current verdict:
   - typed: canonical existing receipt+qualified declaration+staged identity+per-physical roster;
   - legacy: exact admitted handoff+staged identity+separate qualification family+per-physical roster, **без будущего final legacy binding и без fake COMMITTED**.
3. После second `validate_stopped_cut` возвращает VerifiedCut. Затем coordinator формирует final legacy member; Metadata валидирует его против того же VerifiedCut и подтверждает, что provisional bindings не изменились. Seal использует тот же cut; никакого другого reconstructed cut.
4. Каждый `observed_store_bindings[]` и соответствующий VerifiedCut row содержит `physical_store_ids[]`. Нормализация выполняется по `(release_id,store_kind)`; все `(store_kind,physical_store_id)` memberships должны быть закрыты ровно один раз внутри logical mapping. Повтор одного global physical DB в SESSION/ROUTE/DELIVERY разрешён как разные store_kind mappings; alpha+beta требуют оба physical IDs. UNKNOWN/missing/ambiguous membership => dependent HOLD.

## 4. F4 — canonical per-store MIGRATE value и actual completion ingress

### 4.1 Specification отделена от value

Каждая migration `rows[]` запись дополнительно содержит `projection_spec_sha256`; существующие `pre_projection_sha256` и `post_projection_sha256` сохраняются.

`projection_spec_sha256=D(closed projection specification)`: fixed query_set, exact field list/order, safe normalization, physical/logical memberships, store-specific record/effect filters и digest domain. Спецификация не содержит observed result.

Единственное сравниваемое value:

```text
StoreProjectionValue {
  schema=friday.product.store-projection-value.v1
  store_kind,scope_class,release_id,generation_id
  physical_stores[]={
    physical_store_id,
    format_projection,format_descriptor_sha256,
    record_projection,
    physical_member_roster_sha256
  }
  logical_memberships[]={physical_store_id,scope_class,store_kind}
  effect_projection                 # только относящиеся к store safe facts
}
```

Arrays сортируются по physical ID и `(scope_class,store_kind,physical_store_id)`; record/effect nested order остаётся fixed contract. `pre/post_projection_sha256=D(StoreProjectionValue)`. All-cohort digest с raw rosters не подменяет это value.

- До J1 Metadata вычисляет actual source StoreProjectionValue из protected P0 и сравнивает с `pre_projection_sha256`.
- После clean P1 actual target StoreProjectionValue сравнивается с заранее выпущенным `post_projection_sha256`.
- Missing/UNKNOWN/ambiguous spec/value/membership => HOLD; никакой post-hoc подгонки expected bytes.

### 4.2 Typed actual runtime completion

`verify_post_migrate_point` получает дополнительный обязательный typed input:

```python
verify_post_migrate_point(*, point, migration_decision,
                          target_declaration, runtime_completion)
```

`runtime_completion: VerifiedRuntimeCompletion` создаётся только existing protected INITIAL-return/P1 readback path, не из caller JSON:

```text
schema=friday.product.verified-runtime-completion.v1
migration_decision_sha256
target_receipt_sha256,target_seal_sha256,target_terminal_tip_sha256
initial_return_op,initial_return_intent_sha256,write_latch_sha256
initial_permit_sha256,permit_absence_readback_sha256
p0_point,p1_point                              # complete six-field refs
p1_observed_format_sha256,p1_verification_receipt_sha256
runtime_completion_contract_sha256
writer_exposure_reconciled_sha256
no_repeat_evidence_sha256
actual_post_projection_sha256
```

Verifier связывает exact original decision, current target terminal, INITIAL permit/return/latch, durable permit absence+STOP/writer fence и P0/P1/full semantic/effect readback. `runtime_completion_contract_sha256` происходит из заранее independently accepted RMQ evidence; фактический integrated completion доказывается этим P1/return join, не static SHA или READY.

`PostMigrationProof` нормализует эти уже verified facts. Missing/mismatch сохраняет P1/UNKNOWN и HOLD; restore equality не очищает HOLD. Нет нового START, runner или migration execution.

## 5. F5 — SOURCE-offline historical proof

Product final `historical_live` становится closed product-v3 record:

```text
staged_observation={object,raw_sha256}
first_observation={object,raw_sha256}
second_observation={object,raw_sha256}
same_cut_proof={object,raw_sha256}
typed_terminal=null | {
  placement_verified_ref,commit_seal_ref,commit_complete_ref,final_tip_ref,
  active_retained_inventory_ref,
  receipt_sha256                       # равен selected typed member
}
legacy_terminal=null | {
  handoff_ref,historical_marker_ref,current_binding_ref,
  root_lock_CAS_refs[]
}
unresolved_journal_refs[]
```

1. Embedded observation/proof objects находятся в final bytes, созданных после second. Archive содержит exact final bytes; поздний second не добавляется в ранее hashed payload.
2. Каждый `*_ref` — closed `{payload_role_id,relative_path,raw_sha256}` на ранний immutable historical payload member. Terminal J raw bytes и typed receipt/selected member обязаны быть retrievable из archive. Нет live absolute path или ссылки на старый S/SOURCE.
3. `SEALED_HISTORICAL` восстанавливает structural VerifiedCut только из final embedded first/second/same-cut+observed/payload+terminal refs. Он не получает current held authority. `UPGRADE_CURRENT` дополнительно требует live held context/current generation admission.
4. До restore `INCOMPLETE` verifier проверяет все objects/refs/terminal/inventory/release trees. Missing/mismatch/SOURCE dependency отказывает. UNKNOWN current допустим для historical custody, но exact selected release и необходимый terminal/genesis proof обязательны для dependent restore; иначе отказ до target effect.
5. Единственный selected source member и seal сохраняются; новых semantic/terminal side files нет.

## 6. F6 — точный SHARED N/A, без fake zero

Для полного exact synthetic four-store PASS product v2 допускает узкое исключение:

- только `format_projection.sqlite_schema_version` и `fts_storage_version`;
- только `{status:"NOT_APPLICABLE",value:null}`;
- только `contract_id=CORE315_SOURCE424_REAL_FORMAT_SYNTHETIC_DATA`, `physical_store_id=ic2-shared`, mapping `(SHARED,SESSION_STATE)`;
- fixed runner обязан доказать отсутствие `SCHEMA_VERSION` и `STATE_META_SAFE` для этого store, сохраняя raw hosted-room schema/table roster+digest и все остальные required fields OBSERVED.

`format_descriptor_sha256` включает N/A canonical values. Ноль, UNKNOWN, PARTIAL, root/profile values или production mapping не подставляются. Product validator отклоняет это N/A в любых других stores/fields/contracts; G1 v1 не принимает его. Positive/negative vectors обязаны проверить exact shared proof, missing proof и misuse.

Если independent review не принимает это узкое представление, SHARED и dependent full current PASS остаются scoped HOLD; альтернативный wire не реализуется.

## 7. F7 — один occurrence key на каждом этапе

Fixed SQL и normalization используют два раздельных closed branches:

- `PROVEN_UID`: только nonempty SELF `display_occurrence_uid=message_uid`; grouping, ranking и join используют ровно `(session_id,proven_uid)`. Role/content/timestamp не добавляются в этот key.
- `LEGACY_TUPLE`: legacy schema, NULL, NON_SELF и accepted fallback используют ровно `(session_id,role,content,timestamp)`; content остаётся transient и не выводится.

`EMPTY_UNCOVERED`, tool/receipt-versus-plain-assistant и ambiguous compacted duplicate одного proven UID отказывают до выпуска projection. Два branch имеют собственные fixed grouped/ranked/join CTE и union только финальных safe rows; representative `active DESC,id ASC`, final ordering неизменен. Legacy no-column variant использует только LEGACY_TUPLE. Покрытие не расширяется за пределы accepted fixture.

## 8. RMQ subject до final product family

До RMQ CONTROL создаётся и независимо принимается native `RMQSubject`:

```text
schema=friday.source424.rmq-subject.v1
rmq_subject_id
target_payload_tree_sha256,native_receipt_sha256,runtime_tree_sha256
config_sha256,unit_sha256,fixture_sha256,semantic_contract_sha256
source_evidence_sha256,accepted_review_sha256
```

RMQ CONTROL и Q0/Q1/Q2 ссылаются на `rmq_subject_sha256`, **не на будущий final product manifest**. После independent RMQ PASS producer связывает тот же payload/runtime/config/fixture subset с final Source424 v2 family и migration declaration; reviewer проверяет отсутствие изменений. Это исключает future-manifest/self-digest cycle.

## 9. Граница сходимости

Все исправления находятся в существующих product validators, fixed queries, archive/final evidence и coordinator. Новых parallel wires, registry, service manager, observer, migration runner или fixture framework нет. Toy и accepted old scopes сохраняются.

Если следующий independent review выявит новое семейство дефектов или потребует дополнительную подсистему, Кими остановит направление для Architectural Simplicity reassessment, а не продолжит автоматическое расширение.
