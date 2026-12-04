"""Extract exact spool, transaction, adapter and control code onto inert inputs."""
from __future__ import annotations

import ast
import asyncio
import contextlib
import json
import logging
import os
import sqlite3
import sys
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, TypeVar
from unittest.mock import patch

ROOT = Path(sys.argv.pop(1) if len(sys.argv) > 1 else Path(__file__).parent / 'overlay')
HOME = None
T = TypeVar('T')


def inert_module(name, **members):
    m = types.ModuleType(name)
    vars(m).update(members)
    sys.modules[name] = m
    return m


def load(name, file):
    m = inert_module(name)
    exec(compile((ROOT / file).read_bytes(), str(ROOT / file), 'exec'), vars(m))
    return m


def extract(file, names, *, cls=None, env=None):
    path = ROOT / file
    tree = ast.parse(path.read_bytes(), str(path))
    if cls:
        tree = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == cls)
    body = [node for node in tree.body if getattr(node, 'name', None) in names
            or isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) in names]
    assert len(body) == len(names), (file, names, len(body))
    namespace = {**globals(), **(env or {})}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace


inert_module('hermes_yaml')
inert_module('hermes_constants', get_hermes_home=lambda: HOME,
             assert_named_profile_home_live=lambda path: None,
             mkdir_under_hermes_home=lambda path: path.mkdir(parents=True, exist_ok=True))
inert_module('gateway.external_word_intent', is_external_word_request=lambda value: False)
inert_module('hermes_cli.friday_gateway_owner', bind_identify=lambda _home, handler: handler)
utils = load('utils', 'utils.py')
spool = load('gateway.shutdown_flush', 'gateway/shutdown_flush.py')
content = extract('hermes_state_messages.py', ['_INSERT_MESSAGE_SQL'])
messages = extract('hermes_state_messages.py', ['recover_shutdown_queue', '_bump_session_counters'],
                   cls='SessionMessagesMixin', env={**content, 'MESSAGE_UID': 'message_uid'})
transaction = extract('hermes_state.py', ['_execute_write'], cls='SessionDB', env={
    'SessionCompressionInProgressError': type('SessionCompressionInProgressError', (Exception,), {}),
    '_is_no_more_rows': lambda e: False,
    'is_sqlite_lock_error': lambda e: False,
    '_DISK_IO_ERROR_MARKER': 'disk i/o error',
    'is_malformed_db_error': lambda e: False,
})


class TestDB:
    _TRANSCRIPT_WRITE_PATIENCE_S = 1
    _CHECKPOINT_EVERY_N_WRITES = 10000
    _FTS_MERGE_EVERY_N_WRITES = 10000
    _execute_write = transaction['_execute_write']
    _bump_session_counters = messages['_bump_session_counters']
    recover_shutdown_queue = messages['recover_shutdown_queue']
    _encode_content = staticmethod(lambda txt: txt)
    _raise_if_db_replaced = lambda self: None
    _raise_if_db_corrupt = lambda self, storage=False: None
    _is_fts_write_corruption_error = lambda self, exc: False
    _is_structural_corruption_error = lambda self, exc: False
    _enter_fts_fail_open = lambda self, *args, **kwargs: False

    def __init__(self, path):
        self._conn = sqlite3.connect(path)
        self._lock = threading.Lock()
        self._shutdown_db_frozen = False
        self._write_count = 0
        self._conn.execute('PRAGMA journal_mode=WAL')
        self._conn.execute('PRAGMA synchronous=OFF')
        sql = content['_INSERT_MESSAGE_SQL']
        self.columns = [x.strip() for x in sql.split('(', 1)[1].split(')', 1)[0].split(',')]
        fields = ','.join(f'{x} {"REAL" if x == "timestamp" else "TEXT"}' for x in self.columns)
        self._conn.execute(f'CREATE TABLE messages (id INTEGER PRIMARY KEY,{fields})')
        self._conn.execute('CREATE TABLE sessions (id TEXT PRIMARY KEY, message_count INTEGER, tool_call_count INTEGER)')
        self._conn.executemany('INSERT INTO sessions VALUES (?,0,0)', [('sid',), ('other',)])
        self._conn.commit()
        self.commit_modes = []

    def _message_row_params(self, sid, role, msg, _tools, timestamp, *, keep_reasoning):
        fields = dict(session_id=sid, role=role, timestamp=timestamp,
                      content=msg['content'], message_uid=msg['message_uid'])
        return tuple(fields.get(key) for key in self.columns)

    def _check_transcript_write_guards(self, conn, _sid, _holder, *, reject_active_turn_lease):
        assert reject_active_turn_lease
        self.commit_modes.append(conn.execute('PRAGMA synchronous').fetchone()[0])

    def rows(self):
        return self._conn.execute('SELECT content FROM messages ORDER BY id').fetchall()


class Files(unittest.TestCase):
    def setUp(self):
        global HOME
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        HOME = Path(self.tmp.name)
        self.db = TestDB(HOME / 'inert.db')
        self.addCleanup(self.db._conn.close)
        self.queue = {'key': 'head'}
        self.overflow = {'key': ['tail 1', 'tail 2']}
        self.dir = HOME / 'pending_messages'

    def publish(self):
        return spool.flush_shutdown_queues_to_file(self.queue, self.overflow, session_lookup=lambda _: 'sid')

    def receive(self):
        return spool.recover_pending_to_db(self.db, session_resolver=lambda key, not_after: ('sid', self.db))

    def test_exact_writer_sync_readback_fifo_receiver(self):
        phases = []
        real_fsync, real_read = os.fsync, Path.read_text

        def sync(fd):
            target = Path(os.readlink(f'/proc/self/fd/{fd}'))
            phases.append('home' if target == HOME else 'spool dir' if target == self.dir else 'file')
            return real_fsync(fd)

        def read(path, *args, **kwargs):
            if path.parent == self.dir:
                phases.append('readback')
            return real_read(path, *args, **kwargs)

        with patch.object(os, 'fsync', sync), patch.object(Path, 'read_text', read):
            receipt = self.publish()
        self.assertEqual(phases, ['home', 'file', 'spool dir', 'readback'])
        self.assertTrue(receipt.is_file())
        self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.queue, {'key': 'head'})
        self.assertEqual(self.receive(), 3)
        self.assertEqual(self.db.rows(), [('head',), ('tail 1',), ('tail 2',)])
        self.assertEqual(self.db.commit_modes, [3])
        self.assertEqual(self.db._conn.execute('PRAGMA synchronous').fetchone(), (0,))
        self.assertFalse(receipt.exists())

    def test_file_parent_and_spool_fsync_errors_retain_source(self):
        real_fsync = os.fsync
        for failed in ('home', 'file', 'spool dir'):
            with self.subTest(failed=failed):
                def sync(fd):
                    target = Path(os.readlink(f'/proc/self/fd/{fd}'))
                    phase = 'home' if target == HOME else 'spool dir' if target == self.dir else 'file'
                    if failed == phase:
                        raise OSError('inert fsync failure')
                    return real_fsync(fd)

                error = utils.AtomicWriteUncertainError if failed == 'spool dir' else OSError
                with patch.object(os, 'fsync', sync), self.assertRaises(error):
                    self.publish()
                self.assertEqual(self.queue, {'key': 'head'})
                self.assertEqual(self.overflow, {'key': ['tail 1', 'tail 2']})
                self.assertEqual(len(list(self.dir.glob('*.json'))), int(failed == 'spool dir'))

    def test_readback_identity_and_recovery_routing(self):
        with patch.object(Path, 'read_text', return_value='{}'), self.assertRaises(OSError):
            self.publish()
        self.assertEqual(self.queue, {'key': 'head'})
        self.assertEqual(spool.recover_pending_to_db(
            self.db, session_resolver=lambda key, not_after: ('other', self.db)), 0)
        self.assertEqual(self.db.rows(), [])
        self.assertEqual(len(list(self.dir.glob('*.json'))), 1)

    def test_db_failure_keeps_fifo_and_ambiguous_unlink_does_not_duplicate(self):
        path = self.publish()
        self.db._conn.execute("CREATE TRIGGER refused BEFORE INSERT ON messages WHEN new.content='tail 1' "
                              "BEGIN SELECT raise(ABORT, 'inert rejected tail'); END")
        self.assertEqual(self.receive(), 0)
        self.assertEqual(self.db.rows(), [])
        self.assertTrue(path.exists())
        self.db._conn.execute('DROP TRIGGER refused')
        with patch.object(Path, 'unlink', side_effect=OSError('inert retained receipt')):
            self.assertEqual(self.receive(), 3)
        self.assertTrue(path.exists())
        self.assertEqual(self.receive(), 3)
        self.assertEqual(self.db.rows(), [('head',), ('tail 1',), ('tail 2',)])
        self.assertEqual(self.db._conn.execute("SELECT message_count FROM sessions WHERE id='sid'").fetchone(), (3,))
        self.assertFalse(path.exists())

    def test_unconfirmed_route_or_unsupported_value_has_no_publication(self):
        with self.assertRaises(ValueError):
            spool.flush_shutdown_queues_to_file(self.queue, self.overflow, session_lookup=lambda _: None)
        event = types.SimpleNamespace(text='native', _preserve_native_origin=True)
        with self.assertRaises(ValueError):
            spool.flush_shutdown_queues_to_file({'key': event}, self.overflow, session_lookup=lambda _: 'sid')
        self.assertFalse(self.dir.exists())

    def test_legacy_random_names_recover_head_and_fifo_seq(self):
        self.dir.mkdir()
        for name, seq, text in [('aa', 1, 'tail 2'), ('bb', 0, 'tail 1'), ('zz', None, 'head')]:
            payload = {'session_key': 'key', 'ts': 101, 'data': {'text': text}}
            if seq is not None:
                payload['seq'] = seq
            (self.dir / f'pending-{name}.json').write_text(json.dumps(payload))
        rows = []
        legacy = types.SimpleNamespace(append_message=lambda **kw: rows.append(kw['content']))
        self.assertEqual(spool.recover_pending_to_db(legacy, session_resolver=lambda k, not_after: ('sid', legacy)), 3)
        self.assertEqual(rows, ['head', 'tail 1', 'tail 2'])


async def test_writer(adapter, started, release):
    """Carrier has returned, but the admitted adapter task still owns its marker."""
    started.set()
    await release.wait()
    adapter._pending_messages['late'] = 'still owned'
    adapter.marker_retired = True


base = extract('gateway/platforms/base.py', ['settle_queue_writers_for_shutdown', 'cancel_background_tasks'],
               cls='BasePlatformAdapter', env={'logger': logging.getLogger('spool-test')})


class Adapter:
    settle_queue_writers_for_shutdown = base['settle_queue_writers_for_shutdown']
    cancel_background_tasks = base['cancel_background_tasks']

    def __init__(self):
        self._pending_messages = {'key': 'head'}
        self._background_tasks = set()
        self._expected_cancelled_tasks = set()
        self._session_tasks = {}
        self._pending_text_batch_tasks = {}
        self._pending_text_batches = {}
        self._text_batch_dispatch_tasks = set()
        self._shutdown_ingress = set()
        self._detached_fatal_tasks = set()
        self._shutdown_queue_writers_settled = False
        self._app = object()
        self._receipt_writer_lease = types.SimpleNamespace(d13_shutdown_confirmed=False)
        self.marker_retired = False
        self.calls = 0

    def _text_debounce_store(self):
        return {}

    async def disconnect(self):
        self.calls += 1
        self._receipt_writer_lease.d13_shutdown_confirmed = True
        self._app = None


platform = types.SimpleNamespace(value='telegram')
adapters = extract('gateway/run_adapters.py', ['_settle_adapter_for_shutdown', '_run_adapter_shutdown'],
                   cls='GatewayAdapterLifecycleMixin', env={'BasePlatformAdapter': Adapter,
                       'Platform': types.SimpleNamespace(TELEGRAM=platform), 'logger': logging.getLogger('spool-test')})


class Manager:
    _settle_adapter_for_shutdown = adapters['_settle_adapter_for_shutdown']
    _run_adapter_shutdown = adapters['_run_adapter_shutdown']
    _adapter_disconnect_timeout_secs = lambda self: 1.0


control = load('R2_control_socket', 'gateway/control_socket.py')
profile = extract('gateway/run_profile_reconcile.py', ['_unserve_profile'], cls='GatewayProfileReconcileMixin')


class AsyncCustody(unittest.IsolatedAsyncioTestCase):
    async def test_delayed_writer_keeps_queue_until_join_and_never_uses_legacy_clear(self):
        adapter, manager = Adapter(), Manager()
        started, release = asyncio.Event(), asyncio.Event()
        writer = asyncio.create_task(test_writer(adapter, started, release))
        adapter._background_tasks.add(writer)
        adapter._session_tasks['key'] = writer
        await started.wait()
        owners = set()
        stop = asyncio.create_task(manager._settle_adapter_for_shutdown(
            adapter, platform, deadline=time.monotonic() + 0.8, owners=owners))
        for _ in range(10):
            await asyncio.sleep(0)
        self.assertFalse(stop.done())
        self.assertFalse(adapter.marker_retired)
        self.assertEqual(writer.cancelling(), 0)
        self.assertEqual(adapter._pending_messages, {'key': 'head'})
        self.assertEqual(adapter.calls, 0)
        release.set()
        self.assertTrue(await stop)
        self.assertEqual(adapter._pending_messages, {'key': 'head', 'late': 'still owned'})
        self.assertTrue(adapter.marker_retired)
        self.assertIn(writer, owners)
        self.assertTrue(adapter._shutdown_queue_writers_settled)
        self.assertTrue(await manager._settle_adapter_for_shutdown(
            adapter, platform, deadline=time.monotonic() + 0.8, owners=owners))
        self.assertEqual(adapter.calls, 1)

    async def test_timed_out_writer_remains_owned_without_destructive_clear(self):
        adapter, manager = Adapter(), Manager()
        started, release = asyncio.Event(), asyncio.Event()
        writer = asyncio.create_task(test_writer(adapter, started, release))
        adapter._background_tasks.add(writer)
        adapter._session_tasks['key'] = writer
        await started.wait()
        owners = set()
        try:
            self.assertFalse(await manager._settle_adapter_for_shutdown(
                adapter, platform, deadline=time.monotonic() + 0.02, owners=owners))
            self.assertFalse(writer.done())
            self.assertEqual(writer.cancelling(), 0)
            self.assertIn(writer, owners)
            self.assertFalse(adapter._shutdown_queue_writers_settled)
            self.assertEqual(adapter._pending_messages, {'key': 'head'})
            self.assertEqual(adapter.calls, 0)
        finally:
            release.set()
            await writer
        self.assertEqual(adapter._pending_messages, {'key': 'head', 'late': 'still owned'})

    async def test_exact_control_child_remains_joined_after_response(self):
        release = asyncio.Event()
        loop = asyncio.get_running_loop()
        async def child():
            await release.wait()
        def handler():
            server.dispatch_child(child(), loop)
            return {'unserved': 'inert'}
        with tempfile.TemporaryDirectory() as tmp:
            server = control.GatewayControlServer(Path(tmp), verb_handlers={'unserve-profile': handler},
                                                   child_bound_verbs=('unserve-profile',))
            result = json.loads(await asyncio.to_thread(server.handle_request_line, b'{"verb":"unserve-profile"}'))
            self.assertTrue(result['ok'])
            stop = asyncio.create_task(server.stop(strict=True))
            await asyncio.sleep(0)
            self.assertFalse(stop.done())
            release.set()
            await stop
            self.assertEqual(server._dispatched_children, set())

    async def test_unconfirmed_control_child_is_not_proved_by_transport_result(self):
        loop = asyncio.get_running_loop()
        async def child():
            raise RuntimeError('inert disconnect failed')
        def handler():
            server.dispatch_child(child(), loop)
            return {'unserved': 'inert'}
        with tempfile.TemporaryDirectory() as tmp:
            server = control.GatewayControlServer(Path(tmp), verb_handlers={'unserve-profile': handler},
                                                   child_bound_verbs=('unserve-profile',))
            response = json.loads(await asyncio.to_thread(server.handle_request_line, b'{"verb":"unserve-profile"}'))
            self.assertTrue(response['ok'])
            with self.assertRaises(RuntimeError):
                await server.stop(strict=True)

    async def test_unserve_refusal_keeps_adapter_route_and_queued_owner(self):
        inert_module('gateway.run', _profile_runtime_scope=lambda *a, **k: contextlib.nullcontext(),
                     _write_runtime_status_quiet=lambda **k: self.fail('unexpected status publication'))
        inert_module('gateway.session', _session_key_namespace=lambda name: f'agent:{name}')
        adapter = Adapter()
        adapter._pending_messages.clear()
        class Profile:
            _unserve_profile = profile['_unserve_profile']
            _adapter_disconnect_timeout_secs = lambda self: 1.0
            _profile_failed_platforms = {}
            _profile_adapters = {'inert': {'telegram': adapter}}

            async def _settle_adapter_for_shutdown(self, actual, *_args, **_kwargs):
                assert actual is adapter and self._profile_adapters['inert']['telegram'] is adapter
                adapter._pending_messages['late'] = 'still owned'
                return False

        with tempfile.TemporaryDirectory() as tmp:
            owner = Profile()
            with self.assertRaisesRegex(RuntimeError, 'adapter owner remains unconfirmed'):
                await owner._unserve_profile('inert', Path(tmp))
            self.assertIs(owner._profile_adapters['inert']['telegram'], adapter)
            self.assertEqual(adapter._pending_messages, {'late': 'still owned'})


if __name__ == '__main__':
    print(sys.version.split()[0], 'actual extracted source, tmp filesystem, inert SQLite and task fixtures', flush=True)
    unittest.main(verbosity=2)
