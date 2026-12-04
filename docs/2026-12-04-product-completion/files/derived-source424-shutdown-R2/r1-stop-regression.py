import ast
import asyncio
import dataclasses
import logging
import os
import sys
import tempfile
import threading
import time
from contextlib import contextmanager, suppress
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

base = Path(__file__).parent / 'overlay' / 'gateway'

def extract(path, names, env, cls=None):
    tree = ast.parse((base / path).read_bytes())
    body = tree.body if cls is None else next(node.body for node in tree.body if isinstance(node, ast.ClassDef) and node.name == cls)
    selected = [node for node in body if getattr(node, 'name', None) in names]
    assert len(selected) == len(names), (names, [n.name for n in selected])
    future = next(n for n in tree.body if isinstance(n, ast.ImportFrom) and n.module == '__future__')
    exec(compile(ast.Module(body=[future, *selected], type_ignores=[]), path, 'exec'), env)
    return env


def as_modules(**names):
    return patch.dict(sys.modules, {name.replace('__','.') : ModuleType(name) for name in names})


def set_module(name, **attrs):
    for key, value in attrs.items():
        setattr(sys.modules[name], key, value)


@contextmanager
def log_suppressed(*args, **kwargs):
    with suppress(Exception):
        yield


def terminal_case(*, event=None, status_ok=True, logs_ok=True, pid_ok=True, lock_ok=True,
                  ledger_ok=True, commit_ok=True):
    calls = []
    with as_modules(gateway__lifecycle_ledger=1, gateway__run=1, gateway__status=1, utils=1):
        def step(name, value=None):
            calls.append(name)
            return value
        async def close_status(**kwargs):
            assert kwargs["final_generation"] == 9
            return step("status close", status_ok)
        async def close_logs(runner, deadline):
            assert deadline == 99
            return step("logs close", logs_ok)
        @contextmanager
        def prepared():
            yield
        def prepare(code, *, reason):
            return step(("prepare", code, reason), prepared() if ledger_ok else None)
        def commit(prepared, *, claim_terminal):
            return step("commit", claim_terminal() and commit_ok)
        set_module("gateway.lifecycle_ledger", prepare_terminal_exit=prepare, commit_terminal_exit=commit)
        set_module("gateway.run", _close_gateway_logs=close_logs, _planned_restart_notification_path=lambda: "inert")
        set_module("gateway.status", close_runtime_status_async=close_status,
                   owns_gateway_runtime_lock=lambda: True, publish_runtime_status=lambda **kw: step("publish", 9),
                   remove_pid_file_for_shutdown=lambda: step("PID release", pid_ok),
                   release_gateway_runtime_lock_for_shutdown=lambda: step("lock release", lock_ok))
        set_module("utils", atomic_json_write=lambda *_a, **_k: step("restart marker"))
        env = extract("run_shutdown.py", {"_stop_persist_exit_state"}, dict(
            os=os, time=time, logger=logging.getLogger("inert-stop-test"),
            GATEWAY_SERVICE_RESTART_EXIT_CODE=75, _log_suppressed=log_suppressed),
            "GatewayShutdownMixin")
        ctx = SimpleNamespace(unconfirmed="writer" if event == "unknown" else None,
                            failure="flush" if event == "flush" else None,
                            active_agents={}, timed_out=event == "forced", elapsed=lambda: 0.1, deadline=99,
                            remaining=lambda: 0 if event == "expired" or (
                                event == "late PID" and "PID release" in calls) else 9,
                            exit_confirmed=None)
        runner = SimpleNamespace(_restart_requested=event == "service", _restart_via_service=event == "service",
                               _restart_detached=False, _restart_command_source="prior",
                               _signal_initiated_shutdown=event == "signal",
                               _shutdown_managed_ingress_held=event == "managed",
                               _exit_code=None, _exit_reason=None, _exit_with_failure=False,
                               _shutdown_watchdog_done=SimpleNamespace(claim_terminal=lambda deadline: True))
        asyncio.run(env["_stop_persist_exit_state"](runner, ctx))
        return calls, getattr(runner, "_shutdown_terminal_committed", False), runner._exit_code

assert terminal_case() == (["publish", "status close", "logs close", ("prepare", 0, "graceful_shutdown"),
                            "PID release", "lock release", "commit"], True, None)
assert terminal_case(status_ok=False) == (["publish", "status close"], False, None)
assert terminal_case(logs_ok=False) == (["publish", "status close", "logs close"], False, None)
assert terminal_case(ledger_ok=False)[0][-1] == ("prepare", 0, "graceful_shutdown")
assert terminal_case(ledger_ok=False)[1] is False
assert terminal_case(pid_ok=False)[0][-1] == "PID release"
assert terminal_case(lock_ok=False)[0][-2:] == ["PID release", "lock release"]
assert not terminal_case(pid_ok=False)[1] and not terminal_case(lock_ok=False)[1]
assert terminal_case(commit_ok=False)[0][-1] == "commit" and not terminal_case(commit_ok=False)[1]
assert terminal_case(event="unknown") == ([], False, None)
assert terminal_case(event="expired") == (["publish", "status close", "logs close"], False, None)
assert terminal_case(event="late PID")[0][-1] == "PID release"
assert terminal_case(event="late PID")[1] is False
for scenario, reason in [("signal", "unplanned_shutdown"), ("managed", "managed_ingress_held"),
                         ("flush", "shutdown_failed"), ("forced", "shutdown_failed"), ("service", "service_restart")]:
    calls, committed, exit_code = terminal_case(event=scenario)
    assert (committed, exit_code) == (True, 75 if scenario == "service" else 1)
    assert calls[-4] == ("prepare", exit_code, reason)
print("PASS terminal ordering, typed exits and refusal without compensating publication", flush=True)


def stop_case(fail_producers=False, fail_adapters=False, fail_mcp=False):
    calls=[]
    def phase(name):
        async def method(_runner,*args):
            calls.append(name)
            if name=='terminal':
                args[-1].exit_confirmed=True
            if name=='adapters' and fail_adapters:
                args[-1].unconfirmed='adapter'
        return method
    async def producers(runner, deadline):
        assert deadline==runner._shutdown_stop_context.deadline
        calls.append('producers')
        return not fail_producers
    async def mcp(runner, deadline):
        assert deadline==runner._shutdown_stop_context.deadline
        calls.append('MCP')
        return not fail_mcp
    with as_modules(gateway__run=1, gateway__shutdown_watchdog=1):
        set_module("gateway.shutdown_watchdog", ShutdownWatchdogLatch=threading.Event)
        fake_runner=SimpleNamespace(
            _stop_begin_teardown=phase('begin'),_stop_drain_active_work=phase('drain'),
            _stop_interrupt_remaining_work=phase('interrupt'),_stop_finalize_agents_and_adapters=phase('adapters'),
            _stop_release_runtime_state=phase('release state'),_stop_quiesce_and_close_session_dbs=phase('DB'),
            _stop_persist_exit_state=phase('terminal'), _stop_spool_pending=phase('spool'),
        )
        set_module('gateway.run',GatewayRunner=fake_runner, _stop_gateway_producers=producers,_stop_gateway_mcp=mcp)
        pending=threading.Event()
        common=dict(asyncio=asyncio, dataclasses=dataclasses,time=time,threading=threading,os=SimpleNamespace(environ={'PYTEST_CURRENT_TEST':1}),
                    _effective_watchdog_leash=lambda r:30,effective_stop_drain_timeout=lambda r:5,
                    _d13_shutdown_writers=set(),_d13_shutdown_verdict_pending=threading.Event(),
                    _executor_shutdown_verdict_pending=pending,_protected_odt_shutdown_verdict_pending=threading.Event())
        env=extract('run_shutdown.py',{'_StopContext','_stop_impl'},common,'GatewayShutdownMixin')
        env['GatewayShutdownMixin']=SimpleNamespace(_StopContext=env['_StopContext'],
            _capture_stop_protected_odt=lambda *a:None,_stop_startup_cleanup_unconfirmed=lambda *a:False,
            _close_stop_protected_odt_https=lambda *a:None)
        instance=SimpleNamespace(_restart_drain_timeout=0,_exit_with_failure=False,
                                 _stop_spool_pending=lambda ctx: phase("spool")(None, ctx))
        asyncio.run(env['_stop_impl'](instance))
        return calls,instance._exit_with_failure,pending.is_set(),instance._shutdown_watchdog_done.is_set()
assert stop_case()==(['begin','drain','producers','adapters','release state','MCP','DB','terminal'],False,False,True)
assert stop_case(fail_producers=True)==(['begin','drain','producers'],True,True,False)
assert stop_case(fail_adapters=True)==(['begin','drain','producers','adapters','spool'],True,True,False)
assert stop_case(fail_mcp=True)==(['begin','drain','producers','adapters','release state','MCP'],True,True,False)
print('PASS owner order and early unconfirmed cases',flush=True)


def watchdog_case(disarmed=False):
    seen=[]
    class Done:
        def wait(self, *, timeout):
            raise AssertionError('the already-expired absolute cutoff must not wait')
        def is_set(self):
            return disarmed
    class Thread:
        def __init__(self, *, target, daemon, name):
            self.target=target
        def start(self):
            self.target()
    snap=lambda:seen.append('snapshot')
    env=extract('shutdown_watchdog.py',{'arm_shutdown_watchdog'},dict(
        contextlib=SimpleNamespace(suppress=suppress),sys=sys,time=SimpleNamespace(monotonic=lambda:10),
        threading=SimpleNamespace(Thread=Thread), ShutdownWatchdogLatch=type("Latch", (), {}),
        logger=logging.getLogger('inert-watchdog'),
        _coerce_float=lambda x,*_:x, DEFAULT_SHUTDOWN_WATCHDOG_GRACE_S=60,
        _write_watchdog_dump=lambda *a,**kw:seen.append('dump'),
        _mark_exited_quietly=lambda *a:seen.append(a),_hard_exit=lambda code:seen.append(('exit',code))),None)
    env['arm_shutdown_watchdog'](5,deadline=9,done_event=Done(),snapshot_fn=snap,dump_path=Path('inert'))
    return seen
assert watchdog_case(disarmed=True)==[]
assert watchdog_case()==['snapshot','dump',(1,'shutdown_watchdog'),('exit',1)]
print('PASS watchdog original cutoff and forced nonclean exit',flush=True)


async def db_case(event=None):
    calls=[]
    async def startup(*_):
        calls.append('startup join')
        return event!='startup'
    async def default_executor(ctx):
        calls.append('default executor join')
        return event!='default'
    def other_executors(*_,**__):
        calls.append('runner executor join')
        return int(event=='executor')
    def count_api_workers():
        if event=='API read':
            raise RuntimeError('inert')
        return int(event=='API live')
    def strict_close(handles, *, deadline):
        calls.append(('DB close',handles()))
        return event!='DB close false'
    def handle(label):
        return lambda deadline:(label,)
    with as_modules(gateway__run=1,gateway__platforms__api_server_runs=1,gateway__ordinary_f06_https=1,
                    hermes_state_registry=1,tools=1,tools__process_registry=1,tools__environments=1):
        fake_cls=SimpleNamespace(_stop_settle_startup_cleanup=startup,_shutdown_executor=other_executors,
                                 _running_cron_job_count=lambda:int(event=='cron'),_stop_pool=lambda _:[])
        set_module('gateway.run',GatewayRunner=fake_cls,_EXECUTOR_QUIESCE_TIMEOUT=1)
        set_module('gateway.platforms.api_server_runs',api_worker_live_count=count_api_workers)
        set_module('gateway.ordinary_f06_https',https_close_confirmed=lambda _:False)
        set_module('hermes_state_registry',close_for_shutdown=strict_close)
        set_module('tools',async_delegation=SimpleNamespace(active_count=lambda:0,
            _monitor_stop=threading.Event(),_executor_lock=threading.Lock(),_executor=None,_monitor_thread=None))
        set_module('tools.environments',base=SimpleNamespace(_live_foreground_cond=threading.Condition(),
                   _live_foreground={},_spawns_in_flight=int(event=='foreground')))
        set_module('tools.process_registry',process_registry=SimpleNamespace(_lock=threading.Lock(),_running={},_finished={}))
        env=extract('run_shutdown.py',{'_stop_quiesce_and_close_session_dbs'},dict(
                    asyncio=SimpleNamespace(create_task=asyncio.create_task,wait=asyncio.wait,
                        get_running_loop=lambda:SimpleNamespace(shutdown_default_executor=default_executor)),
                    logger=logging.getLogger('inert-stop-test'),
                    GatewayShutdownMixin=SimpleNamespace(_stop_protected_odt_pending=lambda _:event=='ODT',
                                                            _stop_startup_cleanup_unconfirmed=lambda _:False),
                    _d13_writers_confirmed=lambda _:event!='D13',Platform=SimpleNamespace(API_SERVER='api')),
                    'GatewayShutdownMixin')
        ctx=SimpleNamespace(tasks=set(),remaining=lambda:0.005 if event=='default' else 1,protected_odt_https=event=='HTTPS',
                            unconfirmed=None,adapter_owners=[],deferred_count=lambda:int(event=='deferred'),
                            deadline=99,elapsed=lambda:0.1)
        async def offloop(ctx, name, operation):
            return True, operation()
        runner=SimpleNamespace(_stop_run_owned_io=offloop, _stop_gateway_default_executor=default_executor,
                               _running_agents={'active':object()} if event=='active' else {},
                               adapters={'other':object()},_shutdown_session_db_handles=handle('runner'),
                               session_store=SimpleNamespace(_shutdown_db_handles=handle('store')))
        await env['_stop_quiesce_and_close_session_dbs'](runner,ctx)
        return calls,ctx.unconfirmed,runner.adapters

before_db=['startup join','default executor join','runner executor join']
assert asyncio.run(db_case())==(before_db+[('DB close',('store','runner'))],None,{})
for scenario in ('startup','default','executor','API live','API read','cron','foreground','deferred','active','ODT','D13','HTTPS'):
    calls, reason, adapters = asyncio.run(db_case(scenario))
    assert calls==before_db and reason and adapters, (scenario,calls,reason,adapters)
assert asyncio.run(db_case('DB close false'))[1]=='SessionDB shutdown remains unconfirmed'
print('PASS physical-writer and Source424 D13/ODT/HTTPS gates before DB: 14 cases',flush=True)
