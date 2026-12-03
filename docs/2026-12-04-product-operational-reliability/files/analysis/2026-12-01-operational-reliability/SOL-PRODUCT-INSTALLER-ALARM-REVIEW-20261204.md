# Сол — focused review Installer alarm guard

**CONTROL:** `KIMI-SOL-PRODUCT-INSTALLER-ALARM-REVIEW-20261204-C1`.
**Scope:** только закрытие `CLI-OUTPUT-CLOCK-REQUIRES-UNMASKED-ALARM` и regression sanity уже принятых C2 controls. No source edits/live/VM/DEV/Gateway/manager/product/native/integrated/real operations/new environment/network. DeepSeek/Grok не использовать.

Astra RESULT `/home/jericho/.cache/FRW-ASTRA-PRODUCT-INSTALLER-ALARM-CORRECTION-C1-1204.rkCTiJnr/RESULT.json`, SHA `040b8b35020616148e33583f35e711786d27b829f1cbdd008897b2618e5a31c3`.

Exact snapshots в том же workspace:
- `scripts/friday_install.py` SHA `9c107e808973d1466070b3fb4f278dc2df1a3f9a8bec2d20b660e5eb13cf0b43`;
- `tests/test_friday_release.py` SHA `26e56e4ae860fe5606448235c959a2916a5c04f6faf65d5edd4bbb073167390e`;
- unchanged `scripts/friday_release.py` SHA `3ad1e886fd543e706644a560f6adc77bf3dff4b8535049e2c0fd0f15035081bb`.

Your C2 review SHA `5788c9e78e5e9df05f29e8595b7f00e84e8b96b2757fda95043169441564bc1c`: все P1/P2 закрыты, кроме blocked SIGALRM на blocking output. Author теперь только query current thread mask через pthread_sigmask(SIG_BLOCK, empty), без изменения mask; blocked alarm => fixed `release_alarm_blocked`, exit2 до arming/timed output, повторная проверка перед flush/raw writes, timed non-FIFO diagnostic пропускается при blocked alarm. No unblock/thread/process/timer subsystem.

Author run: **92 passed =88 file-only+4 diagnostics**, log `focused.txt`, SHA `1a07b60e56b84c5c2e444b86676b21c0c4be34765bc2c8afc151eef948bf7ee3`. Воспроизведи existing interpreter command `tests/test_friday_release.py tests/test_installer_cli_diagnostics.py`.

Independently повтори populated stdout pipe + inherited blocked SIGALRM + short remaining deadline: быстрый nonzero/fixed sanitized diagnostic, no hang/no arming/product effect/no raw path; blocked stderr non-FIFO socket остаётся неизменным. Valid unmasked normal output, suffix-only short write, final expiry nonzero и уже closed C2 stability/provider/OFD/source-topology controls сохранить. Проверь, что query не меняет inherited mask/flags и early refusal не зависит от самого заблокированного alarm.

Девять legacy affected cases NOT_RUN по прежнему fixture blocker; не повторять поиск/retest. Верни REVIEW.json `PASS_OFFLINE_FILE_ONLY` при закрытии residual, иначе concrete HOLD. Exact SHAs/counts/mutations, legacy blocker, live_effects=0, RELEASE FREEZE unchanged; no operational/install authority. При новом defect family Кими остановит направление по Architectural Simplicity, а не продолжит цикл автоматически.
