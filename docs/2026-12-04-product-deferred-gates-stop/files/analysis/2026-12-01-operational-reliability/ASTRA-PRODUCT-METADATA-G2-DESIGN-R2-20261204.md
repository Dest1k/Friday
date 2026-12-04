# Астра — Metadata G2/integration design R2, закрытие lead findings

**CONTROL:** `KIMI-ASTRA-PRODUCT-METADATA-G2-DESIGN-R2-20261204-C1`.
**Роль:** original Astra, автор R1/R2. Кими — lead/integrator. Original Sol ещё не рецензировал R1; после R2 будет joint independent design review с Recovery G3/G4. DeepSeek/Grok не использовать.

Исходный R1: `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-METADATA-G2-INTEGRATION-IMPLEMENTATION-DESIGN-R1.md`, SHA `4385dd9e34254d649ff9f381cc62f184cc070d72fa85c265cfa779284c5f75ee`; author RESULT SHA `26d61904048845e3ea5db06d04f98a3a73602809ac5196657a897591cbcacef7`. R1 и его bytes сохранить.

Подготовить только `PRODUCT-METADATA-G2-INTEGRATION-IMPLEMENTATION-DESIGN-R2.md` и новый author RESULT. Не менять product source/tests/accepted architecture/evidence; никаких live/VM/DEV/Gateway/manager/native/integrated/real backup/restore/install операций, повторного поиска 9 fixtures или historical attestation.

## Lead findings, которые R2 должен закрыть точными решениями

1. **Не оставлять P1-A–P1-E открытыми в реализационном design.** Выбрать и закрепить минимальные closed contracts либо конкретный STOP с доказанной невозможностью. Предложенные observed-format v2 и bundle/seal v3 можно принять, если полный member/crosswalk closure согласован с Recovery. Старые G1/G2 readers и bytes не меняются задним числом.
2. **Qualification lineage.** Historical Core315 artifact/receipt не переписывать. Новая qualified legacy declaration/family отдельна, source_manifest остаётся historical/reference exact artifact, family SHA идёт в evidence. Target product artifact содержит exact accepted producer/reviewer/declaration/provenance members. Без нового signing framework.
3. **Canonical typed receipt.** Выбрать одну canonical receipt и exact physical join. Предпочтительный минимум: R2 `friday.product.runtime-install-receipt.v1` в `J/operations/<op>/receipt.json`, а physical op/attempt/instance/active+retained/pre-seal/terminal proof остаётся в том же J seal+terminal readback, без дублирования полей или второй canonical receipt. Если это невозможно, предложить один combined successor и точный parser/history compatibility. Не принимать offline fixture receipt как typed current.
4. **Permit.** Выбрать один basename/location. Интегратор предлагает existing coordinator `J/start.permit`; Lifecycle helper вызывается с `name='start.permit'`, unit `AssertPathExists` ссылается на тот же absolute path. Не менять accepted template ради косметики.
5. **Устранить pre-copy generation cycle.** Existing `_expected_source` сейчас требует одно `current_generation` до copy. R2 обязан разделить:
   - pre-copy staged source identity/attribution/roster/locks/CAS без будущих semantic facts;
   - protected raw+semantic copy и per-store observed generation bindings;
   - second same-cut readback/final legacy binding;
   - enriched `NormalizedUpgradeSource` и IC2 только после sealed verified P0.
   Coordinator не строит directional edge из одного generation label. Metadata возвращает exact per-store selected edges и полный P0 join. Сохранить J0→copy→P0→IC2→J1 без back edge.
6. **MIGRATE является обязательной целью.** Безусловный HOLD на MIGRATE/REQUIRES_MIGRATION блокирует реальный Core315→Source424. R2 должен допустить только exact qualified directional MIGRATE edge с release-owned migration declaration, однозначными per-store endpoints, известными preconditions и ожидаемыми fixed semantic projections. Это **не** новый migration runner/DSL: миграцию выполняет штатный Source424 runtime на отдельно допущенном START. J1 разрешает лишь file placement; permit/START/return отдельны. До START durable `target_write_possible`; после возможной записи обязателен P1 и G3/G4 semantic/effect readback. Missing/ambiguous declaration/projection => HOLD; post-write Core315 code-only rollback запрещён. WRITE/COMPATIBLE остаётся отдельной веткой.
7. **Product commands должны быть реально соединены, не только pure validators.** Дать exact closed input/result/admission contracts для existing dispatcher `release-add`, `release-install`, `release-update`, сохранив verify/status compatibility. Сейчас add/install/update безусловно HOLD; это должно быть исправлено в будущей offline реализации с fail-closed admissions. Описать один concrete product evidence provider в текущем coordinator, не universal adapter: pre_quiesce/source/copy/seal/custody/admit вызывают реальные accepted Metadata/Recovery/Lifecycle компоненты; mock provider остаётся test-only.
8. **Return/migration boundary.** Если для практического admin path нужен `release-return` в том же dispatcher, обосновать и определить минимальный exact contract: post-commit target receipt/seal/readback → durable latch → permit → не более одного stock START или adopt already activated → current READY; RESPONSE_UNKNOWN сохраняется и retry запрещён. Не создавать второй service manager или observer. Если return остаётся вне этого этапа, указать конкретный способ выполнить будущий integrated CONTROL без ручного Python/LLM и без разрыва held operation.
9. **Lifecycle manager contact.** Pure accepted normalization/permit code не переписывать. Для concrete provider разрешены только минимальные stock `systemctl --user`/existing `hermes gateway status` вызовы с bounded execution и injected test doubles в offline tests; никаких live вызовов в этом этапе. Current READY отдельно от request UNKNOWN; старые B8/IC5 causal job↔first-invocation requirements не возвращать.
10. **Ownership без конфликтов.** Metadata author владеет `product_metadata.py/test_product_metadata.py`; Installer author — `friday_release.py/test_friday_release.py`, narrow dispatcher/lifecycle changes только при необходимости. Recovery author отдельно владеет `friday_recovery.py/friday_recovery_format.py` и их tests. R2 задаёт Recovery public API/wire inputs, но не распределяет его код Астре. Не делать параллельных правок одних recovery files разными авторами.

## Результат R2

- Exact closed schemas/function signatures и state/evidence joins, а не перечень открытых вопросов.
- Минимальная последовательность реализации и focused offline test matrix, включая release-add/install/update/return, normal+legacy, historical UNKNOWN with current known generations, MIGRATE positive/negative, staged/enriched split, no P0/J1 cycles, P0/P1/no-replay/post-write ban.
- Explicit non-goals и admission limits. Никаких новых CLI installers, backup frameworks, service managers, collectors, migration DSL или fixture frameworks.
- Общая focused pytest команда на итоговый exact состав. Девять legacy cases NOT_RUN по прежнему blocker.

Вернуть RESULT штатным reply на CONTROL с exact R2 SHA и прочитанными зависимостями. Если какое-то требование невозможно без новой подсистемы или изменения trust model, остановить только его с конкретным P0/P1 и минимальным решением владельца; не разрешать молча. Реализация только после original-Sol joint design PASS и нового CONTROL Кими.
