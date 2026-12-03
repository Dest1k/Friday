# Astra — accepted offline installer/lifecycle file-only implementation

**CONTROL:** `KIMI-ASTRA-PRODUCT-INSTALLER-OFFLINE-IMPL-20261203-C1`.
**Authority:** bounded offline implementation only after `PASS_INTEGRATED_ARCHITECTURE`. No live/VM/DEV/Gateway/product/native/integrated execution, real install/backup/restore, installed-tree/user-row reads or OR7 changes. DeepSeek/Grok not used.

## Accepted architecture

- Integrated R3 `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md`, SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`.
- Original-Sol integrated PASS review `/home/jericho/.cache/FRW-SOL-PRODUCT-OPERATIONAL-ARCH-R3-REVIEW-20261203.txy51e3c/REVIEW.json`, SHA `9adf4c4a4a5164171c66e4057f3dd864b148d88c216a17c93236ac835562830d`.
- Installer base R2 SHA `9a6f76a02aec4be0080b2813a78a5eaf6d2565c452686caaa50801171ebd5d55` as reused by integrated R3.
- Lifecycle R1 SHA `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823` and PASS review `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`.

Preserve accepted R3 bytes despite its cosmetic R1 heading. Specific legacy §§3/5 clauses control generic summaries. Deferred G2 directional source endpoint matches stopped source observations; target endpoint matches qualified target declaration, not a pre-placement target-store observation.

## Implementation scope

Modify only the accepted installer file-only package:

1. `scripts/friday_install.py`: bounded typed release-lane dispatch before legacy spec decode/Budget. Existing legacy CLI/ABI/behavior remains unchanged for legacy inputs. No parallel CLI/bootstrap/start/stop.
2. `scripts/friday_release.py` only if still required by the accepted boundary: stdlib import-safe, no `main`, no product/manager/metadata-collector imports. Implement version-independent artifact admission/store verification and synthetic whole-role file transaction primitives with strict finite JSON, streaming/dirfd/no-follow checks, stable H/S/J, real native/plugins role mapping, non-null live CAS/locks, retained previous, safe diagnostics without raw private paths.
3. Implement integrated J0/J1 state machine for synthetic file-only tests: J0 before permit/STOP/custody effects, staged post-STOP source observation before copying, J1 after exact P0/IC2 or fresh EMPTY before first H/stage/retire effect; every effect intent→effect→fsync→readback→journal; no-replace local receipt/seal and non-self-referential COMMIT_COMPLETE/final tip before FILE_COMMITTED.
4. Represent external P0/IC2/lifecycle/legacy evidence in tests as explicit credential-free test doubles only. Do not generate real P0/P1, qualified declarations, current compatibility, generation IDs or lifecycle authority. Tagged legacy wire remains deferred product-integration G2; do not retrofit accepted Metadata G1 code.
5. `tests/test_friday_release.py` (or the smallest accepted named test module) in existing pytest function/tmp_path style. Cover two releases without code changes, fresh vs existing/legacy, J0/J1 source-stage ordering, exact P0 point, lock handoff/no reacquire/JSON-as-lock refusal, stable data/marker preservation, CAS/parent drift, before-first-rename, receipt→seal, post-seal pre-parent-fsync, pre-terminal-J, post-permit-removal pre-J1 and final-readback fault cuts, no repeated effect/EMPTY reuse. Cold read-only CLI has no bytecode/side effects or private OSError.filename leaks.
6. Do not modify `product_metadata.py`, recovery modules, lifecycle files owned by Sol, OR7, fixtures or unrelated tests. No new adapter family, installer framework, metadata daemon or qualification subsystem.

## Required checks

Run the focused new tests and directly affected existing installer tests using the existing test-only interpreter where possible:

`/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python`

Use `PYTHONDONTWRITEBYTECODE=1`, `-B`, `-p no:cacheprovider`, `-o addopts=''` to avoid ambient plugin/cache issues. Relevant existing tests include `test_native_installer.py`, `test_install_recovery.py`, `test_installer_boundaries.py`, `test_installer_cli_diagnostics.py` only to the extent affected by the dispatcher delta; do not rerun unrelated accepted suites. If their standard fixture prerequisites are unavailable, report the exact blocker rather than claiming a pass or creating a new qualification environment.

Return queue RESULT with changed files+SHA, exact author-test commands/counts, failures/blockers and deferred integrations. Author tests are not independent review; original-Sol code review follows. Preserve RELEASE FREEZE outside this accepted candidate and all live/install admissions.
