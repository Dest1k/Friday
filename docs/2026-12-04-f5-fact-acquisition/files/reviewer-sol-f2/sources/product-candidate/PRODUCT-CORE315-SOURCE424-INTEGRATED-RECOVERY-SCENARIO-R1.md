# Product candidate — Core315 → Source424 protected-A integrated/recovery scenario R1

**Статус:** offline design draft; exact pins, independent reviews и owner CONTROL отсутствуют. Это не разрешение на VM/native/integrated/real capture/restore/install execution.
**Контур:** существующая `FRW-OR8-QUAL`, только credential-free synthetic identities/data. OR7, historical receipts/journals/CAS и остановленные B8/IC5 implementations не используются и не изменяются.

## 1. Минимальный результат

Один sequential typed normal-source case должен доказать:

1. stopped exact Core315 synthetic baseline и полный P0 до любого Source424 H/stage/retire exposure;
2. IC2 ALLOW для exact qualified directional Core315→Source424 transition, включая необходимую native-startup MIGRATE ветку;
3. J1, whole-role placement, receipt/seal/COMMIT_COMPLETE и durable `target_write_possible` до permit;
4. один ordinary Source424 START с current READY, без старого causal job↔first-invocation контракта;
5. отдельный P1 после STOP и всех возможных writes/UNKNOWN;
6. полный restore P1 на fresh filesystem после отключения source filesystem, fresh genesis/current/locks/CAS, raw+semantic readback и no replay;
7. exported credential-free evidence, owned-only cleanup и VM `Off`.

В success-path нет Core315 START, Source424 repeated START/STOP, restored-copy START, DEV/promotion, real users/credentials, workers/LLM, Telegram/external delivery, WAL-R2 или physical host power-loss test. Seeded UNKNOWN и pending-resume records обязаны сохраниться. Фактический RESPONSE_UNKNOWN сохраняется отдельно и никогда не разрешает blind retry; намеренно терять STOP response в этом minimal case не требуется.

Tagged `LEGACY_SOURCE_BINDING`, staged/final legacy joins и legacy P0→typed P1 обязательны в focused offline tests, но legacy-source integrated прогон не входит в этот CONTROL. Поскольку текущая DEV установка является legacy, отдельный legacy integrated CONTROL или иное самостоятельно обоснованное и независимо принятое доказательство остаётся обязательным до DEV handoff; normal integrated PASS его не заменяет. P0 restore также не входит: после существования P1 выбор P0 допускает только `INSPECTION_ONLY` при отдельном допуске.

## 2. Prerequisites до integrated CONTROL

### 2.1 Accepted inputs без повторной квалификации

- Core315 native tree: staged `/home/frw/frw-or8-candidate/inputs/core315/native/CORE315-NATIVE`, manifest SHA `04a5f2cc1cd69bb0b0ad8162b5fe585d291d1f4f4a9774c2f26f02bc1ba9656e`, receipt SHA `3b4e232ec0a5402e2b551b2059fedf9d4deeba516e5d7371a0ce8e3d8bf4a1ba`; 17 931 files уже приняты и прочитаны.
- Core315 project 712 roles: `inputs/core315/project`, canonical map `629bb2cc6641cf66c302bf179bb828dcc6bec6dbf3ebcf4bbe49156a40bf578b`.
- Source424 protected-A identity: commit `052d49ddcd0e796012dc6f0fa73ca1ac8f975b9f`, native receipt `0e3c9d551c410b384a75b9a19a63b6d822966d7bade83c4d528f7aa91fbf83c4`, project map `095946a08f8a31ff4729b049f4723a527f5255e081df0eab6c10a375067db65e`, 930 roles и 35 retained private variants. OR7 A остаётся historical byte/source reference, не product installer или whole-package identity.
- Locked CPython 3.14.7: binary SHA `8dfa9757a52b9c3edf1dedaaa2a7a8c40ea4beb058f20e90bdd47b48f3b1b176`, tree SHA `c344cc17073eb174e6abbc0f749941375477d1b85ab61db08d27559f303bc7e9`, builtin SQLite 3.53.1; accepted 66+4 base dependency closure. Системный Python/SQLite не подменяет target runtime.
- Synthetic data: `IC2-SYNTHETIC-FIXTURE.tar` SHA `8f2e79166030b9e73bc794c86df872d1bafa98f3915ca9a0c253a7e85a1ce065`, descriptor `8cb63b4df6b23e0f8ee9854d51be04eb7c11f18cfef03e1e94b8b486e1fae05f`, no-replay fixture `61d1154e42ce174d2c56d923450316a0eb1cae44aacf918ef100a233a156c1d7` и staged SEEDS/ORACLE evidence.
- Staging R3 SHA `e74db56fb7cea36feda854a585d00b4f3b29844c852c6faa02386ed4eb1ac81a`; accepted native/project bytes повторно не квалифицируются. На execution boot выполняется только полный custody rebind R1+R2+R3.

### 2.2 Новые exact packages

До reviewable CONTROL должны быть подготовлены и независимо приняты:

- final product source SHA set для Metadata G2, Recovery G3/G4, installer/lifecycle integration;
- Core315 reference release и Source424 protected-A product release: opaque IDs, final manifests, detached admissions, exact native/project/runtime/provenance roster;
- qualified declarations с DECLARED current store generations, historical UNKNOWN без invented values, producer+independent PASS и exact per-store WRITE/MIGRATE edges;
- native-startup migration declaration и fixed expected semantic projections, без нового migration runner;
- stopped typed Core315 baseline package: штатный product fresh-install с настоящим COMMITTED runtime receipt/current/seal/CAS/locks и последующим admitted synthetic fixture seed, без Core315 START;
- legacy baseline fixture только для offline branch: exact native/source/project/variant/runtime/unit evidence и marker-as-evidence, без fake COMMITTED receipt;
- tagged observed-format/final-manifest/seal, P0/P1 fixtures, restore target/effect admissions и expected no-replay oracle;
- final unit digest, single permit path `J/start.permit`, writer roster, scratch layout и allowed-write inventory;
- exact approved SQLite executable/contract. Runtime version и executable SHA не выбираются молча во время execution.

Current Core315/Source424 DRAFT declarations SHA `e9587e75a1610a7ddf5d8d32648658b8e9c77eca39d81aaaa7ada9ce8a6831e1` и `a03c3a3c7f2ea1f67e0b494a04b8956712a9039a96da4d1171c6d0b36c13e671` не дают qualification/generation credit.

### 2.3 Отдельный baseline допуск

R3 прямо фиксирует `stopped_physical_baseline=NOT_QUALIFIED`. Поэтому до integrated case нужен отдельно подписанный **Baseline Materialization CONTROL** на штатный product `release-add` + fresh `release-install` exact Core315 release в empty owned SOURCE, публикацию typed receipt/seal/current/CAS/locks, затем admitted synthetic fixture seed и stopped readback. Финальный synthetic config задаётся входом fresh install; post-install seed затрагивает только declared data/workspace/cache/route/effect roles и не перезаписывает config/source/project/install/receipt/seal/CAS/locks/unit. Никакого ручного source/pin/CAS/receipt редактирования или превращения typed install в legacy. Изменение config после terminal требует новой допущенной baseline операции, а не правки receipt. CONTROL не разрешает Core315 START, Source424 exposure, P0/P1 или update.

Альтернатива — владелец отдельно утверждает composite package с явно самостоятельными baseline и integrated/recovery admissions и раздельными verdicts. Молчаливо считать baseline существующим запрещено.

## 3. Filesystem и ресурсы

Предлагается один owned scratch VHDX с тремя непересекающимися filesystems:

- `SOURCE`: весь synthetic `H/S/J`, stable data, release store, local receipt/journal/locks/permit и unit-related product state;
- `CUSTODY`: P0, P1, verification и protected evidence;
- `RESTORE`: изначально empty non-exposed fresh filesystem для восстановления после отключения `SOURCE`.

Pinned inputs остаются на guest root read-only по custody. `CUSTODY` не находится на `SOURCE`, поэтому отключение source filesystem не удаляет точки восстановления. Restore не выполняется поверх source или в каталог на той же FS. Никаких host shares, production mounts, forwarded sockets или automatic reset/expansion.

Будущий resource pin: 4 vCPU, dynamic RAM min 512 MiB / startup 1 GiB / max 4 GiB. Это ceiling для hashing/copy+Gateway+SQLite case, применяется только после fresh host free-RAM readback и подтверждения практической пользы. Иначе CONTROL заранее фиксирует меньшие достаточные ресурсы; improvisation запрещена. VM при простое `Off`.

Оценка integrated window после готового baseline — 90 минут, proposed CONTROL window 120 минут с 30-минутным reserve. Baseline materialization оценивается и допускается отдельно. По `hard_end` новых dispatch/effects нет: только read-only reconcile и evidence preservation.

## 4. Ациклический порядок

### I0 — execution-boot preflight

1. Подтвердить exact CONTROL/review SHA, VM identity, resource pin, same boot и отсутствие предыдущего unresolved attempt.
2. Сверить полный staged inventory/custody, source/target releases, qualified declarations, unit/writer roster, SQLite executable и scratch filesystems.
3. Проверить `SOURCE` stopped, `CUSTODY` доступен, `RESTORE` empty/non-exposed, нет unit jobs/writers/sockets/activators и внешних каналов.
4. Source424 `release-add` и `release-verify` допускаются только в immutable S без H/stage/retire/data exposure; любой выход за этот write set => HOLD.

### I1 — J0 и STOPPED_FENCED

1. Взять stable admission и опубликовать/fsync/readback J0 `LIFECYCLE_INTENT` до permit/STOP/custody effects.
2. J0 связывает instance/op/attempt/boot/manager epoch, clocks/deadline, source/unit/permit preimages, roots/locks/CAS, complete writer roster, allowed lifecycle+custody effects и пустой H/stage/retire write set.
3. Удалить `J/start.permit`, fsync/readback. Для уже stopped baseline STOP dispatch не нужен; если требуется — не более одного.
4. Получить `STOPPED_FENCED`, затем в accepted order взять actual source writer locks и удерживать один coordination context. JSON-as-lock, second flock или release/reacquire => HOLD.
5. Опубликовать staged `source_observation_id/cut_id`, non-null current/root/lock/CAS, roster и first readback digest. До этой записи копирование запрещено.

### I2 — P0 и IC2

1. Скопировать полный layout/presence/absence inventory, все DB main/WAL/SHM/sidecars, workspaces/caches/artifacts, sessions/routes/obligations/ACK/attempts/UNKNOWN/pending resume, config/install/generation evidence, `gateway_state.json`, release/journal/unit history и protected descriptors. Все selected/retained/journal-referenced immutable release bytes должны быть в archive либо в exact content-addressed CUSTODY copies с полным manifest join и retrievability proof; ссылки только на старый S недостаточны.
2. SQLite открывается только на detached protected copies exact approved executable и fixed projections. Source bytes/identity/mode/size/atime/mtime/ctime сверяются до/после. Нет arbitrary SQL, checkpoint, regeneration или main-only PASS.
3. Повторить full source observation. В primary normal ветке raw `metadata/runtime-install-receipt.json` обязан совпасть с canonical COMMITTED J receipt и durable physical proof; legacy member отсутствует. Для отдельно тестируемой offline legacy ветки canonical binding завершается только после second readback и не содержит future observed/final/archive/seal/IC2 digest.
4. Seal P0 и выполнить full fresh-process retrievability/semantic verification в том же held context. Format-only verify не является VerifiedP0.
5. Передать Metadata exact source/target release+manifest+declaration, op/attempt/cut, полный P0 reference и per-store observed source bindings. Target generation берётся из qualified target declaration.
6. ALLOW обязан выбрать unambiguous per-store WRITE или MIGRATE edges с известными preconditions и expected projections. Unknown current generation, incomplete P0, missing edge/projection или mixed wire => HOLD до J1.

### I3 — J1 и FILE_COMMITTED

1. Опубликовать durable J1 `PREPLACEMENT_INTENT` со ссылкой на terminal J0, complete P0+IC2 decision, initial presence/absence roster, held locks и исчерпывающим write set.
2. Выполнить journaled stage/retire/place только после J1, сохраняя stable data и любые historical markers как evidence.
3. Проверить active+retained composition и target declaration/artifact family. Затем receipt → seal → COMMIT_COMPLETE → final-tip readback. Без последнего нет `FILE_COMMITTED`.
4. До permit или иной target-writer границы отдельно fsync/readback `target_write_possible` с target receipt/seal/commit tip. С этого момента любой partial/lost START считается possible Source424 write.

### I4 — ordinary return

1. Отдельным return decision проверить committed target, fresh physical readback и latch, затем атомарно опубликовать permit.
2. Выполнить не более один stock `systemctl --user start`; если approved activation уже запустила unit, второй START не посылать.
3. Принять только current healthy instance через stock manager readbacks и existing `hermes gateway status`: expected UID/home/release/runtime/profiles/adapters, heartbeat age 0–60 с, затем IDLE. `READY=1` без product health недостаточно. Зафиксировать actual RSS/cgroup memory/OOM и writes только в заранее объявленных STARTUP/HEALTH классах; отдельного observer не создавать.
4. Не требовать monitor, D02, NRestarts=0 или job↔first-invocation proof. `START_RESPONSE_UNKNOWN` сохраняется отдельно и не разрешает retry/restart даже при последующем READY.

### I5 — P1

1. Начать новый recovery/lifecycle operation; исходный J0/J1 не переиспользовать. Удалить permit и выполнить один ordinary STOP.
2. При RESPONSE_UNKNOWN только read-only reconcile; второй STOP запрещён. Без stopped writer exclusion возможна лишь raw custody, не clean P1/semantic PASS.
3. Создать P1 с новыми point/operation IDs, `parent_p0=P0`, typed Source424 target receipt+seal и всеми post-P0 rows/artifacts/obligations/ACK/attempts/UNKNOWN/pending resume.
4. Verify P1 независимо от writer; P0 остаётся sealed и неизменным.

### I6 — fresh-filesystem restore/readback

1. После no-job/no-writer readback отключить `SOURCE`; не удалять/reset его bytes. `CUSTODY` остаётся доступен, `RESTORE` пуст и non-exposed.
2. Использовать selected P1, exact target admission и effect admission `SEALED_P1_PRESENT` с полной reconciliation и `restore_mode=STOPPED_FULL`. При уже отключённом SOURCE сначала доказать retrievability всех selected/retained/journal-referenced release bytes из archive/CUSTODY; любая зависимость от старого S => HOLD.
3. Восстановить payload/history, создать fresh install/genesis/current/locks/CAS с `previous=null`; historical receipts/journals/CAS остаются byte-preserved evidence, не live rollback edge.
4. До SQLite выполнить whole raw inventory, internal/external provenance, target/root/genesis/CAS/locks и closure joins.
5. На detached copies проверить fixed semantic projections: latest committed data, occurrence/cache, artifacts, routes/sessions, obligations/attempts/ACK/receipts, delivered/uncertain/turn-owned UNKNOWN и pending resume.
6. Для MIGRATE отдельно сравнить фактическую P1 target projection с qualified target declaration и expected projections выбранных edges. Равенство только sealed P1 observation доказывает сохранность, но не правильность миграции; mismatch => operational HOLD, P1 сохраняется, Core315 rollback/START запрещён.
7. PASS требует `gateway_state_byte_exact=true`, `unknown_classes_preserved=true`, нулевых new delivery/ACK/resume/obligation и `start_eligible=false`. Restored copy не запускать.

### I7 — evidence и Off

1. Экспортировать credential-free evidence за пределы guest-writable active/scratch disks до poweroff.
2. Удалять только owned SQLite/readback scratch после durable results. P0/P1, restore custody и pinned inputs автоматически не удалять.
3. Unmount/non-expose owned scratch после no-job/no-writer readback; VM штатно `Off`. Reset не входит в CONTROL.
4. Non-author execution reviewer сопоставляет effects/readbacks с exact CONTROL. Author output не является integrated PASS.

## 5. Fail-closed ветки

- До P0/IC2: `NO_P0_NO_EXPOSURE`; нет J1, placement, permit или START.
- Потеря lock/CAS/readback/writer continuity: `HOLD_UNKNOWN`, никакого replay.
- Incomplete receipt/seal/COMMIT_COMPLETE/final tip: нет FILE_COMMITTED/latch/permit.
- Любой possible Source424 write: обязателен новый P1; P0-over-P1 и code-only Core315 rollback/START запрещены.
- ACTIVE_NOT_READY или RESPONSE_UNKNOWN: read-only diagnosis, никакого нового START/STOP/RESTART за прежнюю попытку.
- UNKNOWN physical cut: только raw custody; clean P1 и semantic restore PASS запрещены.
- UNKNOWN later effects: restore отказывает до payload effect. Post-effect restore failure сохраняет owned target без overlay/retry/delete.
- Overall operational PASS недопустим при unresolved current UNKNOWN, даже если последующий custody/readback успешен.

## 6. Dependency DAG

```text
accepted code + qualified releases/declarations + admitted stopped baseline
  -> execution-boot preflight
  -> J0
  -> permit removal / STOP / writer fence
  -> staged source observation
  -> raw+semantic protected copy
  -> second observation / final source-binding join
  -> P0 seal + full verify
  -> IC2 ALLOW
  -> J1
  -> placement
  -> receipt/seal/COMMIT_COMPLETE/final-tip
  -> target_write_possible latch
  -> permit
  -> ordinary START/current READY
  -> new P1 lifecycle intent + permit removal + STOP/fence
  -> P1(parent=P0)+verify
  -> source filesystem offline + target/effect admissions
  -> fresh-filesystem restore
  -> raw+semantic readback/no-replay
  -> evidence export/owned cleanup/Off
```

Source binding не ссылается на будущий P0 manifest; P0 не ссылается на J1; target receipt не требуется для source P0; P1 ссылается на уже sealed P0; restored genesis `previous=null` не создаёт rollback edge. Циклических prerequisites нет.

## 7. Что остаётся до exact CONTROL

1. Joint original-Sol design PASS и ограниченная offline реализация/независимые code reviews.
2. Exact final source/test SHAs и combined offline PASS на deliverable.
3. Qualified release/declaration/migration packages и tagged fixtures с independent acceptance.
4. Exact baseline package и отдельный baseline admission.
5. Final unit/writer/permit/latch integration, SQLite executable pin, scratch sizing и allowed-write inventory.
6. Независимый review заполненного scenario и двух раздельных CONTROL: Baseline Materialization и Integrated/Recovery/Data-Custody.

Девять legacy installer regressions остаются `NOT_RUN` по установленному внешнему blocker: matching authorized Hermes import composition и original pinned fixture/`cli_guard.py` недоступны. Поиск/substitute fixtures не повторяются. Это ограничение не заменяется новыми product tests.

До явного owner подписания exact reviewed CONTROL все операции `NOT_EXECUTED`; live/native/integrated/real capture/restore/install authority отсутствует. P0/P1, no-replay, UNKNOWN и post-Source424-write code-only rollback ban сохраняются.
