# Астра — Installer narrow follow-up после re-review

**CONTROL:** `KIMI-ASTRA-PRODUCT-INSTALLER-CODE-CORRECTION-20261204-C2`.
**Scope:** только четыре остаточных findings original-Sol re-review. Без новых адаптеров/observers/collectors/CLI/framework, live/VM/DEV/Gateway/manager/product/native/integrated execution, real install/backup/restore или installed-tree reads. DeepSeek/Grok не использовать. OR7, architecture, historical reviews/receipts/journals/CAS не менять.

## Exact вход

Original-Sol re-review `/home/jericho/.cache/FRW-SOL-PRODUCT-INSTALLER-CODE-REREVIEW-20261203.1431q29u/REVIEW.json`, SHA `85c10b54f51766023909000d0545a38ffbeb9cfa883a44afbd84c18bc5d15032`: HOLD, 2P1+2P2. Reviewer воспроизвёл 73 tests; первые target-role и predecessor historical corrections подтверждены.

Exact corrected files, от которых продолжать:
- `scripts/friday_install.py` SHA `25734f484fc1dc1fe6aa5192f03a31086daf6ee01c17146fda0b2fa46aa57917`;
- `scripts/friday_release.py` SHA `207cbe74c1cbda8929b510536e5495b26b76961584cba788e876d52fb927909f`;
- `tests/test_friday_release.py` SHA `f79416cab33559457c02849bd3be52a4eaf307ea48dfec52e2cddeddbc352404`.

## Четыре обязательных исправления

1. **P1 `CURRENT-COMMIT-MISSES-LATE-PHYSICAL-DRIFT`.** Join physical inventory, permit и complete journal evidence в одну proven read-only stability boundary перед current FILE_COMMITTED. Использовать existing applicable coordination when held; standalone остаётся non-mutating и refuse on loss/ambiguity, без observer/retry. Не отбрасывать per-operation directory observations до общего final join. Recheck все participating observations перед credit. Tests повторяют late permit во время final journal scan, managed-role drift в том же окне и catalog drift во время final physical readback; один вызов не может вернуть FILE_COMMITTED, если немедленный fresh readback видит HOLD. Historical committed classification сохранить.

2. **P1 `VALIDATED-EVIDENCE-REPLIES-REMAIN-MUTABLE`.** На ingress detach каждый provider reply в bounded strict owned values ДО validation, как уже сделано в pre_quiesce. Не сохранять provider-owned source/target/custody dict/list references после проверки. Сформировать один canonical/immutable accepted J1 intent из owned snapshots и persisted exact approved bytes. Durable staged source/P0_SEAL_DONE/J1/final result обязаны использовать одни и те же validated snapshots. Tests: provider сохраняет returned objects и мутирует их после source, target и custody validation; повторить owned P0 archive mutation из review — FILE_COMMITTED при разных durable P0/J1 digests запрещён, mismatch отклоняется до placement. Valid controls проходят.

3. **P2 `ORIGINAL-OFD-IDENTITY-UNDER-FD-REUSE`.** В existing Lease anchor exact original open file description на весь lease (например, минимальный retained duplicate/reference той же OFD, если это достаточно), и проверять anchored reference, а не reusable numeric slot alone. Close/reuse исходного fd number для same-PID/same-inode new OFD не должен ни подменять custody, ни вызывать reacquire; downgrade/unlock через любой alias original OFD отклоняется. No replacement lock/no replay. Добавить fd-reuse mutation в дополнение к existing separate-OFD/downgrade controls; не создавать lock manager.

4. **P2 `COLD-CLI-ORDINARY-SOURCE-AND-early-refusals`.** Поддержать documented protected source topology из review: protected checkout root 0700, actual scripts dir 0775 и helper 0664, с no-follow ownership/exact sibling pinning и доказанной ancestor protection. Не chmod installed/source files и не ослаблять защиту вслепую; synthetic fixture должна отражать эту topology и ownership/group trust явно. Recognized release invocation с incompatible legacy flags и missing `-B` должен уходить в тот же bounded sanitized timed refusal, а не unbounded argparse stderr. Legacy non-release diagnostics сохранить. Добавить positive short write и expiry at final write: nonzero exit authoritative для любых irreversible emitted bytes, нет success/raw path/blocking. Existing exact-sibling symlink refusal и bounded aggregate/deadline controls сохранить.

## Regression blocker и проверка

Девять legacy affected cases остаются NOT_RUN по уже установленной missing matching authorized Hermes+original fixture/cli_guard причине. Не повторять поиск/retest и не создавать replacement environment. Четыре diagnostics отдельно.

Прогнать existing interpreter `PYTHONDONTWRITEBYTECODE=1 ... -B -m pytest -q -p no:cacheprovider -o addopts='' tests/test_friday_release.py tests/test_installer_cli_diagnostics.py`, AST и `git diff --check` dispatcher, без cache/pyc/new venv/network/product execution. Не расширять тестовую инфраструктуру.

Вернуть новый RESULT в reply на этот CONTROL: новые exact SHAs+immutable review snapshots, final focused count/log SHA, mapping findings -> code/tests, legacy blocker unchanged, live_effects=0, RELEASE FREEZE unchanged, original-Sol re-review required. Не переписывать старые RESULT/reviews и не выдавать author result за independent/operational PASS.
