# Derived Source424 shutdown R2

R2 applies to the same frozen original Source424 receipt as R1. The separate R2 overlay fixes four findings in the independent review. It does not enable managed STOP admission. The original seed, the R1 overlay and Core315 retain their established custody.

## Corrections and concrete consumers

| Ownership seam | R2 correction |
| --- | --- |
| `gateway/status.py` runtime status writer and `hermes_logging.py` queued handler admission | The stop owner seals, drains and checks the actual writer and listener generations. Handler creation and routing obey the same log admission gate. Forced shutdown does not acquire the strict listener. |
| `gateway/lifecycle_ledger.py` terminal record, `gateway/shutdown_watchdog.py` absolute cutoff and `gateway/run_startup.py` pending recovery | Startup requires a reader-verifiable terminal commit. Prepared records, a bare marker, interrupted preparation and a competing forced outcome leave recovery eligible. The stop owner finishes status and log work before preparing terminal custody. |
| `gateway/run_inbound.py` message entry, `gateway/run.py` turn executor and `gateway/run_shutdown.py` shutdown stages | Register accepted gateway callbacks at entry, fence new callbacks and join the physical turn executor before transcript and agent finalizers. Pending writers keep exact custody. Preserve D13 settlement at the transport/DB boundary, protected ODT/HTTPS checks and the existing post-interrupt guard. |
| `gateway/run_startup.py` Hosted Room start and `hermes_cli/nous_auth_keepalive.py` keepalive start | Initial and supervised room starts retain the actual start task despite cancellation of a waiter. Shutdown stops the bound route after that owner returns. A late keepalive lookup cannot cross the sealed generation into a successor. |
| `cron/scheduler.py` worktree maintenance and `cron/bot_chat_delivery.py` deferred drain | The ticker's auxiliary producers keep physical thread handles in its existing inventory. Shutdown closes their admission and joins work that outlasts the ticker, including Bot Chat's claimed delivery. |
| `gateway/control_socket.py`, `gateway/run_profile_reconcile.py`, `gateway/run_adapters.py` and `gateway/platforms/base.py` | Explicitly bound control mutations retain their own completions. Profile removal keeps its adapter custody until the close result is known. The stop owner establishes queue closure and joins retained tasks before transferring pending rows. |
| `gateway/shutdown_flush.py`, `utils.py` and `hermes_state_messages.py` | Strict pending-spool publication uses actual durable write/readback and an exact receiver. The source copy stays until that handoff succeeds. Recovery preserves ordered rows and recognizes an already applied exact batch. Legacy pending spools retain their reader path. |
| `gateway/session_persistence.py`, `hermes_state_registry.py`, `hermes_state.py` and `hermes_state_usage.py` | An external pin is not considered a lease without transfer. The registry fences opens before capturing caches. A retained off-loop worker owns SQLite close and forensic I/O under the original cutoff. Failed batch deltas stay with their owner without replay. A confirmed registry seal can reopen for a subsequent runner. The default worker generation is joined without permanently closing a reusable event loop. |
| `gateway/run.py` signal, PID and hard-exit paths | Managed SIGINT and SIGTERM keep emergency classification even when a legacy takeover exists. An early host-claim refusal cleans up the local claim. Restore process-exit telemetry while keeping it independent of affirmative shutdown credit. A settled ordinary service restart retains status 75. |


The adjacent writers and readers are named below by their exact R2 entry points.

- `cron/bot_chat_delivery.py:147` hands the deferred drain to the scheduler's retained worker at `cron/scheduler.py:646`. The worktree prune uses that same owner.
- `gateway/control_socket.py:273` dispatches an exact child for profile changes. `gateway/run_profile_reconcile.py:243` retains profile custody through the close. `gateway/platforms/base.py:5617` joins accepted turns through adapter reply and marker work. The Telegram pre-accept boundary at `plugins/platforms/telegram/adapter.py:3328` retains a late ordinary event as unconfirmed before gateway acknowledgement.
- `hermes_state_messages.py:506` consumes the ordered per-session batch in the actual DB writer. `hermes_state.py:1034` requests durable SQLite commit for that receiver and restores the previous synchronous setting. `utils.py:538` propagates strict atomic write and directory-sync failures.
- `hermes_cli/gateway_windows.py` startup evidence consumes the same verified lifecycle read and rejects bare legacy success for the matching life.

The original R1 tests whose positive result depended on direct clean publication, unconditional adapter cancellation or a spy-only spool are represented by the equivalent R2 lifecycle, cooperative adapter and actual durable writer controls. The remaining relevant R1 assertions are retained in the regression suites.

## Held and untested boundaries

Managed STOP remains `HOLD_PRE_EFFECT_REQUEST_JOB_CORRELATION`. The bound marker writer and unit renderer stay outside this overlay. Scope without affirmative writer settlement remains non-clean, including active MCP, enabled health export, external cron or memory providers, API response-store ownership, unproved transports/tools and unsettled adapter or control work. An ordinary detached restart requires positive custody. Pending payloads without a supported exact receiver or an unambiguous queue sequence keep their original custody and receive no preservation credit. A caller-owned default executor without an exclusive settlement proof is also unconfirmed. Windows can continue the ordinary exit contract, with clean credit withheld because the current directory-sync seam cannot attest it.

The source-level tests use extracted code with inert owners, inert schedule/clock controls and test-owned temporary storage. The pure interpreter is Python 3.12.16 and the locked runtime is 3.14.7. Gateway runtime, systemd/manager, actual process-tree/cgroup, native Windows, VM, network, install, migration, RMQ, P0/P1/live/DEV and the full native suite are `NOT_RUN`. Actual crash durability and native process-exit observation require separate qualification. The original-Astra terminal code re-review remains pending.
