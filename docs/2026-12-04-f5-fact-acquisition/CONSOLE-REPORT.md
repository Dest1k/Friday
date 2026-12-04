Завершён адресный F5/F2 анализ без реализации и запусков.

**F5:** Астра определила шесть групп первичных фактов и шесть store roles. Сол независимо подтвердил Q1–Q5 и Q7; Q6 остаётся P1 HOLD из-за формулировки real procedure. Консолидированный отчёт закрепляет: отдельный P1 обязателен после любой возможной записи target, включая WRITE без миграции. STOP-TRUST требует issuer, protected custody, named operator, producer/reviewer и exact build/payload/declaration/phase grants.

`db_file_generation` UUID/application_id — только file/WAL identity. Historical generation и не записанные per-attempt события из текущих байтов не восстанавливаются. Current compatibility условно осуществима через stopped protected copies, fixed SQL на scratch и positive same-cut source/family attribution, но supported product path сейчас `now_executable=false`.

**F2:** независимый review Сола — HOLD. До отдельного допуска нужны durable one-shot INITIAL/J0/STOP rights, нулевые external/replay effects, положительные Core315 child/writer shutdown facts, protected config/seed boundary, continuous fence и exact reserves. START/STOP/P0 не выполнялись.

- Полный отчёт и extracted evidence: `docs/2026-12-04-f5-fact-acquisition/`
- Архив: `docs/2026-12-04-f5-fact-acquisition/FRIDAY-F5-FACT-ACQUISITION-2026-12-04.tar.gz`
- SHA-256: `361aae7edf657a5f91da7b5b0070a9bde6b394b45af23dcab70a7389f95f618f`
- Размер: 4 366 306 байтов; 178 payload-файлов. Fresh extraction, member set, SHA256SUMS, 56 JSON, 50 Python AST, 43 native source pins, внутренние SHA двух review-пакетов и 14 exact pins проверены.
- GitHub commit: публикация выполняется; итоговый hash и ссылка добавляются во внешний CONSOLE-REPORT после push, чтобы избежать самоссылки.

Product code changes=0, tests=0, SQLite DB opens=0, live/VM/native/integrated/RMQ/real capture/restore/install effects=0. Все HOLD, P0/P1, UNKNOWN/no-replay и RELEASE FREEZE сохраняются.
