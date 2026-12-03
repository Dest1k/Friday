# Астра — единственная Installer output-clock correction

**CONTROL:** `KIMI-ASTRA-PRODUCT-INSTALLER-ALARM-CORRECTION-20261204-C1`.
**Scope:** только P2 `CLI-OUTPUT-CLOCK-REQUIRES-UNMASKED-ALARM` из original-Sol review SHA `5788c9e78e5e9df05f29e8595b7f00e84e8b96b2757fda95043169441564bc1c`. Никаких других изменений, новых coordinator/framework/observers, live/VM/DEV/Gateway/manager/product/native/integrated/real install/recovery. DeepSeek/Grok не использовать.

Exact C2 starting files:
- `scripts/friday_install.py` SHA `1d756175039883bf102536e3a6bf3ac760290942c50117df42e02bd19bf01a66`;
- `scripts/friday_release.py` SHA `3ad1e886fd543e706644a560f6adc77bf3dff4b8535049e2c0fd0f15035081bb`;
- `tests/test_friday_release.py` SHA `84ddd7cd542611d8680eaea97612a08fa476ab08baef2abafe44d6fca62d47c5`.

Reviewer воспроизвёл 90 tests и закрыл все P1. Единственный residual: caller с уже blocked SIGALRM и populated stdout pipe остаётся blocked после original deadline; harness завершил own child через 1.2s. Unmasked caller корректно exit2 `release_budget_expired`.

Минимальное безопасное решение: перед любым timed blocking output проверить текущий signal mask штатным `signal.pthread_sigmask` без изменения mask. Если SIGALRM blocked — отказать ДО blocking I/O fixed sanitized nonblocking best-effort diagnostic + nonzero. Не unblock чужой mask и не создавать thread/process/timer subsystem. Применить одинаковый precondition к non-FIFO diagnostics; FIFO existing nonblocking branch сохранить. Обычный unmasked approved clock, suffix-only short-write и authoritative nonzero после irreversible bytes не менять.

Добавить точные public/subprocess synthetic tests для blocked SIGALRM на populated stdout и non-FIFO diagnostic: завершение внутри original bound, fixed reason/nonzero, no hang/no product effect/no raw path. Valid unmasked control сохраняется. Не ослаблять уже closed stability/evidence/OFD/source-topology checks.

Девять legacy affected cases остаются NOT_RUN по установленному fixture blocker; не повторять поиск/retest. Прогнать existing interpreter focused `tests/test_friday_release.py tests/test_installer_cli_diagnostics.py`, AST/diff-check, no cache/pyc/new venv/network. Вернуть RESULT в reply на CONTROL с exact SHAs/snapshots/log и только focused original-Sol re-review required. При новом findings family Кими остановит направление по Architectural Simplicity; не расширять реализацию.
