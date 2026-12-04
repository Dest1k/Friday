# C physical-join interfaces for A integration

CONTROL: `KIMI-C-PHYSICAL-JOINS-OFFLINE-IMPLEMENTATION-20261204-C1`.
All deadlines below are the remaining portion of A's original monotonic D. No method extends D.
A must check every returned verdict; `False` is non-clean and retains the applicable owner state.

## Request-and-return initiators

- `GatewayAdapterLifecycleMixin._request_stop_and_return(reason, failure=False, cleanly=False)`
  latches the first reason and returns the actual `_stop_task`, creating `GatewayRunner._stop_impl`
  directly when needed. It never awaits that owner. `_request_clean_exit(reason)` uses the same graph
  for partial startup. Only A's genuine outer caller should await `_stop_task`.
- Fatal adapter paths already use this seam. Reconnect and profile/MCP/Room starts are fenced once
  stop begins; an in-flight connect is disposed rather than published after the fence.

## Required physical-settlement calls

1. Close the listener and join control work before A seals any executor used by control replies:

   `await runner._control_server.stop(drain=True, deadline=D) -> bool`

   This joins the server's own connection tasks and handler pool. A D02 verb exposes
   `join_physical(deadline=D)` on its handler; the server invokes it automatically. D02 joins its
   private future/thread before dependent `run_coroutine_threadsafe` jobs. Reply timeout/disconnect
   does not release any child.

2. Join retained runner-owned loop tasks, excluding the current task and `_stop_task`:

   - `await runner.join_profile_control_jobs(deadline=D) -> bool`
   - `await runner._join_adapter_producers(deadline=D) -> bool`

   The latter covers retained fatal handlers, cleanup/connect tasks, supervised tasks, the current
   reconnect watcher, and per-profile reconnect tasks. A must cancel its ordinary watchers first and
   then consume these actual results; cancellation alone is not completion.

3. Stop native Rooms through the existing A helper, or equivalently off the event loop:

   `await asyncio.to_thread(stop_native_room_service, runner, timeout=max(0, D-time.monotonic()))`

   The returned `bool` covers the runtime supervisor, room threads, and native RPC turn threads.
   The native service lock stays held through that join, and later native admission is refused.
   Do not drain a caller-owned embedded/global Room service through this native runner interface.

4. Stop cron housekeeping before the final producer census, then join each concrete owner:

   - `runner._cron_thread.stop_and_join(timeout=remaining) -> bool` when that supervisor exists;
   - `cron.bot_chat_delivery.stop_and_join(timeout=remaining) -> bool`;
   - `cron.scheduler.join_cron_producers(timeout=remaining) -> bool`.

   A owns and must separately stop/join the gateway housekeeping thread. `join_cron_producers`
   fences new dispatch, waits actual futures and launcher/acknowledged-worker exits, then shuts down
   and joins all retained cron pool threads. Empty job IDs, a terminal ledger row, or launcher exit
   alone are not physical completion. A scoped external worker that cannot settle by D returns
   `False`; C never kills it as a substitute for completion.

5. Stop the Nous writer off-loop and check the result:

   `stop_nous_auth_keepalive(timeout=remaining) -> bool`.

   A live thread is retained on timeout and new keepalive starts are refused. A should not clear or
   replace that handle independently.

6. Use MCP's actual close verdict in A's existing nonblocking wrapper:

   `shutdown_mcp_servers(scope=..., names=..., timeout=remaining) -> bool`.

   The bare wildcard call closes selected clients before draining/stopping the dedicated loop,
   joining its thread, and checking its scoped child reaper. Registry entries are removed only for
   successful closes. Scoped/profile calls deliberately leave unrelated profiles and their shared
   loop alone. A must return this boolean from `_shutdown_mcp_servers_nonblocking` and physically
   join the helper thread that A creates; a returned wrapper or `None` is not completion.

## Ownership boundary

No manager, service registry, global process kill, or new product API is introduced. Handles live at
their existing creators. C does not edit A's runner/startup/shutdown/DB/status/log files or B's
accepted-work files. A remains responsible for final DB/status/log ordering and for preserving the
first failure/deadline even if a later physical retry succeeds.
