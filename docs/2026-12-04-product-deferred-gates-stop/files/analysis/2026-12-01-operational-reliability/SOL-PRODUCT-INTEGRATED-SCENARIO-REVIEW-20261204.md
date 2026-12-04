# Сол — independent offline review product integrated/recovery scenario R1

**CONTROL:** `KIMI-SOL-PRODUCT-INTEGRATED-SCENARIO-REVIEW-20261204-C1`.
**Независимость:** ты не автор scenario R1 и не участвовал в выборе typed-normal primary case. Кими — автор/integrator. Это review только scenario, не предстоящий joint Metadata/Recovery implementation-design review и не execution review. DeepSeek/Grok не использовать.

**Exact subject:** `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-CORE315-SOURCE424-INTEGRATED-RECOVERY-SCENARIO-R1.md`, SHA-256 `609eb15cb2049b22e81b89312bdd744fc75f5577eb564ef3fcbcd8497b0f529b`.

**Контекст, не subject для повторной приёмки:**
- accepted `PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md`, SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`;
- original-Astra Metadata/integration R2, SHA `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`, только чтобы проверить согласованность scenario с будущими add/install/update/return/P1 interfaces;
- staging R3 SHA `e74db56fb7cea36feda854a585d00b4f3b29844c852c6faa02386ed4eb1ac81a` и runtime compatibility SHA `2aa2e0654df280816fff624009402387c41ff3a8a08ee73dcd93e9776fe2b113`. Accepted native/project/VM checks не повторять.

**Текущие решения Кими:** primary integrated case — typed normal Core315→Source424. Baseline создаётся отдельно допущенным product release-add+fresh release-install с настоящим typed receipt и последующим admitted data-only synthetic seed. Legacy wire/cross-kind P0/P1 обязательны offline, но normal integrated PASS не даёт DEV legacy-handoff credit. Старые OR7 fresh-inode/B8 causal/IC5 monitor требования не переносятся; ordinary current READY и RESPONSE_UNKNOWN разделены. Намеренный lost STOP не является success-path requirement.

**Проверь независимо по исходнику и первичным accepted inputs:**
1. Baseline fresh-install+data-only seed технически и доказательно возможен без fake legacy, post-terminal config/receipt rewrite или скрытого ручного builder; отдельный baseline admission достаточно отделён.
2. DAG J0→staged source→raw+semantic copy→second readback→P0→IC2→J1→commit→latch→permit→ordinary READY→new P1 lifecycle→P1→SOURCE offline→fresh-FS restore/readback не имеет циклов и не требует будущий target receipt для P0.
3. MIGRATE placement не выдаётся за migration success; actual post-P1 projection должен быть связан с qualified target expectations/runtime completion, UNKNOWN/no-replay/post-write rollback ban сохраняются.
4. CUSTODY после SOURCE offline содержит все selected/retained/journal-referenced release bytes и полный inventory; restore не зависит от старого S и не переписывает historical current/receipts/journals/CAS.
5. Primary normal и offline legacy claims разделены; оставшийся путь к реальному DEV legacy handoff не скрыт. Нет молчаливого ослабления P0/P1, live/native/integrated/data-custody/install admissions или RELEASE FREEZE.
6. Один scratch VHDX с SOURCE/CUSTODY/RESTORE FS, source offline без reset/delete, owned-only cleanup/export/Off практически применимы без нового framework/observer/service manager.
7. Resource proposal 4 vCPU/dynamic max4 GiB и 120-min integrated window после готового baseline разумны как будущие pins, но не исполняются; fresh host-RAM/practical benefit требуется. Baseline window отдельно.
8. Stop rules, evidence fields и independent execution-review критерии достаточны для последующего exact Baseline CONTROL и Integrated/Recovery/Data-Custody CONTROL. Execution-time boot/cut/P0/P1/CAS/health values не должны быть выдуманы заранее.
9. Девять legacy regressions остаются NOT_RUN по existing blocker, без нового поиска/substitute fixture.

Ничего не редактируй, не запускай product/VM/DEV/Gateway/manager/native/integrated/real capture/restore/install и не повторяй accepted tests. Верни `REVIEW.json` с verdict `PASS_OFFLINE_SCENARIO_DRAFT_NO_EXECUTION_AUTHORITY` только если после финальных code/declaration pins и reviews можно заполнить exact CONTROL без архитектурных изменений. Иначе конкретный HOLD с P0/P1/P2, точной фазой и минимальным исправлением. Укажи subject SHA, проверенные источники, findings, оставшиеся prerequisites и live_effects=0. Результат отправь штатным reply на CONTROL отдельным REVIEW/RESULT событием.
