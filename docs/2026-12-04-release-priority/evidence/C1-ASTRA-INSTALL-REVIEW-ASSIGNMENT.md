# Original Astra — независимое ревью одной clean-install поставки

CONTROL `KIMI-ASTRA-RELEASE-INSTALL-REVIEW-20261204-C1`, task `KIMI-OR8-ASTRA-INTEGRATED-CANDIDATE-20261202`, attempt 1, authority epoch 5. Это non-author architecture review, не implementation или операционный допуск.

## Exact предмет

Проверить `/home/jericho/.cache/FRW-SOL-RELEASE-FRESH-INSTALL-1204.T9xFsgDa/FRESH-INSTALL-PREREQUISITES.md`, SHA-256 `19f6058f64d129cbbc7f2ddd391cd1ec19516f8e7ffd88baf32b12430b3ae95e`; RESULT SHA `a5d38de59b7a6e73ad5748d9173e625ea819d1b0ac75c5124a0b07f4114c5dc5`. Разрешены адресные read-only проверки exact current product source, native parent и accepted closure. Не повторять общие аудиты или неизменную квалификацию.

## Что установить независимо

1. Является ли существующий `scripts/friday_install.py` + narrow `FRESH_INSTALL` в `scripts/friday_release.py` реально допустимым минимальным product path, а не FixtureEvidence authority или обходом HOLD через tar/legacy install. Какой минимальный authority/grant binding необходим до первого эффекта, без новой trust/recovery подсистемы?
2. Достаточно ли proposed closed payload/build/provenance для одного new derived release. Есть ли незакрытый layout gap: launcher/runtime/config/unit/stamp/readiness против file-only commit. Не создавать universal installer или manifest v2.
3. Действительно ли доступен штатный authenticated local Gateway user ingress на locked 66+4 без Telegram, учитывая `aiohttp` и ordinary profile. Проверить реальные config/entry callers. Если нет, определить минимальную конкретную local-only config/dependency delta для отдельного CONTROL либо честный STOP. Прямой library/CLI/control-socket вызов не подменяет пользовательский сценарий; deterministic model fixture не доказывает inference.
4. Соответствует ли existing exact unit template и `Restart=no` scoped synthetic case требованиям stock lifecycle без изменения production policy. Не выдавать time windows за grants; early STOP/cleanup должны предшествовать START.
5. Не слишком ли велика совокупная installer/trust/ingress delta для одной release-specific реализации. Требуются обязательные guards, но не universal DR, P0/P1, RMQ, migration или evidence architecture. Нельзя разблокировать UNBOUND subject или снять native HOLD.

## Результат

В собственном новом cache root создать `REVIEW.json` с reviewed path/SHA, factual caller refs, verdict `PASS_BOUNDED_FRESH_INSTALL_ARCHITECTURE`, `HOLD_CONCRETE_INSTALL_OR_INGRESS_SEAM` либо `STOP_REQUIRES_NEW_INSTALLER_OR_TRUST_FRAMEWORK`.

PASS означает только готовность к отдельному bounded offline implementation CONTROL после native PASS; указать точные interfaces/files, guards, local ingress/profile решение, tests и payload gates. При HOLD дать конкретную непроходимую границу и минимальное исправление документа без автоматической серии. Если нет осуществимого пути в границах — прямо STOP. `ready_control_possible=false`, пока нет exact native candidate/payload и grants. Все live operations NOT_AUTHORIZED.

Вернуть штатным RESULT с path/SHA. Не менять product/native/project code, parent/candidate copies, DEV/Core315/data. Не запускать tests/build/native/VM/Gateway/systemd/SQLite/model/network/install/START/STOP. Grok/DeepSeek не привлекать. Реализацию не начинать даже при PASS.
