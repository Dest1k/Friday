# Astra — consolidated installer architecture R2

**CONTROL:** `KIMI-ASTRA-PRODUCT-INSTALLER-R2-20261203-C1`.
**Scope:** one focused architecture correction/consolidation only. No code, tests, live/VM/DEV/Gateway/product/native/integrated execution, real backup/restore or installation. DeepSeek/Grok not used. OR7 and existing product files remain unchanged.

## Exact history

- Base R1 SHA `b379f8089c66bcb663be91171b55f2946b5d83bd673a51bc1035402fd738176e`.
- Your later addendum `product-candidate/PRODUCT-INSTALLER-ARCHITECTURE-R1-ADDENDUM.md`, SHA `9c0cc307561380cf3b7d8dea750bd3160e1b3634e4dee31f71185fce582b9d0e`; it materially improves existing `friday_install.py` reuse and single-entry design.
- Original-Sol independent review `/home/jericho/.cache/FRW-SOL-PRODUCT-INSTALLER-REVIEW-20261203.wt9m11rj/REVIEW.json`, SHA `c20cf211ae427ba59a1c832be99ab661f2f6efdf5770cfb84ab92c3d992d8728`, verdict HOLD with five P1 and two P2.
- Ordinary lifecycle R1 SHA `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823` has independent `PASS_ARCHITECTURE` review SHA `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`; preserve its ordinary current-health semantics and permanent start permit.
- Metadata is undergoing its own R2 correction; do not assume an accepted generation declaration.

## Task

Produce one full standalone `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-INSTALLER-ARCHITECTURE-R2.md`, superseding base+addendum for future work while preserving their bytes/review history. Incorporate the addendum rather than maintaining a two-document contract. Address every Sol finding:

1. **INSTALLER-ENTRY:** existing `friday_install.py` dispatcher recognizes a typed release mode before legacy spec decode/Budget; only missing contract moves to an import-safe module. Legacy/native/ordinary writers on the same H either share stable admission/locks or refuse before effect; one H writer and explicit legacy→release handoff, no parallel CLI/bootstrap/start/stop.
2. **RELEASE-IDENTITY:** eliminate direct/indirect digest cycles. Define canonical acyclic identity projection before exact release metadata or an externally issued owner-backed ID. Final manifest binds exact metadata; admission binds identity plus final manifest SHA and external provenance. No invented historic IDs/generations.
3. **PHYSICAL-COMMIT-AND-LOCAL-EVIDENCE:** separate logical pins from disjoint physical rename roots. Handle native-internal `install-stamp.json` differently from adjacent `hermes-agent.source.json` and `FRIDAY-INSTALL.json`; bind stamp bytes with native tree, define typed local instance receipt producer/consumer joining instance/cut/compatibility/seal, preserve historical markers/preimages, verify complete retained composition and durability before seal. Cleanup only after P0/B6/journal dependencies.
4. **LIFECYCLE-AND-WRITER-FENCE:** bind STOPPED_FENCED, absent durable start permit, all writers, release/cut/P0/IC2 to one attempt under continuous lock/writer exclusion through every H placement. Journal durable intent/readbacks and HOLD on lost fence/unknown effect. FILE_COMMITTED hands off to ordinary lifecycle; current READY uses current manager/process/product health while original RESPONSE_UNKNOWN stays separate. Latch possible target write before permit publication. Do not revive old B8 causal/debug requirements or clear historical HOLD.
5. **FRESH-AND-EXISTING-ADMISSION:** separate proven EMPTY/FRESH_INSTALL with explicit empty-cohort permission from nonempty/ambiguous existing-data upgrade requiring STOPPED_FENCED, sealed P0 and attributable IC2 ALLOW before first active-H/data write. Restore target has absent permit and its own provenance/read-only binding.
6. **REUSE-CLAIMS P2:** distinguish direct reuse from pattern. New strict decoder rejects duplicates and NaN/Infinity without changing legacy parser ABI; streaming digest/dirfd identity verified separately. No payload-wide RAM assumption.
7. **OFFLINE-QUALIFICATION P2:** preserve existing cold CLI/boundary/recovery pytest tests and add only focused tmp_path delta for schema/one-writer/fresh-vs-upgrade/fault readback/no repeated effect. Read-only cold CLI includes no bytecode writes; diagnostics never leak raw private paths/OSError.filename.

Keep the accepted real stable `H/hermes-agent`, `H/plugins`, data preservation, protected store/evidence, version-independent release addition and live-CAS versus restored-provenance separation. The result must be minimal enough to implement offline after acceptance, with exact proposed files/functions/tests and no new adapter family/framework.

Return queue RESULT with exact R2 document SHA, correction summary and confirmation no code/tests/effects. A focused original-Sol re-review of the new exact SHA will follow. No implementation authority yet.
