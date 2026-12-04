# FRIDAY — минимальный продуктовый установщик, архитектура R1

**Предложение для независимого ревью. Не исполнять.** Один локальный CLI
добавляет проверенные релизы, проводит конечную файловую транзакцию и
наблюдает её результат. Основа — проверенные примитивы OR7, а не стендовый
оператор. Установщик не запускает Gateway, не мигрирует и не восстанавливает
данные. B6/B8 остаются отдельными штатными контурами. OR7, существующая
установка, staged inputs и закреплённые сценарии не меняются.

Обычный администратор получает утверждённый пакет, добавляет его и проводит
один конечный переход по инструкции. В установленном продукте нет
зависимости от сессий Астры, Сола или Кими. Независимая инженерная приёмка
самого инструмента предшествует его допуску и не становится шагом каждого
вызова CLI.

Core315 native 17 931/315 и project712 приняты как отдельные exact inputs.
Source424 — выбранный protected-A с сохранением 35 private variants,
не промотированный релиз. Guest staging и locked среда не заменяют
доказательства реальной пары, её данных и причинного START.

## 1. Матрица полезного переиспользования

Пути в первой колонке относятся к принятому OR7 C2, PACKAGE-MANIFEST
737a0ff4a6697c0b7e8e68703acc563aba940b416dddf1adf623be4f61cefa3e.
Решение B5 не пересматривалось.

| Источник и точные функции | Переиспользуемое свойство | За границей переиспользования |
| --- | --- | --- |
| deps/r5_release.py:64–73,96–101 — encoded, safe_rel, sync_dir. SHA 806a955b819fae04faaf2989058f994a0ae780c879e92b3edd3a2f2074294af9. deps/reuse/plugins/friday_rework/runtime_primitives.py:53–77 — unique/read_json/digest/pin. Совпадает с файлом текущего дерева plugins/friday_rework/runtime_primitives.py, SHA 3a068a65fe6fbea085a07b50a37fcaddfe62fe5ba524be4de46d282321379fe6. | Строгий JSON и SHA, нормализованные относительные имена, отказ для дубликатов, нечисловых констант и неправильных пинов. | Динамический загрузчик R5, fixture environment и hardcoded cache. SHA связывает байты, происхождение издателя подтверждается отдельно. |
| physical_activator.py:41–108,145–243 — physical_parent/entry_owner/read_entry/valid_pin/role_inventory/release_header/verify_immutable_release. SHA d04221ec967a174733afff776f59af6a7033c3e5a6e6352e157b260c9c1dd096. package_integrity.py:20–66 — rows/verify. SHA 66bb869e93c176623066be1b76b247c48bbd6159f276d1295af5a3762322f636. | Привязка dirfd, проверка identity до/после открытия, точный манифест и полная сверка состава. Потоковые hash/readback, отдельно объявленные пустые каталоги при необходимости. | Сбор всего выпуска в RAM, стендовые владельцы и режимы, а также доверие к одному resolve() или фиксированному префиксу вместо проверки физической цепочки. |
| deps/or2_release.py:86–110,145–173 — interpreter_identity/environment_contract/checked_release. SHA 68671a9e8c37e388e14beb68ef25997597f01ae3a4c9184d7fa067e3f83f0ad6. | Связь release → native receipt → project map и проверка runtime identity/деклараций. | OR2 3.14.4/путь executable как правило для новых пакетов, A/B/C profile, synthetic native generation и автоматически допущенные derivatives. |
| deps/r5_release.py:68–73,116–143 — write_file/write_tree. friday_or7.py:74–90 — Operator.stage. SHA оператора 81caace8285fcd3562e07812cecee41b6c049ac7445a1d3593cd354638b7e368. | Exclusive nofollow create, fsync файла и каталога, повторная проверка закрытого stage, публикация имени на том же FS и fsync родителя. | Фиксированный каталог A/B/C и путь /home/jericho/.cache. Exclusive create одной записи не атомарная публикация набора. |
| physical_activator.py:269–302,373–386,508–545,571–637,654–671,706–756 — history_entry/_lock/_observe/activate/_append, move, retained previous и seal. SHA выше. | Упорядоченные inode locks, свежий CAS перед эффектом, durable intent и последовательность записи, прежний состав и seal. Pending/unsealed не READY. | Весь FileActivator, inert physical/&lt;role&gt;, synthetic home/boot, unit.json, фиктивный mask и start_calls=0. Path-based rename без проверки родителей тоже не переносить. |

Таким образом недостающие части — закрытый контракт release/store,
файловое переключение реальных ролей и тонкий CLI. Использовать точную
import-safe функцию там, где совпадает контракт. Остальное реализовать
только в необходимом объёме из таблицы, без копии OR7 и его import closure.

## 2. Артефакт и каталог, не зависящие от номера Source

Вход R1 — подготовленный каталог регулярных файлов, не интерактивный updater
и не произвольный архив. Канонический manifest даёт release_id как SHA
тела без самого ID, manifest_sha256 связывает точные байты документа.
Оба сверяются с доверенным внешним пином. Нет runtime hooks, сетевых
догрузок, произвольных абсолютных путей или overlay по номеру Source.

| Часть manifest | Минимальные поля |
| --- | --- |
| Состав | Версия формата, закрытая роль, безопасный относительный путь внутри роли, тип, байты, SHA-256, разрешённый режим. Точный roster, включая существенную пустоту. Link, device/socket, специальные режимы, коллизии и переход за границу роли отклоняются. |
| Происхождение | Upstream commit/tree, SHA полной native receipt и exact project map, состав plugins, owner policy и пин private variants. Раздельные lineage ролей не превращать в один «похожий» SHA. |
| Runtime | Runtime lock с executable/path/hash/version/ABI, platform/architecture и native dependency closure. Tool interpreter закреплён отдельно. Указать admission optional workers, а не выводить его из наличия пакетов. |
| Данные | Пин authoritative format/compatibility declaration, истинные заявленные source/target поколения и разрешённые read/write/rollback отношения. Фактическое поколение и применимость устанавливает отдельный текущий IC2 readback. Не выводить из schema 31, FTS 3 или A/B/C. |
| Допуск | Exact manifest и проверенное происхождение из принятого канала. Использовать уже допущенное доверие/подпись либо закреплённое подтверждение уполномоченного администратора. Новый issuer, CA и самовыдача прав не нужны. Приём в store не допускает переключение, START или data access. |

Каталог — содержимое защищённого store по ключу release ID. Достаточно
immutable manifest, привязанного provenance/admission и директории
релиза. Изменяемая индексная БД не нужна. Новый релиз добавляется тем
же CLI без commits в установщик. Однозначно уже принятый exact объект
можно вернуть после readback. Неясная публикация, отличный manifest
для ID или неполный объект — HOLD, без автоматического повтора.
Release-ID открывает только read-only проверку или обращение к принятому
объекту. Файловый переход требует отдельного подлинного допуска на
instance, from/to pins, op/attempt, область эффекта и действующие часы.

## 3. Реальные каталоги и владение

Из конфигурации экземпляра администратор задаёт три канонических
физических корня. **H** — stable Hermes home. **S** — sealed release
store вне H. **J** — административное состояние, locks и журнал, вне
targets и рабочего Gateway. Они открываются по владению, режиму и
устойчивому dirfd. Release не назначает эти пути. Selector symlink
не служит доказательством или путём запуска.

- H/hermes-agent — полное native-дерево принятого состава. Native receipt,
  FRIDAY-INSTALL и обязательный install stamp — отдельные роли по
  действующим форматам потребителей. Они участвуют в том же размещении
  и commit seal. Не выдавать исторический install marker за новую
  техническую квитанцию. Exact native 17 931 входит отдельно от
  установочных метаданных.
- H/plugins — фактический каталог загрузки. Управляются только
  перечисленные product code children, начиная с H/plugins/friday_rework
  при подтверждённом составе. Стабильный родитель не меняется. Локальные
  плагины и настройки отдельны. Необъяснимое пересечение с пользовательским
  или неизвестным путём блокирует операцию, не удаляется по префиксу.
- Stable данные в H и существующих связанных корнях остаются на месте:
  config/secrets, state DBs с WAL/sidecars, профили, память, receipts/ledgers,
  workspaces, document caches, runtime records и логи. Installer не
  кладёт их в release и не подменяет H целиком. Redirected roles учитывает
  B6 в точном P0/P1 inventory, не расширяя право записи установщика.
- S содержит проверенное предыдущее неизменное содержимое и новый релиз.
  На целевой FS H требуется локальная закрытая подготовительная копия
  managed roles и короткоживущие retire names для rename, не второй store.
  Старые физические роли сохраняются до однозначного readback и в пределах
  B6. J хранит current/previous как подтверждённые записи наблюдения.
  B8 привязывает START к фактическому составу и seal, не к selector.

Gateway не должен писать в допуск, S, J, locks или evidence. Установщик
не меняет аккаунты/ACL ради допуска. Если существующий stock layout требует
от Gateway запись в родительский H для state/socket/sidecar, не менять его
семантику самовольно. Совпадающий UID/права не доказывают защиту от
враждебного писателя. При недоказанной обязательной изоляции или
writer exclusion — конкретный HOLD данной среды. DEV, STAGING и PROD
не получают одинаковый credit от одинаковых имён путей.

## 4. Минимальный операторский CLI

| Предлагаемая команда | Обязательное поведение |
| --- | --- |
| friday release add INPUT | Принять пин/происхождение и положить точный объект в S. Без H и Gateway. |
| friday release verify ID | Read-only integrity/provenance точного store entry, без native acceptance. |
| friday install ID | Первое размещение файлов после отдельного exact допуска для пустого либо отдельно аттестованного H. Необъяснимые данные/managed paths — STOP, не разрешение стереть их. Истинное поколение не генерируется автоматически. |
| friday update ID | Один bounded file transaction по фактическому current, pinned target и готовым IC2/B6/B8 входам. Без встроенных вызовов systemctl и автоматического отката. FILE_COMMITTED отдельно от Gateway health. |
| friday status / friday recover --observe | Одна общая read-only функция. Возвращает текущий факт, фазу, CAS или его отсутствие и недостающий факт. Не восстанавливает, не чинит receipt, не запускает и не переигрывает. |

Один preflight объясняет администратору точную причину отказа. Ему не
нужно редактировать хеши или перемещать внутренние квитанции. Отдельная
cleanup команда не входит в R1. Нельзя удалять current/previous либо
объекты, указанные journal, HOLD, B6 или сроком хранения.

## 5. Поддерживаемая среда

Первый проверяемый профиль — обычный Linux x86_64 с утверждённым UID/GID,
действующим user/system manager по роли B8, закрытой границей сети и
физической FS с доказанными dirfd/no-follow, O_PATH и noatime при
необходимости, inode/режимами/xattr/ACL, flock, same-filesystem rename,
file+directory fsync. При несовпадении необходимой гранулярности
mount/FS или прав — STOP, не copy-over H. NFS, FUSE, неаттестованные
overlay и Windows-каталоги не получают переносимого credit. Точный
guest и live profile проверяются раздельно, без самовольной смены прав.

Tool Python и import sources закрепляются независимо от target runtime.
В staged guest известны locked CPython 3.14.7, SQLite 3.53.1 и 66+4
зависимости для ограниченного Gateway-only случая. Это не автоматическое
наследование file-only PASS под 3.14.4 и не право на запуск.
Потоковые копии и сверка ограничены байтами и временем, без полного
payload в памяти. Cap 2 GiB не доказывает runtime+workers fit.

## 6. Одна файловая транзакция, один достоверный исход

1. **До эффекта.** Проверить текущий deployment, exact target, часы и
   место, IC2 relation, отсутствие pending/UNKNOWN и B8 stopped writer
   exclusion, который удерживается до соответствующей передачи.
   Взять update lock, затем writer lock. Участники используют стабильные
   inode locks или доказанное исключение соответствующих writers.
   Внутри locks получить fresh физический CAS по корням/родителям,
   управляемым путям и отсутствиям, current/previous/seal, состоянию
   данных и пинам допуска. Нужен **P0 до самого раннего помещения
   кандидата в доступный H, выбора физического пути, возможного
   writable open или START**. Складирование инертных bytes в S —
   отдельное действие, не экспозиция.
2. **Подготовка и эффект.** Закрытый staging не виден runtime и не
   пересекается с данными. Подготовку в H не начинать до принятого P0.
   Один journal с exact op/attempt, planned roles,
   CAS/receipt/cut refs и durable intent перед первым изменением. Каждая
   смена имени — атомарный rename на соответствующей FS. Перед эффектом
   снова привязываются применимые CAS/parent и open locks. Изменения
   metadata от собственных разрешённых rename/mkdir явно входят в
   ожидаемый следующий срез. Не требовать неизменности каталога, который
   операция сама меняет. Не замещать незапланированные targets.
   Синхронизировать файлы до публикации и согласованные каталоги после.
   Набор из нескольких ролей не атомарен. Его защищают writer exclusion,
   запрет activation и HOLD до полного readback.
3. **Завершение.** Вновь проверить полный физический набор и
   exact bytes/modes, опубликовать new current receipt, сохранить
   retained pins и durable terminal, затем commit seal в том же
   journal. Файловый READY только при совпадении физической проекции, current
   и действительного seal. Выход — exact op/manifest IDs и file
   readback. Разрешение lifecycle здесь не выдаётся. Граница «target мог
   писать» фиксируется устойчиво до разрешённой передачи права writer
   или START в B8, чтобы потеря ответа не открыла code-only inverse.
4. **Неопределённость.** Таймаут, неизвестный эффект, новый объект,
   mixed set, потеря exclusion, missing seal или дрейф proof —
   HOLD_UNKNOWN с фактическим readback. Не повторять, не пересоздавать
   journal, не объявлять успех по истечению времени. Пока доказано,
   что target не писал и не мог писать, может быть отдельно принят
   ограниченный inverse под точными preimage/CAS и P0. После любой
   возможной записи, writable open или неоднозначного START — отдельный
   **P1** после подтверждённого чистого STOP, не P0 поверх P1, не
   code-only rollback и не START Core315 на изменённых данных. Если
   clean cut не доказан, сохранить raw/UNKNOWN, не выдавать его за P1.
   Допустимо лишь отдельно принятое совместимое forward recovery или
   восстановление с независимым readback B6.

CAS рабочего rename связывает конкретные dev/inode, open descriptors,
времена и динамические до/после. Для будущего restore не требуется
возвращать исходные inode. B6 доказывает lineage выбранного sealed cut,
полный отделённый инвентарь и свойства, исключение writers и сохранность
эффектов. Будущая принятая процедура после этого даёт **новый локальный
binding/CAS** в соответствующем контуре. Старый CAS, journal или seal
не редактируются, не переносятся как действующая власть и не
приравниваются по двум null. Исторический OR7/B6 same-object STOP
остаётся верным для того точного пакета.

## 7. Стыки с B6, B8 и IC2

Используются exact refs и digest проверенных записей в существующем
контуре evidence/journal. Нет нового issuer, транспорта или коллектора.

| Контур | Установщик передаёт | Обязательный ответ и отказ |
| --- | --- | --- |
| **B6 recovery** | Точный op/attempt, current/target/retained manifest и runtime/variant pins, roster stable data, redirects, absences, managed endpoints и journal. Fresh transaction CAS, epoch/cut, writer exclusion и latch возможной target write. | Ссылки и SHA принятых sealed P0 и отдельного P1, полный same-cut custody/inventory, lineage, readback и сохранённые UNKNOWN/ACK/effects. Для restore — отдельно reviewed effect, fresh local binding и admission. Нет P0 — нет экспозиции; нет доказанной post-write recovery — нет downgrade/повтора. |
| **B8 systemd** | Exact instance/unit и scope, ожидаемая service identity и политика активации, связанный op/attempt, release/receipt/runtime, fresh CAS/срез, exact окно и ограниченные effects. После file commit — exact физических путей, new current и seal refs. | Владелец B8 подтверждает штатный settled STOP с исключением писателей по тому же boot/manager epoch и полному ограниченному scope. Или отдельно — причинный START с доказательством штатного job/терминала, fresh InvocationID/PID/cgroup, selected bytes, health/D02 там, где допущены. Unknown/lost-response — сохранить эффект и read-only сверку, не повторять dispatch. ActiveState и локальный exit не proof. R3 HOLD/STOP остаётся, R4 и альтернативный маршрут не запускаются. |
| **IC2 compatibility** | Pins installed current, target native/project/variant manifest, declared data relation и cut ref. | Авторитетный same-cut credential-free descriptor с действующими поколениями, current identity, cohort/format, ledger/ACK/origin/WAL and sidecar, recovery/effect classes и reviewed verdict для точной пары. Unknown/mismatch блокируют зависимый эффект. Нет встроенных SQL export, migration, generation inference или no-replay executor. |

B8 не подтверждает сохранность P0/P1. B6 не выдаёт manager admission.
IC2 не выдаёт права установки или START. Исторический Source357
UNKNOWN, прежние HOLD и policy refusals остаются. Никакая строка
в журнале установщика их не переименовывает.

## 8. Один следующий офлайн-пакет, только после принятия R1

Предложенные места — scripts/friday_release.py, tests/test_friday_release.py
и короткое операторское описание в docs/native-installer.md. Один CLI
с существующими import-safe primitives. Ещё один модуль только при
доказанной необходимости. Достаточно argparse, pathlib, os/stat,
hashlib, json, fcntl. Нет сетевых зависимостей, hook, root issuer,
VM launcher, VHDX logic, scheduler, DB migrations или контроллера.

Один связный synthetic file-only пакет **новой схемы продукта**. Проверить
добавление второго релиза без правки кода, отказ на плохой пин/происхождение
и path/link, physical H/hermes-agent и H/plugins с неизменными sentinel
данными, retained previous, lock/CAS mismatch, потерю seal после rename
и fresh-process read-only HOLD. Отдельно доказать отказ на missing P0,
unbound B8/IC2 и post-write code-only inverse. Тестовые refs — лишь
синтетические входы, не эмитенты подлинных допусков. Никакого Gateway,
systemd, настоящей установки или восстановления. Не повторять принятый
OR7 gate, IC1 или VM qualification без изменившейся предпосылки.

Дальше нужны отдельные product installer review, разрешения B6/B8/IC2,
точный Source424 envelope с native/project mapping, разрешённый
detached тест и отдельный DEV transition. Источники R1:

- Core315 C2 9593af5307156dd69f11b2988d2fc5ddb80291fc58d23c58e4a0cf837e678917,
  консолидированный отчёт f924f2183152787f31f0ad0c72e915fca9cf991c5be1293a157b70624e8806ec,
  staging R3 e74db56fb7cea36feda854a585d00b4f3b29844c852c6faa02386ed4eb1ac81a.
- B5 R2 45cfcc2bd330673aa47ce6bfe93e4d007519a9b66c64c9c7990a87be04f09ea3,
  совместное независимое ревью e42d2f3812212e2a50c1db1342352766316e30606d542749ee05a40d15c4a6d2
  и B6 R2 90ea3ab3a4a36c8cafa3bb73bc6416e74bc6bf6ee54a90ea5fe519ff2000b651.
- B8 внутренний HOLD 7e5d522efde24b70e0047ca9f9cf59766a43b9ca84d14f6d61e2ebfca5f64a84,
  IC2 минимальное наблюдение fead0e3477a37fe880649fa73f0f69f9a876ed775cefce94df800927ceaf66c5.

Кими направляет точный R1 на независимое ревью Сола до решения об
имплементации. До этого код не начинать. RELEASE FREEZE сохраняется.
