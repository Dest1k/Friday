# IC2 no-replay C1 — проверка трёх новых синтетических ролей

**Вход в focused independent review, не исполнение G8.** Исходные IC2-R2
байты не изменены. В новом полном tar ровно один новый файл и две замены,
root state.db и его когерентный idle SHM. 145 прежних членов архива
совпадают по типу, содержимому, размеру, mode, owner/group и mtime.
Четыре WAL остаются нулевой длины, все четыре SHM по 32768 байт. Пустые
receipt leases, оба профиля, shared DB, прежние occurrence cases, legacy
sessions.json и все прежние строки сохранены. Root schema расширена
одним nullable managed_completion_ack TEXT только при конструировании
синтетической копии, ни одна миграция продукта не запускалась.
ROW-PRESERVATION.json показывает сверку 23 root tables и отсутствие
иных DDL-изменений.

| Роль | Точные данные и смысл | Что должно оставаться неизменным при остановленном readback |
| --- | --- | --- |
| Receipt content | telegram_update_receipts_910800001.json. Ровно один synthetic update key 910840021 с timestamp 975974412. Это входная dedupe-квитанция из Source424 update_admission.py, не запись о доставке наружу. | SHA и точная карта из SEEDS.json, обе старые lease пусты. Обязателен отдельный неизменившийся delivery attempt roster/counters из ORACLE.sql, а не вывод о доставке по receipt. |
| Managed completion ACK | Root state.db → delivery_obligations, новая строка 05aca4a6fdca8f5e599e0353. Один ACK с managed-completion:ic2-nrp-ack-c1, synthetic bot 910800001 и message_ids ["910850021"]. ID соответствует фактической stock функции от session_key/ref/content. Статус delivered и attempts=0 означают сохранённый результат и неистраченный budget на повтор, не отсутствие первичной попытки. | Ровно один тот же ACK, тот же row ID/ref/bot/IDs и исторический owner stamp. Совокупно пять obligations, сумма attempts=5, три delivered, один uncertain, один uncertain_turn_owned. Нет вновь сохранённых ACK/obligation/attempt. |
| Pending resume | Root state.db → gateway_routing + связанная новая sessions строка. agent:main:telegram:dm:910810303, ic2-nrp-resume-c1, synthetic target scope /home/frw/frw-or8-candidate/home/sessions. Это буквенное значение строки, не путь доступа. resume_pending=true, suspended=false, restart_timeout и синтетический ISO mark; default transport и точный origin. | Та же строка/сессия/маркер, тот же origin и транспорт, нет нового durable active-turn owner/token или start stamp. Для нового route не появляется obligation; полный roster попыток совпадает. Это проверка durable projections, не наблюдение диспетчера. |

**P0 и P1.** В обоих будущих stopped readback сначала сравнить каждый
отдельный detached target с **его собственным** запечатанным manifest,
затем на отдельной защищённой рабочей копии triplet проверить три ожидаемые
проекции и дельту ровно 0 относительно своего cut. P0 должен предшествовать
любой возможной экспозиции или записи. После возможной записи/UNKNOWN
используется отдельный same-cut P1, не P0 поверх P1. Если в P1 есть
согласованные результаты записи, сравниваются его объявленные факты,
а не значения P0. У C1 есть один полный synthetic seed, три точных
ожидания и один checked extraction/readback. Разные физические P0/P1
и штатный causal START **не выполнялись**. Внешняя доставка, bot/ACL
или привязка текущей среды, реальный resume dispatch, продуктовый
no-replay, поколение, recovery и WAL R2 остаются NOT_RUN/HOLD. Возраст
синтетического receipt в реальных Telegram часах также не проверялся.

## Точечное воспроизведение

Только на новом личном scratch, без продукта, VM и реальных данных.
В переменной pkg — точный каталог этого пакета. SEED.sql для справки
о сложении данных, повторно выполнять его для review не требуется.
Readback образуется из выбранного полного tar, не из unseeded IC2-R2.

```bash
set -euo pipefail
umask 077
pkg='/home/jericho/.cache/FRW-ASTRA-OR8-IC2-NO-REPLAY-FIXTURE-C1-1203.GBDQUb36'
scratch=$(mktemp -d /home/jericho/.cache/FRW-IC2-NO-REPLAY-REVIEW.XXXXXXXX)
mkdir -m 700 "$scratch/extract" "$scratch/sql"
(
  cd "$pkg"
  printf '%s  %s\n' 61d1154e42ce174d2c56d923450316a0eb1cae44aacf918ef100a233a156c1d7 IC2-NO-REPLAY-FIXTURE.tar |
    sha256sum -c -
)
tar --extract --file "$pkg/IC2-NO-REPLAY-FIXTURE.tar" --directory "$scratch/extract"   --no-same-owner --same-permissions
(
  cd "$scratch/extract"
  jq -r '.members | to_entries[] | select(.value.type=="regular") |
    "\(.value.sha256)  \(.key)"' "$pkg/AFTER-MANIFEST.json" | sha256sum -c --status -
)
jq -e '.update_ids == {"910840021":975974412}' "$scratch/extract/telegram_update_receipts_910800001.json"
test ! -s "$scratch/extract/telegram_update_receipts_910800001.json.receipt-lease"
for f in state.db state.db-wal state.db-shm; do
  dd if="$scratch/extract/$f" of="$scratch/sql/$f" iflag=noatime,nofollow conv=excl status=none
done
sqlite3 -batch -bail -safe -readonly -nofollow -init /dev/null "$scratch/sql/state.db"   < "$pkg/ORACLE.sql" > "$scratch/OBSERVED.txt"
cmp "$pkg/ORACLE-READBACK.txt" "$scratch/OBSERVED.txt"
```

Авторская отрицательная проверка только на второй writeable scratch копии:
+1 attempts, пропавший ACK и очистка pending флага обнаружились тем же
оракулом. Unseeded parent также не содержит новый receipt. Эти контроли
проверяют чувствительность чтения, не запускают процессы доставки.
