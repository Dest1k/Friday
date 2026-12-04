# Original Astra — bounded offline native + supported START implementation CONTROL

CONTROL `KIMI-ASTRA-NATIVE-START-OFFLINE-IMPLEMENTATION-20261204-C1`, task `KIMI-OR8-ASTRA-INTEGRATED-CANDIDATE-20261202`, attempt 1, epoch 5.

## Принятое основание

- Exact design `/home/jericho/.cache/FRW-ASTRA-OS-AUTHORITY-START-SOLUTION-1204.fNXU9Zqy/OS-AUTHORITY-START-SOLUTION.md`, SHA `b5bf4d07e516557e5de28249bb2a9d745d6c4119f0fb86a6f8c947c5e341420c`.
- Independent original-Sol PASS `/home/jericho/.cache/FRW-SOL-OS-AUTHORITY-START-REVIEW-1204.yJ26hQis/REVIEW.json`, SHA `e6f483ee237b2f7ccaf37ea8eff48eb38a5888216dec55d15616160f9877fbed`, verdict `PASS_BOUNDED_OFFLINE_IMPLEMENTATION_DESIGN`.
- Native C2 defect/behavior map SHA `498af8798591bf9be77b2233522a47db46f59bc93cc3fe5400c2de8279e34020`.

Все mandatory_control_invariants, named A scope и offline/VM разделение Sol обязательны. Отсутствие функции не STOP. Не расширять в новый manager/trust/evidence/local API. Production paths и Source424 функционал не удалять.

## Изолированные writer roots

- Native A и единая последующая интеграция: `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/A/hermes-agent`.
- Product A: `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/A/product`.
- Exact parent только читать: `/home/jericho/.cache/FRW-RELEASE-NATIVE-CANDIDATE-1204.BlAT53/parent/hermes-agent`.
- Current Friday checkout только читать: `/home/jericho/jericho/Friday_rework`.

Можно изменять только A roots. B/C и agent-45 работают в других copies. Не редактировать B/C файлы из Sol roster. Новые точечные файлы только при concrete reachability и после уведомления Кими в RESULT; никаких двух writers одного path. Соблюдать all applicable AGENTS.

## Что реализовать

1. **Product authority/START.** Existing dispatcher + narrow real root/O/G authority input, separate one-shot ADD/PLACE_EMPTY and pre-START grants, same-EUID file terminal до historical FILE_COMMITTED, separate exact H ownership handoff/layout result, PM only as G (не запускать сейчас), supported system=true preflight/START/observation. Не импортировать/выполнять H от root. No fixture/echo/SHA-only authority. Один stock StartUnit с original D, no retry/fallback/restart, early STOP admitted до START в будущем package. Exact owner actions остаются future, не фабриковать facts.
2. **Scoped system unit.** Existing `generate_systemd_unit(system=True,run_as_user=G)` narrow deterministic variant: User/Group=G, Type=notify/NotifyAccess=main, Restart=no, KillMode=mixed, paired watchdog, 145/90 limits; fixed absolute root `test/link/unlink/sync` ExecStartPre=+ consume P→C before G ExecStart, durable reservation до dispatch. Убрать user@/network/product unintended dependencies, restart75/hooks/enablement/self-refresh. Проверить intentional `%b` несмотря на existing escaping. No root Python/shell helper.
3. **G preclaim через same existing launcher.** До PM/log/DB/listeners/recovery проверить EUID/GID, exact loaded protected unit, MainPID=self, boot/birth/InvocationID/cgroup, bound projection и original D. Route selection fail-closed при missing/invalid projection; argv/env/CREDENTIALS_DIRECTORY сами не authority. Launcher/interpreter/stdlib/preclaim path custody должны быть неподменяемы G с учётом ancestors/rename/mount view. Только после этого existing host→profile locks, predecessor/empty-install claim и strict sentinel. Нет adopt/repair/re-exec/unit refresh/force/attach на этом route. Embedded/other callers не получают чужой ownership.
4. **C2 terminal integration.** Единый STOP owner и D; outer tail consume-only, fatal callbacks request-and-return; actual writer/executor/DB/status/log results до terminal. Late/force/failed/UNKNOWN никогда clean/0/75/restart. Scoped STOP выбирается до marker-writing CLI. Не заявлять physical guest behavior до VM.
5. **B/C interface.** До интеграции сохранить `A-INTERFACES.md` с точными existing attributes/methods и ожидаемыми contracts для accepted-work/producers. Не ждать владельца на инженерные шаги. Кими передаст B/C exact patches позднее; сейчас A только свой scope.

## Offline tests — разрешены сейчас

- Product: существующие `tests/test_friday_release.py`, `tests/test_product_lifecycle.py` и новые focused behavior tests в A copy, используя уже доступный pytest interpreter без установки/сети. Negative pre-effect authority, custody, permit crash/replay/boot/clock, renderer exactness, literal `%b`, no extra activators, no root H import, historical file terminal preservation.
- Native: штатный `scripts/run_tests.sh` из A copy, `HERMES_PYTHON=/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python`, `env -i` и fresh controlled HOME/HERMES_HOME/HERMES_RUNTIME_DIR/TMPDIR. Никакого activate/bare pytest/PM sync. `HERMES_TEST_FILE_RETRIES=0`, `-j 1`. Runner может писать в A copy и controlled `/var/tmp/hermes-pytest-<uid>`, только own scope. PTB absent в этом venv: не выдавать mocks за real Telegram; PTB/tornado bytes подготовлены отдельно, но test environment ещё не допущена.
- Реальные imports и изменённые callers, red-on-parent где тот же test применим. Не запускать native service/Gateway, root/systemd/VM/PM provisioning/model/network/install/START/STOP/SQLite production data. Synthetic temporary SQLite tests внутри existing suite разрешены.
- Удалить из candidate source только собственные generated pycache/test artifacts перед final diff; raw logs хранить отдельно. Pre-existing files не трогать.

## Результат

`A-RESULT.json`, `A-INTERFACES.md`, exact per-file before/after SHA/mode, full diff against exact parent/base product, raw commands/logs, test counts и unresolved facts. New native identity = future content-bound candidate receipt over integrated tree, не новый Git commit и не publication. No actual payload/release/grant. При concrete blocker продолжить независимые части и назвать точный seam; не начинать архитектурный цикл. Original Sol независимо проверит exact integrated bytes поведение; author self-PASS запрещён.
