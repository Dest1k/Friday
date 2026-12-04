# Астра — Source424 native startup migration completion contract, read-only

**CONTROL:** `KIMI-ASTRA-SOURCE424-MIGRATION-COMPLETION-20261204-C1`.
**Роль:** original Astra, author read-only engineering evidence. Результат будет independently reviewed отдельно от твоего Metadata R2. DeepSeek/Grok не использовать.

Подготовить только:
- `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-SOURCE424-MIGRATION-COMPLETION-CONTRACT-R1.md`;
- machine-readable evidence JSON с exact source file/line/SHA refs и author RESULT.

**Не менять source/product code/tests/accepted evidence. Не запускать Source424/Core315/Gateway/manager/VM/DEV/native/integrated/migration/real capture/restore/install. Не создавать observer/runner/collector и не повторять accepted native byte audits или 9 legacy fixture searches.**

## Входы и граница

- Target Source424 commit `052d49ddcd0e796012dc6f0fa73ca1ac8f975b9f`, native source receipt `0e3c9d551c410b384a75b9a19a63b6d822966d7bade83c4d528f7aa91fbf83c4`; accepted OR7 A может служить только exact byte/source reference, не installer/whole-package identity.
- Accepted IC1 static data evidence `/home/jericho/.cache/FRW-ASTRA-OR8-INTEGRATED-STATIC-IC1-1202.pcgXWVEr/IC1-DATA-STATIC.json`, SHA `eddfe5f924d2bbf0338bc8d03b2e32fedced7fec1bde9d2a85d62ed06dc5bceb`; IC1 provenance SHA `4625d03de4f75bac824ec26313d2acb40b27f192a366f661be7ada81d8963790`. Не повторять сравнение native endpoints.
- `PRODUCT-METADATA-G2-INTEGRATION-IMPLEMENTATION-DESIGN-R2.md` SHA `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`, особенно §5 `runtime_completion_contract_sha256` и §7 AFTER_P1.
- `PRODUCT-SYNTHETIC-QUALIFICATION-POLICY-R1.md` SHA `6a94e8dcd4a0fb7d741b7ae21807a0ca3e0ad84cf70f834197c243fe9591f30f`. Это draft, не generation authority.
- Recovery G3/G4 author отдельно проектирует fixed SQL/projection/readback; не дублировать его SQL runner или real-format fixture contract.

Адресно найди в already saved exact Source424 native bytes функции startup storage initialization/migration, occurrence UID/column, deferred display trigger/cache reconciliation, session/route/delivery ledger writes и readiness ordering. Не обходь весь архив: начни с функций/term occurrences из IC1 и их callers через `rg`, затем читай только нужные участки.

## Требуемый результат

1. Exact ordered startup call graph от входа Gateway до migration/storage initialization и `READY=1`, с file/line/source SHA и принадлежностью exact Source424 bytes.
2. Какие storage/data writes могут произойти до/во время completion, включая schema/occurrence/trigger/cache/session/route/delivery/effects. Отдели доказанные факты от UNKNOWN; не утверждай отсутствие writes по успешному return.
3. Transaction/WAL/rollback/error semantics: что происходит при exception, partial write, crash/lost START response; какой durable completion marker/condition существует или отсутствует. Не предлагай WAL-R2 retry.
4. Можно ли доказать из source, что после успешного completion обычный последующий START **не выполняет migration повторно как новую попытку** и не создаёт duplicate ACK/delivery/resume/obligation. Если idempotence опирается на marker/conditional, дай exact predicate и его limitations; если невозможно — конкретный P1 STOP-MIGRATION-RETURN.
5. Минимальный closed `runtime_completion_contract` с schema/version, exact source/release pins, ordered phases, expected safe pre/post projection classes, allowed write classes, completion predicate, failure/UNKNOWN classes и no-replay conditions. Не присваивай generation и не выдавай qualified declaration.
6. Какие fixed semantic projections должен поставить Recovery G3/G4 для проверки pre/post state и completion, включая obligations/attempts/ACK/receipts/delivered/uncertain/turn-owned UNKNOWN/pending resume. Только interface requirements, не его implementation.
7. Какие offline synthetic source-derived vectors можно подготовить позже для positive/negative completion/no-repeat cases без запуска product. Какие факты требуют separately admitted integrated execution и не получают static credit.
8. Совместимость с ordinary current READY: READY отделяется от migration completion; PostMigrationProof требует P1/G3/G4. Никакого автоматического AFTER_P1 или Core315 rollback.

Если exact Source424 bytes или необходимые source roles недоступны в уже authorised materials, укажи конкретный missing role/path/SHA и минимальный ресурс, не сканируй VM/installed DEV и не запрашивай повторный export уже имеющихся bytes. Если completion/no-repeat невозможно доказать без runtime, зафиксируй точный blocker и минимальный synthetic admission, не создавай новый механизм.

Верни RESULT штатным reply на CONTROL с exact document/evidence SHAs, списком прочитанных source files, findings P0/P1/P2 и live_effects=0. Independent review обязателен до использования в qualified migration declaration или CONTROL.
