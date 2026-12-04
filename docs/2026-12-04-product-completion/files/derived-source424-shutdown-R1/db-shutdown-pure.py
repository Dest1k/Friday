"""Exercise Source424 shutdown seams in AST-extracted code with inert owners."""
from __future__ import annotations

import ast
import atexit
import contextlib
import builtins
import logging
import os
import queue
import sqlite3
import threading
import time
import weakref
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

ROOT = Path(__file__).parent / 'overlay'
logger = logging.getLogger('db-shutdown-pure')
logging.disable(logging.CRITICAL)


def tree(relative):
    return ast.parse((ROOT / relative).read_bytes(), filename=relative)


def execute(nodes, name, env):
    module = ast.Module(body=nodes, type_ignores=[])
    code = compile(ast.fix_missing_locations(module), name, 'exec', flags=__future_annotations)
    exec(code, env)
    return env


import __future__

__future_annotations = __future__.annotations.compiler_flag


def classes(path, name, names=None, bases=None, env=None):
    node = next(node for node in tree(path).body if isinstance(node, ast.ClassDef) and node.name == name)
    if names is not None:
        node.body = [part for part in node.body if isinstance(part, ast.FunctionDef) and part.name in names]
    if bases is not None:
        node.bases = [ast.Name(id=base, ctx=ast.Load()) for base in bases]
    return execute([node], path, env if env is not None else globals())[name]


def registry():
    env = dict(globals())
    env['__name__'] = 'inert_session_registry'
    env['TYPE_CHECKING'] = False
    env['_stat_db_file_identity'] = lambda path: (1, 2)
    close_failed = threading.Event()
    env['close_failed'] = close_failed
    def import_inert(name, *args, **kwargs):
        if name == 'hermes_state':
            return SimpleNamespace(_session_db_close_failed=close_failed,
                                   _default_db_path=lambda: Path('/inert/state.db'))
        return builtins.__import__(name, *args, **kwargs)
    env['__builtins__'] = {**vars(builtins), '__import__': import_inert}
    nodes = tree('hermes_state_registry.py').body
    return execute([node for node in nodes if not isinstance(node, (ast.Import, ast.ImportFrom))],
                   'hermes_state_registry.py', env)


class Clock:
    def __init__(self):
        self.now = 1.0

    def monotonic(self):
        return self.now


class Connection:
    in_transaction = False

    def __init__(self, events, label, on_close=None):
        self.events = events
        self.label = label
        self.on_close = on_close

    def close(self):
        self.events.append(self.label)
        if self.on_close:
            self.on_close()

    def execute(self, *args):
        raise AssertionError(f'Unexpected DB operation in strict close: {args}')


class DeadOnJoin:
    def __init__(self, events, target=None):
        self.events = events
        self.target = target
        self.alive = True

    def is_alive(self):
        return self.alive

    def join(self, *, timeout):
        assert 0 < timeout <= 5
        self.events.append('join')
        if self.target:
            self.target()
            self.alive = False


def make_db(events):
    env = dict(globals())
    env['_lockguard'] = SimpleNamespace(release=lambda guard: events.append('guard'))
    env['STORAGE_CORRUPT'] = 'corrupt'
    env['storage_state'] = lambda path: 'healthy'
    env['_session_db_close_failed'] = threading.Event()
    env['contextmanager'] = contextlib.contextmanager
    env['time'] = Clock()
    classes('hermes_state_usage.py', 'SessionUsageMixin', env=env)
    db_class = classes('hermes_state.py', 'SessionDB', {
        'close', 'close_for_shutdown', '_read_ctx', '_evict_one_idle_read_conn', '_reopen_after_close_locked',
        '_close_connection_quietly', '_close_conn_logged', '_quarantine_reason',
    }, ['SessionUsageMixin'], env)
    db = db_class()
    db._lock = threading.Lock()
    db._shared_registry_owned = False
    db._read_conns_lock = threading.Lock()
    db._read_conns_closed = False
    db._active_read_operations = 0
    db._read_close_failed = db._shutdown_db_frozen = db._last_close_ok = False
    db._read_pool = queue.LifoQueue(maxsize=3)
    db._read_budget = SimpleNamespace(release=lambda: events.append('permit'),
                                      unregister=lambda db: events.append('unregister'))
    db._conn = Connection(events, 'writer')
    db._token_queue = deque()
    db._token_queue_cond = threading.Condition()
    db._token_writer_thread = None
    db._token_writer_stop = db._token_writer_busy = False
    db._token_writer_failed = db._token_shutdown_closing = False
    db._token_inline_writers = 0
    db._token_atexit_hook = None
    db._db_sidecar_identity = {'-wal': (1, 1), '-shm': (1, 2)}
    db._db_file_identity = (2, 1)
    db._db_corrupt = db._db_replaced = db._db_wal_generation_lost = False
    db._db_file_was_replaced = db._wal_generation_was_lost = lambda: False
    db._wal_lock_guard = {}
    db.db_path = Path('/inert/state.db')
    db.read_only = False
    db._TOKEN_DELTA_ROUTE_FIELDS = ()
    return db, env['time']


def fail():
    raise OSError('injected close or token application failure')


def test_owned_writer_joined_before_sqlite_close():
    events = []
    db, clock = make_db(events)
    db._read_pool.put_nowait(Connection(events, 'reader'))
    db._token_queue.append(('active session data remains outside this operation', {'absolute': True}))
    db.update_token_counts = lambda sid, **kw: events.append('token')
    def writer_finishes():
        batch, db._token_queue = list(db._token_queue), deque()
        db._apply_claimed_batch(batch)
    db._token_writer_thread = DeadOnJoin(events, writer_finishes)
    assert db.close_for_shutdown(deadline=clock.now + 5)
    assert events == ['join', 'token', 'reader', 'permit', 'guard', 'writer', 'unregister']
    assert db._conn is None
    try:
        db.queue_token_counts('late')
    except RuntimeError:
        pass
    else:
        raise AssertionError('late token delta was admitted')
    try:
        db._reopen_after_close_locked()
    except sqlite3.ProgrammingError:
        pass
    else:
        raise AssertionError('closed DB was allowed to reopen')


def test_live_or_dead_unfinished_token_writer_keeps_raw_queue_and_connection():
    for writer in (None, DeadOnJoin([])):
        events = []
        db, clock = make_db(events)
        db._token_queue.append(('pending', {'input_tokens': 2}))
        db._token_writer_thread = writer
        assert not db.close_for_shutdown(deadline=clock.now + 5)
        assert list(db._token_queue) == [('pending', {'input_tokens': 2})]
        assert db._conn is not None and not events
        assert not db.flush_token_counts(0)


def test_failed_token_batch_is_not_drain_success():
    events = []
    db, clock = make_db(events)
    db.update_token_counts = lambda sid, **kw: fail()
    db._apply_claimed_batch([('pending', {'absolute': True})])
    assert db._token_writer_failed
    assert not db.close_for_shutdown(deadline=clock.now + 5)
    assert db._conn is not None and not events


def test_checked_out_read_or_known_pool_failure_prevents_writer_close():
    for active, failed in ((1, False), (0, True)):
        events = []
        db, clock = make_db(events)
        db._active_read_operations, db._read_close_failed = active, failed
        assert not db.close_for_shutdown(deadline=clock.now + 5)
        assert db._conn is not None and not events


def test_read_and_main_connection_io_failure_retains_the_exact_failed_handle():
    for pooled in (False, True):
        events = []
        db, clock = make_db(events)
        failed = Connection(events, 'failure', fail)
        if pooled:
            db._read_pool.put_nowait(failed)
        else:
            db._conn = failed
        try:
            db.close_for_shutdown(deadline=clock.now + 5)
        except OSError:
            pass
        else:
            raise AssertionError('SQLite close failure was suppressed')
        assert db._conn is not None and not db._last_close_ok
        assert (db._read_pool.get_nowait() is failed) if pooled else (db._conn is failed)
        assert events == (['failure'] if pooled else ['guard', 'failure'])


def test_late_physical_close_cannot_earn_clean_credit():
    events = []
    db, clock = make_db(events)
    db._conn.on_close = lambda: setattr(clock, 'now', 8)
    assert not db.close_for_shutdown(deadline=6)
    assert events == ['guard', 'writer', 'unregister']
    assert db._conn is None and not db._last_close_ok


def test_unsafe_wal_runs_existing_quarantine_and_never_credits_close():
    events = []
    db, clock = make_db(events)
    db._db_wal_generation_lost = True
    db._settle_lost_generation_locked = lambda: events.append('capture') or True
    db._pin_connection = lambda conn: events.append('pin')
    assert not db.close_for_shutdown(deadline=clock.now + 5)
    assert db._conn is not None and events == ['capture', 'pin']


def test_registry_requires_exact_leases_and_deduplicates_physical_handles():
    for supplied, expected in ((2, True), (1, False), (3, False)):
        events = []
        env = registry()
        raw = SimpleNamespace(db_path=Path('/inert/state.db'), _shared_registry_owned=True,
                              close_for_shutdown=lambda **kw: events.append(kw['deadline']) or True)
        generation = env['_Generation'](raw.db_path, raw, (1, 2))
        generation.refcount = 2
        env['_generations'][raw.db_path] = generation
        deadline = time.monotonic() + 1
        assert env['close_for_shutdown']((raw,) * supplied, deadline=deadline) is expected
        assert events == ([deadline] if expected else [])
        assert bool(env['_generations']) is not expected
        assert raw._shared_registry_owned is not expected


def test_registry_never_closes_a_generation_while_exact_prior_teardown_is_unknown():
    for prior in ('open', 'timed out', 'failed', 'closed'):
        events = []
        env = registry()
        path = Path('/inert/retired/state.db')
        if prior == 'open':
            env['_opening'][path] = threading.Event()
        else:
            barrier = env['_admit_teardown_locked'](path)
            if prior in ('failed', 'closed'):
                def wait(seconds):
                    assert 0 < seconds <= 1
                    events.append('wait')
                    env['_finish_teardown'](path, barrier, closed=prior == 'closed')
                    return True
                barrier.event.wait = wait
            else:
                barrier.event.wait = lambda seconds: False
        raw = SimpleNamespace(db_path=Path('/inert/state.db'), _shared_registry_owned=False,
                              close_for_shutdown=lambda **kw: events.append('close') or True)
        assert env['close_for_shutdown']((raw,), deadline=time.monotonic() + 1) is (prior == 'closed')
        assert events == {'open': [], 'timed out': [], 'failed': ['wait'], 'closed': ['wait','close']}[prior]


def test_registry_requires_affirmative_close_and_retains_failed_generation():
    for result in (False, None):
        env = registry()
        raw = SimpleNamespace(db_path=Path('/inert/state.db'), _shared_registry_owned=True,
                              close_for_shutdown=lambda **kw: result)
        gen = env['_Generation'](raw.db_path, raw, None)
        env['_generations'][raw.db_path] = gen
        assert not env['close_for_shutdown']((raw,), deadline=time.monotonic() + 1)
        assert env['_generations'][raw.db_path] is gen and raw._shared_registry_owned


def test_ordinary_registry_acquire_and_release_still_share_and_close_once():
    env = registry()
    events = []
    path = Path('/inert/state.db')
    db = SimpleNamespace(db_path=path, close=lambda: events.append('legacy close'))
    env['_open_session_db'] = lambda target: db
    assert env['acquire'](path) is env['acquire'](path) is db
    assert env['release'](db) and db._shared_registry_owned and not events
    assert env['release'](db) and not db._shared_registry_owned and events == ['legacy close']
    assert env['close_all']() == 0


def test_legacy_bare_close_failure_remains_best_effort_but_precludes_clean_stop():
    events = []
    db, _ = make_db(events)
    db.read_only = True
    db._conn.on_close = fail
    assert db.close() is None
    assert db._conn is None and not db._last_close_ok
    assert events == ['guard', 'writer', 'unregister']
    assert db.close.__globals__['_session_db_close_failed'].is_set()
    env = registry()
    env['close_failed'].set()
    raw = SimpleNamespace(close_for_shutdown=lambda **kw: fail())
    assert not env['close_for_shutdown']((raw,), deadline=time.monotonic() + 1)


def test_store_cache_freezes_without_ambient_open_and_preserves_inflight_owner():
    env = dict(globals())
    nodes = [node for node in tree('gateway/session_db_recovery.py').body
             if isinstance(node, ast.ClassDef) or isinstance(node, (ast.Assign, ast.AnnAssign))]
    execute(nodes, 'gateway/session_db_recovery.py', env)
    env['_DB_UNPINNED'] = object()
    store_class = classes('gateway/session_persistence.py', 'SessionPersistenceMixin',
                          {'_shutdown_db_handles', '_pinned_db', '_db'}, env=env)
    path, other = Path('/inert/state.db'), Path('/inert/profile/state.db')
    raw, pinned = object(), object()
    for inflight in (False, True):
        store = store_class()
        cache = env['RecoverableHandleCache'](handles={path: raw})
        store._db_handle_cache = cache
        store._db_pinned = pinned
        if inflight:
            cache._unavailable[other] = env['_Unavailable'](in_flight=True)
        assert store._shutdown_db_handles(time.monotonic() + 1) == (None if inflight else (raw, pinned))
        assert cache.get(other, lambda: fail()) is None
        assert cache.handles[path] is raw
        assert bool(cache._unavailable) is inflight


if __name__ == '__main__':
    for relative in ('hermes_state.py', 'hermes_state_usage.py', 'hermes_state_registry.py',
                     'gateway/session_db_recovery.py', 'gateway/session_persistence.py'):
        compile(tree(relative), relative, 'exec')
    tests = [fn for name, fn in globals().items() if name.startswith('test_')]
    for test in tests:
        test()
        print('PASS', test.__name__)
    print(f'{len(tests)} extracted inert checks passed')
