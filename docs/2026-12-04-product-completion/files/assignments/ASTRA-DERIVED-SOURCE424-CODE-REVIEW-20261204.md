# Астра — independent derived Source424 shutdown code review

**CONTROL:** `KIMI-ASTRA-DERIVED-SOURCE424-CODE-REVIEW-20261204-C1`.
**Scope:** independent non-author code/test review of exact offline overlay. You reviewed architecture but did not author implementation. No actual Gateway/native runtime, systemd/manager/process tree/cgroup/VM/network/install/migration/RMQ/P0/P1/live/DEV. Pure inert tests/static inspection only.

Exact author RESULT `analysis/2026-12-01-operational-reliability/product-candidate/derived-source424-shutdown/RESULT.json`, SHA `966473bc55a24021c0956f620cf523b654a207f23ff4c15471ab2e09e180cd79`.
Patch SHA `ddab6c0cf68fd6d278318a42a16bf6985cfc94cd2ecc003c881b0af09886eada`; IDENTITY SHA `5ac33d0a0be084a89bd345d2cb5147156cd417099065e12887a081256822ef0a`; SCOPE SHA `5c2ace7219f037eca6ac7ab6a6e2506e4221bcc8fd9d623530d7cabdb202cf9e`.
Architecture SHA `a2561e8ebaccebdf5e292089d612fc2dbbfe3704362be1c29ebc6d8391043120`; your scoped architecture review SHA `c70f3e31ac44badfa209f7cfdb4b8e8592fa2270bbeba6a0237dd8549c7e35e6`.

Lead verification already passed: 18 parent current/preimage SHAs unchanged; 18 exact overlay postimages+AST; six unchanged parent anchors; raw patch SHA; four pure harness AST/output pins. Do not repeat full native byte audit.

Review:
1. Full patch and all 18 changed files against pinned parent. Reachable-owner expansions in SCOPE must justify each file; no unrelated behavior or broad new framework. Parent trees/receipts remain immutable.
2. Real behavioral correctness: no detached diagnostic spawn; admission closure; retained handles; producer/child/writer joins before DB/log/terminal/ownership release; errors/timeouts/force/unknown writers cannot become clean; no dangerous close/reset/checkpoint/replay. Preserve D13/executor/ODT/HTTPS/pending active turns and legitimate ordinary restart.
3. Fail-closed managed gate: absent pre-effect accepted-request→specific job→invocation correlation must produce no marker/claim/managed teardown. No hidden positive managed ingress or unit/marker/renderer change. Existing OS emergency path is not clean authority.
4. Derived identity remains parent+overlay only, with no invented Git/release/native receipt/build/v2/grant/qualification. Original Source424/Core315 credits do not transfer.
5. Reproduce patch/preimages/postimages as useful. Inspect four pure harnesses for genuine source behavior vs hard-coded expectations, meaningful negative controls and coverage. Pure runs may be repeated only with inert handles/tmp dirs; no actual native service/process manager. Author used Python 3.12.16 and reported four PASS; distinguish this from locked runtime 3.14.7 and full native tests NOT_RUN.
6. Confirm remaining unconfirmed writer scopes and managed ingress HOLD are honestly retained. No install/P1/RMQ/native/VM credit.

Return `DERIVED-SOURCE424-CODE-REVIEW.json` with exact subject/patch SHAs, per-file/test findings, reproduced checks and overall `PASS_OFFLINE_DERIVED_SOURCE_OVERLAY_NO_NATIVE_OR_OPERATIONAL_AUTHORITY` or concrete HOLD. If a correction is truly bounded, name exact defect/file/test; no automatic redesign or expanding series. Send RESULT with live_effects=0.
