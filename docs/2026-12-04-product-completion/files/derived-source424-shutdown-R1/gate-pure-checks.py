from __future__ import annotations

import ast
import asyncio
import contextlib
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import tempfile
import threading
import time
from types import ModuleType, SimpleNamespace
import sys
from unittest.mock import patch


ROOT = Path(__file__).parent / "overlay" / "gateway"
SUCCESS = []


def passed(label):
    SUCCESS.append(label)
    print("PASS", label)


def load(filename, names, **extra):
    path = ROOT / filename
    source = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    selection = [node for node in ast.walk(source) if getattr(node, "name", None) in names]
    assert len(selection) == len(names)
    future = ast.ImportFrom("__future__", [ast.alias("annotations")], 0)
    module = ast.fix_missing_locations(ast.Module([future, *selection], []))
    namespace = dict(globals(), logger=logging.getLogger("inert-gate"), **extra)
    exec(compile(module, str(path), "exec"), namespace)
    return namespace


def mock_module(name, **bindings):
    module = ModuleType(name)
    vars(module).update(bindings)
    return module


def marker_checks(home):
    path = home / ".gateway-planned-stop.json"
    code = load(
        "status.py", {
            "_legacy_planned_stop_marker_targets_self", "consume_planned_stop_marker_for_self",
            "planned_stop_marker_targets_self",
        },
        _get_planned_stop_marker_path=lambda: path,
        _get_process_start_time=lambda _: 25,
        _PLANNED_STOP_MARKER_TTL_S=60,
        _unlink_quietly=lambda p: p.unlink(missing_ok=True),
    )
    probe, consume = (code[name] for name in (
        "planned_stop_marker_targets_self", "consume_planned_stop_marker_for_self",
    ))
    good = {
        "target_pid": os.getpid(), "target_start_time": 25, "stopper_pid": 100,
        "written_at": datetime.now(timezone.utc).isoformat(),
    }
    assert not probe() and not consume()
    passed("missing marker does not authorize legacy watcher or consume")
    for extra in (
        {"request": "accepted"}, {"job": "123"}, {"invocation": "a" * 32},
        {"target_hermes_home": "/foreign"}, {"boot_id": "foreign"}, {"late": True},
        {"confirmed": True, "coalesced": True},
    ):
        raw = json.dumps({**good, **extra})
        path.write_text(raw)
        assert not probe() and not consume() and path.read_text() == raw
    passed("foreign and request/job/invocation/late/coalesced fields cannot masquerade as legacy")
    raw = json.dumps(good)[:-1] + ', "target_pid": 100}'
    path.write_text(raw)
    assert not probe() and not consume() and path.read_text() == raw
    passed("duplicate JSON fields cannot coalesce into an accepted marker")
    for bad in (
        {**good, "target_pid": os.getpid() + 1}, {**good, "target_start_time": 24},
        {**good, "target_start_time": None},
        {**good, "written_at": (datetime.now(timezone.utc) + timedelta(seconds=30)).isoformat()},
    ):
        path.write_text(json.dumps(bad))
        assert not probe() and not consume()
    passed("foreign PID, reused birth, missing birth and future marker rejected")
    stale = {**good, "written_at": (datetime.now(timezone.utc) - timedelta(seconds=61)).isoformat()}
    path.write_text(json.dumps(stale))
    assert not probe() and not path.exists()
    passed("stale genuine legacy marker removed without triggering")
    path.write_text(json.dumps(good))
    assert probe() and path.exists() and consume() and not consume()
    code["_get_process_start_time"] = lambda _: None
    path.write_text(json.dumps({**good, "target_start_time": None}))
    assert probe() and consume()
    passed("one-shot legacy marker and symmetric Windows missing-birth fallback")


def writer_checks(home):
    code = load(
        "status.py", {
            "_RuntimeStatusWriter", "_get_runtime_status_writer", "close_runtime_status_async",
            "open_runtime_status_for_startup",
        },
        _runtime_status_writer=None,
        _runtime_status_state_lock=threading.RLock(),
        _merge_over_on_disk=lambda path, value: value,
    )
    writer_type = code["_RuntimeStatusWriter"]
    close = code["close_runtime_status_async"]
    open_ = code["open_runtime_status_for_startup"]

    async def exercise():
        observed = []
        writer = writer_type(lambda path, record: observed.append(record))
        code["_runtime_status_writer"] = writer
        gen = writer.submit(home / "status", {"state": "terminal"})
        assert await close(.5, final_generation=gen)
        assert observed == [{"state": "terminal"}] and not writer._thread.is_alive()
        try:
            writer.submit(home / "status", {"state": "late"})
        except RuntimeError:
            pass
        else:
            raise AssertionError("closed writer admitted late work")
        assert open_()
        passed("terminal generation persists, writer joins, late submission denied, later lifecycle reopens")

        def fail(path, record):
            raise OSError("inert write fault")

        writer = writer_type(fail)
        code["_runtime_status_writer"] = writer
        gen = writer.submit(home / "status", {"state": "terminal"})
        assert not await close(.5, final_generation=gen)
        assert not writer._thread.is_alive()
        passed("terminal write failure remains false through writer close")

        writer = writer_type(lambda path, record: None)
        code["_runtime_status_writer"] = writer
        terminal_gen = writer.submit(home / "status", {"state": "terminal"})
        writer.submit(home / "status", {"state": "late"})
        assert not await close(.5, final_generation=terminal_gen)
        passed("conflicting later status generation cannot confirm terminal status")

        release = threading.Event()
        writer = writer_type(lambda path, record: release.wait())
        code["_runtime_status_writer"] = writer
        gen = writer.submit(home / "status", {"state": "terminal"})
        try:
            assert not await close(.02, final_generation=gen)
            assert writer._thread.is_alive() and not open_()
        finally:
            release.set()
        assert await close(.5, final_generation=gen)
        passed("unfinished physical status writer retained across timeout and blocks reopen")

    asyncio.run(exercise())


def ownership_checks(home):
    path = home / "gateway.pid"
    code = load(
        "status.py", {
            "remove_pid_file_for_shutdown", "release_gateway_runtime_lock_for_shutdown",
            "owns_gateway_runtime_lock",
        },
        _get_pid_path=lambda: path,
        _get_process_start_time=lambda pid: 41,
        recorded_gateway_home_conflicts=lambda record: record.get("hermes_home") == "/foreign",
        _UNSET=object(),
        _release_file_lock=lambda handle, strict: handle.unlock(strict),
        _clear_running_pid_cache=lambda: None,
        _gateway_lock_handle=None,
    )
    remove = code["remove_pid_file_for_shutdown"]
    release = code["release_gateway_runtime_lock_for_shutdown"]
    assert not remove() and not release()
    actions = []
    handle = SimpleNamespace(
        unlock=lambda strict: actions.append(("unlock", strict)),
        close=lambda: actions.append(("close", True)),
    )
    code["_gateway_lock_handle"] = handle
    path.write_text(json.dumps({"pid": os.getpid() + 1, "start_time": 41}))
    assert not remove() and path.exists()
    path.write_text(json.dumps({"pid": os.getpid(), "start_time": 40}))
    assert not remove() and path.exists()
    path.write_text(json.dumps({"pid": os.getpid(), "start_time": 41, "hermes_home": "/foreign"}))
    assert not remove() and path.exists()
    path.write_text(json.dumps({"pid": os.getpid(), "start_time": 41}))
    assert remove() and not path.exists() and release()
    assert actions == [("unlock", True), ("close", True)]
    passed("ownership release confirms same PID and incarnation and completes unlock and close")

    def fail(_strict):
        raise OSError("inert unlock fault")

    code["_gateway_lock_handle"] = SimpleNamespace(unlock=fail, close=handle.close)
    assert not release() and code["owns_gateway_runtime_lock"]()
    assert len(actions) == 2
    passed("unconfirmed lock release preserves handle and stops before close")


def ledger_checks(home):
    path = home / "state" / "gateway.lifecycle.json"
    heartbeat = home / "fake-heartbeat"
    code = load(
        "lifecycle_ledger.py", {
            "_read_json", "_write_sentinel", "detect_unclean_exit", "_exit_label", "read_prior_exit_label",
            "mark_exited",
        },
        get_lifecycle_sentinel_path=lambda _: path,
        _now_iso=lambda: "2026-12-04T00:00:00+00:00",
        _pid_is_sentinel_owner=lambda *args: False,
        _suspected_oom=lambda mem: False,
    )
    mark, label = code["mark_exited"], code["read_prior_exit_label"]
    writes = []

    def store(p, payload, **ignored):
        p.write_text(json.dumps(payload))
        writes.append(payload)

    def running(pid=None):
        store(path, {
            "phase": "running", "pid": os.getpid() if pid is None else pid,
            "start_time": 10, "create_time": 9,
        })

    syncs = []
    utils = mock_module("utils", atomic_json_write=store, fsync_directory=lambda p, *, strict: syncs.append((p, strict)))
    fake_modules = {
        "gateway.restart": mock_module("gateway.restart", GATEWAY_SERVICE_RESTART_EXIT_CODE=75),
        "gateway.shutdown_watchdog": mock_module("gateway.shutdown_watchdog", get_loop_heartbeat_path=lambda _: heartbeat),
        "hermes_constants": mock_module("hermes_constants", mkdir_under_hermes_home=lambda p: p.mkdir(exist_ok=True)),
        "utils": utils,
    }
    path.parent.mkdir()
    with patch.dict(sys.modules, fake_modules):
        assert not mark(0, home=home)
        running(os.getpid() + 1)
        assert not mark(0, home=home) and label(home) == "unclean"
        running()
        assert mark(0, home=home) and label(home, require_confirmed=True) == "clean"
        assert writes[-1]["phase"] == "exited" and writes[-1]["create_time"] == 9
        assert syncs[-1] == (path.parent, True)
        passed("clean ledger requires owning sentinel and confirmed terminal persistence")
        for code_, reason in (
            (1, "graceful_shutdown"), (1, "shutdown_watchdog"), (75, "loop_liveness_watchdog"),
            (78, "fatal_config"), (0, "teardown_timeout"), (None, "graceful_shutdown"),
        ):
            running()
            assert mark(code_, reason, home)
            assert not mark(0, home=home)
            assert writes[-1]["phase"] == "failed" and label(home) == "unclean"
            assert code["detect_unclean_exit"](home)["prior_exit_reason"] == reason
        passed("exit1, watchdog, fatal config, timeout and missing exit code stay non-clean")
        running()
        assert mark(75, "service_restart", home)
        assert writes[-1]["phase"] == "restarting" and label(home, require_confirmed=True) == "unknown"
        assert code["detect_unclean_exit"](home) is None
        passed("ordinary service restart retains explicit separate terminal outcome")
        store(path, {"phase": "exited", "pid": os.getpid(), "exit_code": 0, "exit_reason": "graceful_shutdown"})
        assert label(home) == "clean" and label(home, require_confirmed=True) == "unknown"
        store(path, {"phase": "exited", "pid": os.getpid(), "exit_code": 1, "exit_reason": "graceful_shutdown"})
        assert label(home) == "unclean"
        passed("historical exit labels do not vouch for a current clean-start receipt")

        def fsync_fault(*args, **kwargs):
            raise OSError("inert fsync fault")

        utils.fsync_directory = fsync_fault
        running()
        assert not mark(0, home=home)
        assert label(home, require_confirmed=True) == "unclean"
        assert writes[-1]["exit_reason"] == "lifecycle_publish_failed"
        passed("terminal ledger reports directory sync failure and withdraws visible clean outcome")


def startup_checks(home):
    code = load(
        "run_startup.py", {"_start_recover_previous_run"},
        _log_suppressed=lambda *args, **kwargs: contextlib.nullcontext(),
    )
    marker = home / ".clean_shutdown"
    fake_modules = {
        "gateway.run": mock_module("gateway.run", _hermes_home=home),
        "hermes_cli.plugins": mock_module("hermes_cli.plugins", get_plugin_manager=lambda: None),
        "tools.process_registry": mock_module(
            "tools.process_registry", process_registry=SimpleNamespace(recover_from_checkpoint=lambda: 0),
        ),
    }
    events = []

    async def clean(path):
        events.append("discard")
        path.unlink()
        return 2

    async def recover():
        assert not marker.exists()
        events.append("recover")
        return 1, 0

    runner = SimpleNamespace(
        _start_register_plugins_relay_hooks=lambda: None, _subscribe_plugin_rewire=lambda _: None,
        hooks=SimpleNamespace(discover_and_load=lambda: None), _recover_secondary_process_checkpoints=lambda _: 0,
        _consume_clean_shutdown_marker=clean, _recover_unclean_sessions=recover, _startup_should_abort=lambda: False,
        _suspend_stuck_loop_sessions=lambda: 0,
    )
    with patch.dict(sys.modules, fake_modules):
        for label in (None, "unknown", "unclean", "clean"):
            runner._previous_gateway_exit = label
            marker.touch()
            asyncio.run(code["_start_recover_previous_run"](runner))
            assert not marker.exists()
        assert events == ["recover", "recover", "recover", "discard"]
    passed("startup preserves pending recovery unless prior confirmed clean and marker both exist")


def main():
    for name in ("status.py", "lifecycle_ledger.py", "run_startup.py"):
        source = (ROOT / name).read_bytes()
        ast.parse(source)
        print(hashlib.sha256(source).hexdigest(), name)
    for check in (marker_checks, writer_checks, ownership_checks, ledger_checks, startup_checks):
        with tempfile.TemporaryDirectory() as path:
            check(Path(path))
    print(f"{len(SUCCESS)} inert checks passed")


if __name__ == "__main__":
    main()
