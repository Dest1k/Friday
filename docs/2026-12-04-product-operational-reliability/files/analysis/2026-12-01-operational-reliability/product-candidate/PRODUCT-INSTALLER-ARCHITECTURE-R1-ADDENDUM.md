# FRIDAY — дополнение к архитектуре установщика R1

**Единый установщик, существующий вход.** R1 SHA-256
b379f8089c66bcb663be91171b55f2946b5d83bd673a51bc1035402fd738176e
сохраняется побайтно. Это дополнение заменяет в §1, §4 и §8 R1
идею отдельного CLI и уточняет примитивы и тесты. Остальной контракт
R1 действует без изменений. На независимое ревью передаются оба
точных документа. Ни код, ни запуск не допускаются этим текстом.

Главный вывод проверки: значительная часть R1 уже есть в продуктовом
установщике. Недостаёт **не второго установщика**, а режима принятого
release store и одной конечной транзакции целых физических ролей.
Нынешний bootstrap, update точного слоя и runtime start остаются
в своих принятых границах.

## 1. Что уже есть в продукте

Координаты относятся к указанным SHA текущих файлов. «Оставить» означает
сохранить контракт и тесты, не вызвать историческую операцию в новом режиме.

| Файл и проверенные места | Прямое переиспользование, граница |
| --- | --- |
| **scripts/friday_install.py** SHA b3d15037aebf9b635ddcdc1abbbb791392b74d934b4aa27f2b8e926809187e03. _source_runtime_module/SafeParser/diagnostics 33–194, main 4999–5040, 5094–5143. | Единственная существующая точка входа, typed refusal и безопасное представление статуса, общий старт монотонного бюджета перед вводом, исходные args и каноническая идентичность модуля. Новый release ввод проверяется отдельной строгой схемой того же диспетчера. Не передавать его в legacy spec_checked, commands или legacy Budget до проверки его собственных конечных часов. Новые ошибки не раскрывают имена private refs или argv. |
| **Тот же friday_install.py.** bootstrap_pin 209–243, spec_checked 300–421, commands 473–518, clean_environment/source_checked/composition_checked 521–596, install/finish_install 667–794, inspect 1400–1473. | Оставить исходные plan/install/check и точную native/overlay/launcher/profile validation. Пины интерпретатора и закрытое ввода окружение полезны как образец. Текущий bootstrap создаёт H и PARTIAL перед своей композицией, может подготавливать PM/worker/TLS и не является placement готового release после P0. inspect проверяет профили/worker receipts и не становится чистым store status. Source receipt — не полный manifest с admitted project/variant/runtime и storage custody. Legacy calls остаются действительными только в своём контракте. |
| **Тот же friday_install.py.** publish 599–618, partial_claim/reconcile 621–664, finish_install 782–792, resume_inputs/resume_harness 807–858, 917–985, cli_repair_bytes/replace 1941–1966. | Использовать понятия read-only PARTIAL, original attempt/hash/boot/deadline и bounded receipt. Текущий publish эксклюзивно открывает конечное имя до записи, значит не эквивалентен атомарной публикации. Один staged marker или repair отдельного beforeimage не есть seal многоролевой транзакции. Не расширять legacy reconcile до rebind, восстановления или запуска, не переиспользовать истёкшие часы. |
| **scripts/friday_native.py** SHA c1a405e05b1cd9ae8dc0fd78fd2e618843e6557d8f266778a2f6f8484533c9c5. profile_write/native_profile_check 21–51,104–134, install_stamp 137–142, complete/stage_worker_runtime/main 163–365. | Оставить native bootstrap, настоящие schema/receipt/stamp, launcher/plugin identity и установленные ожидания потребителей. complete не вызывается на уже запечатанном релизе. Profile/secret состояние не упаковывается в release. Исторический stamp не переписывается, новый file commit сам не выпускает legacy native install receipt. |
| **scripts/friday_start.py** SHA 616768e3becd9315a2364ae47c38cf0296e35bb5676ec9202c0e4f63212167ca. prerequisites/snapshot/unchanged 17–134, gateway_preflight/observation 137–261, launch/start/ordinary_start 292–459. | Сохранить принятую role/start boundary, доказательство наблюдаемого владельца, exact unit, runtime, D02 и отказ чужого user unit. Не импортировать и не вызывать из release file transaction/status. Файловый COMMITTED не даёт START. Связь release seal с B8 допускается только после отдельного принятия lifecycle; сам этот файл не доказывает текущую причинность B8. |
| **scripts/friday_ordinary_install.py** SHA d5b68fdb59886d6d750b0cfa8d139c1b6ef2c8c0711a77a28435b66685f4a0eb. SourceUpdateDirectories 371–503, rename_directory_noreplace 506–515, update_file_state_at/publish_update_file/restore_update_files 518–628, stopped_consumers/retained_build_lock/retained_pm_lock 2211–2312, project_current_update 22696–22832, update/rollback 23113,23418–23471. | Узко переиспользовать fd-relative no-replace после подтверждения родителя и проверенные правила inode/custody, explicit absence, intent-before-write и anti-replay. Патчевый update привязан к своей lineage, файлам, beforeimages и разрешённым rollback, не к произвольной полной паре. Пофайловое чтение в память и отдельный replace не есть streaming whole-role commit. Текущие stopped_consumers/locks могут обращаться к manager и менять lock names. Это не read-only status и не доказанное исключение writers для новой роли, особенно когда lock находится в заменяемом дереве. Старый rollback не B6 restore. |
| **scripts/install_containment.py:1–8** SHA e877f76a1e4b373bf1fecf083aef9c2af24befba2c55b19b25bfd65ecbbad3f1 и **docs/native-installer.md:12–44** SHA e45889142ed905e4838d09949f626ec5129ec72158f51fb1211223f7e1348927. | Использовать уже существующий finite Budget API при совпадении исходных часов. Не вызывать Containment/PM для копирования файлов или состояния. Сохранить изложенные legacy CLI и разделение readiness, launch и acceptance. Upstream metadata observers в deploy/systemd не подменяют Gateway и не включаются в updater. |

Уточнение матрицы R1. Общий runtime_primitives.read_json отвергает
дубликаты через unique, но не запрещает NaN/Infinity и не делает
произвольные поля конечными. Для нового versioned envelope нужен
локальный strict decode с parse_constant refusal и конечными
типизированными пределами, в том числе для float overflow. Не менять
семантику чтения исторических квитанций ради нового формата.
Примитивы OR7 из R1 остаются вторым источником проверенных свойств
(streaming inventory, durable stage/journal/seal), а не вторым входом.

## 2. Разрыв с R1 и минимальный шов

1. **Один операторский вход.** Использовать scripts/friday_install.py
   и его явную команду/phase, с прежним обязательным private --input.
   Рабочие имена новых фаз для ревью — release-add, release-verify,
   release-install, release-update, release-status. Это отображение
   концептуальных команд из R1, не ещё один CLI. release-status
   наблюдает и прерванные транзакции, отдельная «команда восстановления»
   не нужна. Новый явно версионированный input dispatch не падает в
   legacy install/reconcile. Legacy install --input и остальные
   действующие flags/defaults остаются с прежним смыслом.
2. **Не дублировать уже имеющиеся функции.** Добавить только строгое
   распознавание prepared release input и каталога, streaming closed
   inventory, guarded stage publication, physical managed-role
   transaction с журналом/retained previous и read-only наблюдение.
   Использовать подходящие import-safe функции существующих модулей.
   Если их границы несовместимы, допустим один небольшой импортируемый
   модуль scripts/friday_release.py без main, standalone parser, службы
   и своей копии bootstrap/stop/start. Нового bin/entrypoint нет.
   release-install и release-update различают доказанные EMPTY и
   принятый current, но используют одну файловую транзакцию.
3. **Один писатель на экземпляр.** Новый release mode распознаётся
   по защищённому exact instance binding, не по имени каталога и не
   по произвольному marker. Для legacy → release нужен отдельный
   принятый mode handoff с фактическим H/current, custody и
   совместимостью. Не редактировать legacy receipts ради adoption.
   Перед первой записью проверить, что старые mutating verbs на том
   же H либо совместимы с принятыми stable locks/admission, либо
   отказывают до эффекта. Handoff связывает остановку старых владельцев,
   актуальные права/пути вызова и публикацию binding под уже удержанным
   исключением писателей. Новый lock не исключает старый бинарник,
   если тот им не пользуется. Проверить и прежние доступные точки входа,
   не только изменённый парсер. Несовместимый legacy bootstrap, ordinary
   update/rollback или launch не получает подменённый вход. Если
   полноценная связка недоказана, H остаётся HOLD для смены режима.
   Для остальных экземпляров существующее поведение неизменно.
4. **Закрытые полномочия.** Новые status/verify не импортируют код
   артефакта и не обращаются к продукту, manager или secret sources.
   Для file transition нужны exact current/target/cut, fresh CAS,
   сохранённые P0, IC2 verdict и B8 writer exclusion. Отдельны
   publication/health, состояние сохранности и technical effect
   admission. Не подменять отсутствие writer или старый marker
   доказанным STOP. Durable latch возможной target write до передачи
   B8, P1 после возможного эффекта, исторические UNKNOWN/отказы
   без повтора, post-write code-only inverse запрещён.
   Не создавать rebind, capture/restore framework или issuer в этом
   пакете. Все интеграционные эффекты требуют отдельных допусков.

Существенный остаток — не следствие размера старого файла. В проверенных
product paths нет принятого контракта, который одновременно принимает
новый immutable release без ветки по Source, связывает full-role
physical commit со свежим CAS и P0/P1 и наблюдает mixed/unsealed исход
без изменения предыдущей истории. Нынешние точные patch/rollback
цепочки и OR7 file-only PASS остаются ценны в своей области.

## 3. Существующие тесты не заменять

| Текущий набор | Что защищает и что сохранить |
| --- | --- |
| tests/test_native_installer.py:42–169,180–246,250–405 | Exact input/donor/source, новый и чужой H, retained partial, privacy/secret boundary, pin и schema refusals, различие template/readiness/native start. |
| tests/test_install_recovery.py:32–117,121–154,158–227 | Capability до home write, safe diagnostics, original attempt/deadline, read-only reconcile даже на expired/pause/cancel и clean process без preload. |
| tests/test_installer_lifetime.py:24–52,60–123,138+ | Исходный containment/lifetime, ambiguous/missing monitor, запрет fallback на writable/read-only replay, барьер перед эффектом и точный cleanup. |
| tests/test_installer_boundaries.py:23–83,102–168,201–274 | Intake clock, reserve и final publication, deadline без фальшивого PASS, сохранение STOP_UNCONFIRMED и защиту от untrusted error. |
| tests/test_installer_cli_diagnostics.py:55–73, tests/test_ordinary_file_boundary_update.py:253–340 | Закрытые diagnostics и каноническая module identity; ordinary held locks, отказ foreign same-bytes inode, отсутствие повторов, область own-file rollback. |

После принятия архитектуры добавить только дельту в существующие pytest
наборы или один узкий test module при необходимой изоляции. New typed
phase и legacy CLI остаются взаимоисключающими и ведут себя как прежде
на своих входах. В tmp_path проверить две pinned версии без правки кода,
streamed provenance/schema/NaN/links, exact physical роли со стабильным
data sentinel, legacy writer collision до эффекта, отсутствующий
P0/непринятый B8/IC2, changed CAS, прерывание между ролями/без seal и
fresh-process read-only HOLD. Отрицательный post-write inverse оставляет
данные и историю неизменными. Не запускать stock Gateway/systemd,
реальную установку или restore. Старые suite не расширять повторением
неизменённых OR7/IC1/VM проверок. В рамках подготовки этого текста
тесты, product code и подпроцессы установщика не запускались.

Кими направляет Солу **пару точных документов**. Ревью дельты оценивает
единственный вход, изоляцию legacy, точность переиспользования и
достаточность новых file-only проверок. Вывод по прежнему R1 не
распространяет допуск на это дополнение. До отдельной приёмки
имплементацию не начинать. HOLD, отказ политик и RELEASE FREEZE сохранены.
