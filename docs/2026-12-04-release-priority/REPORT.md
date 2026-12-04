# FRIDAY — Release Priority, 04.12.2026

## Результат

**`STOP_CONFIRMED_CURRENT_BOUND_NO_IMPLEMENTATION`. Работающий новый релиз не получен.** Новый native candidate, product payload, release ID и operational grants отсутствуют. Offline implementation/build CONTROL не выдавался. Это не заявление о принципиальной невозможности Hermes и не evidence фактического runtime failure нового кандидата: такого candidate не создано.

Действующая DEV/Core315 и данные этим этапом не изменялись. Не выполнялись native/product tests, build, Gateway, VM, systemd, install, START, STOP, model или внешние product operations. Плановый ориентир 20:00 МСК не использовался как HOLD bypass.

## Что было сделано

1. Зафиксирован exact Source424 parent: native commit/tree `781334eea4b9225a3e194faf0c241d9afe218634` / `7d90fdf1fc75a1cd5277a6ccf514e0e2b642136e`, source receipt SHA `0e3c9d551c410b384a75b9a19a63b6d822966d7bade83c4d528f7aa91fbf83c4`; project `052d49ddcd0e796012dc6f0fa73ca1ac8f975b9f` / `d9d9b9105be5fad47830c891dcd67810ae30098c`, 930 ролей и 35 retained-private variants. Это parent identity, не candidate.
2. Original Astra и original Sol независимо подготовили native и clean-install архитектуры C1. Перекрёстные non-author reviews дали конкретные HOLD, не PASS.
3. По одной консолидированной C2 correction на направление закрыты проектные неоднозначности: выбран один scoped synthetic unit, описаны preclaim ownership, accepted-work transfer, acyclic writer joins и future VM gates. Это **статические предложения**, не реализованное поведение.
4. C2 author STOP получили независимые non-author подтверждения. Новых correction cycles не начато; R1/R2/IC5/OR7/OR8/P1-entry не возобновлялись, их bytes/patches/credit не использовались.
5. Собственные read-only проверки Кими установили поддерживаемый native test runner и границы существующего build path.

## Подтверждённые блокирующие границы

### 1. Managed START и permit

C2 выбрала только synthetic user-manager case: `Type=notify`, `NotifyAccess=main`, `Restart=no`, `KillMode=mixed`, `TimeoutStartSec=145s`, `TimeoutStopSec=90s`, paired watchdog 30s, один canonical `J/start.permit`, без automatic restart, hooks и unintended activators.

Текущий `friday_start.ordinary_start/gateway_preflight` требует exact native generator. Project template имеет `Restart=always,KillMode=control-group`; native generator — `Restart=always,KillMode=mixed` и иные hooks/restart semantics. Выбранный unit не будет принят. Native startup также может обновить unit, а bootstrap/PM/recovery могут писать до предложенного strict claim.

`AssertPathExists` проверяет наличие пути, но не issuer, одноразовое consumption или predecessor disposition. В checked product callers отсутствует поддерживаемый consumer authentic one-shot START permit до первого product effect. Будущий owner grant сам по себе не изменяет эти interfaces.

### 2. Authority и разделение владельцев

Public `release-add/install` остаются `OFFLINE_ADMISSION_UNBOUND`; FixtureEvidence/FixtureApproval не являются product authority. Existing ADD/FRESH file primitives пригодны только в своей offline/file-only области.

Current H/S/J/lock/permit custody основан на EUID. При installer=runtime обычные DAC permissions не отделяют Gateway от grant. При разных UID текущие visibility/ownership checks и user-manager path не образуют доказанный совместимый path. Protected issuer/operator/runtime identity refs и OS custody для FRW-OR8-QUAL не предъявлены. Это **не доказывает их физическое отсутствие**; нельзя заменить их SHA, 0700, UID 0, fixture или старым DEV/Core315 допуском.

### 3. Launchable product вместо file commit

Source-only composition и FILE_COMMITTED не создают/не связывают launcher, resolved Python, обе PM generations/leases, config/profile/install identity, effective unit, START permit и READY. Historical file terminal нельзя дополнять permit/marker и продолжать считать тем же результатом.

Existing native launcher/stamp/PM primitives могут быть переиспользованы после отдельного допуска, но один supported pre-START identity/layout consumer пока не принят. Отсутствие готового production assembler — обычный остаток engineering, а не самостоятельное доказательство тупика. Universal installer, manifest v2, P0/P1, RMQ и миграция для выбранного fresh case не требуются.

### 4. Реальная локальная пользовательская функция

Selected scenario — один authenticated loopback API request к отдельному synthetic profile и одна TXT-правка через ordinary tools с exact expected bytes. Но ordinary profile требует Telegram/TrueConf; generic receiving-channel checks не покрывают API bearer; bearer не создаёт Friday `SessionSource + UserScope + ACL` для file scope.

Accepted 66+4 closure не включает `aiohttp` и семь transitive dependencies. В `uv.lock` закреплены имена/version/SHA восьми wheels, но actual accepted bytes/RECORD/platform closure не предъявлены. Real model owner/route также не закреплён. Direct CLI/library/control socket не заменяет product ingress; deterministic provider не доказывает inference.

### 5. Native STOP остаётся обязательным

C2 содержит конкретный план исправления admission cutoff, accepted Telegram/Base/API/FIFO custody, physical child/writer/executor/DB/status/log joins и truthful terminal/UNKNOWN/no-replay. Независимый reviewer не нашёл в этом описании второй непроходимой dependency, требующей нового manager/registry. Но ни одна строка этого плана не реализована и не проверена.

Existing parent `LAST_WRITER_BEFORE_CLEAN_UNPROVEN` и causal `HOLD_PRE_EFFECT_REQUEST_JOB_CORRELATION` сохраняются. PID disappearance, new READY, exit 75, stdout или VM Off не являются old clean STOP.

## Независимые заключения

| Предмет | Author C2 | Non-author final review |
|---|---|---|
| Native lifecycle | `STOP_NO_BOUND_MANAGED_START_CONSUMER`; document SHA `498af8798591bf9be77b2233522a47db46f59bc93cc3fe5400c2de8279e34020` | Original Sol `STOP_CONFIRMED_CURRENT_BOUND`; SHA `30337777f7287d20df1427fab9d947dcadc208f15045440a9b2b9cadd50e3753` |
| Fresh install/ingress | `STOP_TRUST_ON_CURRENT_EVIDENCE`; document SHA `1bcc25ea6e94cb86a5ba425862cdbd6f7bb866ce6ce041f6bc20312ad24208c4` | Original Astra `STOP_CONFIRMED_CURRENT_BOUND`; SHA `e58d399d3040388c131324f1af05ad31c0d284bc44b7652cb98a29236b596a17` |

Оба reviewer отделяют текущую несовместимость от универсальной невозможности. Отсутствие будущего grant не выдаётся за техническую невозможность. Новый implementation CONTROL не может быть выдан на C2.

## Test/build prerequisites, полученные без исполнения

- `scripts/run_tests.sh` должен вызываться из новой writable source copy с отдельно допущенным `HERMES_PYTHON`, без activate/bare pytest/PM sync. Runner требует явно разрешённых writes в candidate и controlled `/var/tmp`.
- Existing test venv имеет тот же pinned Python binary, но actual compatibility не проверена. `python-telegram-bot==22.8` отсутствует; mocked Telegram suites не являются real Telegram/F-02 credit.
- Production payload assembler отсутствует. Минимальный будущий остаток — одна узкая функция в существующем release-модуле, использующая `inventory/copy_tree/write_once`, actual build→payload receipt и closed v1 MANIFEST/ADMISSION. Test factories не могут быть product producer/authority.

Evidence: [agent-43 test map](evidence/AGENT43-NATIVE-TEST-RUNTIME.txt), [agent-44 build map](evidence/AGENT44-BUILD-PATH.txt).

## Граница продолжения

Никаких операторских действий, VM windows или grants сейчас не запрашивается. Полезный разрешённый путь исчерпан на независимо подтверждённой границе: нельзя получить безопасный release из этих inputs простым file-copy или очередным evidence receipt.

Возможное будущее возобновление требует **отдельного решения владельца о реальной authority/custody и поддерживаемом START consumer**, после которого могут быть рассмотрены bounded native/product changes. Настоящий отчёт не проектирует такой вариант и не запускает новый architectural cycle. Production Restart=always, Telegram/F-02, Core315 migration, DSH/A0 workers, полный V3, P0/P1/DR остаются вне данного synthetic case.

Machine decision: `analysis/2026-12-04-release-priority/RELEASE-PRIORITY-STOP-DECISION.json`. Все новые задания, author results и reviews включены в `evidence/`; прежние source trees/archives не дублируются.
