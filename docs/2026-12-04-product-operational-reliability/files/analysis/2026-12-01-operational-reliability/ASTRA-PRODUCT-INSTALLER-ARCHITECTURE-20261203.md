# Astra — minimum product installer architecture

**CONTROL:** `KIMI-ASTRA-PRODUCT-INSTALLER-ARCH-20261203-C1`.
**Phase:** architecture only, followed by separate independent acceptance. Do not implement code yet. No live/VM/DEV/Gateway/product/native/integrated execution, real capture/restore or installation.

Owner has changed the course: unchanged experimental OR7 is an accepted file-only prototype and source of proven components, **not** a universal native installer. Stop proving its out-of-scope suitability. Preserve OR7 bytes/manifests/evidence/verdicts unchanged. A separate minimal product candidate may be designed and, after architecture acceptance, implemented offline with maximum useful reuse.

DeepSeek and Grok are not to be used in this phase.

## Primary inputs

- Accepted Core315 native artifact RESULT `/home/jericho/.cache/FRW-ASTRA-OR8-CORE315-RUNTIME-C2-1203.SuCSOXpQ/RESULT.json`, SHA `9593af5307156dd69f11b2988d2fc5ddb80291fc58d23c58e4a0cf837e678917`; exact project712 remains separate and already staged.
- OR7 package `/home/jericho/.cache/FRW-ASTRA-OR7-RUNBOOK-C2-1202.i9AHOUpQ/package`, manifest SHA `737a0ff4a6697c0b7e8e68703acc563aba940b416dddf1adf623be4f61cefa3e`.
- B5 engineering STOP `analysis/2026-12-01-operational-reliability/OR8-B5-OR7-REUSE-ENGINEERING-R2.md`, SHA `45cfcc2bd330673aa47ce6bfe93e4d007519a9b66c64c9c7990a87be04f09ea3`, and original-Sol review SHA `e42d2f3812212e2a50c1db1342352766316e30606d542749ee05a40d15c4a6d2`. Reuse its source findings, do not repeat the audit.
- B6 recovery STOP SHA `90ea3ab3a4a36c8cafa3bb73bc6416e74bc6bf6ee54a90ea5fe519ff2000b651`; recovery is a separate author task.
- Current consolidated report `analysis/2026-12-01-operational-reliability/OR8-INTEGRATED-RECOVERY-CONSOLIDATED-REPORT-2026-12-03.md` and runtime compatibility report.
- Accepted Source424 protected-A/native/project identities and existing staged runtime/dependency closure.

## Required architecture result

Write `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-INSTALLER-ARCHITECTURE-R1.md` with a concrete minimum product design, not another impossibility proof.

1. **Reuse matrix:** exact OR7 functions/components worth reusing (hashing, immutable verification, durable writes, locks, journal/seals, CAS/inventory as applicable), which test-fixture assumptions must be left behind, and which small product components are genuinely missing. Cite source paths/lines/SHA. Do not copy the whole package or mutate it.
2. **Version-independent artifact/catalog:** an administrator can add a verified new release without installer code changes or per-Source branches. Define artifact manifest/provenance/runtime/data-compatibility pins and admission rules. No fabricated release IDs/generations.
3. **Real physical layout:** stable FRIDAY/Hermes home with actual `home/hermes-agent`, `home/plugins`, separate stable user data/workspaces/caches and versioned release store outside update targets. Define code/data role mapping and retained previous. No inert `physical/<role>` substitution or selector-symlink trust path.
4. **Admin operations:** minimum CLI for release add/verify, initial install, update/activate, status/read-only recovery observation and retained-artifact cleanup if essential. Keep normal Linux administration simple; no LLM team dependency.
5. **Portability:** explicit supported Linux environment contract, interpreter/dependency identity and filesystem semantics without hardcoded test-only `/home/jericho/.cache` or A/B/C catalog. Do not claim arbitrary Linux portability.
6. **Transaction safety:** P0 before earliest exposure/write, physical CAS/locks for live transaction concurrency, atomic/bounded role transitions, retained previous, interruption/HOLD_UNKNOWN semantics and no unknown-effect replay. Distinguish live-transaction identity from future restore provenance; do not impose old same-inode restore equivalence.
7. **Interfaces:** exact inputs/outputs to B6 recovery, B8 systemd lifecycle and IC2 data-compatibility metadata. Avoid owning their scopes.
8. **Offline implementation plan after acceptance:** proposed candidate file paths following repository conventions, minimum stdlib/dependency choices, small focused synthetic file-only tests that do not start Gateway/systemd or perform real installation/restore. Include limits requiring future separate admissions.

Choose the smallest practical component set. If a design element creates a new universal adapter/framework, remove it. Return queue RESULT with exact document SHA, key decisions and requested independent review. No implementation or execution authority is granted by this assignment.
