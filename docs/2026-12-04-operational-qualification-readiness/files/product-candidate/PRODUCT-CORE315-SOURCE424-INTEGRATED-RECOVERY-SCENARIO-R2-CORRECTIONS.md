# Core315 → Source424 integrated/recovery scenario R2 — focused corrections

**Статус:** design corrections после original-Sol HOLD `166b9fc4d2ecb69bb93743fbcee0aad6554f5dea0f073ab4debb8f24214c38b2`; execution authority отсутствует.

**Base:** scenario R1 SHA `609eb15cb2049b22e81b89312bdd744fc75f5577eb564ef3fcbcd8497b0f529b` сохраняется. Эти corrections имеют приоритет над указанными фазами R1. Совместный data contract дополнительно закрыт `PRODUCT-DEFERRED-GATES-JOINT-ADDENDUM-R2.md`. Новых live/VM/DEV/native/integrated/real operations нет.

## 1. Baseline config и actual unit — закрытие F1

1. `release-install` request keys не расширяются произвольным config path. Existing protected deployment context содержит отдельно допущенный `protected_config` source с exact raw SHA, safe projection, owner/custody и allowed stable config roles. Operation grant/deployment SHA связывает этот input.
2. EMPTY по-прежнему относится к managed H/S/J live/data targets и отсутствию прежнего writer/permit/history; protected deployment config не является содержимым EMPTY target. Provider читает config no-follow из protected deployment до J1 и вычисляет `safe_config_projection_sha256` до terminal.
3. J1 explicit write set включает exact stable config roles. Receipt/seal/final tip закрывают safe projection, config bytes, unit и active inventory. Post-terminal config seed запрещён.
4. Baseline CONTROL отдельно допускает actual effective unit load/verify и exact `J/start.permit` path без START. Data-only seed имеет closed relative role inventory+provenance и после него подтверждает unchanged receipt/seal/config/source/CAS/locks/unit.
5. Если protected config input или effective unit не может быть доказан, baseline остаётся HOLD; никакого ручного post-install config/receipt repair.

## 2. Never-exposed source и writer fence — закрытие F2

Для fresh installed, никогда не запускавшегося Core315 не фабрикуется STOPPED_CLEAN. Используется отдельный typed proof:

```text
schema=friday.product.never-exposed-source-proof.v1
instance_id,baseline_op,baseline_attempt
receipt_sha256,seal_sha256,file_final_tip_sha256
committed_inventory_sha256,safe_config_projection_sha256
unit_sha256,manager_epoch,boot_id
no_prior_unit_activation=true,no_prior_process_or_writer=true
no_prior_start_permit=true,current_permit_absent=true
current_no_jobs_no_writers=true
root_lock_CAS_observation_sha256
admission_sha256
```

Порядок I1 для этой ветки:

1. Подтвердить committed baseline terminal и отсутствие любой прежней activation/exposure/writer истории; absent permit читается без unlink и STOP dispatch.
2. Взять actual source writer locks в accepted order и подтвердить roots/CAS/current/unit/manager continuity.
3. Только затем Lifecycle/Recovery формирует `STOPPED_FENCED` с `stop_basis=NEVER_EXPOSED_COMMITTED_ABSENCE` и staged source observation. Это не STOPPED_CLEAN по завершении процесса и не действует для legacy/DEV или когда-либо работавшей установки.
4. Для реально работавшей базы сохраняется порядок `STOPPED_CLEAN → actual writer locks → STOPPED_FENCED → staged observation`.
5. Missing activation-history proof, writer lock или absent-permit evidence => NO P0. Фиктивные STOP/unlink запрещены.

## 3. File terminal → INITIAL return — закрытие F3

1. File phase завершается FINAL_READBACK с absent effective permit, settled writers и exact active+retained/receipt/seal/COMMIT_COMPLETE/final-tip evidence.
2. Original lock снимается только после положительного закрытия всех admitted writer/activation routes. Сохраняется проверяемая continuity этой closed boundary; сам файл locks или два разнесённых snapshot недостаточны.
3. В closed install operation journal после terminal новые return events не дописываются.
4. Новый admitted INITIAL `release-return` повторно связывает terminal/receipt/seal/roots/CAS/stopped absence/unit/P0/IC2 и отсутствие writers/activation.
5. Только затем scoped return branch публикует/fsync/readback `RETURN_INTENT` с `target_write_possible=true`; permit создаётся после этого durable latch. Старый install flock или deadline не переносится.
6. Если полный writer/activation roster не может быть непрерывно закрыт, return остаётся HOLD до permit/START; новых observers не добавляется.

## 4. MIGRATE и P1 completion — закрытие F4

1. До J1 selected MIGRATE edge связывает `runtime_completion_contract_sha256`, effect rule и `projection_spec/pre/post_projection_sha256` по joint addendum R2. Pre-P0 StoreProjectionValue обязан совпасть.
2. Current INITIAL READY сохраняется только как `migration_state=AWAITING_P1`; он не является migration PASS.
3. Новая P1 operation сначала сверяет exact INITIAL permit SHA, RETURN_INTENT, target receipt/terminal и write latch. Durable P1 lifecycle intent предшествует permit removal.
4. Permit absence+parent fsync/readback и effective unit gate подтверждаются до settlement/STOP. Затем clean STOP, actual writer fence, copy/seal/readback. Never-exposed basis здесь неприменим.
5. `writer_exposure_reconciled_sha256` закрывает INITIAL permit SHA, P1 intent SHA, absence readback и same-cut stopped/writer-exclusion proof на той же target lineage.
6. Protected G3/G4 P1 path создаёт `VerifiedRuntimeCompletion` по joint addendum R2: original decision, target terminal, INITIAL return/latch/permit, P0/P1 full refs, actual post projection, runtime completion/no-repeat и writer reconciliation.
7. Migration PASS требует actual StoreProjectionValue=post expectation и полный completion/effect proof. Missing/mismatch сохраняет P1/raw/UNKNOWN и HOLD. Stopped restore/readback не требует AFTER_P1 dispatch и не очищает migration HOLD.

## 5. Phase budgets и verified Off — закрытие F5

Exact integrated CONTROL обязан закрепить под одним `hard_end`:

```text
preflight_deadline
p0_complete_deadline
latest_j1_effect
latest_initial_start
latest_p1_stop
latest_restore_effect
evidence_export_deadline
owned_cleanup_deadline
off_deadline
hard_end
```

- Перед J1/exposure, INITIAL START, P1 STOP и restore effect проверяется, что оставшегося времени достаточно для этой фазы **и** заранее зарезервированных P1/STOP, export, owned cleanup и Off.
- Недостаток budget запрещает новый effect. После cutoff допустимы только заранее перечисленные read-only reconcile/evidence preservation действия; cleanup/Off не подразумеваются, если их допуск/время исчерпаны.
- При исчерпании окна фиксируются фактические VM/unit/writer/custody states и HOLD, без самозакрывающегося cleanup или нового dispatch.
- Evidence export имеет exact byte/member/deadline bound и external readback. Off подтверждается host readback `State=Off`, `MemoryAssigned=0` после no-writer/no-job evidence; одна команда poweroff не является доказательством.
- 120 минут остаётся proposal до final phase-budget review. Baseline и RMQ имеют собственные windows и не используют integrated reserves.

## 6. Дополнительные prerequisites перед CONTROL

1. Independent RMQ PASS на заранее pinned native RMQSubject, затем qualified Source424 migration declaration/final family; future manifest cycle запрещён.
2. Exact product build→payload receipts и typed family records; старые source/OR7 receipts не переименовываются.
3. Future owner CONTROL утверждает one-shot `SYNTHETIC_FRW_OR8_QUAL_ONLY` roster: owner issuer, named VM operator, producer и independent non-author reviewer с проверяемыми identity/custody refs. Это не standing trust и не разрешение само по себе.
4. Final code/design/config/unit/writer/SQLite/fixture/projection pins и отдельные internal+external reviews точного CONTROL SHA остаются обязательными.

Остальные R1 порядок, SOURCE/CUSTODY/RESTORE isolation, release-byte retrievability, normal-versus-legacy credit, P0/P1/no-replay/post-write rollback ban и VM Off сохраняются. Эти corrections ничего не запускают.
