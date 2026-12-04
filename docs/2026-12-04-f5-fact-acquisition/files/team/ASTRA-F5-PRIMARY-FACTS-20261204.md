# Астра — F5 primary facts and lawful acquisition audit

**CONTROL:** `KIMI-ASTRA-F5-PRIMARY-FACTS-20261204-C1`.
**Requested result:** concise fact/source matrix by 2026-12-04 06:35 MSK. Read-only investigation only; no implementation or execution.

Owner accepted the STOP in commit `7c613ac8cce6d33431b4124bd07bbec3281a969b`. No general architecture reassessment, C5, wrappers or registry/collector/framework. F1/F2 design simplifications are retained, not implementation/operational PASS. DeepSeek/Grok forbidden. All HOLD/P0/P1/UNKNOWN/no-replay/rollback/FREEZE/admissions remain.

Answer the owner's four questions with concrete sources and reproducible acquisition methods, not a new description format:
1. Which primary observable facts prove current generation of every physical global/profile/shared store?
2. Which facts the existing product already supplies, which are missing and why?
3. Which ordinary means can obtain missing facts in FRW-OR8-QUAL and later in the real installation?
4. How can historical legacy generation remain UNKNOWN while current data compatibility is positively established without inventing origin?

Primary inputs:
- Sol F5 review `/home/jericho/.cache/FRW-SOL-PRODUCT-EVIDENCE-RECOVERY-REASSESSMENT-20261204.de2ggawe/REVIEW.json`, SHA `fa1f7c5a1d22f3f35db3ab35c8714b588c933947eaf2862d17c41aa6cb29ac43`, lines 35–49.
- Your prior assessment `/home/jericho/.cache/FRW-ASTRA-PRODUCT-EVIDENCE-RECOVERY-REASSESSMENT-1204.77oVFfRr/ARCHITECTURE-ASSESSMENT.json`, SHA `3c3c9bb1060932932bf319f68866e2c53a778b415bfb35b8f410b774977ea3da`.
- `PRODUCT-METADATA-ARCHITECTURE-R2.md` SHA `c7bfa169f2fe3fc14057448c22c977a3a52b1fe602be82dfd73b91690283f390`; Metadata G2 R2 SHA `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`.
- `PRODUCT-RECOVERY-ARCHITECTURE-R2.md` SHA `de332a6fcea100e84ca6a358648311fadcdfa67a952a21ec875e0dd4b92ba808`; Recovery G3/G4 R2 SHA `0dada9e4745e4ed39c9ffaf1e7fd4d512cda2d5a0029aa1b0c543077359fd55d`.
- `PRODUCT-RELEASE-QUALIFICATION-INPUT-MAP-R1.md` SHA `792cc5f4876e50f4681b45d9b2953cd55f4bc5e41d9bfa6ebf3679f193043d78`.
- Existing accepted `scripts/product_metadata.py` SHA `74727228c5bb5906e51e706038f7ab7c5dcad6b82fde0c83a6eed739c542fde8`, `friday_recovery.py` SHA `c35cb9678f575983633f9421d8ab0fd6bd3c562ea73dde606b832d1e302f3cdb`, `friday_recovery_format.py` SHA `8c04b8a985e887aec40dc2f5955959c261b23d833280e670d95f2c69e351f9f3`.
- Source424 static migration contract `PRODUCT-SOURCE424-MIGRATION-COMPLETION-CONTRACT-R1.md` SHA `29ca7165231f91ba4d1ee8d372b01b72b0201bed58aa22fc4cb50e33e2283592` and review SHA `73141f0c82088820cd323689f06f9e56a227af9f1277d293cfe0ba24b76626db`.
- Existing Core315 native tree and Source424 saved bytes may be inspected read-only at exact paths in the input map. Do not access live/install trees, credentials, user rows or protected values; do not rerun byte audits or absent-attestation searches.

For each physical store class distinguish at least:
- authoritative physical role/path and cohort membership, including main/WAL/SHM/sidecars and explicit absence;
- stable stopped cut, source instance/op/attempt and held writer exclusion;
- directly observed format/generation discriminators (exact SQLite metadata/catalog/trigger/UID/ledger/ACK/origin fields or actual durable generation marker if one exists);
- authoritative declaration mapping those observations to a generation or only to a compatibility class;
- actual migration/transform provenance where required, with before/after store identity and runtime completion;
- raw byte custody and read-only reproducibility.

Explicitly verify whether schema 31/FTS 3 or other static markers are sufficient per store, and whether any existing durable per-store generation marker/migration receipt actually exists. Do not infer one from declarations, READY, receipt IDs or schema labels. If observation can establish only compatibility, say so and define the qualified directional edge/current-observation evidence needed without assigning historical generation.

For synthetic acquisition assess ordinary stopped protected copies plus fixed read-only SQLite queries on those copies with a separately pinned approved executable, existing synthetic fixture/oracle, fresh typed baseline and separately admitted RMQ. For real acquisition assess the same ordinary stopped maintenance/copy/readback route under separate data-custody admission. No original DB opened by SQLite, no checkpoint/repair/compaction, no new collector/exporter/daemon, no live action now.

Return `F5-FACT-SOURCE-MATRIX.json` and, if useful, one short MD with exact source path/line pins. Include per-store rows, AVAILABLE/MISSING/PARTIAL, synthetic method, real method, operator decision/admission, and explicit UNOBTAINABLE reason where applicable. Overall verdict must distinguish technical feasibility from current authority. No code/tests/VM/service/native/integrated/migration/real capture/restore/install. Send RESULT with live_effects=0.
