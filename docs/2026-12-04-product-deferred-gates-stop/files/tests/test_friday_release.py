"""Offline installer checks using only protected, synthetic pytest roots."""

import copy
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import sys
from types import SimpleNamespace

import pytest

from scripts import friday_release as release


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 'friday.release-offline.v1'
PLUGIN = 'friday-fixture'
_FLOCK = fcntl.flock
LAYOUT = {
    'native_receipt_sha256': 'metadata/native-receipt.json',
    'project_sha256': 'metadata/project.json',
    'runtime_lock_sha256': 'metadata/runtime-lock.json',
    'stamp_sha256': 'hermes-agent/install-stamp.json',
    'source_receipt_sha256': 'hermes-agent.source.json',
    'declaration_sha256': 'metadata/data-format.json',
    'compatibility_sha256': 'metadata/compatibility.json',
}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _mkdir(path):
    path.mkdir(mode=0o700)
    path.chmod(0o700)
    return path


def _write(path, raw):
    path.write_bytes(raw)
    path.chmod(0o600)
    return path


def _write_json(path, value):
    return _write(path, release.encoded(value))


def _read_json(path):
    return json.loads(path.read_bytes())


def _inventory(path):
    entries = []
    for member in sorted(path.rglob('*')):
        if member.parent == path and member.name in ('MANIFEST.json', 'ADMISSION.json'):
            continue
        mode = stat.S_IMODE(member.stat().st_mode)
        row = {'path': member.relative_to(path).as_posix(), 'mode': mode}
        if member.is_dir():
            row['kind'] = 'dir'
        else:
            raw = member.read_bytes()
            row.update(kind='file', size=len(raw), sha256=_sha(raw))
        entries.append(row)
    return sorted(entries, key=lambda row: row['path'])


def _anchor(path):
    info = path.lstat()
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_mtime_ns, info.st_ctime_ns)


def _tree(path):
    """Record occupied names, bytes and object identities, ignoring read atime."""
    if not path.exists():
        return None
    result = {'.': _anchor(path)}
    for member in path.rglob('*'):
        info = _anchor(member)
        data = _sha(member.read_bytes()) if stat.S_ISREG(info[2]) else None
        result[member.relative_to(path).as_posix()] = (info, data)
    return result


def _restamp(path, release_id, seed, *, declared=True, plugins=(PLUGIN,)):
    provenance = {
        'source_commit': hashlib.sha1(f'commit:{seed}'.encode()).hexdigest(),
        'source_tree': hashlib.sha1(f'tree:{seed}'.encode()).hexdigest(),
        'variant': 'offline-fixture',
    }
    for key, name in LAYOUT.items():
        member = path / name
        provenance[key] = _sha(member.read_bytes()) if member.exists() else None
    assert (provenance['declaration_sha256'] is not None) is declared
    allocation = {'kind': 'friday.product.release-allocation.v1', 'product': 'friday',
                  'release_id': release_id, 'allocator': 'pytest-fixture'}
    manifest = {'kind': 'friday.product.release-manifest.v1', 'product': 'friday',
                'release_id': release_id, 'allocation_sha256': _sha(release.encoded(allocation)),
                'provenance': provenance, 'managed_plugins': sorted(plugins), 'entries': _inventory(path)}
    manifest_sha = _sha(_write_json(path / 'MANIFEST.json', manifest).read_bytes())
    admission = {'kind': 'friday.product.release-admission.v1', 'product': 'friday',
                 'release_id': release_id, 'manifest_sha256': manifest_sha, 'allocation': allocation,
                 'provenance_sha256': _sha(release.encoded(provenance))}
    admission_sha = _sha(_write_json(path / 'ADMISSION.json', admission).read_bytes())
    return (release_id, manifest_sha, admission_sha)


def _artifact(incoming, name, release_id, seed, *, declared=True, plugins=(PLUGIN,)):
    path = _mkdir(incoming / name)
    _mkdir(path / 'hermes-agent')
    _mkdir(path / 'hermes-agent/empty-fixture-dir')
    _mkdir(path / 'plugins')
    _mkdir(path / 'metadata')
    _write(path / 'hermes-agent/native.txt', f'native-{seed}'.encode())
    for plugin in plugins:
        _write(_mkdir(path / 'plugins' / plugin) / 'plugin.txt', f'plugin-{seed}'.encode())
    for key, name in LAYOUT.items():
        if declared or key not in ('declaration_sha256', 'compatibility_sha256'):
            _write_json(path / name, {'fixture': seed, 'role': key, 'release_id': release_id})
    return path, _restamp(path, release_id, seed, declared=declared, plugins=plugins)


def _add(path, store, pins, *, authorized=True):
    parent_fd = release.dirfd(path.parent)
    try:
        store_fd = release.dirfd(store)
        try:
            auth = release._FixtureReleaseApproval(*pins) if authorized else {'pins': pins}
            return release.add_artifact(parent_fd, path.name, store_fd, *pins, auth)
        finally:
            os.close(store_fd)
    finally:
        os.close(parent_fd)


def _verify(store, pins):
    store_fd = release.dirfd(store)
    try:
        return release.verify_artifact(store_fd, pins[0], *pins)
    finally:
        os.close(store_fd)


@pytest.fixture
def layout(tmp_path):
    parent = _mkdir(tmp_path / 'fixture-private')
    incoming = _mkdir(parent / 'incoming')
    store = _mkdir(parent / 'store')
    journal = _mkdir(parent / 'journal')
    _mkdir(journal / 'operations')
    _write(journal / 'admission.lock', b'')
    _write(journal / 'writer.lock', b'')
    install = _mkdir(parent / 'install-parent')
    return incoming, store, journal, install / 'H'


def test_store_two_allocated_releases_and_exact_no_replace(layout):
    incoming, store, _, _ = layout
    first, first_pins = _artifact(incoming, 'incoming-first', 'fixture-r07', 'first')
    second, second_pins = _artifact(incoming, 'incoming-second', 'fixture-q81', 'second', declared=False)
    _add(first, store, first_pins)
    _add(second, store, second_pins)
    for source, pins in ((first, first_pins), (second, second_pins)):
        _verify(store, pins)
        installed = store / pins[0]
        assert _inventory(installed) == _inventory(source)
        for name in ('MANIFEST.json', 'ADMISSION.json'):
            assert (installed / name).read_bytes() == (source / name).read_bytes()
    old = _tree(store)
    _add(first, store, first_pins)
    assert _tree(store) == old
    conflict, conflict_pins = _artifact(incoming, 'incoming-conflict', first_pins[0], 'another')
    with pytest.raises(release.ReleaseError):
        _add(conflict, store, conflict_pins)
    assert _tree(store) == old


def test_store_requires_nonserialized_exact_approval(layout):
    incoming, store, _, _ = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    old = _tree(store)
    with pytest.raises(release.ReleaseError):
        _add(path, store, pins, authorized=False)
    assert _tree(store) == old


@pytest.mark.parametrize('defect', ('extra', 'bytes', 'mode', 'symlink', 'hardlink', 'fifo',
                                    'duplicate_manifest_key', 'allocation_join'))
def test_store_rejects_bad_roster_or_detached_join(layout, defect):
    incoming, store, _, _ = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    victim = path / 'hermes-agent/native.txt'
    release_id, manifest_sha, admission_sha = pins
    if defect == 'extra':
        _write(path / 'metadata/unclaimed.txt', b'not on the admitted roster')
    elif defect == 'bytes':
        _write(victim, b'native-other')  # Same length, different hash.
    elif defect == 'mode':
        victim.chmod(0o700)
    elif defect == 'symlink':
        outside = _write(incoming / 'external.txt', victim.read_bytes())
        victim.unlink()
        victim.symlink_to(outside)
    elif defect == 'hardlink':
        outside = _write(incoming / 'external.txt', victim.read_bytes())
        victim.unlink()
        os.link(outside, victim)
    elif defect == 'fifo':
        victim.unlink()
        os.mkfifo(victim, 0o600)
    elif defect == 'duplicate_manifest_key':
        manifest_path = path / 'MANIFEST.json'
        raw = manifest_path.read_bytes()
        raw = raw.replace(b'{', b'{"product":"friday",', 1)
        manifest_sha = _sha(_write(manifest_path, raw).read_bytes())
        admission_path = path / 'ADMISSION.json'
        admission = _read_json(admission_path)
        admission['manifest_sha256'] = manifest_sha
        admission_sha = _sha(_write_json(admission_path, admission).read_bytes())
    elif defect == 'allocation_join':
        admission_path = path / 'ADMISSION.json'
        admission = _read_json(admission_path)
        admission['allocation']['allocator'] = 'wrong-fixture-allocator'
        admission_sha = _sha(_write_json(admission_path, admission).read_bytes())
    with pytest.raises(release.ReleaseError):
        _add(path, store, (release_id, manifest_sha, admission_sha))
    assert list(store.iterdir()) == []


def test_verify_rejects_stored_content_drift(layout):
    incoming, store, _, _ = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    _write(store / pins[0] / 'hermes-agent/native.txt', b'native-other')
    drift = _tree(store)
    with pytest.raises(release.ReleaseError):
        _verify(store, pins)
    assert _tree(store) == drift


def test_verify_requires_exact_detached_admission_pin(layout):
    incoming, store, _, _ = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    _verify(store, pins)
    before = _tree(store)
    with pytest.raises(release.ReleaseError):
        _verify(store, (pins[0], pins[1], None))
    assert _tree(store) == before


@pytest.fixture
def cold_entry(tmp_path):
    checkout = _mkdir(tmp_path / 'cold-source')
    scripts = _mkdir(checkout / 'scripts')
    for name in ('friday_install.py', 'friday_release.py', '__init__.py'):
        source = ROOT / 'scripts' / name
        if source.is_file():
            _write(scripts / name, source.read_bytes())
    helper = scripts / 'friday_release.py'
    scripts.chmod(0o775)
    helper.chmod(0o664)
    root_info, scripts_info, helper_info = (path.stat() for path in (checkout, scripts, helper))
    assert [stat.S_IMODE(info.st_mode) for info in (root_info, scripts_info, helper_info)] == [0o700, 0o775, 0o664]
    assert {(info.st_uid, info.st_gid) for info in (root_info, scripts_info, helper_info)} == {
        (os.geteuid(), root_info.st_gid)}
    return scripts / 'friday_install.py'


def _dispatch(entry, phase, input_path, *, no_bytecode=True, extra_args=(), stdout=subprocess.PIPE,
              stderr=subprocess.PIPE, timeout=15, block_alarm=False):
    prefix = [sys.executable]
    if no_bytecode:
        prefix.append('-B')
    if block_alarm:
        # Set the caller's mask in the child, then run the public entry as a script.
        prefix.extend(('-c', '''
import runpy
import signal
import sys

blocked = {signal.SIGALRM}
expected = signal.pthread_sigmask(signal.SIG_BLOCK, blocked) | blocked
try:
    sys.argv.pop(0)
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    if signal.pthread_sigmask(signal.SIG_BLOCK, set()) != expected:
        raise SystemExit(99)
'''))
    return subprocess.run([*prefix, str(entry), phase, '--input', str(input_path), *extra_args],
                          cwd=entry.parent.parent, stdout=stdout, stderr=stderr, text=True, timeout=timeout,
                          env={key: val for key, val in os.environ.items() if not key.startswith('PYTHON')})


def test_cold_cli_is_read_only_without_bytecode_or_private_error(layout, cold_entry):
    incoming, store, journal, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    fields = {'schema': SCHEMA, 'store': str(store), 'release_id': pins[0],
              'manifest_sha256': pins[1], 'admission_sha256': pins[2]}
    input_path = _write_json(incoming / 'verify.json', fields)
    status_path = _write_json(incoming / 'status.json', {'schema': SCHEMA, 'home': str(home),
                              'store': str(store), 'journal': str(journal), 'op': 'fixture-missing-op'})
    broken = _write_json(incoming / 'bad.json', dict(fields, store=str(incoming / 'PRIVATE_FILENAME')))
    before = (_tree(home.parent.parent), _tree(cold_entry.parent.parent))

    verified = _dispatch(cold_entry, 'release-verify', input_path)
    assert verified.returncode == 0, verified.stderr
    assert json.loads(verified.stdout)['state'] == 'VERIFIED_FILE_ONLY'
    assert not verified.stderr

    status = _dispatch(cold_entry, 'release-status', status_path)
    assert status.returncode == 2
    assert json.loads(status.stderr)['state'] == 'HOLD_UNKNOWN'
    assert not status.stdout

    absent = _dispatch(cold_entry, 'release-verify', broken)
    assert absent.returncode == 2
    assert 'PRIVATE_FILENAME' not in absent.stderr + absent.stdout
    assert str(incoming) not in absent.stderr + absent.stdout
    assert 'Traceback' not in absent.stderr + absent.stdout

    unguarded = _dispatch(cold_entry, 'release-verify', input_path, no_bytecode=False)
    assert unguarded.returncode == 2
    assert 'release_no_bytecode_required' in unguarded.stderr
    assert (_tree(home.parent.parent), _tree(cold_entry.parent.parent)) == before


def test_cold_helper_source_must_be_the_exact_sibling(layout, cold_entry):
    incoming, store, _, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    input_path = _write_json(incoming / 'verify.json', {'schema': SCHEMA, 'store': str(store),
                            'release_id': pins[0], 'manifest_sha256': pins[1], 'admission_sha256': pins[2]})
    source = cold_entry.with_name('friday_release.py')
    other = cold_entry.parent.parent / 'PRIVATE_FOREIGN_HELPER.py'
    source.rename(other)
    source.symlink_to(other)
    before = (_tree(home.parent.parent), _tree(cold_entry.parent.parent))
    refused = _dispatch(cold_entry, 'release-verify', input_path)
    assert refused.returncode == 2 and not refused.stdout
    assert refused.stderr == 'Friday entry refused: phase=release-verify reason=release_source_refused\n'
    assert (_tree(home.parent.parent), _tree(cold_entry.parent.parent)) == before


def test_cold_group_writable_helper_requires_a_protected_checkout(layout, cold_entry):
    incoming, _, _, _ = layout
    checkout = cold_entry.parent.parent
    checkout.chmod(0o775)
    before = _tree(checkout)
    result = _dispatch(cold_entry, 'release-verify', incoming / 'PRIVATE_INPUT.json')
    assert result.returncode == 2 and not result.stdout
    assert result.stderr == 'Friday entry refused: phase=release-verify reason=release_source_refused\n'
    assert _tree(checkout) == before


@pytest.mark.parametrize(('no_bytecode', 'incompatible', 'reason'), (
    (True, True, 'invalid_cli_arguments'),
    (False, False, 'release_no_bytecode_required'),
), ids=('legacy-flag', 'missing-bytecode-guard'))
def test_release_early_refusals_are_sanitized_and_nonblocking(layout, cold_entry, no_bytecode, incompatible, reason):
    incoming, _, _, home = layout
    input_path = incoming / 'PRIVATE_EARLY_INPUT.json'
    extra = ('--a0-plan', str(incoming / 'PRIVATE_LEGACY_PLAN.json')) if incompatible else ()
    cold_entry.with_name('friday_release.py').unlink()  # Early refusal must win before helper/input intake.
    before = (_tree(home.parent.parent), _tree(cold_entry.parent.parent))
    kwargs = {'no_bytecode': no_bytecode, 'extra_args': extra}
    refused = _dispatch(cold_entry, 'release-verify', input_path, **kwargs)
    assert refused.returncode == 2 and not refused.stdout
    assert refused.stderr == f'Friday entry refused: phase=release-verify reason={reason}\n'

    read_fd, write_fd = os.pipe()
    try:
        capacity = fcntl.fcntl(write_fd, fcntl.F_GETPIPE_SZ)
        original = b'x' * capacity
        os.set_blocking(write_fd, False)
        assert os.write(write_fd, original) == capacity
        os.set_blocking(write_fd, True)
        full = _dispatch(cold_entry, 'release-verify', input_path, stderr=write_fd, timeout=5, **kwargs)
        assert full.returncode == 2 and not full.stdout
        assert os.get_blocking(write_fd) and os.read(read_fd, capacity) == original
    finally:
        os.close(write_fd)
        os.close(read_fd)
    assert (_tree(home.parent.parent), _tree(cold_entry.parent.parent)) == before


def test_release_with_blocked_alarm_refuses_before_output_to_full_pipe(layout, cold_entry):
    incoming, store, _, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    input_path = _write_json(incoming / 'PRIVATE_MASKED_INPUT.json', {'schema': SCHEMA, 'store': str(store),
                            'release_id': pins[0], 'manifest_sha256': pins[1], 'admission_sha256': pins[2]})
    before = (_tree(home.parent.parent), _tree(cold_entry.parent.parent))
    control = _dispatch(cold_entry, 'release-verify', input_path)
    assert control.returncode == 0 and not control.stderr
    assert json.loads(control.stdout)['state'] == 'VERIFIED_FILE_ONLY'

    read_fd, write_fd = os.pipe()
    try:
        original = b'x' * fcntl.fcntl(write_fd, fcntl.F_GETPIPE_SZ)
        os.set_blocking(write_fd, False)
        assert os.write(write_fd, original) == len(original)
        os.set_blocking(write_fd, True)
        refused = _dispatch(cold_entry, 'release-verify', input_path, stdout=write_fd, timeout=5, block_alarm=True)
        assert refused.returncode == 2
        assert refused.stderr == 'Friday entry refused: phase=release-verify reason=release_alarm_blocked\n'
        assert os.get_blocking(write_fd) and os.read(read_fd, len(original)) == original
    finally:
        os.close(write_fd)
        os.close(read_fd)
    assert (_tree(home.parent.parent), _tree(cold_entry.parent.parent)) == before


def test_release_early_refusal_with_blocked_alarm_leaves_full_stderr_socket_unchanged(layout, cold_entry):
    incoming, _, _, home = layout
    input_path = incoming / 'PRIVATE_MASKED_INPUT.json'
    extra = ('--a0-plan', str(incoming / 'PRIVATE_MASKED_LEGACY_PLAN.json'))
    cold_entry.with_name('friday_release.py').unlink()
    before = (_tree(home.parent.parent), _tree(cold_entry.parent.parent))
    sender, reader = socket.socketpair()
    with sender, reader:
        sender.setblocking(False)
        filled = 0
        with pytest.raises(BlockingIOError):
            while True:
                filled += sender.send(b'x' * 4096)
        assert filled > 0
        with pytest.raises(BlockingIOError):
            sender.send(b'x')
        sender.setblocking(True)
        refused = _dispatch(cold_entry, 'release-verify', input_path, extra_args=extra, stderr=sender,
                            timeout=5, block_alarm=True)
        assert refused.returncode == 2 and not refused.stdout
        assert os.get_blocking(sender.fileno())
        sender.shutdown(socket.SHUT_WR)
        with reader.makefile('rb') as stream:
            assert stream.read() == b'x' * filled
    assert (_tree(home.parent.parent), _tree(cold_entry.parent.parent)) == before


@pytest.mark.parametrize(('fault', 'reason'), (
    ('serialize-failure', 'release_serialization_failed'),
    ('serialize-expiry', 'release_budget_expired'),
    ('flush-failure', 'release_output_failed'),
    ('flush-expiry', 'release_budget_expired'),
    ('write-failure', 'release_output_failed'),
    ('write-short', None),
    ('write-short-expiry', 'release_budget_expired'),
    ('write-final-expiry', 'release_budget_expired'),
))
def test_dispatcher_bounds_serialization_and_final_output(layout, monkeypatch, capfd, fault, reason):
    from scripts import friday_install as entry

    incoming, store, _, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    input_path = _write_json(incoming / 'verify.json', {'schema': SCHEMA, 'store': str(store),
                            'release_id': pins[0], 'manifest_sha256': pins[1], 'admission_sha256': pins[2]})
    before = _tree(home.parent.parent)
    started = 100.0
    clock = [started]
    injected = []
    writes = []
    private = str(incoming / 'PRIVATE_OUTPUT_PATH')
    stdout = sys.stdout

    def inject(where):
        if not fault.startswith(where + '-'):
            return
        injected.append(where)
        if fault.endswith('-failure'):
            raise OSError(private)
        clock[0] = started + entry._RELEASE_SECONDS + 1

    def dumps(*args, **kwargs):
        payload = json.dumps(*args, **kwargs)
        inject('serialize')
        return payload

    def flush():
        stdout.flush()
        inject('flush')

    def write(fd, data):
        if fd == stdout.fileno():
            if fault.startswith('write-short') or fault == 'write-final-expiry':
                writes.append(bytes(data))
                if len(writes) == 1:
                    injected.append('write')
                    if fault.startswith('write-short'):
                        data = data[:len(data) // 2]
                count = os.write(fd, data)
                if fault.endswith('-expiry'):
                    clock[0] = started + entry._RELEASE_SECONDS + 1
                return count
            inject('write')
        return os.write(fd, data)

    def load(deadline):
        assert deadline == started + entry._RELEASE_SECONDS
        return release.cli

    diag_read, diag_write = os.pipe()
    try:
        with monkeypatch.context() as patch:
            patch.setattr(entry, '_load_release_cli', load)
            patch.setattr(entry, 'time', SimpleNamespace(monotonic=lambda: clock[0]))
            patch.setattr(release, 'time', SimpleNamespace(monotonic=lambda: clock[0]))
            patch.setattr(entry, 'json', SimpleNamespace(dumps=dumps))
            patch.setattr(entry, 'os', SimpleNamespace(**(vars(os) | {'write': write})))
            patch.setattr(sys, 'stdout', SimpleNamespace(flush=flush, fileno=stdout.fileno))
            patch.setattr(sys, 'stderr', SimpleNamespace(fileno=lambda: diag_write))
            assert entry._release_dispatch('release-verify', input_path, started) == (0 if reason is None else 2)
    finally:
        os.close(diag_write)
        try:
            diagnostic = os.read(diag_read, 4096).decode('ascii')
        finally:
            os.close(diag_read)
    assert injected == [fault.split('-')[0]]
    captured = capfd.readouterr()
    assert not captured.err
    if fault == 'write-short':
        assert writes == [writes[0], writes[0][len(writes[0]) // 2:]]
        assert captured.out.encode() == writes[0]
    elif fault == 'write-short-expiry':
        assert len(writes) == 1
        assert captured.out.encode() == writes[0][:len(writes[0]) // 2]
    elif fault == 'write-final-expiry':
        assert len(writes) == 1
        assert captured.out.encode() == writes[0]  # Full-looking JSON is not a successful process result.
    else:
        assert not captured.out
    if fault in ('write-short', 'write-final-expiry'):
        assert json.loads(captured.out)['state'] == 'VERIFIED_FILE_ONLY'
    assert diagnostic == (f'Friday entry refused: phase=release-verify reason={reason}\n' if reason else '')
    assert str(incoming) not in captured.out + diagnostic
    assert _tree(home.parent.parent) == before


def test_expired_dispatch_refusal_never_waits_on_a_full_stderr_pipe(monkeypatch):
    from scripts import friday_install as entry

    read_fd, write_fd = os.pipe()
    try:
        os.set_blocking(write_fd, False)
        size = fcntl.fcntl(write_fd, fcntl.F_GETPIPE_SZ)
        content = b'x' * size
        assert os.write(write_fd, content) == len(content)
        os.set_blocking(write_fd, True)
        with monkeypatch.context() as patch:
            patch.setattr(sys, 'stderr', SimpleNamespace(fileno=lambda: write_fd))
            entry._release_refusal('release-verify', 'release_budget_expired', 0)
        assert os.get_blocking(write_fd)
        assert os.read(read_fd, size) == content
    finally:
        os.close(write_fd)
        os.close(read_fd)


@pytest.mark.parametrize('phase', ('release-add', 'release-install', 'release-update'))
def test_effectful_cli_phases_have_no_fixture_authority(layout, cold_entry, phase):
    incoming, _, _, home = layout
    input_path = _write_json(incoming / 'unbound.json', {'schema': SCHEMA})
    before = _tree(home.parent.parent)
    result = _dispatch(cold_entry, phase, input_path)
    assert result.returncode == 2
    assert 'OFFLINE_ADMISSION_UNBOUND' in result.stderr
    assert not result.stdout
    assert _tree(home.parent.parent) == before


def _hold(layout):
    _, store, journal, home = layout
    return release.Lease(home, store, journal)


def _request(lease, pins, *, mode='FRESH_INSTALL', op='fixture-attempt', plugins=(PLUGIN,)):
    return {'op': op, 'instance': 'fixture-instance', 'mode': mode, 'release_id': pins[0],
            'manifest_sha256': pins[1], 'admission_sha256': pins[2],
            'preimage': release.preimage(lease, sorted(set(plugins)))}


def _operation(journal, op):
    return journal / 'operations' / op


def _journal(journal, op):
    return [_read_json(record) for record in sorted(_operation(journal, op).glob('[0-9]*.json'))]


def _events(journal, op):
    return [record['event'] for record in _journal(journal, op)]


def _assert_exclusive(path):
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        with pytest.raises(BlockingIOError):
            _FLOCK(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    finally:
        os.close(fd)


class _Evidence(release._FixtureEvidence):
    """Credential-free test double. No stopped backup, P0 or IC2 is created."""

    def __init__(self, journal, source=None, *, source_kind='TYPED_INSTALL', alter=None,
                 writers=('fixture-writer',), source_plugins=(PLUGIN,)):
        self.journal = journal
        self.pins = source
        self.source_kind = source_kind
        self.alter = alter
        self.writers = writers
        self.source_plugins = source_plugins
        self.approvals = []
        self.pre_quiesced = []
        self.observed = []
        self.targets = []
        self.preseal = []
        self.point = None
        self.op = None

    def approve(self, phase, challenge):
        events = _events(self.journal, self.op)
        self.approvals.append((phase, copy.deepcopy(challenge), events))
        _assert_exclusive(self.journal / 'admission.lock')
        if phase in ('copy', 'seal', 'admit') and self.pins is not None:
            assert 'STOPPED_SOURCE' in events
            _assert_exclusive(self.journal / 'writer.lock')
        return self.alter(phase, copy.deepcopy(challenge)) if self.alter else challenge

    def pre_quiesce(self, challenge):
        assert self.pins is not None, 'fresh install must not ask about pre-quiesce source'
        self.pre_quiesced.append((copy.deepcopy(challenge), _events(self.journal, self.op),
                                  (self.journal / 'start.permit').exists()))
        _assert_exclusive(self.journal / 'admission.lock')
        legacy = None
        if self.source_kind == 'LEGACY_SOURCE_BINDING':
            release_id, manifest_sha, declaration_sha = self.pins
            legacy = {'owner': 'fixture-owner', 'handoff_id': 'fixture-handoff', 'release_id': release_id,
                      'manifest_sha256': manifest_sha, 'declaration_sha256': declaration_sha,
                      'managed_plugins': sorted(self.source_plugins)}
        answer = {'writer_roster': list(self.writers), 'legacy': legacy}
        return self.alter('pre_quiesce', answer) if self.alter else answer

    def source(self, observation):
        assert self.pins is not None, 'fresh install must not ask about a source'
        release_id, manifest_sha, declaration_sha = self.pins
        self.observed.append(copy.deepcopy(observation))
        _assert_exclusive(self.journal / 'admission.lock')
        _assert_exclusive(self.journal / 'writer.lock')
        answer = {'kind': self.source_kind, 'release_id': release_id, 'manifest_sha256': manifest_sha,
                  'declaration_sha256': declaration_sha, 'current_generation': 'fixture-source-generation',
                  'historical_generation': None, 'historical_generation_discovered': False,
                  'writer_roster': list(self.writers), 'store_id': 'fixture-source-store'}
        return self.alter('source', answer) if self.alter else answer

    def target(self, challenge):
        assert self.pins is not None, 'fresh install must not ask about a qualified target generation'
        self.targets.append(copy.deepcopy(challenge))
        answer = {'kind': 'QUALIFIED_TARGET_DECLARATION', 'release_id': challenge['release_id'],
                  'manifest_sha256': challenge['manifest_sha256'],
                  'declaration_sha256': challenge['declaration_sha256'],
                  'generation': 'fixture-target-generation', 'store_id': 'fixture-target-store'}
        return self.alter('target', answer) if self.alter else answer

    def custody(self, preseal):
        assert self.pins is not None, 'fresh install must not request recovery custody'
        assert 'STOPPED_SOURCE' in _events(self.journal, self.op)
        _assert_exclusive(self.journal / 'admission.lock')
        _assert_exclusive(self.journal / 'writer.lock')
        self.preseal.append(copy.deepcopy(preseal))
        self.point = {'recovery_point_id': 'fixture-recovery-point', 'cut_id': preseal['cut_id']}
        for field in ('payload_manifest', 'manifest', 'archive', 'seal'):
            self.point[f'{field}_sha256'] = _sha(f'fixture-point:{field}'.encode())
        answer = {'p0_point': copy.deepcopy(self.point), 'edge': copy.deepcopy(preseal['compatibility_edge'])}
        return self.alter('custody', answer) if self.alter else answer


def _run(lease, request, evidence, *, fault=None):
    evidence.op = request['op']
    return release.execute(lease, request, evidence, fault=fault)


def _source_pins(path, pins):
    return pins[0], pins[1], _sha((path / LAYOUT['declaration_sha256']).read_bytes())


def _place_legacy(home, payload):
    _mkdir(home)
    shutil.copytree(payload / 'hermes-agent', home / 'hermes-agent')
    shutil.copytree(payload / 'plugins', home / 'plugins')
    shutil.copy2(payload / 'hermes-agent.source.json', home / 'hermes-agent.source.json')
    _write_json(home / 'FRIDAY-INSTALL.json', {'fixture_marker': 'legacy-evidence-only'})


def _fresh(layout, pins, op='fixture-fresh'):
    _, _, journal, _ = layout
    evidence = _Evidence(journal)
    with _hold(layout) as lease:
        result = _run(lease, _request(lease, pins, op=op), evidence)
        assert result['state'] == release.status(lease, op)['state'] == 'FILE_COMMITTED'
    assert not evidence.pre_quiesced and not evidence.observed and not evidence.targets and not evidence.preseal
    return result


def _update_pair(layout, *, kind='TYPED_INSTALL', target_plugins=(PLUGIN,)):
    incoming, store, _, home = layout
    first, first_pins = _artifact(incoming, 'incoming-first', 'fixture-r07', 'first')
    second, second_pins = _artifact(incoming, 'incoming-second', 'fixture-q81', 'second', plugins=target_plugins)
    _add(first, store, first_pins)
    _add(second, store, second_pins)
    if kind == 'TYPED_INSTALL':
        _fresh(layout, first_pins)
    else:
        _place_legacy(home, first)
    return _source_pins(first, first_pins), second_pins


def test_fresh_commit_uses_empty_admission_and_terminal_exact_readback(layout, cold_entry):
    incoming, store, journal, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    op = 'fixture-fresh'
    _fresh(layout, pins, op)

    events = _events(journal, op)
    assert events[0] == 'LIFECYCLE_INTENT'
    assert events[1] == 'PREPLACEMENT_INTENT'
    assert events[-2:] == ['COMMIT_COMPLETE', 'FINAL_READBACK']
    assert not any(event.startswith(('STOP_', 'P0_', 'START_PERMIT_')) for event in events)
    assert not (journal / 'start.permit').exists()
    assert not (home / 'FRIDAY-INSTALL.json').exists()
    assert not (home / f'.friday-retained-{op}').exists()
    assert (home / 'hermes-agent/native.txt').read_bytes() == b'native-first'
    assert (home / 'hermes-agent/empty-fixture-dir').is_dir()
    assert (home / 'plugins' / PLUGIN / 'plugin.txt').read_bytes() == b'plugin-first'
    assert (home / 'hermes-agent.source.json').read_bytes() == (path / 'hermes-agent.source.json').read_bytes()

    attempt = _operation(journal, op)
    receipt_raw = (attempt / 'receipt.json').read_bytes()
    seal_raw = (attempt / 'seal.json').read_bytes()
    assert pins[1].encode() in receipt_raw
    assert _sha(receipt_raw).encode() in seal_raw
    records = sorted(attempt.glob('[0-9]*.json'))
    terminal, after = [item.read_bytes() for item in records[-2:]]
    assert _sha(receipt_raw).encode() in terminal
    assert _sha(seal_raw).encode() in terminal
    assert _sha(terminal).encode() in after

    input_path = _write_json(incoming / 'status.json', {'schema': SCHEMA, 'home': str(home),
                              'store': str(store), 'journal': str(journal), 'op': op})
    before = _tree(home.parent.parent)
    cli = _dispatch(cold_entry, 'release-status', input_path)
    assert cli.returncode == 0, cli.stderr
    assert json.loads(cli.stdout)['state'] == 'FILE_COMMITTED'
    assert _tree(home.parent.parent) == before


@pytest.mark.parametrize('kind', ('TYPED_INSTALL', 'LEGACY_SOURCE_BINDING'))
def test_update_fences_source_preserves_stable_objects_and_retains_previous(layout, monkeypatch, kind):
    incoming, store, journal, home = layout
    first, first_pins = _artifact(incoming, 'incoming-first', 'fixture-r07', 'first')
    second, second_pins = _artifact(incoming, 'incoming-second', 'fixture-q81', 'second')
    _add(first, store, first_pins)
    _add(second, store, second_pins)
    if kind == 'TYPED_INSTALL':
        _fresh(layout, first_pins)
    else:
        _place_legacy(home, first)

    data = _write(_mkdir(home / 'stable-data') / 'state.bin', b'do not change this data')
    unrelated = _write(_mkdir(home / 'plugins/unmanaged') / 'plugin.txt', b'not managed by Friday')
    stable = [data, unrelated]
    if kind == 'LEGACY_SOURCE_BINDING':
        stable.append(home / 'FRIDAY-INSTALL.json')
    stable_before = [(_anchor(path), path.read_bytes()) for path in stable]
    old_roles = [home / 'hermes-agent/native.txt', home / 'hermes-agent/install-stamp.json',
                 home / 'plugins' / PLUGIN / 'plugin.txt', home / 'hermes-agent.source.json']
    old_inodes = [(path.name, path.stat().st_ino, path.read_bytes()) for path in old_roles]
    op = 'fixture-upgrade'
    permit = _write(journal / 'start.permit', b'fixture permit, no actual authority')
    evidence = _Evidence(journal, _source_pins(first, first_pins), source_kind=kind,
                         writers=('fixture-scheduler', 'fixture-writer'))
    lock_calls = []

    def trace_flock(fd, operation):
        info = os.fstat(fd)
        lock_calls.append((info.st_dev, info.st_ino, operation))
        return _FLOCK(fd, operation)

    lock_keys = [(_anchor(journal / name)[:2]) for name in ('admission.lock', 'writer.lock')]
    monkeypatch.setattr(fcntl, 'flock', trace_flock)
    with _hold(layout) as lease:
        request = _request(lease, second_pins, mode='EXISTING_UPGRADE', op=op)
        assert _run(lease, request, evidence)['state'] == 'FILE_COMMITTED'

    exclusive = [entry[:2] for entry in lock_calls if entry[-1] & fcntl.LOCK_EX]
    assert exclusive == lock_keys, 'handoff must neither drop nor reacquire an already held lock'
    events = _events(journal, op)
    required_order = ('LIFECYCLE_INTENT', 'START_PERMIT_INTENT', 'START_PERMIT_DONE',
                      'STOP_INTENT', 'STOP_DONE', 'STOPPED_SOURCE', 'P0_COPY_INTENT', 'P0_COPY_DONE',
                      'P0_SEAL_INTENT', 'P0_SEAL_DONE', 'PREPLACEMENT_INTENT', 'COMMIT_COMPLETE',
                      'FINAL_READBACK')
    positions = [events.index(name) for name in required_order]
    assert positions == sorted(set(positions))
    assert events.count('STOP_INTENT') == 1
    assert not permit.exists()
    assert evidence.observed and evidence.preseal
    assert len(evidence.pre_quiesced) == 1
    _, pre_quiesce_events, permit_present_at_admission = evidence.pre_quiesced[0]
    assert permit_present_at_admission and 'START_PERMIT_INTENT' not in pre_quiesce_events
    target_id, target_sha, target_declaration = _source_pins(second, second_pins)
    assert len(evidence.targets) == 1
    target = evidence.targets[0]
    assert (target['release_id'], target['manifest_sha256'], target['declaration_sha256']) == (
        target_id, target_sha, target_declaration)
    for phase in ('copy', 'seal', 'admit'):
        _, challenge, snapshot = next(entry for entry in evidence.approvals if entry[0] == phase)
        assert 'STOPPED_SOURCE' in snapshot
        assert 'PREPLACEMENT_INTENT' not in snapshot
        if phase in ('copy', 'seal'):
            assert challenge['cut_id'] == evidence.point['cut_id']
        if phase == 'seal':
            assert challenge['first_readback_sha256'] == challenge['second_readback_sha256']
    _, stop, stopped_events = next(entry for entry in evidence.approvals if entry[0] == 'stop')
    assert stop['permit_absent'] is True and stop['cut_id'] == evidence.point['cut_id']
    assert 'LIFECYCLE_INTENT' in stopped_events and 'START_PERMIT_DONE' in stopped_events
    details = {row['event']: row['details'] for row in _journal(journal, op)}
    assert details['LIFECYCLE_INTENT']['writer_roster'] == stop['writer_roster'] == list(evidence.writers)
    assert details['STOP_INTENT']['writer_roster'] == details['STOPPED_SOURCE']['roster'] == list(evidence.writers)
    source_id, source_sha, source_declaration = _source_pins(first, first_pins)
    expected_edge = {
        'operation': 'EXISTING_UPGRADE', 'op': op,
        'source': {'release_id': source_id, 'manifest_sha256': source_sha, 'declaration_sha256': source_declaration,
                   'store_id': 'fixture-source-store', 'generation': 'fixture-source-generation'},
        'target': {'release_id': target_id, 'manifest_sha256': target_sha, 'declaration_sha256': target_declaration,
                   'store_id': 'fixture-target-store', 'generation': 'fixture-target-generation'},
    }
    assert details['PREPLACEMENT_INTENT']['edge'] == evidence.preseal[0]['compatibility_edge'] == expected_edge
    for key, value in evidence.point.items():
        assert details['PREPLACEMENT_INTENT']['p0'][key] == value
    assert [(_anchor(path), path.read_bytes()) for path in stable] == stable_before
    for active, fixture in zip(old_roles, ('hermes-agent/native.txt', 'hermes-agent/install-stamp.json',
                                           f'plugins/{PLUGIN}/plugin.txt', 'hermes-agent.source.json')):
        assert active.read_bytes() == (second / fixture).read_bytes()
    retained = home / f'.friday-retained-{op}'
    for name, old_inode, old_bytes in old_inodes:
        assert any(path.stat().st_ino == old_inode and path.read_bytes() == old_bytes
                   for path in retained.rglob(name))
    if kind == 'TYPED_INSTALL':
        assert release.status_paths(home, store, journal, op)['state'] == 'FILE_COMMITTED'
        historical = release.status_paths(home, store, journal, 'fixture-fresh')
        assert historical['state'] == 'HISTORICAL_FILE_COMMITTED' and historical['reason'] == 'SUPERSEDED'
        assert historical['release_id'] == first_pins[0]


@pytest.mark.parametrize(('kind', 'occupied', 'remove_old'), (
    ('TYPED_INSTALL', True, False),
    ('LEGACY_SOURCE_BINDING', True, False),
    ('TYPED_INSTALL', False, False),
    ('TYPED_INSTALL', False, True),
    ('LEGACY_SOURCE_BINDING', False, True),
))
def test_target_only_children_must_be_absent_and_only_source_roles_retire(layout, kind, occupied, remove_old):
    _, store, journal, home = layout
    new = 'fixture-added'
    target_plugins = (new,) if remove_old else (PLUGIN, new)
    source, target = _update_pair(layout, kind=kind, target_plugins=target_plugins)
    added_path = home / 'plugins' / new / 'plugin.txt'
    old_path = home / 'plugins' / PLUGIN / 'plugin.txt'
    old_inode = old_path.stat().st_ino
    if occupied:
        _mkdir(added_path.parent)
        _write(added_path, b'unmanaged fixture bytes')
    before = _tree(home)
    op = 'fixture-role-roster'
    evidence = _Evidence(journal, source, source_kind=kind)
    with _hold(layout) as lease:
        request = _request(lease, target, mode='EXISTING_UPGRADE', op=op, plugins=(PLUGIN, new))
        if occupied:
            with pytest.raises(release.ReleaseError):
                _run(lease, request, evidence)
        else:
            assert _run(lease, request, evidence)['state'] == 'FILE_COMMITTED'
    events = _events(journal, op)
    retained = home / f'.friday-retained-{op}' / 'plugins'
    if occupied:
        assert _tree(home) == before
        assert added_path.read_bytes() == b'unmanaged fixture bytes'
        assert 'PREPLACEMENT_INTENT' not in events
        assert 'RETIRE_ROLE_INTENT' not in events and 'PLACE_ROLE_INTENT' not in events
        assert not retained.exists()
        return
    assert added_path.read_bytes() == b'plugin-second'
    assert not (retained / new).exists()
    old_retained = retained / PLUGIN / 'plugin.txt'
    assert old_retained.read_bytes() == b'plugin-first' and old_retained.stat().st_ino == old_inode
    assert old_path.exists() is not remove_old
    assert release.status_paths(home, store, journal, op)['state'] == 'FILE_COMMITTED'


@pytest.mark.parametrize('defect', ('stage_tail', 'unexpected_retained'))
def test_predecessor_placement_evidence_must_match_before_update_admission(layout, defect):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    predecessor = 'fixture-fresh'
    if defect == 'stage_tail':
        _write(home / f'.friday-stage-{predecessor}' / 'foreign.txt', b'foreign fixture bytes')
    else:
        _mkdir(home / f'.friday-retained-{predecessor}')
    assert release.status_paths(home, store, journal, predecessor)['state'] == 'HOLD_UNKNOWN'
    _write(journal / 'start.permit', b'fixture permit, no actual authority')
    before = _tree(home.parent.parent)
    op = 'fixture-bad-predecessor'
    evidence = _Evidence(journal, source)
    with _hold(layout) as lease, pytest.raises(release.ReleaseError):
        _run(lease, _request(lease, target, mode='EXISTING_UPGRADE', op=op), evidence)
    assert _tree(home.parent.parent) == before
    assert not _events(journal, op)
    assert not evidence.approvals and not evidence.observed and not evidence.preseal


@pytest.mark.parametrize('stopped', (('fixture-writer', 'fixture-replacement'), ('fixture-writer',)),
                         ids=('changed-roster', 'incomplete-roster'))
def test_stopped_roster_must_match_the_pre_quiesce_complete_roster(layout, stopped):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    op = 'fixture-roster-refusal'
    _write(journal / 'start.permit', b'fixture permit, no actual authority')
    before = _tree(home)

    def alter(phase, answer):
        if phase == 'source':
            answer['writer_roster'] = list(stopped)
        return answer

    writers = ('fixture-scheduler', 'fixture-writer')
    evidence = _Evidence(journal, source, writers=writers, alter=alter)
    with _hold(layout) as lease, pytest.raises(release.ReleaseError):
        _run(lease, _request(lease, target, mode='EXISTING_UPGRADE', op=op), evidence)
    assert _tree(home) == before
    assert evidence.observed and not evidence.preseal
    details = {row['event']: row['details'] for row in _journal(journal, op)}
    assert details['LIFECYCLE_INTENT']['writer_roster'] == details['STOP_INTENT']['writer_roster'] == list(writers)
    assert 'STOP_DONE' in details and 'STOPPED_SOURCE' not in details and 'PREPLACEMENT_INTENT' not in details
    assert not (journal / 'start.permit').exists()
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'


@pytest.mark.parametrize(('endpoint', 'field', 'mismatch'), (
    (None, 'operation', 'FRESH_INSTALL'),
    (None, 'op', 'another-attempt'),
    ('source', 'release_id', 'fixture-other-release'),
    ('source', 'store_id', 'fixture-other-store'),
    ('target', 'manifest_sha256', _sha(b'other fixture manifest')),
    ('target', 'declaration_sha256', _sha(b'other fixture declaration, same generation')),
    ('target', 'store_id', 'fixture-other-store'),
))
def test_custody_edge_refuses_a_mismatched_pin_even_with_same_generations(layout, endpoint, field, mismatch):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    op = 'fixture-edge-refusal'
    before = _tree(home)

    def alter(phase, answer):
        if phase == 'custody':
            edge = answer['edge']
            selected = edge if endpoint is None else edge[endpoint]
            assert selected[field] != mismatch
            selected[field] = mismatch
        return answer

    evidence = _Evidence(journal, source, alter=alter)
    with _hold(layout) as lease, pytest.raises(release.ReleaseError, match='DIRECTIONAL_EDGE_UNBOUND'):
        _run(lease, _request(lease, target, mode='EXISTING_UPGRADE', op=op), evidence)
    assert evidence.preseal and evidence.preseal[0]['compatibility_edge']['target']['generation'] == 'fixture-target-generation'
    assert _events(journal, op)[-1] == 'P0_SEAL_INTENT'
    assert _tree(home) == before
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'


@pytest.mark.parametrize(('defect', 'last_gate'), (
    ('wrong_admitted_archive', 'P0_SEAL_DONE'),
    ('missing_current_generation', 'STOP_DONE'),
    ('wrong_target_edge', 'P0_SEAL_INTENT'),
    ('marker_as_committed', 'STOP_DONE'),
    ('source_cut_drift', 'P0_COPY_INTENT'),
))
def test_existing_source_and_p0_must_join_before_any_placement(layout, defect, last_gate):
    incoming, store, journal, home = layout
    first, first_pins = _artifact(incoming, 'incoming-first', 'fixture-r07', 'first')
    second, second_pins = _artifact(incoming, 'incoming-second', 'fixture-q81', 'second')
    _add(first, store, first_pins)
    _add(second, store, second_pins)
    _place_legacy(home, first)
    op = 'fixture-divergent-admit'
    expected_home = _tree(home)
    marker = home / 'FRIDAY-INSTALL.json'
    marker_before = (_anchor(marker), marker.read_bytes())

    def failed_join(phase, challenge):
        nonlocal expected_home
        if defect == 'wrong_admitted_archive' and phase == 'admit':
            # Exact point name but different admitted archive digest.
            challenge['p0']['archive_sha256'] = _sha(b'wrong synthetic archive')
        elif defect == 'missing_current_generation' and phase == 'source':
            challenge['current_generation'] = None
        elif defect == 'wrong_target_edge' and phase == 'custody':
            challenge['edge']['target']['generation'] = 'another-target-generation'
        elif defect == 'marker_as_committed' and phase == 'source':
            challenge['kind'] = 'TYPED_INSTALL'
        elif defect == 'source_cut_drift' and phase == 'copy':
            # Inject drift after the staged readback while copying the same cut.
            _write(home / 'hermes-agent/native.txt', b'externally changed fixture source')
            expected_home = _tree(home)
        return challenge

    evidence = _Evidence(journal, _source_pins(first, first_pins),
                         source_kind='LEGACY_SOURCE_BINDING', alter=failed_join)
    with _hold(layout) as lease:
        with pytest.raises(release.ReleaseError):
            _run(lease, _request(lease, second_pins, mode='EXISTING_UPGRADE', op=op), evidence)
    assert _events(journal, op)[-1] == last_gate
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'
    assert _tree(home) == expected_home
    assert (_anchor(marker), marker.read_bytes()) == marker_before


@pytest.mark.parametrize(('mutation', 'changed_role'), (
    ('none', None), ('source-roster', 'source'), ('target-store', 'target'),
    ('custody-archive', 'custody'), ('changed-j1', 'custody'),
))
def test_provider_owned_replies_cannot_change_validated_staged_or_terminal_evidence(layout, mutation, changed_role):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    op = 'fixture-detached-evidence'
    before = _tree(home)
    retained_replies = {}
    original_replies = {}
    changed = []
    changed_archive = _sha(b'later fixture evidence')

    def alter(phase, answer):
        if phase in ('source', 'target', 'custody'):
            retained_replies[phase] = answer
            original_replies[phase] = copy.deepcopy(answer)
        if mutation == 'source-roster' and phase == 'copy':
            retained_replies['source']['writer_roster'].append('late-fixture-writer')
            changed.append('source')
        if mutation == 'target-store' and phase == 'seal':
            retained_replies['target']['store_id'] = 'late-fixture-store'
            changed.append('target')
        if mutation in ('custody-archive', 'changed-j1') and phase == 'admit':
            retained_replies['custody']['p0_point']['archive_sha256'] = changed_archive
            changed.append('custody')
            if mutation == 'changed-j1':
                # Returning a changed digest is different from changing a previous provider-owned object.
                answer['p0']['archive_sha256'] = changed_archive
        return answer

    evidence = _Evidence(journal, source, alter=alter)
    with _hold(layout) as lease:
        request = _request(lease, target, mode='EXISTING_UPGRADE', op=op)
        if mutation == 'changed-j1':
            with pytest.raises(release.ReleaseError, match='ADMIT_EVIDENCE_UNBOUND'):
                _run(lease, request, evidence)
        else:
            result = _run(lease, request, evidence)

    rows = _journal(journal, op)
    details = {row['event']: row['details'] for row in rows}
    assert changed == ([changed_role] if changed_role else [])
    for role in changed:
        assert retained_replies[role] != original_replies[role]
    staged = details['STOPPED_SOURCE']
    assert staged['source'] == original_replies['source']
    assert staged['roster'] == details['STOP_INTENT']['writer_roster'] == original_replies['source']['writer_roster']
    assert details['P0_COPY_INTENT'] == staged
    assert details['P0_COPY_DONE']['staged_sha256'] == _sha(release.encoded(staged))
    binding = {**staged, 'second_readback_sha256': staged['first_readback_sha256'],
               'kind': staged['source']['kind'], 'historical_marker_is_evidence_only': False}
    binding_sha = _sha(release.encoded(binding))
    p0_done = details['P0_SEAL_DONE']
    assert details['P0_SEAL_INTENT']['binding_sha256'] == p0_done['binding_sha256'] == binding_sha
    assert p0_done['p0'] == original_replies['custody']
    approved = next(challenge for phase, challenge, _ in evidence.approvals if phase == 'admit')
    assert approved['p0'] == p0_done['p0']['p0_point']
    assert approved['edge'] == p0_done['p0']['edge'] == evidence.preseal[0]['compatibility_edge']
    assert approved['edge']['target']['store_id'] == original_replies['target']['store_id']
    assert approved['target_qualified_observation_sha256'] == _sha(release.encoded(original_replies['target']))
    assert approved['source_binding_sha256'] == binding_sha
    status = release.status_paths(home, store, journal, op)
    if mutation == 'changed-j1':
        assert rows[-1]['event'] == 'P0_SEAL_DONE'
        assert _tree(home) == before and status['state'] == 'HOLD_UNKNOWN'
    else:
        assert details['PREPLACEMENT_INTENT'] == approved
        assert rows[-2]['event'] == 'COMMIT_COMPLETE' and rows[-1]['event'] == 'FINAL_READBACK'
        receipt_raw = (_operation(journal, op) / 'receipt.json').read_bytes()
        assert json.loads(receipt_raw)['decision_sha256'] == _sha(release.encoded(approved))
        assert details['COMMIT_COMPLETE']['receipt_sha256'] == result['receipt_sha256'] == _sha(receipt_raw)
        assert result == status and status['state'] == 'FILE_COMMITTED'


@pytest.mark.parametrize('which', ('serialized_lock', 'serialized_evidence', 'competing_writer'))
def test_forged_or_unheld_lock_authority_cannot_place(layout, which):
    incoming, store, journal, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    evidence = _Evidence(journal)
    if which == 'competing_writer':
        fd = os.open(journal / 'writer.lock', os.O_RDWR | os.O_CLOEXEC)
        try:
            _FLOCK(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with pytest.raises(release.ReleaseError):
                with _hold(layout) as lease:
                    _run(lease, _request(lease, pins), evidence)
        finally:
            os.close(fd)
    else:
        with _hold(layout) as lease:
            request = _request(lease, pins)
            with pytest.raises(release.ReleaseError):
                if which == 'serialized_lock':
                    fake_lease = {'home': str(home), 'store': str(store), 'journal': str(journal),
                                  'admission': 'HELD', 'writer': 'HELD'}
                    _run(fake_lease, request, evidence)
                else:
                    release.execute(lease, request, {'begin': 'ALLOW', 'admit': 'ALLOW'})
    assert not home.exists()
    assert not list((journal / 'operations').iterdir())


@pytest.mark.parametrize(('cut', 'slot', 'lock_name', 'new_mode'), (
    ('admit', '_writer', 'writer.lock', fcntl.LOCK_SH | fcntl.LOCK_NB),
    ('admit', '_admission', 'admission.lock', fcntl.LOCK_UN),
    ('before_terminal_j', '_writer', 'writer.lock', fcntl.LOCK_UN),
    ('before_terminal_j', '_admission', 'admission.lock', fcntl.LOCK_SH | fcntl.LOCK_NB),
), ids=('writer-downgrade-j1', 'admission-loss-j1', 'writer-loss-terminal', 'admission-downgrade-terminal'))
def test_original_exclusive_lock_loss_refuses_without_reacquire_or_replay(layout, cut, slot, lock_name, new_mode):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    op = 'fixture-lock-loss'
    before_home = _tree(home)
    captured = []

    def lose_custody():
        _assert_exclusive(journal / lock_name)
        _FLOCK(getattr(lease, slot), new_mode)
        fd = os.open(journal / lock_name, os.O_RDONLY | os.O_CLOEXEC)
        try:
            # A shared contender can now enter, so the original fd no longer holds EX.
            _FLOCK(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        finally:
            os.close(fd)
        captured.append(_tree(home.parent.parent))

    def alter(phase, answer):
        if cut == phase == 'admit':
            lose_custody()
        return answer

    def fault(phase):
        if cut == phase == 'before_terminal_j':
            lose_custody()

    with _hold(layout) as lease:
        request = _request(lease, target, mode='EXISTING_UPGRADE', op=op)
        with pytest.raises(release.ReleaseError):
            _run(lease, request, _Evidence(journal, source, alter=alter), fault=fault)
        fd = os.open(journal / lock_name, os.O_RDONLY | os.O_CLOEXEC)
        try:
            _FLOCK(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        finally:
            os.close(fd)
    assert captured == [_tree(home.parent.parent)]
    events = _events(journal, op)
    assert 'COMMIT_COMPLETE' not in events and 'FINAL_READBACK' not in events
    if cut == 'admit':
        assert 'PREPLACEMENT_INTENT' not in events and _tree(home) == before_home
    else:
        assert events[-1] == 'SEAL_DONE'
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'
    for candidate in (op, 'fixture-lock-followup'):
        with _hold(layout) as retry, pytest.raises(release.ReleaseError):
            _run(retry, dict(request, op=candidate), _Evidence(journal, source))
    assert _tree(home.parent.parent) == captured[0]


@pytest.mark.parametrize(('slot', 'lock_name'), (
    ('_writer', 'writer.lock'), ('_admission', 'admission.lock'),
), ids=('writer', 'admission'))
def test_reused_lock_fd_cannot_substitute_a_new_exclusive_description(layout, slot, lock_name):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    op = 'fixture-lock-fd-reuse'
    before_home = _tree(home)
    lock_path = journal / lock_name
    reused = None
    alias = None

    def replace_before_admit(phase, answer):
        nonlocal reused, alias
        if phase != 'admit':
            return answer
        fd = getattr(lease, slot)
        _assert_exclusive(lock_path)
        alias = os.dup(fd)
        _FLOCK(alias, fcntl.LOCK_UN)
        os.close(fd)
        foreign = os.open(lock_path, os.O_RDONLY | os.O_CLOEXEC)
        if foreign != fd:
            try:
                os.dup2(foreign, fd, inheritable=False)
            finally:
                os.close(foreign)
        reused = fd
        _FLOCK(reused, fcntl.LOCK_EX | fcntl.LOCK_NB)
        release._prove_exclusive_flock(reused, owner=os.getpid(), identity=lease._lock_ids[lock_name],
                                       deadline=lease.deadline)
        return answer

    try:
        with _hold(layout) as lease:
            request = _request(lease, target, mode='EXISTING_UPGRADE', op=op)
            evidence = _Evidence(journal, source, alter=replace_before_admit)
            with pytest.raises(release.ReleaseError):
                _run(lease, request, evidence)
            assert reused is not None
        # Lease cleanup owns its original OFD, not the unrelated replacement at the reused number.
        assert os.fstat(reused).st_ino == lock_path.stat().st_ino
        _assert_exclusive(lock_path)
    finally:
        if reused is not None:
            try:
                os.close(reused)
            except OSError as exc:
                if exc.errno != errno.EBADF:
                    raise
        if alias is not None:
            os.close(alias)

    assert _events(journal, op)[-1] == 'P0_SEAL_DONE'
    assert _tree(home) == before_home
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'
    partial = _tree(home.parent.parent)
    for candidate in (op, 'fixture-fd-reuse-followup'):
        with _hold(layout) as retry, pytest.raises(release.ReleaseError):
            _run(retry, dict(request, op=candidate), _Evidence(journal, source))
    assert _tree(home.parent.parent) == partial


@pytest.mark.parametrize('mutation', ('endpoint', 'parent'))
def test_fresh_cas_rejects_live_drift_before_any_placement(layout, mutation):
    incoming, store, journal, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    with _hold(layout) as lease:
        request = _request(lease, pins)
        assert request['preimage']
        if mutation == 'endpoint':
            _write(_mkdir(home) / 'foreign.txt', b'not installer-owned')
        else:
            home.parent.rename(home.parent.with_name('original-parent'))
            _mkdir(home.parent)
        before = _tree(home.parent.parent)
        with pytest.raises(release.ReleaseError):
            _run(lease, request, _Evidence(journal))
        assert _tree(home.parent.parent) == before


@pytest.mark.parametrize('foreign_kind', ('stage_tail', 'late_live_marker'))
def test_first_rename_rechecks_full_stage_roster_and_live_cas(layout, foreign_kind):
    incoming, store, journal, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    op = 'fixture-late-drift'
    foreign = (home / f'.friday-stage-{op}' / 'plugins' / 'unclaimed-tail'
               if foreign_kind == 'stage_tail' else home / 'FRIDAY-INSTALL.json')
    injected = []

    def drift(phase):
        if phase == 'before_first_rename':
            _write(foreign, b'foreign fixture bytes')
            injected.append(_anchor(foreign))

    with _hold(layout) as lease:
        with pytest.raises(release.ReleaseError):
            _run(lease, _request(lease, pins, op=op), _Evidence(journal), fault=drift)
    assert injected == [_anchor(foreign)]
    assert foreign.read_bytes() == b'foreign fixture bytes'
    assert not (home / 'hermes-agent').exists()
    assert not (home / 'hermes-agent.source.json').exists()
    assert 'PLACE_ROLE_DONE' not in _events(journal, op)
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'


class _Cut(RuntimeError):
    pass


@pytest.mark.parametrize(('cut', 'receipt_exists', 'seal_exists'), (
    ('before_first_rename', False, False),
    ('receipt_before_seal', True, False),
    ('seal_before_parent_fsync', True, True),
    ('before_terminal_j', True, True),
    ('before_final_readback', True, True),
))
def test_fresh_fault_cuts_are_read_only_and_cannot_reuse_empty(layout, cut, receipt_exists, seal_exists):
    incoming, store, journal, home = layout
    path, pins = _artifact(incoming, 'candidate', 'fixture-r07', 'first')
    _add(path, store, pins)
    op = 'fixture-interrupted'
    reached = []

    def interrupt(phase):
        reached.append(phase)
        if phase == cut:
            raise _Cut(phase)

    with _hold(layout) as lease:
        request = _request(lease, pins, op=op)
        with pytest.raises(_Cut, match=cut):
            _run(lease, request, _Evidence(journal), fault=interrupt)
    assert reached.count(cut) == 1

    attempt = _operation(journal, op)
    assert (attempt / 'receipt.json').exists() is receipt_exists
    assert (attempt / 'seal.json').exists() is seal_exists
    events = _events(journal, op)
    assert events[:2] == ['LIFECYCLE_INTENT', 'PREPLACEMENT_INTENT']
    if cut == 'before_first_rename':
        assert not (home / 'hermes-agent').exists()
    if cut in ('before_first_rename', 'receipt_before_seal', 'seal_before_parent_fsync', 'before_terminal_j'):
        assert 'COMMIT_COMPLETE' not in events
    assert 'FINAL_READBACK' not in events

    snapshot = _tree(home.parent.parent)
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'
    with _hold(layout) as lease:
        with pytest.raises(release.ReleaseError):
            _run(lease, request, _Evidence(journal))
        another_attempt = dict(request, op='fixture-not-the-same-op')
        with pytest.raises(release.ReleaseError):
            _run(lease, another_attempt, _Evidence(journal))
    assert _tree(home.parent.parent) == snapshot


@pytest.mark.parametrize('kind', ('TYPED_INSTALL', 'LEGACY_SOURCE_BINDING'))
def test_cut_after_permit_removal_cannot_replay_or_authorize_j1(layout, cold_entry, kind):
    incoming, store, journal, home = layout
    source, second_pins = _update_pair(layout, kind=kind)
    predecessor = 'fixture-fresh'
    if kind == 'TYPED_INSTALL':
        assert release.status_paths(home, store, journal, predecessor)['state'] == 'FILE_COMMITTED'
    initial_home = _tree(home)
    permit = _write(journal / 'start.permit', b'fixture permit, no actual authority')
    op = 'fixture-interrupted-upgrade'
    evidence = _Evidence(journal, source, source_kind=kind)

    def interrupt(phase):
        if phase == 'after_permit_removal':
            raise _Cut(phase)

    with _hold(layout) as lease:
        request = _request(lease, second_pins, mode='EXISTING_UPGRADE', op=op)
        with pytest.raises(_Cut, match='after_permit_removal'):
            _run(lease, request, evidence, fault=interrupt)
    assert not permit.exists()
    events = _events(journal, op)
    assert events[:2] == ['LIFECYCLE_INTENT', 'START_PERMIT_INTENT']
    assert not any(event in events for event in ('STOP_INTENT', 'STOPPED_SOURCE', 'PREPLACEMENT_INTENT'))
    assert _tree(home) == initial_home
    assert not evidence.observed and not evidence.preseal

    input_path = _write_json(incoming / 'status.json', {'schema': SCHEMA, 'home': str(home),
                             'store': str(store), 'journal': str(journal), 'op': predecessor})
    snapshot = _tree(home.parent.parent)
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'
    if kind == 'TYPED_INSTALL':
        before = release.status_paths(home, store, journal, predecessor)
        assert before['state'] == 'HISTORICAL_FILE_COMMITTED' and before['reason'] == 'UNRESOLVED_SUCCESSOR'
        assert before['release_id'] == source[0]
        cli = _dispatch(cold_entry, 'release-status', input_path)
        assert cli.returncode == 2 and not cli.stdout and json.loads(cli.stderr) == before
    for candidate in (op, 'fixture-not-a-replay'):
        with _hold(layout) as lease, pytest.raises(release.ReleaseError):
            _run(lease, dict(request, op=candidate), _Evidence(journal, source, source_kind=kind))
    assert _tree(home.parent.parent) == snapshot


def test_current_readback_rechecks_the_journal_scope(layout, monkeypatch):
    _, store, journal, home = layout
    _update_pair(layout)
    after_external_change = []
    verify = release.verify_artifact

    def verify_and_interrupt(*args, **kwargs):
        verified = verify(*args, **kwargs)
        if not after_external_change:
            _mkdir(_operation(journal, 'fixture-new-incomplete-op'))
            after_external_change.append(_tree(home.parent.parent))
        return verified

    monkeypatch.setattr(release, 'verify_artifact', verify_and_interrupt)
    observed = release.status_paths(home, store, journal, 'fixture-fresh')
    assert after_external_change == [_tree(home.parent.parent)]
    assert observed['state'] != 'FILE_COMMITTED'


def test_current_readback_refuses_catalog_growth_inside_final_scan(layout, monkeypatch):
    _, store, journal, home = layout
    _update_pair(layout)
    operations = journal / 'operations'
    identity = _anchor(operations)[:2]
    original = release._closed_list
    scans = []

    def list_then_add(fd, maximum):
        names = original(fd, maximum)
        st = os.fstat(fd)
        if (st.st_dev, st.st_ino) == identity:
            scans.append(tuple(names))
            if len(scans) == 2:
                _mkdir(operations / 'fixture-new-incomplete-op')
        return names

    monkeypatch.setattr(release, '_closed_list', list_then_add)
    observed = release.status_paths(home, store, journal, 'fixture-fresh')
    assert scans == [('fixture-fresh',), ('fixture-fresh',)]
    assert observed['state'] == 'HOLD_UNKNOWN'
    assert (operations / 'fixture-new-incomplete-op').is_dir()


@pytest.mark.parametrize('drift', ('permit', 'managed-role', 'catalog', 'prior-operation'))
def test_current_readback_refuses_late_drift_across_physical_and_journal_proofs(layout, monkeypatch, drift):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    op = 'fixture-fresh'
    if drift == 'prior-operation':
        op = 'fixture-current-successor'
        with _hold(layout) as lease:
            request = _request(lease, target, mode='EXISTING_UPGRADE', op=op)
            assert _run(lease, request, _Evidence(journal, source))['state'] == 'FILE_COMMITTED'
        assert release.status_paths(home, store, journal, 'fixture-fresh')['state'] == 'HISTORICAL_FILE_COMMITTED'
    assert release.status_paths(home, store, journal, op)['state'] == 'FILE_COMMITTED'
    history = release._history
    file_state = release._file_state
    history_reads = []
    physical_reads = []
    altered_tree = []

    def publish_drift():
        if drift == 'permit':
            _write(journal / 'start.permit', b'fixture permit after physical proof')
        elif drift == 'managed-role':
            leaf = home / 'plugins' / PLUGIN / 'plugin.txt'
            assert leaf.read_bytes() == b'plugin-first'
            _write(leaf, b'plugin-FIRST')  # Same inode and size, no directory-entry update.
        elif drift == 'catalog':
            _mkdir(_operation(journal, 'fixture-invalid-catalog!'))
        else:
            # Mutate a scanned operation but leave the catalog and requested operation alone.
            _write(_operation(journal, 'fixture-fresh') / 'stray.txt', b'late prior journal member')
        altered_tree.append(_tree(home.parent.parent))

    def read_history_then_mutate(*args, **kwargs):
        out = history(*args, **kwargs)
        history_reads.append(True)
        if len(history_reads) == 2 and drift != 'catalog':
            publish_drift()
        return out

    def read_inventory_then_mutate(*args, **kwargs):
        out = file_state(*args, **kwargs)
        physical_reads.append(True)
        if len(physical_reads) == 2 and drift == 'catalog':
            publish_drift()
        return out

    with monkeypatch.context() as patch:
        patch.setattr(release, '_history', read_history_then_mutate)
        patch.setattr(release, '_file_state', read_inventory_then_mutate)
        observed = release.status_paths(home, store, journal, op)
    fresh = release.status_paths(home, store, journal, op)
    assert altered_tree == [_tree(home.parent.parent)]
    assert observed['state'] == fresh['state'] == 'HOLD_UNKNOWN'


def test_current_and_prior_journal_readback_keeps_the_original_deadline(layout, monkeypatch):
    _, store, journal, home = layout
    source, target = _update_pair(layout)
    before = _tree(home.parent.parent)
    clock = [100.0]
    monkeypatch.setattr(release, 'time', SimpleNamespace(monotonic=lambda: clock[0]))
    read_at = release.read_at
    reads = []

    def expiry(parent, name, *args, deadline=None, **kwargs):
        if name == '0001.json':
            reads.append(deadline)
            assert deadline is not None
            clock[0] = deadline + 1
        return read_at(parent, name, *args, deadline=deadline, **kwargs)

    monkeypatch.setattr(release, 'read_at', expiry)
    status_deadline = 105.0
    assert release.status_paths(home, store, journal, 'fixture-fresh', deadline=status_deadline)['state'] == 'HOLD_UNKNOWN'
    clock[0] = 100.0
    with _hold(layout) as lease:
        request = _request(lease, target, mode='EXISTING_UPGRADE', op='fixture-expired-prior-scan')
        with pytest.raises(release.ReleaseError):
            _run(lease, request, _Evidence(journal, source))
        assert reads == [status_deadline, lease.deadline]
    assert _tree(home.parent.parent) == before


def test_journal_rejects_an_aggregate_that_exceeds_the_bound_even_when_each_record_fits(layout, monkeypatch):
    _, store, journal, home = layout
    _update_pair(layout)
    op = 'fixture-fresh'
    sizes = [item.stat().st_size for item in _operation(journal, op).glob('[0-9]*.json')]
    per_record = max(sizes)
    assert per_record < sum(sizes)
    before = _tree(home.parent.parent)
    monkeypatch.setattr(release, '_J_AGG_LIMIT', per_record)
    assert release.status_paths(home, store, journal, op)['state'] == 'HOLD_UNKNOWN'
    assert _tree(home.parent.parent) == before
