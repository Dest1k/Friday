# Изолированная новая Пятница — терминальный STOP по native subject

## Решение

**`TERMINAL_STOP_NO_BOUNDED_NATIVE_SUBJECT_NO_IMPLEMENTATION_BUILD_OR_VM_CONTROL`.**

Для новой цели — clean synthetic install в существующей FRW-OR8-QUAL, штатный START, одна локальная пользовательская функция и безопасный STOP — не найдено пригодного существующего native subject и не обосновано минимальное самостоятельное исправление, которое можно было бы передать в offline реализацию без возобновления остановленной серии.

Готового пакета установки/функционального испытания для владельца нет. Сборка, issuance product payload и VM CONTROL не начинались. Existing DEV/Core315 и её данные не изменялись.

## Единственный объективный блокер

**`LAST_WRITER_BEFORE_CLEAN_UNPROVEN`.**

Ни исходный Source424, ни адресно проверенный official upstream `66f987f4137fd0ebab35ffc42fa26773601956d1` не доказывают в обычном STOP инвариант:

> фактическое и подтверждённое завершение последнего писателя предшествует публикации clean.

Общий signal path может создать или оставить пишущий diagnostic без retained join. Общий tail допускает неподтверждённые writers и подавленные ошибки, а terminal/log paths позволяют clean/graceful и освобождение ownership до фактического завершения всей работы.

Это не evidence-only проблема. Удаление одного diagnostic или перенос одного marker не доказывает оставшиеся joins, сохранность pending и различие clean/failure. Закрытие требует согласованных изменений нескольких реальных владельцев. Поэтому новый bounded implementation CONTROL не обоснован, а R3 или очередная серия patches запрещены.

## Проверенные subjects

| Subject | Независимо подтверждённый результат |
|---|---|
| **Source424 protected-A** | Original source имеет открытые planned identity, physical writer, accepted-work и truthful terminal/restart boundaries. Native commit `781334eea4b9225a3e194faf0c241d9afe218634`, receipt `0e3c9d551c410b384a75b9a19a63b6d822966d7bade83c4d528f7aa91fbf83c4`. Это source input, не runtime/install PASS. |
| **Official upstream `66f987f4`** | Есть частичные fixes для budget/DB, restart notice и уже записанных pending items, но общие STOP boundaries остаются открытыми. Exact tree `df4b55f43963041276934b7c60c29e05f092d513`. |
| **OR7-A** | Тот же accepted Source424 native byte source, не новый subject и не установочный допуск. |
| **Derived R1/R2** | Терминальные archived overlays. Их bytes/patches не использовались; никакого нового patch или credit transfer нет. |

Upstream нельзя использовать как прямую замену Source424 protected-A. В exact raw tree отсутствуют `hermes_cli/friday_ordinary_gateway.py` и `gateway/ordinary_f06_https.py`, необходимые сохранённому Friday Gateway path. Отличаются и закреплённые зависимости: например openai `2.24.0→2.54.0`, pydantic `2.13.4→2.14.1`, requests `2.33.0→2.34.2`, добавляются aiohttp/qrcode. Это статическая несовместимость составов, а не заявление о наблюдавшемся runtime сбое.

Official comparison: https://github.com/NousResearch/hermes-agent/compare/781334eea4b9225a3e194faf0c241d9afe218634...66f987f4137fd0ebab35ffc42fa26773601956d1

## Почему clean synthetic scope не закрывает блокер

Пустая VM и новая БД устраняют historical migration, legacy attribution, реальные пользовательские данные и прежний DEV transition. По отдельному clean-boundary review они также выводят migration P0/P1, RMQ и полную F-02 из этой конкретной цели.

Но они не удаляют общих участников текущего STOP: diagnostic, control/cron, DB/log и terminal owners. Отключение Telegram/optional transports может исключить их специфические producers только при доказанной неактивности; это не закрывает общий last-writer→clean invariant. Даже одна завершившаяся локальная функция требует положительного accepted-work/terminal результата, а не предположения по пустой БД.

Локальная document/file функция была признана допустимой в принципе для будущего случая, без Telegram/production credentials. Она должна идти через штатную точку входа установленной Friday и иметь semantic oracle. Прямой вызов библиотеки или test double таким результатом не являлся бы. До появления subject эта функция не запускалась.

## Независимые заключения

1. **Original Astra — выбор subject:** `STOP_NO_BOUNDED_SUBJECT`, `implementation_control_eligible=false`.
   - RESULT `/home/jericho/.cache/FRW-ASTRA-ISOLATED-NATIVE-SUBJECT-1204.jSOQu5aV/RESULT.json`
   - SHA-256 `a52f07b23fa152b4becaa052edd45459875e52808f46060f98546e63811acfca`
   - DECISION SHA-256 `a1e17097cc19fb7e9f7770f99e8ebe74cf39e4982d425982bff5848a5abd6f2a`.
2. **Original Sol — независимое exact ревью:** `STOP_CONFIRMED_NO_BOUNDED_SUBJECT`.
   - REVIEW `/home/jericho/.cache/FRW-SOL-ISOLATED-NATIVE-SUBJECT-REVIEW-1204.ASKjS9pV/REVIEW.json`
   - SHA-256 `d50fa3320016c76444b0b636546b7613cea62bbd162981db402ec8ef651900bf`
   - DECISION SHA-256 `ef198258cda6329152cb05d15668079262b81b57ea5646bd2d6fbf14e32c3b7d`.
   - Sol адресно сверил parent и official raw anchors, Friday-specific missing paths и dependency mismatches. R1/R2 bytes/patches не читались и не использовались.
3. **Original Sol — clean-scope boundary:** `CONDITIONALLY_FEASIBLE_ISOLATED_CLEAN_INSTALL_NO_OWNER_REVIEW_READY_VM_CONTROL_NOW`.
   - REVIEW SHA-256 `f52f65540258e79037dd6f541a585b81e43c4d8e11ac663e5d2f2936fabdeb91`
   - DECISION SHA-256 `fa02f5ff2217fc5fab471da0d9e9ffacea72b4fca1f851f7841405ca7e41cc24`.
4. **Kimi-owned non-author agent-41 — installer read-only assessment:** internal `FRESH_INSTALL` действительно не требует P0/P1/migration/RMQ, но public `release-add/install` безусловно HOLD, а execute принимает только FixtureEvidence. Fixture не выдавался за product authority; новый installer не создавался. Output SHA-256 `6b29f961ef2ac4a1a52092380dbb2136d535d6fb1e2700d408769a96512adbaa`.

Machine-readable решение: `analysis/2026-12-01-operational-reliability/ISOLATED-CLEAN-INSTALL-STOP-DECISION.json`, SHA-256 `be37e0dc61cba5a0f5d3b4cf1d29f64bad1662f3885a889610740cbf98958f2f`.

## Что не утверждается

- Не наблюдалось и не воспроизводилось live native failure в этом этапе; блокер подтверждён статически по exact source paths.
- R2 dynamic counterexamples не переносятся на parent/upstream.
- Не доказано, что любое будущее узкое исправление невозможно. Доказано лишь отсутствие обоснованного bounded candidate сейчас.
- Не заявляется порча DEV data, native runtime failure или невозможность использования любого другого будущего upstream.
- Нет clean-install, START, user-function, STOP, migration или recovery PASS.

## Завершение

Направление остановлено. Нет owner-review-ready installation/functional CONTROL и нет основания запрашивать build, VM окно или grants. От владельца сейчас не требуется операторских действий.

Вернуться к цели можно только при появлении отдельно представленного exact native subject, который независимо закрывает `LAST_WRITER_BEFORE_CLEAN_UNPROVEN` и сохраняет требуемый пользовательский путь. Это не automatic successor и не продолжение R1/R2.

Все HOLD, UNKNOWN/no-replay, post-write rollback ban, RELEASE FREEZE и отдельные допуски сохраняются. Product code changes=0; tests/build/native/VM/Gateway/systemd/manager/SQLite/install/START/STOP/functional cleanup не выполнялись; live effects=0. Grok и DeepSeek не привлекались.
