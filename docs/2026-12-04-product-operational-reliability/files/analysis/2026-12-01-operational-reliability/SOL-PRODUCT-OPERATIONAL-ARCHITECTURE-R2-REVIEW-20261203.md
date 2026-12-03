# Sol — focused integrated architecture R2 re-review

**CONTROL:** `KIMI-SOL-PRODUCT-OPERATIONAL-ARCH-R2-REVIEW-20261203-C1`.
**Scope:** independent static integration re-review only. No code/tests/live/VM/DEV/Gateway/product/native/integrated execution, real backup/restore or installation. DeepSeek/Grok not used.

## Exact subject/history

- Integrated R2 `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-OPERATIONAL-ARCHITECTURE-R2.md`, SHA `e26c3280d8895e0ec01c7480975d03998cbe17ecdccdb225decab522c65cb355`.
- R1 SHA `15da76956fde4023ee7461c39020d7a442a2b9f7702c74947882f1bb4f2f34a9` and your HOLD review `8e6dafa3af6e946c6cd43e9b6dd742ade813ca9cb6dfc9e272b353f13aa5c718` remain immutable history.
- Component accepted scopes are unchanged: lifecycle PASS `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`, Metadata G1 PASS `51433ed72e799fb78a0e25ff26ef9378bbfbce75dcaba18a2a76694f479aa045`, Recovery G1 PASS `2c282361b636a9b48e269a37c404869231f8c1a93014f2e9c58a040cca8d34a3`.
- Metadata/Recovery G1 implementation and separate code reviews do not grant integrated authority.

R2 applies only your requested focused integration deltas; there is no Installer R3 or new component family.

## Re-review the exact corrections

1. **Legacy binding:** tagged `friday.product.legacy-source-binding.v1` has producer/owner/handoff/source pins, new source_observation_id, non-null current/binding/CAS/roots/locks, STOPPED_FENCED/cut and two same-cut readbacks. Recovery stores `metadata/legacy-source-binding.json`; runtime receipt is explicitly NOT_PRESENT_LEGACY_SOURCE_BINDING. Metadata uses a defined pure conversion without synthetic COMMITTED, still requiring exact qualified legacy declaration/compatibility and rejecting UNKNOWN/incomplete/null/divergent evidence or marker-as-receipt.
2. **Two intent phases:** J0 before permit/STOP/custody writes has source/unit/permit preimage, clocks/locks/writers and empty H write set. J1 after STOPPED_FENCED+exact P0/IC2 or fresh EMPTY precedes every H/stage/retire effect. No pre-quiesce/pre-placement cycle or EMPTY reuse after unresolved J/drift.
3. **Terminal completion:** local receipt and seal have no-replace durable publication/readback. COMMIT_COMPLETE binds pre-completion seal-readback tip, not its own hash; post-append/fsync record SHA becomes new terminal tip and is read back with full inventory before FILE_COMMITTED. Visible-but-unconfirmed seal stays HOLD.
4. **Lock precedence:** integrated backup uses coordinator held context without reacquire; standalone takes stable admission before quiesce and source writer locks only after STOP. Fence persists through copy/pre-seal reobservation/placement; JSON-as-lock/loss/reacquisition/pre-STOP writer-lock acquisition rejected.
5. **Exact P0 point:** IC2 ALLOW/J bind recovery_point_id, payload/final manifests, archive/seal/cut plus both releases/manifests/declarations/operation and same-cut accepted seal in held context.
6. Required fault cuts now include pre-first-rename, receipt→seal, post-seal pre-parent-fsync, pre-terminal-J, post-permit-removal pre-J1 and final readback; all are read-only/no replay.
7. All prior accepted ordinary lifecycle/current-UNKNOWN, fresh/upgrade/restore identity separation, Metadata/Recovery G1 boundaries, P0/P1/no-replay/rollback and live/install admissions remain unchanged.

Return `REVIEW.json` with verdict `PASS_INTEGRATED_ARCHITECTURE` or concrete P0/P1/P2 HOLD and exact subject SHAs. PASS permits only bounded offline implementation in integrated §8 with separate code reviews; no live/native/integrated/real restore/install authority. Record live_effects=0 and RELEASE FREEZE unchanged.
