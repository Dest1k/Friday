# Kimi — взаимная критика исходных позиций

## Главная коррекция собственной позиции

Я первоначально указал tentative DSH FIRST из-за ownership/event-log/plugin преимуществ. После раздельных заключений Астры и Сола и повторной сверки первичных DSH контрактов я **изменяю рекомендацию на условный A HERMES FIRST**, при обязательном сохранении текущего STOP и отдельном сравнительном PoC перед любом switch.

Причина не sunk cost и не число существующих строк. Доминирующая оставшаяся работа находится не в agent loop, а в product-specific ingress, principal/ACL, Telegram, долговременной памяти, user/task/document association, delivery и операционном владении. Астра и Сол независимо показали эти границы на exact source paths. DSH меняет agent foundation, но не устраняет эти work packages.

## Что подтверждено в позициях Астры и Сола

1. **A нельзя выполнять сейчас.** Условное предпочтение A не является executable path. Current Source424/upstream не имеет bounded native subject для required STOP. Любая таблица сроков A начинается только после появления такого subject; ожидание его непредсказуемо.
2. **B не является готовой заменой.** DSH checkpoint/UNKNOWN primitives полезны, но SDK receipt не является durable product acceptance; SDK не имеет runtime cancel RPC, timeout не останавливает работу, результат run() не является causal response конкретному prompt. Даже при использовании ACP cancel/close физическое завершение всех Friday owners требует отдельной проверки.
3. **DSH не переносит Friday tenant model.** Per-agent scope и Session writer lease не равны user/role/revocation/attachment ACL. Default owner peers и shared transport/store требуют собственной политики Friday.
4. **DSH egress требует состава и изоляции.** OTel, DeepSeek log field/headers, Web/export/tools и model routes — раздельные пути. Необходимо исключить ненужные plugins и проверить default-deny технически.
5. **Hybrid не имеет доказанной экономии.** Текущий DSH coding worker уже является частью A. Расширение до второго main-agent runtime добавляет state/lifecycle/qualification, если не удаляет конкретный blocked path.

## Ограничения аргументов команды

- Все численные оценки являются planning heuristics, не измеренной скоростью и не ETA. Единицы Астры (effective engineer weeks + calendar), Сола (calendar + normalized model effort) и Кими (person-weeks) нельзя усреднять или читать как совпадающие измерения.
- Порог 25% для смены фундамента — предложенное правило принятия риска, не эмпирический факт. Он должен быть рассмотрен владельцем вместе с qualitative blockers.
- Static imports и patch target counts не являются процентом сложности. Динамические контракты, state schema и runtime ownership важнее строк.
- Исторические успешные Telegram/document observations не являются PASS для текущего Source424. Они лишь уменьшают неизвестность существующего маршрута.
- Официальная maturity DSH (developer preview/alpha/no security audit) сама по себе не доказывает непригодность; она увеличивает qualification и upgrade uncertainty.

## Что должно изменить решение

- **A остаётся предпочтительным базовым направлением**, если независимо приемлемый native subject проходит одинаковый synthetic product journey с меньшим числом product-specific owners и меньшей оставшейся переносимостью.
- **B становится предпочтительным**, если DSH проходит тот же journey с существенно меньшей оставшейся стоимостью при равных гарантиях либо является единственным bounded executable route и имеет заслуживающий доверия parity plan.
- Если A не получает допускаемого subject, его arm в PoC остаётся `NOT_RUN/BLOCKED_PRECONDITION`; нельзя имитировать безопасный STOP или использовать R1/R2.
- Если B требует core fork, второго product control plane или дублирующего session/evidence authority, его преимущество не доказано.
- C не получает третий prototype без конкретного измеренного преимущества; отсутствие такого преимущества означает отказ от extended hybrid, а не удаление существующего DSH worker из A.

## Итоговая позиция Кими после критики

**Conditional A HERMES FIRST + один bounded comparative PoC до любого решения о DSH FIRST.** Не начинать native reliability repair, migration или PoC в рамках текущего поручения. Сохранить все HOLD, UNKNOWN/no-replay, RELEASE FREEZE и DEV без изменений.

Уверенность: высокая в том, что прямой DSH switch сейчас не обоснован; средняя в условном A по оставшейся стоимости; низкая в любых календарных/token числах до одинакового PoC.
