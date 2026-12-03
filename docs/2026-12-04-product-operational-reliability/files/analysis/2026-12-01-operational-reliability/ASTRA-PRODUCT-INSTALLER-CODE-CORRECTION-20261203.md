# Астра — адресное исправление Installer offline C1

**CONTROL:** `KIMI-ASTRA-PRODUCT-INSTALLER-CODE-CORRECTION-20261203-C1`.
**Scope:** только исправление exact Installer C1 по независимому review Сола и focused synthetic regressions. Не новый адаптер/CLI/framework, не live/VM/DEV/Gateway/manager/product/native/integrated execution, не real install/backup/restore. DeepSeek/Grok не использовать. OR7, architecture, historical reviews/receipts/journals/CAS не менять.

## Первичный verdict

Original-Sol review: `/home/jericho/.cache/FRW-SOL-PRODUCT-INSTALLER-CODE-REVIEW-20261203.t6g3q4pn/REVIEW.json`, SHA-256 `d2ee11fc49ce4ce0139772752c9e882b6ac781df93dba2b6d98ca4266f9f2861`, verdict `HOLD`, P1=4/P2=2.

Exact reviewed C1:
- `scripts/friday_install.py` SHA `37ee4a80ae0a1e0ec08ac51672d68db3da1a5d33fc06cb30a8c9c6a54099a012`;
- `scripts/friday_release.py` SHA `835bb88c0fd59e32b451651865c471b26ee670eb24e4802c9ca48fcfdb82ddc6`;
- `tests/test_friday_release.py` SHA `35471078f5de37b02c94595ca8069597cbf39d717572340a19b1663f76bf243e`.

Accepted Integrated R3 SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd` и architecture PASS `9adf4c4a4a5164171c66e4057f3dd864b148d88c216a17c93236ac835562830d` остаются основанием. Reviewer ничего не редактировал; 41 focused case (37 new +4 diagnostics) воспроизведён, но это не code PASS.

## Обязательные шесть corrections

1. **P1 `TARGET-ROLE-CAN-REPLACE-UNMANAGED-CHILD`.** Source-managed membership связывать с accepted predecessor manifest/receipt или separately attributed legacy source roster. Target-only child требует proved absence до J1; положительное source ownership допускается только из accepted evidence. Retire только source-managed roles. Добавить refusal для occupied unmanaged target-only B и valid cases absent new/removed previously managed. Воспроизвести исходную mutation: predecessor plugin A, target добавляет B поверх unmanaged B — старые B bytes не могут быть заменены.

2. **P1 `REQUESTED-OP-IS-NOT-CURRENT-COMMIT`.** Operational `FILE_COMMITTED` только для unambiguous current head без unresolved successor. Predecessor при interrupted successor — historical evidence, не current committed status. Current readback перепроверяет journal scope. Reuse predecessor physical validation в update admission с phase-appropriate permit expectation. Tests: interrupted typed successor сразу после permit unlink, inconsistent predecessor placement/retention, explicit historical vs current result; все read-only/no replay.

3. **P1 `EXCLUSIVE-LOCK-CONTINUITY-UNPROVED`.** На каждом required P0/J1/placement/terminal boundary проверять фактически held original exclusive lock, а не только PID/fd/named identity. Lost/unknown custody = HOLD без replacement/reacquire/JSON-as-lock. Выбрать минимальную stock OS/direct-descriptor проверку без нового observer/lock framework; не снимать оригинальный lock ради проверки. Tests реально ослабляют/теряют исходную custody перед J1 и перед terminal credit и требуют refusal/no effects/no replay; competition-only test недостаточен.

4. **P1 `J0-WRITER-ROSTER-ARRIVES-AFTER-STOP`.** Expected complete writer roster должен быть bound в pre-quiesce admission и durable J0/STOP challenge до permit removal/STOP. Subsequent stopped observation сравнивается с этим exact roster под тем же coordination перед recovery/J1. Добавить changed/incomplete roster refusals и valid unchanged control; synthetic inputs only, no manager.

5. **P2 `DIRECTIONAL-FIXTURE-ENDPOINTS`.** Synthetic authenticated custody edge включает source/target release+manifest+declaration+relevant store/generation endpoints и operation, а не только два generation labels. J1/IC2 tuple точно joins эти pins. Source endpoint соответствует stopped source observations, target endpoint — qualified target declaration, не pre-placement target-store observation. Same-generation/wrong-declaration и wrong operation/release/manifest/store refusals; valid exact control. Production IC2 остаётся deferred.

6. **P2 `BOUNDED-READBACK-AND-COLD-CLI-OUTPUT`.** Единый original clock/deadline действует на journal reads, current/prior scans, serialization/write/flush и финальный result. Не удерживать неограниченный aggregate decoded journal; bound records+aggregate bytes или streaming по существующему дизайну. Serialization/flush failures дают fixed reason без raw paths и не выдают success. Cold dispatcher работает с required `-B` без скрытого `-I`; namespace/helper source origin проверяется до load по documented supported isolated interpreter policy, legacy ABI сохраняется. Tests: expiry during readback/output, aggregate bound, final-output failure, wrong helper origin и обычные success/diagnostics.

## Legacy regression blocker — не археологизировать

Сол подтвердил: 9 affected cases не выполнены из-за отсутствия matching authorized Hermes import composition и original pinned `FRIDAY_FIXTURE_EVIDENCE/cli_guard.py`; подходящей saved source+fixture пары не найдено. Не создавать replacement fixture/environment, не читать installed DEV tree, не заимствовать unrelated Hermes/tools и не повторять поиск. Сохранить это явно как residual regression evidence blocker, отдельно от focused code tests.

Minimum remaining external proof: те же 9 cases в independently admitted clean exact-candidate checkout с matching authorized Hermes composition и original pinned fixture/cli_guard, per-node results, без credentials/product runtime. Четыре passed diagnostics не заменяют эти cases.

## Проверка и результат

Использовать existing test-only interpreter из C1 RESULT, `PYTHONDONTWRITEBYTECODE=1 ... -B -m pytest -q -p no:cacheprovider -o addopts='' tests/test_friday_release.py tests/test_installer_cli_diagnostics.py`; добавить точные regressions в существующий test file. Прогнать focused suite, AST/`git diff --check` для изменённого dispatcher, без cache/pyc/new venv/network. Не запускать real install/product.

Вернуть новый RESULT через тот же task/attempt/epoch в reply на этот CONTROL: exact new file SHAs и отдельные immutable review snapshots под своим cache workspace, command/count/log SHAs, mapping каждого finding -> code/tests, legacy blocker unchanged, live_effects=0, RELEASE FREEZE unchanged, original-Sol re-review required. Не выдавать author result за independent или operational PASS. Не начинать G2 product integration/lifecycle/real operations.
