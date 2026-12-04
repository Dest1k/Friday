# Source424 — Runtime Migration Qualification scenario R1

**Статус:** offline draft; source findings и этот scenario требуют independent review, затем отдельный exact owner RMQ CONTROL. Никакого execution authority.

**Назначение:** до выпуска qualified Core315→Source424 MIGRATE declaration доказать на exact Source424 bytes и credential-free real-format synthetic fixture:
- фактическое завершение первой native startup migration;
- состав допустимых writes/effects и сохранение obligations/ACK/UNKNOWN/pending resume;
- отсутствие повторной migration delta и новых ACK/delivery/resume/obligation при одном подтверждённом последующем START уже мигрированного состояния.

RMQ не является product install/update, DEV transition, restored START, general compatibility PASS или historical generation discovery. Он создаёт только scoped `runtime_completion_contract` evidence для последующего declaration producer+independent review.

## 1. Почему отдельный case обязателен

Metadata/integration R2 требует `runtime_completion_contract_sha256` до J1 и первого update START. Static Source424 review SHA `29ca7165231f91ba4d1ee8d372b01b72b0201bed58aa22fc4cb50e33e2283592` показывает:
- первый writable open возможен до PID/control socket/READY;
- READY не является migration completion;
- local trigger marker не закрывает другие stores/effects;
- subsequent START повторяет scoped opens/recovery/sweep и не имеет static positive no-repeat proof.

Поэтому нельзя сначала потребовать contract из будущего integrated run, а затем использовать тот же run для его получения. RMQ выполняется и независимо принимается **до** qualified migration declaration и Integrated/Recovery CONTROL.

## 2. Exact prerequisites

1. Final offline code/design PASS для Metadata G2, Recovery G3/G4 и affected lifecycle seams; RMQ не ждёт installer update wiring, если используемый native fixture entry не зависит от него.
2. Exact Source424 protected-A artifact/manifest/admission, physical native tree, locked CPython 3.14.7/SQLite 3.53.1 и accepted 66+4 closure. OR7 не installer/identity.
3. Exact Core315-format real-format synthetic fixture, expected Source424 pre/post projections и Recovery fixed contract с independent offline PASS. Historical/current generations не присваиваются RMQ.
4. Independent reviewed migration completion source contract+evidence SHA `29ca7165…3592` / `6285e736…bed1` либо их accepted successors.
5. Exact synthetic config/unit/writer roster и allowed-write/effect inventory. Нет real accounts/credentials/receivers/inference/workers/LLM. Все configured activation and writer routes перечислены; неизвестный маршрут => NO START.
6. One exact approved recovery SQLite executable/full-version/SHA для guest, отдельный от locked target runtime.
7. Existing FRW-OR8-QUAL, same-boot staged custody, separate SOURCE/CUSTODY filesystems и fresh owned runtime paths. Нет production mounts/shares/forwarded sockets/reset.
8. Заранее определённые expected projection vectors, включая occurrence/cache, route/session, delivery obligations/attempts/ACK/receipts, delivered/uncertain/turn-owned UNKNOWN и pending resume. Uncovered cases не входят в PASS.

Если no-external-effect граница не может быть доказана до INITIAL, RMQ CONTROL возвращает NO START. Новый observer/collector/launcher или transport emulator не создаётся.

## 3. RQ0 — stopped pre-migration custody

1. Материализовать exact Source424 native runtime fixture и Core315-format synthetic data в owned non-exposed SOURCE. Это test fixture, не typed product current/receipt и не installed release claim.
2. Использовать exact unit entry/Notify/watchdog policy и stable H, но отдельный RMQ fixture identity; не объявлять его product install receipt.
3. До permit/START сохранить durable RQ0 intent, full source/data inventory, roots/locks/CAS, writer/activation roster, release/config/fixture/runtime/unit SHAs и пустой target-write set.
4. Создать полный stopped Q0 custody на CUSTODY и verify retrievability. Любой possible Source424 write до Q0 seal => HOLD без START.
5. Permit публикуется только через отдельный admitted INITIAL intent с `target_write_possible=true` до exposure. Никаких real channels или external writers.

## 4. RQ1 — один INITIAL и stopped migration proof

1. Выполнить не более один stock START exact Source424 fixture. Сохранить request outcome отдельно от current manager/process/product health.
2. Менеджер/PID/InvocationID/cgroup/home/release/runtime/config и product health сверяются через stock readbacks. READY фиксируется как факт доступности, не completion.
3. Разрешены только заранее объявленные STARTUP/HEALTH writes/effects. Любой unexpected adapter/model/send/resume/reconnect или writer => affected verdict HOLD; retry запрещён.
4. Для clean success-path выполнить не более один admitted STOP после permit removal и получить stopped writer fence. При START/STOP RESPONSE_UNKNOWN — read-only reconcile, никакого второго START/STOP; Q1 clean credit только при положительном stopped proof.
5. Создать distinct Q1 stopped point с parent Q0, всеми main/WAL/SHM/sidecars, workspaces/caches/routes/obligations/ACK/UNKNOWN/pending resume и manager/effect evidence.
6. На detached copies выполнить fixed semantic+effect readback. `MIGRATION_COMPLETE_CANDIDATE` требует:
   - exact expected post projection для каждого physical/logical store;
   - все schema/occurrence/trigger/cache/route/delivery deltas входят в predeclared allowed set;
   - нет unfinished migration/repair/quarantine/backfill или unexpected writer;
   - obligations/attempts/ACK/receipts/delivered/uncertain/turn-owned UNKNOWN/pending resume сохранены либо изменения положительно объяснены admitted native effect evidence;
   - нулевые неучтённые external delivery/ACK/resume/obligation;
   - current stopped state settled, no active agents/jobs/writers.
7. При mismatch/UNKNOWN сохранить Q0/Q1 и verdict HOLD. Второй START запрещён.

## 5. RQ2 — один subsequent START на уже мигрированном состоянии

Второй START является новой qualification фазой, не retry INITIAL. Он допустим только если:
- INITIAL request и STOP подтверждены, никакого unresolved RESPONSE_UNKNOWN;
- Q1 sealed/verified и `MIGRATION_COMPLETE_CANDIDATE` достигнут;
- independent fixed verifier подтверждает settled exact Q1 state и отсутствие writers/activators;
- новый durable RQ2 intent связывает Q1 full pins, release/config/unit, fresh boot/manager/clock и no-repeat effect scope.

Порядок:

1. Новый permit/START intent и не более один stock START того же exact fixture. Если approved enablement уже активировал unit — только observe, второго dispatch нет.
2. Сохранить request outcome и current health отдельно. Любой UNKNOWN отменяет clean success-path и запрещает дальнейшие dispatch.
3. Выполнить отдельный admitted STOP после permit removal, получить stopped writer fence и создать Q2 с parent Q1.
4. Повторить full raw+semantic+effect readback. Для `NO_REPEAT_PASS` обязательны:
   - no new schema/occurrence/trigger/cache migration delta относительно Q1;
   - no continued backfill/repair/quarantine или newly opened unaccounted store;
   - no new migration-related route/session rewrite;
   - zero new managed ACK, delivery attempt, resume dispatch, obligation или external effect;
   - только predeclared ordinary lifecycle deltas (process/PID/InvocationID/gateway_state/heartbeat и явно разрешённые runtime records) с exact readback;
   - все Q1 obligations/UNKNOWN/pending resume сохранены.
5. Если ordinary START повторяет migration или создаёт новый effect — `NO_REPEAT_FAIL/HOLD`, без третьего START, rollback или автоматического исправления.

## 6. Runtime completion contract output

Только после independent review RQ0–RQ2 producer может сформировать closed evidence record:

```text
schema=friday.source424.runtime-migration-qualification.v1
target_release_id, target_manifest_sha256, native_receipt_sha256
config_sha256, unit_sha256, runtime_tree_sha256
fixture_sha256, semantic_contract_sha256, sqlite_executable_sha256
source_evidence_sha256, scenario_sha256, control_sha256
RQ0/Q1/Q2 full points and verification/readback SHAs
allowed_write_classes[], allowed_effect_classes[]
completion_predicate=COMPLETE_NO_REPLAY
no_repeat_predicate=NO_NEW_MIGRATION_OR_ACK_DELIVERY_RESUME_OBLIGATION
request_outcomes and current health kept separately
covered_cohorts[], uncovered_cases[], limits[]
live/install/DEV credit=false
```

Raw user/content values, credentials, live absolute paths и secrets не включаются. Это ещё не qualified migration declaration. Declaration producer обязан связать exact contract SHA с migration rows, а independent reviewer — воспроизвести критические joins. Область ограничена тем же release/config/fixture/cohort classes; другое состояние требует собственного обоснования.

## 7. Fail-closed и ресурсы

- Любой unresolved INITIAL/STOP UNKNOWN => no subsequent START, custody сохраняется.
- Любой unexpected effect или missing store/writer => NO REPEAT PASS невозможен; новый case требует нового CONTROL.
- Нет Core315 START, code-only rollback, P0-over-later-point, replay, WAL-R2, restored START или DEV effects.
- Нет automatic cleanup Q0/Q1/Q2; export credential-free evidence, owned-only scratch cleanup и VM Off.
- Предложение для будущего CONTROL: 4 vCPU, dynamic RAM max4 GiB при fresh host-RAM/practical benefit; отдельный window до 90 минут после готовых inputs, без self-extension.

## 8. Критический путь

```text
offline design/code PASS + RMQ scenario/control reviews
  -> owner RMQ CONTROL
  -> RQ0 -> INITIAL -> STOP/Q1/readback
  -> confirmed settled Q1
  -> subsequent START -> STOP/Q2/no-repeat readback
  -> independent RMQ PASS + runtime completion contract
  -> qualified Source424 migration declaration + independent review
  -> exact Integrated/Recovery CONTROL
  -> typed-normal integrated execution and independent PASS
  -> separately admitted DEV legacy handoff evidence/CONTROL
  -> separate Source424 DEV install/acceptance CONTROL
```

До independent RMQ PASS `STOP-MIGRATION-RETURN` и qualified MIGRATE HOLD сохраняются. Этот scenario сам ничего не запускает и не создаёт новых подсистем.
