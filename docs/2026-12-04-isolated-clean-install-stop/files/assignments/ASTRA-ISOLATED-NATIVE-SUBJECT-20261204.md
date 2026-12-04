# Original Astra — один subject для изолированной новой Пятницы

CONTROL `KIMI-ASTRA-ISOLATED-NATIVE-SUBJECT-20261204-C1`, task `KIMI-OR8-ASTRA-INTEGRATED-CANDIDATE-20261202`, attempt 1, authority epoch 5.

Новая цель владельца: одна новая Пятница в существующей FRW-OR8-QUAL, только clean install + synthetic/test-only данные, штатный START, адресная пользовательская функция и безопасный STOP. Existing DEV/Core315 и её данные не трогать. Максимально сохранить Source424 protected-A. Не переносить исторические данные, не строить universal installer/DR/evidence architecture, не продолжать R1/R2 или их третий patch. Грока и DeepSeek не привлекать.

Это первый ограниченный этап: установить существующий пригодный native subject либо технически обоснованное минимальное самостоятельное продуктовое исправление конкретных parent-дефектов. Не писать код, не запускать тесты/native/VM/manager/SQLite/network к Friday, не проводить общий аудит. Разрешён только адресный read-only source/upstream inspection. Если основания нет — STOP без нового архитектурного цикла.

## Уже установленные входы

- Source424 protected-A static roster: `analysis/2026-12-01-operational-reliability/product-candidate/build-inputs/SOURCE424-STATIC-BUILD-INPUT-ROSTER-R1.json`, SHA `5986138070ba3f28b7b3ea60f78df3298f142a3dd8ae20081d14dd8505496e4a`.
- Source424 native root: `/home/jericho/.cache/FRW-ASTRA-OR7-RUNBOOK-C2-1202.i9AHOUpQ/package/inputs/093fcb0e20bc8b08f73b08126445135c91d0ad73ebafd244b08a5a2f6d1706e6/payload/hermes-agent`; upstream commit `781334eea4b9225a3e194faf0c241d9afe218634`, base tree `7d90fdf1fc75a1cd5277a6ccf514e0e2b642136e`, source receipt `0e3c9d551c410b384a75b9a19a63b6d822966d7bade83c4d528f7aa91fbf83c4`.
- Official upstream `https://github.com/NousResearch/hermes-agent.git`; `main` при read-only `ls-remote` 04.12 дал `66f987f4137fd0ebab35ffc42fa26773601956d1`.
- Original parent defects и exact Source424 anchors: собственный review `/home/jericho/.cache/FRW-ASTRA-DERIVED-NATIVE-SHUTDOWN-REVIEW-1204.dwV21pS5/DERIVED-NATIVE-SHUTDOWN-REVIEW.json`, SHA `c70f3e31ac44badfa209f7cfdb4b8e8592fa2270bbeba6a0237dd8549c7e35e6`, finding 1 + `native_anchors.Source424`.
- R2 counterexamples: `/home/jericho/.cache/FRW-ASTRA-DERIVED-SOURCE424-R2-REREVIEW-1204.hWbHrouf/DERIVED-SOURCE424-R2-REREVIEW.json`, SHA `6054f372f3613073fbc007ec6c07228f2e9dad7eb3b5c51d8ebbc7dc86e673ba`. Использовать только как карту дефектов. **R1/R2 bytes/patches/overlays не использовать и не переносить.**
- Strategic course: `analysis/2026-12-01-operational-reliability/SOURCE424-STRATEGIC-COURSE-DECISION-R1.md`, SHA `da95163f01cab2f3c8fedf3e9b82c36851886fb95834f6356dce6b737e0becfc`.
- Native root `AGENTS.md` обязателен; для адресных файлов читать применимые gateway/hermes_cli/tests AGENTS перед последующей работой.

## Что проверить адресно

1. Есть ли среди уже принятых Core315/Source424/OR7-A или официального upstream exact subject, который реально закрывает parent-дефекты: PID-only/planned ambiguity, detached/unjoined writers, early clean/custody release, accepted-work handoff и truthful terminal/restart. OR7-A не является новым subject. Отсутствие runtime evidence не называть доказанным defect upstream.
2. Для upstream сравнить только релевантные файлы/коммиты между `781334…` и выбранным upstream exact commit. Назвать commit/tree, релевантные изменения и их фактические границы. Не выбирать latest лишь по новизне; сохранить совместимость с Source424 project/runtime pins либо точно назвать несовместимость.
3. Если готового subject нет, определить, существует ли **одно минимальное самостоятельное исправление parent**, не основанное на R1/R2 и не продолжающее их серию. Указать минимальные behavior changes и exact existing files/functions, а также почему оно не требует managed ingress redesign, P1-entry, universal recovery или новых подсистем. Не проектировать patch серию; если требуется широкая переработка accepted Telegram/Room/reconnect/DB ownership — прямо STOP.
4. Отделить «statically подходящий candidate для offline implementation» от «qualified native subject». Последний всё равно потребует independent code review и отдельно допущенного VM START/STOP.
5. Указать минимальный independently reviewable implementation CONTROL, если одно решение действительно есть. Не начинать его.

## Результат

В собственном новом cache work root создать `RESULT.json` и `DECISION.md`. JSON: verdict (`EXISTING_SUBJECT`, `MINIMAL_NEW_SUBJECT_FEASIBLE` или `STOP_NO_BOUNDED_SUBJECT`), exact candidate identity или null, existing_subject boolean, relevant upstream evidence, parent defect closure matrix, required behavior changes, forbidden R1/R2 reuse=false, Source424 functional preservation, runtime/dependency impacts, implementation_control_eligible boolean, exact remaining gates, no code/tests/live effects. Вернуть штатным RESULT с exact paths/SHA. Один проход, без correction successor.
