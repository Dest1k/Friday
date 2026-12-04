# FRIDAY — минимальный продуктовый установщик, архитектура R2

**На независимое ревью. Не исполнять.** R2 — один самостоятельный контракт
вместо R1 и его дополнения. Их байты и HOLD оригинального ревью сохраняются.
Установщик добавляет проверенный релиз, размещает полный набор файловых ролей
и наблюдает исход. Он не запускает Gateway, не мигрирует данные, не снимает
P0/P1 и не выполняет restore. Существующий администратор управляет штатным
процессом без участия LLM. Новых сервисов, issuer, адаптеров и контроллеров нет.

Core315 native 17 931/315 и project712 приняты только как отдельные exact
материалы. Выбран Source424 protected-A с 35 retained private variants.
Из этого не следуют новое release ID, готовый install envelope, реальное
поколение, stopped baseline, совместимость или допуск. Metadata R2 в отдельной
работе. Схему данных, которую ещё не приняли, не считаем авторитетной.

## 1. INSTALLER-ENTRY и REUSE-CLAIMS

**Единственный операторский вход — scripts/friday_install.py.** Сохранить
legacy plan/install/check/reconcile, текущие флаги, фазовый смысл и форматы
квитанций. Новые предлагаемые фазы того же парсера — release-add, release-verify,
release-install, release-update, release-status. Не делать отдельный bin или
парсер. release-status наблюдает также прерванные попытки, без исправлений.

После SafeParser, фиксации intake monotonic и безопасного чтения private --input
диспетчер распознаёт явно указанную release phase и точное versioned schema
**до legacy spec/decode/Budget**. В release lane действует свой finite typed
intake и бюджет от того же исходного времени. Несовпадение phase/schema,
неожиданное поле или неизвестный контракт отказывают до эффекта. Никакого
fallback в legacy path. Старый clock/intake и его поведение не меняются.
Общий unique полезен, но legacy read_json допускает нечисловые константы.
Новый decoder отдельно запрещает повтор ключа, NaN, Infinity и float overflow
с конечными типизированными диапазонами. Legacy ABI не меняется.

| Доказанный источник | Прямое использование или образец, без смены границы |
| --- | --- |
| scripts/friday_install.py:33–194,209–243,4999–5143 SHA b3d15037aebf9b635ddcdc1abbbb791392b74d934b4aa27f2b8e926809187e03. scripts/install_containment.py:1–8 SHA e877f76a1e4b373bf1fecf083aef9c2af24befba2c55b19b25bfd65ecbbad3f1. | Тот же диспетчер, безопасные типизированные отказы, private input, почасовой Budget в явно совпадающем контракте. Не тянуть containment/PM для файлов. publish:599–618 — fsync pattern, не атомарная публикация готового имени. reconcile:621–664 — read-only оригинальная PARTIAL без replay, не новая authority. install/finish_install:667–794 и inspect:1400–1473 остаются legacy bootstrap/inspection. |
| scripts/friday_native.py:21–51,104–142,163–365 SHA c1a405e05b1cd9ae8dc0fd78fd2e618843e6557d8f266778a2f6f8484533c9c5. scripts/friday_start.py:17–134,137–261,292–459 SHA 616768e3becd9315a2364ae47c38cf0296e35bb5676ec9202c0e4f63212167ca. | Сохраняются штатные bootstrap, source/stamp/profile, путевые и owner проверки, native start/health интерфейсы. complete не вызывается на уже запечатанном релизе. Read-only file status не импортирует или вызывает продукт и manager. Legacy start, который требует старый marker, не становится потребителем нового seal без отдельно принятой проверки. |
| scripts/friday_ordinary_install.py:371–628,2211–2312,22696–22832,23113,23418–23471 SHA d5b68fdb59886d6d750b0cfa8d139c1b6ef2c8c0711a77a28435b66685f4a0eb. | Доказанную import-safe узкую no-replace/dirfd операцию можно переиспользовать с held parent. Пофайловые preimage, intent и custody — образец. Historical update/rollback владеют точными слоями и могут писать/обращаться к manager. Это не whole-role commit, не B6 restore и не stock all-writer proof. |
| Принятый OR7 C2 package SHA 737a0ff4a6697c0b7e8e68703acc563aba940b416dddf1adf623be4f61cefa3e. deps/r5_release.py:64–73,96–101,116–143 SHA 806a955b819fae04faaf2989058f994a0ae780c879e92b3edd3a2f2074294af9. physical_activator.py:41–108,145–243,269–302,373–386,508–545,571–756 SHA d04221ec967a174733afff776f59af6a7033c3e5a6e6352e157b260c9c1dd096. | Образцы строгих relative names, exclusive durability, dirfd identity, CAS и intent/readback/seal. Не тянуть hardcoded cache, 3.14.4, A/B/C, inert physical layout, старый loader или синтетические поколения. Ни volume-wide memory read, ни OR7 fixed file limit не становятся product proof. |
| OR7 package_integrity.py:20–66 SHA 66bb869e93c176623066be1b76b247c48bbd6159f276d1295af5a3762322f636, deps/or2_release.py:86–110,145–173 SHA 68671a9e8c37e388e14beb68ef25997597f01ae3a4c9184d7fa067e3f83f0ad6. | Первый даёт **образец** streaming digest, но его path walk не закрывает protected dirfd identity. Второй показывает exact runtime/declaration binding, не готовый новый loader. Проверить поток, размер, lstat/owned fd и именованные parents отдельно под пределами нового режима. |

Один writer на канонический H. Protected stable admission lock относится
к экземпляру и каноническому parent+basename даже до существования H,
а не к inode сменяемого корня. Aliases обязаны совпасть по привязке или
отклоняться. Перед сменой legacy→release требуется отдельный принятый
instance handoff, current lineage и доказанное исключение старых писателей,
включая еще доступные старые binaries, прямые native/ordinary commands,
Gateway, workers и административные пути. Либо каждый использует принятый
тот же lock/admission, либо он доказуемо отказывает или недоступен до эффекта.
Новый lock не управляет ранее установленным старым бинарником. Handoff
публикуется под уже удержанным старым и новым исключением, без подмены
legacy markers. При неизвестной точке входа — HOLD, не новая ACL самовольно.

## 2. RELEASE-IDENTITY и release store

**Выбран внешний owner-backed opaque ID, не хэш манифеста.** Действующая
уполномоченная сторона релиза выделяет уникальный product-scoped ID до
генерации всех содержащих его байтов. В scope только безопасные ASCII
имена без путевых компонентов, зарезервированных имён и разделителей.
Выделение — проверяемая защищённая запись в принятом канале с product,
ID и внешней атрибуцией, без будущих хэшей и без install authority.

Единственный порядок: **allocation → source/payload/metadata attestations
→ final manifest → внешний exact admission**. Metadata может ссылаться на
выделенный ID, прежние exact releases и уже существующие пины, но не на
собственный или последующий digest. Отдельная проверяемая запись admission
закрепляет product+ID, raw SHA финального манифеста, allocation и
authenticated provenance. Manifest не включает эту позднюю запись или
любой digest, который транзитивно от него зависит. Сверяются exact bytes,
все ID/pin joins и доверенная роль. Хэш сам не удостоверяет издателя.

В versioned final manifest закреплены полный sorted roster с SHA, размерами,
типами и режимами, exact native receipt/project/variant, stamp и остальные
материальные metadata, source commit/tree, target runtime lock/dependencies
и authoritative declaration/compatibility pins, если они уже приняты.
Identity metadata и provenance не смешиваются с местными receipt.
Пустые существенные каталоги объявляются. Нет symlink, hardlink, special,
произвольных путей или executable hooks. Для R2 installer consume — directory
готовых regular files, а не произвольное распаковывание архива. Unknown
data declaration допускает только инертное хранение, не размещение.

Protected store S — физический каталог immutable объектов keyed by
product+ID. Под store custody проверяются целый объект и detached
admission, затем object публикуется exclusive/atomic name на своём FS и
fsync родителя. Одинаковый уже подтверждённый ID+SHA может быть прочитан
повторно. Уже выделенный ID с другим manifest, неподлинное происхождение
или неясный stage — HOLD. Новой БД каталога и ветвей по Source нет.
Не выдавать ранее неизвестные Core315 ID/поколения за исторические.

## 3. PHYSICAL-COMMIT-AND-LOCAL-EVIDENCE

H — стабильный физический Hermes home. S находится вне H. J — его
защищённое административное состояние вне сменяемых/восстанавливаемых
targets. J хранит имеющиеся unit scope, locks, permit, journal/evidence и
локальную install receipt. Права выдаёт действующий оператор, installer
их не расширяет. Service writes не могут изменить admission, S или J.
Привязка actual runtime задаётся путями и local receipt/seal, не selector
symlink. User data и redirected stable cohort остаются на месте.

| Логические pins | Физический эффект |
| --- | --- |
| Exact native files и **отдельный** exact raw SHA, bytes и mode install-stamp.json | Один rename root H/hermes-agent, нативный stamp уже вложен в проверенное дерево. Он одновременно часть полного физического inventory и отдельная metadata роль. Если upstream receipt исключает его, native-byte count и физический manifest различаются явно. Не размещать stamp второй операцией и не включать в него будущие local hashes. |
| Managed product-plugin pins | Каждый разрешённый H/plugins/&lt;child&gt; — отдельный непересекающийся root. H/plugins как родитель, прочие плагины и данные не заменяются. При первом создании только явно принятый пустой parent. |
| Exact hermes-agent.source.json | Соседний с деревом regular file и отдельное placement. Пин сверяется с помещённым деревом и roster, не с будущим runtime outcome. |
| H/FRIDAY-INSTALL.json и старые receipts | Исторические локальные свидетельства. Проверить и удержать прежние байты, mode, owner, identity или доказанное отсутствие. Marker не включается в release, не переписывается и не выдается как новый. На fresh он отсутствует. |

Пути размещения выбираются только из закрытой схемы, не из команд
артефакта. Пересечение/псевдонимы, symlinks, untrusted parents, чужой
managed child или несогласованный mount отказывают. Staging/retire names
создаются в защищённом участке того же FS, только после gate §5. План
содержит исходные absences и полностью проверенные preimages, включая
старый stamp, соседние receipt/marker, closed role rosters и предыдущие
local evidence. Для каждого old→retire и candidate→live сначала
durable intent, затем fd-relative no-replace/guarded rename, exact
readback и phase record. Compare-before-each effect по held parent/lock
и fresh CAS. Собственные ожидаемые изменения родителя проверяются как
дельта, не как необъяснимый drift. Fsync файлов и каталогов bottom-up,
обоих rename parents и новых ancestors где применимо. Раздельные
rename атомарны только по имени. Весь набор скрыт writer fence, не
выдаётся за атомарную группу. Cross-device copy/unlink не fallback.

**Producer локального доказательства — только release lane существующего
установщика.** Он после полной проверки активного и **всего** удержанного
прежнего состава публикует в J immutable typed instance receipt для
данного op/attempt. Условное имя формата friday.product.runtime-install.v1
до согласования с отдельно принятым metadata контрактом. Обязательные
поля закрепляют instance и canonical H binding, op/attempt, release ID
и final manifest SHA, runtime/native/project/variant, writer-fence/cut
и исходный prior receipt либо exact legacy-marker evidence, P0 и exact
IC2 ALLOW с поколениями **или** fresh-empty evidence и admission.
Record включает active/retained roster SHA, известные absences,
подтверждённую durability и предыдущий journal/readback tip.
Full retained composition — прямая сверка всех запланированных
прежних ролей и неизменённых граничных объектов, не только receipt/ID.
Stable data защищена принятой B6 custody, не читается новым scanner.

Сначала file/dir durability и receipt, потом один terminal **commit
seal**, связывающий raw SHA receipt, те же instance/op/manifest/cut
и проверенный tip. Receipt не включает будущий seal hash.
Release-status/read-only reconcile, B6 и обычный lifecycle потребляют
одну проверку exact receipt+seal, актуальных физических пинов и scope.
Без seal, current/durability readback или exact join нет FILE_COMMITTED.
Release-aware lifecycle не fallback-ит на старый FRIDAY-INSTALL.
Пока обязательный старый consumer не умеет этот join или не доказано
его отключение для режима, среда HOLD. Уборка удержанного допускается
лишь после закрытия P0/B6/journal зависимостей и по отдельному допуску.
Отдельный cleanup CLI не нужен в этой фазе.

## 4. LIFECYCLE-AND-WRITER-FENCE

Используется принятая обычная lifecycle R1. Текущий READY, обязательный
stock permit и исторический исход заявки — разные факты. R2 не
возвращает отвергнутый B8 causal/debug подход и не меняет исторический HOLD.
Постоянный positive AssertPathExists в trusted effective unit проверяет
один защищённый абсолютный путь permit вне H и restore. Enablement
существующего unit не меняется внутри файловой транзакции. Permit
crash-persistent, а не свойство живого процесса или receipt.

1. В одной авторизованной попытке coordinator удерживает protected stable
   admission lock. Проверяет manager scope, boot, unit/drop-ins, фактическое
   assertion, всех writers и все допустимые пути активации. Через
   утверждённый ordinary lifecycle закрывается permit с fsync родителя
   и точным readback его отсутствия. Это не STOP и не отмена pending job.
   Сначала урегулировать уже начатые jobs, затем допускается один
   согласованный stop. Удержание admission lock до остановки не заменяет
   writers locks, которые могут освободиться только после завершения
   их владельцев.
2. STOPPED_FENCED требует **положительного** clean stop исходной
   инстанции, разрешённых завершённых hooks, исключения всех писателей,
   trusted effective policy и доказанного отсутствия permit и
   релевантных очередных jobs. Forced, incomplete или unknown stop
   даёт raw/UNKNOWN evidence, не clean cut. Совпадающий UID/путь или
   статичная строка inactive сами ничего не доказывают. Проверить
   stable writer locks/identities после остановки. Не обещать защиту
   от враждебного доверенного UID или root, если такой границы нет.
3. Под непрерывным admission/writer exclusion от stopped proof и P0
   связываются instance, current+target releases, op/attempt, boot/epoch,
   cut, P0 seal/IC2 ALLOW и fresh CAS. Это тот же непрерывный fence через
   **первый stage в H, все placements, полный readback и file seal**.
   Перед каждым эффектом подтверждаются held locks, writer exclusion,
   отсутствие permit, ожидаемые jobs/parents и применимый CAS.
   Не передавать JSON как замену удерживаемому lock, не требовать
   взаимоисключающих повторных flock от B6 внутри уже удерживаемого
   контекста. J хранит durable in-progress intent даже при потере flock.
   Потеря fence/lock, неизвестный эффект, смешанный набор, срок или
   несовпадение readback — HOLD_UNKNOWN. Read-only сверка факта может
   получить новый lock, но не восстанавливает непрерывность и не
   исполняет заново старый шаг.
4. FILE_COMMITTED передаёт exact physical/receipt/seal и состояние fence
   обычному lifecycle, **с permit всё ещё отсутствующим**. Возврат
   отдельно допускается по свежему наблюдению, утверждённому
   current/runtime и recovery/meta gates. Перед самой ранней границей,
   способной допустить target writer, и обязательно **до публикации
   permit**, устойчиво записывается target_write_possible. Permit
   публикуется атомарно с durability, только через принятый lifecycle
   маршрут. Уже enable-нутый unit может активироваться вследствие
   разрешения, даже без ответа на запрос. Сначала наблюдение такого
   эффекта, затем не более одного отдельно допущенного START лишь
   при подтверждённом stopped без pending activation. Новый file lane
   сам не делает STOP/START, enable, restart, reload или повтор.
5. READY — текущие manager/process/expected installed release, нужные
   product health, heartbeat, профили/обязательные каналы по ordinary
   R1. ActiveState сам не достаточен. Текущий успешный READY может
   сосуществовать с исходным START_RESPONSE_UNKNOWN. Отдельные
   request result CONFIRMED, REFUSED_NO_EFFECT или RESPONSE_UNKNOWN
   не переписываются по здоровью поздней инстанции. Не требовать
   old B8 JobNew/JobRemoved causal chain или короткое debug/SLO окно.
   Не выдавать повторный dispatch при потере исходного ответа.

## 5. FRESH-AND-EXISTING-ADMISSION и стыки данных

| Ветвь | До первого H/data эффекта |
| --- | --- |
| **FRESH_INSTALL** | У того же авторизованного instance под stable locks доказано EMPTY: точный отсутствующий/пустой H и declared redirected roots без прежних managed/data объектов, prior writer, unit activation, permit или конфликтующей истории. Удержана неэкспонируемость. Нужен **явный** empty-cohort admission на точные from-absence/target/instance/attempt и права первого размещения. Это не lifecycle start permit, который отсутствует. Не выдумывать predecessor, P0 или generation. Если scope пустоты не доказан, не считать fresh. |
| **EXISTING_UPGRADE** | Непустой или неоднозначный вход. Принятый current lineage, same-cut STOPPED_FENCED, exact sealed P0 и attributable reviewed IC2 ALLOW для реальных current/target форматов/поколений и когорты. Всё под тем же op/attempt и непрерывным fence **до первого staging/exposure в H, writable open или data write**. Пустота одной директории или совпадение schema 31/FTS 3 ничего не заменяют. Неясная идентичность/данные или incompatibility — HOLD. |
| **RESTORE_TARGET** | Будущий отдельно допущенный B6 path, а не ветвь first install. Неэкспонируемый целевой объект с absent permit, независимым read-only lineage, exact sealed cut и целым inventory, режимами, отсутствиями и сохранёнными effects/UNKNOWN. После приёмки — fresh non-null local binding, не перенос старого dev/inode/CAS, разрешения START или переписывание прежнего journal. |

После возможной записи нужен отдельный P1 с поздними данными, ACK/receipts и
UNKNOWN при доказанном clean stop. Forced/unknown допускает raw custody
по отдельному решению, не P1. Запрещены P0-over-P1, code-only downgrade
и START Core315 на данных после возможной записи Source424. Допускаются
только отдельно принятые compatible forward recovery или независимое
detached восстановление с reconciliation. Pre-write inverse только по
отдельному допуску и доказанному отсутствию возможности записи.

B6 получает exact op/cut/writer/roster/manifest/receipt и возвращает
P0/P1 seals и custody/restore evidence. Обычный lifecycle получает exact
scope, receipt/seal и latch, возвращает STOPPED_FENCED или отдельный
current-health/request readback. IC2 получает exact current/target
native/project/variant pins и cut, возвращает authoritative current-cut
cohorts/generation/action decision. Unknown/mismatch блокирует эффект.
Installer не собирает сырые rows, не вычисляет поколения, не подписывает
lifecycle outcome и не реализует ни один из этих отдельных контуров.

## 6. Portability и OFFLINE-QUALIFICATION

Первый поддерживаемый профиль — обычный Linux x86_64 с проверенным
user manager, canonical H/S/J, UID/GID и доказанными dirfd/no-follow,
flock, rename same FS, file+directory fsync, нужными mode/ACL/xattrs и
согласованным noatime там, где он является инвариантом чтения.
Базовый native staged CPython 3.14.7 и SQLite 3.53.1 не дают
автоматический OR7 или product credit. Tool Python/ABI/import closure
закрепляется отдельно от release runtime. Достаточны закрытые byte/time
ceilings, streaming hashes/copy и ограниченный footprint. Нельзя
подменять проверенный interpreter или переносить заявленную семантику
на NFS, FUSE, неаттестованные overlay/Windows, DEV или PROD.

**После принятия R2** одна узкая file-only дельта под текущим входом.
В scripts/friday_install.py предлагается phase dispatcher с bounded
private input до legacy пути. Только новый контракт при необходимости
выносится в import-safe scripts/friday_release.py без main/CLI:
decode_release_input, admit_release, verify_release, commit_roles и
observe_release. Поддерживаемые примитивы берутся без копирования
всего OR7. argparse, os/stat, pathlib, hashlib, json, fcntl. Уточнить
docs/native-installer.md. Не добавлять систему управления, migration,
launch или restore helper.

Сохранить существующие pytest cold CLI/recovery
(tests/test_install_recovery.py:121–227), native/foreign inputs
(test_native_installer.py:42–405), lifetime/boundary
(test_installer_lifetime.py, test_installer_boundaries.py:23–83,102–274),
diagnostics (test_installer_cli_diagnostics.py:55–73) и ordinary custody
(test_ordinary_file_boundary_update.py:253–340). Не менять их PASS
критерии. Добавить при необходимости **один**
tests/test_installer_release_file_mode.py с tmp_path и точными случаями:

- test_release_dispatch_strict_and_legacy_unchanged — версия/phase,
  повторы ключей/non-finite, нет fallback, подлинные старые флаги/отказы.
- test_release_manifest_acyclic_and_immutable — external ID и exact
  manifest, wrong provenance/ID, path/links, exact stamps и streaming bytes.
- test_release_fresh_existing_and_writer_exclusion — пустота или exact
  P0+IC2, закрытый permit, held locks, ранее доступный legacy writer,
  непрерывность CAS, отсутствие exposure при отказе.
- test_release_role_commit_retention_and_faults — disjoint physical
  roles, полный retained set и fsync/seal, сломанный CAS, crash между
  rename и readback, mixed/unsealed HOLD и no repeated effect.
- test_release_cold_status_no_side_effects — холодный subprocess
  через документированное поддерживаемое чтение с Python -B, а не
  скрытым исключением только для pytest. Нет __pycache__, subprocess
  managers, secret reads, release import, создания lock/директории
  или иных записей. Если для защищённого источника нужен noatime,
  отсутствие поддерживаемого метода чтения — отказ. Новая диагностика
  выдаёт bounded class/phase из закрытых значений, не raw private path,
  argv, repr или OSError.filename.
- test_release_post_possible_write_no_inverse — persist latch до
  permit в синтетическом протоколе, отсутствие auto-start/restore и
  no-P0-over-P1. Никаких живых B8 эффектов.

Приёмка этой дельты file-only, без Gateway/systemd, VM/DEV, настоящей
установки, capture/restore или повторного OR7/IC1 gate. Для реального
перехода отдельны implementation review, gates B6/B8/IC2, exact
Source424 envelope, интеграционное доказательство и DEV admission.
RELEASE FREEZE и все прежние HOLD/отказы сохраняются.

### Точные архитектурные основания и статус

- R1 b379f8089c66bcb663be91171b55f2946b5d83bd673a51bc1035402fd738176e,
  addendum 9c0cc307561380cf3b7d8dea750bd3160e1b3634e4dee31f71185fce582b9d0e,
  original-Sol HOLD c20cf211ae427ba59a1c832be99ab661f2f6efdf5770cfb84ab92c3d992d8728.
- Обычный lifecycle R1 4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823
  с независимой архитектурной приёмкой b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc.
  Это не runtime admission. Исторический B8 HOLD и исходы не пересматриваются.
- Metadata R1 a45e67b3c23dcd8ff6abf159acdbb8527fa2bd6775243d7b393a6bfc46589e83
  и HOLD 51c971fb611ade47ef65e363567849663a433bad7c01d4f271f25f9491d0b821
  используются только для границ будущих полей. Реальных generation
  declarations этот R2 не создаёт и не принимает.
- B6 engineering STOP 90ea3ab3a4a36c8cafa3bb73bc6416e74bc6bf6ee54a90ea5fe519ff2000b651,
  Core315 C2 9593af5307156dd69f11b2988d2fc5ddb80291fc58d23c58e4a0cf837e678917,
  IC2 минимум fead0e3477a37fe880649fa73f0f69f9a876ed775cefce94df800927ceaf66c5.

Попросить у Кими focused original-Sol ревью одной точной редакции R2
по пяти P1 и двум P2. Имплементация, тесты, operational effects и
снятие HOLD этой архитектурой не разрешены.
