"""Synthetic normal-wire G2 raw restore/provenance; legacy and product commands deferred."""

import hashlib
import os
from pathlib import Path
import re
import stat
import tarfile
import uuid

from scripts import friday_recovery_format as g1


RESTORED_STATE_SCHEMA = 'friday.product-restored-state.v1'
TARGET_ADMISSION_SCHEMA = 'friday.product-restore-target-admission.v1'
EFFECT_ADMISSION_SCHEMA = 'friday.product-restore-effect-admission.v1'
CURRENT_SCHEMA = 'friday.product-restored-local-current.v1'
BINDING_SCHEMA = 'friday.product-restored-local-binding.v1'
CAS_SCHEMA = 'friday.product-restored-local-cas.v1'
JOURNAL_SCHEMA = 'friday.product-restored-local-genesis-journal.v1'
SEAL_SCHEMA = 'friday.product-restored-local-genesis-seal.v1'
TOOL_VERSION = 'G2_SYNTHETIC_RAW_ONLY'
PROVENANCE_PATH = 'metadata/restore-provenance.json'
INCOMPLETE_PATH = '.friday-recovery/INCOMPLETE'
SHA = re.compile(r'[0-9a-f]{64}')
TOKEN = re.compile(r'[a-z][a-z0-9-]{0,127}')
UUID_TEXT = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
RESTORE_ID = re.compile(rf'restore-{UUID_TEXT}')
INSTALL_ID = re.compile(rf'install-{UUID_TEXT}')
GENESIS_ID = re.compile(rf'genesis-{UUID_TEXT}')
GENESIS_FILES = ('current', 'binding', 'update_lock', 'writer_lock', 'journal', 'seal')


class RecoveryG2Error(ValueError):
    def __init__(self, reason, evidence=None):
        self.reason = reason
        self.evidence = evidence or {}
        super().__init__(reason)


def require(condition, reason):
    if not condition:
        raise RecoveryG2Error(reason)


def _closed(value, fields, reason='SCHEMA_MISMATCH'):
    require(type(value) is dict and set(value) == set(fields), reason)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _canonical(value):
    return g1.strict_json_bytes(value)


def _valid_hash(value):
    return type(value) is str and SHA.fullmatch(value) is not None


def _identity(info):
    return [info.st_dev, info.st_ino, info.st_uid, info.st_gid]


def _point(payload):
    return {'recovery_point_id': payload['recovery_point_id'],
            'payload_manifest_sha256': _sha(_canonical(payload)),
            'manifest_sha256': None}


def _point_for(bundle):
    return {'recovery_point_id': bundle['payload']['recovery_point_id'],
            'payload_manifest_sha256': bundle['final']['payload_manifest_sha256'],
            'manifest_sha256': bundle['verification']['manifest_sha256']}


def _load_bundle(path, refusal='BUNDLE_NOT_VERIFIED'):
    path = Path(path)
    try:
        verification = g1.verify_bundle(path)
        raw = {}
        for name in ('payload-manifest.json', 'manifest.json', 'seal.json',
                     'metadata/observed-format.json', 'metadata/runtime-install-receipt.json'):
            raw[name] = g1._read_small_file(path / name)
        payload = g1.strict_json_loads(raw['payload-manifest.json'])
        final = g1.strict_json_loads(raw['manifest.json'])
        observed = g1.strict_json_loads(raw['metadata/observed-format.json'])
        seal = g1.strict_json_loads(raw['seal.json'])
        runtime = g1.strict_json_loads(raw['metadata/runtime-install-receipt.json'])
    except (g1.RecoveryFormatError, OSError, ValueError) as exc:
        raise RecoveryG2Error(refusal) from exc
    bundle = {'path': path, 'payload': payload, 'final': final, 'observed': observed,
              'seal': seal, 'runtime': runtime, 'raw': raw, 'verification': verification}
    wire = observed.get('source_binding')
    require(type(wire) is dict, 'SOURCE_BINDING_UNSUPPORTED')
    if wire.get('kind') == 'LEGACY_SOURCE_BINDING':
        raise RecoveryG2Error('LEGACY_WIRE_DEFERRED')
    _closed(wire, ('kind', 'runtime_install_receipt_sha256', 'legacy_source_binding_sha256'),
            'SOURCE_BINDING_UNSUPPORTED')
    require(wire['kind'] == 'TYPED_INSTALL'
            and wire['runtime_install_receipt_sha256'] == final['runtime_install_receipt_sha256']
            and wire['legacy_source_binding_sha256'] == 'NOT_APPLICABLE',
            'SOURCE_BINDING_UNSUPPORTED')
    require(type(observed.get('source_observation_id')) is str
            and TOKEN.fullmatch(observed['source_observation_id'])
            and observed.get('cut_id') == payload['source_cut_id']
            and runtime.get('synthetic_test_double') is True
            and runtime.get('source_observation_id') == observed['source_observation_id']
            and runtime.get('cut_id') == payload['source_cut_id'], 'SOURCE_BINDING_UNSUPPORTED')
    return bundle


def _full_pins(bundle):
    return {'recovery_point_id': bundle['payload']['recovery_point_id'],
            'payload_manifest_sha256': bundle['final']['payload_manifest_sha256'],
            'manifest_sha256': bundle['verification']['manifest_sha256'],
            'archive_sha256': bundle['verification']['archive_sha256'],
            'observed_format_sha256': bundle['final']['observed_format_sha256'],
            'seal_sha256': _sha(bundle['raw']['seal.json'])}


def _validate_target_admission(value, bundle, target, *, check_empty):
    fields = ('schema', 'target_admission_id', 'restore_id', 'path', 'root_identity', 'uid', 'gid',
              'mode', 'non_exposed', 'start_permit_absent', 'writers_absent', 'selected_point',
              'target_layout_sha256', 'genesis_interface_sha256', 'requested_at', 'expected_export')
    _closed(value, fields, 'TARGET_ADMISSION_INVALID')
    require(value['schema'] == TARGET_ADMISSION_SCHEMA
            and type(value['target_admission_id']) is str
            and TOKEN.fullmatch(value['target_admission_id'])
            and type(value['restore_id']) is str and RESTORE_ID.fullmatch(value['restore_id'])
            and value['path'] == str(target) and value['mode'] == 0o700
            and value['non_exposed'] is True and value['start_permit_absent'] is True
            and value['writers_absent'] is True
            and value['selected_point'] == _point_for(bundle)
            and value['target_layout_sha256'] == bundle['payload']['layout_sha256']
            and _valid_hash(value['genesis_interface_sha256'])
            and type(value['requested_at']) is str and value['requested_at'],
            'TARGET_ADMISSION_INVALID')
    g1._no_symlink_components(target)
    require(target.is_dir() and not target.is_symlink(), 'TARGET_PATH_UNSUPPORTED')
    if check_empty:
        require(not any(target.iterdir()), 'TARGET_NOT_EMPTY')
    info = target.stat()
    require(stat.S_IMODE(info.st_mode) == 0o700 and info.st_uid == value['uid']
            and info.st_gid == value['gid'] and info.st_uid == os.getuid()
            and info.st_gid == os.getgid(), 'TARGET_ADMISSION_INVALID')
    require(type(value['root_identity']) is list and len(value['root_identity']) == 4
            and all(type(item) is int and item >= 0 for item in value['root_identity']),
            'TARGET_ADMISSION_INVALID')
    expected_export = value['expected_export']
    require(expected_export is None or (type(expected_export) is dict
            and set(expected_export) == {'path', 'role', 'byte_identical_required'}
            and type(expected_export['path']) is str and Path(expected_export['path']).is_absolute()
            and '..' not in Path(expected_export['path']).parts
            and expected_export['role'] == 'PROVENANCE_EXPORT'
            and expected_export['byte_identical_required'] is True), 'TARGET_ADMISSION_INVALID')
    require(value['root_identity'] == _identity(info), 'TARGET_ADMISSION_INVALID')
    bundle_path = bundle['path']
    require(not target.is_relative_to(bundle_path) and not bundle_path.is_relative_to(target),
            'TARGET_PATH_UNSUPPORTED')
    return value['root_identity']


def _accounted(value):
    _closed(value, ('status', 'sha256', 'count'), 'EFFECT_RECONCILIATION_INVALID')
    require(value['status'] == 'ACCOUNTED' and _valid_hash(value['sha256'])
            and type(value['count']) is int and value['count'] >= 0,
            'EFFECT_RECONCILIATION_INVALID')


def _validate_reconciliation(value, status, selected, later, relation, protected):
    fields = ('schema', 'status', 'selected_point', 'later_point', 'review_or_admission_sha256',
              'obligations', 'attempts_ACK_receipts', 'UNKNOWN_classes', 'pending_resume',
              'no_replay', 'source_later_relationship', 'protected_dependencies', 'reason')
    _closed(value, fields, 'EFFECT_RECONCILIATION_INVALID')
    require(value['schema'] == 'friday.product-effect-reconciliation.v1'
            and value['status'] == status and value['selected_point'] == selected
            and value['later_point'] == later and _valid_hash(value['review_or_admission_sha256'])
            and value['source_later_relationship'] == relation
            and value['protected_dependencies'] == protected
            and type(value['reason']) is str and value['reason'],
            'EFFECT_RECONCILIATION_INVALID')
    _accounted(value['obligations'])
    _accounted(value['attempts_ACK_receipts'])
    unknown = value['UNKNOWN_classes']
    _closed(unknown, ('status', 'classes', 'sha256'), 'EFFECT_RECONCILIATION_INVALID')
    require(unknown['status'] == 'PRESERVED' and type(unknown['classes']) is list
            and all(type(item) is str and item for item in unknown['classes'])
            and _valid_hash(unknown['sha256']), 'EFFECT_RECONCILIATION_INVALID')
    _closed(value['pending_resume'], ('status', 'sha256'), 'EFFECT_RECONCILIATION_INVALID')
    require(value['pending_resume']['status'] == 'NO_DISPATCH'
            and _valid_hash(value['pending_resume']['sha256']),
            'EFFECT_RECONCILIATION_INVALID')
    no_replay = value['no_replay']
    _closed(no_replay, ('new_delivery_attempts', 'new_ACKs', 'new_resume_dispatches',
                        'new_obligations'), 'EFFECT_RECONCILIATION_INVALID')
    require(all(type(item) is int and item == 0 for item in no_replay.values()),
            'EFFECT_RECONCILIATION_INVALID')


def _validate_effect(value, bundle, target_admission):
    require(value is not None, 'EFFECT_ADMISSION_REQUIRED')
    fields = ('schema', 'effect_admission_id', 'restore_id', 'target_admission_sha256',
              'selected_point', 'disposition', 'disposition_proof', 'source_later_relationship',
              'sealed_p1', 'effect_reconciliation')
    _closed(value, fields, 'EFFECT_ADMISSION_INVALID')
    require(value['schema'] == EFFECT_ADMISSION_SCHEMA
            and type(value['effect_admission_id']) is str
            and TOKEN.fullmatch(value['effect_admission_id'])
            and value['restore_id'] == target_admission['restore_id']
            and value['target_admission_sha256'] == _sha(_canonical(target_admission))
            and value['selected_point'] == _point_for(bundle),
            'EFFECT_ADMISSION_INVALID')
    disposition = value['disposition']
    if disposition == 'UNKNOWN_HOLD':
        raise RecoveryG2Error('LATER_EFFECTS_UNKNOWN')
    require(disposition in ('PROVEN_NO_LATER_EFFECTS', 'SEALED_P1_PRESENT'),
            'EFFECT_ADMISSION_INVALID')
    proof_wrapper = value['disposition_proof']
    _closed(proof_wrapper, ('proof_sha256', 'proof'), 'EFFECT_ADMISSION_INVALID')
    require(proof_wrapper['proof_sha256'] == _sha(_canonical(proof_wrapper['proof'])),
            'EFFECT_ADMISSION_INVALID')
    record_wrapper = value['effect_reconciliation']
    _closed(record_wrapper, ('record_sha256', 'record'), 'EFFECT_RECONCILIATION_INVALID')
    require(record_wrapper['record_sha256'] == _sha(_canonical(record_wrapper['record'])),
            'EFFECT_RECONCILIATION_INVALID')
    relation = value['source_later_relationship']
    _closed(relation, ('same_installation_lineage', 'cut_order', 'source_point', 'later_point',
                       'parent_p0_relation'), 'EFFECT_ADMISSION_INVALID')
    require(relation['same_installation_lineage'] is True
            and relation['source_point'] == value['selected_point'],
            'P1_LINEAGE_MISMATCH')
    selected = value['selected_point']
    mode = 'STOPPED_FULL'
    if disposition == 'PROVEN_NO_LATER_EFFECTS':
        require(value['sealed_p1'] is None and relation['later_point'] == selected
                and relation['cut_order'] == 'NO_LATER_CUT'
                and relation['parent_p0_relation'] == 'NO_LATER_EFFECTS',
                'EFFECT_ADMISSION_INVALID')
        proof = proof_wrapper['proof']
        _closed(proof, ('schema', 'status', 'selected_point', 'cut_id', 'no_later_effects',
                        'evidence_sha256'), 'EFFECT_ADMISSION_INVALID')
        require(proof['schema'] == 'friday.product-no-later-effects-proof.v1'
                and proof['status'] == disposition and proof['selected_point'] == selected
                and proof['cut_id'] == bundle['payload']['source_cut_id']
                and proof['no_later_effects'] is True and _valid_hash(proof['evidence_sha256']),
                'EFFECT_ADMISSION_INVALID')
        status = 'NO_LATER_EFFECTS_VERIFIED'
        later = selected
        p1_bundle = None
    else:
        pins = value['sealed_p1']
        require(pins is not None, 'P1_REQUIRED')
        _closed(pins, ('bundle_path', 'recovery_point_id', 'payload_manifest_sha256',
                       'manifest_sha256', 'archive_sha256', 'observed_format_sha256',
                       'seal_sha256', 'full_verification_receipt_sha256'), 'P1_REQUIRED')
        try:
            p1_bundle = _load_bundle(pins['bundle_path'], 'P1_NOT_SEALED_OR_RETRIEVABLE')
        except RecoveryG2Error as exc:
            if exc.reason == 'P1_NOT_SEALED_OR_RETRIEVABLE':
                raise
            raise RecoveryG2Error('P1_NOT_SEALED_OR_RETRIEVABLE') from exc
        expected = {'bundle_path': str(p1_bundle['path']), **_full_pins(p1_bundle),
                    'full_verification_receipt_sha256': _sha(_canonical(p1_bundle['verification']))}
        require(pins == expected, 'P1_NOT_SEALED_OR_RETRIEVABLE')
        require(p1_bundle['payload']['point_kind'] == 'P1', 'P1_LINEAGE_MISMATCH')
        later = _point_for(p1_bundle)
        require(relation['later_point'] == later, 'P1_LINEAGE_MISMATCH')
        if bundle['payload']['point_kind'] == 'P0':
            require(p1_bundle['payload']['parent_p0'] == selected
                    and relation['cut_order'] == 'P0_BEFORE_P1'
                    and relation['parent_p0_relation'] == 'PARENT_OF_LATER',
                    'P1_LINEAGE_MISMATCH')
            mode = 'INSPECTION_ONLY'
        else:
            require(later == selected and relation['cut_order'] == 'SAME_AS_SELECTED_P1'
                    and relation['parent_p0_relation'] == 'SAME_AS_SELECTED_LATER',
                    'P1_LINEAGE_MISMATCH')
        proof = proof_wrapper['proof']
        _closed(proof, ('schema', 'status', 'selected_point', 'later_point', 'p1_seal_sha256',
                        'evidence_sha256'), 'EFFECT_ADMISSION_INVALID')
        require(proof['schema'] == 'friday.product-sealed-p1-proof.v1'
                and proof['status'] == disposition and proof['selected_point'] == selected
                and proof['later_point'] == later and proof['p1_seal_sha256'] == pins['seal_sha256']
                and _valid_hash(proof['evidence_sha256']), 'EFFECT_ADMISSION_INVALID')
        status = 'RECONCILED_FOR_SELECTED_POINT'
    _validate_reconciliation(record_wrapper['record'], status, selected, later, relation,
                             bundle['final']['protected_roles'])
    return {'raw_sha256': _sha(_canonical(value)), 'disposition': disposition,
            'relationship_sha256': _sha(_canonical(relation)),
            'reconciliation_sha256': record_wrapper['record_sha256'],
            'sealed_p1': value['sealed_p1'], 'mode': mode, 'p1_bundle': p1_bundle}


def _genesis_paths(factory, target_admission, mapped_paths):
    require(getattr(factory, 'interface_sha256', None) == target_admission['genesis_interface_sha256'],
            'LOCAL_GENESIS_FAILED')
    paths = getattr(factory, 'paths', None)
    _closed(paths, GENESIS_FILES, 'LOCAL_GENESIS_FAILED')
    normalized = {}
    for name, path in paths.items():
        require(type(path) is str and path.startswith('live/J/'), 'LOCAL_GENESIS_FAILED')
        g1.safe_relative_path(path)
        require(path not in mapped_paths, 'LOCAL_GENESIS_FAILED')
        normalized[name] = path
    require(len(set(normalized.values())) == len(normalized), 'LOCAL_GENESIS_FAILED')
    require(callable(getattr(factory, 'materialize', None))
            and callable(getattr(factory, 'observe', None)), 'LOCAL_GENESIS_FAILED')
    return normalized


def _role_target(target, bundle, root):
    if root['role_kind'] == 'UPDATE_HISTORY':
        return (target / '.friday-recovery/history'
                / bundle['payload']['recovery_point_id'] / root['role_id'])
    return target / 'roots' / root['role_id']


def _mapping(target, bundle):
    roots = {root['role_id']: _role_target(target, bundle, root)
             for root in bundle['payload']['roots']}
    files, entries, directories = {}, {}, {}
    for root in bundle['payload']['roots']:
        directories[str(roots[root['role_id']].relative_to(target))] = {
            'entry_kind': 'directory', 'mode': root['mode'], 'uid': root['uid'], 'gid': root['gid'],
            'nlink': root['nlink'], 'mtime_ns': root['mtime_ns'], 'root': root}
    for entry in bundle['payload']['entries']:
        destination = roots[entry['role_id']] / entry['path']
        relative = str(destination.relative_to(target))
        entries[relative] = entry
        archive_name = f"payload/{entry['role_id']}/{entry['path']}"
        if entry['entry_kind'] == 'file':
            files[archive_name] = destination
        else:
            directories[relative] = entry
    return {'roots': roots, 'files': files, 'entries': entries, 'directories': directories}


def _ensure_dir(target, relative, created):
    path = target
    for part in Path(relative).parts:
        path = path / part
        if not path.exists():
            path.mkdir(mode=0o700)
            created.add(str(path.relative_to(target)))
        require(path.is_dir() and not path.is_symlink(), 'TARGET_PATH_UNSUPPORTED')


def _extract_payload(target, bundle, mapping, created):
    for relative in mapping['directories']:
        _ensure_dir(target, relative, created)
    seen = set()
    with (bundle['path'] / 'archive.tar').open('rb') as raw:
        with tarfile.open(fileobj=raw, mode='r|') as archive:
            for member in archive:
                if not member.isreg() or member.name not in mapping['files']:
                    continue
                destination = mapping['files'][member.name]
                _ensure_dir(target, str(destination.parent.relative_to(target)), created)
                entry = mapping['entries'][str(destination.relative_to(target))]
                stream = archive.extractfile(member)
                fd = os.open(destination, os.O_WRONLY | os.O_EXCL | os.O_CREAT | os.O_NOFOLLOW, 0o600)
                digest = hashlib.sha256()
                total = 0
                try:
                    while True:
                        data = stream.read(min(g1.COPY_CHUNK_BYTES, g1.STREAM_CHUNK_LIMIT))
                        if not data:
                            break
                        total += len(data)
                        require(total <= entry['bytes'], 'RAW_INVENTORY_MISMATCH')
                        digest.update(data)
                        view = memoryview(data)
                        while view:
                            written = os.write(fd, view)
                            view = view[written:]
                    require(total == entry['bytes'] and digest.hexdigest() == entry['sha256'],
                            'RAW_INVENTORY_MISMATCH')
                    os.fchmod(fd, entry['mode'])
                    os.fsync(fd)
                finally:
                    os.close(fd)
                os.utime(destination, ns=(entry['mtime_ns'], entry['mtime_ns']))
                seen.add(member.name)
    require(seen == set(mapping['files']), 'RAW_INVENTORY_MISMATCH')
    for relative, entry in sorted(mapping['directories'].items(),
                                  key=lambda item: len(Path(item[0]).parts), reverse=True):
        path = target / relative
        os.chmod(path, entry['mode'])
        os.utime(path, ns=(entry['mtime_ns'], entry['mtime_ns']))


def _scan(target):
    rows = []

    def walk(directory_fd, relative=''):
        with os.scandir(directory_fd) as entries:
            names = sorted(entry.name for entry in entries)
        count = 0
        for name in names:
            child_relative = name if not relative else f'{relative}/{name}'
            if child_relative in (PROVENANCE_PATH, INCOMPLETE_PATH):
                continue
            before = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
            require(not stat.S_ISLNK(before.st_mode), 'TARGET_PATH_UNSUPPORTED')
            is_dir = stat.S_ISDIR(before.st_mode)
            require(is_dir or stat.S_ISREG(before.st_mode), 'RAW_INVENTORY_MISMATCH')
            try:
                fd = g1._open_nofollow(name, directory=is_dir, dir_fd=directory_fd)
            except OSError as exc:
                raise RecoveryG2Error('TARGET_DESCRIPTOR_OPEN_FAILED') from exc
            primary = None
            close_error = None
            try:
                opened = os.fstat(fd)
                require(g1._snapshot(before) == g1._snapshot(opened), 'RAW_INVENTORY_MISMATCH')
                metadata = g1._metadata(opened, directory=is_dir)
                g1._check_xattrs(fd)
                if is_dir:
                    child_count = walk(fd, child_relative)
                    file_hash = None
                else:
                    child_count = 0
                    file_hash = g1._hash_open_file(fd, opened.st_size)
            except Exception as exc:
                primary = exc
            finally:
                try:
                    os.close(fd)
                except OSError as exc:
                    close_error = exc
            if primary is not None:
                if close_error is not None:
                    primary.descriptor_close_error = close_error
                raise primary
            if close_error is not None:
                raise RecoveryG2Error('TARGET_DESCRIPTOR_CLOSE_FAILED') from close_error
            rows.append({'path': child_relative,
                         'entry_kind': 'directory' if is_dir else 'file',
                         'presence': ('PRESENT_EMPTY' if child_count == 0 else 'PRESENT_POPULATED')
                                     if is_dir or opened.st_size == 0 else 'PRESENT_POPULATED',
                         'bytes': 0 if is_dir else opened.st_size,
                         'sha256': file_hash, **metadata})
            count += 1
        return count

    root_fd = None
    primary = None
    close_error = None
    try:
        try:
            root_fd = g1._open_nofollow(target, directory=True)
        except OSError as exc:
            raise RecoveryG2Error('TARGET_DESCRIPTOR_OPEN_FAILED') from exc
        walk(root_fd)
    except RecoveryG2Error as exc:
        primary = exc
    except g1.RecoveryFormatError as exc:
        primary = RecoveryG2Error('RAW_INVENTORY_MISMATCH')
        primary.__cause__ = exc
    except OSError as exc:
        primary = RecoveryG2Error('TARGET_DESCRIPTOR_READ_FAILED')
        primary.__cause__ = exc
    except Exception as exc:
        primary = exc
    finally:
        if root_fd is not None:
            try:
                os.close(root_fd)
            except OSError as exc:
                close_error = exc
    if primary is not None:
        if close_error is not None:
            primary.descriptor_close_error = close_error
        raise primary
    if close_error is not None:
        raise RecoveryG2Error('TARGET_DESCRIPTOR_CLOSE_FAILED') from close_error
    return {row['path']: row for row in rows}


def _inventory(target, bundle, mapping, paths, generated_dirs):
    actual = _scan(target)
    expected_payload = set(mapping['entries']) | set(mapping['directories'])
    allowed_generated = (set(generated_dirs) - expected_payload) | {'metadata'}
    for name in paths.values():
        parent = str(Path(name).parent)
        while parent and parent != '.':
            allowed_generated.add(parent)
            parent = str(Path(parent).parent)
    allowed_generated |= {'.friday-recovery', '.friday-recovery/history',
                          f".friday-recovery/history/{bundle['payload']['recovery_point_id']}", 'roots'}
    allowed = expected_payload | set(paths.values()) | allowed_generated
    require(set(actual) == allowed, 'RAW_INVENTORY_MISMATCH')
    for relative, entry in mapping['entries'].items():
        row = actual[relative]
        for field in ('entry_kind', 'presence', 'bytes', 'sha256', 'mode', 'uid', 'gid', 'nlink',
                      'mtime_ns'):
            require(row[field] == entry[field], 'RAW_INVENTORY_MISMATCH')
    for relative, entry in mapping['directories'].items():
        row = actual[relative]
        for field in ('entry_kind', 'mode', 'uid', 'gid', 'nlink', 'mtime_ns'):
            require(row[field] == entry[field], 'RAW_INVENTORY_MISMATCH')
    for relative in allowed_generated:
        if relative in actual:
            require(actual[relative]['entry_kind'] == 'directory'
                    and actual[relative]['mode'] == 0o700
                    and actual[relative]['mtime_ns'] == 0, 'RAW_INVENTORY_MISMATCH')
    mapped_absences = []
    for absence in bundle['payload']['absences']:
        root = next(root for root in bundle['payload']['roots']
                    if root['role_id'] == absence['role_id'])
        destination = _role_target(target, bundle, root) / absence['path']
        relative = str(destination.relative_to(target))
        require(not any(path == relative or path.startswith(relative + '/') for path in actual),
                'RAW_INVENTORY_MISMATCH')
        mapped_absences.append({'path': relative, 'absence_class': absence['absence_class']})
    rows = sorted(actual.values(), key=lambda row: row['path'])
    value = {'entries': rows, 'absences': sorted(mapped_absences, key=lambda row: row['path'])}
    return _sha(_canonical(value)), actual, sorted(allowed_generated)


def _preflight_genesis_objects(target, paths):
    for relative in paths.values():
        path = target / relative
        require(path.is_file() and not path.is_symlink(), 'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')


def _read_genesis(target, relative, durable):
    path = target / relative
    data = g1._read_small_file(path)
    info = path.stat()
    require(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_uid == os.getuid() and info.st_gid == os.getgid() and info.st_nlink == 1,
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    if durable:
        fd = g1._open_nofollow(path)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        g1._sync_dir(path.parent)
    return data, info


def _verify_genesis(target, bundle, target_admission, paths, root_identity, inventory_hash,
                    factory, durable):
    raw, infos = {}, {}
    for name, relative in paths.items():
        try:
            raw[name], infos[name] = _read_genesis(target, relative, durable)
        except (OSError, ValueError, g1.RecoveryFormatError) as exc:
            raise RecoveryG2Error('LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED') from exc
    require(raw['update_lock'] == b'' and raw['writer_lock'] == b'',
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    try:
        current = g1.strict_json_loads(raw['current'])
        binding = g1.strict_json_loads(raw['binding'])
        journal = g1.strict_json_loads(raw['journal'])
        seal = g1.strict_json_loads(raw['seal'])
    except g1.RecoveryFormatError as exc:
        raise RecoveryG2Error('LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED') from exc
    _closed(current, ('schema', 'origin_restore_id', 'previous', 'release', 'new_install_id',
                      'genesis_operation_id'), 'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    require(current['schema'] == CURRENT_SCHEMA
            and current['origin_restore_id'] == target_admission['restore_id']
            and current['previous'] is None
            and current['release'] == bundle['final']['release_selection']['current']
            and type(current['new_install_id']) is str
            and INSTALL_ID.fullmatch(current['new_install_id'])
            and type(current['genesis_operation_id']) is str
            and GENESIS_ID.fullmatch(current['genesis_operation_id'])
            and current['new_install_id'] != current['genesis_operation_id'],
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    current_sha = _sha(raw['current'])
    _closed(binding, ('schema', 'restore_id', 'target_root_identity', 'target_layout_sha256',
                      'current_sha256'), 'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    require(binding['schema'] == BINDING_SCHEMA
            and binding['restore_id'] == target_admission['restore_id']
            and binding['target_root_identity'] == root_identity
            and binding['target_layout_sha256'] == target_admission['target_layout_sha256']
            and binding['current_sha256'] == current_sha, 'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    _closed(journal, ('schema', 'operation', 'restore_id', 'current_sha256'),
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    require(journal['schema'] == JOURNAL_SCHEMA
            and journal['operation'] == current['genesis_operation_id']
            and journal['restore_id'] == target_admission['restore_id']
            and journal['current_sha256'] == current_sha,
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    _closed(seal, ('schema', 'operation', 'journal_sha256'),
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    require(seal['schema'] == SEAL_SCHEMA and seal['operation'] == current['genesis_operation_id']
            and seal['journal_sha256'] == _sha(raw['journal']),
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    locks = {name: _identity(infos[name]) for name in ('update_lock', 'writer_lock')}
    role_ids = {name: _identity(infos[name]) for name in GENESIS_FILES}
    cas = {'schema': CAS_SCHEMA, 'restore_id': target_admission['restore_id'],
           'new_install_id': current['new_install_id'],
           'genesis_operation_id': current['genesis_operation_id'],
           'current_sha256': current_sha, 'binding_sha256': _sha(raw['binding']),
           'active_lock_identities': locks, 'target_root_identity': root_identity,
           'restored_payload_inventory_sha256': inventory_hash, 'role_identities': role_ids}
    try:
        observed = factory.observe({'target': str(target), 'paths': dict(paths),
                                    'restore_id': target_admission['restore_id']}, cas)
    except Exception as exc:
        raise RecoveryG2Error('LOCAL_GENESIS_FAILED') from exc
    _closed(observed, ('status', 'new_install_id', 'genesis_operation_id', 'cas'),
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    require(observed['status'] == 'GENESIS_COMMITTED'
            and observed['new_install_id'] == current['new_install_id']
            and observed['genesis_operation_id'] == current['genesis_operation_id']
            and type(observed['cas']) is dict and observed['cas'] == cas,
            'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED')
    cas_sha = _sha(_canonical(cas))
    return {'new_install_id': current['new_install_id'],
            'genesis_operation_id': current['genesis_operation_id'],
            'genesis_current_sha256': current_sha, 'genesis_current_bytes': len(raw['current']),
            'genesis_journal_sha256': _sha(raw['journal']),
            'genesis_seal_sha256': _sha(raw['seal']), 'active_lock_identities': locks,
            'fresh_local_CAS_canonical_value_sha256': cas_sha,
            'fresh_local_CAS_object_sha256': cas_sha, 'target_inventory_sha256': inventory_hash}


def _provenance(bundle, target, target_admission, effect, inventory_hash, new_local,
                target_admission_sha):
    return {'schema': RESTORED_STATE_SCHEMA, 'restore_id': target_admission['restore_id'],
            'created_at': target_admission['requested_at'], 'tool_version': TOOL_VERSION,
            'recovery_point_id': bundle['payload']['recovery_point_id'],
            'backup_operation_id': bundle['payload']['backup_operation_id'],
            'payload_manifest_sha256': bundle['final']['payload_manifest_sha256'],
            'manifest_sha256': bundle['verification']['manifest_sha256'],
            'archive_sha256': bundle['verification']['archive_sha256'],
            'observed_format_sha256': bundle['final']['observed_format_sha256'],
            'source_cut_id': bundle['payload']['source_cut_id'],
            'source_cut_sha256': bundle['final']['source_cut']['cut_sha256'],
            'logical_data_declaration_sha256':
                bundle['final']['logical_data']['generation_declaration_sha256'],
            'source_release_identity': bundle['final']['release_selection']['current'],
            'historical_live': bundle['final']['historical_live'],
            'target': {'target_admission_id': target_admission['target_admission_id'],
                       'target_admission_sha256': target_admission_sha, 'path': str(target),
                       'admitted_root_identity': target_admission['root_identity'],
                       'target_layout_sha256': target_admission['target_layout_sha256']},
            'effect': {'effect_admission_sha256': effect['raw_sha256'],
                       'disposition': effect['disposition'],
                       'source_later_relationship_sha256': effect['relationship_sha256'],
                       'sealed_p1_pins_or_null': effect['sealed_p1'],
                       'effect_reconciliation_sha256': effect['reconciliation_sha256']},
            'restored_payload_inventory_sha256': inventory_hash,
            'restore_mode': effect['mode'],
            'protected_dependencies': bundle['final']['protected_roles'], 'new_local': new_local,
            'optional_external_export': target_admission['expected_export'],
            'outcome': 'RESTORED_STOPPED_PENDING_SEMANTIC_READBACK', 'start_eligible': False}


def _validate_provenance(record, bundle, target, target_admission, effect, inventory_hash,
                         new_local, target_admission_sha):
    require(type(record) is dict, 'RESTORE_PROVENANCE_MISMATCH')
    expected = _provenance(bundle, target, target_admission, effect, inventory_hash, new_local,
                           target_admission_sha)
    _closed(record, tuple(expected), 'RESTORE_PROVENANCE_MISMATCH')
    require(record == expected, 'RESTORE_PROVENANCE_MISMATCH')
    require(record['start_eligible'] is False, 'RESTORE_PROVENANCE_MISMATCH')


def _publish_no_replace(path, data):
    path = Path(path)
    require(path.parent.is_dir(), 'RESTORE_PROVENANCE_UNSEALED')
    require(not os.path.lexists(path), 'RESTORE_PROVENANCE_UNSEALED')
    temporary = path.parent / f'.{path.name}.{uuid.uuid4().hex}.next'
    try:
        g1._write_file(temporary, data)
        os.utime(temporary, ns=(0, 0))
        os.link(temporary, path, follow_symlinks=False)
        g1._sync_dir(path.parent)
        temporary.unlink()
        g1._sync_dir(path.parent)
        require(g1._read_small_file(path) == data, 'RESTORE_PROVENANCE_UNSEALED')
    finally:
        if temporary.exists():
            temporary.unlink()
            g1._sync_dir(path.parent)


def export_restore_record(target, export_path, target_admission):
    target, export_path = Path(target), Path(export_path)
    internal = target / PROVENANCE_PATH
    data = g1._read_small_file(internal)
    record = g1.strict_json_loads(data)
    expected = target_admission['expected_export']
    require(record['schema'] == RESTORED_STATE_SCHEMA and expected is not None
            and expected['path'] == str(export_path)
            and record['optional_external_export'] == expected,
            'RESTORE_PROVENANCE_EXPORT_FAILED')
    require(not export_path.is_relative_to(target), 'RESTORE_PROVENANCE_EXPORT_FAILED')
    require(not os.path.lexists(export_path), 'RESTORE_PROVENANCE_EXPORT_FAILED')
    try:
        _publish_no_replace(export_path, data)
    except (OSError, RecoveryG2Error) as exc:
        raise RecoveryG2Error('RESTORE_PROVENANCE_EXPORT_FAILED') from exc
    return {'outcome': 'PROVENANCE_EXPORTED', 'sha256': _sha(data), 'bytes': len(data)}


def _remove_incomplete(target):
    marker = target / INCOMPLETE_PATH
    if marker.exists():
        marker.unlink()
    g1._sync_dir(marker.parent)
    os.utime(marker.parent, ns=(0, 0))


def _closure(target, inventory_hash, record_bytes, generated, export_path):
    parents = []
    for relative in generated:
        path = target / relative
        if path.is_dir():
            info = path.stat()
            parents.append({'path': relative, 'identity': _identity(info),
                            'mode': stat.S_IMODE(info.st_mode), 'mtime_ns': info.st_mtime_ns})
    external = None
    if export_path is not None:
        data = g1._read_small_file(export_path)
        require(data == record_bytes, 'RESTORE_RECORD_EXPORT_MISMATCH')
        external = {'path': str(export_path), 'bytes': len(data), 'sha256': _sha(data)}
    value = {'restored_payload_inventory_sha256': inventory_hash,
             'internal_provenance': {'path': PROVENANCE_PATH, 'bytes': len(record_bytes),
                                     'restore_record_sha256': _sha(record_bytes)},
             'generated_parent_directories': sorted(parents, key=lambda row: row['path']),
             'external_export': external}
    return _sha(_canonical(value)), external


def restore_bundle(*, bundle, target, target_admission, effect_admission, genesis_factory,
                   export_path=None):
    bundle = _load_bundle(bundle)
    target = Path(target)
    target_sha = _sha(_canonical(target_admission))
    root_identity = _validate_target_admission(target_admission, bundle, target, check_empty=True)
    effect = _validate_effect(effect_admission, bundle, target_admission)
    mapping = _mapping(target, bundle)
    mapped = set(mapping['entries']) | set(mapping['directories'])
    paths = _genesis_paths(genesis_factory, target_admission, mapped)
    if export_path is not None:
        export_path = Path(export_path)
        require(target_admission['expected_export'] is not None
                and target_admission['expected_export']['path'] == str(export_path)
                and export_path.parent.is_dir() and not os.path.lexists(export_path)
                and not export_path.is_relative_to(target)
                and not export_path.is_relative_to(bundle['path']),
                'RESTORE_PROVENANCE_EXPORT_FAILED')
    else:
        require(target_admission['expected_export'] is None, 'RESTORE_PROVENANCE_EXPORT_FAILED')
    created = set()
    _ensure_dir(target, '.friday-recovery', created)
    g1._write_file(target / INCOMPLETE_PATH,
                   _canonical({'restore_id': target_admission['restore_id'],
                               'recovery_point_id': bundle['payload']['recovery_point_id']}))
    published = False
    try:
        _extract_payload(target, bundle, mapping, created)
        for relative in paths.values():
            _ensure_dir(target, str(Path(relative).parent), created)
        _ensure_dir(target, 'metadata', created)
        context = {'target': str(target), 'target_root_identity': root_identity,
                   'target_layout_sha256': target_admission['target_layout_sha256'],
                   'restore_id': target_admission['restore_id'],
                   'recovery_point_id': bundle['payload']['recovery_point_id'],
                   'source_release_identity': bundle['final']['release_selection']['current'],
                   'paths': dict(paths)}
        try:
            genesis_factory.materialize(context)
        except Exception as exc:
            raise RecoveryG2Error('LOCAL_GENESIS_FAILED') from exc
        _preflight_genesis_objects(target, paths)
        for relative in (created - set(mapping['directories'])) | {'metadata'}:
            path = target / relative
            if path.is_dir():
                os.chmod(path, 0o700)
                os.utime(path, ns=(0, 0))
        require(_identity(target.stat()) == root_identity, 'TARGET_ADMISSION_INVALID')
        inventory_hash, actual, generated = _inventory(target, bundle, mapping, paths, created)
        new_local = _verify_genesis(target, bundle, target_admission, paths, root_identity,
                                    inventory_hash, genesis_factory, True)
        record = _provenance(bundle, target, target_admission, effect, inventory_hash, new_local,
                             target_sha)
        record_bytes = _canonical(record)
        try:
            _publish_no_replace(target / PROVENANCE_PATH, record_bytes)
            published = True
            os.utime(target / 'metadata', ns=(0, 0))
        except (OSError, RecoveryG2Error) as exc:
            raise RecoveryG2Error('RESTORE_PROVENANCE_UNSEALED') from exc
        export_error = None
        if export_path is not None:
            try:
                export_restore_record(target, export_path, target_admission)
            except (OSError, RecoveryG2Error) as exc:
                export_error = RecoveryG2Error('RESTORE_PROVENANCE_EXPORT_FAILED', {
                    'internal_provenance_sha256': _sha(record_bytes),
                    'expected_export': target_admission['expected_export'],
                    'start_eligible': False})
        _remove_incomplete(target)
        os.utime(target / 'metadata', ns=(0, 0))
        require(_identity(target.stat()) == root_identity, 'TARGET_ADMISSION_INVALID')
        if export_error is not None:
            raise export_error
        closure_sha, external = _closure(target, inventory_hash, record_bytes, generated, export_path)
        return {'outcome': 'RESTORED_STOPPED_PENDING_SEMANTIC_READBACK',
                'credit': 'SYNTHETIC_RAW_G2_ONLY', 'restore_id': target_admission['restore_id'],
                'recovery_point_id': bundle['payload']['recovery_point_id'],
                'backup_operation_id': bundle['payload']['backup_operation_id'],
                'restored_payload_inventory_sha256': inventory_hash,
                'new_install_id': new_local['new_install_id'],
                'genesis_operation_id': new_local['genesis_operation_id'],
                'genesis_current_sha256': new_local['genesis_current_sha256'],
                'fresh_local_CAS_sha256': new_local['fresh_local_CAS_canonical_value_sha256'],
                'effect_disposition': effect['disposition'],
                'effect_reconciliation_sha256': effect['reconciliation_sha256'],
                'restore_mode': effect['mode'], 'restore_record_sha256': _sha(record_bytes),
                'closed_target_inventory_sha256': closure_sha,
                'external_record_sha256': None if external is None else external['sha256'],
                'start_eligible': False, 'start_calls': 0, 'external_effects': 0}
    except RecoveryG2Error:
        raise
    except Exception as exc:
        raise RecoveryG2Error('RESTORE_FAILED_INCOMPLETE') from exc


def readback_bundle(*, bundle, target, target_admission, effect_admission, genesis_factory,
                    external_record=None):
    bundle = _load_bundle(bundle)
    target = Path(target)
    target_sha = _sha(_canonical(target_admission))
    root_identity = _validate_target_admission(target_admission, bundle, target, check_empty=False)
    effect = _validate_effect(effect_admission, bundle, target_admission)
    mapping = _mapping(target, bundle)
    paths = _genesis_paths(genesis_factory, target_admission,
                           set(mapping['entries']) | set(mapping['directories']))
    require(not (target / INCOMPLETE_PATH).exists(), 'RESTORE_FAILED_INCOMPLETE')
    internal = target / PROVENANCE_PATH
    try:
        record_bytes = g1._read_small_file(internal)
        record = g1.strict_json_loads(record_bytes)
        require(_canonical(record) == record_bytes, 'RESTORE_PROVENANCE_MISMATCH')
    except (OSError, ValueError, g1.RecoveryFormatError) as exc:
        raise RecoveryG2Error('RESTORE_PROVENANCE_MISMATCH') from exc
    inventory_hash, actual, generated = _inventory(target, bundle, mapping, paths, set())
    new_local = _verify_genesis(target, bundle, target_admission, paths, root_identity,
                                inventory_hash, genesis_factory, False)
    _validate_provenance(record, bundle, target, target_admission, effect, inventory_hash,
                         new_local, target_sha)
    export_path = None
    expected_export = target_admission['expected_export']
    if external_record is not None:
        export_path = Path(external_record)
        require(expected_export is not None and expected_export['path'] == str(export_path),
                'RESTORE_RECORD_EXPORT_MISMATCH')
        require(g1._read_small_file(export_path) == record_bytes,
                'RESTORE_RECORD_EXPORT_MISMATCH')
        export_evidence = 'BYTE_IDENTICAL_EXTERNAL_VERIFIED'
    elif expected_export is None:
        export_evidence = 'NOT_REQUESTED'
    elif os.path.lexists(expected_export['path']):
        export_evidence = 'ADMITTED_EXPORT_NOT_SUPPLIED'
    else:
        export_evidence = 'ADMITTED_EXPORT_NOT_PRESENT_INTERNAL_ONLY'
    closure_sha, external = _closure(target, inventory_hash, record_bytes, generated, export_path)
    return {'outcome': 'RAW_READBACK_PASS_STOPPED_NO_START_AUTHORITY',
            'credit': 'SYNTHETIC_RAW_G2_ONLY', 'semantic_readback': 'DEFERRED_G3',
            'restore_id': record['restore_id'], 'recovery_point_id': record['recovery_point_id'],
            'restore_record_sha256': _sha(record_bytes),
            'external_record_sha256': 'NOT_SUPPLIED' if external is None else external['sha256'],
            'export_evidence': export_evidence, 'expected_export': expected_export,
            'restored_payload_inventory_sha256': inventory_hash,
            'closed_target_inventory_sha256': closure_sha,
            'gateway_state_byte_exact': True, 'unknown_classes_preserved': True,
            'new_delivery_attempts': 0, 'new_ACKs': 0, 'new_resume_dispatches': 0,
            'start_eligible': False}
