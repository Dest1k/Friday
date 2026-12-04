# Сол — joint independent review deferred product gates R2 + addendum

**CONTROL:** `KIMI-SOL-PRODUCT-DEFERRED-GATES-DESIGN-REVIEW-20261204-C1`.
**Роль:** original Sol, independent non-author design reviewer. Ты не участвовал в Metadata/Recovery/addendum/authorship этой версии. Кими — lead/integrator. DeepSeek/Grok не использовать.

Это **design review only**, отдельное от твоего scenario R1 review `KIMI-SOL-PRODUCT-INTEGRATED-SCENARIO-REVIEW-20261204-C1`; scenario повторно не рецензируй, проверяй только стыки. Ничего не редактируй и не запускай product/VM/DEV/Gateway/manager/native/integrated/real capture/restore/install/migration. Accepted native/component tests не повторяй и 9 legacy fixtures не ищи.

## Exact subjects

1. `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-METADATA-G2-INTEGRATION-IMPLEMENTATION-DESIGN-R2.md`, SHA `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`; original-Astra author RESULT `/home/jericho/.cache/FRW-ASTRA-PRODUCT-METADATA-G2-DESIGN-R2-C1-1204.4j8Iqhha/RESULT.json`, SHA `717ac8dcefe819e9189391bc65d266bf5d42b191c491944160279042a715c051`.
2. `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-RECOVERY-G3-G4-IMPLEMENTATION-DESIGN-R2.md`, SHA `0dada9e4745e4ed39c9ffaf1e7fd4d512cda2d5a0029aa1b0c543077359fd55d`; author RESULT `PRODUCT-RECOVERY-G3-G4-IMPLEMENTATION-DESIGN-R2-AUTHOR-RESULT.json`, SHA `1c4c13d6300abee82467f74dd820eaf9f5e3e6a708efe479c112cfe41ca94f6d`.
3. **Controlling intersection:** `PRODUCT-DEFERRED-GATES-JOINT-ADDENDUM-R1.md`, SHA `35a390588aa77c713e49c724ce87694d6ed4efa2c0eb7609c1f4cf84f9cd6673`. Он разрешает parent_p0_full, pre-seal VerifiedCut ordering и migration rows; при перечисленных conflicts имеет приоритет над generic fragments двух R2.
4. `PRODUCT-SYNTHETIC-QUALIFICATION-POLICY-R1.md`, SHA `6a94e8dcd4a0fb7d741b7ae21807a0ca3e0ad84cf70f834197c243fe9591f30f`. Это draft policy без issued values; оцени только достаточность/границу будущего synthetic qualification.

Accepted controlling context: Integrated R3 SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`, Metadata architecture R2 `c7bfa169f2fe3fc14057448c22c977a3a52b1fe602be82dfd73b91690283f390`, Recovery architecture R2 `de332a6fcea100e84ca6a358648311fadcdfa67a952a21ec875e0dd4b92ba808`. Existing code/test accepted pins указаны в designs; source не изменён. Scenario R1 subject SHA `609eb15cb2049b22e81b89312bdd744fc75f5577eb564ef3fcbcd8497b0f529b`, primary typed-normal; DEV legacy credit отдельно не выдаётся.

## Обязательные вопросы

1. **Single wire:** observed v2 с ровно `source_observation_id`, `source_binding`, `semantic_projection`; `physical_store_id` в каждом logical raw member; final v3 `cohort_descriptor_sha256`; exact selected-member roster. Нет aliases/digest cycles/parallel semantic member.
2. **Full parent:** final v3 содержит `parent_p0_full` six-field P0Point и three-field parent_p0 projection; seal через raw final SHA закрывает full parent. VerifiedPoint/verify result возвращают point_kind+parent_p0_full. Это закрывает P0/P1 substitution.
3. **Pre-seal order:** copy → observe pre-second → second → validate_stopped_cut returns VerifiedCut → final legacy member validation → observed validation → seal using same cut → full verify. Нет pre-copy generation или seal/binding cycle; integrated held context без reacquire, standalone не смешивается.
4. **MIGRATE:** только manifest-bound declaration `rows[]`, unique per-store endpoints, pre/post SHA, known preconditions/runtime completion/no-replay. `evaluate_post_migrate_projection` использует row.post_projection_sha256, не несуществующее expected_projections. Pre-P0 projection проверяется до J1, actual P1 после STOP; restore equality не очищает mismatch. Нет migration runner или повторного START.
5. **Raw safety:** producer и readback используют один private fixed runner только на detached copies; originals никогда в SQLite argv, no-atime/no-follow и all timestamps/identity/bytes before/after, all raw/provenance/genesis joins before verifier SQLite, durable evidence before owned scratch cleanup, populated WAL без WAL-R2.
6. **Real-format synthetic contract:** ровно two named constants, no registry/caller SQL. Проверь four-DB roster и fixed real-shaped/ORACLE projections, raw-row/content protection, ACK/attempt/pending-resume/no-replay. Many-to-many: root GLOBAL SESSION+ROUTE+DELIVERY, alpha+beta PROFILE SESSION aggregation, proposed shared-state.db SHARED SESSION. Representative-only или неподтверждённый mapping обязан HOLD. Три named occurrence gaps и per-attempt history limits остаются scoped HOLD.
7. **Generation:** current observed bindings происходят из exact same-cut typed/legacy+qualified declarations и полного physical roster, не SQLite/schema/FTS/marker. Historical UNKNOWN допустим при known current+qualified edge. Legacy P0→typed P1 использует stable instance_id и разные operation IDs.
8. **Release/restore:** все OBSERVED current/previous/journal release trees полностью retrievable из archive при SOURCE offline; no old S dependency. Product typed release pin/genesis fresh previous=null; old G2 readers/history не переписываются.
9. **Installer/product commands:** add/install/update/return closed inputs/scoped protected grants/concrete provider reuse existing coordinator; нет second executor/service manager/universal adapter/signing framework. J0/J1, canonical typed receipt+physical J proof, one J/start.permit, latch before permit, current READY versus RESPONSE_UNKNOWN и no retry сохранены.
10. **Trust boundary:** grants — concrete implementation accepted detached admission, не самозаявленный JSON flag. Actual owner/admin issuer/custody ещё требует future CONTROL. Если design сам создаёт новую trust model/standing authority либо требует owner choice уже для bounded offline code, выдели конкретный P1 и минимальное решение, не считай fixture grants live authority.
11. **Qualification policy:** opaque test-only IDs и declarations появляются только после exact artifact/projection evidence, producer+independent PASS и owner CONTROL. Нет historical generation fabrication, DEV/current/standing trust credit или повторного attestation request.
12. **Implementation feasibility:** file ownership разделён; old G1/G2 APIs/vectors и accepted code сохранены; test matrix покрывает normal+legacy, producer-before-seal, full parent/cut/instance, real fixture, WRITE/MIGRATE, return/P1/no-replay/post-write ban и interruption faults. Нет новой qualification/fixture subsystem.
13. **Architectural Simplicity:** практически реализуемый путь не порождает новые вспомогательные подсистемы. Не предлагай альтернативный wire/observer/collector. При фундаментальном несоответствии зафиксируй STOP соответствующей ветки, не расширяй design.

Отдельный Source424 runtime completion source analysis ещё выполняется Астрой. Design PASS не объявляет migration qualified: exact completion/no-repeat evidence, qualified declarations, final code SHAs и independent code reviews остаются prerequisites до integrated CONTROL.

## Результат

Верни `REVIEW.json` с каждым subject SHA, проверенными первичными источниками, findings P0/P1/P2 и verdict:

- `PASS_OFFLINE_DEFERRED_GATES_DESIGN_NO_EXECUTION_AUTHORITY` — только если по exact designs+addendum можно начать ограниченную offline реализацию по отдельным implementation CONTROL без дальнейших архитектурных выборов;
- иначе concrete HOLD с минимальным исправлением и точной областью. Toy/old format scopes не отменять из-за product HOLD.

Укажи, что implementation/live/integrated/real capture/restore/install authority отсутствует, RELEASE FREEZE/HOLD/P0/P1/UNKNOWN/no-replay/post-write rollback ban сохранены, live_effects=0. Отправь результат штатным reply на CONTROL отдельным событием.
