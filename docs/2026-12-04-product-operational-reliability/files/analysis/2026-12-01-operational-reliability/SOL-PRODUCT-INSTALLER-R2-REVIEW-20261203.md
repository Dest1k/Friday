# Sol — focused re-review of consolidated installer R2

**CONTROL:** `KIMI-SOL-PRODUCT-INSTALLER-R2-REVIEW-20261203-C1`.
**Scope:** independent architecture re-review only. No code/tests/live/VM/DEV/Gateway/product/native/integrated execution, real backup/restore or installation. DeepSeek/Grok not used.

## Exact subject and history

- Standalone R2: `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-INSTALLER-ARCHITECTURE-R2.md`, SHA `9a6f76a02aec4be0080b2813a78a5eaf6d2565c452686caaa50801171ebd5d55`.
- Original-Astra RESULT `/home/jericho/.cache/FRW-ASTRA-PRODUCT-INSTALLER-R2-C1-1203.Mq9ZJdqP/RESULT.json`, SHA `100c35c403235f20b2dd5080fff73f341ab3c2c237c4958dda2334f221974915`.
- R2 assignment SHA `65a7629639cffb7358e7ba1ba1e7ba96c3649481c1ec60e48419e233362a3dc8`.
- Previous R1 base SHA `b379f8089c66bcb663be91171b55f2946b5d83bd673a51bc1035402fd738176e`, addendum SHA `9c0cc307561380cf3b7d8dea750bd3160e1b3634e4dee31f71185fce582b9d0e`, and your HOLD review SHA `c20cf211ae427ba59a1c832be99ab661f2f6efdf5770cfb84ab92c3d992d8728`.
- Ordinary lifecycle architecture PASS review SHA `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`.
- Metadata R2 and recovery R1 remain separate review subjects; do not assume their acceptance or fabricate a declaration.

R2 consolidates base+addendum into one contract and proposes corrections for every previous finding. Review the exact standalone R2, not the earlier pair.

## Re-review questions

1. Existing `friday_install.py` is the sole dispatcher: typed release mode precedes legacy spec decode/Budget; optional `friday_release.py` is import-only without main/bootstrap/lifecycle. Legacy/native/ordinary writers on one H share accepted admission/locks or refuse before effect, with explicit legacy→release handoff and no parallel installer.
2. Release identity is acyclic: externally allocated product-scoped opaque ID plus exact final manifest and detached external admission/provenance, without manifest/metadata digest cycles or invented historic IDs/generations.
3. Logical pins and disjoint physical roots are precise: native-internal install-stamp travels in the native rename; adjacent source receipt and historical FRIDAY-INSTALL remain separate/immutable; typed local instance receipt joins instance/cut/compatibility/seal; retained active/previous composition and durability verified before seal and cleanup gated by P0/B6/journal.
4. One-attempt STOPPED_FENCED/absent permit/all-writer exclusion covers every H placement and journal boundary under continuous locks. FILE_COMMITTED hands off to ordinary lifecycle; current READY uses present manager/process/product health and original RESPONSE_UNKNOWN remains separate. Possible-write latch precedes permit publication; old B8 causal/debug contract is not revived.
5. FRESH_INSTALL proven EMPTY with explicit empty-cohort admission is distinct from existing/ambiguous upgrade requiring STOPPED_FENCED, sealed P0 and attributable IC2 ALLOW before exposure/write. Restore target is fenced/non-exposed with independent provenance/local binding.
6. Direct reuse versus pattern, strict finite decoder rejecting duplicates/NaN/Infinity without changing legacy ABI, streaming/dirfd checks, bounded diagnostics without raw private paths, and cold read-only CLI/no-bytecode are implementable as written.
7. Offline implementation surface is minimal: dispatcher delta, import-only core and focused existing pytest/tmp_path tests; existing tests remain, no Gateway/systemd/product execution or real install/restore, no adapter family/framework.
8. Interfaces to independently reviewed lifecycle, pending metadata and recovery are explicit and fail closed without manufacturing another component's authority.

Return `REVIEW.json` with verdict PASS_ARCHITECTURE or concrete P0/P1/P2 HOLD and exact subject SHAs. PASS accepts only architecture and permits Kimi to organize the stated limited offline implementation after all required integrated prerequisites are accepted; it grants no install/native/integrated/live authority. Record live_effects=0 and RELEASE FREEZE unchanged.
