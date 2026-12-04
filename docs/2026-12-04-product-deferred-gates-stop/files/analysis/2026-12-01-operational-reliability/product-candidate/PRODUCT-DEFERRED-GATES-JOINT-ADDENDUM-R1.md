# Deferred product gates — joint integration addendum R1

**Автор:** Кими, lead/integrator. **Статус:** design only до original-Sol joint PASS; implementation authority отсутствует.

**Subjects:**
- original-Astra Metadata/integration R2 SHA `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`;
- Kimi-owned Recovery G3/G4 R2 SHA `0dada9e4745e4ed39c9ffaf1e7fd4d512cda2d5a0029aa1b0c543077359fd55d`.

Оба design сохраняются. Этот addendum разрешает только перечисленные пересечения; при конфликте с generic fragments этих R2 controlling являются пункты ниже. Accepted R3 и старые G1/G2 APIs/bytes не изменяются.

## 1. Единый observed/final/seal wire

1. Принимается Recovery R2 §5: product observed v2 содержит ровно дополнительные root fields `source_observation_id`, `source_binding`, `semantic_projection`. Каждый logical `source_backup_members[]` item дополнительно содержит `physical_store_id`. Других semantic members/aliases нет.
2. `semantic_projection={schema,contract_id,contract_sha256,physical_stores[],effect_projection}`; many-to-many physical/logical closure, repeated complete raw rosters и `cohort_descriptor_sha256` вычисляются ровно по Recovery R2 §§5,7. Metadata validator обязан проверять их как closed v2, а не игнорировать как recovery-private data.
3. Product final v3 содержит все поля Recovery R2 §3.3 **и** Astra R2 `parent_p0_full`:
   - P0: `parent_p0=null`, `parent_p0_full=null`;
   - P1: `parent_p0_full` — complete six-field P0Point `{recovery_point_id,payload_manifest_sha256,manifest_sha256,archive_sha256,seal_sha256,cut_id}`;
   - `parent_p0` — ровно three-field projection `{recovery_point_id,payload_manifest_sha256,manifest_sha256}` этого full pin.
4. Seal v3 имеет Recovery R2 §3.4 fields. Raw `manifest_sha256` закрывает `parent_p0_full`, source tag/observation и semantic digest; archive SHA закрывает exact roster+selected member+release trees. Отдельного parent/source seal нет.
5. `VerifiedPoint` обязан дополнительно возвращать `point_kind` и `parent_p0_full`, чтобы G4/post-MIGRATE не восстанавливали их из непроверенного caller JSON. `verify_product_bundle` также возвращает эти поля как format facts без current authority.
6. Старые payload/bundle/seal v2 validators остаются отдельными. Product v3 никогда не fallback в format-only v2 после ошибки.

## 2. Pre-seal producer и legacy ordering

Единый порядок:

```text
copy_stopped_source
  -> observe_stopped_source (pre-second semantic+external generation join)
  -> second full same-cut observation
  -> validate_stopped_cut -> VerifiedCut
  -> finalize+validate legacy member only for LEGACY_SOURCE_BINDING
  -> construct/validate observed v2
  -> seal_stopped_point using that exact VerifiedCut
  -> full product verify -> VerifiedPoint/VerifiedP0
```

Public internal signatures:

```python
copy_stopped_source(*, lease, staged, custody,
                    semantic_contract, sqlite_executable) -> CopiedSource
observe_stopped_source(*, lease, copied,
                       observed_store_bindings) -> VerifiedCutFacts
validate_stopped_cut(*, lease, copied, second) -> VerifiedCut
seal_stopped_point(*, lease, copied, cut,
                   observed_bytes, source_member_bytes) -> VerifiedPoint
verify_point_for_upgrade(*, lease, expected, staged, custody) -> VerifiedP0
verify_post_migrate_point(*, point, migration_decision,
                          target_declaration) -> VerifiedMigrationReadback
```

- `CopiedSource` сохраняет exact staged reference; отдельный `staged` в `validate_stopped_cut` не нужен и не может быть подменён.
- `validate_stopped_cut` выполняет second/scope/OFD/CAS/root/lock/semantic/raw join и возвращает VerifiedCut **до** final legacy binding. Никакого reconstructed другого cut в seal.
- `seal_stopped_point` повторно проверяет тот же `cut` и copied/held context, вызывает Metadata observed/member validation, write+verify product bundle, делает durable verification output и только затем удаляет owned semantic scratch.
- Для typed ветки canonical runtime receipt остаётся неизменным; для legacy coordinator использует VerifiedCut+handoff для validation, не synthetic COMMITTED.
- Integrated borrowed context не acquire/release/reacquire; standalone acquisition остаётся отдельным режимом.

## 3. MIGRATE declaration и consumer

1. Единственный источник expected projections — Astra R2 `provenance/migration-declaration.json`, closed `rows[]`. Отдельного поля `expected_projections` не существует и не вводится.
2. Для каждого selected MIGRATE edge Metadata выбирает unique row по `(source_release_id,store_kind,edge_id)` и проверяет source/target generation endpoints, `pre_projection_sha256`, `post_projection_sha256`, runtime completion contract и effect rule.
3. `evaluate_post_migrate_projection(*,decision,target,actual,point)` сравнивает actual P1 physical/logical format+record+effect projections с **pre-existing** `post_projection_sha256` каждой selected row. `expected_projection_sha256` в MATCH — canonical safe digest ordered unique list `{store_kind,edge_id,post_projection_sha256}`; `actual_projection_sha256` — digest соответствующих actual safe projections.
4. Pre-P0 projection сверяется с `pre_projection_sha256` до J1. Missing/UNKNOWN/ambiguous row/expectation => HOLD до J1. Post-P1 mismatch => operational HOLD; restore preservation не очищает его.
5. `verify_post_migrate_point` требует `point.point_kind=P1`, typed target member, same normalized instance lineage к parent P0, exact original decision/P0/P1 full pins и actual runtime completion contract. Никакого START/migration/rollback effect.

## 4. Release content и restored provenance

- Каждый OBSERVED current/previous/journal-referenced release имеет полное immutable tree в archive по Recovery R2 fixed root IDs. Проверка выполняется с SOURCE offline до restore payload effect; ссылка на старый S недостаточна.
- Product restored provenance хранит typed OBSERVED/UNKNOWN release pin. Product genesis/current/CAS/locks создаются fresh с `previous=null`; historical bytes остаются evidence.
- Accepted raw G2 synthetic SHA-shaped release pin и его readers не переделываются. Новый product typed pin обрабатывается только product v3/genesis branch; нет fallback или receipt rewrite.

## 5. Остальные контракты без изменений

- Astra R2 canonical runtime receipt+J physical proof, product manifest v2/qualification family, add/install/update/return, scoped grants, one `J/start.permit`, current READY versus RESPONSE_UNKNOWN и STOP-* остаются controlling.
- Recovery R2 detached-copy/no-atime/fixed queries, two named contracts, full real-format fixture mapping, G4 dispositions/reconciliation, no replay и durable evidence/scratch rules остаются controlling.
- Scenario R1 primary typed-normal и отдельный DEV legacy gate не меняются. Synthetic qualification policy не выпускает values до independent review+owner CONTROL.

Если original Sol не принимает §1 semantic/physical wire или §2 pre-seal ordering, соответствующая product semantic v3 ветка HOLD и альтернативный parallel wire не реализуется. Toy unit contract и accepted old format-only scopes сохраняются независимо.
