# Астра — Metadata G2 и product integration implementation design

**CONTROL:** `KIMI-ASTRA-PRODUCT-METADATA-G2-DESIGN-20261204-C1`.
**Роль:** original Astra, автор design only. Кими — lead/integrator; original Sol позже независимо примет design. DeepSeek/Grok не использовать.

## Результат

Подготовить только:
- `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-METADATA-G2-INTEGRATION-IMPLEMENTATION-DESIGN-R1.md`;
- авторский RESULT с exact SHA, прочитанными зависимостями и списком последующих focused tests.

**Не менять product source/tests и accepted architecture/evidence. Не запускать product/VM/DEV/Gateway/manager/native/integrated/real backup/restore/install. Не повторять поиск девяти legacy fixtures или отсутствующего historical attestation.**

## Обязательные входы

1. `AGENTS.md`, `docs/WORKING-RULES.md`.
2. Accepted integrated `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md`, SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`; особенно §3–9.
3. `PRODUCT-METADATA-ARCHITECTURE-R2.md`, SHA `c7bfa169f2fe3fc14057448c22c977a3a52b1fe602be82dfd73b91690283f390`, §3–11; отдельный G2 design+acceptance обязателен.
4. Текущие accepted G1 `scripts/product_metadata.py` SHA `74727228c5bb5906e51e706038f7ab7c5dcad6b82fde0c83a6eed739c542fde8`, `tests/test_product_metadata.py` SHA `9e0e7cd479311455ae6978701dad6b942fab0f40b80b9df7dcd574805fdbbabd`.
5. Existing installer/lifecycle/recovery interfaces и focused tests: `scripts/friday_release.py` SHA `3ad1e886fd543e706644a560f6adc77bf3dff4b8535049e2c0fd0f15035081bb`, `scripts/friday_install.py` SHA `9c107e808973d1466070b3fb4f278dc2df1a3f9a8bec2d20b660e5eb13cf0b43`, `scripts/friday_lifecycle.py` SHA `da6e8298e2a2daabe1d4352ca459be5026ab5b0e174a5acbe1f18fd2d951fc41`, `scripts/friday_recovery.py` SHA `c35cb9678f575983633f9421d8ab0fd6bd3c562ea73dde606b832d1e302f3cdb`; читать адресно по функциям/вызывающим сторонам.

## Design должен точно определить

- Tagged `TYPED_INSTALL | LEGACY_SOURCE_BINDING` normal/legacy wire с closed schemas, exact member/SHA/cut/source_observation joins, отсутствие digest cycles и pure normalized conversion для upgrade evaluation. Не создавать fake COMMITTED receipt; historical UNKNOWN сохраняется.
- Минимально необходимые raw validators: producer/reviewer attestation, runtime install receipt, restore provenance и observed-format; strict closed JSON, byte/digest/identity/independence checks, no raw user data. Не расширять состав сверх integrated необходимости.
- `evaluate_upgrade` с exact tuple из R3 §4: source/target release+manifest+declaration, cut/op, полный P0 point (payload/final/archive/seal/cut), current observed generation bindings и explicit qualified directional edge. ALLOW только при всех gates; unknown/mismatch/incomplete P0 => HOLD до placement. Fresh EMPTY отдельно, без P0.
- Как existing installer coordinator вызывает metadata/recovery/lifecycle без второго CLI и без циклических prerequisites: J0 до permit/STOP/custody, stopped observation → P0 seal → IC2 ALLOW → J1 → H/stage/retire, target receipt/seal только после placement; integrated held-lock context без release/reacquire; standalone acquisition не смешивать.
- Как recovery backup создаёт/проверяет observed-format как byproduct и как metadata вызывается из recovery/installer, не добавляя collector/exporter/daemon/service manager/fixture framework.
- Exact function signatures, return/refusal objects и ownership изменений в существующих files/tests. Предпочесть минимальные deltas; accepted components не перерабатывать без конкретной несовместимости.
- Focused synthetic tests из R3 §3 и fail-closed P0/P1/UNKNOWN/no-replay cases, а также совместная offline команда на итоговый состав. Девять legacy NOT_RUN остаются внешним blocker.
- Явно перечислить любые интерфейсы Recovery G3/G4, которые Metadata design ожидает отдельного recovery design; не дублировать его реализацию.

Если accepted contracts противоречат друг другу или требуют нового механизма, остановить соответствующий пункт с конкретным P0/P1/P2 и минимальной альтернативой, не разрешать противоречие молча. Вернуть RESULT штатным reply на CONTROL. Реализация начнётся только после independent design PASS и нового CONTROL Кими.
