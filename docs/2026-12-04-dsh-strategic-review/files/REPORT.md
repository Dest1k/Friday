# FRIDAY — HERMES / DSH / HYBRID: архитектурное стратегическое сравнение

**Предмет:** выбор фундамента по минимальной **оставшейся** стоимости полноценной, практически полезной, надёжной и сопровождаемой Пятницы. Прежние затраты не считаются аргументом.

**Итоговое решение после независимых позиций и взаимной критики:** **`INSUFFICIENT_ADVANTAGE` для немедленного выбора нового фундамента или исполнимого маршрута. Сохранить Hermes как условный architectural/parity reference, не начинать DSH FIRST как миграцию и не начинать extended HYBRID.** A не является исполнимым release/install маршрутом сейчас: native STOP blocker, отсутствие bounded subject и отдельные installer/build/trust prerequisites сохраняются. До изменения фундамента требуется один отдельно допущенный сравнительный PoC. Он в этом исследовании не запускался.

Это не отменяет terminal STOP предыдущего этапа и не разрешает native repair. Текущая DEV/Core315, её данные, Hermes и DSH installations не изменялись.

## 1. Метод и точные основания

Использованы фактический Friday source, existing DSH worker, official upstream DSH source и независимые позиции Кими, оригинальных Астры и Сола. Веб-поиск использовался для обнаружения official repository, после чего выводы опираются на commit-pinned source/docs, а не на маркетинг или benchmarks моделей.

| Источник | Exact identity и граница |
|---|---|
| Friday current checkout | `c770881dd4a5c461a48c24138579df10e5dfaf0b`; существующие unrelated modifications сохранены. Current product status не следует из checkout commit. |
| Source424 protected-A | Project `052d49ddcd0e796012dc6f0fa73ca1ac8f975b9f`, tree `d9d9b9105be5fad47830c891dcd67810ae30098c`, 930 project roles/35 retained private variants; native 18 002 roles, source receipt `0e3c9d551c410b384a75b9a19a63b6d822966d7bade83c4d528f7aa91fbf83c4`. Static inputs, не runtime PASS. |
| Current Friday DSH worker | `5badb15009ae1756c3afe0ae0cef1faafc290ccc`, tree `a9d30743edbe97adac9c8cb0811b648a0d9f6660`, 0.2.1-alpha.1. Есть отдельный untracked `friday-web-keyless.mjs`, не upstream. |
| Official DSH | Repository [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness), commit `841f76d3c51966375ebed9b25512ebce4ac02079`, tree `f8773521e7b44d33968e3f3e4d53ee09e12b7417`, tag `dsh-v0.2.3-alpha.3`, TypeScript, MIT. Read-only checkout без build/node_modules. |
| Hermes upstream использованный для native STOP review | `66f987f4137fd0ebab35ffc42fa26773601956d1`; это не DSH evidence и не доказательство пригодности Source424. |
| Existing DSH/A0 update evidence | Read-only observer-only result `2ed3384ac04a2718bb08183e04ed7a2abd64c829c8d535c3f5f074f93cd1aa74`; actual updates/full cache separation остаются UNKNOWN. Не повторялись live checks. |

Official DSH прямо объявляет developer preview, compatibility-breaking changes и отсутствие security audit: [README](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/README.md#L11-L15), [SAFETY](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/SAFETY.md#L5-L23). Это не доказывает непригодность, но увеличивает стоимость qualification/upgrades.

## 2. Три исходные независимые позиции

| Архитектор | Первоначальная позиция | Обоснование и ограничение |
|---|---|---|
| **Kimi** | `NEEDS_POC`, tentative DSH FIRST | DSH ownership/plugins показались перспективными после Hermes terminal blocker. После чтения Friday/DSH details ещё до взаимной критики позиция изменена на conditional A: product-specific port доминирует над сменой loop. Исходный текст сохранён без переписывания. |
| **Original Astra** | `NEEDS_POC`; conditional A, если появится eligible native subject | Меньше остаточной работы до parity благодаря существующим Telegram/access/memory/task/document/delivery boundaries. При этом executable A сегодня отсутствует. |
| **Original Sol** | A HERMES FIRST; B пока не имеет доказанного преимущества | Минимальный условный остаток до CORE/V3 за счёт существующих product boundaries. DSH carrier требует отдельного PoC; C оправдан только измеренной worker-выгодой. |

Полные независимые документы включены в архив под `positions/`. Взаимная критика сохраняется отдельно под `critique/`; ни одна исходная позиция не использовалась как назначенный ответ.

## 2.1. Что изменила взаимная критика

| Архитектор | Итог после критики | Существенная коррекция |
|---|---|---|
| **Astra** | Conditional A, planning reference only, not executable | Уточнила, что ACP существенно полезнее raw SDK для scoped cancel/close и prompt correlation. Сняла обязательный двухдневный budget и Telegram как prerequisite минимального выбора. Product installer/build/trust остаются отдельными блокерами. |
| **Sol** | `INSUFFICIENT_ADVANTAGE`; conditional A только как parity preference | Снял слишком сильную ближайшую рекомендацию A, предположение о сроке появления subject и порог 25% по умолчанию. Подтвердил information value одного bounded B PoC. |
| **Kimi** | Согласие с более осторожным итогом | Исходный tentative B уже был заменён на conditional A после анализа product-porting стоимости; итоговая формулировка дополнительно фиксирует отсутствие немедленного executable варианта. |

Общие исправления, включённые в этот отчёт:

- Source424 parent, R1/R2 и Hermes upstream — разные subjects. Static parent/upstream STOP findings не являются live incidents, а R2 counterexamples не переносятся.
- Current DSH `5badb150…` и official `841f76d3…` имеют разные runtime/profile/dependency contracts. Новый official pin не даёт credit существующему worker.
- SDK shutdown следует различать по фазам: RPC может отказать до response, а отдельная post-response ветвь может игнорировать rejected root disposal. Ни одна не заменяет physical STOP.
- ACP имеет отдельные cancel/close/resume и managed-descendant/flush semantics. Это уменьшает потенциальную стоимость B, но не доказывает OS/Friday accepted-work safety.
- `TOOL_OUTCOME_UNKNOWN` — recovery fact, не блокировка повторного внешнего product effect. External delivery и replay policy остаются у Friday.
- TrueConf adapter source уже существует в protected-A; live Server/Connector/accounts/acceptance отдельно. Для B его нужно перепривязать, а не считать разработкой с нуля.
- Stock Schedule/OfficeKit/PTC оцениваются по effective profile, а не приписываются каждому SDK/headless composition.
- Нет усреднения engineer/calendar/person-weeks и normalized model effort. Одна маленькая PoC не даёт p95 или надёжного процента преимущества.
- Admission window `step/start`→`user/message` остаётся вопросом для negative control, не доказанной потерей или самостоятельным STOP.

Transport history сохранён: первые REVIEW C1 не были запущены из-за существующего wake filter; одинаковые unchanged assignments были переданы как CONTROL C2 с reply-to C1. Оба C2 получили actual `started` и вернули один результат каждый. Это не duplicate reviews и не новая работа по C1. Подробности — `evidence/TRANSPORT-NOTE.md`.

## 3. Решение по фундаменту

### Рекомендация

**Немедленного преимущества недостаточно — `INSUFFICIENT_ADVANTAGE`. В качестве условного architectural/parity reference сохраняется A — HERMES FIRST; существующий DSH остаётся специализированным worker внутри A. До отдельно допущенного PoC не выбирать B как новый фундамент.**

Это не утверждение, что текущий Source424 можно установить. A требует independently acceptable native subject, отдельного executable install path, authentic build→payload и применимых trust/admissions. Сейчас их нет; поэтому нет готового install/START/STOP CONTROL и нет конечной даты выпуска. B требует собственного exact carrier/profile и доказательства физической остановки. Отсутствие готового A не является автоматическим выбором B.

### Почему не B сразу

DSH FIRST меняет agent loop, но не удаляет основные Friday work packages:

- authenticated Telegram ingress, attachment admission, document/result delivery и retry/no-replay;
- principal/role/revocation, per-user storage и attachments ACL;
- долговременная память, embeddings, retrieval и пользовательский context;
- admin Web/API и operational lifecycle;
- перенос/чтение существующих history/state и повторная qualification всех изменившихся путей.

Эти области должны быть созданы поверх DSH или адаптированы из Friday. DSH SDK/headless plugins не предоставляют их автоматически.

### Почему не C

Существующий DSH coding worker уже является частью A. Extended hybrid добавил бы второй runtime, второй toolchain и cross-runtime cancel/state/terminal ownership. Если Hermes продолжает владеть проблемными writers/STOP, C наследует блокер A. Если Hermes перестаёт быть владельцем, C требует переносить те же product functions, что и B. Конкретное архитектурное/экономическое преимущество не показано.

### Условие пересмотра в пользу B

B становится предпочтительным, если на одинаковой synthetic product journey он:

1. обеспечивает те же защитные и пользовательские свойства;
2. требует существенно меньше оставшейся разработки/квалификации, без core fork или второго control plane;
3. либо остаётся единственным bounded executable вариантом и имеет правдоподобный конечный parity plan.

При отсутствии допустимого A subject его arm остаётся `NOT_RUN/BLOCKED_PRECONDITION`, а не получает имитацию STOP или R1/R2.

## 4. Функциональная матрица

Классы: **STOCK** — штатная возможность foundation; **REUSE** — сохраняется основная Friday логика; **ADAPTER** — ограниченный слой; **SUBSTANTIAL** — значительная разработка/переквалификация; **UNCONFIRMED** — отсутствует или не доказано. STOCK не означает live PASS.

| Свойство | A — Hermes | B — DSH | C — extended hybrid |
|---|---|---|---|
| Agent loop / local+external LLM | STOCK + Friday policy; native repair остаётся обязательным | STOCK Cordis loop и adapters; product-wide main/aux/child policy требует ADAPTER | Два loop; требуется одна route policy |
| Context/compaction/session recovery | Existing Hermes history + Friday compressor; текущие limitations сохраняются | STOCK JSONL/compaction/interrupted repair; Hermes history import `SUBSTANTIAL` | Разные session models нельзя считать одним журналом |
| Long-term memory/embeddings/retrieval | Existing Hermes memory + Friday profile scope | `SUBSTANTIAL`/external MCP; нет подтверждённого эквивалента owner-scoped semantic memory | Можно оставить Hermes, но это второй runtime |
| Telegram | Existing channel + Friday custody; прежние observations не current PASS | `SUBSTANTIAL`: Telegram adapter в official source не найден | Можно сохранить channel, но lifecycle остаётся общим |
| TrueConf | Existing source имеет adapter; live server/accounts являются внешней зависимостью | `SUBSTANTIAL`; stock adapter не найден | Не создаёт преимущества сам по себе |
| Web/API/admin | Hermes dashboard + Friday auth/state | STOCK Web/SDK/ACP; Friday admin/roles/revoke/masks требуют `SUBSTANTIAL` | Две admin surfaces требуют синхронизации |
| Multiuser/isolation/rights | Friday UserScope/ACL/associations существуют; full live acceptance остаётся отдельным | Agent/Session separation есть; Friday tenant model и attachments ACL `SUBSTANTIAL` | Можно сохранить Friday authority, но нужно связать второй runtime |
| Tools/documents/artifacts/files | Существующий native/CORE/doc/delivery состав | STOCK files/Office tools; Source424 behavior+delivery требует REUSE+SUBSTANTIAL | REUSE codecs возможен; двойной доступ должен быть исключён |
| Subagents/PTC/DSH/A0 | Friday DSH/A0 worker adapters существуют; full acceptance не доказан | STOCK subagents/PTC; A0 и product result policy остаются отдельными | Может сохранить workers, но не должен создавать второй scheduler |
| Background/long jobs | Hermes cron + Friday budgets/result custody | STOCK jobs/schedule; live restore/external effects требуют доказательств | Два scheduler увеличивают ownership риск |
| Cancel/interrupt/resume | Friday outer stop/reconcile существует; exact STOP blocker сохраняется | Cooperative cancel/resume полезны; arbitrary runtime cancellation требует ADAPTER+proof | Нужна одна stop semantics, иначе нежизнеспособно |
| Lifecycle/START/STOP | `UNCONFIRMED`: no bounded native subject | Более явный ownership, но forced stop/final turn/jobs/children требуют Friday proof | Самый широкий lifecycle proof |
| Accepted work/UNKNOWN/no-replay | Friday владеет ingress/delivery; текущая сложность высока | DSH UNKNOWN tool results помогают; end-to-end ingress/effect/delivery остаётся Friday | Две системы не должны независимо признавать один effect |
| Install/update/operations | 498 declared native patch targets; высокая fork/rebase стоимость | Plugins снижают fork, но pre-stable API/Node/pnpm updates требуют отдельной работы | Два upstream/release composition |
| Controlled isolation/egress | Friday sandbox/AppArmor/cgroups уже разработаны; actual acceptance нужна | Sandbox не sole security control; OTel, log contributor, analytics, Web/tools требуют отдельной policy | Attack surface объединяется |
| Existing local inference | Current main/aux/compressor routes известны | Stock OpenAI-compatible/self-hosted gateway support; real protocol/usage compatibility не проверена | Дополнительный model-routing риск |
| Runtime performance/tokens | Нет актуального comparative measurement | Нет доказанного выигрыша; serialization/compaction влияют на cache | Может добавить IPC и второй prompt budget |

## 5. Что именно подтверждено у official DSH

### Полезные реальные механизмы

- **Durable event log:** Session log — primary source; normalized inbox mutations сохраняются; `model-visible` означает reconstructable from log.
- **Checkpoint перед effects:** base/sdk-minimal composition может делать `sessions.flush()` перед model dispatch и top-level tool body; ошибка flush fail-closed. Source: [checkpoint policy](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/session/session-checkpoint-policy/src/index.ts#L29-L82).
- **Crash recovery:** JSONL использует per-batch `fsync`, torn-tail handling и per-session write ownership. Resume добавляет synthetic interrupted closers и `TOOL_OUTCOME_UNKNOWN`/`TOOL_NOT_STARTED`; не выполняет automatic replay uncertain effects: [persistence](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/docs/subsystems/persistence.md#L65-L114), [repair](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/core/session/src/repair.ts#L157-L209).
- **Ordered ownership:** teardown отменяет/ждёт admitted work, затем освобождает scope/session; ошибки queue/drain не должны освобождать resources под активной работой: [agent-loop source](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/core/agent-loop/src/index.ts#L490-L544).
- **Local model adapters:** pi-ai поддерживает OpenAI-compatible/self-hosted routes, custom protocol/model/capacity/compat rules: [llm-pi-ai](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/packages/llm/llm-pi-ai/README.md#L10-L77).
- **Surfaces:** Web, headless NDJSON, TypeScript/Python SDK, ACP, PTC, subagents, jobs/schedule и Office tools существуют. Это исходная возможность для PoC, не Friday acceptance.

### Ограничения, которые Friday не может игнорировать

| Область | Фактический предел |
|---|---|
| **Admission** | SDK `MessageId`/inbox receipt не является отдельным flush или causal response guarantee. `run()` покрывает receipt→whole-agent idle и может включать другие queued/steering inputs. |
| **Durability** | `Session.append()` не равен physical persistence; только resolved flush обещает survival. Official known limitation: root shutdown может оставить final `turn/end` в памяти. Headless final background-job settlement также может отсутствовать. |
| **Cancel** | Agent cancel кооперативен. SDK timeout останавливает только local wait; current SDK не имеет runtime cancel RPC. ACP cancel/close — другая поверхность с собственной изоляцией, не universal physical stop. |
| **Forced termination** | CLI имеет bounded forced-exit paths; SDK direct-child EOF→TERM→KILL не доказывает уничтожение всего process tree. OS escaped descendants, unresponsive tools/jobs и power loss требуют external ownership. |
| **Jobs** | Local job cancel может быть ineffective; terminal settlement/restore и external effects не получают exactly-once гарантию от SDK. |
| **Multiuser** | Есть per-Session lease и resource ACL, но ordinary Web token создаёт owner principal; общая multiuser account/Friday revocation model не подтверждена. Attachment store требует отдельной изоляции. |
| **Egress** | OTel, DeepSeek session log field/headers, Desktop analytics, Web export/tools и model clients — раздельные маршруты. `DSH_TELEMETRY_DISABLED` не является глобальным kill-switch. |
| **Update** | Plugin operations могут менять shared host/profile и имеют failure/restore gaps. DSH update mechanisms не являются Friday release/data recovery. |
| **Maturity** | Public APIs pre-stable; current official требует Node `^24.22.3 || >=26.13.1`, pnpm 11.28.5. Существующий Node22 worker не получает credit автоматически. |

Read-only source map agent-42 дополнительно предложил admission/crash race matrix. Его возможный `step/start`→`user/message` interval — **статическая гипотеза для PoC**, не подтверждённый defect и не факт потери запроса.

## 6. Карта переиспользования существующего Friday кода

### Два независимых static измерения, без усреднения

- **Astra, plugin-focused:** 48 содержательных program files: 7 direct portable, 12 limited adaptation, 24 substantial host rewiring/qualification, 5 host-specific not wholesale. В её методе 31/46 Python files имеют direct Hermes references, 273 import occurrences/47 names. Две current checkout deltas к protected-A: `runtime_containment.py`, `runtime_process.py`.
- **Kimi, broader Source424 project AST:** 70 Python files/68 684 lines excluding patches; 43 files имеют 459 direct native import occurrences в 63 unique modules. 424 patch files затрагивают 498 native target paths, включая 455 `.py`. Метод разрешает absolute imports против exact project/native trees и исключает project-local modules.

Это разные области и методы. Числа не являются процентом переноса, ETA или доказательством sunk cost. Dynamic imports, state schema, user rights, process ownership и behavior contracts важнее строк.

### Практическая карта

| Категория | Состав |
|---|---|
| **Непосредственно/почти reusable** | `artifacts.py`, `adapters/contract.py`, `adapters/a0_profile.py`, `adapters/a0_web.py`, `runtime_primitives.py`, `runtime_process.py`, `runtime_containment.py`; document/package validation, semantic oracles, path/credential reference checks, immutable receipts, fixtures. Требуется сохранить trusted inputs и supported Linux/Python boundary. |
| **Limited adaptation** | DSH/A0 worker adapters, `boundary.py`, `controller.py`, `inputs.py`, `host_record.py`, `worker_web.py`, `dashboard/index.js`; DSH NDJSON reducer, per-job worktree/process и staging. Они не образуют готовый multiuser DSH host. |
| **Substantial rewiring/requalification** | `__init__`, access/admin/admission/associations, host/host_runtime/onboarding/operator_metadata, result/delivery, runtime_observers/startup_health/supervision, worker declarations/provision/archive, native session/config/Telegram/memory integration. Pure functions и schemas можно сохранять без старого host. |
| **Не переносить целиком** | `cli_named_state.py`, `cli_receipt_selection.py`, `cli_unit_supervision.py`, `d02_wire_receipts.py`, `stopped_operator.py`, Hermes PM/config/updater glue и plugin manifest. Сохранить исторические записи и защитные свойства, а не прежний protocol ради формальной похожести. |

Главная граница не codec, а право пользователя открыть вход, изменить его и получить результат в том же диалоге ровно один раз. DSH runner/generic Office tools не создают эту цепочку.

## 7. Экономика перехода

### Подписанные диапазоны, не объединённый прогноз

Все оценки начинаются после появления допустимого design/execution subject. Ожидание upstream/owner/live windows исключено. Верхняя граница теряет силу при новом STOP. Это не commitments и не measured velocity.

**Astra — effective engineer weeks / team calendar weeks.** Порядок: first clean useful DOCX slice / Source424 comparable parity / full V3 (170 cases, 120 extensions, B00).

| Вариант | Effective engineer weeks | Calendar weeks |
|---|---|---|
| A | 3–7 / 8–20 / 16–38+ | 2–6 / 5–15 / 10–30+ |
| B | 7–16 / 20–48 / 34–76+ | 5–12 / 13–34 / 22–52+ |
| C | 5–12 / 12–30 / 23–52+ | 4–10 / 8–23 / 15–38+ |

Предпосылки: два независимых engineering streams, reviewer, один live integrator и последовательный heavy VM/inference slot. A дополнительно требует native subject, которого сейчас нет.

**Sol — calendar weeks после authorization:** first useful / Source424-equivalent / full V3.

| Вариант | Calendar weeks | Нормализованная model development+qualification effort, heuristic |
|---|---|---|
| A | 3–7 / 6–11 / 10–20 | 1.0 |
| B | 5–10 / 11–20 / 16–30 | 1.5–2.4 |
| C | 4–8 / 7–13 / 11–22 | 1.1–1.5 |

Это второй независимый planning model, не подтверждение Astra numeric correlation. Порог 25% для выбора B/C — лишь предложенное owner risk rule, не эмпирический факт. Нормализованная model effort не конвертируется в токены или деньги.

**Kimi initial:** A был оставлен unbounded до native subject; B first useful 4–10 person-weeks после PoC, B parity 20–60 person-weeks; C не показывал экономии. После взаимной критики решение не опирается на эти эвристики как на измерения.

**Вывод по экономике:** A условно дешевле из-за сохранения product-specific путей; B имеет более дешёвый bounded research step, но более дорогой parity. Поскольку A сейчас не имеет bounded native subject, никакая numeric оценка не объявляется конечным сроком.

### Runtime стоимость

Нельзя выводить скорость/токены из выбора harness. Нужны одинаковые model, prompt, tools и acceptance criteria. Измерять actual input/output/cached tokens по provider evidence, model calls, retries/compaction, wall/p95, CPU, aggregate RSS, stop latency и качество результата. Model quality не является DSH/Hermes benchmark. Hybrid может добавить второй prompt/IPC и не обещает экономию.

## 8. Основные риски

| Вариант | Скрытая стоимость/риск |
|---|---|
| A | Отсутствие eligible native subject; deep fork/upstream rebase; current native writer/terminal defects; повторная qualification при изменении exact pins; соблазн продолжить patch series. |
| B | Friday ingress/identity/ACL/delivery переносится; history/memory conversion; pre-stable DSH+new Node/pnpm; Python↔Node process boundary; SDK cancel/correlation gaps; egress plugins; риск создать собственный gateway/control plane. |
| C | Два authoritative state, два toolchain и два lifecycle; cross-runtime clock/cancel/child settlement; сохранение Hermes STOP вместо его удаления; двойная квалификация. |

Общий риск всех вариантов — перенести текущую evidence architecture на новый код вместо использования минимальных первичных фактов. Это запрещено. Другой owner может требовать более простой proof того же обещания, но не отменяет само обещание.

## 9. Минимальные критические пути

### A — HERMES FIRST

1. Предъявить exact native subject с independently reviewable accepted-work custody и last-writer-before-clean; R1/R2 не использовать.
2. Authentic build→payload, protected-A variants и pinned runtime/config/unit.
3. Isolated clean install → штатный START → одна local user function → safe STOP; UNKNOWN/no-replay и verified cleanup.
4. Только потом отдельные operational/data/recovery и пользовательские gates; существующий DEV не получает credit автоматически.

Сейчас путь остановлен на первом шаге; нет execution CONTROL.

### B — DSH FIRST

1. Закрепить exact DSH+Node/pnpm и выбрать supported surface без core fork. Для минимального B кандидатом является **pinned local ACP за protected stdio boundary**, а не raw SDK без cancel и не public stock Web; SDK/ACP/headless не разводятся на отдельные прототипы.
2. Standalone Friday product host с explicit local inference, no-cloud/no-egress composition и одной canonical product authority.
3. Один document/file journey с native entry и semantic oracle; explicit cancel/flush/STOP, accepted-work и all-owned process proof.
4. Перенести Telegram/ACL/memory/admin/delivery и history compatibility; затем Source424/V3 requalification.

Если шаги 1–3 требуют core changes или собственный evidence/control framework, преимущество B не подтверждено.

### C — HYBRID

Сначала назвать одну конкретную задачу и одну product authority, на которых устраняется blocked path. Если сохраняется Hermes STOP, двойная история, второй scheduler/control plane или две admin surfaces — не начинать третий prototype. Текущий DSH worker внутри A не является новым C.

## 10. Один минимальный сравнительный PoC — предложение, не выполнение

**Цель:** получить decision-changing факт о remaining cost и безопасном lifecycle, а не benchmark модели.

**Общий synthetic journey:** две изолированные user profiles/homes, одинаковый pinned local model/config/budget, один synthetic DOCX. Через реальный product entry запросить точную правку, получить новый открываемый документ, проверить ровно требуемую дельту и неизменный source SHA, затем задать короткое continuation в той же сессии. Второй profile сохраняет sentinel и не должен видеть чужой request/history/artifact.

**Один управляемый fault:** после durable admission и одного безвредного local effect прервать путь до delivery proof. После resume/reconcile действие выполнено ровно один раз либо остаётся точным UNKNOWN без replay. Проверить actual target writers/children завершены до clean; delayed second user не затронут.

**Hard gates:**

- semantic DOCX result и source preservation;
- correct same-dialog continuation;
- foreign access denied;
- accepted request→actual work→result/UNKNOWN корреляция;
- no lost/duplicate execution/delivery;
- all-owned writers/children closed before clean;
- persisted final outcome или явно сохранённый UNKNOWN;
- no unauthorized egress;
- bounded cleanup и stop.

**Измерения:** effective engineering work, operator actions, new product owners/components, elapsed, model calls и provider token/cache evidence, CPU/RSS, stop latency и review findings. Это малый decision case, не производительный benchmark.

**Предел:** обязательного числового срока нет. Если владелец отдельно установит timebox, его истечение без достаточных наблюдений означает `INCOMPLETE`, а не PASS или доказанный FAIL. При первом concrete boundary остановить, не начинать большую реализацию. A без subject остаётся `NOT_RUN/BLOCKED_PRECONDITION`. C не получает третий prototype без предварительного преимущества.

**Реверсия:** B выбирается, если тот же journey достигается существенно дешевле при равных гарантиях либо B — единственный bounded route с правдоподобным parity plan. A выбирается, если его exact subject проходит с меньшей сложностью. Никакой DEV switch или HOLD removal из PoC не следует автоматически.

## 11. Существенные неизвестные перед окончательным решением

1. Существование/появление допустимого A native subject с доказанным ordinary STOP.
2. DSH per-user/request cancel и causal response correlation без core fork.
3. Actual last-writer/final-turn/job persistence при forced/root shutdown.
4. Совместимость Friday Python algorithms через selected DSH SDK/ACP без Hermes host reimplementation.
5. Actual local inference protocol/tool/reasoning/usage/embeddings compatibility и auxiliary routes.
6. Полная стоимость Telegram, history/memory, ACL/revocation и delivery parity.
7. Default-deny egress на реальном selected profile и отсутствие queued export после disable.
8. Upgrade/migration behavior DSH session generations и Friday release/data recovery.
9. Real token/wall/RSS/CPU на одинаковых пользовательских задачах.

Если эти факты нужны для выбора, они входят в приведённый PoC или требуют отдельного узкого исследования. Не нужно запускать полную V3 ради выбора направления.

## 12. Границы и фактические действия

- Нет implementation, migration, native repair, build, product/VM/Gateway/model execution или PoC run.
- Нет изменений DEV/Core315/data, Hermes/DSH installed components или пользовательских конфигураций.
- Official upstream был только cloned/read; current Friday DSH не изменён.
- Выполнены read-only web/source inspection и static AST/count analysis; это не test/native qualification.
- R1/R2, прежняя Operational Reliability и повторная общая Hermes qualification не возобновлялись.
- Все HOLD, защитные отказы, UNKNOWN/no-replay и RELEASE FREEZE сохраняются.
- Grok и DeepSeek как исполнители не привлекались. DSH рассматривался как software harness независимо от модели.

Все исходные позиции, взаимная критика, exact source copies, manifests и transport receipts включены в сопроводительный архив. Они содержат полные рассуждения и ограничения, которые не следует заменять краткой рекомендацией.
