# Sol — ordinary product lifecycle architecture

**CONTROL:** `KIMI-SOL-PRODUCT-LIFECYCLE-ARCH-20261203-C1`.
**Phase:** fresh product architecture only. Do not implement code yet and do not continue stopped B8 R2/R3 designs. No live systemctl/manager/Gateway/DEV/VM contact, no tests, no native/integrated execution and no new collectors/observers/service manager.

Owner requires a practical FRIDAY product install/update/recovery path for an ordinary administrator. OR7 remains unchanged file-only prototype. Astra authors installer architecture; separate own agents author recovery and IC2 metadata. You own the minimum ordinary systemd/Gateway lifecycle interface and will not be reviewer of your own lifecycle design.

DeepSeek and Grok are not to be used.

## Primary context

- Final B8 R2 external HOLD `/home/jericho/.cache/FRW-SOL-OR8-B8-CAUSAL-LIFECYCLE-REVIEW-20261203.00jzxmdn/REVIEW.json`, SHA `900ef8be7146aba2ea8910d073e3e691a936ba9ebf334cebdc125daace52a98e`.
- Final B8 R3 internal HOLD `analysis/2026-12-01-operational-reliability/OR8-B8-CAUSAL-LIFECYCLE-R3-INTERNAL-REVIEW.json`, SHA `7e5d522efde24b70e0047ca9f9cf59766a43b9ca84d14f6d61e2ebfca5f64a84`. Treat old causal/debug-output/parent-CAS designs as stopped, not as requirements to repair.
- IC4 plan/admission and IC5 amendment only for still-relevant safety facts; no old live authority.
- Current product scenario and consolidated report in `analysis/2026-12-01-operational-reliability`.
- Existing real Gateway unit facts: user systemd, `Type=notify`, `Restart=always`, stable release home; no fresh live readback is requested.

## Required result

Write `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-LIFECYCLE-ARCHITECTURE-R1.md`.

1. Define the **normal supported administrative lifecycle** for a product unit: installation-time unit/template handling, start/stop/restart policy, status/health readiness, update inhibition and return to service using stock systemd interfaces.
2. Explicitly distinguish ordinary operational evidence (authoritative manager state, MainPID/InvocationID as applicable, actual product health) from the stopped research requirement to prove job↔first-invocation causality. Do not reintroduce debug-log grammars, continuous monitors or bespoke observers unless a concrete product safety requirement makes them unavoidable.
3. Define interrupted/lost/ambiguous START or STOP handling: durable operator intent if needed, one dispatch, read-only reconciliation, no blind retry, writer exclusion before stopped capture, preserved UNKNOWN and no replay/redelivery. State what an administrator may safely do next and what requires separate recovery.
4. Specify minimum unit properties/hooks and trust assumptions needed from the installer, including dependencies/activation paths and graceful child handling without temporary experimental policy gymnastics. Prefer a correctly declared product unit from the outset.
5. Give exact success/failure outcomes and interface to installer/recovery: P0 before exposure, P1 after possible writes, no post-Source424-write code-only rollback, no automatic start of restored state.
6. Define supported offline artifacts/tests after independent architecture acceptance (for example static unit verification or parser/pure-function tests), and which actual systemd/Gateway cases remain subject to separate future admission. Do not create a qualification framework.
7. Keep the design minimal enough for a normal Linux administrator to operate and troubleshoot with standard systemctl/journalctl plus product status/health.

Return queue RESULT with exact document SHA and key decisions. The result is an architecture proposal only, not operational or live authority.
