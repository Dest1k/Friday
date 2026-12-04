# F2 — minimum prerequisites for a future synthetic Core315 START/clean STOP admission

**Status:** read-only prerequisite assessment, not a CONTROL and not execution authority.
**Scope:** existing FRW-OR8-QUAL and accepted ordinary lifecycle only. No new service manager, observer, collector, transport emulator or retry of stopped operations.

## 1. Current conclusion

A future scoped START/clean STOP is **technically conditional, not admission-ready**. Existing staged Core315 bytes are only inputs: R3 explicitly records `runnable_native_environment=NOT_QUALIFIED_NO_EXECUTION`, `stopped_physical_baseline=NOT_QUALIFIED`, zero Gateway/systemd execution and no future-boot custody credit (`OR8-FRW-OR8-QUAL-STAGING-MANIFEST-R3.json`, SHA `e74db56f…c81a`).

The accepted lifecycle normalizer is reusable but has no manager client (`scripts/friday_lifecycle.py:4`). It classifies caller-supplied observations; it does not obtain them. The static no-replay fixture review also expressly gives no product START, resume, redelivery, external delivery, generation or stopped-restore credit (`OR8-IC2-NO-REPLAY-FIXTURE-INTERNAL-REVIEW.json`, SHA `173d4e52…d732`, remaining_limits).

## 2. Inputs that must exist before an activation CONTROL

1. **Exact Core315 product baseline.** An independently accepted Core315 product release/build→payload binding and detached synthetic admission; separate Baseline CONTROL; fresh product install into owned empty SOURCE with actual typed receipt/seal/current/CAS/locks, stable H/S/J, exact locked runtime and effective unit. Current accepted file-only installer and staged native tree do not constitute this baseline.
2. **Exact synthetic seed and oracle.** One admitted data-only seed, full before/after inventory and expected readback. Preserve receipt leases, delivery obligations/attempts, managed ACK, delivered/uncertain/turn-owned UNKNOWN and pending resume. The accepted fixture can supply the static input/oracle, not proof of runtime behavior.
3. **Exact activation subject.** VM ID, fresh execution boot, source instance/op/attempt, H/S/J roots, release payload/native/project/runtime/config/unit SHAs, manager identity/scope, all profile/store roots, writer roster and every unit/socket/path/timer/D-Bus/CLI/worker activation route. Any unknown route or writer means NO START.
4. **Credential-free isolation.** No real accounts, credentials, receivers, inference, workers or production mounts/shares/forwarded sockets. External send/ACK/resume/model/network effects must be impossible by the admitted configuration or separately and explicitly accounted; absence of one adapter is not a complete boundary.
5. **Predeclared startup effect oracle.** Exact allowed STARTUP/HEALTH file/DB classes and forbidden external/delivery/ACK/resume/obligation effects. READY is health only, not migration/no-effect proof. If the existing configuration cannot establish this boundary for the seeded fixture, the CONTROL must say NO START rather than create an emulator/observer.

## 3. Maximum admitted operation

A future exact CONTROL should bind absolute start/end, one fresh boot, exact resources and at most:

- durable activation intent and exact pre-start readbacks;
- one publication of the already supported start permit;
- at most one stock `systemctl --user start` of the exact canonical unit;
- bounded stock manager/product health readbacks, with request outcome separate from current health;
- permit removal and absence readback before STOP;
- at most one admitted stock `systemctl --user stop` after settled/idle preconditions;
- read-only reconciliation, protected evidence preservation and the separately admitted stopped handoff/P0 phase.

No retry after lost response, no automatic restart dispatch, no Source424 exposure, no DEV effect, no restored START and no implicit P0/P1. If activation and P0 are separate phases, their exact admitted custody handoff must preserve the stopped writer fence; a CONTROL boundary must not silently assume continuity after locks are released.

## 4. Positive clean-STOP evidence

Reuse the accepted `observe_lifecycle` contract and stock `systemctl show/status`, relevant jobs, `journalctl`, product shutdown/exit records, cgroup and existing installer lock/current/CAS observations. Required facts are:

- original exact source instance/process identity, unit/home/release/runtime/config and bounded timestamps;
- final inactive/dead, MainPID=ControlPID=0, no related jobs, original process exited and cgroup empty;
- no forced stop, successful manager result, exit code 0 and positive `shutdown_complete` plus all required hooks successful;
- permit absent, effective policy verified, every writer excluded and actual held lock/root/current/CAS continuity through the selected cut;
- original START/STOP request outcomes retained independently, including any RESPONSE_UNKNOWN.

Only the conjunction qualifies `STOPPED_FENCED`. Dead process, exit 0, READY before STOP, absent PID, cgroup disappearance or `.clean_shutdown` alone is insufficient. Core315's actual child/writer shutdown semantics must be proved by this execution; they are not inherited from an offline template or Source424 review.

## 5. Operator decisions still required

1. Approve the exact synthetic release/trust roster and separate Baseline Materialization CONTROL.
2. After those artifacts and an effect-boundary review exist, approve one exact synthetic activation CONTROL with the above effect ceiling and absolute window.
3. Select resources for that case only after fresh host-free-RAM readback and practical benefit; 4 vCPU/dynamic RAM max 4 GiB is a ceiling, not a current change. VM remains Off when unused.
4. Require non-author technical review and original-Sol independent review of the exact CONTROL, then explicit owner approval. Any mutation requires a new exact review.

## 6. Stop conditions and feasibility

Missing product baseline, unbound runtime/unit/store/writer, unproven startup effect boundary, unexpected seed mutation, any external/ACK/delivery/resume effect outside the admitted oracle, forced/uncertain shutdown or lost writer continuity produces HOLD/NO P0. No additional architecture layer can substitute for those facts.

No immediate external resource is missing: the existing VM and staged inputs are sufficient as a starting environment. The blockers are unreleased product baseline/qualified records, unproven runtime effect/shutdown facts and absent separate admissions. No VM, service, product or native execution was performed in this assessment.
