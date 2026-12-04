# Kimi — первоначальная независимая позиция HERMES / DSH / HYBRID

**Статус:** исходная позиция до взаимной критики Астры и Сола. Не implementation/migration authority.

## Вывод

**`NEEDS_POC; предварительное направление — DSH FIRST, но не окончательная смена фундамента`.**

HERMES FIRST имеет меньшую номинальную стоимость повторного использования кода, но сейчас упирается в независимо подтверждённый native blocker без bounded subject. DSH FIRST выглядит перспективнее из-за explicit ownership, event-sourced sessions, plugins и поддерживаемых SDK, но пока не доказано, что он дешевле по оставшейся работе: его SDK не отменяет произвольную runtime работу, persistence имеет явные ограничения, а Friday должна переносить каналы, память, ACL и delivery.

HYBRID не имеет доказанного экономического преимущества. Сохранение двух agent runtimes без одной чётко разграниченной ответственности удваивает lifecycle и qualification.

## Фактическая база

- Friday README закрепляет Hermes как владельца conversations/sessions/memory/tools/Telegram/dashboard, а DSH — coding worker: `README.md:46-57`.
- Integration boundary требует original task identity, budget, durable associations, UNKNOWN/no-replay и delivery, отделённую от повторного выполнения: `docs/integration-boundary.md:1-15`.
- Exact Source424 static AST inspection Кими: 70 Python files / 68 684 lines; 43 files напрямую импортируют 63 native modules; 424 patch files затрагивают 498 native target paths. Метод и ограничения: `analysis/2026-12-04-dsh-strategic-review/KIMI-HERMES-COUPLING-STATIC.json`. Это не процент reuse и не оценка по sunk cost.
- Source424 native STOP blocker подтверждён независимо Астрой и Солом; bounded new subject отсутствует: `docs/2026-12-04-isolated-clean-install-stop/REPORT.md`.
- Official DSH: commit `841f76d3c51966375ebed9b25512ebce4ac02079`, tree `f8773521e7b44d33968e3f3e4d53ee09e12b7417`, tag `dsh-v0.2.3-alpha.3`; developer preview, breaking changes и отсутствие security audit прямо объявлены: [README](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/README.md#L11-L15), [SAFETY](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/SAFETY.md#L5-L23).
- Current Friday DSH source остаётся `5badb150…` / 0.2.1-alpha.1. Official 0.2.3-alpha.3 требует Node `^24.22.3 || >=26.13.1`, а существующий проверенный worker pin использует Node 22.23.2. Поэтому current official требует нового runtime qualification, не drop-in update: [package.json](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/package.json#L1-L10).

## Что DSH действительно даёт

1. **Составляемый harness.** Cordis plugins владеют model adapter, tools, session log и agent loop; registrations unwind при unload. Это снижает необходимость core fork: [architecture](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/docs/architecture.md).
2. **Durable event model.** Session log является primary source; очередь имеет durable normalized mutations, а tool failure различает `TOOL_OUTCOME_UNKNOWN` и `TOOL_NOT_STARTED`, не разрешая автоматический retry uncertain operations: `packages/core/agent-loop/README.md:108-142`.
3. **Явный owner teardown.** Agent dispose отменяет работу, ждёт quiescence, затем unwinds scope и закрывает write handle. Source: `packages/core/agent-loop/src/index.ts:490-544`.
4. **Crash-safe storage primitives.** JSONL имеет per-batch fsync, torn-tail truncation и write ownership; `flush` — единственный explicit durability barrier: [persistence](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/docs/subsystems/persistence.md#L65-L114).
5. **Local inference.** `llm-pi-ai` поддерживает hand-declared OpenAI-compatible/self-hosted gateways, explicit `baseURL`, model/capacity/compat settings без нового adapter кода: [llm-pi-ai](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/llm/llm-pi-ai/README.md#L10-L77). Реальная совместимость с нашим served protocol остаётся непроверенной.
6. **Рабочие surfaces.** Web, headless NDJSON, TypeScript/Python SDK, PTC, subagents, jobs/schedule, file/web tools и Office skills существуют штатно. Это уменьшает объём infrastructure, не доказывает Friday feature parity.

## Что DSH не решает сам

1. **Durability по умолчанию не synchronous.** Session append возвращается после in-memory/logical acceptance; только flush обещает crash survival. Official known limitation: root shutdown с active Agent может оставить final `turn/end` только в памяти; agent teardown completion не гарантирует его сохранение: `packages/core/agent-loop/README.md:234-246`. Headless runner отдельно flush перед чтением, но final background-job settlement может отсутствовать: `packages/bundle/headless/README.md:124-136,176-190`.
2. **Cancel кооперативен и не является universal stop.** Agent cancel управляет loop/inbox, а не всеми OS descendants. SDK timeout прекращает только local wait. В current TypeScript SDK прямо зафиксировано `No runtime cancellation request`: остановка требует closing harness; нет exclusive response для конкретного prompt: `packages/sdk/client/README.md:84-103,152,192-194`. Python SDK имеет тот же timeout boundary: `python/sdk/README.md:46-55,78`.
3. **Accepted-work attribution остаётся у Friday.** `run()` покрывает durable inbox receipt→whole-agent idle и может включать steering/другие queued inputs; это не causal one-request/one-response guarantee.
4. **Нет Friday multiuser authorization.** Agent scope/profile/Session permission — не готовая Friday ACL, user↔Telegram↔task↔document ownership mapping.
5. **Нет подтверждённой замены Hermes memory.** Session query не равен долговременной semantic memory. Official MCP memory guide оставляет model/embedding/persistence/provider lifecycle внешнему provider: [mcp-memory](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/docs/user/guide/mcp-memory.md).
6. **Нет stock Telegram/TrueConf в checked connectors.** DSH Web/API не создаёт Friday channel parity.
7. **Нет safe egress по одному switch.** OTel отключается через `DSH_TELEMETRY_DISABLED`/`DSH_TELEMETRY_MODE=DISABLED`; DeepSeek session-log contributor имеет собственный `enabled: false`, default true и at-least-once duplicates после crash. Независимые channels: [base](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/bundle/base/README.md), [session-log-deepseek](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/session/session-log-deepseek/README.md#L27-L76). Web fetch допускает loopback/private hosts; Friday должна задавать policy и изоляцию.

## Функциональная матрица

Обозначения: `STOCK` — штатно у выбранного foundation; `REUSE` — существующая Friday реализация может быть использована с сохранением основной логики; `ADAPTER` — ограниченный переходный слой; `SUBSTANTIAL` — значительная разработка; `UNCONFIRMED` — отсутствует или не доказано.

| Свойство | A — Hermes | B — DSH | C — Hybrid |
|---|---|---|---|
| Agent loop, local/external LLM | STOCK+Friday changes; native repair обязателен | STOCK loop/provider adapters; Friday route/ACL adapter | Два loop, лишнего coordination нет |
| Context/compaction/session recovery | Существующие Hermes DB+history; compaction работает в своей области | STOCK durable event log/compaction/resume; Hermes history migration не automatic | Две session models требуют синхронизации или read-only split |
| Long-term memory/embeddings/retrieval | STOCK Hermes + Friday profile context | `SUBSTANTIAL`/external MCP; нет эквивалентного подтверждённого semantic memory | Можно оставить Hermes memory, но это сохраняет второй runtime |
| Telegram | Существующий Hermes channel+Friday delivery | `SUBSTANTIAL`: checked official connectors не содержат Telegram | `REUSE` Hermes channel, но dual lifecycle |
| TrueConf future | Требует отдельного adapter в обоих случаях | Требует отдельного adapter; stock не найден | Не даёт преимущества сам по себе |
| Web/API/admin | Hermes dashboard+Friday admin существуют | STOCK rich Web/API; Friday admin/ACL mapping требует ADAPTER/SUBSTANTIAL | Две admin surfaces без доказанной выгоды |
| Multiuser/isolation/rights | Friday UserScope/ACL/associations реализованы | Per-agent scope есть; Friday user/rights mapping `SUBSTANTIAL` | Friday ACL можно сохранить, но нужно связать оба runtime |
| Tools/documents/artifacts/files | Большой существующий native/document/delivery состав | STOCK generic files/Office skills; Source424 behavior/delivery требует `REUSE` algorithms + `SUBSTANTIAL` integration | Существующие tools доступны через Hermes, но двойной execution path |
| Subagents/PTC/DSH+A0 workers | Friday DSH/A0 worker adapters существуют, full product acceptance не доказан | STOCK subagents/PTC/jobs; A0 остаётся отдельным worker | DSH workers могут работать под DSH, Hermes сохраняет main loop |
| Background/long jobs | Hermes cron/Friday jobs, требуется lifecycle qualification | STOCK jobs/schedule; actual settlement/restore требует доказательств | Два scheduler/ownership слоя |
| Cancel/interrupt/resume | Friday outer cancellation/native stop частично реализованы; current STOP blocker | Cooperative cancel, resume и UNKNOWN results полезны; arbitrary runtime cancellation требует adapter | Не отменяет необходимость единой stop semantics |
| Lifecycle | Current exact native STOP непригоден; bounded subject отсутствует | Более явный ownership, но final turn/jobs/children/forced stop не гарантированы | Наибольший объём lifecycle proof |
| Accepted work/UNKNOWN/no-replay | Friday ingress/delivery владеет этим, текущая evidence сложность высока | DSH UNKNOWN tool results помогают; ingress/delivery/no-replay остаются Friday | Нельзя считать обе независимые системы одной записью |
| Install/update/maintenance | 498 declared native patch targets; высокая upstream/rebase стоимость | Plugin architecture уменьшает fork, но APIs pre-stable и Node/runtime меняются | Два upstream и release composition |
| Controlled isolation/egress | Friday sandbox/AppArmor/cgroups уже разработаны; требуют актуальной приёмки | Sandbox/permissions есть, но не sole security control; два telemetry/upload channel и private Web fetch требуют явной политики | Объединяет attack surface обоих |
| Existing local inference | Current Hermes clients/маршруты известны | Stock OpenAI-compatible gateways подходят по контракту; real compatibility/performance не проверены | Дополнительный model-routing риск без необходимости |
| Runtime performance/tokens | Есть прежние cache/compaction optimizations; текущий exact candidate не измерен | DSH adapter serialization/compaction определяет cache; нет сравнительных измерений | Нет основания ожидать выигрыш |

## Карта переиспользования Friday

Предположение B: Friday остаётся самостоятельным **Python product host**, использующим official DSH Python SDK/headless runtime и ограниченные out-of-tree plugins. Переписывать весь Friday в TypeScript не предлагается. Именно этот вариант может сохранить больше кода без deep DSH fork.

| Класс | Состав и граница |
|---|---|
| **Непосредственно/почти напрямую reusable** | Независимые алгоритмы document/package validation, ZIP/JSON/text/file transformations, semantic oracles, path/credential reference validation, immutable receipts, test fixtures, user/task association algorithms и delivery staging. Нужен Python host; TypeScript rewrite этих преимуществ не даёт. |
| **Portable с ограниченными изменениями** | UserScope/ACL decisions, principal/session/task mapping, worker input/output schema, artifact delivery queue, local inference profile config, systemd resource policy, DSH outer-process/sandbox adapter. Они зависят от Hermes types/callers и требуют product-owned interfaces, но не обязаны менять предметную логику. |
| **Substantial rewrite/replacement** | Hermes Gateway lifecycle, session DB/WAL/FTS integration, native plugin registration, Telegram Base adapter и callbacks, Hermes memory/compaction wiring, Dashboard auth integration, source build/update/patch pipeline, native `hermes_cli`/`gateway` callers. AST показывает 43 файла с 63 direct native modules; динамические и behavior dependencies шире. |
| **Неактуально при DSH** | Hermes-specific source patches, PM/config/updater internals, Hermes session/log compatibility code. Но они не становятся бесплатными: эквивалентные product обязанности должны быть закрыты DSH или Friday. |

## Оставшаяся экономика — диапазоны, не обязательства

Численные оценки ниже — грубые person-week диапазоны по work packages, не measured velocity. Уверенность низкая из-за отсутствия одинакового PoC и известного native bounded fix. Waiting for upstream/owner/live windows исключён. Календарь зависит от реально независимых параллельных lanes, а не количества agents.

| Вариант | Первая практически полезная Friday | Source424/V3 parity | Модельные лимиты разработки/квалификации | Maintenance |
|---|---|---|---|---|
| **A** | **Не bounded сейчас**: нет native subject. Если такой subject появится, ориентир 2–6 person-weeks на payload+isolated acceptance; не является обещанием | Ориентир 10–30 person-weeks после native unblocking; существующий code сохраняется, но full acceptance и V3 остаются большими | Высокий риск дорогих повторных native/review циклов | Высокая fork/rebase цена; сохранение Friday behavior проще |
| **B** | PoC 0.5–1.5 person-weeks; минимальная standalone Friday с local inference+file/document+safe lifecycle ориентировочно 4–10 person-weeks после PoC | Ориентир 20–60 person-weeks: channels/memory/ACL/delivery+повторная qualification; очень низкая уверенность | Стартовый PoC дешевле; полный port требует больше широких контекстов, но может избежать native patch loop | Plugins уменьшают fork, но pre-stable API/Node upgrades и dual Python↔Node boundary остаются |
| **C** | 4–10 person-weeks только если одна чёткая responsibility split будет доказана | 20–60+ person-weeks и дополнительный cross-engine qualification | Наибольший риск двойного контекста/review | Два upstream и две lifecycle/session системы; преимущество не доказано |

**Runtime token/performance:** нет основания присваивать DSH или Hermes выигрыш до идентичных задач, model, prompt и tool set. DSH loop повторно отправляет accumulated history; adapter serialization определяет KV reuse. Hermes имеет собственные bounded-context/cache mechanisms. Нужны measured prompt/completion tokens, cache behavior, wall time, peak RSS и качество результата; model capability не является harness benchmark.

## Минимальные critical paths

- **A:** новый exact native subject с доказанным last-writer-before-clean и accepted-work custody → exact protected-A build/payload → isolated install/START/local function/STOP → отдельная operational и пользовательская qualification. Текущий путь остановлен на первом шаге.
- **B:** pinned DSH+Node runtime → standalone Python host с explicit local inference, no-cloud/no-egress composition → one document/file function через native DSH entry → explicit cancel/flush/STOP+process ownership → Telegram/TrueConf/ACL/memory/delivery adapters → Source424/V3 requalification. Первые два шага должны доказать feasibility до migration.
- **C:** доказать конкретное разделение responsibilities без двух primary session/ingress/evidence systems → иначе STOP как additive cost. Такого разделения сейчас нет.

## Неизвестные, блокирующие окончательный выбор

1. Может ли DSH product plugin обеспечить per-user/request cancel и causal response correlation без core fork.
2. Действительно ли exact DSH teardown сохраняет final turn и останавливает все owned children/writers при forced stop.
3. Какой объём Friday Python алгоритмов работает через official SDK без Hermes type adapters.
4. Совместимость actual local served protocol, tool calls, reasoning, usage и embeddings с DSH routes.
5. Реальные token/wall/RSS показатели на одинаковой пользовательской задаче.
6. Стоимость переноса Telegram и preservation существующих history/memory без второго движка.

## Один минимальный сравнительный PoC — не запускать сейчас

Два изолированных synthetic прогона на одном pinned local model и одинаковом входе, только в separately admitted disposable environment, без DEV/реальных данных/внешнего egress:

1. Штатный START и один пользовательский запрос, создающий и повторно читающий документ через product entry, с semantic oracle и artifact SHA.
2. Во время tool/child работы — cancel и STOP; проверить accepted request→exact work→result/UNKNOWN, последнего writer до clean, persisted final turn, отсутствие replay при resume и физическое завершение процессов.

Измерять: changed product files/LOC, необходимость core changes, time-to-result, prompt/completion tokens и cache от actual server, peak RSS, stop latency, lost/duplicate effects, review findings. Критерий продолжения B: цель достигается штатными plugins/SDK без core fork, с доказанным STOP/no-replay и приемлемой measured cost. Если требуется переработка DSH core или ещё один evidence framework, преимущество не подтверждено.

Этот PoC — предложение для отдельного допуска, не выполненная работа. Никакие native repair/migration/build/test operations в текущем поручении не начинались.
