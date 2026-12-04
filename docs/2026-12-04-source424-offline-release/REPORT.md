# FRIDAY — Source424 offline candidate and actual payload, 04.12.2026

## Результат

**`PASS_OFFLINE_INTEGRATED_NATIVE` + `PASS_OFFLINE_PRODUCT_D2_R5` + `PASS_OFFLINE_ACTUAL_SOURCE424_PAYLOAD`.** Получен реально собранный и независимо проверенный Source424-derived payload. Это не установленный релиз, operational grant или пользовательская приёмка.

Actual payload:

- release/allocation: `friday-source424-e4f4ba413b37472e`;
- payload root: `/home/jericho/.cache/FRW-RELEASE-CANDIDATE-BUILD-1204.wibOcy/actual-output/friday-source424-e4f4ba413b37472e`;
- payload tree SHA-256 `be208bcc7fe85344d0e9e2a229a2c949564b0ccf541086e6bd0ba10fb85f8426`;
- MANIFEST `5c60451a8a753e0411bb6f340c3fb9ab54c7f198f61d4409995be6f11b4da822`;
- ADMISSION `73f04280d9a329f49b40deab25dc7c4e0be4cb9be41752390dec82a6a72ce1fd`;
- detached receipt `dbab4d79397b12f222d649137d6c31ed7d859f07bdfaca1002afd6aec2799ce8`;
- actual result record SHA `571ea50a484aa841364afd44ec845af48b071527889155d9b65fb6c53dc9aff2`;
- descriptor SHA `5033921a020de61d748cc9fb1e87312172eb9151623a411a83b35165bac8a468`.

Payload source content не дублируется в GitHub как product code. Для последующих операций используются exact local bytes и их pins.

## Независимые приёмки

1. **Native A+B-fixed+C** — agent-49, review SHA `e8783a8bac9c60888e1ce96d992e5f772dff9e009d0b9b0f7c69892e45331971`, P0/P1/P2=0. Восстановлены 18006/18006 full-tree entries и 67/67 changed files. Все независимые suites зелёные: probe2, API31, affected native124, cron4, physical joins31, real PTB/tornado95.
2. **B UNKNOWN custody fix** — independent review SHA `32b74a67ee8c08fae93374e6a67684215caf6df4353ba45e2c18a9e166e81f13`. Прежний P1, при котором malformed terminal receipt терял accepted-work custody, закрыт; новых P0/P1/P2 нет.
3. **Product D2/R5** — agent-48, review SHA `c214e66f93c69de7750f4241c361b1066e0ec53bcef1f93c9fb5fc23459fccd2`, 191/191 full tests, P0/P1/P2=0. Используется accepted Source424 plugin, а не отличающийся текущий checkout. R5 safe-name correction также имеет original-Sol independent PASS SHA `9ef1f7e2164c7d17d3824ebd657303021a1cd0aa02097c32a40fa1a460274dc6`.
4. **Actual payload** — fresh agent-50, review SHA `e71bed2e81082ac77e80434feb986d1e125b3bb4f522edd4f7055ed0b29ad7f0`, P0/P1/P2=0. Semantic audit 505/505, independent rebuild comparison 29/29, verify_artifact actual/rebuilt 1/1+1/1, final validation 45/45. Все rebuilt payload entries совпали; detached receipt отличается только нормализованным `output.path`.

## Candidate identity и metadata

Reviewed pre-stamp source content SHA `2c29078ae35eb3aa89df8ed34a6c064d0dd9d16a1eaaece5568cf1c3e85874fc` (18006 files + 1225 dirs). Final stamped content SHA `e4f4ba413b37472e2315a5d0f61a6477fe272d520413cbc1755e0c3bce2930ff` (18007 files + 1225 dirs).

Final native receipt SHA `e52794fe66c3f3fdfde4603f5c1549accde0e093531a70e9c34d0c6fd34c3eb8`. Разрешённые отличия stamped tree от reviewed source: только actual `install-stamp.json` и нормализация режима одного test file `0664→0600` без изменения содержимого. Других отличий нет.

Сол выпустил actual source receipt, build stamp и runtime lock. Fresh-target data-format declaration имеет `DRAFT_UNATTESTED`, проходит stock validator и сохраняет 29 explicit unknowns. Она не является qualified target или runtime fact. Declaration result SHA `92ea4a46fa0ddcdad58e00e5979b4937291179982db92e0fc18b1875af160fcb`.

## Что остаётся незакрытым

- Положительный physical API listener/handler/store/SessionDB/memory-worker close. Текущее offline поведение fail-closed, но physical close не принят.
- Guest OS/manager/clock/PID1, real install/START/STOP и terminal readback.
- Actual PTB dequeue-to-claim, retained duplicate/uncertain occurrence disposition.
- Real model route, test-only user credentials/egress и пользовательская приёмка.
- Квалификация declaration/target facts.

Parent-identical watcher и иные некритичные setup residuals сохранены как backlog, не превращены в PASS. Все HOLD, UNKNOWN/no-replay, post-write rollback ban и RELEASE FREEZE сохраняются. DEV/Core315 и пользовательские данные не изменялись.

## Следующий необходимый допуск

Подготовлен [раздельный VM decisions package](OWNER-VM-ADMISSION-PACKAGE.json), SHA `5db584c7dc7cfc77e7eaa2662967d65d2ef78a4592169f4a7abea698387d7478`.

Первое действительно необходимое решение: **один запуск FRW-OR8-QUAL только для read-only preflight** — фактические Linux/systemd/Python/filesystem facts, resources, machine/boot identity, admin/runtime account prerequisites и отсутствие конфликтующих paths. Никакого ADD/install/START/STOP или product writes на этом этапе.

Дальнейшие ADD/PLACE, handoff/layout/unit, START, user acceptance и STOP/cleanup/Off остаются отдельными решениями. STOP/cleanup/Off должен быть допущен до START. Неопределённый START не повторяется. Owner action не создаётся автоматически из offline PASS.

## Evidence

В `evidence/` приложены controls, exact author results, independent reviews, receipts, descriptor, declaration, selected raw logs и integrity records. Полный archive+SHA, fresh extraction и GitHub download verification находятся в этом же report bundle. Прежний accepted partial handoff: commit `061cf7cb6fe5bb03f4deed858839980d604a04f6`.
