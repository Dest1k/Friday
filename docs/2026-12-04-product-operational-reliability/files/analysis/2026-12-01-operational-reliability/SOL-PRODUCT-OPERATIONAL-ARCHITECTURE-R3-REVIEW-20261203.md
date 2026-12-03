# Sol — focused integrated architecture R3 re-review

**CONTROL:** `KIMI-SOL-PRODUCT-OPERATIONAL-ARCH-R3-REVIEW-20261203-C1`.
**Scope:** independent static integration re-review only. No code/tests/live/VM/DEV/Gateway/product/native/integrated execution, real backup/restore or installation. DeepSeek/Grok not used.

## Exact subject/history

- Integrated R3 `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-OPERATIONAL-ARCHITECTURE-R3.md`, SHA `475ca26d68bfad85373e94194d72aad48c92624f1cab0cbdd40e106f12e7adcd`.
- R2 SHA `e26c3280d8895e0ec01c7480975d03998cbe17ecdccdb225decab522c65cb355` and your HOLD `b179de1aaadd54899a668f1d67260c2c37a9905927b1bea385abf71b332177b5` remain immutable history; R1 history is also preserved.
- Accepted component scopes are unchanged: lifecycle `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`, Metadata G1 `51433ed72e799fb78a0e25ff26ef9378bbfbce75dcaba18a2a76694f479aa045`, Recovery G1 `2c282361b636a9b48e269a37c404869231f8c1a93014f2e9c58a040cca8d34a3`.
- Independent Metadata G1 code findings are being corrected by its author and do not change this architecture or accepted deferred G2 boundary.

R3 retains the R2-passed J0/J1, terminal completion, locks and exact P0 point. It changes only staged legacy evidence/wire and historical-versus-current generation rules.

## Focused re-review

1. J0 has only raw pre-quiesce source/unit/service/permit preimages, known lock/admission/writer facts, or fresh EMPTY stable-parent/admission; no future post-STOP binding/current for fresh. After STOP coordinator acquires writer locks and publishes ex ante source_observation/cut/first readback before copying.
2. Legacy canonical binding is finalized only at second pre-seal readback, with real legacy pins/owner/handoff and non-null held current/roots/locks/CAS. It contains no future descriptor/payload/final manifest/archive/P0-seal digest.
3. Deferred G2 tagged normal|legacy wire in observed-format and Recovery final manifest requires exact kind, binding SHA/member and source_observation/cut; typed absence alone is not legacy. No retrofit of accepted G1 validators. Binding cannot reference future descriptor/final manifest.
4. Historical UNKNOWN/null remains valid provenance for LEGACY_NEWLY_QUALIFIED_DECLARATION and is not itself rejection. ALLOW requires current qualified source declaration, observed same-cut current store generation bindings, target declaration and qualified directional edge with matching DECLARED endpoints; unknown/mismatch current generation/missing edge stays HOLD.
5. Focused synthetic cases cover historical UNKNOWN+valid current edge PASS, historical UNKNOWN+unknown current/missing edge HOLD, marker-as-COMMITTED, mixed wire, wrong member/SHA, future-manifest ref, divergent staged/final readbacks and pre-STOP writer-lock acquisition.
6. All R2-passed two-phase J0/J1, COMMIT_COMPLETE, integrated/standalone lock precedence, exact P0 point, ordinary READY/UNKNOWN, fresh/upgrade/restore separation, P0/P1/no-replay/rollback and implementation boundaries remain intact.

Return `REVIEW.json` with verdict `PASS_INTEGRATED_ARCHITECTURE` or concrete P0/P1/P2 HOLD and exact subject SHAs. PASS permits only bounded offline implementation in integrated §8 with separate code reviews; no live/native/integrated/real restore/install authority. Record live_effects=0 and RELEASE FREEZE unchanged.
