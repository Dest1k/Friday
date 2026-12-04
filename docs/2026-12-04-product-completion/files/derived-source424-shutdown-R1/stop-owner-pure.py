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


def terminal_case(*, event=None, status_ok=True, logs_ok=True, pid_ok=True, lock_ok=True, ledger_ok=True, existing=False):
    calls=[]
    log = logging.getLogger('inert-stop-test')
    with tempfile.TemporaryDirectory() as tmp, as_modules(gateway__lifecycle_ledger=1, gateway__run=1, gateway__status=1, utils=1):
        home = Path(tmp)
        marker = home / '.clean_shutdown'
        if existing:
            marker.touch()
        def log_call(name, value=None):
            calls.append(name)
            return value
        async def close_status(**kwargs):
            assert kwargs['final_generation']==9
            return log_call('status close', status_ok)
        async def close_logs(runner, deadline):
            assert deadline==99
            return log_call('logs close', logs_ok)
        set_module('gateway.lifecycle_ledger', mark_exited=lambda c,reason:log_call(('ledger',c,reason),ledger_ok))
        set_module('gateway.run', _close_gateway_logs=close_logs, _hermes_home=home,
                   _planned_restart_notification_path=lambda:home/'restart')
        set_module('gateway.status', close_runtime_status_async=close_status,
                   owns_gateway_runtime_lock=lambda:True, publish_runtime_status=lambda **kw:log_call('publish',9),
                   remove_pid_file_for_shutdown=lambda:log_call('PID release',pid_ok),
                   release_gateway_runtime_lock_for_shutdown=lambda:log_call('lock release',lock_ok))
        set_module('utils', atomic_json_write=lambda *_a,**_k:log_call('restart marker'))
        env=extract('run_shutdown.py', {'_stop_persist_exit_state'},
                    dict(os=os,time=time,logger=log,GATEWAY_SERVICE_RESTART_EXIT_CODE=75,_log_suppressed=log_suppressed),
                    'GatewayShutdownMixin')
        ctx=SimpleNamespace(unconfirmed='writer' if event=='unknown' else None, failure='flush' if event=='flush' else None,
                            active_agents={}, timed_out=event=='forced', elapsed=lambda:0.1, deadline=99,
                            remaining=lambda:0 if event=='expired' or (event=='late PID' and 'PID release' in calls) else 9,
                            exit_confirmed=None)
        runner=SimpleNamespace(_restart_requested=event=='service',_restart_via_service=event=='service',
                               _restart_detached=False,_restart_command_source='prior',
                               _signal_initiated_shutdown=event=='signal',_shutdown_managed_ingress_held=event=='managed',
                               _exit_code=None,_exit_reason=None,_exit_with_failure=False)
        try:
            asyncio.run(env['_stop_persist_exit_state'](runner,ctx))
        except FileExistsError:
            assert existing
        return calls,marker.exists(),getattr(runner,'_shutdown_terminal_committed',False),runner._exit_code

assert terminal_case()==(['publish','status close','logs close',('ledger',0,'graceful_shutdown'),'PID release','lock release'], True, True, None)
assert terminal_case(status_ok=False)==(['publish','status close'],False,False,None)
assert terminal_case(logs_ok=False)==(['publish','status close','logs close'],False,False,None)
assert terminal_case(ledger_ok=False)[0][-2:]==[('ledger',0,'graceful_shutdown'),('ledger',1,'shutdown_failed')]
assert terminal_case(ledger_ok=False)[1:3]==(False,False)
assert terminal_case(pid_ok=False)[0][-2:]==['PID release',('ledger',1,'shutdown_failed')]
assert terminal_case(lock_ok=False)[0][-3:]==['PID release','lock release',('ledger',1,'shutdown_failed')]
assert terminal_case(pid_ok=False)[1:3]==terminal_case(lock_ok=False)[1:3]==(False,False)
assert terminal_case(existing=True)==(['publish','status close','logs close'],True,False,None)
assert terminal_case(event='unknown')==([],False,False,None)
assert terminal_case(event='expired')==(['publish','status close','logs close'],False,False,None)
assert terminal_case(event='late PID')[0][-2:]==['PID release',('ledger',1,'shutdown_failed')]
assert terminal_case(event='late PID')[1:3]==(False,False)
for scenario, reason in [('signal','unplanned_shutdown'),('managed','managed_ingress_held'),('flush','shutdown_failed'),('forced','shutdown_failed'),('service','service_restart')]:
    calls, marker, committed, exit_code = terminal_case(event=scenario)
    assert (marker, committed, exit_code)==(False,True,75 if scenario=='service' else 1)
    assert calls[-3]==('ledger',exit_code,reason)
print('PASS terminal 16 cases',flush=True)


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
    with as_modules(gateway__run=1):
        fake_runner=SimpleNamespace(
            _stop_begin_teardown=phase('begin'),_stop_drain_active_work=phase('drain'),
            _stop_interrupt_remaining_work=phase('interrupt'),_stop_finalize_agents_and_adapters=phase('adapters'),
            _stop_release_runtime_state=phase('release state'),_stop_quiesce_and_close_session_dbs=phase('DB'),
            _stop_persist_exit_state=phase('terminal'),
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
        instance=SimpleNamespace(_restart_drain_timeout=0,_exit_with_failure=False)
        asyncio.run(env['_stop_impl'](instance))
        return calls,instance._exit_with_failure,pending.is_set(),instance._shutdown_watchdog_done.is_set()
assert stop_case()==(['begin','drain','producers','adapters','release state','MCP','DB','terminal'],False,False,True)
assert stop_case(fail_producers=True)==(['begin','drain','producers'],True,True,False)
assert stop_case(fail_adapters=True)==(['begin','drain','producers','adapters'],True,True,False)
assert stop_case(fail_mcp=True)==(['begin','drain','producers','adapters','release state','MCP'],True,True,False)
print('PASS owner order and early unconfirmed cases',flush=True)


async def adapter_case(result=None, timeout=False):
    env=extract('run_adapters.py',{'_settle_adapter_for_shutdown'},dict(asyncio=asyncio,time=time,logger=logging.getLogger('inert-adapter'),Platform=SimpleNamespace(TELEGRAM="telegram")),'GatewayAdapterLifecycleMixin')
    owners,steps,event=set(),[],asyncio.Event()
    async def cancel():
        steps.append('cancel')
        if timeout:
            await event.wait()
        return result
    async def disconnect():
        steps.append('disconnect')
    adapter=SimpleNamespace(cancel_background_tasks=cancel,disconnect=disconnect)
    settled=await env['_settle_adapter_for_shutdown'](SimpleNamespace(_adapter_disconnect_timeout_secs=lambda:0.003),adapter,
        SimpleNamespace(value='inert'),deadline=time.monotonic()+1,owners=owners)
    if timeout:
        assert not settled and steps==['cancel'] and len(owners)==1
        task=next(iter(owners))
        assert not task.done() and not task.cancelled()
        event.set()
        await task
    else:
        assert settled is (result is not False) and steps==['cancel','disconnect'] and len(owners)==2
source=ast.parse((base/'run_adapters.py').read_bytes())
assert any(isinstance(n,ast.FunctionDef) and n.name=='_settle_adapter_for_shutdown' or isinstance(n,ast.AsyncFunctionDef) and n.name=='_settle_adapter_for_shutdown' for n in ast.walk(source))
for outcome, time_out in [(None,False),(False,False),(None,True)]:
    asyncio.run(adapter_case(outcome, time_out))
print('PASS adapter None/False/timeout exact retained owner',flush=True)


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
        threading=SimpleNamespace(Thread=Thread), logger=logging.getLogger('inert-watchdog'),
        _coerce_float=lambda x,*_:x, DEFAULT_SHUTDOWN_WATCHDOG_GRACE_S=60,
        _write_watchdog_dump=lambda *a,**kw:seen.append('dump'),
        _mark_exited_quietly=lambda *a:seen.append(a),_hard_exit=lambda code:seen.append(('exit',code))),None)
    env['arm_shutdown_watchdog'](5,deadline=9,done_event=Done(),snapshot_fn=snap,dump_path=Path('inert'))
    return seen
assert watchdog_case(disarmed=True)==[]
assert watchdog_case()==['snapshot','dump',(1,'shutdown_watchdog'),('exit',1)]
print('PASS watchdog original cutoff and forced nonclean exit',flush=True)


def flush_case(fault=False):
    written=[]
    with tempfile.TemporaryDirectory() as tmp, as_modules(utils=1):
        def atomic(path,data,**kwargs):
            assert kwargs['fsync_dir'] is (os.name=='posix')
            written.append(data['data'])
            if fault and data['data']=='broken':
                raise OSError('inert')
        set_module('utils', atomic_json_write=atomic)
        import uuid
        env=extract('shutdown_flush.py',{'_write_payload','_flush_value','flush_pending_to_file','flush_overflow_to_file'},dict(
            os=os,time=time,uuid=uuid,logger=logging.getLogger('inert-flush'),Path=Path,
            _get_flush_dir=lambda:Path(tmp),_serialise_value=lambda v:v),None)
        for name, value in [('flush_pending_to_file',{'a':'broken' if fault else 'one','b':'two'}),
                            ('flush_overflow_to_file',{'a':['broken' if fault else 'one','two']})]:
            try:
                count=env[name](value,strict=True)
            except RuntimeError:
                assert fault
            else:
                assert count==2 and not fault
        return written
assert flush_case()==['one','two','one','two']
assert flush_case(fault=True)==['broken','two','broken','two']
print('PASS strict pending/overflow flush continues independent entries and propagates settlement failure',flush=True)


async def db_case(event=None):
    calls=[]
    async def startup(*_):
        calls.append('startup join')
        return event!='startup'
    async def default_executor():
        calls.append('default executor join')
        if event=='default':
            await asyncio.Event().wait()
    def other_executors(*_,**__):
        calls.append('runner executor join')
        return int(event=='executor')
    def count_api_workers():
        if event=='API read':
            raise RuntimeError('inert')
        return int(event=='API live')
    def strict_close(handles, *, deadline):
        calls.append(('DB close',handles))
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
        runner=SimpleNamespace(_running_agents={'active':object()} if event=='active' else {},
                               adapters={'other':object()},_shutdown_session_db_handles=handle('runner'),
                               session_store=SimpleNamespace(_shutdown_db_handles=handle('store')))
        await env['_stop_quiesce_and_close_session_dbs'](runner,ctx)
        if event=='default':
            task=next(iter(ctx.tasks))
            assert not task.done()
            task.cancel()
        return calls,ctx.unconfirmed,runner.adapters

before_db=['startup join','default executor join','runner executor join']
assert asyncio.run(db_case())==(before_db+[('DB close',('store','runner'))],None,{})
for scenario in ('startup','default','executor','API live','API read','cron','foreground','deferred','active','ODT','D13','HTTPS'):
    calls, reason, adapters = asyncio.run(db_case(scenario))
    assert calls==before_db and reason and adapters, (scenario,calls,reason,adapters)
assert asyncio.run(db_case('DB close false'))[1]=='SessionDB shutdown remains unconfirmed'
print('PASS physical-writer and Source424 D13/ODT/HTTPS gates before DB: 14 cases',flush=True)
