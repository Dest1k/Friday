# FRIDAY — Product Completion checkpoint

**Date:** 2026-12-04  
**Outcome:** `PRODUCT_COMPLETION_EXHAUSTED_A_P1_BOUNDARY_HOLD_B_R2_TERMINAL_HOLD_C_STATIC_INPUTS_PASS`  
**Execution:** no real Gateway, systemd/manager, process-tree/cgroup, VM, network, install, migration, RMQ, P0/P1 or live/DEV operations.

## 1. Result

The stage produced a new P1-entry design, two actual derived Source424 offline overlays with independent code reviews, and independently accepted static build-input rosters. Neither A nor B is eligible for operational qualification. C is only an unqualified producer-input package.

All permitted work is exhausted under the current architectures. The exact R1/R2 overlays and independent counterexamples are preserved; no further patch cycle is authorized.

## 2. A — supported P1-entry

Astra's new `release-p1` contract SHA `b5bced677a997edc91f2098bd0ccdca9498886c6e4f09551ac3070052a031137` defines a separate existing-dispatcher request/grant, original deadline/Lease, one STOP, capture/eligibility/final terminal and an AFTER_P1 consumer that cannot produce its own prerequisite.

Original-Sol independent review SHA `6eb7996c5f13e0516879296e60e3c9493bedfd019e780c4b749b9749bcf774f5` confirms that the missing route and dependency cycle are closed, but leaves three P1 boundary proofs:

1. originating INITIAL permit inode continuity, excluding same-byte replacement before the P1 grant;
2. enforced new-work exclusion from READY+IDLE through the STOP effect;
3. an authoritative original on-time final-completion source distinguishing genuine lost stdout from interruption before final fsync/readback.

The review allows no automatic successor. A implementation was not started and no product file changed. A future separate architectural stage must establish these facts; a code-only patch is not eligible.

## 3. B — derived Source424 native shutdown

Sol's architecture SHA `a2561e8ebaccebdf5e292089d612fc2dbbfe3704362be1c29ebc6d8391043120` received original-Astra scoped PASS `c70f3e31ac44badfa209f7cfdb4b8e8592fa2270bbeba6a0237dd8549c7e35e6` for **Source424-only teardown and fail-closed gate**. Practical value is ordinary shutdown correctness and eventual writer closure; managed ingress remains HOLD for pre-effect request→job correlation. Original exact Core315 remains NO START and no Core315 backport was made.

### R1 implementation

R1 RESULT SHA `966473bc55a24021c0956f620cf523b654a207f23ff4c15471ab2e09e180cd79`, patch SHA `ddab6c0cf68fd6d278318a42a16bf6985cfc94cd2ecc003c881b0af09886eada`, 18 changed source files. Four inert pure suites passed under Python 3.12.16.

Original-Astra code review SHA `6375e0db840abf4d781445d3b3d92c42b69c68ce282d40ee8fc8c7c73ca8303d` reproduced the patch and found lost writer handles, clean-before-durable-terminal, pending-custody and incomplete join defects. One bounded correction was authorized.

### R2 correction and terminal verdict

R2 RESULT SHA `8997e6b2b6c81885e745bd515dfb990a2aae1080e44e3bbc2d4cbf36d8c81ab4`, patch SHA `28807808d01cf926adb022ccd0fb0687453f1346a13f3c26a144539ee9ace1ee`, identity SHA `5c5022bb43aa148fae05faf510ae6f344a899f0f98fb288047e324fdc86198c3`, 26 changed files. R1 remains byte-preserved.

Astra independently reran all seven exact pure harnesses successfully under Python 3.12.16 and reproduced patch replay/reverse and all 26 postimages. Green suites do not override the terminal findings in review SHA `6054f372f3613073fbc007ec6c07228f2e9dad7eb3b5c51d8ebbc7dc86e673ba`:

- final `exited` can publish after the original cutoff; lifetime watchdog/log/predecessor durability remains open;
- accepted Telegram/Room/reconnect work can still disappear before a turn/spool or create an unjoined owner;
- running-turn head/tail and real DB receiver handoff are not fully conserved;
- timed-out service restart can commit `(75, shutdown_failed)` and detached restart can invoke its launcher after failure.

The exact inert terminal and restart counterexamples were independently reproduced. R2 therefore receives `TERMINAL_HOLD_OFFLINE_DERIVED_SOURCE424_R2_UNCONFIRMED_TERMINAL_AND_ACCEPTED_WORK_CUSTODY`. No third correction or architecture expansion is allowed.

R1/R2 identities remain **original parent receipt + raw source overlay only**. There is no derived Git/release ID, native receipt, build→payload, v2 family, grant, RMQ/P1 or qualification credit. Original Source424/Core315 identities and receipts do not transfer.

## 4. C — static build-input prerequisites

Agent-40 produced and agent-38 independently accepted:

- Core315 roster SHA `8422b50724817100514bfed9af2324e94587e837c80626513b054cca67cd825e`;
- Source424 roster SHA `5986138070ba3f28b7b3ea60f78df3298f142a3dd8ae20081d14dd8505496e4a`;
- validation SHA `94b524281b522c12e1d38efaa7a99684b58d1996af0702237cba3ef4e93db298`.

The rosters preserve native/project identity separation, 17,931/18,002 native and 712/930 project roles, Core315 29 historical differences, Source424 35 retained private variants versus union 36, OR7-A byte-source-only scope and shared runtime pins. Historical generation is UNKNOWN/null.

Validation covers 11 small-file raw SHA checks, two canonical project maps, counts and embedded runtime-inventory pins. No full native re-audit was repeated. Builder receipts, payload digests, release IDs/families, declarations, attestations, admissions, grants and generations remain `MISSING_NOT_ISSUED`.

## 5. Verification and boundaries

Lead static checks:

- R1: 18 parent preimages/current bytes unchanged, 18 postimages+AST, six unchanged anchors and four harness/output pins PASS.
- R2: 26 parent preimages/current bytes unchanged, 26 postimages+AST, seven harness/output pins and R1 preservation PASS.
- Existing accepted product baseline: **12/12 files byte-identical**; no product source/test/unit changes in this stage.

Pure tests are not locked-runtime 3.14.7, real native, systemd, VM or full-suite qualification. Actual native behavior requires separate future admissions after an independently acceptable source design.

## 6. Exhausted work and next decisions

Completed: A design+independent review; B architecture/applicability review+R1 implementation+code review+one R2 correction+terminal re-review; C static rosters+validation+independent acceptance; exact preservation of overlays and counterexamples.

Next changes require separate architectural decisions: A must establish three boundary facts; B must return to an architectural stage rather than continue patching; C can feed only future ordinary producer builds with exact accepted subjects and separate trust/phase grants. No current D0–D6 grant should be issued against UNBOUND subjects.

Machine-readable decision: `PRODUCT-COMPLETION-STOP-DECISION.json`. All HOLD, P0/P1, UNKNOWN/no-replay, rollback ban and RELEASE FREEZE remain unchanged.
