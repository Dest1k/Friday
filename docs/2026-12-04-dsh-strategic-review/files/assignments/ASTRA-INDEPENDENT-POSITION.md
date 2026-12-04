# Original Astra — независимая архитектурная позиция HERMES / DSH / HYBRID

CONTROL `KIMI-ASTRA-DSH-STRATEGIC-POSITION-20261204-C1`, task `KIMI-OR8-ASTRA-INTEGRATED-CANDIDATE-20261202`, attempt 1, authority epoch 5.

Owner поставил стратегический вопрос: что минимизирует **оставшуюся** стоимость полноценной, практически полезной, надёжной и сопровождаемой Пятницы — A HERMES FIRST, B DSH FIRST или C HYBRID только при доказанном преимуществе. До решения native reliability repair не начинать. Не назначать себе роль сторонника Hermes/DSH. Сохранённые HOLD, RELEASE FREEZE и отказы действуют. Грок и DeepSeek как исполнители запрещены; DSH — программный harness независимо от модели.

Требуется твоя **собственная первоначальная позиция**, а не компонентный отчёт для заранее выбранного решения. Не изменять код, DEV, Hermes, DSH, установленные компоненты или данные. Не запускать tests/build/native/VM/Gateway/manager/SQLite/model/network к продукту. Не продолжать R1/R2, Operational Reliability или повторную общую квалификацию Hermes. Разрешены read-only source inspection, адресные web/official primary sources, статические подсчёты. Не сканировать архивы/VM целиком.

## Общие первичные входы

- Current checkout `/home/jericho/jericho/Friday_rework`; `AGENTS.md`, `docs/WORKING-RULES.md`.
- `README.md`, `docs/integration-boundary.md`, `docs/product-profile.md`, `docs/foundation-status.md` — читать адресно.
- `plugins/friday_rework/`, особенно `__init__.py`, `adapters/dsh.py`, `adapters/contract.py`, `host.py`, `host_runtime.py`, `associations.py`, `boundary.py`, `worker_*`, `results.py`, `runtime_process.py`.
- Source424 target static roster `analysis/2026-12-01-operational-reliability/product-candidate/build-inputs/SOURCE424-STATIC-BUILD-INPUT-ROSTER-R1.json`, SHA `5986138070ba3f28b7b3ea60f78df3298f142a3dd8ae20081d14dd8505496e4a`.
- Current native blocker report `docs/2026-12-04-isolated-clean-install-stop/REPORT.md`, SHA `df3c416bde54dd1e6461858c25895dd692357189cea33fc84bd26851c45440b0`. Не повторять его общий аудит.
- Exact Source424 native root `/home/jericho/.cache/FRW-ASTRA-OR7-RUNBOOK-C2-1202.i9AHOUpQ/package/inputs/093fcb0e20bc8b08f73b08126445135c91d0ad73ebafd244b08a5a2f6d1706e6/payload/hermes-agent`; соблюдать AGENTS routing при чтении.
- Current installed DSH read-only source `/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/harness`, HEAD/tree `5badb15009ae1756c3afe0ae0cef1faafc290ccc` / `a9d30743edbe97adac9c8cb0811b648a0d9f6660`, package 0.2.1-alpha.1. Она содержит одну untracked Friday web adapter; не смешивать её с upstream.
- Official DSH `https://github.com/deepseek-ai/deepseek-harness`, current exact HEAD/tag `841f76d3c51966375ebed9b25512ebce4ac02079` / `dsh-v0.2.3-alpha.3`; default `master`, TypeScript, MIT. Read-only exact checkout `/home/jericho/.cache/FRW-DSH-OFFICIAL-841F-1204.OvTF2r/source`, tree `f8773521e7b44d33968e3f3e4d53ee09e12b7417`; без node_modules/build. Architecture primary source: `https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/841f76d3c51966375ebed9b25512ebce4ac02079/docs/architecture.md`. Safety primary source: `.../SAFETY.md`.
- DSH/A0 update/runtime read-only result `analysis/2026-12-01-operational-reliability/OR8-DSH-A0-AUTOUPDATE-READONLY-2026-12-03.json`, SHA `2ed3384ac04a2718bb08183e04ed7a2abd64c829c8d535c3f5f074f93cd1aa74`. Не повторять live проверки.

## Минимальный состав твоей позиции

1. Фактическая зависимость Friday от Hermes internals и карта кода: непосредственно reusable / limited-change portable / substantial rewrite / неактуально при DSH. Использовать адресные counts и path:function refs, не выдумывать проценты.
2. Функциональная матрица A/B/C: agent loop/local+external LLM; context/compaction/session recovery; memory/embeddings/retrieval; Telegram/TrueConf/Web API; multiuser/isolation/rights; tools/documents/artifacts/files; subagents/PTC/DSH+A0 workers; background/long jobs; cancel/resume/recovery; lifecycle; accepted work/UNKNOWN/no-replay; install/update/operations; controlled egress; local inference compatibility. Для каждого: штатно / reuse Friday / small adapter / substantial development / absent-unconfirmed.
3. Особо проверить DSH source/contracts: durable sessions, cancel semantics, runtime+children stop, errors/timeouts/forced termination, crash recovery, concurrent session isolation, updates, telemetry/network exports. Отделить harness от model capabilities и гарантии DSH от обязательств Friday.
4. Экономика оставшейся работы: первая практически полезная Friday, Source424/V3 parity, календарное время при параллельной команде, модельные лимиты разработки/квалификации, maintenance/upstream, риск повторения архитектурных тупиков, runtime performance/token cost. Только диапазоны с предпосылками и uncertainty; не придумывать точные сроки или benchmark.
5. Минимальный critical path для A/B/C, скрытые затраты предпочтительного варианта, риски, рекомендация и confidence. Если выбор требует практического факта, предложить один минимальный сравнительный PoC с измеряемыми критериями, **не запускать**.
6. Допустим вывод `INSUFFICIENT_ADVANTAGE` или `NEEDS_POC`; HYBRID не выбирать ради abstract compatibility.

## Результат

В собственном новом cache root: `ASTRA-POSITION.md` (полная позиция с первичными ссылками/path:line) и `RESULT.json` (recommendation, confidence, estimated ranges, key evidence, hidden costs, unknowns, PoC required/config, no changes/tests/live effects). Вернуть штатным RESULT exact paths/SHA. Это первоначальная независимая позиция; взаимная критика будет отдельным заданием после получения всех трёх.
