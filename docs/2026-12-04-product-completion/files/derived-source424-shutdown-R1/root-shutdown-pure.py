"""Run exact extracted shutdown functions against inert handles (standard library only)."""
import ast
import asyncio
import concurrent.futures
import contextlib
import logging
from logging.handlers import QueueHandler
from pathlib import Path
import signal
import sys
import types
import unittest
from unittest.mock import patch
import weakref

overlay = Path(sys.argv.pop(1))


def source(path):
    return ast.parse((overlay / path).read_text())


def exact(path, names, namespace):
    nodes = {
        node.name: node for node in source(path).body if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }
    unit = ast.Module(body=[nodes[name] for name in names], type_ignores=[])
    exec(compile(unit, path, "exec"), namespace)
    return namespace


signal_name = "_start_gateway_make_shutdown_signal_handler"


class SignalControls(unittest.IsolatedAsyncioTestCase):
    async def test_watcher_stale_missing_foreign_or_unbound_and_single_ordinary_stop(self):
        for marker in (False, True):
            with self.subTest(marker=marker):
                stopped = []
                imports = {
                    "gateway.status": types.SimpleNamespace(
                        consume_planned_stop_marker_for_self=lambda: marker,
                        consume_takeover_marker_for_self=lambda: False,
                    ),
                    "gateway.shutdown_forensics": types.SimpleNamespace(
                        snapshot_shutdown_context=lambda received: {"signal": received},
                        format_context_for_log=lambda context: str(context["signal"]),
                    ),
                }
                async def stop():
                    stopped.append("stop")
                owner = types.SimpleNamespace(stop=stop, _shutdown_managed_ingress_held=False)
                unexpected = [False]
                handler = exact("gateway/run.py", [signal_name], dict(
                    asyncio=asyncio, signal=signal, logger=logging.getLogger("test.signal"),
                    _best_effort=lambda fn, *args: fn(),
                ))[signal_name](owner, unexpected)
                with patch.dict(sys.modules, imports):
                    handler()
                    if not marker:
                        self.assertEqual(stopped, [])
                    handler(signal.SIGTERM)
                    handler(signal.SIGTERM)
                    await asyncio.sleep(0)
                self.assertEqual(stopped, ["stop"])
                self.assertEqual(unexpected, [not marker])

    async def test_managed_rejects_watcher_and_real_term_is_emergency(self):
        calls = []
        async def stop():
            calls.append("stop")
        imports = {
            "gateway.status": types.SimpleNamespace(
                consume_planned_stop_marker_for_self=lambda: calls.append("legacy") or True,
                consume_takeover_marker_for_self=lambda: False,
            ),
            "gateway.shutdown_forensics": types.SimpleNamespace(
                snapshot_shutdown_context=lambda received: {},
                format_context_for_log=lambda _: "snapshot",
            ),
        }
        owner = types.SimpleNamespace(stop=stop, _shutdown_managed_ingress_held=True)
        unexpected = [False]
        handler = exact("gateway/run.py", [signal_name], dict(
            asyncio=asyncio, signal=signal, logger=logging.getLogger("test.signal"),
            _best_effort=lambda fn, *args: fn(),
        ))[signal_name](owner, unexpected)
        with patch.dict(sys.modules, imports):
            for _shape in ("stale", "foreign", "coalesced", "missing", "late"):
                handler()
                await asyncio.sleep(0)
            self.assertEqual(calls, [])
            handler(signal.SIGTERM)
            await asyncio.sleep(0)
        self.assertEqual(calls, ["stop"])
        self.assertEqual(unexpected, [True])


class TerminalControls(unittest.TestCase):
    def test_hard_exit_does_not_invent_clean(self):
        for code, unconfirmed, expected in ((0, False, 0), (1, False, 1),
                                           (75, False, 75), (78, False, 78), (0, True, 1)):
            with self.subTest(code=code, unconfirmed=unconfirmed):
                trace = []
                imports = {
                    "gateway.shutdown_watchdog": types.SimpleNamespace(
                        _runtime_shutdown_ownership_unconfirmed=lambda: unconfirmed,
                    ),
                    "hermes_cli.observability.shared_metrics_process": types.SimpleNamespace(
                        stamp_exit=lambda status: trace.append(status),
                    ),
                }
                hard_exit = exact("gateway/run.py", ["_exit_after_graceful_shutdown"], dict(
                    sys=types.SimpleNamespace(stdout=types.SimpleNamespace(flush=lambda: None),
                                              stderr=types.SimpleNamespace(flush=lambda: None)),
                    os=types.SimpleNamespace(_exit=lambda value: trace.append(value)),
                    suppress=contextlib.suppress,
                ))["_exit_after_graceful_shutdown"]
                with patch.dict(sys.modules, imports):
                    hard_exit(code)
                self.assertEqual(trace, ["crash", 1] if expected == 1 else [expected])

    def test_no_detached_diagnostic_and_one_terminal_owner(self):
        run = source("gateway/run.py")
        old_hook = next(node for node in run.body if getattr(node, "name", "") == signal_name)
        self.assertNotIn("spawn_async_diagnostic", ast.unparse(old_hook))
        self.assertIn("snapshot_shutdown_context", ast.unparse(old_hook))
        self.assertFalse(any(isinstance(node, ast.Call) and getattr(node.func, "id", None) == "mark_exited" for node in ast.walk(run)))
        mixin = next(node for node in source("gateway/run_shutdown.py").body
                     if getattr(node, "name", "") == "GatewayShutdownMixin")
        stop = ast.unparse(next(node for node in mixin.body if getattr(node, "name", "") == "_stop_impl"))
        expected = ("_stop_begin_teardown", "_stop_gateway_producers(self,",
                    "_stop_finalize_agents_and_adapters", "_stop_gateway_mcp(self,",
                    "_stop_quiesce_and_close_session_dbs", "_stop_persist_exit_state")
        positions = [stop.index(call) for call in expected]
        self.assertEqual(positions, sorted(positions))
        terminal = ast.unparse(next(node for node in mixin.body if
                                    getattr(node, "name", "") == "_stop_persist_exit_state"))
        expected = ("await close_runtime_status_async", "await _close_gateway_logs",
                    "if mark_exited", "remove_pid_file_for_shutdown()", "release_gateway_runtime_lock_for_shutdown()")
        positions = [terminal.index(call) for call in expected]
        self.assertEqual(positions, sorted(positions))


class Clock:
    def __init__(self, value=0):
        self.value = value
    def monotonic(self):
        return self.value


class CronControls(unittest.IsolatedAsyncioTestCase):
    async def test_late_delivery_remains_in_custody_after_callback_is_cancelled(self):
        clock = Clock()
        namespace = exact("cron/scheduler_delivery.py",
                          ["_schedule_delivery_on_gateway", "wait_for_gateway_deliveries"], {
            "_gateway_delivery_lock": contextlib.nullcontext(),
            "_gateway_delivery_work": weakref.WeakKeyDictionary(),
            "time": clock, "asyncio": asyncio,
        })
        loop = asyncio.get_running_loop()
        started = asyncio.Event()
        allow_exit = asyncio.Event()
        actual_delivery = None

        def schedule(coro, _loop):
            nonlocal actual_delivery
            actual_delivery = asyncio.create_task(coro)
            return concurrent.futures.Future()

        async def delivery():
            started.set()
            await allow_exit.wait()

        with patch.dict(sys.modules, {"agent.async_utils": types.SimpleNamespace(
                safe_schedule_threadsafe=schedule)}):
            waiter = namespace["_schedule_delivery_on_gateway"](delivery(), loop)
            await started.wait()
            waiter.cancel()
            self.assertTrue(namespace["_gateway_delivery_work"].get(loop))
            with patch.object(clock, "monotonic", side_effect=[0, 0.1, 0.2]):
                self.assertFalse(await namespace["wait_for_gateway_deliveries"](0.15))
            allow_exit.set()
            await actual_delivery
            self.assertTrue(await namespace["wait_for_gateway_deliveries"](1))

    async def test_post_tick_sweep_owns_writer_until_callback_finishes(self):
        trace = []
        ns = exact("cron/scheduler.py", ["gateway_shutdown_work_state",
                   "_retain_unconfirmed_shutdown_owner", "_sweep_mcp_orphans_when_all_done"], {
            "contextlib": contextlib, "concurrent": concurrent,
            "_shutdown_work_lock": contextlib.nullcontext(), "_shutdown_abandoned_owners": [],
            "_shutdown_pending_sweeps": set(), "logger": logging.getLogger("test.sweep"),
        })
        state = ns["gateway_shutdown_work_state"]
        ns["_sweep_mcp_orphans"] = lambda: trace.append(state())
        a, b = concurrent.futures.Future(), concurrent.futures.Future()
        ns["_sweep_mcp_orphans_when_all_done"]([a, b])
        a.set_result(None)
        self.assertEqual(state(), (False, True))
        b.set_result(None)
        self.assertEqual(trace, [(False, True)])
        self.assertEqual(state(), (False, False))
        ns["_retain_unconfirmed_shutdown_owner"](a)
        self.assertEqual(state(), (True, False))

    async def test_expired_clock_cannot_confirm_empty_queue(self):
        ns = exact("cron/scheduler_delivery.py", ["wait_for_gateway_deliveries"], dict(
            asyncio=asyncio, time=Clock(10), _gateway_delivery_lock=contextlib.nullcontext(),
            _gateway_delivery_work={},
        ))
        self.assertFalse(await ns["wait_for_gateway_deliveries"](10))


class ProducerControls(unittest.IsolatedAsyncioTestCase):
    async def test_unsettled_keepalive_or_control_refuses_settlement(self):
        for fault in ("none", "keepalive", "control", "clock"):
            with self.subTest(fault=fault):
                trace = []

                async def stop_control(*, strict):
                    self.assertTrue(strict)
                    trace.append("control-close")
                    if fault == "control":
                        raise OSError("inert control close failure")

                control = types.SimpleNamespace(
                    close_admission=lambda: trace.append("control-admission"), stop=stop_control,
                )
                handle = object()
                runner = types.SimpleNamespace(_shutdown_control_server=control)

                async def join(thread, timeout):
                    self.assertIs(thread, handle)
                    self.assertGreaterEqual(timeout, 0)
                    trace.append("keepalive-join")
                    return fault != "keepalive"

                namespace = exact("gateway/run.py", ["_request_gateway_producer_stop",
                            "_stop_gateway_producers"], dict(
                    asyncio=asyncio, time=Clock(1 if fault == "clock" else 0),
                    logger=logging.getLogger("test.producer"),
                    sys=types.SimpleNamespace(modules={"hermes_cli.nous_auth_keepalive":
                        types.SimpleNamespace(request_nous_auth_keepalive_stop=lambda: handle)}),
                    _await_thread_exit=join,
                ))
                self.assertIs(await namespace["_stop_gateway_producers"](runner, 1), fault == "none")
                expected = ["control-admission"]
                if fault != "clock":
                    expected.extend(["control-close", "keepalive-join"])
                self.assertEqual(trace, expected)

    async def test_restart_safe_worker_still_has_local_custody(self):
        class Builtin:
            pass

        clock = Clock()
        inspected = []
        async def pretend(*args):
            return True

        async def wait_on_delivery(_deadline):
            inspected.append("delivery")
            return True

        async def elapse(_duration):
            clock.value = 2

        runner = types.SimpleNamespace(_shutdown_cron=(None, Builtin(), None, None))
        namespace = exact("gateway/run.py", ["_stop_gateway_producers"], dict(
            asyncio=types.SimpleNamespace(
                create_task=asyncio.create_task, to_thread=pretend, gather=asyncio.gather,
                timeout=asyncio.timeout, shield=asyncio.shield, sleep=elapse,
            ),
            time=clock, sys=sys, _request_gateway_producer_stop=lambda owner: None, _await_thread_exit=pretend,
            _stop_cron_provider=lambda provider: True,
        ))
        imports = {
            "cron.scheduler": types.SimpleNamespace(
                get_running_job_details=lambda: [{"restart_safe": True}],
                gateway_shutdown_work_state=lambda: (False, False),
            ),
            "cron.scheduler_delivery": types.SimpleNamespace(wait_for_gateway_deliveries=wait_on_delivery),
            "cron.scheduler_provider": types.SimpleNamespace(InProcessCronScheduler=Builtin),
        }
        with patch.dict(sys.modules, imports):
            self.assertFalse(await namespace["_stop_gateway_producers"](runner, 1))
        self.assertEqual(inspected, [])

    async def test_active_mcp_even_joined_is_unconfirmed(self):
        for active in (False, True):
            with self.subTest(active=active):
                trace = []
                core = types.SimpleNamespace(
                    _mcp_loop=object() if active else None, _mcp_thread=None, _servers={},
                    _death_supervisor=None, _supervised_pgids=set(),
                )
                runner = types.SimpleNamespace(config=None)

                async def cleanup(**kwargs):
                    trace.append(kwargs["runner"])
                    return True

                ns = exact("gateway/run.py", ["_stop_gateway_mcp"], dict(
                    time=Clock(0), logger=logging.getLogger("test.mcp"),
                    sys=types.SimpleNamespace(modules={"tools.mcp_tool": core}),
                    _shutdown_mcp_servers_nonblocking=cleanup,
                ))
                self.assertIs(await ns["_stop_gateway_mcp"](runner, 5), not active)
                self.assertEqual(trace, [runner] if active else [])
                if active:
                    self.assertIs(runner._shutdown_mcp_owners[0][0], core._mcp_loop)


class LogControls(unittest.TestCase):
    def test_admission_seal_listener_and_flush_failure(self):
        for fault in ("none", "flush", "thread", "pending", "late"):
            with self.subTest(fault=fault):
                trace = []
                alive = [fault != "thread"]
                clock = Clock(1000 if fault == "late" else 0)

                def stop():
                    trace.append("queue")
                    alive[0] = False

                def flush():
                    trace.append("flush")
                    if fault == "flush":
                        raise OSError("inert flush failure")

                handle = types.SimpleNamespace(flush=flush, close=lambda: trace.append("close"))
                listener = types.SimpleNamespace(
                    stop=stop, _thread=types.SimpleNamespace(is_alive=lambda: alive[0]),
                )
                queue = types.SimpleNamespace(empty=lambda: fault != "pending",
                                              put_nowait=lambda record: trace.append("enqueue"))
                ns = exact("hermes_logging.py", ["_NonFormattingQueueHandler",
                                                "close_log_queue_for_shutdown"], dict(
                    QueueHandler=QueueHandler, logging=logging, _queue_shutdown_started=False,
                    _queue_admission_lock=contextlib.nullcontext(), _queue_state_lock=contextlib.nullcontext(),
                    _queue_listener=listener, _log_queue=queue, _queued_file_handlers=[handle],
                    _ProfileRoutingFileHandler=type("InertRouting", (), {}),
                ))
                with patch.dict(sys.modules, {"time": clock}):
                    result = ns["close_log_queue_for_shutdown"](100)
                expected = {
                    "none": ["queue", "flush", "close"], "flush": ["queue", "flush"],
                    "thread": [], "pending": ["queue"], "late": [],
                }[fault]
                self.assertEqual(result, fault == "none")
                self.assertEqual(trace, expected)
                if fault != "late":
                    ns["_NonFormattingQueueHandler"](queue).enqueue(logging.LogRecord(
                        "test", logging.INFO, "inert", 1, "late", (), None))
                    self.assertEqual(trace, expected)
                if fault != "none":
                    self.assertIs(ns["_queue_listener"], listener)
                    self.assertEqual(ns["_queued_file_handlers"], [handle])


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    unittest.main(verbosity=2)
