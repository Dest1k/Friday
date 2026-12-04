# Kimi-owned offline implementation CONTROL — one actual payload assembler

CONTROL `KIMI-PAYLOAD-ASSEMBLER-OFFLINE-IMPLEMENTATION-20261204-C1`. Owner IMPLEMENTATION PRIORITY 04.12 explicitly разрешает parallel payload/dependency/targeted-test work. Отсутствие готового assembler не является STOP. Это offline development only, не release/build admission для real Source424 и не operational authority.

## Разрешённый объём

Создать собственный isolated cache work root, ничего не меняя в `/home/jericho/jericho/Friday_rework`, native parent/candidate copy, DEV/Core315/data. Скопировать туда только необходимые exact current product sources/tests, сохранив base SHA. Разрешены изменения только копий:

- `scripts/friday_release.py`, base SHA `3ad1e886fd543e706644a560f6adc77bf3dff4b8535049e2c0fd0f15035081bb`.
- `tests/test_friday_release.py`, base SHA `26e56e4ae860fe5606448235c959a2916a5c04f6faf65d5edd4bbb073167390e`.

Новые product modules, installer/service/trust frameworks, dependencies, release IDs/grants и native edits не разрешены. Не менять public ADD/INSTALL HOLD или FixtureEvidence semantics. Не проектировать локальный API. Не публиковать код и не коммитить его.

## Реализовать

Одну narrow **actual producer assembly function** в existing `friday_release.py`, пригодную позднее для одного exact new native tree + accepted Source424 plugin/project map + issued native/runtime/stamp/source/data-format members. Она не запускает native/PM/model/network и не удостоверяет собственную authority. Она принимает явный closed private input descriptor и fresh output/staging roots, использует existing `inventory/copy_tree/write_once/encoded/sha` и fd/deadline guards.

1. Exact v1 layout из existing review: `hermes-agent/` (уже содержит actual build-time `install-stamp.json`), `hermes-agent.source.json`, `plugins/friday_rework/`, `metadata/native-receipt.json`, `project.json`, `runtime-lock.json`, `data-format.json`; compatibility absent for fresh case. Existing native/PM producers остаются отдельными prerequisites; assembler не подделывает их.
2. Input descriptor связывает exact paths, expected raw SHA/mode/size where applicable, Source424 project commit/tree/variant, new native parent/candidate receipt refs, runtime lock и actual release/allocation identity. Нельзя заполнить future values прогнозом. Для synthetic tests используются явно fixture identities, не product/release claims.
3. Один предложенный для review canonical `release_payload_tree_sha256`: domain-separated JSON через existing `encoded`, closed sorted inventory records path/kind/mode/size/SHA. Исключить MANIFEST/ADMISSION и все detached build/review/authority records из self-digest. Не использовать metadata canonical_safe_digest или manifest SHA как substitute.
4. Actual build→payload receipt (detached JSON) с exact inputs, assembler source SHA, stages, tool/runtime facts available without ambient authority, output per-path roster/digest, MANIFEST/ADMISSION raw SHA and success/readback. Не выдавать его за accepted build до independent review. Receipt не входит в payload tree digest.
5. Сформировать existing closed v1 MANIFEST/ADMISSION (managed_plugins exactly `friday_rework`), preserve mode/type/size/SHA and check with existing `_verify_fd`/readback. Return exact pins and detached receipt path. Fresh/no-replace, symlink/drift/overlap/late write refusal, deadline, no cleanup/replay of unknown effects.
6. Не утверждать installed/launcher/PM readiness: function only assembles a candidate payload. Real producer invocation against Source424 остаётся будущим separately admitted build после exact native acceptance.

## Проверки и результат

Добавить focused behavior tests в существующий suite: positive exact output, deterministic payload digest, source/input mismatch, extra/missing roles, symlinks/hardlinks where supported, wrong modes, output overlap/drift, self-reference exclusion, manifest/admission verification, receipt completeness, no authority/grant fabrication. Запустить existing `tests/test_friday_release.py` целиком и новые тесты штатным проектным pytest-capable interpreter, который реально доступен; сначала прочитать current test conventions. Не скачивать и не устанавливать packages. Не запускать native/Gateway/VM/systemd/SQLite/model/network/install/START/STOP.

Сохранить raw test commands/logs, exact base/final file SHA and diff, isolated work root, `RESULT.json` с scope, test counts/failures, known limitations и independent review required. Если existing baseline падает без отношения к delta, не чинить unrelated; зафиксировать exact. Не объявлять actual Source424 payload или operational PASS. Результат перейдёт original Sol для non-author code review; integration в основной checkout только после review и без product-code commit.
