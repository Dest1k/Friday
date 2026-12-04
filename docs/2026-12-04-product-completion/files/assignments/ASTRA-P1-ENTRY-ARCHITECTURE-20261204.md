# Астра — новый поддерживаемый P1-entry product contract

**CONTROL:** `KIMI-ASTRA-P1-ENTRY-ARCHITECTURE-20261204-C1`.
**Scope:** independent new architecture for the single missing P1 entry; not A3/C5 and not another attempt to discover an existing operation. No code/tests/execution until independent PASS and separate implementation CONTROL.

Owner explicitly permits a fundamentally new supported product P1-entry. Preserve accepted A1 R2 closed scopes: F1/F5/single manifest-seal, latest-effect horizon, A1 restore/provenance, post-P1 all-row check, typed INSTALL/RETURN/P1 journal and pre-final RMQ. Do not reopen them or edit A1 R2 bytes.

Exact dependency: `product-candidate/PRODUCT-A1-PRIMARY-FACT-INTEGRATION-ARCHITECTURE-R2.md`, SHA `aa0815eaf453bd436eec89be6436cdca95a6b6b61040af281769d18d7d8ed322`. Terminal blocker review `/home/jericho/.cache/FRW-SOL-A1-R2-SEAM-REREVIEW-20261204.We2zjcsb/A1-R2-REREVIEW.json`, SHA `e8fb2941f7f8739aebd2cde270e54a0e77eb5ea55fd422a2802d4f8155cb8b19`.

Design one ordinary supported path, maximally reusing existing installer/release coordinator, protected dispatcher, J, Lifecycle and Recovery:
1. A phase-typed `release-p1` (or equivalently clear existing-dispatcher phase) with closed request schema. It must be distinct from `release-return AFTER_P1`, which only consumes an already independently verified `P1_FINAL_READBACK`. No circular self-production.
2. Separate raw P1 phase grant resolved by the existing protected `resolve_product_authority`, bound to exact INITIAL RETURN terminal/latch, target INSTALL terminal/receipt/final tip, full verified P0, target instance/op lineage, actual permit preimage, boot/manager/roots/writers/effect scope and raw request SHA.
3. One original monotonic t0/deadline through dispatcher, alarm, actual coordinator-created Lease/checks, J/Lifecycle/Recovery/reader and terminal output. No fixture clock or caller-supplied Lease/authority.
4. Durable `P1_LIFECYCLE_INTENT` fsync/readback before permit unlink, STOP or custody; exact permit removal and absence readback; settled/idle original runtime; at most one admitted stock STOP and one consumed STOP right. Positive actual stopped facts must come from the admitted source lifecycle; missing facts are HOLD, not permission to invent them.
5. Actual writer OFD/Lease acquisition after STOP, staged observation, full raw capture, coordinator-owned real second readback, A1 seal/verify and full parent P0. No lock release/reacquire or transferred JSON fence.
6. Existing `check_post_p1` over original Selection/P0/P1/target lineage/effects for WRITE/unchanged/MIGRATE; durable P1 eligibility and terminal final readback. Return exact full six pins+J terminal ref needed by AFTER_P1, with settled vs eligible vs UNKNOWN distinct.
7. Expiry/lost response/fence loss preserves durable UNKNOWN, prohibits retry and never reports success from late bytes. AFTER_P1 requires a new grant and fresh horizon; no automatic return/replay/rollback.
8. Specify exact existing files/functions and bounded tests, including positive INITIAL→P1 entry→final, missing/wrong P1 grant before unlink/STOP, wrong INITIAL/permit/P0, deadline during dispatch, lost STOP, fence loss, WRITE and mixed MIGRATE, and rejection of AFTER_P1 without genuine terminal. No second Recovery grant path, new launcher, service manager, collector, registry or observer.

Return `PRODUCT-P1-ENTRY-ARCHITECTURE-R1.md` in product-candidate plus concise RESULT with exact SHA, API/file deltas, acyclic INITIAL→P1→AFTER_P1 DAG and implementation split. If existing coordinator/J/Lifecycle/Recovery cannot host this one path without another management subsystem, return concrete STOP. Independent original-Sol review will follow.
