# Derived Source424 shutdown

The overlay removes the detached diagnostic writer, retains the bounded in-process snapshot, and moves producer close, joins, DB/log closure and terminal publication into the existing stop owner. It closes the legacy marker path on a recognized Friday managed launch, including when native invocation identity is missing. A real OS signal retains the emergency path. There is no positive managed admission or stop credit without accepted-request, specific-job and invocation correlation. The existing marker writer, unit renderer and their caller contracts are held at their parental bytes.

## Changed ownership seams

References in this table are to the frozen Source424 unless the symbol is newly added.

| Existing seam | Role and consumer |
| --- | --- |
| `gateway/run.py` at 4612, 4924, 5325, 5784, 5885 and 6325 | The caller passes real control, cron, housekeeping, watchdog-related, keepalive, startup and log handles to the single stop owner. A watcher callback must revalidate a legacy marker and cannot initiate managed teardown. The exit funnel consumes the owner result and cannot publish clean. |
| `gateway/run_shutdown.py` at 1942, 2096, 2151, 2174, 2328 and 2473 | Close admission, settle tool and adapter work, preserve pending messages, verify D13/executor/ODT/HTTPS custody, close DB and logs, then publish terminal outcome and release runtime ownership. Unknown owners retain the guarded state. |
| `gateway/status.py` at 1797 and 2067, `gateway/lifecycle_ledger.py` at 298, `gateway/run_startup.py` at 1126 and 1458, `gateway/shutdown_watchdog.py` at 320 | Validate the legacy marker, seal the status writer, require an explicit typed outcome, retain the actual Hosted Room startup task, and let the next startup recover pending active turns unless it sees a confirmed clean predecessor. The existing watchdog shares the absolute stop cutoff and can record failure. |
| `gateway/control_socket.py` at 259 and 330, `hermes_cli/nous_auth_keepalive.py` at 233, `cron/scheduler_delivery.py` at 265, 1162, 1251 and 1507, `cron/scheduler.py` at 1465, 1935, 2675, 3589 and 4386 | The producer owner closes socket admission and joins connection tasks. Keepalive returns its exact thread. Cron delivery keeps loop-callback custody beyond a waiter's cancellation. Cron also retains timed-out local owners and the real post-tick callback. |
| `gateway/run_adapters.py` at 116 and `gateway/shutdown_flush.py` at 31 | The stop owner consumes bounded adapter disconnect results and strict pending-spool write/readback boundaries. Existing profile-removal and default spool paths retain their prior API. |
| `hermes_logging.py` at 700, 725 and 810 | Seal file-log admission, stop the actual queue listener, and confirm handler flush and close through the retained gateway log worker. |
| `gateway/session_persistence.py` at 42 and 201, `gateway/session_db_recovery.py` at 85 and 145, `hermes_state_registry.py` at 137, 195 and 323, `hermes_state.py` at 854 and 1509, `hermes_state_usage.py` at 105, 138 and 197 | Stop new cache/token admission, retain opens and exact leases, and confirm token writer, SQLite reader and writer closure. The verified healthy path needs no explicit checkpoint or WAL reset. |

## Held boundaries

- Managed ingress remains `HOLD_PRE_EFFECT_REQUEST_JOB_CORRELATION`. This overlay operates with the unchanged existing legacy emitter and does not qualify its marker as managed authority.
- Active MCP and enabled health export can lose a child, writer or close error through current cleanup APIs. API Server response stores and active API workers have no verified strict close here. Configured third-party memory provider teardown and external cron provider teardown also lack affirmative closure. The respective branches remain non-clean and preserve ownership when the stop owner cannot settle them.
- Abandoned cron cleanup, late SQLite opens, already detached cron owners, or a control request with ambiguous completion block positive settlement. Already accepted detached restart remains behind confirmed closure. Invoking its existing watchdog launcher on unknown custody would permit a restart at the old waiter's deadline while the predecessor is still alive. The settled ordinary service restart retains its distinct exit-75 outcome.
- Fault behavior at actual native deadlines, systemd cgroups, real child processes, real file-system crash recovery, DB durability in the deployed artifact, full native regression and the eventual install all require separate qualification. The portable tests exercise extracted source definitions against inert handles and unit-test fixtures.

## Artifact identity

The manifest binds the parent source receipt, parent tree, exact before/after mode and SHA-256 for each path, and the raw patch SHA-256. The overlay has no derived Git identity, release identity, native build or qualification. Original Source424 and Core315 remain frozen.
