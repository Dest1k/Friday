"""Exact Source424 R2 terminal paths with temporary files and inert actors."""
from __future__ import annotations

import ast
import asyncio
import contextlib
import copy
import hashlib
import json
import logging
from logging.handlers import QueueHandler, QueueListener
import os
from pathlib import Path
import queue
import stat
import sys
import tempfile
import threading
import time
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).parent / "overlay"


def module(name, filename=None, **bindings):
    obj = ModuleType(name)
    vars(obj).update(bindings)
    if filename:
        sys.modules[name] = obj
        target = SOURCE / filename
        exec(compile(target.read_bytes(), str(target), "exec"), vars(obj))
    return obj


def exact(filename, names, *, nested=False, **bindings):
    target = SOURCE / filename
    parsed = ast.parse(target.read_bytes())
    selection = [node for node in (ast.walk(parsed) if nested else parsed.body)
                 if getattr(node, "name", "") in names]
    assert len(selection) == len(names)
    future = ast.ImportFrom("__future__", [ast.alias("annotations")], 0)
    unit = ast.fix_missing_locations(ast.Module([future, *selection], []))
    env = {**globals(), **bindings}
    exec(compile(unit, str(target), "exec"), env)
    return env


class FilesystemControls(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.dict(sys.modules, {
            "hermes_yaml": module("hermes_yaml"),
            "hermes_constants": module(
                "hermes_constants", mkdir_under_hermes_home=lambda p: p.mkdir(parents=True, exist_ok=True)
            ),
            "gateway.restart": module("gateway.restart", GATEWAY_SERVICE_RESTART_EXIT_CODE=75),
            "gateway.shutdown_watchdog": module(
                "gateway.shutdown_watchdog", get_loop_heartbeat_path=lambda home: home / "absent-heartbeat"
            ),
        }))
        self.utils = module("utils", "utils.py")
        self.ledger = module("gateway.lifecycle_ledger", "gateway/lifecycle_ledger.py")
        self.path = self.ledger.get_lifecycle_sentinel_path(self.home)
        self.marker = self.home / ".clean_shutdown"
        self.path.parent.mkdir()
        self.ledger._pid_is_sentinel_owner = lambda *_: False
        self.latch_type = exact(
            "gateway/shutdown_watchdog.py", {"ShutdownWatchdogLatch"}
        )["ShutdownWatchdogLatch"]
        self.windows = exact(
            "hermes_cli/gateway_windows.py", {"_attested_pid_exited_cleanly"}, _CREATE_TIME_TOLERANCE_S=0.1
        )["_attested_pid_exited_cleanly"]
        self.running()

    def running(self, *, pid=None):
        self.path.write_text(json.dumps({
            "phase": "running", "pid": os.getpid() if pid is None else pid,
            "start_time": 10, "create_time": 9,
        }))

    def label(self):
        return self.ledger.read_prior_exit_label(self.home, require_confirmed=True)

    def prepare(self, code=0, reason="graceful_shutdown"):
        return self.ledger.prepare_terminal_exit(code, reason=reason, home=self.home)

    def commit(self, prepared, latch=None):
        latch = latch or self.latch_type()
        return self.ledger.commit_terminal_exit(
            prepared, claim_terminal=lambda: latch.claim_terminal(time.monotonic() + 1)
        )

    def test_only_final_phase_after_exact_durable_prepare_and_release_can_consume(self):
        phases = []
        real_sync = os.fsync

        def observe(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                phases.append((self.label(), self.marker.exists()))
            return real_sync(fd)

        with patch.object(os, "fsync", side_effect=observe):
            prepared = self.prepare()
        self.assertEqual(phases, [("unclean", False), ("unclean", True)])
        self.assertEqual(self.label(), "unclean")
        self.assertFalse(self.windows(os.getpid(), 9, self.home))
        self.assertIsNotNone(self.ledger.detect_unclean_exit(self.home))
        with prepared:
            self.assertTrue(self.commit(prepared))
        self.assertEqual(self.label(), "clean")
        self.assertTrue(self.windows(os.getpid(), 9, self.home))
        self.assertIsNone(self.ledger.detect_unclean_exit(self.home))
        self.assertTrue(prepared.stream.closed)
        receipt = self.marker.read_bytes()
        self.marker.write_text(json.dumps({"version": 1, "prepared_sha256": "0" * 64}))
        self.assertEqual(self.label(), "unclean")
        self.assertFalse(self.windows(os.getpid(), 9, self.home))
        self.marker.write_bytes(receipt)
        self.assertEqual(self.label(), "clean")

    def test_ledger_replace_then_directory_failure_leaves_only_provisional_state(self):
        def fail(_path, *, strict):
            self.assertTrue(strict)
            self.assertEqual(json.loads(self.path.read_bytes())["phase"], "terminal_pending")
            raise OSError("inert directory fsync failure")

        with patch.object(self.utils, "fsync_directory", side_effect=fail):
            self.assertIsNone(self.prepare())
        self.assertEqual(self.label(), "unclean")
        self.assertFalse(self.marker.exists())

    def test_marker_replace_then_directory_failure_cannot_grant_startup_credit(self):
        actual = self.utils.fsync_directory

        def fail(path, *, strict):
            if path == self.home:
                self.assertTrue(self.marker.exists())
                raise OSError("inert receipt directory sync failure")
            return actual(path, strict=strict)

        with patch.object(self.utils, "fsync_directory", side_effect=fail):
            self.assertIsNone(self.prepare())
        self.assertTrue(self.marker.exists())
        self.assertEqual(self.label(), "unclean")
        self.assertFalse(self.windows(os.getpid(), 9, self.home))

    def test_watchdog_win_after_durable_prepare_keeps_active_turn_recovery(self):
        with self.prepare() as prepared:
            latch = self.latch_type()
            self.assertTrue(latch.claim_forced())
            self.assertFalse(self.commit(prepared, latch))
            self.assertEqual(self.label(), "unclean")
        self.assertFalse(self.windows(os.getpid(), 9, self.home))
        self.assertEqual(self.ledger.detect_unclean_exit(self.home)["prior_pid"], os.getpid())

    def test_legacy_and_r1_visible_success_never_grant_clean(self):
        self.marker.touch()
        for typed in ({}, {"exit_outcome": "clean"}):
            self.path.write_text(json.dumps({
                "phase": "exited", "pid": os.getpid(), "exit_code": 0, "create_time": 9,
                "exit_reason": "graceful_shutdown", **typed,
            }))
            self.assertEqual(self.label(), "unclean")
            self.assertFalse(self.windows(os.getpid(), 9, self.home))
        self.assertTrue(self.windows(os.getpid() + 1, 9, self.home))
        self.path.write_text('{"phase":"corrupt')
        self.assertFalse(self.windows(os.getpid(), 9, self.home))

    def test_torn_phase_denies_clean_and_read_sync_fault_denies_retirement(self):
        for width in range(self.ledger._PHASE_FIELD_WIDTH):
            with self.subTest(width=width):
                self.running()
                with self.prepare() as prepared:
                    real = prepared.stream
                    prepared.stream = SimpleNamespace(
                        seek=real.seek, read=real.read, close=real.close,
                        write=lambda data: real.write(data[:width]),
                    )
                    self.assertFalse(self.commit(prepared))
                self.assertIn(self.label(), ("unclean", "unknown"))
                self.assertFalse(self.windows(os.getpid(), 9, self.home))
        self.running()
        with self.prepare() as prepared:
            # Publication itself has no sync that could fail after reporting
            # success bytes. The exact reader can decline to consume them.
            with patch.object(os, "fsync", side_effect=OSError("inert read sync fault")):
                self.assertTrue(self.commit(prepared))
                self.assertEqual(self.label(), "unclean")
                self.assertFalse(self.windows(os.getpid(), 9, self.home))
        self.assertEqual(self.label(), "clean")

    def test_stale_predecessor_cannot_change_successor_by_path(self):
        with self.prepare() as prepared:
            successor = self.home / "successor.json"
            successor.write_text(json.dumps({"phase": "running", "pid": os.getpid() + 1}))
            successor.replace(self.path)
            self.assertTrue(self.commit(prepared))
        self.assertEqual(json.loads(self.path.read_bytes()), {"phase": "running", "pid": os.getpid() + 1})
        self.assertEqual(self.label(), "unclean")

    def test_exact_startup_only_discards_active_turns_after_confirmed_commit(self):
        events = []

        async def discard():
            return events.append("discard") or 2

        async def recover():
            self.assertFalse(self.marker.exists())
            return events.append("recover") or (1, 0)

        runner = SimpleNamespace(
            _start_register_plugins_relay_hooks=lambda: None,
            _subscribe_plugin_rewire=lambda _: None,
            hooks=SimpleNamespace(discover_and_load=lambda: None),
            async_session_store=SimpleNamespace(discard_active_turn_markers=discard),
            _recover_secondary_process_checkpoints=lambda _: 0,
            _recover_unclean_sessions=recover, _startup_should_abort=lambda: False,
            _suspend_stuck_loop_sessions=lambda: 0,
        )
        entry = exact(
            "gateway/run.py", {"_lifecycle_record_startup"}, nested=True, runner=runner, _hermes_home=self.home
        )["_lifecycle_record_startup"]
        startup = exact(
            "gateway/run_startup.py", {"_start_recover_previous_run", "_consume_clean_shutdown_marker"},
            nested=True, _log_suppressed=lambda *args, **kwargs: contextlib.nullcontext(),
            logger=logging.getLogger("inert-startup"),
        )
        runner._consume_clean_shutdown_marker = lambda path: startup["_consume_clean_shutdown_marker"](runner, path)
        fake_modules = {
            "gateway.run": module("gateway.run", _hermes_home=self.home),
            "hermes_cli.plugins": module("hermes_cli.plugins", get_plugin_manager=lambda: None),
            "hermes_cli.process_identity": module("hermes_cli.process_identity", _process_create_time=lambda _: 9),
            "tools.process_registry": module(
                "tools.process_registry", process_registry=SimpleNamespace(recover_from_checkpoint=lambda: 0),
            ),
        }
        with patch.dict(sys.modules, fake_modules):
            self.ledger._process_hermes_home = lambda: self.home
            self.ledger._report_unclean_exit = lambda *_: None
            for commit in (False, True):
                self.running()
                with self.prepare() as prepared:
                    if commit:
                        self.assertTrue(self.commit(prepared))
                entry()
                self.assertEqual(json.loads(self.path.read_bytes())["phase"], "running")
                asyncio.run(startup["_start_recover_previous_run"](runner))
                self.assertFalse(self.marker.exists())
        self.assertEqual(events, ["recover", "discard"])

    def test_failure_restart_and_owner_controls_from_r1(self):
        self.path.unlink()
        self.assertIsNone(self.prepare())
        self.running(pid=os.getpid() + 1)
        self.assertIsNone(self.prepare())
        self.running()
        self.assertFalse(self.ledger.mark_exited(0, home=self.home))
        for code, reason in (
            (1, "graceful_shutdown"), (1, "shutdown_watchdog"), (75, "loop_liveness_watchdog"),
            (78, "fatal_config"), (0, "teardown_timeout"), (None, "graceful_shutdown"),
        ):
            self.running()
            self.assertTrue(self.ledger.mark_exited(code, reason, self.home))
            self.assertIsNone(self.prepare())
            self.assertEqual(self.label(), "unclean")
            self.assertEqual(self.ledger.detect_unclean_exit(self.home)["prior_exit_reason"], reason)
        self.running()
        with self.prepare(75, "service_restart") as prepared:
            self.assertTrue(self.commit(prepared))
        record, label = self.ledger.read_terminal_lifecycle(self.home)
        self.assertEqual((record["phase"], record["exit_code"], label), ("restarting", 75, "unknown"))
        self.assertIsNone(self.ledger.detect_unclean_exit(self.home))
        self.assertFalse(self.marker.exists())


class WriterControls(unittest.IsolatedAsyncioTestCase):
    async def test_blocked_old_write_is_kept_until_terminal_generation_joins(self):
        code = exact(
            "gateway/status.py", {"_RuntimeStatusWriter", "_get_runtime_status_writer",
                                  "close_runtime_status_async", "open_runtime_status_for_startup"},
            _merge_over_on_disk=lambda path, value: value, _runtime_status_writer=None,
            _runtime_status_state_lock=threading.RLock(), logger=logging.getLogger("status-inert")
        )
        self.assertTrue(await code["close_runtime_status_async"](.2, final_generation=0))
        self.assertTrue(code["open_runtime_status_for_startup"]())
        started = threading.Event()
        release = threading.Event()
        outcomes = []

        def write(_, payload):
            if payload["generation"] == 1:
                started.set()
                if not release.wait(2):
                    raise AssertionError("inert writer did not receive release")
            outcomes.append(payload["generation"])

        writer = code["_RuntimeStatusWriter"](write)
        code["_runtime_status_writer"] = writer
        writer.submit(Path("inert"), {"generation": 1})
        try:
            self.assertTrue(await asyncio.to_thread(started.wait, 1))
            old_thread = writer._thread
            writer.submit(Path("inert"), {"generation": 2})
            generation = writer.submit(Path("inert"), {"generation": 3})
            self.assertIs(writer._thread, old_thread)
            self.assertFalse(await code["close_runtime_status_async"](.02, final_generation=generation))
            self.assertFalse(code["open_runtime_status_for_startup"]())
            self.assertEqual(outcomes, [])
        finally:
            release.set()
        self.assertTrue(await code["close_runtime_status_async"](.5, final_generation=generation))
        self.assertEqual(outcomes, [1, 3])
        self.assertTrue(code["open_runtime_status_for_startup"]())


class LoggingControls(unittest.TestCase):
    def test_creation_sealed_and_forced_stop_cannot_steal_listener(self):
        opening = []
        entering, unblock, stopped = threading.Event(), threading.Event(), threading.Event()
        records, stops = [], []
        root = logging.getLogger("root-inert")
        root.handlers.clear()

        class CountingListener(QueueListener):
            def stop(self):
                stops.append(self)
                stopped.set()
                super().stop()

        class Handler(logging.Handler):
            def emit(self, record):
                entering.set()
                if not unblock.wait(2):
                    raise AssertionError("inert log writer did not receive release")
                records.append(record.msg)

        def open_handler(path, **_):
            opening.append(path)
            handler = Handler()
            handler._hermes_routed_log_path = path.resolve()
            return handler

        names = {
            "_NonFormattingQueueHandler", "_stop_queue_listener", "_start_queue_listener_locked",
            "_register_queued_handler", "drain_log_queue", "close_log_queue_for_shutdown",
            "reopen_log_queue_after_shutdown", "enable_profile_log_routing",
            "_add_rotating_handler", "_reset_queued_handlers",
        }
        code = exact(
            "hermes_logging.py", names, _new_file_handler=open_handler, RotatingFileHandler=type("Unseen", (), {}),
            _ProfileRoutingFileHandler=type("Router", (), {}), QueueListener=CountingListener,
            _queued_file_handlers=[], _queue_atexit_registered=True,
            _queue_state_lock=threading.RLock(), _queue_admission_lock=threading.Lock(),
            _queue_shutdown_started=False, _queue_listener=None, _log_queue=None,
            _quietly=lambda f: f(),
        )
        self.addCleanup(root.handlers.clear)
        with patch.object(logging, "getLogger", return_value=root):
            self.addCleanup(code["_reset_queued_handlers"])
            done = []

            def add(name="same.log"):
                code["_add_rotating_handler"](
                    Path(name), level=10, max_bytes=1024, backup_count=1, formatter=logging.Formatter()
                )

            first, second = threading.Thread(target=add), threading.Thread(target=add)
            first.start()
            second.start()
            first.join(1)
            second.join(1)
            self.assertEqual(opening, [Path("same.log")])
            site_handler = root.handlers[0]
            site_handler.handle(logging.LogRecord("inert", 20, __file__, 1, "prior", (), None))
            self.assertTrue(entering.wait(1))
            owner = threading.Thread(target=lambda: done.append(code["close_log_queue_for_shutdown"](time.monotonic() + 2)))
            owner.start()
            try:
                self.assertTrue(stopped.wait(1))
                code["drain_log_queue"](.1)
                self.assertEqual(len(stops), 1)
                site_handler.enqueue(logging.LogRecord("inert", 20, __file__, 1, "late", (), None))
                late = threading.Thread(target=lambda: add("late.log"))
                late.start()
            finally:
                unblock.set()
                owner.join(1)
            late.join(1)
            self.assertEqual((records, done, opening), (["prior"], [True], [Path("same.log")]))
            self.assertFalse(code["enable_profile_log_routing"]([Path("one"), Path("two")]))
            self.assertTrue(code["reopen_log_queue_after_shutdown"]())
            add("successor.log")
            site_handler.enqueue(logging.LogRecord("inert", 20, __file__, 1, "stale", (), None))
            self.assertTrue(code["close_log_queue_for_shutdown"](time.monotonic() + 1))
            self.assertEqual(records, ["prior"])
            self.assertEqual(len(stops), 2)


class WatchdogControls(unittest.TestCase):
    def test_actual_forced_callback_has_no_listener_stop_and_never_takes_clean_claim(self):
        traces = []
        finished = threading.Event()

        def hard_exit(code):
            traces.append(("hard_exit", code))
            finished.set()

        env = exact(
            "gateway/shutdown_watchdog.py", {"ShutdownWatchdogLatch", "arm_shutdown_watchdog"},
            _coerce_float=lambda value, fallback: value,
            _write_watchdog_dump=lambda *args, **kwargs: traces.append("dump"),
            _mark_exited_quietly=lambda *args: traces.append(args),
            _hard_exit=hard_exit, DEFAULT_SHUTDOWN_WATCHDOG_GRACE_S=1,
            logger=logging.getLogger("inert-watchdog"),
        )
        log_module = module("hermes_logging", drain_log_queue=lambda **_: traces.append("forced log stop"))
        with patch.dict(sys.modules, {"hermes_logging": log_module}):
            arm, latch_type = env["arm_shutdown_watchdog"], env["ShutdownWatchdogLatch"]
            selected = latch_type()
            arm(.01, done_event=selected, dump_path=Path("inert"))
            self.assertTrue(finished.wait(1))
            self.assertFalse(selected.claim_terminal(time.monotonic() + 1))
            self.assertEqual(traces, ["dump", (1, "shutdown_watchdog"), ("hard_exit", 1)])
            complete = latch_type()
            self.assertTrue(complete.claim_terminal(time.monotonic() + 1))
            self.assertFalse(complete.claim_forced())


if __name__ == "__main__":
    unittest.main(verbosity=2)
