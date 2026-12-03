# Sol — accepted offline ordinary lifecycle implementation

**CONTROL:** `KIMI-SOL-PRODUCT-LIFECYCLE-OFFLINE-IMPL-20261203-C1`.
**Authority:** bounded offline implementation after independent lifecycle and integrated architecture PASS. No live systemctl/manager/Gateway/DEV/VM contact, product/native/integrated execution, real install/backup/restore or new observer/collector/service manager. DeepSeek/Grok not used.

## Accepted architecture

- Lifecycle R1 SHA `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823`; independent PASS review `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`.
- Integrated R3 SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`; integrated PASS review `9adf4c4a4a5164171c66e4057f3dd864b148d88c216a17c93236ac835562830d`.

Do not modify accepted R3 bytes for its cosmetic heading. Correct the two nonblocking stale source anchors only in new implementation comments/references if needed; do not revive B8 causal/debug logic. Sol owns this implementation and will not review his own code.

## Exact offline package

1. `scripts/friday_lifecycle.py`: stdlib import-safe pure/file helper without main or systemctl subprocess. Normalize synthetic manager/product observations into `READY`, `ACTIVE_NOT_READY`, `STOPPED_CLEAN`, `STOPPED_FENCED`, `STOPPED_UNQUALIFIED`, `TRANSITION_UNKNOWN/HOLD`; keep current health separate from `CONFIRMED | REFUSED_NO_EFFECT | RESPONSE_UNKNOWN`. Include bounded current-instance identity/heartbeat checks and no inference of original request success from later health.
2. Implement start-permit file helpers only for explicit caller-owned roots, with canonical non-symlink parent/custody checks, atomic no-replace publication/removal as appropriate, file+parent fsync and exact readback. Tests use tmp_path only. Permit is not a writer lock, STOP or proof that pending activation ceased.
3. `deploy/systemd/user/friday-gateway.service.template`: minimal stock user unit with `Type=notify`, `NotifyAccess=main`, ordinary `Restart=always`, finite start/stop/watchdog/rate limits as justified, `KillMode=control-group`, SIGTERM shutdown and positive `AssertPathExists=` for the protected permit. Keep enablement/start/reload outside file-only installer and template rendering. No debug logging, event monitor, temporary runtime edit, B8 SLO or synthetic sleep.
4. `tests/test_product_lifecycle.py`: existing pytest function/tmp_path/monkeypatch style. Cover current READY after automatic restart with original UNKNOWN, stale/changing PID/InvocationID/home/release/heartbeat, idle vs busy, clean/forced/hook-failure stop, absent permit not stopping active/pending activation, expected permit unlink J0 phase vs unexpected crash/fence loss, atomic permit publish/readback and no auto-start/enable/duplicate dispatch. Render and statically validate template without contacting a manager.
5. If available, use bounded stock `systemd-analyze verify` only on an isolated rendered synthetic unit/dependency set; this is static parsing, not unit load/start or runtime qualification. Report exact command/version and skip with concrete reason if not available rather than installing anything.
6. Do not modify installer/recovery/metadata files owned by other executors, OR7 or unrelated product tests. No new service manager, collector, observer or qualification framework.

Use the existing test-only interpreter where possible: `/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python`, with `PYTHONDONTWRITEBYTECODE=1 -B -m pytest -q -p no:cacheprovider -o addopts='' tests/test_product_lifecycle.py`.

Return queue RESULT with changed files+SHA, exact author-test/static-verify commands/counts and remaining real systemd/Gateway admissions. Author tests are not independent review; a separate non-author code review follows. Preserve all HOLDs and RELEASE FREEZE outside this accepted package.
