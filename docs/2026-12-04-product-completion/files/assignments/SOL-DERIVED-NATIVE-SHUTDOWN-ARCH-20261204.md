# Сол — derived native shutdown/teardown architecture and applicability

**CONTROL:** `KIMI-SOL-DERIVED-NATIVE-SHUTDOWN-ARCH-20261204-C1`.
**Scope:** read-only architecture and practical-applicability assessment. No source edits, native/product/VM/manager execution or live operations. Original exact Core315 NO START remains unchanged.

Owner permits a separate minimal product correction for a derived release with its own identity, fixing real shutdown behavior rather than adding cosmetic evidence. Before any implementation, independent architecture must establish practical applicability to the final goal. DeepSeek/Grok forbidden.

Primary inputs:
- Your B2 RESULT `/home/jericho/.cache/FRW-SOL-B2-OFFLINE-LIFECYCLE-IMPL-20261204.M2wqTCJy/RESULT.json`, SHA `6849a4c253a221e6232f73a063e10f93e86c24deb837f9fa65b9b3c486c21e73`.
- Record map `product-candidate/B2-CORE315-PLANNED-STOP-RECORD-MAP-R1.md`, SHA `b8e3242d8a5038b4d4be1bc253bb73c8475ac6bf330a5955052be123700e0737`.
- Independent B2 review output SHA `3601142207e25786cf1f3d9ae209fc40849a43871f44bd8a2b347d491346d764` for design context and B2 review `/home/jericho/.kimi-code/sessions/wd_jericho_59cf16aa2d4e/session_9b73c90d-2db0-4535-8179-cd3468a7f523/agents/main/tasks/agent-94h4t1lh/output.log`.
- Exact saved Core315 and Source424 source roots/pins in F5 matrix `e7910a9e930df6c871e765401066e9dc7bfa1c760c3d48624e59fc1b4e87a09b` and release input map `792cc5f4876e50f4681b45d9b2953cd55f4bc5e41d9bfa6ebf3679f193043d78`. Inspect only needed saved source lines; no live trees or repeated byte audits.

Architecture requirements:
1. Identify concrete behavioral defects with exact Core315 and Source424 anchors: planned/unplanned signal classification, marker write/consume, diagnostic child creation/tracking/join/exit, housekeeping/cron/MCP/Hosted Room/tool/SessionDB writer settlement, suppressed errors/timeouts/forced kills and terminal exit truthfulness.
2. Propose the smallest changes inside existing native shutdown/teardown paths that actually terminate/join children, close/await writers, propagate failures and make terminal result truthful. Do not merely emit richer receipts over unchanged behavior, and do not add a service manager, observer, collector, parallel supervisor or new shutdown framework.
3. Define operation-bound planned-stop handoff if required: admitted op/attempt/original PID/birth/boot/invocation/cgroup and durable consumption, with fail-closed marker/hook errors. The coordinator remains outside native; native must not mint its own admission.
4. Separate actual behavioral correctness from evidence capture. Any forced timeout/kill or unfinished writer yields non-clean/nonzero/UNKNOWN as appropriate, never exit0 clean.
5. Evaluate commonality/differences for Core315 and Source424/future versions. Prefer one small shared native correction where source already shares the path, but pin each release's own patch/source/native receipt/build→payload/manifest identity. No patch to accepted immutable input trees.
6. **Applicability gate:** explain precisely what a derived Core315 F2 result can qualify (synthetic data/update/lifecycle path only) and what it cannot (original exact Core315, current DEV origin/legacy handoff or permission to transition DEV to derived). Assess whether Source424/future shutdown correction has direct value for actual P1 and supportability even if original Core315 remains NO START. If neither provides a lawful technically grounded path toward required qualification, recommend STOP before implementation.
7. Define bounded offline implementation files/patch overlay, static/pure tests possible without native execution, and separate future native/VM qualification admissions. No native test execution now. New derived build/payload records remain C prerequisites; no qualified record is issued by architecture.

Return `PRODUCT-DERIVED-NATIVE-SHUTDOWN-ARCHITECTURE-R1.md` plus RESULT with exact SHA, per-release defect/change map, practical-applicability verdict, new identity requirements and minimum implementation/test scope. Original-Astra independent applicability/architecture review will follow. No implementation before her PASS and a separate CONTROL.
