# FRIDAY Product Operational Reliability — итог offline-этапа

Четыре bounded product-candidate пакета получили независимый code PASS:

- **Metadata G1:** `PASS_OFFLINE_G1`, review `be788d2df4168cca76fc46ff792f2534e44512a134d5e09ea8c5438c04014b7d`; 197 tests. Raw validators/product integration и current/runtime credit не выданы.
- **Lifecycle:** `PASS_OFFLINE_LIFECYCLE`, review `f3cde048f6cb131effe0866e9ae9e7d26cf5648947163f848b54fc002a58f162`; 46 tests, independent mutations и isolated static systemd verify. Real unit/Gateway не квалифицированы.
- **Installer:** original-Sol `PASS_OFFLINE_FILE_ONLY`, review `7e77c4ef0490dd51f0d35fce707238e41274a735da7cdfe17c9497970d7d6111`; 92 tests и 6 independent observations, findings отсутствуют.
- **Recovery exact shared G1+G2:** `PASS_OFFLINE_G1_G2_NORMAL_WIRE`, review `3298dc28752f94137474f4c5fce28aaa588c181ac8cdc67ab03f8d7735dd4a03`; 145 tests, 16 public descriptor faults, P0/P1/P2=0. Область — synthetic normal-wire; legacy/product integration, G3/G4/G5 и real recovery не входят.

## Проверка deliverable

На точном содержимом `files/` выполнен combined offline run: **480 passed, 0 failed**, за 50,57 с. Первичные недостающие source dependencies выявлены именно проверкой архива и добавлены без изменения принятого product-кода. Подробности — `TEST-RESULTS.json`.

`REPORT.md`, `CONSOLE-REPORT.md`, `TEST-RESULTS.json`, `files/`, `PAYLOAD-MANIFEST.json` и `SHA256SUMS` входят в архив. После сборки архив извлекается во fresh directory; included-file hashes сверяются по обоим manifests. Результат извлечения — в соседнем `ARCHIVE-VERIFICATION.json`; наружный SHA-256 — в `.tar.gz.sha256`.

## Сохранённые ограничения

- Девять directly affected legacy cases остаются **NOT_RUN**: нет matching authorized Hermes+original fixture/cli_guard. Четыре пройденных diagnostics их не заменяют; full regression PASS не заявляется.
- Source424 protected-A не установлена и не активирована. Live maintenance, native/integrated execution, real capture/restore и installation требуют отдельных CONTROL.
- OR7, historical receipts/journals/CAS и HOLD не изменены. P0/P1, UNKNOWN/no-replay и запрет post-Source424-write code-only rollback сохраняются. VM остаётся Off/unchanged.
- Следующий путь: deferred tagged-wire/product validators и Recovery G3/G4 после prerequisites → отдельный integrated/recovery/data-custody CONTROL и independent PASS → отдельный Source424 DEV install/acceptance CONTROL.

Полный набор находится в `docs/2026-12-04-product-operational-reliability/`. Внешний SHA-256 архива и GitHub commit/URL добавляются в консоль после упаковки и публикации как transport metadata; они не могут заранее содержаться в файле внутри самого архива/коммита.
