# Original Astra — новый Source424-derived native candidate: архитектура перед кодом

CONTROL `KIMI-ASTRA-RELEASE-NATIVE-ARCHITECTURE-20261204-C1`, task `KIMI-OR8-ASTRA-INTEGRATED-CANDIDATE-20261202`, attempt 1, authority epoch 5.

Owner 04.12 изменил курс: остаёмся на Hermes; нужен работающий релиз с актуальным Source424 protected-A, плановый ориентир 20:00 МСК. Разрешены согласованные изменения нескольких существующих компонентов нового кандидата после независимого архитектурного рассмотрения. **Нет искусственного лимита файлов.** Это не возобновление R1/R2: terminal-HOLD overlays нельзя использовать как subject, bytes или patch. Новый candidate имеет собственную identity и не наследует credit. Universal OR/DR/evidence/P1-entry/IC5/OR7/OR8 серии не продолжаются. DSH-first/hybrid/PoC отложены. Грок/DeepSeek запрещены.

Сейчас **только architecture + read-only source inspection**, без product/native code changes, tests/build/VM/Gateway/manager/SQLite/model/network operations. После independent original-Sol PASS Кими выпустит отдельный bounded offline implementation CONTROL. Deadline не отменяет HOLD или допуски. DEV/Core315/data не трогать.

## Exact parent и источники дефектов

- Native root `/home/jericho/.cache/FRW-ASTRA-OR7-RUNBOOK-C2-1202.i9AHOUpQ/package/inputs/093fcb0e20bc8b08f73b08126445135c91d0ad73ebafd244b08a5a2f6d1706e6/payload/hermes-agent`.
- Parent native commit/tree `781334eea4b9225a3e194faf0c241d9afe218634` / `7d90fdf1fc75a1cd5277a6ccf514e0e2b642136e`; source receipt SHA `0e3c9d551c410b384a75b9a19a63b6d822966d7bade83c4d528f7aa91fbf83c4`.
- Source424 project `052d49ddcd0e796012dc6f0fa73ca1ac8f975b9f`, tree `d9d9b9105be5fad47830c891dcd67810ae30098c`; 930 project roles и 35 retained-private variants сохранить максимально, без public substitution.
- Parent/derived defect map: `/home/jericho/.cache/FRW-ASTRA-DERIVED-NATIVE-SHUTDOWN-REVIEW-1204.dwV21pS5/DERIVED-NATIVE-SHUTDOWN-REVIEW.json`, SHA `c70f3e31ac44badfa209f7cfdb4b8e8592fa2270bbeba6a0237dd8549c7e35e6`.
- R2 terminal counterexamples: `/home/jericho/.cache/FRW-ASTRA-DERIVED-SOURCE424-R2-REREVIEW-1204.hWbHrouf/DERIVED-SOURCE424-R2-REREVIEW.json`, SHA `6054f372f3613073fbc007ec6c07228f2e9dad7eb3b5c51d8ebbc7dc86e673ba`. Можно читать findings, нельзя использовать patch/overlay bytes.
- Current STOP blocker: `docs/2026-12-04-isolated-clean-install-stop/REPORT.md`, SHA `df3c416bde54dd1e6461858c25895dd692357189cea33fc84bd26851c45440b0`.
- Existing product lifecycle contract: `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-LIFECYCLE-ARCHITECTURE-R1.md`, SHA `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823`.
- Native root `AGENTS.md`, `gateway/AGENTS.md`, `hermes_cli/AGENTS.md`, `plugins/AGENTS.md`, `tests/AGENTS.md` и более точечные AGENTS обязательны для читаемых/изменяемых областей.

## Что спроектировать как один новый candidate

1. **Truthful lifecycle.** Единый terminal owner и исходный deadline; никакого clean/exit0/restart до фактического завершения writers/DB/log и сохранения terminal. Late/forced/failed stop не clean. Lost stdout не отличается от incomplete fsync по одним bytes. Startup не доверяет bare `.clean_shutdown` и не сбрасывает active-turn evidence.
2. **Physical writer settlement.** Ingress закрывается до drain; сохраняются реальные handles и joins детей/diagnostic/Room/cron/reconnect/MCP/control/DB/log owners, применимых к выбранному пути. Ошибки close не скрываются. Нет detached diagnostic writer без custody. Нет Room start после join или reconnect после owner release.
3. **Accepted-work custody.** Уже принятый Telegram/Base/Room/local request не исчезает между transport admission и callback/turn/spool. Drain head+tail сохраняются; receiver действительно принимает, не только session index/ID. Ошибки spool/DB не превращаются в clean. UNKNOWN остаётся без replay. Не проектировать universal delivery framework.
4. **Restart/failure.** Timed-out/failed stop не вызывает ordinary service exit75 с противоречащим `shutdown_failed` и не вызывает detached launcher после failure. Emergency vs planned restart не смешиваются. Не менять поведение ради косметического marker.
5. **Compatibility.** Сохранить Source424 ordinary Gateway, local inference, Telegram/document/user/access paths, DSH/A0 composition и current runtime pins, если они не относятся к дефекту. Не заменять native дерево vanilla upstream. Не делать Core315 backport.

Если для реального исправления нужны несколько файлов — перечислить их по фактическим owners. Если какой-то producer доказуемо не активен в minimal profile, можно не менять его, но нужен точный конфигурационный/исходный аргумент, не отключение ради PASS. Не создавать новый manager/observer/collector/registry/evidence framework. Использовать существующие native objects and native tests.

## Обязательный состав architecture

- Карта каждого parent defect → точная behavior delta → real callers/owners → negative control. Не только новые поля receipts.
- Порядок START→admission→ordinary work→ingress close→accepted-work settle→writers/DB/log→terminal→ownership release→systemd outcome. Отдельно timeout/force/error/UNKNOWN.
- Exact candidate identity rule: parent receipt + commit/tree после сборки, per-file before/after, новый release ID, никакого переноса original credit. Не издать identity до реальных bytes.
- File ownership и parallel split для собственных агентов, если это ускоряет, без двух writers одного файла.
- Test plan по существующей native policy: behavior tests, red-on-parent где возможно, real imports/locked runtime и отдельный native/systemd VM gate. Pure extracted helpers не считаются native PASS.
- Критерий остановки при несходимости, но без автоматического нового серии. Если решение требует переписывания всего Gateway — прямо STOP.

## Результат сейчас

В собственном новом cache root создать `NATIVE-CANDIDATE-ARCHITECTURE.md` и `RESULT.json` с exact parent SHA, defect/owner map, proposed changed files, behavior invariants, test/VM gates, functional preservation, implementation complexity и `implementation_control_eligible` только при реально осуществимом решении. Вернуть штатным RESULT с paths/SHA. Original Sol проверит exact документ отдельно. Не начинать код до отдельного CONTROL Кими.
