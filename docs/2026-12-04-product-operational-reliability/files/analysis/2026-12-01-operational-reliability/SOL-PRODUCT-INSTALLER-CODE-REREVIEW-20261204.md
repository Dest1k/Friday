# Сол — independent review второго Installer correction

**CONTROL:** `KIMI-SOL-PRODUCT-INSTALLER-CODE-REREVIEW-20261204-C2`.
**Scope:** exact non-author review новых snapshots, focused reproduction и independent synthetic mutations. Не редактировать source; no live/VM/DEV/Gateway/manager/product/native/integrated execution, real install/backup/restore, installed-tree/user rows, new environment/network. DeepSeek/Grok не использовать.

## Exact subject

Astra RESULT `/home/jericho/.cache/FRW-ASTRA-PRODUCT-INSTALLER-CODE-CORRECTION-C2-1204.rBCsLXUL/RESULT.json`, SHA `0206ff72233d8bae516f54878f88cef1a86b676e9fdd4c52c9cbc76c16f832d8`.

Snapshot root `/home/jericho/.cache/FRW-ASTRA-PRODUCT-INSTALLER-CODE-CORRECTION-C2-1204.rBCsLXUL/snapshot`:
- `scripts/friday_install.py` SHA `1d756175039883bf102536e3a6bf3ac760290942c50117df42e02bd19bf01a66`;
- `scripts/friday_release.py` SHA `3ad1e886fd543e706644a560f6adc77bf3dff4b8535049e2c0fd0f15035081bb`;
- `tests/test_friday_release.py` SHA `84ddd7cd542611d8680eaea97612a08fa476ab08baef2abafe44d6fca62d47c5`.

Your previous re-review SHA `85c10b54f51766023909000d0545a38ffbeb9cfa883a44afbd84c18bc5d15032` = HOLD 2P1/2P2. Integrated R3 SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd` unchanged.

## Author run

Existing test-only interpreter, `PYTHONDONTWRITEBYTECODE=1 ... -B -m pytest -q -p no:cacheprovider -o addopts='' tests/test_friday_release.py tests/test_installer_cli_diagnostics.py`.

Author final exact: **90 passed =86 file-only +4 diagnostics**, log `focused-final-exact.txt` в author workspace, SHA `39704d144d1c8ee568fcc039d0b5579053dc5e19a70dac05b13e9fb6f3746e34`. Reproduce on exact files. Author result не independent/operational PASS.

## Four prior findings to close

1. `CURRENT-COMMIT-MISSES-LATE-PHYSICAL-DRIFT`: common read-only stability bracket retains per-op/catalog/event/receipt/seal identities+version pins, permit and managed/retained/stage leaves+store; final sweep no-follow and held Lease recheck, standalone no retries/flock. Independently repeat late permit, managed role and catalog drift across final physical/journal scans, and immediate fresh readback agreement. No current credit under ambiguity; historical separate.
2. `VALIDATED-EVIDENCE-REPLIES-REMAIN-MUTABLE`: bounded strict owned ingress for every provider reply, no retained provider refs, canonical approved J1 bytes and durable J0/STOP/staged/P0/J1/final joins. Repeat retained dict mutation after source/target/custody, including archive pin change after custody. No placement/credit with divergent durable decisions; valid control passes.
3. `ORIGINAL-OFD-IDENTITY-UNDER-FD-REUSE`: private duplicate anchors original EX OFD, F_DUPFD_QUERY+fdinfo under original clock; unsupported query refuses before acquisition, reused slot not closed/credited, unlock/downgrade lost custody remains HOLD. Independently test fd close/reuse same PID/inode and aliases, no reacquire/replay. No lock manager.
4. `COLD-CLI-ORDINARY-SOURCE-AND-EARLY-REFUSALS`: actual documented 0700 checkout/0775 scripts/0664 helper with same owner+group and protected ancestors works under ordinary -B without chmod; no-follow/exact sibling and insufficient ancestor protection still refuse. Incompatible legacy flags/missing -B bounded sanitized nonblocking; positive short write/final expiry nonzero even after irreversible bytes, legacy tail diagnostics preserved. No raw paths/success after failure.

Also preserve previously closed unmanaged target-only and interrupted successor controls, strict J0/J1/COMMIT_COMPLETE/fault cuts and deadline/aggregate bounds. No new adapter/collector/CLI/framework.

## Legacy blocker and verdict

Nine affected legacy cases remain NOT_RUN for already established missing authorized Hermes+original fixture/cli_guard. Do not repeat search/retest/reconstruct fixture. Keep explicit separate blocker; four diagnostics не замена.

Return `REVIEW.json` with `PASS_OFFLINE_FILE_ONLY` only if all findings closed on exact SHAs, otherwise concrete P0/P1/P2 HOLD. Include independent mutations/counts, exact SHAs, legacy status, live_effects=0, RELEASE FREEZE unchanged. Scoped PASS не даёт operational/install/integrated authority. Если HOLD, Кими пересмотрит подход по Architectural Simplicity Policy вместо автоматического следующего цикла.
