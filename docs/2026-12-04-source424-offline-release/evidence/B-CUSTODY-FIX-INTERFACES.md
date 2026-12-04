# B UNKNOWN custody — handoff

Базой для добавочной дельты служит прежний точный B FINAL из [B-FINAL-RESULT.json](/home/jericho/.cache/FRW-SOL-B-FINAL-1204.b3Zl2U7g/B-FINAL-RESULT.json). Для него использовать [дельту к прежнему B FINAL](B-PREVIOUS-FINAL-TO-FIXED.diff). Для исходного native parent использовать [полную B-дельту](B-PARENT-TO-FIXED.diff). SHA и режимы закреплены в [B-FILE-MANIFEST.json](B-FILE-MANIFEST.json).

- Structured `/v1/runs` передаёт принятую запись в `await_delivery_async(..., accepted_record=record)`. Проверка читает тип и состояние квитанции, сверяет неизменяемые поля принятой доставки и проверяет полноту терминальной записи до интерпретации.
- При отсутствующей или недостоверной квитанции `/v1/runs` сохраняет `delivery_custody=unknown` и исходную привязку `(delivery_id, home, session_id)` в существующем учёте активной работы. HTTP-повтор с тем же ключом получает `503 mailbox_custody_unknown`. Синтетический контроль сверяет сохранённую запись побайтно и проверяет, что запись по-прежнему одна.
- Для четырёх штатных терминальных состояний сохранено отображение structured run. Другие вызовы `await_delivery_async` используют исходный контракт без дополнительного параметра. Для A интеграционная точка осталась `APIServerAdapter.active_agent_work_count()`. Предыдущие обязательства A/C по accepted-work и clean-marker описаны в [прежнем handoff](/home/jericho/.cache/FRW-SOL-B-FINAL-1204.b3Zl2U7g/B-INTERFACES.md).

Выполненные проверки ограничены синтетической офлайн-средой. Итоговая независимая проверка и фактическая интеграция принадлежат назначенным исполнителям.
