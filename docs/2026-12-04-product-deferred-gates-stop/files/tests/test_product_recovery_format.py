import copy
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
from types import SimpleNamespace

import pytest

from scripts import friday_recovery_format as fmt


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identities(number=1):
    return {
        'recovery_point_id': f'rp-00000000-0000-4000-8000-{number:012d}',
        'backup_operation_id': f'backup-00000000-0000-4000-8000-{number + 100:012d}',
        'source_cut_id': f'cut-{number}',
    }


def make_root(tmp_path, name='global', role_kind='GLOBAL', marker=b''):
    root = tmp_path / name
    root.mkdir(mode=0o700, parents=True)
    for relative in ('cache', 'cache/empty', 'workspaces', 'history'):
        (root / relative).mkdir(mode=0o700)
    files = {
        'state.db': b'synthetic-main' + marker,
        'state.db-wal': b'',
        'state.db-shm': b'synthetic-shm' + marker,
        'workspaces/document.txt': b'credential-free-document' + marker,
        'history/current.json': b'{"synthetic":true}',
    }
    for relative, data in files.items():
        (root / relative).write_bytes(data)
        (root / relative).chmod(0o600)
    return {'role_id': name, 'role_kind': role_kind, 'source_path': str(root), 'target_role': name}


def make_payload(tmp_path, *, roots=None, number=1, point_kind='P0', parent_p0=None, absences=None):
    if roots is None:
        roots = [make_root(tmp_path)]
    ids = identities(number)
    return fmt.inventory_roots(
        roots, **ids, point_kind=point_kind, parent_p0=parent_p0,
        required_absences=absences if absences is not None else [
            {'role_id': roots[0]['role_id'], 'path': 'state.db-journal',
             'absence_class': 'SQLITE_SIDECAR'},
            {'role_id': roots[0]['role_id'], 'path': 'transient.sock',
             'absence_class': 'TRANSIENT_RUNTIME'},
        ], source_observations={'synthetic_lifecycle_test_double': True})


def observed_bytes(payload):
    return fmt.strict_json_bytes({
        'recovery_point_id': payload['recovery_point_id'],
        'backup_operation_id': payload['backup_operation_id'],
        'payload_manifest_sha256': digest(fmt.strict_json_bytes(payload)),
        'synthetic_metadata_test_double': True,
    })


def runtime_bytes():
    return fmt.strict_json_bytes({'synthetic_install_receipt_test_double': True})


def final_facts(payload):
    return {
        'semantic_contract_sha256': '33' * 32,
        'source_cut': {
            'cut_id': payload['source_cut_id'], 'cut_sha256': digest(b'synthetic-cut'),
            'point_kind': payload['point_kind'], 'stopped_at': 'synthetic-time',
            'source_live_observation_sha256': '66' * 32,
            'writer_exclusion_sha256': '77' * 32,
        },
        'release_selection': {
            'current': {'release_id': '11' * 32, 'manifest_sha256': '22' * 32},
            'previous': None, 'journal_referenced': [],
        },
        'logical_data': {
            'cohort_descriptor_sha256': '44' * 32,
            'generation_declaration_sha256': '55' * 32,
        },
        'protected_roles': [],
        'historical_live': {
            'current_sha256': None, 'journal_tree_sha256': None, 'CAS_sha256': None,
            'absence_reason': 'synthetic-format-only',
        },
    }


def make_bundle(tmp_path, *, name='bundle', payload=None):
    if payload is None:
        payload = make_payload(tmp_path)
    bundle = tmp_path / name
    bundle.mkdir(mode=0o700)
    observed = observed_bytes(payload)
    runtime = runtime_bytes()
    result = fmt.write_bundle(bundle, payload, observed, runtime, **final_facts(payload))
    return {'bundle': bundle, 'payload': payload, 'observed': observed,
            'runtime': runtime, 'result': result}


def update_seal(bundle):
    archive = bundle / 'archive.tar'
    seal_path = bundle / 'seal.json'
    seal = json.loads(seal_path.read_bytes())
    seal['archive_sha256'] = digest(archive.read_bytes())
    seal['archive_bytes'] = archive.stat().st_size
    seal_path.write_bytes(fmt.strict_json_bytes(seal))


def rewrite_archive(bundle, transform, *, reseal=True):
    source = bundle / 'archive.tar'
    temporary = bundle / 'archive.next'
    members = []
    with tarfile.open(source, 'r:') as archive:
        for member in archive:
            data = archive.extractfile(member).read() if member.isreg() else None
            members.append((member, data))
    members = transform(members)
    with temporary.open('wb', buffering=0) as raw:
        with tarfile.open(fileobj=raw, mode='w|', format=tarfile.PAX_FORMAT) as archive:
            for member, data in members:
                archive.addfile(member, io.BytesIO(data) if member.isreg() else None)
    os.replace(temporary, source)
    source.chmod(0o600)
    if reseal:
        update_seal(bundle)


def extra_member(name, data=b'extra', kind=tarfile.REGTYPE):
    member = tarfile.TarInfo(name)
    member.type = kind
    member.size = len(data) if kind == tarfile.REGTYPE else 0
    member.mode = 0o600
    member.uid = os.getuid()
    member.gid = os.getgid()
    member.pax_headers = {'FRIDAY.mtime_ns': '0'}
    if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE):
        member.linkname = 'target'
    return member, data


def test_round_trip_inventory_absences_empty_dirs_and_acyclic_seal(tmp_path):
    saved = make_bundle(tmp_path)
    result = saved['result']
    assert result['outcome'] == 'VERIFIED_RETRIEVABLE'
    assert result['credit'] == 'FORMAT_ONLY_NO_OPERATIONAL_P0_P1'
    assert fmt.verify_bundle(saved['bundle']) == result
    entries = {(row['role_id'], row['path']): row for row in saved['payload']['entries']}
    assert entries['global', 'state.db-wal']['presence'] == 'PRESENT_EMPTY'
    assert entries['global', 'state.db-shm']['presence'] == 'PRESENT_POPULATED'
    assert entries['global', 'cache/empty']['entry_kind'] == 'directory'
    assert entries['global', 'cache/empty']['presence'] == 'PRESENT_EMPTY'
    assert entries['global', 'cache']['presence'] == 'PRESENT_POPULATED'
    assert {row['path'] for row in saved['payload']['absences']} == {'state.db-journal', 'transient.sock'}
    with tarfile.open(saved['bundle'] / 'archive.tar', 'r:') as archive:
        names = set(archive.getnames())
    assert 'seal.json' not in names
    assert 'payload/global/cache/empty' in names
    assert set(fmt.JSON_NAMES) <= names


def test_role_derived_comparison_classes(tmp_path):
    roots = [make_root(tmp_path, 'global'), make_root(tmp_path, 'code', 'CODE'),
             make_root(tmp_path, 'history', 'UPDATE_HISTORY')]
    payload = make_payload(tmp_path, roots=roots)
    classes = {(row['role_id'], row['comparison_class']) for row in payload['entries']}
    assert ('global', 'MUTABLE_STATE') in classes
    assert ('code', 'RELEASE_CONTENT') in classes
    assert ('history', 'HISTORICAL_RECORD') in classes


def test_same_bytes_on_different_cuts_and_retry_have_explicit_identities(tmp_path):
    first = make_payload(tmp_path / 'one', roots=[make_root(tmp_path / 'one')], number=1)
    second = make_payload(tmp_path / 'two', roots=[make_root(tmp_path / 'two')], number=2)
    content_projection = lambda payload: [(row['role_id'], row['path'], row['bytes'], row['sha256'])
                                         for row in payload['entries']]
    assert content_projection(first) == content_projection(second)
    assert first['recovery_point_id'] != second['recovery_point_id']
    assert digest(fmt.strict_json_bytes(first)) != digest(fmt.strict_json_bytes(second))
    retry_ids = identities(1)
    retry_ids['backup_operation_id'] = 'backup-00000000-0000-4000-8000-000000000999'
    retry = fmt.inventory_roots([make_root(tmp_path / 'three')], **retry_ids)
    assert retry['recovery_point_id'] == first['recovery_point_id']
    assert retry['backup_operation_id'] != first['backup_operation_id']
    assert fmt.new_backup_operation_id() != fmt.new_backup_operation_id()


@pytest.mark.parametrize('field,value', [
    ('recovery_point_id', 'not-a-point'),
    ('backup_operation_id', 'not-an-operation'),
    ('source_cut_id', ''),
    ('source_cut_id', 'CUT-UPPER'),
])
def test_identity_syntax_refusal(tmp_path, field, value):
    ids = identities()
    ids[field] = value
    with pytest.raises(fmt.RecoveryFormatError, match='RECOVERY_POINT_IDENTITY_MISMATCH'):
        fmt.inventory_roots([make_root(tmp_path)], **ids)


def test_parent_identity_is_closed_and_distinct(tmp_path):
    root = make_root(tmp_path)
    parent = {'recovery_point_id': identities()['recovery_point_id'],
              'payload_manifest_sha256': '11' * 32, 'manifest_sha256': '22' * 32}
    with pytest.raises(fmt.RecoveryFormatError, match='RECOVERY_POINT_IDENTITY_MISMATCH'):
        make_payload(tmp_path, roots=[root], point_kind='P0', parent_p0=parent)
    with pytest.raises(fmt.RecoveryFormatError, match='RECOVERY_POINT_IDENTITY_MISMATCH'):
        make_payload(tmp_path, roots=[root], point_kind='P1', parent_p0=None)
    with pytest.raises(fmt.RecoveryFormatError, match='RECOVERY_POINT_IDENTITY_MISMATCH'):
        make_payload(tmp_path, roots=[root], point_kind='P1', parent_p0=parent)


@pytest.mark.parametrize('raw', [
    b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}', b'{"a":1.5}', b'\xff',
])
def test_strict_json_refuses_duplicates_nonfinite_float_and_encoding(raw):
    with pytest.raises(fmt.RecoveryFormatError, match='INVALID_JSON'):
        fmt.strict_json_loads(raw)


@pytest.mark.parametrize('mutation', ['extra', 'missing'])
def test_payload_schema_is_closed(tmp_path, mutation):
    payload = make_payload(tmp_path)
    if mutation == 'extra':
        payload['unexpected'] = True
    else:
        del payload['roots']
    with pytest.raises(fmt.RecoveryFormatError, match='SCHEMA_MISMATCH'):
        fmt.validate_payload_manifest(payload)


def test_final_manifest_schema_is_closed(tmp_path):
    payload = make_payload(tmp_path)
    final = fmt.build_final_manifest(payload, observed_bytes(payload), runtime_bytes(),
                                     **final_facts(payload))
    final['archive_sha256'] = '00' * 32
    with pytest.raises(fmt.RecoveryFormatError, match='SCHEMA_MISMATCH'):
        fmt.validate_final_manifest(final, payload)


@pytest.mark.parametrize('field', ['recovery_point_id', 'backup_operation_id', 'payload_manifest_sha256'])
def test_observed_descriptor_must_join_payload(tmp_path, field):
    payload = make_payload(tmp_path)
    observed = json.loads(observed_bytes(payload))
    observed[field] = '00' * 32 if field.endswith('sha256') else 'wrong'
    bundle = tmp_path / 'bundle'
    bundle.mkdir(mode=0o700)
    with pytest.raises(fmt.RecoveryFormatError, match='ACYCLIC_REFERENCE_MISMATCH'):
        fmt.write_bundle(bundle, payload, fmt.strict_json_bytes(observed), runtime_bytes(),
                         **final_facts(payload))


@pytest.mark.parametrize('field', ['manifest_sha256', 'archive_sha256', 'seal_sha256'])
def test_observed_descriptor_cannot_create_forward_cycle(tmp_path, field):
    payload = make_payload(tmp_path)
    observed = json.loads(observed_bytes(payload))
    observed[field] = '00' * 32
    bundle = tmp_path / 'bundle'
    bundle.mkdir(mode=0o700)
    with pytest.raises(fmt.RecoveryFormatError, match='ACYCLIC_REFERENCE_MISMATCH'):
        fmt.write_bundle(bundle, payload, fmt.strict_json_bytes(observed), runtime_bytes(),
                         **final_facts(payload))


@pytest.mark.parametrize('field,value,reason', [
    ('recovery_point_id', 'rp-00000000-0000-4000-8000-000000000999', 'SEAL_MISMATCH'),
    ('payload_entries', 999, 'SEAL_MISMATCH'),
    ('archive_sha256', '00' * 32, 'ARCHIVE_INTEGRITY_FAILED'),
])
def test_seal_tamper_is_refused(tmp_path, field, value, reason):
    saved = make_bundle(tmp_path)
    seal = json.loads((saved['bundle'] / 'seal.json').read_bytes())
    seal[field] = value
    (saved['bundle'] / 'seal.json').write_bytes(fmt.strict_json_bytes(seal))
    with pytest.raises(fmt.RecoveryFormatError, match=reason):
        fmt.verify_bundle(saved['bundle'])


def test_required_absence_and_duplicate_absence_refusal(tmp_path):
    root = make_root(tmp_path)
    (Path(root['source_path']) / 'transient.sock').write_bytes(b'')
    (Path(root['source_path']) / 'transient.sock').chmod(0o600)
    absence = {'role_id': 'global', 'path': 'transient.sock', 'absence_class': 'TRANSIENT_RUNTIME'}
    with pytest.raises(fmt.RecoveryFormatError, match='REQUIRED_ABSENCE_VIOLATED'):
        make_payload(tmp_path, roots=[root], absences=[absence])
    (Path(root['source_path']) / 'transient.sock').unlink()
    with pytest.raises(fmt.RecoveryFormatError, match='REQUIRED_ABSENCE_VIOLATED'):
        make_payload(tmp_path, roots=[root], absences=[absence, dict(absence)])


@pytest.mark.parametrize('path', ['/absolute', '../escape', 'a//b', './a', 'a\x00b', 'a\nb'])
def test_unsafe_relative_paths_are_refused(path):
    with pytest.raises(fmt.RecoveryFormatError, match='PATH_UNSUPPORTED'):
        fmt.safe_relative_path(path)


def test_streaming_chunks_are_bounded_and_round_trip_still_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(fmt, 'COPY_CHUNK_BYTES', 7)
    saved = make_bundle(tmp_path)
    assert saved['result']['outcome'] == 'VERIFIED_RETRIEVABLE'

    class RecordingStream:
        def __init__(self):
            self.stream = io.BytesIO(b'x' * 100)
            self.sizes = []

        def read(self, size):
            self.sizes.append(size)
            return self.stream.read(size)

    stream = RecordingStream()
    reader = fmt._HashingReader(stream)
    while reader.read(1024):
        pass
    assert reader.total == 100 and max(stream.sizes) <= 7


def test_single_file_streaming_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(fmt, 'FILE_SIZE_LIMIT', 3)
    with pytest.raises(fmt.RecoveryFormatError, match='SIZE_LIMIT_EXCEEDED'):
        make_payload(tmp_path)


def test_total_payload_streaming_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(fmt, 'TOTAL_PAYLOAD_LIMIT', 5)
    with pytest.raises(fmt.RecoveryFormatError, match='SIZE_LIMIT_EXCEEDED'):
        make_payload(tmp_path)


def test_entry_and_absence_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(fmt, 'ENTRY_LIMIT', 3)
    with pytest.raises(fmt.RecoveryFormatError, match='SIZE_LIMIT_EXCEEDED'):
        make_payload(tmp_path)


def test_json_manifest_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(fmt, 'JSON_COMBINED_LIMIT', 1000)
    payload = make_payload(tmp_path)
    bundle = tmp_path / 'bundle'
    bundle.mkdir(mode=0o700)
    with pytest.raises(fmt.RecoveryFormatError, match='SIZE_LIMIT_EXCEEDED'):
        fmt.write_bundle(bundle, payload, observed_bytes(payload), runtime_bytes(),
                         **final_facts(payload))


def test_path_size_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(fmt, 'PATH_BYTES_LIMIT', 10)
    with pytest.raises(fmt.RecoveryFormatError, match='PATH_UNSUPPORTED'):
        make_payload(tmp_path)


def test_symlink_member_refusal(tmp_path):
    root = make_root(tmp_path)
    (Path(root['source_path']) / 'workspaces/link').symlink_to('document.txt')
    with pytest.raises(fmt.RecoveryFormatError, match='PATH_UNSUPPORTED'):
        make_payload(tmp_path, roots=[root])


def test_symlink_root_component_refusal(tmp_path):
    root = make_root(tmp_path / 'real')
    alias = tmp_path / 'alias'
    alias.symlink_to(Path(root['source_path']), target_is_directory=True)
    root['source_path'] = str(alias)
    with pytest.raises(fmt.RecoveryFormatError, match='PATH_UNSUPPORTED'):
        make_payload(tmp_path, roots=[root])


def test_hardlink_refusal(tmp_path):
    root = make_root(tmp_path)
    source = Path(root['source_path'])
    os.link(source / 'workspaces/document.txt', source / 'workspaces/hardlink')
    with pytest.raises(fmt.RecoveryFormatError, match='UNSUPPORTED_METADATA'):
        make_payload(tmp_path, roots=[root])


def test_special_file_refusal(tmp_path):
    root = make_root(tmp_path)
    os.mkfifo(Path(root['source_path']) / 'workspaces/fifo')
    with pytest.raises(fmt.RecoveryFormatError, match='UNSUPPORTED_METADATA'):
        make_payload(tmp_path, roots=[root])


def test_xattr_refusal(tmp_path, monkeypatch):
    root = make_root(tmp_path)
    monkeypatch.setattr(fmt.os, 'listxattr', lambda _fd: ['user.synthetic'])
    with pytest.raises(fmt.RecoveryFormatError, match='UNSUPPORTED_METADATA'):
        make_payload(tmp_path, roots=[root])


@pytest.mark.parametrize('relative,mode', [('state.db', 0o644), ('cache', 0o755)])
def test_unsupported_mode_refusal(tmp_path, relative, mode):
    root = make_root(tmp_path)
    (Path(root['source_path']) / relative).chmod(mode)
    with pytest.raises(fmt.RecoveryFormatError, match='UNSUPPORTED_METADATA'):
        make_payload(tmp_path, roots=[root])


@pytest.mark.parametrize('operation', ['corrupt', 'truncate'])
def test_archive_corruption_and_truncation_refusal(tmp_path, operation):
    saved = make_bundle(tmp_path)
    archive = saved['bundle'] / 'archive.tar'
    data = bytearray(archive.read_bytes())
    if operation == 'corrupt':
        data[100] ^= 1
    else:
        data = data[:-1024]
    archive.write_bytes(data)
    with pytest.raises(fmt.RecoveryFormatError, match='SEAL_MISMATCH|ARCHIVE_INTEGRITY_FAILED'):
        fmt.verify_bundle(saved['bundle'])


def test_truncated_archive_with_matching_seal_is_rejected(tmp_path):
    saved = make_bundle(tmp_path)
    archive = saved['bundle'] / 'archive.tar'
    archive.write_bytes(archive.read_bytes()[:1024])
    update_seal(saved['bundle'])
    with pytest.raises(fmt.RecoveryFormatError) as caught:
        fmt.verify_bundle(saved['bundle'])
    assert caught.value.reason.startswith('ARCHIVE_')


def test_missing_archive_member_with_matching_seal(tmp_path):
    saved = make_bundle(tmp_path)

    def remove(members):
        skipped = False
        result = []
        for member, data in members:
            if not skipped and member.isreg() and member.name.startswith('payload/'):
                skipped = True
                continue
            result.append((member, data))
        assert skipped
        return result

    rewrite_archive(saved['bundle'], remove)
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_MEMBER_MISSING'):
        fmt.verify_bundle(saved['bundle'])


def test_extra_archive_member_with_matching_seal(tmp_path):
    saved = make_bundle(tmp_path)

    def add(members):
        return [*members, extra_member('payload/global/extra.txt')]

    rewrite_archive(saved['bundle'], add)
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_MEMBER_EXTRA'):
        fmt.verify_bundle(saved['bundle'])


def test_duplicate_archive_member_with_matching_seal(tmp_path):
    saved = make_bundle(tmp_path)

    def duplicate(members):
        member, data = next(item for item in members if item[0].isreg())
        return [*members, (copy.copy(member), data)]

    rewrite_archive(saved['bundle'], duplicate)
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_DUPLICATE_MEMBER'):
        fmt.verify_bundle(saved['bundle'])


@pytest.mark.parametrize('name', ['/absolute', '../escape'])
def test_archive_absolute_and_parent_paths_are_refused(tmp_path, name):
    saved = make_bundle(tmp_path)

    def add(members):
        return [*members, extra_member(name)]

    rewrite_archive(saved['bundle'], add)
    with pytest.raises(fmt.RecoveryFormatError, match='PATH_UNSUPPORTED'):
        fmt.verify_bundle(saved['bundle'])


@pytest.mark.parametrize('kind', [tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE])
def test_archive_link_and_special_members_are_refused(tmp_path, kind):
    saved = make_bundle(tmp_path)

    def add(members):
        return [*members, extra_member('payload/global/special', kind=kind)]

    rewrite_archive(saved['bundle'], add)
    with pytest.raises(fmt.RecoveryFormatError, match='UNSUPPORTED_METADATA'):
        fmt.verify_bundle(saved['bundle'])


@pytest.mark.parametrize('field', ['mode', 'mtime', 'uid'])
def test_archive_member_metadata_mismatch(tmp_path, field):
    saved = make_bundle(tmp_path)

    def change(members):
        result = []
        changed = False
        for member, data in members:
            if not changed and member.isreg() and member.name.startswith('payload/'):
                member = copy.copy(member)
                if field == 'mode':
                    member.mode = 0o500 if member.mode == 0o600 else 0o600
                elif field == 'mtime':
                    member.pax_headers = dict(member.pax_headers, **{'FRIDAY.mtime_ns': '1'})
                else:
                    member.uid += 1
                changed = True
            result.append((member, data))
        assert changed
        return result

    rewrite_archive(saved['bundle'], change)
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_METADATA_MISMATCH'):
        fmt.verify_bundle(saved['bundle'])


def test_payload_member_corruption_with_matching_seal(tmp_path):
    saved = make_bundle(tmp_path)

    def corrupt(members):
        result = []
        changed = False
        for member, data in members:
            if not changed and member.isreg() and member.name.startswith('payload/') and data:
                member = copy.copy(member)
                data = bytes([data[0] ^ 1]) + data[1:]
                changed = True
            result.append((member, data))
        assert changed
        return result

    rewrite_archive(saved['bundle'], corrupt)
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_INTEGRITY_FAILED'):
        fmt.verify_bundle(saved['bundle'])


def test_json_archive_copy_mismatch_with_matching_seal(tmp_path):
    saved = make_bundle(tmp_path)

    def corrupt(members):
        result = []
        for member, data in members:
            if member.name == 'manifest.json':
                member = copy.copy(member)
                data = b'[' + data[1:]
            result.append((member, data))
        return result

    rewrite_archive(saved['bundle'], corrupt)
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_JSON_COPY_MISMATCH'):
        fmt.verify_bundle(saved['bundle'])


def test_external_bundle_member_closure(tmp_path):
    saved = make_bundle(tmp_path)
    (saved['bundle'] / 'unexpected').write_bytes(b'extra')
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_MEMBER_EXTRA'):
        fmt.verify_bundle(saved['bundle'])


def test_verify_uses_bundle_bytes_not_source_tree(tmp_path):
    payload = make_payload(tmp_path)
    saved = make_bundle(tmp_path, payload=payload)
    source = Path(payload['roots'][0]['source_path'])
    (source / 'state.db').write_bytes(b'changed after archive')
    assert fmt.verify_bundle(saved['bundle'])['outcome'] == 'VERIFIED_RETRIEVABLE'


def test_statvfs_exception_refuses_before_output_creation(tmp_path, monkeypatch):
    payload = make_payload(tmp_path)
    target = tmp_path / 'new-bundle'

    def unavailable(_path):
        raise OSError('synthetic-statvfs-failure')

    monkeypatch.setattr(fmt.os, 'statvfs', unavailable)
    with pytest.raises(fmt.RecoveryFormatError, match='SPACE_PREFLIGHT_UNAVAILABLE'):
        fmt.write_bundle(target, payload, observed_bytes(payload), runtime_bytes(),
                         **final_facts(payload))
    assert not target.exists()


def test_insufficient_space_refuses_before_output_creation(tmp_path, monkeypatch):
    payload = make_payload(tmp_path)
    target = tmp_path / 'new-bundle'
    monkeypatch.setattr(fmt.os, 'statvfs',
                        lambda _path: SimpleNamespace(f_frsize=4096, f_bavail=0))
    with pytest.raises(fmt.RecoveryFormatError, match='INSUFFICIENT_SPACE'):
        fmt.write_bundle(target, payload, observed_bytes(payload), runtime_bytes(),
                         **final_facts(payload))
    assert not target.exists()


def test_valid_space_preflight_uses_existing_parent_and_round_trips(tmp_path, monkeypatch):
    payload = make_payload(tmp_path)
    target = tmp_path / 'new-bundle'
    actual_statvfs = fmt.os.statvfs
    calls = []

    def observed(path):
        calls.append(Path(path))
        return actual_statvfs(path)

    monkeypatch.setattr(fmt.os, 'statvfs', observed)
    result = fmt.write_bundle(target, payload, observed_bytes(payload), runtime_bytes(),
                              **final_facts(payload))
    assert result['outcome'] == 'VERIFIED_RETRIEVABLE'
    assert calls == [tmp_path]
    assert fmt.verify_bundle(target)['outcome'] == 'VERIFIED_RETRIEVABLE'


def test_standard_tar_header_mtime_mutation_with_matching_custom_ns(tmp_path):
    saved = make_bundle(tmp_path)

    def change(members):
        result = []
        changed = False
        for member, data in members:
            if not changed and member.isreg() and member.name.startswith('payload/'):
                member = copy.copy(member)
                custom = member.pax_headers['FRIDAY.mtime_ns']
                member.mtime += 1
                assert member.pax_headers['FRIDAY.mtime_ns'] == custom
                changed = True
            result.append((member, data))
        assert changed
        return result

    rewrite_archive(saved['bundle'], change)
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_METADATA_MISMATCH'):
        fmt.verify_bundle(saved['bundle'])


@pytest.mark.parametrize('mtime_ns', [0, 999_999_999, 1_000_000_000_999_999_999])
def test_valid_tar_mtime_second_nanosecond_boundaries(tmp_path, mtime_ns):
    root = make_root(tmp_path)
    source = Path(root['source_path']) / 'state.db'
    os.utime(source, ns=(mtime_ns, mtime_ns))
    payload = make_payload(tmp_path, roots=[root])
    saved = make_bundle(tmp_path, payload=payload)
    with tarfile.open(saved['bundle'] / 'archive.tar', 'r:') as archive:
        member = archive.getmember('payload/global/state.db')
        assert type(member.mtime) is int
        assert member.mtime == mtime_ns // 1_000_000_000
        assert member.pax_headers['FRIDAY.mtime_ns'] == str(mtime_ns)
    assert saved['result']['outcome'] == 'VERIFIED_RETRIEVABLE'


@pytest.mark.parametrize('mtime', [1.0, float('nan')])
def test_noninteger_tar_header_mtime_is_refused(mtime):
    row = {'kind': 'file', 'bytes': 0, 'mode': 0o600, 'uid': os.getuid(),
           'gid': os.getgid(), 'mtime_ns': 1_000_000_000}
    member = fmt._tarinfo('payload/global/file', row)
    member.mtime = mtime
    with pytest.raises(fmt.RecoveryFormatError, match='ARCHIVE_METADATA_MISMATCH'):
        fmt._member_metadata(member, row)


@pytest.mark.parametrize('path,presence', [
    ('cache/empty', 'PRESENT_POPULATED'),
    ('cache', 'PRESENT_EMPTY'),
])
def test_directory_presence_must_match_closed_child_roster(tmp_path, path, presence):
    payload = make_payload(tmp_path)
    row = next(item for item in payload['entries']
               if item['role_id'] == 'global' and item['path'] == path)
    row['presence'] = presence
    target = tmp_path / 'new-bundle'
    with pytest.raises(fmt.RecoveryFormatError, match='DIRECTORY_CHILD_ROSTER_MISMATCH'):
        fmt.write_bundle(target, payload, observed_bytes(payload), runtime_bytes(),
                         **final_facts(payload))
    assert not target.exists()


def test_absent_directory_cannot_have_descendant_members(tmp_path):
    payload = make_payload(tmp_path)
    payload['absences'].append({'role_id': 'global', 'path': 'cache',
                                'absence_class': 'PRODUCT_ROLE'})
    with pytest.raises(fmt.RecoveryFormatError, match='REQUIRED_ABSENCE_VIOLATED'):
        fmt.validate_payload_manifest(payload)


def test_nested_member_requires_its_parent_directory(tmp_path):
    payload = make_payload(tmp_path)
    payload['entries'] = [row for row in payload['entries']
                          if not (row['role_id'] == 'global' and row['path'] == 'cache')]
    with pytest.raises(fmt.RecoveryFormatError, match='DIRECTORY_CHILD_ROSTER_MISMATCH'):
        fmt.validate_payload_manifest(payload)


@pytest.mark.parametrize('field', ['manifest_sha256', 'archive_sha256', 'seal_sha256'])
def test_payload_source_observations_reject_future_digests(tmp_path, field):
    payload = make_payload(tmp_path)
    payload['source_observations'] = {'historical_receipt_sha256': '11' * 32, field: '00' * 32}
    with pytest.raises(fmt.RecoveryFormatError, match='ACYCLIC_REFERENCE_MISMATCH'):
        fmt.validate_payload_manifest(payload)


def test_valid_historical_source_observation_without_future_digest(tmp_path):
    payload = make_payload(tmp_path)
    payload['source_observations'] = {
        'historical_receipt_sha256': '11' * 32,
        'previous_cut': {'observation_sha256': '22' * 32},
    }
    saved = make_bundle(tmp_path, payload=payload)
    assert saved['result']['outcome'] == 'VERIFIED_RETRIEVABLE'


def test_verify_preserves_bundle_directory_and_archive_atime(tmp_path):
    saved = make_bundle(tmp_path)
    paths = [saved['bundle'], *saved['bundle'].rglob('*')]
    old_atime = 1_600_000_000_123_456_789
    for path in paths:
        os.utime(path, ns=(old_atime, path.stat().st_mtime_ns))
    before = {str(path): (path.stat().st_atime_ns, path.stat().st_mtime_ns,
                          path.stat().st_ino, path.stat().st_mode) for path in paths}
    assert fmt.verify_bundle(saved['bundle'])['outcome'] == 'VERIFIED_RETRIEVABLE'
    after = {str(path): (path.stat().st_atime_ns, path.stat().st_mtime_ns,
                         path.stat().st_ino, path.stat().st_mode) for path in paths}
    assert after == before
    assert (saved['bundle'] / 'archive.tar').stat().st_atime_ns == old_atime


def test_public_verify_archive_noatime_open_failure_is_typed(tmp_path, monkeypatch):
    saved = make_bundle(tmp_path)
    archive = saved['bundle'] / 'archive.tar'
    original = fmt._open_nofollow
    calls = []

    def denied(path, *args, **kwargs):
        if Path(path) == archive:
            calls.append(path)
            raise PermissionError(errno.EPERM, 'synthetic-archive-noatime-denied')
        return original(path, *args, **kwargs)

    monkeypatch.setattr(fmt, '_open_nofollow', denied)
    before = archive.stat().st_atime_ns
    with pytest.raises(fmt.RecoveryFormatError) as caught:
        fmt.verify_bundle(saved['bundle'])
    assert caught.value.reason == 'ARCHIVE_DESCRIPTOR_OPEN_FAILED'
    assert len(calls) == 1 and archive.stat().st_atime_ns == before


@pytest.mark.parametrize('close_index', [0, 1])
def test_public_verify_archive_close_failure_is_typed_once(tmp_path, monkeypatch, close_index):
    saved = make_bundle(tmp_path)
    archive = saved['bundle'] / 'archive.tar'
    original_open = fmt._open_nofollow
    original_close = fmt.os.close
    opened = []
    closes = []

    def track_open(path, *args, **kwargs):
        fd = original_open(path, *args, **kwargs)
        if Path(path) == archive:
            opened.append(fd)
        return fd

    def close_fault(fd):
        if len(opened) > close_index and fd == opened[close_index]:
            closes.append(fd)
            original_close(fd)
            raise OSError(errno.EIO, 'synthetic-archive-close')
        return original_close(fd)

    monkeypatch.setattr(fmt, '_open_nofollow', track_open)
    monkeypatch.setattr(fmt.os, 'close', close_fault)
    with pytest.raises(fmt.RecoveryFormatError) as caught:
        fmt.verify_bundle(saved['bundle'])
    assert caught.value.reason == 'ARCHIVE_DESCRIPTOR_CLOSE_FAILED'
    assert len(closes) == 1


def test_public_verify_directory_scandir_read_failure_is_typed(tmp_path, monkeypatch):
    saved = make_bundle(tmp_path)
    original_open = fmt._open_nofollow
    original_scandir = fmt.os.scandir
    root = []

    def track_open(path, *args, **kwargs):
        fd = original_open(path, *args, **kwargs)
        if Path(path) == saved['bundle']:
            root.append(fd)
        return fd

    def read_fault(path):
        if root and path == root[0]:
            raise OSError(errno.EIO, 'synthetic-bundle-scandir-read')
        return original_scandir(path)

    monkeypatch.setattr(fmt, '_open_nofollow', track_open)
    monkeypatch.setattr(fmt.os, 'scandir', read_fault)
    with pytest.raises(fmt.RecoveryFormatError) as caught:
        fmt.verify_bundle(saved['bundle'])
    assert caught.value.reason == 'BUNDLE_DIRECTORY_READ_FAILED'
