# FRIDAY Product Candidate — consolidated offline engineering report

**Период:** 03–04.12.2026  
**Статус:** четыре bounded offline пакета имеют independent code PASS; operational, real-recovery и installation gates остаются закрытыми.  
**Руководитель/интегратор:** Кими. Исполнители: оригинальные Астра и Сол, Kimi-owned agents с раздельными author/reviewer ролями. DeepSeek/Grok не использовались.

## 1. Практический курс и граница результата

Owner прекратил попытки использовать неизменный experimental OR7 вне его accepted file-only области. OR7, его manifests/receipts/journals/CAS и исторические verdicts не изменялись. Отдельный product candidate должен обеспечить поддерживаемые version-independent release installation/update, реальный Hermes layout, code/data separation, stopped full backup/fresh-filesystem restore и ordinary stock systemd lifecycle для обычного администратора.

Контролирующая архитектура:

- `PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md`, SHA-256 `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`;
- original-Sol `PASS_INTEGRATED_ARCHITECTURE`, review SHA-256 `9adf4c4a4a5164171c66e4057f3dd864b148d88c216a17c93236ac835562830d`.

Accepted nonblocking notes: не редактировать accepted bytes ради heading R1; specific legacy §§3/5 имеют приоритет над generic summaries; deferred directional edge source endpoint соответствует stopped source observations, target endpoint — qualified target declaration, не pre-placement target-store observation.

**Никакой результат этого отчёта не является live, integrated, real-recovery или installation PASS.** Source424 protected-A не установлена и не активирована. DEV/VM/Gateway/systemd manager/user data/credentials не затрагивались. P0/P1, UNKNOWN/no-replay и запрет post-Source424-write code-only rollback к Core315 сохраняются.

## 2. Уже принятые входы, которые не повторялись

Exact Core315 native/project inputs были восстановлены и независимо приняты ранее:

- 17 931 native roles, 235 212 888 bytes; 17 738 direct +33 original inverse +160 additional inverse;
- Astra RESULT SHA `9593af5307156dd69f11b2988d2fc5ddb80291fc58d23c58e4a0cf837e678917`;
- internal review SHA `2863c0943655c9f288477fe72beb4b36bb52e386f8052a3c0c5d19f9bebffc69`;
- original-Sol external scoped PASS SHA `2ec4f4a19781283318bff9a2747b316ff8d31ea89f208d1ec0c78dc38fc4508a`;
- R3 staging manifest SHA `e74db56fb7cea36feda854a585d00b4f3b29844c852c6faa02386ed4eb1ac81a`.

Они не переполучались и не переквалифицировались. Материальные payloads находятся в ранее принятом полном архиве `OR8-INTEGRATED-RECOVERY-CONSOLIDATED-REPORT-2026-12-03.tar.gz`, SHA-256 `654e304a636a226af0f898299297ed2768aaabe25e23c5028d64693d9901b4e9`. Новый архив ссылается на этот accepted input, но не дублирует большие байты без практической необходимости.

DSH/A0 read-only результат также сохранён: active upstream timer является observer, не updater; report SHA `2ed3384ac04a2718bb08183e04ed7a2abd64c829c8d535c3f5f074f93cd1aa74`. Ничего не отключалось, auto-update не разрабатывался.

## 3. Metadata G1 — independent offline PASS

- Implementation: `scripts/product_metadata.py`, SHA `74727228c5bb5906e51e706038f7ab7c5dcad6b82fde0c83a6eed739c542fde8`.
- Tests: `tests/test_product_metadata.py`, SHA `9e0e7cd479311455ae6978701dad6b942fab0f40b80b9df7dcd574805fdbbabd`.
- Core315 DRAFT declaration SHA `e9587e75a1610a7ddf5d8d32648658b8e9c77eca39d81aaaa7ada9ce8a6831e1`.
- Source424 DRAFT declaration SHA `a03c3a3c7f2ea1f67e0b494a04b8956712a9039a96da4d1171c6d0b36c13e671`.
- Final non-author review `PRODUCT-METADATA-G1-CODE-REVIEW-R3.json`, SHA `be788d2df4168cca76fc46ff792f2534e44512a134d5e09ea8c5438c04014b7d`.

Reviewer воспроизвёл 197 tests, 16 independent mutations и 4 vector hashes; P0/P1/P2=0. Приняты strict closed records, canonical encoding, generation/journal/effect semantics и DRAFT validators. Numeric generation IDs не присвоены; current/runtime credit отсутствует. Raw attestation/receipt/restore validators и product-command integration остаются deferred G2. Повторный поиск заведомо отсутствующего historical attestation не вёлся.

## 4. Recovery exact shared G1+G2 normal-wire — independent offline PASS

Exact G1:

- `scripts/friday_recovery_format.py`, SHA `cf7dd24b0000a7474d77b6cf4afde82d7f8d0ac374f5d2119617b5414942ce79`;
- `tests/test_product_recovery_format.py`, SHA `50a8b8912fea1c154a284272a53ddce342d83e5a215239485957665ad6e5e9a8`;
- non-author re-review `PRODUCT-RECOVERY-G1-CODE-REVIEW-R2.json`, SHA `ebd82ce089f9d720faa8acff97ef2c0a163b3c08ad2b878f7d88a9f186fe144e`.

80 tests воспроизведены; P0/P1/P2=0. Закрыты statvfs preflight, tar standard/custom timestamp consistency, directory child roster и запрет future digest fields в payload source observations. G1 остаётся format-only, без SQLite/genesis/restore/runtime credit.

После G1 PASS завершён author G2 `agent-opbeov7o` (Kimi-owned agent-31). Exact new files: `scripts/friday_recovery.py` SHA `1b1dc7f67080d7c4b746c046936c4b0cb95daea49fbb2ad7e156c2971656a167`, `tests/test_product_recovery.py` SHA `61871e610b8bc2d954fd1328866a185acd3ce215af05a50151b87b075e1a921a`; author RESULT SHA `1aa04f3e52f4da60bf184c60393c141dcf5ae0602a1e13b85208e7da1acc8c46`. Author run =130 passed (50 new G2 +80 unchanged G1), без warnings. Scope только synthetic typed normal-wire: pre-effect admissions/P1 verification, fresh non-null genesis/CAS, byte-exact history, closed raw inventory, canonical provenance/export/readback и durability faults. LEGACY_SOURCE_BINDING, product-command/J0/J1 integration, G3/G4 и real operations deferred. Kimi-owned non-author agent-30 воспроизвёл 130 tests, но дал HOLD: review SHA `032ebc9c6d69f552168e7bba52ea07d0787635b5a7a77b8ae06a2b0fb09d79cb`, P1=2/P2=1. Независимые mutations показали self-attested `optional_external_export` и 33 atime changes на target/bundle при RAW readback; stale-current test допускал неправильный alternative gate. Author correction `agent-58ixmrpw` завершена: RESULT SHA `292d82aa4d0324b109dbaf053061a43bc330cf66398a4e0108437ce25023b508`, 138 passed (57 G2+81 shared G1). Новые SHAs: G2 code `9117c5df4c35edf1254d3732dd2e9a27d36fc52dfaecea8a358fc643b53ea38b`, G2 tests `e439458d7406551b5dfec9d60e29dab29d8e4edb304a2a4c598cbcf4f392e28f`, shared G1 code `170a303c797b5ff489fdfa427d0dc3c9de06b68784f9150bbdacacac8264040a`, shared G1 tests `e8850174b04fb9d26a1938c54634176517b0364f81396721cd24475dbb3282c3`. Export expectation привязан к independent target admission, target/bundle reads no-atime, exact gate reasons восстановлены. Non-author re-review `agent-68285dc5` воспроизвёл 138 tests и закрыл все три прежних findings: review R2 SHA `cea3764e825047a31871eb02c6c219a42fd6008e79d9b60585969a27e39bbda1`. Осталась одна P1 — raw PermissionError/OSError на public descriptor open/close faults при отсутствии atime fallback. Author descriptor correction `agent-0ksc9om6` завершена: RESULT SHA `a921462c0f8c64337cec04147e6605712806a1191d18f87e79998949c88090da`, 145 passed (60 G2+85 shared G1). Exact SHAs: G2 code `c35cb9678f575983633f9421d8ab0fd6bd3c562ea73dde606b832d1e302f3cdb`, G2 tests `428d7273e73bf83613b1198456406c34673be0e911cd195ee810af509f46e881`, shared G1 code `8c04b8a985e887aec40dc2f5955959c261b23d833280e670d95f2c69e351f9f3`, shared G1 tests `aef88850690ee0d1909516fc49bd98a07a2ea88b2994762b44ab8639289e4cd3`. Final independent review R3: `PASS_OFFLINE_G1_G2_NORMAL_WIRE`, SHA `3298dc28752f94137474f4c5fce28aaa588c181ac8cdc67ab03f8d7735dd4a03`. Reviewer воспроизвёл 145 tests, выполнил 16 public descriptor fault scenarios и sampled prior controls; P0/P1/P2=0, FD leaks/double close/raw OS errors=0. Принятие относится только к exact SHAs выше и synthetic normal-wire G1+G2. Legacy/product-command/J0/J1 integration, G3/G4/G5, real recovery и operational/runtime credit остаются закрытыми.

## 5. Lifecycle — independent offline PASS

Author original Sol RESULT SHA `f8143abd3d9d54c1491b25280d872e090802c899542c599b148050dbc0a773ab`.

Exact files:

- `scripts/friday_lifecycle.py`, SHA `da6e8298e2a2daabe1d4352ca459be5026ab5b0e174a5acbe1f18fd2d951fc41`;
- `deploy/systemd/user/friday-gateway.service.template`, SHA `c67c5015e3a0ea416438903806c1f779965983c08ea79d3ad485487836266d77`;
- `tests/test_product_lifecycle.py`, SHA `1ebc8568760f36b37ef58884437af774ce76b94f388339e6be9ea480f2e23bb2`.

Kimi-owned non-author agent-32 independently подтвердил `PASS_OFFLINE_LIFECYCLE`: review `PRODUCT-LIFECYCLE-CODE-REVIEW-R1.json`, SHA `f3cde048f6cb131effe0866e9ae9e7d26cf5648947163f848b54fc002a58f162`; 46 focused tests, дополнительные pure/tmp_path mutations, rendered и unresolved-placeholder static verify; P0/P1/P2=0.

Подтверждены evidence/request separation, current health без подмены historical RESPONSE_UNKNOWN, permanent positive permit assertion для new activations, canonical protected permit path, no-follow/no-replace/fsync/readback и fail-closed stop/fence/J0 helpers. Это не manager/systemctl/Gateway execution.

До реального unit load обязательны отдельные проверки/допуски: actual unit/install/load/enablement и effective graph, real permit activation semantics, actual Hermes home/profile selector, native exit 75/78 против Restart policy, READY/watchdog, TERM/hooks/child writers и lost-response reconciliation. Static verify не даёт native runtime credit.

## 6. Installer — independent offline file-only PASS; legacy regression blocker сохранён

Astra C1 author RESULT SHA `6e03d6032398df40f1bdee11a0eb06738f54aa231d51983d18ad92f693584ca2`. Exact reviewed C1:

- `scripts/friday_install.py` SHA `37ee4a80ae0a1e0ec08ac51672d68db3da1a5d33fc06cb30a8c9c6a54099a012`;
- `scripts/friday_release.py` SHA `835bb88c0fd59e32b451651865c471b26ee670eb24e4802c9ca48fcfdb82ddc6`;
- `tests/test_friday_release.py` SHA `35471078f5de37b02c94595ca8069597cbf39d717572340a19b1663f76bf243e`.

Author и original Sol независимо воспроизвели 41 focused test =37 new +4 existing diagnostics. Это не full regression PASS и не code acceptance.

Original-Sol review SHA `d2ee11fc49ce4ce0139772752c9e882b6ac781df93dba2b6d98ca4266f9f2861`: HOLD, 4 P1 +2 P2:

1. target-only role мог заменить pre-existing unmanaged plugin child;
2. predecessor возвращал current `FILE_COMMITTED` при unresolved interrupted successor;
3. descriptor/PID checks не доказывали continuous exclusive flock custody;
4. writer roster появлялся только после STOP вместо pre-quiesce J0 binding;
5. directional fixture edge не связывал release/manifest/declaration/store/operation endpoints;
6. journal/output readback не был полностью bounded, final output/source-origin failure handling недостаточен.

Correction CONTROL `KIMI-ASTRA-PRODUCT-INSTALLER-CODE-CORRECTION-20261203-C1`, assignment SHA `5fba5c3737c5248631b65e0e179b34dc4373d9c23928c1dbbc6a8aa4abfe1a5b`, выполнен Астрой. Corrected author RESULT SHA `929e81b22df40451eac7929f94beb9da4f2644a7f55bda692f15ef47a040e49e`; новые exact SHAs: dispatcher `25734f484fc1dc1fe6aa5192f03a31086daf6ee01c17146fda0b2fa46aa57917`, release helper `207cbe74c1cbda8929b510536e5495b26b76961584cba788e876d52fb927909f`, tests `f79416cab33559457c02849bd3be52a4eaf307ea48dfec52e2cddeddbc352404`. Author final run =73 passed (69 file-only +4 diagnostics), log SHA `f3af8ef7327c536a536154735fc5da4f3bc86a3c9d5a39898d7910b372dfa7d2`. Original-Sol re-review CONTROL `KIMI-SOL-PRODUCT-INSTALLER-CODE-REREVIEW-20261203-C1`, assignment SHA `ec6ef77011b72ced17c86453d5e5dd9c7eb4be3d903b44b10ac8b0191e1ab083`, завершён: review SHA `85c10b54f51766023909000d0545a38ffbeb9cfa883a44afbd84c18bc5d15032`, 73 tests воспроизведены, но HOLD 2P1/2P2. Подтверждены исправления unmanaged target role и historical predecessor; остались late physical/journal drift, mutable provider replies после validation, original OFD identity при fd reuse и ordinary source-topology/early CLI handling. Второй narrow correction CONTROL `KIMI-ASTRA-PRODUCT-INSTALLER-CODE-CORRECTION-20261204-C2`, assignment SHA `e4d8184a0dca50cdf36c45cb63cfb9663ec83f059e97aebe181f3a4cf4bda865`, выполнен: author RESULT SHA `0206ff72233d8bae516f54878f88cef1a86b676e9fdd4c52c9cbc76c16f832d8`, 90 passed (86 file-only+4 diagnostics). Новые SHAs: dispatcher `1d756175039883bf102536e3a6bf3ac760290942c50117df42e02bd19bf01a66`, helper `3ad1e886fd543e706644a560f6adc77bf3dff4b8535049e2c0fd0f15035081bb`, tests `84ddd7cd542611d8680eaea97612a08fa476ab08baef2abafe44d6fca62d47c5`. Original-Sol review `KIMI-SOL-PRODUCT-INSTALLER-CODE-REREVIEW-20261204-C2` завершён: SHA `5788c9e78e5e9df05f29e8595b7f00e84e8b96b2757fda95043169441564bc1c`, 90 tests воспроизведены, все P1 и другие P2 закрыты. Единственный residual P2: blocked SIGALRM обходит deadline на blocking stdout. Architectural Simplicity reassessment разрешил один минимальный refusal/precondition correction без новых механизмов: CONTROL `KIMI-ASTRA-PRODUCT-INSTALLER-ALARM-CORRECTION-20261204-C1`, assignment SHA `0617ecd21c4418be85151f996d49f0306b8f7f60166e2dd04fd24609033ca404`. Author RESULT SHA `040b8b35020616148e33583f35e711786d27b829f1cbdd008897b2618e5a31c3`, 92 passed (88 file-only+4 diagnostics); dispatcher SHA `9c107e808973d1466070b3fb4f278dc2df1a3f9a8bec2d20b660e5eb13cf0b43`, tests SHA `26e56e4ae860fe5606448235c959a2916a5c04f6faf65d5edd4bbb073167390e`, release helper unchanged `3ad1e886fd543e706644a560f6adc77bf3dff4b8535049e2c0fd0f15035081bb`. Original-Sol focused review `KIMI-SOL-PRODUCT-INSTALLER-ALARM-REVIEW-20261204-C1` завершён `PASS_OFFLINE_FILE_ONLY`: review SHA `7e77c4ef0490dd51f0d35fce707238e41274a735da7cdfe17c9497970d7d6111`, 92 tests и 6 independent synthetic observations, findings=[]. Blocked-alarm guard закрыт, inherited mask/flags не меняются, ordinary unmasked verify PASS. Это scoped offline file-only code acceptance; operational/install/integrated authority отсутствует. Девять legacy regressions остаются NOT_RUN, поэтому full regression PASS не заявляется.

### Отдельный legacy-regression blocker

Девять directly affected cases не выполнены: три native/boundary и шесть recovery cases. Collection упирается в отсутствующий `hermes_cli` через `test_user_onboarding`; recovery дополнительно требует original pinned `FRIDAY_FIXTURE_EVIDENCE/cli_guard.py`. Сол проверил доступные сохранённые варианты и не нашёл matching authorized Hermes+fixture pairing. Новая fixture/environment, installed-DEV borrowing, unrelated Hermes/tools substitution и повторная археология запрещены.

Minimum residual proof: те же 9 cases в independently admitted clean exact-candidate checkout с matching authorized Hermes import composition и original pinned fixture/cli_guard, per-node results, без credentials/product runtime. Четыре passed diagnostics отдельно засчитаны, но не заменяют эти девять cases.

## 7. Сохранённые HOLD и будущие допуски

- IC5 R3/R4 и stopped causal B8 R2/R3 не продолжаются; monitor/collector/adapter семейства не создаются.
- Исторические OR7 B5/B6 STOP описывают границы experimental prototype, но не требуют превращать OR7 в universal installer.
- Recovery G3 semantic SQLite, G4 effect reconciliation и все real P0/P1 operations не начаты.
- `FRW-OR8-QUAL` остаётся Off/unchanged. Только concrete future admitted case может закрепить initial 4 vCPU/dynamic RAM max4 GiB при practical benefit и достаточной host RAM; resize не выполнялся.
- Отдельные CONTROL обязательны для integrated/recovery execution, real capture/restore и затем Source424 protected-A DEV install/acceptance. Одно разрешение не подразумевает следующее.

## 8. Критический путь

1. Bounded offline code/review завершены; сохранять exact accepted SHAs. Девять legacy regressions закрыть только при наличии matching authorized Hermes+original fixture, без новой среды или ослабления guards.
2. Реализовать и независимо проверить deferred tagged normal|legacy/product validators и Recovery G3/G4 только после выполнения их exact accepted prerequisites; не присваивать реальные generations без authoritative declarations.
3. Подготовить exact integrated/recovery CONTROL для существующей `FRW-OR8-QUAL`: same-boot inventory/custody rebind, concrete resources, P0/P1, fresh-FS restore/readback, lifecycle/health/D02/no-replay и independent execution review.
4. Только после independent integrated PASS запросить отдельный exact Source424 protected-A DEV install и product acceptance CONTROL с current stopped P0/P1 custody.
5. Post-write Core315 code-only rollback/START запрещён; UNKNOWN сохраняется и никогда не разрешается blind retry.

## 9. Архив и проверка

На точном содержимом `docs/2026-12-04-product-operational-reliability/files/` выполнен combined offline run: **480 passed, 0 failed**, 50,57 с; breakdown и предыдущие packaging-only omissions записаны в `TEST-RESULTS.json`. Во время укомплектования архива product-код не менялся: добавлены существующие `plugins/friday_rework/*.py` и top-level `scripts/*.py`, необходимые для автономного импорта dispatcher и четырёх diagnostics. Статическая проверка bundle: 15 accepted pins совпали, 55 JSON разобраны, 79 Python files прошли AST parse; pyc/pyo не созданы.

Архив содержит `REPORT.md`, `CONSOLE-REPORT.md`, `TEST-RESULTS.json`, полный `files/` с exact code/tests, DRAFT metadata, architecture/review chain, assignments, author results, focused logs и current-state/handoffs, а также `PAYLOAD-MANIFEST.json` и `SHA256SUMS`. Внешний `.tar.gz.sha256` обязателен. После сборки архив извлекается во fresh directory; included-file hashes и внешний SHA-256 проверяются, результат сохраняется рядом в `ARCHIVE-VERIFICATION.json`. Material Core315 native/project payloads не дублируются: их exact reviews/manifests включены, а принятый предыдущий архив идентифицирован SHA `654e304a636a226af0f898299297ed2768aaabe25e23c5028d64693d9901b4e9`. Это осознанное исключение больших уже принятых inputs, а не потерянный deliverable.
