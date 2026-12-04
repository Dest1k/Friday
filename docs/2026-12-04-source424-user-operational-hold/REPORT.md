# Friday Source424 USER release — operational HOLD

Дата: 2026-12-04. Канал: report-only GitHub checkpoint.

## Итог

Финальный независимый verdict: `HOLD_FINAL_OPERATIONAL_STOCK_CAUSALITY_UNBOUND`.

USER-capable native-кандидат, Product F, фактический payload и offline operational/USER-планы проверены и приняты только в своих offline-пределах. Работающий установленный продукт и пользовательская приёмка не заявляются. Релиз, технический grant и эксплуатационный допуск не выдавались.

Финальный review: `evidence/FINAL-COMBINED-REVIEW.json`, SHA-256 `057cb1ddbee266226b4fd4d167f19a2bc326e659953c0acff4b243eb3ec98961`.

## Принятый offline-состав

- Candidate: `native-candidate-08c32e75bc90309e4e6fded21ea9737b`; content SHA `08c32e75bc90309e4e6fded21ea9737b300536383faf16bc42b2a1a2ddf7fa83`.
- Release: `friday-source424-user-08c32e75bc90309e`; payload tree SHA `845924e33f3c00a66dd67b737e85eccaeebc9db90aa992347c2670509daaea1a`.
- Native USER: `PASS_OFFLINE_NATIVE_USER_COMPOSITION`; review SHA `2c17c121236009839d9b1b71251781c6bdff8a2622e1ed43b312a4406abc0824`.
- Product F: `PASS_OFFLINE_PRODUCT_USER_COMPOSITION_F`; review SHA `55d24ddd16e7dfacd6c12ec0011582d12f08b836f30581a82b91750e61fe1662`.
- Actual payload: `PASS_OFFLINE_USER_CAPABLE_SOURCE424_PAYLOAD`; review SHA `bcf69ff8742608d90bb3fc21fc69896c6566bad6e591fdf77961a9f047115e61`; P0/P1/P2=0.
- Operational Part 1/Part 2: SHA `93f1bb0ba9c78bfd93165548ca996128629f6613489a06784472f7b2c2e2a67d` и `a1abed30c71836c87552deba152a32777e7a3a52bb5db28dcc5eec9ac78b659e`; оба без новых P0/P1/P2, но с отложенным operational verdict.
- USER rebind: SHA `560b9f5957457ba1c78b4c1380d2b46b5cecf2a82fab179b3525e51fa14578c0`; старые payload-полномочия не переносятся.

Payload review подтвердил 341/341 artifact/USER-semantic checks, 19 302 manifest entries, одну fresh rebuild, 27/27 сравнений по 19 304 идентичным entries и 54/54 final validations. Инфраструктурное прерывание не привело ко второй сборке или повторному аудиту.

Native review содержит adjacent169, credential12 (пересечение, не суммируется), real PTB106 и synthetic positive-close8. Product F — focused46/adjacent283 (пересечение). Это не live/runtime/USER evidence.

## Основной эксплуатационный блокер

В принятом stock/systemd scope не установлено ни одно из двух необходимых свойств:

1. Supported stock creation relation, доказывающее, что исходный допущенный запрос создал наблюдаемый STOP job.
2. Enforceable exclusive stock mutation custody, закрывающее всех actors и все пути изменения exact unit в соответствующем интервале.

Stock job ID/path/unit/result и native process-close observations не доказывают создателя job. Same-unit запросы могут объединяться. Project flock сериализует только участвующие F-операции и не обеспечивает all-path custody.

R2 поэтому отклоняет managed USER START до reservation/dispatch и классифицирует физические наблюдения как `OBSERVED_NOT_ATTRIBUTED`, непригодные для cleanup. Дополнительные status reads, SHA-сравнения, job ID, участие во flock или административный waiver не закрывают этот пробел.

Независимый R2 review Сола: `evidence/STOP-R2-REVIEW.json`, SHA `a3602113ca9301745bb8ddc6e76e2b9f2d2cf26802559335360a03f46e0156a0`. Он воспроизвёл focused85/adjacent283 и применимые controls. Четыре первоначальных P1 исправлены; false-positive закрыт явным HOLD, а не принятием.

## Вторичный residual P1

`NO_SEND_ACK_USES_STALE_CLOCK_AFTER_FINAL_COMPARISON`: positive no-send verifier читает monotonic clock до финальных boot/identity/digest checks и не повторяет чтение непосредственно перед positive return. Это реальный P1, но не основной блокер: его исправление само по себе не открывает managed START.

Локация: `product-r2/scripts/friday_release.py:4367-4396`. Product source в данный report-only commit не включён.

## Состояние среды

- Разрешённый boot/read-only preflight FRW-OR8-QUAL завершён: `PASS_READ_ONLY_PREFLIGHT`, SHA `1dd4f5c10257b9aa38ae9dad028697f2dbb0149ccb7b1db9cd49106f9fc699eb`.
- VM остаётся Running; Off не выполнялся и не рассматривается как доказательство STOP.
- Install, START/READY/STOP, physical guest close, cleanup/Off, Telegram, Spark и USER acceptance: NOT_RUN.
- DEV/Core315 и пользовательские/производственные данные не изменялись.
- Data declaration остаётся `DRAFT_UNATTESTED` с 29 unknowns; миграция и существующий H не квалифицированы.
- Существующие HOLD, P0/P1, UNKNOWN/no-replay, запрет post-write code-only rollback и RELEASE FREEZE сохраняются.

## Условие возобновления

На exact FRW-OR8-QUAL и reviewed subject необходимо установить supported stock creation relation либо enforceable all-path exclusive mutation custody. Механизм требует фактических exact-guest observations, независимого non-author review и отдельного допуска владельца. Вторичный no-send P1 также подлежит исправлению для соответствующей ветки.

Новый архитектурный цикл или обход HOLD данным отчётом не инициируются. Действие владельца сейчас не запрашивается.

## Публикация

Пакет содержит только отчёт, машинное решение и выбранные public-safe reviews. Product/native source, credentials, private handoff, fixtures и oracle не публикуются. Архив и хеши предназначены для проверки именно этого отчётного снимка, не для установки продукта.
