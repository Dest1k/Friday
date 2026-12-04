# Original Sol — независимая архитектурная позиция HERMES / DSH / HYBRID

CONTROL `KIMI-SOL-DSH-STRATEGIC-POSITION-20261204-C1`, task `KIMI-OR8-SOL-ARCHITECTURE-20261202`, attempt 1, authority epoch 5.

Owner спрашивает, что минимизирует **оставшуюся** стоимость полноценной, практически полезной, надёжной и сопровождаемой Пятницы: A HERMES FIRST, B DSH FIRST, C HYBRID только при конкретном преимуществе. До решения native reliability repair не начинать. Не занимать заранее сторону Hermes или DSH. HOLD, защитные отказы и RELEASE FREEZE сохраняются. Грок и DeepSeek как исполнители запрещены; DSH как software foundation не зависит от доступности DeepSeek model.

Нужна твоя **собственная первоначальная позиция** и независимая проверка защитных/экономических утверждений, не компонентный отчёт для выбранного решения. Не менять код/DEV/Hermes/DSH/data. Не запускать tests/build/native/VM/Gateway/manager/SQLite/model/network к продукту. Не продолжать R1/R2, Operational Reliability или повторную общую квалификацию Hermes. Разрешены read-only source inspection, адресные web/official primary sources и статические подсчёты без полного архивного/VM сканирования.

## Общие первичные входы

- `/home/jericho/jericho/Friday_rework`: `AGENTS.md`, `docs/WORKING-RULES.md`, `README.md`, `docs/integration-boundary.md`, `docs/product-profile.md`, `docs/foundation-status.md` (адресно).
- Friday plugin `plugins/friday_rework/`: `__init__.py`, `adapters/dsh.py`, `adapters/contract.py`, `host.py`, `host_runtime.py`, `associations.py`, `boundary.py`, `worker_*`, `results.py`, `runtime_process.py` и необходимые callers.
- Source424 static roster `analysis/2026-12-01-operational-reliability/product-candidate/build-inputs/SOURCE424-STATIC-BUILD-INPUT-ROSTER-R1.json`, SHA `5986138070ba3f28b7b3ea60f78df3298f142a3dd8ae20081d14dd8505496e4a`.
- Current native blocker `docs/2026-12-04-isolated-clean-install-stop/REPORT.md`, SHA `df3c416bde54dd1e6461858c25895dd692357189cea33fc84bd26851c45440b0`. Не повторять общий Hermes audit.
- Exact Source424 native `/home/jericho/.cache/FRW-ASTRA-OR7-RUNBOOK-C2-1202.i9AHOUpQ/package/inputs/093fcb0e20bc8b08f73b08126445135c91d0ad73ebafd244b08a5a2f6d1706e6/payload/hermes-agent`; применимые AGENTS сохраняются.
- Current DSH read-only `/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/harness`, HEAD/tree `5badb15009ae1756c3afe0ae0cef1faafc290ccc` / `a9d30743edbe97adac9c8cb0811b648a0d9f6660`, package 0.2.1-alpha.1; untracked `friday-web-keyless.mjs` не upstream.
- Official DSH `https://github.com/deepseek-ai/deepseek-harness`, exact HEAD/tag `841f76d3c51966375ebed9b25512ebce4ac02079` / `dsh-v0.2.3-alpha.3`; default `master`, TypeScript, MIT. Read-only exact checkout `/home/jericho/.cache/FRW-DSH-OFFICIAL-841F-1204.OvTF2r/source`, tree `f8773521e7b44d33968e3f3e4d53ee09e12b7417`; без node_modules/build. Primary architecture `https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/841f76d3c51966375ebed9b25512ebce4ac02079/docs/architecture.md`, safety `.../SAFETY.md`.
- Existing DSH/A0 runtime/update read-only report `analysis/2026-12-01-operational-reliability/OR8-DSH-A0-AUTOUPDATE-READONLY-2026-12-03.json`, SHA `2ed3384ac04a2718bb08183e04ed7a2abd64c829c8d535c3f5f074f93cd1aa74`; live не повторять.

## Обязательный состав позиции

1. Независимая функциональная матрица A/B/C по agent loop/local+external LLM; context/compaction/session recovery; memory/embeddings/retrieval/user context; Telegram/future TrueConf/Web API; multiuser/isolation/rights; tools/documents/artifacts/files; subagents/PTC/DSH+A0; background jobs; cancel/interruption/resume/recovery; lifecycle; accepted work/UNKNOWN/no-replay; install/update/operations; no uncontrolled egress; local inference. Классы: stock / Friday reuse / small adapter / substantial / absent-unconfirmed.
2. **Прямая проверка official DSH source**, не только README/SDK claim: accepted-work ownership, durable session storage, cancel semantics, runtime+child stop, errors/timeouts/forced termination, crash recovery, concurrent sessions/isolation, controlled updates, telemetry/network/export disablement. Указать package:path:line/commit и какие гарантии остаются за Friday.
3. Фактическая Hermes coupling и reuse map Friday: direct reusable / limited-change / substantial rewrite / irrelevant under DSH. Отдельно показать, что из существующего user/access/task/document/delivery кода DSH не заменяет.
4. Оставшаяся экономика A/B/C: first useful Friday, Source424/V3 parity, календарный диапазон при параллельной команде, относительные модельные лимиты development+qualification, upstream maintenance, риск повторения тупиков, runtime performance/token use. Диапазоны и предпосылки, не точные даты без доказательств. Не смешивать model и harness performance.
5. Минимальные critical paths, риски, скрытые затраты, рекомендация+confidence, неизвестные перед final decision. Допустимы `INSUFFICIENT_ADVANTAGE`/`NEEDS_POC`. При необходимости один минимальный сравнительный PoC с измеряемыми критериями, не запускать.
6. Не переносить автоматически текущую evidence architecture на DSH и не считать смену движка отменой защитных свойств.

## Результат

В собственном новом cache root: `SOL-POSITION.md` и `RESULT.json` (recommendation, confidence, key DSH source findings, functional/economic summary, hidden costs, unknowns, PoC, no changes/tests/live effects). Вернуть штатным RESULT exact paths/SHA. После трёх независимых позиций будет отдельная взаимная критика.
