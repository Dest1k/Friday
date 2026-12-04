# Original Sol — минимальный поддерживаемый путь одной clean-install поставки

CONTROL `KIMI-SOL-RELEASE-FRESH-INSTALL-PREREQUISITES-20261204-C1`, task `KIMI-OR8-SOL-ARCHITECTURE-20261202`, attempt 1, authority epoch 5.

Owner курс 04.12: работающий релиз с актуальным Source424 protected-A, плановый ориентир 20:00 МСК, но никакого обхода HOLD или ложного PASS. Нужен release-specific путь: новый native candidate, independently reviewed payload, одна Linux configuration в FRW-OR8-QUAL, clean install на synthetic/test-only данных, штатный START, реальная пользовательская функция и safe STOP. DEV/Core315/data не изменяются. Universal installer/OR/DR/evidence/RMQ/P1-entry/IC5/OR7/OR8 серии не возобновляются. R1/R2 нельзя использовать. DSH-first/hybrid/PoC отложены. Грок/DeepSeek запрещены.

Сейчас **architecture/read-only prerequisites only**. Не менять код/DEV/Hermes/DSH/data; не запускать tests/build/native/VM/Gateway/manager/SQLite/model/network к продукту. Кими организует independent review; live VM/install/START/STOP требуют отдельного exact owner admission позднее.

## Известные факты и входы

- Checkout `/home/jericho/jericho/Friday_rework`, `AGENTS.md`, `docs/WORKING-RULES.md`.
- Current product code `scripts/friday_install.py`, `friday_release.py`, `friday_lifecycle.py`, `friday_recovery*.py`, `product_metadata.py`, existing tests и `deploy/systemd/user/friday-gateway.service.template`.
- Agent-41 read-only установил: internal `FRESH_INSTALL` не требует P0/P1/migration/RMQ, но public `release-add/install` безусловно `OFFLINE_ADMISSION_UNBOUND`, а execute принимает только FixtureEvidence. Нельзя выдать test fixture за product admission.
- Source424 static roster `analysis/2026-12-01-operational-reliability/product-candidate/build-inputs/SOURCE424-STATIC-BUILD-INPUT-ROSTER-R1.json`, SHA `5986138070ba3f28b7b3ea60f78df3298f142a3dd8ae20081d14dd8505496e4a`.
- Accepted existing installer/lifecycle/recovery components ограничены их offline/file-only областью; это не operational PASS. Не переписывать без конкретной несовместимости.
- VM existing FRW-OR8-QUAL, static runtime report `analysis/2026-12-01-operational-reliability/OR8-FRW-OR8-QUAL-RUNTIME-COMPATIBILITY-2026-12-03.md`, SHA `2aa2e0654df280816fff624009402387c41ff3a8a08ee73dcd93e9776fe2b113`. VM по последнему accepted state Off/unchanged; не опрашивать сейчас.
- Locked CPython 3.14.7+20260901/SQLite 3.53.1 и 66+4 closure; current DSH worker и A0 не должны запускаться для первого clean case.
- Native candidate проектируется отдельно Астрой; его exact bytes пока отсутствуют. Не выдумывать subject SHA или PASS.
- Product local document/file function может быть будущей проверкой через штатную product entry, не direct library call/test double. Полная Telegram F-02 и production credentials не нужны для clean synthetic case.

## Спроектировать один минимальный путь

1. **Payload/build:** один exact independently reviewed product payload с Source424 project/private variants, новым native candidate, locked runtime/dependencies, actual build→payload record, per-path/mode/SHA roster, release/install descriptor и non-circular producer+independent reviewer attestations. Использовать существующие modules/форматы где возможно, без нового builder/service или generic v2 migration architecture.
2. **Install:** выбрать минимальный законный путь через существующий product dispatcher/closed-tree placement или другую штатную существующую seam. Не использовать FixtureEvidence как authority, не обходить current HOLD сырым tar ради обхода, не создавать universal installer. Если требуется узкая public product operation — назвать exact files/interface и prerequisites, не реализовывать до PASS.
3. **Runtime config:** fresh synthetic home/workspace, empty known stores, explicit local model route либо отдельно допущенный deterministic fixture без модели, если это не заменяет product user-function claim; никаких production credentials, Telegram, workers, uncontrolled egress или DEV paths. Сохранять разделение code/data.
4. **Unit/lifecycle:** один exact user-systemd unit, owner/UID/manager, Type=notify, no unintended activators, controlled START/health, one user function, clean STOP с actual accepted-work/writer/children/DB/log/terminal evidence, UNKNOWN/no-replay и cleanup/Off. Не создавать service manager или observers. Применимые causal HOLD не переименовывать.
5. **Execution CONTROL:** после exact native/code/payload reviews подготовить один package с раздельными решениями владельца: VM start/read-only preflight, install, START, functional call, STOP/cleanup/Off. Указать absolute window/cutoffs, expected effects/oracles, resource cap до 4 GiB/4–8 vCPU по необходимости, no external effects и правила HOLD/UNKNOWN. Не выполнять и не выдавать grants до exact SHA/owner approval.
6. **Backlog:** явно отделить некритичные/отложенные items, не удалять актуальную функциональность ради PASS. Не требовать universal DR или V3 перед этим конкретным случаем.

Если installer gap сам по себе требует новой большой подсистемы, дать точный STOP, но не останавливать остальные независимые prerequisites автоматически.

## Результат

В собственном новом cache root: `FRESH-INSTALL-PREREQUISITES.md` + `RESULT.json` с exact selected approach, required source/config/unit/payload inputs, interface changes, independent review gates, future owner decisions по отдельным фазам, unresolved native dependency, ready_control_possible boolean и no changes/tests/live effects. Вернуть штатным RESULT с paths/SHA. Original Astra или назначенный non-author reviewer проверит exact результат. Не начинать implementation/live.
