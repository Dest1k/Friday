# Сол — B2 bounded offline lifecycle/unit implementation CONTROL

**CONTROL:** `KIMI-SOL-B2-OFFLINE-LIFECYCLE-IMPL-20261204-C1`.
**Authority:** bounded offline implementation after independent agent-39 `PASS_DESIGN_ONLY` for exact B1/F2 subjects. No VM/manager/product/native execution, START/STOP/P0, live/DEV or real data. DeepSeek/Grok forbidden.

Accepted design inputs:
- B1 draft SHA `4c08b109b8858f8ad17dcd994ad51e66a952d31b5c4d4c1428a4d01771b100c0`; F2 draft SHA `012a9580d222aa1063eeb922a412277e275c5f96b126e8f60ab75a94d285242a`; author RESULT SHA `5efb2308e53b17b3c9411155e649b1ccfcb3f92d7fbc1a599e3001908471bf28`.
- Independent agent-39 review output `/home/jericho/.kimi-code/sessions/wd_jericho_59cf16aa2d4e/session_9b73c90d-2db0-4535-8179-cd3468a7f523/agents/main/tasks/agent-l06rxie5/output.log`: all five prior findings closed as design, execution HOLD/NO START; no internal cycle; future bounded implementation limited to existing coordinator/unit/hook scope.
- Existing lifecycle SHA `da6e8298e2a2daabe1d4352ca459be5026ab5b0e174a5acbe1f18fd2d951fc41`, unit SHA `c67c5015e3a0ea416438903806c1f779965983c08ea79d3ad485487836266d77`, tests SHA `1ebc8568760f36b37ef58884437af774ce76b94f388339e6be9ea480f2e23bb2`.

File ownership for this CONTROL only:
- `scripts/friday_lifecycle.py`
- `deploy/systemd/user/friday-gateway.service.template`
- `tests/test_product_lifecycle.py`
- one concise static record/reachability map in product-candidate if needed.

Do **not** edit `friday_release.py`, `friday_install.py`, Metadata/Recovery, native Core315/Source424 trees or fixtures. A owns the existing coordinator/FRESH/product ingress. Do not create another CLI, manager, observer, controller, helper service, journal or emulator.

Tasks:
1. Before code, map an exact existing native planned-stop invocation/record path against Core315 static anchors: planned marker bound to original PID/birth/invocation/scope, watcher/branch, application exit, mandatory hooks and all reachable children/writers. The marker must be an effect of the single admitted STOP after J0/unlink/settled readback. Native ignored hooks/helper exit0/SIGKILL cleanup cannot count. If no ordinary invocation can provide positive evidence without changing accepted native bytes, stop the relevant code task and return the exact blocker; do not invent a patch.
2. Make the minimal controlled-unit offline delta for the synthetic maintenance case: exact protected start.permit assertion, `Restart=no` or an actually stronger stock no-reactivation guarantee, planned-stop path if proved in (1), forced fallback visible and clean credit denied on any forced signal. Preserve ordinary availability semantics via an explicit existing-template rendering variant/placeholder or minimal stock unit mechanism; do not globally weaken normal lifecycle.
3. Reuse existing journal/Lease/coordinator for one-shot rights. Add only pure normalization/validation helpers in `friday_lifecycle.py` if needed for the exact planned-stop/child/writer evidence map. No second durable journal or stock systemctl client if it belongs in A's coordinator.
4. Add focused existing-style tests for effective unit rendering, no implicit restart, planned/unplanned/forced stop, wrong PID/birth/invocation, failed mandatory hook/child/writer, permit name `start.permit`, deadline loss and old accepted behavior. Run only synthetic unit/pure tests with the pinned Python 3.14.7/pytest 9.1.1 runtime; isolated `systemd-analyze verify` is allowed if already supported. No manager contact.
5. Return exact changed-file SHAs, test output and remaining A/C/external pins. PASS claims are offline lifecycle/unit only; F2 remains NO START until A/C inputs, independent code review, exact CONTROL and owner admission.

If the planned-stop map requires a native code delta, report its minimal factual basis but do not perform it in this CONTROL. Architectural Simplicity applies: no successive patches to make an unprovable path appear clean.
