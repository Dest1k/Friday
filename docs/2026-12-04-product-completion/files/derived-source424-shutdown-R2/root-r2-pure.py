"""Source424 R2 controller checks using extracted code and inert handles only."""
from __future__ import annotations

import ast
import asyncio
import contextlib
import contextvars
import concurrent.futures
import logging
from pathlib import Path
import signal
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

root = Path(__file__).parent / "overlay"


def extract(relative, names, **ns):
    path = root / relative
    unit = ast.parse(path.read_bytes(), str(path))
    found = {n.name: n for n in ast.walk(unit) if getattr(n, "name", "") in names}
    assert sorted(found) == sorted(names)
    nodes = [ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0),
             *(found[name] for name in names)]
    exec(compile(ast.fix_missing_locations(ast.Module(nodes, [])), str(path), "exec"), ns)
    return ns


class EarlyExit(unittest.TestCase):
    def test_refused_host_claim_releases_only_this_local_pid_and_lock(self):
        for fault in ("host", "pid-exists", "pid-write", "none"):
            with self.subTest(fault=fault):
                trace = []
                def write():
                    trace.append("pid")
                    if fault == "pid-exists":
                        raise FileExistsError
                    if fault == "pid-write":
                        raise OSError
                def claim(*, force):
                    trace.append("host")
                    if fault == "host":
                        raise SystemExit(75)

                imports = {
                    "atexit": SimpleNamespace(register=lambda callback: trace.append("registered")),
                    "gateway.shutdown_watchdog": SimpleNamespace(_runtime_shutdown_ownership_unconfirmed=lambda: False),
                    "gateway.status": SimpleNamespace(
                        acquire_gateway_runtime_lock=lambda: True, get_running_pid=lambda: None,
                        release_gateway_runtime_lock=lambda: trace.append("unlock"), write_pid_file=write,
                    ),
                }
                ns = extract("gateway/run.py", ["_start_gateway_claim_pid_file"],
                             _claim_host_gateway_role=claim, logger=logging.getLogger(),
                             _release_gateway_runtime_on_exit=lambda: trace.append("remove-owned-pid-and-unlock"))
                with patch.dict(sys.modules, imports):
                    if fault == "host":
                        with self.assertRaises(SystemExit) as exc:
                            ns["_start_gateway_claim_pid_file"]()
                        self.assertEqual(exc.exception.code, 75)
                        self.assertEqual(trace, ["pid", "host", "remove-owned-pid-and-unlock"])
                    elif fault == "pid-write":
                        with self.assertRaises(OSError):
                            ns["_start_gateway_claim_pid_file"]()
                        self.assertEqual(trace, ["pid", "remove-owned-pid-and-unlock"])
                    elif fault == "pid-exists":
                        self.assertFalse(ns["_start_gateway_claim_pid_file"]())
                        self.assertEqual(trace, ["pid", "unlock"])
                    else:
                        self.assertTrue(ns["_start_gateway_claim_pid_file"]())
                        self.assertEqual(trace, ["pid", "host", "registered"])

    def test_original_exit1_and_75_telemetry_and_custody(self):
        for requested, guarded in ((0, False), (1, False), (75, False), (78, False), (75, True)):
            with self.subTest(requested=requested, guarded=guarded):
                trace = []
                host = SimpleNamespace(ROLE_GATEWAY="gateway", owns_host_lock=lambda role: True,
                                       _cleanup_role=lambda role: trace.append("host-cleanup"))
                imports = {
                    "gateway": SimpleNamespace(host_rendezvous=host),
                    "gateway.shutdown_watchdog": SimpleNamespace(_runtime_shutdown_ownership_unconfirmed=lambda: guarded),
                    "gateway.restart": SimpleNamespace(GATEWAY_SERVICE_RESTART_EXIT_CODE=75),
                    "hermes_cli.observability.shared_metrics_process": SimpleNamespace(stamp_exit=trace.append),
                }
                ns = extract("gateway/run.py", ["_exit_after_graceful_shutdown"], suppress=contextlib.suppress,
                             sys=SimpleNamespace(stdout=SimpleNamespace(flush=lambda: None),
                                                 stderr=SimpleNamespace(flush=lambda: None)),
                             os=SimpleNamespace(_exit=trace.append), _best_effort=lambda fn: fn(),
                             _release_gateway_runtime_on_exit=lambda: trace.append("local-cleanup"))
                with patch.dict(sys.modules, imports):
                    ns["_exit_after_graceful_shutdown"](requested)
                if guarded:
                    self.assertEqual(trace, ["crash", 1])
                else:
                    self.assertEqual(trace, ["local-cleanup", "host-cleanup",
                                            "clean" if requested in (0, 75) else "crash", requested])


class Keepalive(unittest.TestCase):
    def test_pre_seal_start_cannot_cross_successor_generation(self):
        created = []
        ns = extract("hermes_cli/nous_auth_keepalive.py",
                     ["start_nous_auth_keepalive", "request_nous_auth_keepalive_stop",
                      "reopen_nous_auth_keepalive_after_shutdown"],
                     NOUS_AUTH_KEEPALIVE_INITIAL_DELAY_SECONDS=1, NOUS_INVOKE_JWT_MIN_TTL_SECONDS=90,
                     _interval_seconds=lambda n: 1, logger=logging.getLogger(),
                     threading=SimpleNamespace(Thread=lambda **kw: created.append(kw) or SimpleNamespace(
                         start=lambda: None, is_alive=lambda: False)),
                     _keepalive_loop=object(), _keepalive_generation=0,
                     _keepalive_sealed=False, _keepalive_lock=threading.Lock(),
                     _keepalive_thread=None, _keepalive_stop=threading.Event())
        def incoming_auth(_name):
            ns["request_nous_auth_keepalive_stop"]()
            self.assertTrue(ns["reopen_nous_auth_keepalive_after_shutdown"]())
            return {}
        ns["get_provider_auth_state"] = incoming_auth
        with patch.dict(sys.modules, {"hermes_cli.anon_auth": SimpleNamespace(is_guest_state=lambda state: False)}):
            self.assertIsNone(ns["start_nous_auth_keepalive"]())
            self.assertEqual(created, [])
            ns["get_provider_auth_state"] = lambda _: {}
            self.assertIsNotNone(ns["start_nous_auth_keepalive"]())
        self.assertEqual(len(created), 1)


class Owners(unittest.IsolatedAsyncioTestCase):
    async def test_real_signals_stay_emergency_even_with_legacy_takeover(self):
        for sig in (signal.SIGINT, signal.SIGTERM):
            called = []
            async def stop():
                called.append("stop")
            runner = SimpleNamespace(_shutdown_managed_ingress_held=True, stop=stop)
            imports = {
                "gateway.status": SimpleNamespace(
                    consume_planned_stop_marker_for_self=lambda: called.append("legacy") or True,
                    consume_takeover_marker_for_self=lambda: called.append("takeover") or True),
                "gateway.shutdown_forensics": SimpleNamespace(
                    snapshot_shutdown_context=lambda _: {}, format_context_for_log=lambda _: "test"),
            }
            name = "_start_gateway_make_shutdown_signal_handler"
            ns = extract("gateway/run.py", [name], asyncio=asyncio, signal=signal,
                         logger=logging.getLogger(), _best_effort=lambda fn, *args: fn())
            state = [False]
            handler = ns[name](runner, state)
            with patch.dict(sys.modules, imports):
                handler()
                await asyncio.sleep(0)
                self.assertEqual(called, [])
                handler(sig)
                await asyncio.sleep(0)
            self.assertEqual(called, ["stop"])
            self.assertEqual(state, [True])
            self.assertTrue(runner._stop_requested_by_signal)
            self.assertTrue(runner._shutdown_managed_os_emergency)

    async def test_cancelled_initial_room_waiter_does_not_drop_late_service(self):
        first = asyncio.Event()
        finish = asyncio.Event()
        observed = []
        async def fake_to_thread(fn):
            first.set()
            await finish.wait()
            runner._hosted_room_worker_route = "native"
            return "owner"
        async def stop_room(timeout):
            observed.append(runner._hosted_room_worker_route)
            return True

        ensure = extract("gateway/run_startup.py", ["_ensure_hosted_room_worker"],
                         asyncio=SimpleNamespace(create_task=asyncio.create_task, to_thread=fake_to_thread,
                                                 shield=asyncio.shield))["_ensure_hosted_room_worker"]
        join = extract("gateway/run_shutdown.py", ["_stop_join_hosted_room_worker"],
                       asyncio=asyncio)["_stop_join_hosted_room_worker"]
        runner = SimpleNamespace(_startup_should_abort=lambda: False, _start_hosted_room_worker_sync=object(),
                                 _stop_hosted_room_worker=stop_room)
        original = asyncio.create_task(ensure(runner))
        await first.wait()
        original.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await original
        ctx = SimpleNamespace(tasks=set(), remaining=lambda: 1.0)
        stopper = asyncio.create_task(join(runner, ctx))
        await asyncio.sleep(0)
        self.assertFalse(stopper.done())
        self.assertEqual(observed, [])
        self.assertIn(runner._hosted_room_start_owner, ctx.tasks)
        finish.set()
        self.assertTrue(await stopper)
        self.assertEqual(observed, ["native"])

    async def test_gateway_inbound_real_owner_joins_before_thread_pool_fence(self):
        started = asyncio.Event()
        finish = asyncio.Event()
        trace = []
        async def owned(event):
            started.set()
            await finish.wait()
            return event
        inbound = extract("gateway/run_inbound.py", ["_handle_message"],
                          asyncio=asyncio, atracked=lambda name: lambda fn: fn)["_handle_message"]
        join = extract("gateway/run_shutdown.py", ["_stop_join_turn_writers"],
                       asyncio=asyncio)["_stop_join_turn_writers"]
        runner = SimpleNamespace(_handle_owned_message=owned, _running_agents={},
                                 _active_api_run_count=lambda: 0)
        fake_run = SimpleNamespace(GatewayRunner=SimpleNamespace(
            _stop_turn_executor_for_shutdown=lambda runner: trace.append("pool") or ()),
            _await_thread_exit=lambda *_: True)
        ctx = SimpleNamespace(tasks=set(), remaining=lambda: 1.0, deadline=100,
                              deferred_count=lambda: 0, adapter_owners=[], turn_writers_settled=False)
        with patch.dict(sys.modules, {"gateway.run": fake_run}):
            owner = asyncio.create_task(inbound(runner, "accepted"))
            await started.wait()
            joiner = asyncio.create_task(join(runner, ctx))
            await asyncio.sleep(0)
            self.assertEqual(trace, [])
            self.assertTrue(runner._shutdown_inbound_sealed)
            self.assertIsNone(await inbound(runner, "late"))
            finish.set()
            self.assertEqual(await owner, "accepted")
            self.assertTrue(await joiner)
        self.assertEqual(trace, ["pool"])

    async def test_owned_default_generation_has_a_same_loop_successor(self):
        loop = asyncio.get_running_loop()
        await asyncio.to_thread(lambda: "inert predecessor")
        pool = loop._default_executor
        async def run_io(ctx, name, operation):
            return True, await asyncio.to_thread(operation)
        owner = SimpleNamespace(_shutdown_loop_executor=pool, _stop_run_owned_io=run_io)
        fn = extract("gateway/run_shutdown.py", ["_stop_gateway_default_executor"], asyncio=asyncio,
                     _UNSET=object())["_stop_gateway_default_executor"]
        self.assertTrue(await fn(owner, object()))
        self.assertIsNot(loop._default_executor, pool)
        self.assertTrue(loop._default_executor._hermes_gateway_reusable)
        self.assertEqual(await asyncio.to_thread(lambda: "inert successor"), "inert successor")
        self.assertFalse(await fn(owner, object()))
        self.assertEqual(await asyncio.to_thread(lambda: 75), 75)

    async def test_spool_does_not_clear_new_head_during_writer_return(self):
        start = asyncio.Event()
        finish = asyncio.Event()
        msg = SimpleNamespace(source=object())
        late = SimpleNamespace(source=object())
        async def custody(ctx, label, fn):
            start.set()
            await finish.wait()
            return True, fn()
        runner = SimpleNamespace(_pending_messages={"key": msg}, _queued_events={},
                                 _stop_run_owned_io=custody,
                                 session_store=SimpleNamespace(peek_session_id=lambda key: "session"))
        ctx = SimpleNamespace(turn_writers_settled=True, adapter_owners=[], unconfirmed=None,
                              deadline=100, remaining=lambda: 1)
        spool = extract("gateway/run_shutdown.py", ["_stop_spool_pending"])["_stop_spool_pending"]
        with patch.dict(sys.modules, {"gateway.shutdown_flush": SimpleNamespace(
            flush_shutdown_queues_to_file=lambda *args, **kwargs: "inert receipt")}):
            task = asyncio.create_task(spool(runner, ctx))
            await start.wait()
            runner._pending_messages["key"] = late
            finish.set()
            await task
        self.assertIs(runner._pending_messages["key"], late)
        self.assertIn("changed", ctx.unconfirmed)


    async def test_late_telegram_does_not_accept_update_before_handoff(self):
        message = SimpleNamespace(_gateway_accepted=True)
        holder = SimpleNamespace(_shutdown_queue_sealed=True, _is_album_handoff_during_restart=lambda event: False)
        claims = []
        holder._accept_update = lambda: claims.append("accepted")
        holder._fail_update_preparation = lambda: claims.append("unconfirmed")
        retain = extract("gateway/platforms/base.py", ["_retain_late_shutdown_event"])["_retain_late_shutdown_event"]
        holder._retain_late_shutdown_event = lambda event: retain(holder, event)
        fn = extract("plugins/platforms/telegram/adapter.py", ["handle_message"])["handle_message"]
        with patch.dict(sys.modules, {
            "gateway.external_word_intent": SimpleNamespace(is_external_word_request=lambda event: False),
            "gateway.ordinary_f06_intent": SimpleNamespace(selected=lambda event: False),
        }):
            await fn(holder, message)
        self.assertEqual(claims, ["unconfirmed"])
        self.assertEqual(holder._shutdown_late_events, [message])
        self.assertFalse(message._gateway_accepted)

    async def test_unproved_receiver_does_not_block_independent_spool(self):
        failed = SimpleNamespace(source=object())
        succeeded = SimpleNamespace(source=object())
        async def custody(ctx, label, fn):
            return True, fn()
        runner = SimpleNamespace(_pending_messages={"bad": failed, "good": succeeded},
                                 _queued_events={}, _stop_run_owned_io=custody,
                                 session_store=SimpleNamespace(peek_session_id=lambda key: key))
        ctx = SimpleNamespace(turn_writers_settled=True, adapter_owners=[], unconfirmed=None,
                              deadline=10, remaining=lambda: 1)
        def write(pending, overflow, **kwargs):
            if "bad" in pending:
                raise RuntimeError("unconfirmed receiver")
            return "good-receipt"
        spool = extract("gateway/run_shutdown.py", ["_stop_spool_pending"])["_stop_spool_pending"]
        with patch.dict(sys.modules, {"gateway.shutdown_flush": SimpleNamespace(
            flush_shutdown_queues_to_file=write)}):
            await spool(runner, ctx)
        self.assertEqual(runner._pending_messages, {"bad": failed})
        self.assertIn("lack a durable spool handoff", ctx.unconfirmed)


class CronCustody(unittest.TestCase):
    def test_real_deferred_bot_chat_worker_fences_late_admission(self):
        start = threading.Event()
        finish = threading.Event()
        joined = threading.Event()
        class Dir:
            def resolve(self): return self
            def __truediv__(self, value): return self
            def is_dir(self): return True
        def drain(path):
            start.set()
            finish.wait(1)
        def release():
            joined.set()
        ns = extract("cron/scheduler.py",
                     ["start_gateway_cron_worker", "_retain_unconfirmed_shutdown_owner",
                      "close_gateway_cron_worker_admission", "gateway_shutdown_work_state"],
                     threading=threading, _shutdown_work_lock=threading.Lock(),
                     _gateway_cron_admission_closed=False, _shutdown_abandoned_owners=[],
                     _gateway_cron_worker_threads=set(), _shutdown_pending_sweeps=set())
        bot = extract("cron/bot_chat_delivery.py", ["drain_in_background"],
                      get_hermes_home=Dir, contextvars=contextvars, drain=drain,
                      _running_lock=threading.Lock(), _running=set())["drain_in_background"]
        with patch.dict(sys.modules, {"cron.scheduler": SimpleNamespace(**ns),
            "hermes_cli.backend_retirement": SimpleNamespace(retirement=SimpleNamespace(
                acquire=lambda: True, release=release))}):
            bot()
            try:
                self.assertTrue(start.wait(1))
                ns["close_gateway_cron_worker_admission"]()
                self.assertEqual(ns["gateway_shutdown_work_state"](), (False, True))
                self.assertFalse(ns["start_gateway_cron_worker"](lambda: None, name="late"))
            finally:
                finish.set()
                owned = list(ns["_gateway_cron_worker_threads"])
                for thread in owned:
                    thread.join(1)
        self.assertTrue(joined.is_set())
        self.assertEqual(ns["gateway_shutdown_work_state"](), (False, False))


    def test_real_worktree_prune_is_counted_until_worker_exit(self):
        started = threading.Event()
        finish = threading.Event()
        def prune(repo):
            self.assertEqual(repo, "inert")
            started.set()
            finish.wait(1)
        ns = extract("cron/scheduler.py",
                     ["start_gateway_cron_worker", "_retain_unconfirmed_shutdown_owner",
                      "close_gateway_cron_worker_admission", "gateway_shutdown_work_state",
                      "_maybe_run_worktree_maintenance"],
                     threading=threading, time=time, logger=logging.getLogger(),
                     _shutdown_work_lock=threading.Lock(), _gateway_cron_admission_closed=False,
                     _shutdown_abandoned_owners=[], _gateway_cron_worker_threads=set(),
                     _shutdown_pending_sweeps=set(), _last_worktree_maintenance_at=None,
                     _worktree_maintenance_lock=threading.Lock(), _WORKTREE_MAINTENANCE_INTERVAL_SECONDS=60,
                     _worktree_maintenance_repos=lambda: ["inert"])
        with patch.dict(sys.modules, {"hermes_cli.worktree_ops":
                        SimpleNamespace(_prune_stale_worktrees=prune)}):
            ns["_maybe_run_worktree_maintenance"]()
            try:
                self.assertTrue(started.wait(1))
                ns["close_gateway_cron_worker_admission"]()
                self.assertEqual(ns["gateway_shutdown_work_state"](), (False, True))
            finally:
                finish.set()
                for thread in list(ns["_gateway_cron_worker_threads"]):
                    thread.join(1)
        self.assertEqual(ns["gateway_shutdown_work_state"](), (False, False))


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    unittest.main(verbosity=2)
