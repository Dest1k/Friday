# FRIDAY — Evidence/Recovery Architectural Reassessment

**Дата:** 2026-12-04  
**Итог:** `STOP_NO_INDEPENDENTLY_ACCEPTED_MINIMAL_ARCHITECTURE`  
**Execution:** architecture-only; реализация, C5/R2, live/VM/native/integrated/RMQ/restore/install не начинались.

## 1. Решение

За отведённый пересмотр не получено одно минимальное решение, принятое независимым ревьюером. По директиве владельца работа остановлена, а не переведена в очередной correction cycle.

- Lead proposal SHA-256: `6456adbda8deb51638dd41ff4314ffe66c27b32278d53e21580a487d119899d0`.
- Астра: `PASS_FOR_OWNER_REVIEW`, но только с сохранением конкретных первичных same-cut фактов и с `F2 HOLD as written`; assessment SHA `3c3c9bb1060932932bf319f68866e2c53a778b415bfb35b8f410b774977ea3da`.
- Независимый Сол: `STOP_NO_MINIMAL_SOLUTION`; review SHA `fa1f7c5a1d22f3f35db3ab35c8714b588c933947eaf2862d17c41aa6cb29ac43`.
- Машиночитаемое решение: `PRODUCT-EVIDENCE-RECOVERY-REASSESSMENT-DECISION.json`.

Сол проверил exact proposal за 181 секунду, Астра — за 154 секунды. Оба результата получены к 05:50:10 МСК, в пределах выделенных 30 минут. Их оценки сохранены раздельно; внутреннее ревью не подменяет независимый STOP.

## 2. Почему четыре accepted-компонента породили столько форматов

Каждый компонент создал локально полезное представление. На интеграции эти представления стали независимо authoritative:

1. Installer J и его current/previous/journal-referenced проекции уже описывали release occurrences; Recovery добавил отдельный `unresolved_journal_refs[]` и затем partition digest.
2. Stopped-cut facts, observed store bindings, generation evidence, qualification-family refs и verification receipt стали разными сериализациями одного cut/attribution.
3. Baseline/install/seed journal уже содержал исходные события; для synthetic never-exposed ветки был спроектирован второй язык interval proof.
4. Для согласования каждой пары представлений требовались новые schema labels, SHA wrappers, roster digests, ordering и detached joins.

Это видно и в принятом коде: `scripts/friday_recovery_format.py:587-639` раздельно хранит `release_selection`, `logical_data` и `historical_live`, тогда как stopped design расширял их дополнительными crosswalk. Проблема — не нехватка ещё одного точного wrapper, а попытка доказывать согласованность производных копий вместо однократной проверки первичного факта.

## 3. Обязательное разделение evidence

| Класс | Минимальный состав |
|---|---|
| **Обязательные свойства** | Exact release/data/physical/restored identities; P0 до exposure/write; отдельный P1; no P0-over-P1; запрет post-Source424-write code-only rollback; сохранение UNKNOWN/no-replay; source-offline проверка; immutable history; fresh local genesis; отдельные live/install допуски. |
| **Первичные доказательства** | Original J и receipts/seals; original staged/second same-cut observations под held fence; raw full inventory; original release declarations и producer/independent-reviewer acceptance; один sealed recovery point; restore provenance; факт свежей проверки. |
| **Производные представления** | OBSERVED/UNKNOWN counts, current/previous groups, semantic projections, operator summaries и comparison tables. Они вычисляются и не получают самостоятельного trust. |
| **Требования выбранной реализации** | Parallel unresolved roster, partition digest, два cut_facts/evidence wrappers, schema copies archived bytes, receipt с повторной generation attestation, NeverExposedSourceProof и interval records. Они не являются самостоятельными эксплуатационными свойствами. |

## 4. Три blocker family

### `joint.F1` — упрощение подтверждено, но не реализовано

Оба исполнителя согласны: нужен полный original ordered J prefix до admitted cut и один roster occurrences. Identity выводится из original event schema и fixed path/index, а не назначается произвольной строкой. OBSERVED/UNKNOWN — resolution той же записи. Второй unresolved partition и `journal_partition_sha256` удаляются.

Verifier должен сам enumerировать slots из архивированных original J bytes. Seal поверх producer list не доказывает полноту; UNKNOWN reason/evidence должны относиться к тому же occurrence. Это полезный принцип для будущего отдельного решения, не implementation PASS.

### `joint.F5 / internal.P1-04` — остающийся P1

Не хватает не формата, а **первичного факта**: положительной same-cut привязки каждого физического хранилища к наблюдаемому current generation под точными instance/op/attempt/source observation/cut и непрерывно удерживаемым writer fence.

Release declaration устанавливает заявленную совместимость, install receipt — состав кода. Ни то ни другое само по себе не доказывает происхождение или преобразование фактических данных в конкретных DB. Нужны original staged/post-second observations, полный raw presence/absence inventory, typed terminal или admitted legacy handoff, ретривабельные release/qualification bytes и trusted issuer/reviewer provenance.

Для legacy новая qualification **не снимает historical UNKNOWN**. Отсутствующий historical release manifest/handoff нельзя восстановить из новой family. Minimal verification receipt может фиксировать только проверку exact selected point; он не создаёт generation evidence или admission. Именно здесь независимый Сол оставил STOP.

### `scenario.F2` — архитектурное упрощение есть, operational HOLD остаётся

Удаление `NeverExposedSourceProof` и двух interval records поддержано. Для worked source достаточно ordinary clean STOP и writer fence. Но действующий Baseline CONTROL прямо запрещает Core315 START (`PRODUCT-CORE315-SOURCE424-INTEGRATED-RECOVERY-SCENARIO-R1.md`, SHA `609eb15c…29f57`, §2.2–2.3). Fresh install + seed без запуска нельзя назвать `PROCESS_CLEAN_STOP`.

Минимальный будущий вариант требует отдельного owner admission на exact synthetic Core315 START→ordinary clean STOP, положительное shutdown/writer evidence и сохранение всех synthetic obligations/ACK/pending-resume/UNKNOWN. Либо нужен уже существующий matching admitted stopped-source fact. Сейчас ни START, ни STOP не разрешены и не выполнялись. Это architecture PASS Сола, но operational HOLD.

## 5. Сложность и критический путь

Подтверждённые удаления уменьшили бы число durable views: один occurrence roster вместо двух partitions; один recovery point без duplicate cut/evidence wrappers; один clean-STOP путь вместо interval-proof ветки. Новых service/registry/collector/observer/framework не предлагали ни Астра, ни Сол.

Но оценивать трудоёмкость реализации и объявлять critical path до эксплуатационной приёмки сейчас нельзя: F5 не имеет независимо принятого evidence contract, а F2 требует нового отдельного operational scope. **Активного пути к implementation/integrated CONTROL нет.** Никакие implementation drafts не активированы.

Любое будущее продолжение возможно только по новому решению владельца и должно начинаться с реальных primary facts. Добавление ещё одного crosswalk, wrapper или verification layer должно отклоняться, а не становиться C5.

## 6. Неизменное состояние

- Четыре ранее принятых offline-компонента, их исходники, OR7, исторические receipts/journals/CAS и verdicts не изменены.
- Product code changes=0; tests=0. Прежние 480/480 относятся только к историческому bundle `f9f235a50cf7ff22747f5204088430db0a631378`; девять legacy regressions остаются NOT_RUN.
- Live/VM/DEV/Gateway/manager/native/integrated/RMQ/real capture/restore/install effects=0. Source424 не установлена; FRW-OR8-QUAL Off/unchanged.
- P0/P1, UNKNOWN/no-replay, rollback ban, все HOLD/допуски и RELEASE FREEZE сохраняются. DeepSeek/Grok не привлекались.

## 7. Пакет

Dated GitHub bundle содержит этот отчёт, decision JSON, exact proposal, оба team results, native CONTROL/RESULT/receipts, первичные architecture/scenario inputs, C4/stop evidence и snapshots релевантного accepted code. `PAYLOAD-MANIFEST.json` и `SHA256SUMS` закрывают included files; archive verification выполняется после упаковки. Реальные пользовательские данные и credentials не включены.
