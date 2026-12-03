# Sol — independent installer offline code review

**CONTROL:** `KIMI-SOL-PRODUCT-INSTALLER-CODE-REVIEW-20261203-C1`.
**Scope:** independent code review of exact snapshots, focused test reproduction and bounded analysis of blocked legacy regressions. No source edits, live/VM/DEV/Gateway/product/native/integrated execution, real install/backup/restore, installed-tree/user rows or new fixture environment. DeepSeek/Grok not used.

## Exact subject

Author RESULT `/home/jericho/.cache/FRW-ASTRA-PRODUCT-INSTALLER-OFFLINE-IMPL-C1-1203.g9bjPOHz/RESULT.json`, SHA `6e03d6032398df40f1bdee11a0eb06738f54aa231d51983d18ad92f693584ca2`.

Review snapshots (workspace hashes matched at author completion):

- `.../snapshot/scripts/friday_install.py`, SHA `37ee4a80ae0a1e0ec08ac51672d68db3da1a5d33fc06cb30a8c9c6a54099a012`.
- `.../snapshot/scripts/friday_release.py`, SHA `835bb88c0fd59e32b451651865c471b26ee670eb24e4802c9ca48fcfdb82ddc6`.
- `.../snapshot/tests/test_friday_release.py`, SHA `35471078f5de37b02c94595ca8069597cbf39d717572340a19b1663f76bf243e`.

The snapshot root is `/home/jericho/.cache/FRW-ASTRA-PRODUCT-INSTALLER-OFFLINE-IMPL-C1-1203.g9bjPOHz/snapshot`. Accepted integrated R3 SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`, architecture PASS review `9adf4c4a4a5164171c66e4057f3dd864b148d88c216a17c93236ac835562830d`.

## Review focus

1. Existing `friday_install.py` is sole dispatcher; typed release mode precedes legacy spec decode/Budget, legacy ABI remains unchanged. `friday_release.py` is import-only/stdin-dependent only through validated inputs, no main/second installer/bootstrap/start/stop.
2. Version-independent opaque IDs/manifests/provenance, strict finite JSON/streaming/dirfd/no-follow, real stable H/S/J role mapping and data/unmanaged plugin/marker preservation. No production issuer/current compatibility/generation fabrication.
3. J0 pre-quiesce, post-STOP staged source observation before copy, J1 after exact P0/IC2 or EMPTY; held lock context/no reacquire/JSON-as-lock refusal; source vs target receipt and qualified directional source/target edge joins.
4. Whole managed role transitions, active+retained roster, local receipt/seal no-replace durability, non-self-referential COMMIT_COMPLETE and final tip before FILE_COMMITTED. All six fault cuts remain read-only/no replay/EMPTY reuse.
5. Cold read-only CLI no bytecode/path-bearing diagnostics; public mutating CLI returns HOLD/OFFLINE_ADMISSION_UNBOUND rather than performing effects.
6. Scope excludes real P0/P1/IC2, tagged legacy G2 wire integration, manager/lifecycle integration, real install/restore/start and OR7/metadata/recovery modifications.

## Author evidence and blocked regressions

Reproduce the focused author command using the existing test-only interpreter from RESULT:

`PYTHONDONTWRITEBYTECODE=1 <TEST_PYTHON> -B -m pytest -p no:cacheprovider -o addopts='' -q tests/test_friday_release.py tests/test_installer_cli_diagnostics.py`

Author result: 41 passed =37 new +4 existing diagnostics. Verify independently and add targeted pure/tmp_path mutations where useful.

Two directly affected legacy selections did not collect:

- native/boundary selection log `legacy-tests.txt`, SHA `10952a28f73b4bf1a59c11174adb54def471a772580c6c9d0420d52d3c182823`: `hermes_cli` unavailable through `test_user_onboarding`.
- recovery selection log `legacy-recovery.txt`, SHA `6b1427548f50188eb9f478d1b6061464dfc35fd4c2f8403f139fdefdc91817b5`: same missing import plus `FRIDAY_FIXTURE_EVIDENCE` absent.

Do not ignore these or call the result full legacy suite PASS. Inspect existing test/docs and determine whether an already authorised saved fixture/interpreter path can run them without reading installed DEV data, creating a new environment or weakening tests. If a standard existing source/fixture is available, reproduce the exact affected tests with its path/evidence and no network/credentials. If not, retain the concrete blocker in your verdict and identify the minimum remaining regression evidence. No silent workaround or scope shrink.

Return `REVIEW.json` with verdict `PASS_OFFLINE_FILE_ONLY` or concrete P0/P1/P2 HOLD, exact subject SHAs, commands/counts and explicitly separated legacy-regression status. Even a scoped code PASS grants no live/install/integrated authority and must not hide unexecuted affected tests. Record live_effects=0 and RELEASE FREEZE unchanged.
