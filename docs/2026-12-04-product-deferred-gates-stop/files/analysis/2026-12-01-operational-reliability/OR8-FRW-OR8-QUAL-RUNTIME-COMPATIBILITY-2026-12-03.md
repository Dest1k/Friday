# FRW-OR8-QUAL — статическая совместимость с Core315/Source424 runtime

**Время:** 2026-12-03T16:21:21+03:00.
**Статус:** `STATIC_FIT_BASE_LOCKED_RUNTIME_SINGLE_MINIMAL_CASE_CONDITIONAL_RAM_NO_EXECUTION_CREDIT`.

Это адресная offline оценка уже принятой VM, не повторная квалификация среды. Использованы accepted OR3/OR4/OR7/IC1/IC4 manifests и новые read-only запросы версий системных компонентов. FRIDAY/Gateway/workers не запускались, DEV и protected data не затрагивались. После запросов VM возвращена в `Off`; baseline SHA остался `4bc1e43d962290599496052f6ed0907144a93b2d89fc6c2d7b1a2b2d0a62103c`.

## 1. Системные компоненты guest

- Ubuntu 24.04.5 LTS, kernel `6.8.0-151-generic`.
- glibc `2.39-0ubuntu8.12`.
- systemd/libsystemd `255.4-1ubuntu8.18`, D-Bus `1.14.10-4ubuntu4.1`.
- OpenSSL `3.0.13-0ubuntu3.18`, CA certificates `20261130ubuntu0.24.04.1`.
- coreutils `9.4-3ubuntu6.3`, GNU tar `1.35+dfsg-3ubuntu0.4`, util-linux `2.39.3-9ubuntu6.7`.
- System Python `3.12.3-0ubuntu2.1`; это не target interpreter для native runtime.
- SQLite CLI и system Python SQLite `3.45.1-1ubuntu2.12`.

Доступны требуемые IC4 copy/query опции: GNU dd `noatime`, `nofollow`, `fsync`, `excl`; sqlite3 `-batch`, `-safe`, `-readonly`, `-nofollow`. Одобренные IC4 scalar/structural queries используют `pragma_table_list`, `pragma_table_xinfo`, count/min/typeof/CAST/COLLATE и не содержат выявленных SQLite-3.46-only конструкций. Это статическая совместимость метода на protected copies, не новый SQL test и не разрешение открывать originals.

## 2. Locked native runtime и ABI

Accepted OR3 bundle остаётся правильным target runtime:

- CPython `3.14.7+20260901`, binary SHA `8dfa9757a52b9c3edf1dedaaa2a7a8c40ea4beb058f20e90bdd47b48f3b1b176`, verified tree SHA `c344cc17073eb174e6abbc0f749941375477d1b85ab61db08d27559f303bc7e9`.
- Встроенный `_sqlite3` этого interpreter имеет ровно **3.53.1** и входит в builtin modules. Это закрывает конкретный Source424 gate `hermes_state_search_snapshot.py:224` и даёт WAL-reset-fixed runtime; системный SQLite 3.45.1 не должен подменять locked interpreter.
- Статический `readelf` locked binary показал максимум `GLIBC_2.15`; guest glibc 2.39 достаточен. Самый новый обязательный wheel tag в accepted inventory — `manylinux_2_34` (cryptography), остальные требования не выше; 2.39 покрывает и эту границу.
- 66 base Gateway dependencies и 4 PM dependencies имеют полный accepted extracted closure, включая `ruamel.yaml 0.18.16`, без ambient site packages и сети.
- Пять lockfiles (`pyproject.toml`, `uv.lock`, `pm/lock.json`, `pm/pyproject.toml`, `pm/uv.lock`) побайтно совпадают по SHA у Core315, Source424 public/protected OR7 A и OR3 inventory. Один base closure применим к обеим версиям в заявленной base области.

Friday plugin manifest не объявляет отдельных dependencies; его обычные stdlib/Hermes imports и FastAPI/Pydantic/dotenv покрыты существующим closure. Это не extended-scope PASS: `adapters/a0_memory_guard.py` импортирует LangChain/FAISS/NumPy/simpleeval, которые не входят в base 66+4 и требуют собственной оценки, если такой worker scope будет отдельно допущен. Ничего дополнительного не установлено.

## 3. systemd граница

Для stock user manager, Type=notify, D-Bus, cgroup, InvocationID и transient units существующая VM qualification достаточна и не повторялась.

Guest systemd 255 поддерживает `edit --runtime`, `--no-reload` и `--drop-in`, но **не имеет `edit --stdin`**, добавленного в systemd 256. Поэтому точную IC5 create-команду из DEV CONTROL нельзя без изменения переносить в этот guest. Это не блокирует обычный Core315/Source424 runtime и не меняет IC5, который выполняется на DEV; не нужно обновлять guest systemd или создавать обходную реализацию.

## 4. Диск, CPU и RAM

На metadata-only загрузке root filesystem имел `20 304 703 488` доступных байт (18,91 GiB).

Статический payload budget:

- OR7 package file bytes: `873 245 564` (0,813 GiB);
- locked CPython tree: `411 149 429` (0,383 GiB);
- уникальные extracted dependency archives: `136 192 410` (0,127 GiB);
- IC2 и historical stopped fixtures: `2 816 000` (0,003 GiB);
- итого payload: `1 423 403 403` байта (1,326 GiB).

Даже с консервативным добавлением действующих IC4 caps source 1 GiB + scratch 2 GiB получается 4,326 GiB, после чего остаётся около 14,585 GiB. Для одного minimal sequential synthetic case в этих caps диска достаточно. Реальные пользовательские P0/P1 размеры неизвестны и в этот вывод не входят.

Два vCPU подходят как статическая конфигурация для одного sequential base case без local LLM и параллельных workers; производительность продукта не измерялась.

RAM остаётся **conditional**, а не доказанным PASS:

- VM max 2 GiB, базовый guest после cleanup использует примерно 0,27–0,31 GiB, оставляя около 1,7 GiB для одного Gateway/PM/SQLite case;
- accepted evidence не содержит достаточного Gateway/PM RSS измерения, поэтому operational sufficiency должен быть gate будущего exact case;
- DSH default `memory_bytes=2 GiB` (`adapters/dsh.py:113`), A0 plan требует ровно 2 GiB и 2 CPU (`host_record.py:132`). Одновременный Gateway + такой worker под общим VM cap 2 GiB не имеет доказанного запаса. Полный worker case текущей конфигурацией не квалифицирован; VM не расширяется до отдельного sizing/admission.

## 5. Практический verdict

**Статически подходит:** будущий отдельно допущенный minimal physical-layout stock Gateway health/D02/recovery case с locked CPython 3.14.7/SQLite 3.53.1, base dependencies, sequential execution, без optional receivers, A0/DSH workers, local LLM и внешних каналов. OR4 уже содержит один accepted full-consumer health invocation в другой disposable области, но его strict no-write FAIL и остальные HOLD не отменены.

**Не доказано:** actual imports/process startup в этом guest, operational RAM/throughput, extended plugin/A0 memory scope, одновременный worker case, full production data P0/P1, native/integrated compatibility и restore. Ресурсный блокер среды устранён, но separate integrated/data-custody admission и original-Sol review остаются обязательными.

## 6. Более раннее IC5 окно

Объективной технической причины ждать 20:00 МСК нет: IC5 относится к DEV, а эта VM-оценка не изменяет его prerequisites. При текущем времени 16:21 МСК ближайшее практически доступное предложение — **2026-12-03T17:00:00+03:00..2026-12-03T17:45:00+03:00**, сохраняя те же 45 минут и все budgets/reserves.

Действующий draft пока содержит окно 20:00–20:45 и SHA `08d57c1732909dc8a2362ddee08981edd7bdfbaf27898c55d5aa61554f33ccad`. Для перехода на 17:00 требуется переиздать CONTROL и утвердить его новый SHA; старое окно нельзя считать изменённым молча. Live authority отсутствует в обоих случаях до явного owner approval.
