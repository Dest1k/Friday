"""Recovery G1 format primitives; no source admission, restore or runtime integration."""

import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
import unicodedata
import uuid


PAYLOAD_SCHEMA = 'friday.product-backup-payload.v2'
BUNDLE_SCHEMA = 'friday.product-backup-bundle.v2'
SEAL_SCHEMA = 'friday.product-backup-seal.v2'
JSON_COMBINED_LIMIT = 64 * 1024**2
ENTRY_LIMIT = 250_000
FILE_SIZE_LIMIT = 4 * 1024**3
TOTAL_PAYLOAD_LIMIT = 64 * 1024**3
PATH_BYTES_LIMIT = 4096
STREAM_CHUNK_LIMIT = 1024**2
COPY_CHUNK_BYTES = 64 * 1024
SPACE_MEMBER_OVERHEAD = 64 * 1024
SPACE_SEAL_OVERHEAD = 64 * 1024
SPACE_RESERVE_BYTES = 16 * 1024**2
POINT_KINDS = {'P0', 'P1'}
COMPARISON_CLASSES = {'RELEASE_CONTENT', 'MUTABLE_STATE', 'HISTORICAL_RECORD', 'PROTECTED_DESCRIPTOR'}
FILE_MODES = {0o400, 0o500, 0o600, 0o700}
DIRECTORY_MODES = {0o500, 0o700}
SHA = re.compile(r'[0-9a-f]{64}')
TOKEN = re.compile(r'[a-z][a-z0-9-]{0,127}')
ROLE = re.compile(r'[a-z][a-z0-9-]{0,63}')
UPPER_TOKEN = re.compile(r'[A-Z][A-Z0-9_]{0,127}')
UUID_TEXT = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
POINT_ID = re.compile(rf'rp-{UUID_TEXT}')
OPERATION_ID = re.compile(rf'backup-{UUID_TEXT}')
JSON_NAMES = ('payload-manifest.json', 'metadata/observed-format.json',
              'metadata/runtime-install-receipt.json', 'manifest.json')
SNAPSHOT_FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns',
                   'st_uid', 'st_gid', 'st_nlink')


class RecoveryFormatError(ValueError):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def require(condition, reason):
    if not condition:
        raise RecoveryFormatError(reason)


def _integer(value):
    return type(value) is int and -(2**63) <= value < 2**63


def _validate_json_tree(value, depth=0):
    require(depth <= 64, 'INVALID_JSON')
    if value is None or type(value) in (str, bool):
        return
    if _integer(value):
        return
    if type(value) is list:
        for item in value:
            _validate_json_tree(item, depth + 1)
        return
    if type(value) is dict:
        for key, item in value.items():
            require(type(key) is str, 'INVALID_JSON')
            _validate_json_tree(key, depth + 1)
            _validate_json_tree(item, depth + 1)
        return
    raise RecoveryFormatError('INVALID_JSON')


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'INVALID_JSON')
        result[key] = value
    return result


def _reject_constant(_value):
    raise RecoveryFormatError('INVALID_JSON')


def _reject_float(_value):
    raise RecoveryFormatError('INVALID_JSON')


def strict_json_loads(data):
    require(type(data) is bytes and len(data) <= JSON_COMBINED_LIMIT, 'SIZE_LIMIT_EXCEEDED')
    try:
        text = data.decode('utf-8')
        value = json.loads(text, object_pairs_hook=_unique_pairs,
                           parse_constant=_reject_constant, parse_float=_reject_float)
    except RecoveryFormatError:
        raise
    except (UnicodeError, ValueError, TypeError) as exc:
        raise RecoveryFormatError('INVALID_JSON') from exc
    _validate_json_tree(value)
    return value


def strict_json_bytes(value):
    _validate_json_tree(value)
    try:
        return json.dumps(value, sort_keys=True, separators=(',', ':'),
                          ensure_ascii=False, allow_nan=False).encode('utf-8')
    except (UnicodeError, ValueError, TypeError) as exc:
        raise RecoveryFormatError('INVALID_JSON') from exc


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _valid_hash(value):
    return type(value) is str and SHA.fullmatch(value) is not None


def _closed(value, fields, reason='SCHEMA_MISMATCH'):
    require(type(value) is dict and set(value) == set(fields), reason)


def _snapshot(info):
    return tuple(getattr(info, field) for field in SNAPSHOT_FIELDS)


def _no_symlink_components(path):
    require(isinstance(path, Path) and path.is_absolute() and '..' not in path.parts
            and path != Path('/'), 'PATH_UNSUPPORTED')
    current = Path('/')
    for component in path.parts[1:]:
        current = current / component
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode), 'PATH_UNSUPPORTED')
    return path


def _open_nofollow(path, *, directory=False, dir_fd=None):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    flags |= getattr(os, 'O_NOATIME', 0)
    if directory:
        flags |= os.O_DIRECTORY
    try:
        return os.open(path, flags, dir_fd=dir_fd)
    except OSError as exc:
        if exc.errno in (40, 20):
            raise RecoveryFormatError('PATH_UNSUPPORTED') from exc
        raise


def _metadata(info, *, directory):
    mode = stat.S_IMODE(info.st_mode)
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode),
            'UNSUPPORTED_METADATA')
    require(info.st_uid == os.getuid() and info.st_gid == os.getgid(), 'UNSUPPORTED_METADATA')
    require(mode in (DIRECTORY_MODES if directory else FILE_MODES), 'UNSUPPORTED_METADATA')
    require(directory or info.st_nlink == 1, 'UNSUPPORTED_METADATA')
    return {'mode': mode, 'uid': info.st_uid, 'gid': info.st_gid,
            'nlink': info.st_nlink, 'mtime_ns': info.st_mtime_ns}


def _check_xattrs(fd):
    try:
        attributes = os.listxattr(fd)
    except (AttributeError, NotImplementedError) as exc:
        raise RecoveryFormatError('UNSUPPORTED_METADATA') from exc
    require(not attributes, 'UNSUPPORTED_METADATA')


def _read_fd(fd, size):
    chunk = min(COPY_CHUNK_BYTES, STREAM_CHUNK_LIMIT)
    require(chunk > 0, 'SIZE_LIMIT_EXCEEDED')
    return os.read(fd, min(size, chunk))


def _hash_open_file(fd, expected_size):
    digest = hashlib.sha256()
    total = 0
    before = os.fstat(fd)
    while True:
        data = _read_fd(fd, STREAM_CHUNK_LIMIT)
        if not data:
            break
        total += len(data)
        require(total <= expected_size, 'SOURCE_METADATA_CHANGED')
        digest.update(data)
    after = os.fstat(fd)
    require(_snapshot(before) == _snapshot(after) and total == expected_size,
            'SOURCE_METADATA_CHANGED')
    return digest.hexdigest()


def _hash_path(path, *, archive=False):
    if not archive:
        fd = _open_nofollow(path)
        try:
            size = os.fstat(fd).st_size
            return _hash_open_file(fd, size)
        finally:
            os.close(fd)
    fd = None
    primary = None
    close_error = None
    try:
        try:
            fd = _open_nofollow(path)
        except OSError as exc:
            raise RecoveryFormatError('ARCHIVE_DESCRIPTOR_OPEN_FAILED') from exc
        size = os.fstat(fd).st_size
        result = _hash_open_file(fd, size)
    except RecoveryFormatError as exc:
        primary = exc
    except OSError as exc:
        primary = RecoveryFormatError('ARCHIVE_DESCRIPTOR_READ_FAILED')
        primary.__cause__ = exc
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError as exc:
                close_error = exc
    if primary is not None:
        if close_error is not None:
            primary.descriptor_close_error = close_error
        raise primary
    if close_error is not None:
        raise RecoveryFormatError('ARCHIVE_DESCRIPTOR_CLOSE_FAILED') from close_error
    return result


def _read_small_file(path):
    fd = _open_nofollow(path)
    try:
        before = os.fstat(fd)
        _metadata(before, directory=False)
        require(before.st_size <= JSON_COMBINED_LIMIT, 'SIZE_LIMIT_EXCEEDED')
        chunks, total = [], 0
        while True:
            data = _read_fd(fd, JSON_COMBINED_LIMIT + 1 - total)
            if not data:
                break
            chunks.append(data)
            total += len(data)
            require(total <= JSON_COMBINED_LIMIT, 'SIZE_LIMIT_EXCEEDED')
        after = os.fstat(fd)
        require(_snapshot(before) == _snapshot(after) and total == before.st_size,
                'SOURCE_METADATA_CHANGED')
        return b''.join(chunks)
    finally:
        os.close(fd)


def _write_file(path, data, mode=0o600):
    fd = os.open(path, os.O_WRONLY | os.O_EXCL | os.O_CREAT | os.O_NOFOLLOW, mode)
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
        os.fchmod(fd, mode)
        os.fsync(fd)
    finally:
        os.close(fd)


def _sync_dir(path):
    fd = _open_nofollow(path, directory=True)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def new_backup_operation_id():
    return f'backup-{uuid.uuid4()}'


def validate_point_identity(recovery_point_id, backup_operation_id, source_cut_id):
    require(type(recovery_point_id) is str and POINT_ID.fullmatch(recovery_point_id),
            'RECOVERY_POINT_IDENTITY_MISMATCH')
    require(type(backup_operation_id) is str and OPERATION_ID.fullmatch(backup_operation_id),
            'RECOVERY_POINT_IDENTITY_MISMATCH')
    require(type(source_cut_id) is str and TOKEN.fullmatch(source_cut_id),
            'RECOVERY_POINT_IDENTITY_MISMATCH')
    require(len({recovery_point_id, backup_operation_id, source_cut_id}) == 3,
            'RECOVERY_POINT_IDENTITY_MISMATCH')


def safe_relative_path(value):
    require(type(value) is str and value and not value.startswith('/'), 'PATH_UNSUPPORTED')
    require('\0' not in value and unicodedata.normalize('NFC', value) == value,
            'PATH_UNSUPPORTED')
    require(not any(unicodedata.category(char) == 'Cc' for char in value), 'PATH_UNSUPPORTED')
    try:
        encoded = value.encode('utf-8')
    except UnicodeError as exc:
        raise RecoveryFormatError('PATH_UNSUPPORTED') from exc
    require(len(encoded) <= PATH_BYTES_LIMIT, 'PATH_UNSUPPORTED')
    parts = value.split('/')
    require(all(part not in ('', '.', '..') for part in parts), 'PATH_UNSUPPORTED')
    require(PurePosixPath(value).as_posix() == value, 'PATH_UNSUPPORTED')
    return value


def _parent_pin(value):
    if value is None:
        return
    _closed(value, ('recovery_point_id', 'payload_manifest_sha256', 'manifest_sha256'))
    require(POINT_ID.fullmatch(value['recovery_point_id']) is not None
            and _valid_hash(value['payload_manifest_sha256'])
            and _valid_hash(value['manifest_sha256']), 'RECOVERY_POINT_IDENTITY_MISMATCH')


def _limits():
    return {'json_bytes': JSON_COMBINED_LIMIT, 'entries': ENTRY_LIMIT,
            'file_bytes': FILE_SIZE_LIMIT, 'total_bytes': TOTAL_PAYLOAD_LIMIT,
            'path_bytes': PATH_BYTES_LIMIT, 'chunk_bytes': STREAM_CHUNK_LIMIT}


def _validate_limits(value):
    _closed(value, ('json_bytes', 'entries', 'file_bytes', 'total_bytes', 'path_bytes', 'chunk_bytes'))
    require(value == _limits(), 'SIZE_LIMIT_EXCEEDED')


def _role(value):
    return type(value) is str and ROLE.fullmatch(value) is not None


def _comparison_for_role(role_kind):
    if role_kind in {'CODE', 'RELEASE_STORE'}:
        return 'RELEASE_CONTENT'
    if role_kind == 'UPDATE_HISTORY':
        return 'HISTORICAL_RECORD'
    return 'MUTABLE_STATE'


def _walk_directory(fd, comparison_class, role_id, relative, entries, totals):
    names = sorted(os.scandir(fd), key=lambda item: item.name)
    for child in names:
        safe_relative_path(child.name)
        child_relative = child.name if not relative else f'{relative}/{child.name}'
        before = os.stat(child.name, dir_fd=fd, follow_symlinks=False)
        require(not stat.S_ISLNK(before.st_mode), 'PATH_UNSUPPORTED')
        directory = stat.S_ISDIR(before.st_mode)
        require(directory or stat.S_ISREG(before.st_mode), 'UNSUPPORTED_METADATA')
        child_fd = _open_nofollow(child.name, directory=directory, dir_fd=fd)
        try:
            opened = os.fstat(child_fd)
            require(_snapshot(before) == _snapshot(opened), 'SOURCE_METADATA_CHANGED')
            metadata = _metadata(opened, directory=directory)
            _check_xattrs(child_fd)
            row = {'role_id': role_id, 'path': child_relative,
                   'entry_kind': 'directory' if directory else 'file',
                   'presence': 'PRESENT_POPULATED', 'bytes': opened.st_size if not directory else 0,
                   'sha256': None, **metadata,
                   'comparison_class': comparison_class}
            if directory:
                row['bytes'] = 0
                entries.append(row)
                count = _walk_directory(child_fd, comparison_class, role_id, child_relative, entries, totals)
                row['presence'] = 'PRESENT_EMPTY' if count == 0 else 'PRESENT_POPULATED'
            else:
                require(opened.st_size <= FILE_SIZE_LIMIT, 'SIZE_LIMIT_EXCEEDED')
                row['presence'] = 'PRESENT_EMPTY' if opened.st_size == 0 else 'PRESENT_POPULATED'
                row['sha256'] = _hash_open_file(child_fd, opened.st_size)
                after_path = os.stat(child.name, dir_fd=fd, follow_symlinks=False)
                require(_snapshot(opened) == _snapshot(after_path), 'SOURCE_METADATA_CHANGED')
                entries.append(row)
                totals[0] += opened.st_size
                require(totals[0] <= TOTAL_PAYLOAD_LIMIT, 'SIZE_LIMIT_EXCEEDED')
            require(len(entries) <= ENTRY_LIMIT, 'SIZE_LIMIT_EXCEEDED')
        finally:
            os.close(child_fd)
    return len(names)


def inventory_roots(roots, *, recovery_point_id, backup_operation_id, source_cut_id,
                    point_kind='P0', parent_p0=None, required_absences=(), source_observations=None):
    validate_point_identity(recovery_point_id, backup_operation_id, source_cut_id)
    require(point_kind in POINT_KINDS and ((point_kind == 'P0') == (parent_p0 is None)),
            'RECOVERY_POINT_IDENTITY_MISMATCH')
    _parent_pin(parent_p0)
    if parent_p0 is not None:
        require(parent_p0['recovery_point_id'] != recovery_point_id,
                'RECOVERY_POINT_IDENTITY_MISMATCH')
    require(type(roots) in (list, tuple) and roots, 'INVENTORY_INCOMPLETE')
    entries, normalized_roots, seen_roles, seen_paths = [], [], set(), set()
    totals = [0]
    for root in roots:
        _closed(root, ('role_id', 'role_kind', 'source_path', 'target_role'))
        role_id = root['role_id']
        require(_role(role_id) and role_id not in seen_roles, 'INVENTORY_INCOMPLETE')
        require(type(root['role_kind']) is str and UPPER_TOKEN.fullmatch(root['role_kind'])
                and _role(root['target_role']), 'INVENTORY_INCOMPLETE')
        require(type(root['source_path']) is str, 'PATH_UNSUPPORTED')
        source = _no_symlink_components(Path(root['source_path']))
        require(str(source) not in seen_paths, 'INVENTORY_INCOMPLETE')
        seen_roles.add(role_id)
        seen_paths.add(str(source))
        fd = _open_nofollow(source, directory=True)
        try:
            info = os.fstat(fd)
            metadata = _metadata(info, directory=True)
            _check_xattrs(fd)
            normalized = dict(root)
            normalized.update(metadata)
            _walk_directory(fd, _comparison_for_role(root['role_kind']), role_id, '', entries, totals)
            require(_snapshot(info) == _snapshot(os.fstat(fd)), 'SOURCE_METADATA_CHANGED')
            normalized_roots.append(normalized)
        finally:
            os.close(fd)
    absences, absence_keys = [], set()
    for item in required_absences:
        _closed(item, ('role_id', 'path', 'absence_class'))
        require(item['role_id'] in seen_roles and safe_relative_path(item['path'])
                and type(item['absence_class']) is str
                and UPPER_TOKEN.fullmatch(item['absence_class']), 'REQUIRED_ABSENCE_VIOLATED')
        key = item['role_id'], item['path']
        require(key not in absence_keys, 'REQUIRED_ABSENCE_VIOLATED')
        absence_keys.add(key)
        root = next(row for row in normalized_roots if row['role_id'] == item['role_id'])
        candidate = Path(root['source_path']) / item['path']
        _no_symlink_components(candidate.parent)
        require(not os.path.lexists(candidate), 'REQUIRED_ABSENCE_VIOLATED')
        absences.append(dict(item))
    require(len(entries) + len(absences) <= ENTRY_LIMIT, 'SIZE_LIMIT_EXCEEDED')
    manifest = {'schema': PAYLOAD_SCHEMA, 'format_version': 2,
                'recovery_point_id': recovery_point_id, 'backup_operation_id': backup_operation_id,
                'source_cut_id': source_cut_id, 'point_kind': point_kind, 'parent_p0': parent_p0,
                'layout_sha256': _hash(strict_json_bytes([
                    {'role_id': row['role_id'], 'source_path': row['source_path']}
                    for row in normalized_roots])),
                'roots': normalized_roots, 'entries': entries, 'absences': absences,
                'source_observations': source_observations or {'synthetic': True},
                'limits': _limits()}
    validate_payload_manifest(manifest)
    return manifest


def _validate_directory_roster(entries, absences):
    by_key = {(entry['role_id'], entry['path']): entry for entry in entries}
    children = {key: set() for key, entry in by_key.items() if entry['entry_kind'] == 'directory'}
    for (role_id, path), entry in by_key.items():
        parts = path.split('/')
        for index in range(1, len(parts)):
            parent = role_id, '/'.join(parts[:index])
            require(parent in by_key and by_key[parent]['entry_kind'] == 'directory',
                    'DIRECTORY_CHILD_ROSTER_MISMATCH')
            if index == len(parts) - 1:
                children[parent].add((role_id, path))
    for key, expected_children in children.items():
        expected = 'PRESENT_EMPTY' if not expected_children else 'PRESENT_POPULATED'
        require(by_key[key]['presence'] == expected, 'DIRECTORY_CHILD_ROSTER_MISMATCH')
    for absence in absences:
        role_id, path = absence['role_id'], absence['path']
        prefix = path + '/'
        require(not any(member_role == role_id
                        and (member_path == path or member_path.startswith(prefix))
                        for member_role, member_path in by_key), 'REQUIRED_ABSENCE_VIOLATED')


def validate_payload_manifest(manifest):
    _closed(manifest, ('schema', 'format_version', 'recovery_point_id', 'backup_operation_id',
                       'source_cut_id', 'point_kind', 'parent_p0', 'layout_sha256', 'roots',
                       'entries', 'absences', 'source_observations', 'limits'))
    require(manifest['schema'] == PAYLOAD_SCHEMA and manifest['format_version'] == 2
            and _valid_hash(manifest['layout_sha256']), 'SCHEMA_MISMATCH')
    validate_point_identity(manifest['recovery_point_id'], manifest['backup_operation_id'],
                            manifest['source_cut_id'])
    require(manifest['point_kind'] in POINT_KINDS
            and ((manifest['point_kind'] == 'P0') == (manifest['parent_p0'] is None)),
            'RECOVERY_POINT_IDENTITY_MISMATCH')
    _parent_pin(manifest['parent_p0'])
    if manifest['parent_p0'] is not None:
        require(manifest['parent_p0']['recovery_point_id'] != manifest['recovery_point_id'],
                'RECOVERY_POINT_IDENTITY_MISMATCH')
    _validate_limits(manifest['limits'])
    require(type(manifest['source_observations']) is dict, 'SCHEMA_MISMATCH')
    _forbidden_forward_refs(manifest['source_observations'])
    require(type(manifest['roots']) is list and manifest['roots']
            and type(manifest['entries']) is list and type(manifest['absences']) is list,
            'INVENTORY_INCOMPLETE')
    roles, root_paths = set(), set()
    for root in manifest['roots']:
        _closed(root, ('role_id', 'role_kind', 'source_path', 'target_role', 'mode', 'uid', 'gid',
                       'nlink', 'mtime_ns'))
        require(_role(root['role_id']) and root['role_id'] not in roles
                and type(root['role_kind']) is str and UPPER_TOKEN.fullmatch(root['role_kind'])
                and _role(root['target_role']), 'INVENTORY_INCOMPLETE')
        require(type(root['source_path']) is str and Path(root['source_path']).is_absolute()
                and '..' not in Path(root['source_path']).parts and root['source_path'] != '/'
                and root['source_path'] not in root_paths, 'PATH_UNSUPPORTED')
        require(root['mode'] in DIRECTORY_MODES and root['uid'] == os.getuid()
                and root['gid'] == os.getgid() and _integer(root['nlink']) and root['nlink'] >= 1
                and _integer(root['mtime_ns']) and root['mtime_ns'] >= 0, 'UNSUPPORTED_METADATA')
        roles.add(root['role_id'])
        root_paths.add(root['source_path'])
    keys, total = set(), 0
    for entry in manifest['entries']:
        _closed(entry, ('role_id', 'path', 'entry_kind', 'presence', 'bytes', 'sha256', 'mode',
                        'uid', 'gid', 'nlink', 'mtime_ns', 'comparison_class'))
        require(entry['role_id'] in roles and safe_relative_path(entry['path'])
                and entry['entry_kind'] in ('file', 'directory')
                and entry['presence'] in ('PRESENT_EMPTY', 'PRESENT_POPULATED')
                and _integer(entry['bytes']) and entry['bytes'] >= 0
                and entry['comparison_class'] in COMPARISON_CLASSES, 'SCHEMA_MISMATCH')
        key = entry['role_id'], entry['path']
        require(key not in keys, 'INVENTORY_INCOMPLETE')
        keys.add(key)
        directory = entry['entry_kind'] == 'directory'
        require((entry['sha256'] is None if directory else _valid_hash(entry['sha256']))
                and entry['mode'] in (DIRECTORY_MODES if directory else FILE_MODES)
                and entry['uid'] == os.getuid() and entry['gid'] == os.getgid()
                and _integer(entry['nlink']) and entry['nlink'] >= 1
                and _integer(entry['mtime_ns']) and entry['mtime_ns'] >= 0,
                'UNSUPPORTED_METADATA')
        if directory:
            require(entry['bytes'] == 0, 'SCHEMA_MISMATCH')
        else:
            require(entry['bytes'] <= FILE_SIZE_LIMIT and entry['nlink'] == 1
                    and ((entry['bytes'] == 0) == (entry['presence'] == 'PRESENT_EMPTY')),
                    'SCHEMA_MISMATCH')
            total += entry['bytes']
            require(total <= TOTAL_PAYLOAD_LIMIT, 'SIZE_LIMIT_EXCEEDED')
    for absence in manifest['absences']:
        _closed(absence, ('role_id', 'path', 'absence_class'))
        require(absence['role_id'] in roles and safe_relative_path(absence['path'])
                and type(absence['absence_class']) is str
                and UPPER_TOKEN.fullmatch(absence['absence_class'])
                and (absence['role_id'], absence['path']) not in keys,
                'REQUIRED_ABSENCE_VIOLATED')
        require((absence['role_id'], absence['path']) not in {(a['role_id'], a['path'])
                for a in manifest['absences'] if a is not absence}, 'REQUIRED_ABSENCE_VIOLATED')
    _validate_directory_roster(manifest['entries'], manifest['absences'])
    require(len(manifest['entries']) + len(manifest['absences']) <= ENTRY_LIMIT,
            'SIZE_LIMIT_EXCEEDED')
    return manifest


def _forbidden_forward_refs(value):
    if type(value) is dict:
        for key, child in value.items():
            require(key not in {'manifest_sha256', 'archive_sha256', 'seal_sha256'},
                    'ACYCLIC_REFERENCE_MISMATCH')
            _forbidden_forward_refs(child)
    elif type(value) is list:
        for child in value:
            _forbidden_forward_refs(child)


def _observed(value, payload):
    require(type(value) is dict, 'SCHEMA_MISMATCH')
    require(value.get('recovery_point_id') == payload['recovery_point_id']
            and value.get('backup_operation_id') == payload['backup_operation_id']
            and value.get('payload_manifest_sha256') == _hash(strict_json_bytes(payload)),
            'ACYCLIC_REFERENCE_MISMATCH')
    if 'backup_id' in value:
        require(value['backup_id'] == payload['recovery_point_id'], 'RECOVERY_POINT_IDENTITY_MISMATCH')
    _forbidden_forward_refs(value)


def _release_pin(value):
    _closed(value, ('release_id', 'manifest_sha256'))
    require(_valid_hash(value['release_id']) and _valid_hash(value['manifest_sha256']),
            'SCHEMA_MISMATCH')


def _source_cut(value, payload):
    _closed(value, ('cut_id', 'cut_sha256', 'point_kind', 'stopped_at',
                    'source_live_observation_sha256', 'writer_exclusion_sha256'))
    require(value['cut_id'] == payload['source_cut_id'] and value['point_kind'] == payload['point_kind']
            and _valid_hash(value['cut_sha256']) and type(value['stopped_at']) is str
            and value['stopped_at'] and _valid_hash(value['source_live_observation_sha256'])
            and _valid_hash(value['writer_exclusion_sha256']), 'SCHEMA_MISMATCH')


def validate_final_manifest(manifest, payload=None):
    _closed(manifest, ('schema', 'recovery_point_id', 'backup_operation_id', 'payload_manifest_sha256',
                       'observed_format_sha256', 'runtime_install_receipt_sha256',
                       'semantic_contract_sha256', 'source_cut', 'parent_p0', 'release_selection',
                       'logical_data', 'protected_roles', 'historical_live'))
    require(manifest['schema'] == BUNDLE_SCHEMA
            and _valid_hash(manifest['payload_manifest_sha256'])
            and _valid_hash(manifest['observed_format_sha256'])
            and _valid_hash(manifest['runtime_install_receipt_sha256'])
            and _valid_hash(manifest['semantic_contract_sha256']), 'SCHEMA_MISMATCH')
    require(type(manifest['protected_roles']) is list and type(manifest['historical_live']) is dict,
            'SCHEMA_MISMATCH')
    _parent_pin(manifest['parent_p0'])
    selection = manifest['release_selection']
    _closed(selection, ('current', 'previous', 'journal_referenced'))
    _release_pin(selection['current'])
    if selection['previous'] is not None:
        _release_pin(selection['previous'])
    require(type(selection['journal_referenced']) is list, 'SCHEMA_MISMATCH')
    for pin in selection['journal_referenced']:
        _release_pin(pin)
    _closed(manifest['logical_data'], ('cohort_descriptor_sha256', 'generation_declaration_sha256'))
    require(_valid_hash(manifest['logical_data']['cohort_descriptor_sha256'])
            and _valid_hash(manifest['logical_data']['generation_declaration_sha256']), 'SCHEMA_MISMATCH')
    if payload is not None:
        require(manifest['recovery_point_id'] == payload['recovery_point_id']
                and manifest['backup_operation_id'] == payload['backup_operation_id']
                and manifest['payload_manifest_sha256'] == _hash(strict_json_bytes(payload))
                and manifest['parent_p0'] == payload['parent_p0'], 'RECOVERY_POINT_IDENTITY_MISMATCH')
        _source_cut(manifest['source_cut'], payload)
    return manifest


def build_final_manifest(payload, observed_bytes, runtime_receipt_bytes, *, semantic_contract_sha256,
                         source_cut, release_selection, logical_data, protected_roles=(),
                         historical_live=None):
    validate_payload_manifest(payload)
    observed = strict_json_loads(observed_bytes)
    strict_json_loads(runtime_receipt_bytes)
    _observed(observed, payload)
    manifest = {'schema': BUNDLE_SCHEMA, 'recovery_point_id': payload['recovery_point_id'],
                'backup_operation_id': payload['backup_operation_id'],
                'payload_manifest_sha256': _hash(strict_json_bytes(payload)),
                'observed_format_sha256': _hash(observed_bytes),
                'runtime_install_receipt_sha256': _hash(runtime_receipt_bytes),
                'semantic_contract_sha256': semantic_contract_sha256, 'source_cut': source_cut,
                'parent_p0': payload['parent_p0'], 'release_selection': release_selection,
                'logical_data': logical_data, 'protected_roles': list(protected_roles),
                'historical_live': historical_live or {'current_sha256': None,
                    'journal_tree_sha256': None, 'CAS_sha256': None,
                    'absence_reason': 'synthetic-format-only'}}
    validate_final_manifest(manifest, payload)
    return manifest


def _json_member(data):
    return {'kind': 'file', 'bytes': len(data), 'sha256': _hash(data), 'mode': 0o400,
            'uid': os.getuid(), 'gid': os.getgid(), 'mtime_ns': 0, 'data': data}


def _expected_members(payload, observed_bytes, runtime_bytes, final_bytes):
    expected = {name: _json_member(data) for name, data in zip(JSON_NAMES, (
        strict_json_bytes(payload), observed_bytes, runtime_bytes, final_bytes), strict=True)}
    for root in payload['roots']:
        expected[f"payload/{root['role_id']}"] = {'kind': 'directory', 'mode': root['mode'],
            'uid': root['uid'], 'gid': root['gid'], 'mtime_ns': root['mtime_ns'], 'root': root}
    for entry in payload['entries']:
        row = {'kind': entry['entry_kind'], 'mode': entry['mode'], 'uid': entry['uid'],
               'gid': entry['gid'], 'mtime_ns': entry['mtime_ns'], 'entry': entry}
        if entry['entry_kind'] == 'file':
            row.update(bytes=entry['bytes'], sha256=entry['sha256'])
        expected[f"payload/{entry['role_id']}/{entry['path']}"] = row
    return expected


def _tarinfo(name, row):
    info = tarfile.TarInfo(name)
    info.type = tarfile.DIRTYPE if row['kind'] == 'directory' else tarfile.REGTYPE
    info.size = 0 if row['kind'] == 'directory' else row['bytes']
    info.mode = row['mode']
    info.uid = row['uid']
    info.gid = row['gid']
    info.mtime = row['mtime_ns'] // 1_000_000_000
    info.uname = ''
    info.gname = ''
    info.pax_headers = {'FRIDAY.mtime_ns': str(row['mtime_ns'])}
    return info


class _HashingReader:
    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()
        self.total = 0

    def read(self, size=-1):
        chunk = min(COPY_CHUNK_BYTES, STREAM_CHUNK_LIMIT)
        if size is None or size < 0:
            size = chunk
        size = min(size, STREAM_CHUNK_LIMIT)
        chunks, total = [], 0
        while total < size:
            data = self.stream.read(min(size - total, chunk))
            if not data:
                break
            chunks.append(data)
            total += len(data)
            self.total += len(data)
            self.digest.update(data)
        return b''.join(chunks)


def _source_for_entry(payload, entry):
    root = next(row for row in payload['roots'] if row['role_id'] == entry['role_id'])
    return Path(root['source_path']) / entry['path']


def _check_source_file(path, row):
    _no_symlink_components(path)
    fd = _open_nofollow(path, directory=row['kind'] == 'directory')
    try:
        before = os.fstat(fd)
        metadata = _metadata(before, directory=row['kind'] == 'directory')
        expected = row.get('root') or row['entry']
        require(all(metadata[key] == expected[key] for key in ('mode', 'uid', 'gid', 'nlink', 'mtime_ns')),
                'SOURCE_METADATA_CHANGED')
        if row['kind'] == 'file':
            require(before.st_size == row['bytes'], 'SOURCE_METADATA_CHANGED')
        return fd, before
    except Exception:
        os.close(fd)
        raise


def _create_archive(path, payload, expected):
    fd = os.open(path, os.O_WRONLY | os.O_EXCL | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, 'wb', closefd=False, buffering=0) as raw:
            with tarfile.open(fileobj=raw, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                for name in sorted(expected):
                    row = expected[name]
                    info = _tarinfo(name, row)
                    if 'data' in row:
                        archive.addfile(info, io.BytesIO(row['data']))
                    elif row['kind'] == 'directory':
                        source = (Path(row['root']['source_path']) if 'root' in row
                                  else _source_for_entry(payload, row['entry']))
                        source_fd, before = _check_source_file(source, row)
                        try:
                            archive.addfile(info)
                            require(_snapshot(before) == _snapshot(os.fstat(source_fd)),
                                    'SOURCE_METADATA_CHANGED')
                        finally:
                            os.close(source_fd)
                    else:
                        source = _source_for_entry(payload, row['entry'])
                        source_fd, before = _check_source_file(source, row)
                        try:
                            with os.fdopen(source_fd, 'rb', closefd=False) as stream:
                                reader = _HashingReader(stream)
                                archive.addfile(info, reader)
                            require(reader.total == row['bytes'] and reader.digest.hexdigest() == row['sha256']
                                    and _snapshot(before) == _snapshot(os.fstat(source_fd)),
                                    'SOURCE_METADATA_CHANGED')
                        finally:
                            os.close(source_fd)
            os.fsync(fd)
    finally:
        os.close(fd)


def _prepare_bundle_dir(path):
    path = _no_symlink_components(path)
    if os.path.lexists(path):
        require(path.is_dir() and not any(path.iterdir()), 'OUTPUT_EXISTS')
        _metadata(path.stat(), directory=True)
        return path, False, path
    parent = path.parent
    require(parent.is_dir(), 'INPUT_UNAVAILABLE')
    _metadata(parent.stat(), directory=True)
    return path, True, parent


def _space_preflight(path, required_bytes):
    require(_integer(required_bytes) and required_bytes > 0, 'SPACE_PREFLIGHT_UNAVAILABLE')
    try:
        observed = os.statvfs(path)
    except (OSError, RuntimeError) as exc:
        raise RecoveryFormatError('SPACE_PREFLIGHT_UNAVAILABLE') from exc
    require(_integer(observed.f_frsize) and observed.f_frsize > 0
            and _integer(observed.f_bavail) and observed.f_bavail >= 0,
            'SPACE_PREFLIGHT_UNAVAILABLE')
    available = observed.f_frsize * observed.f_bavail
    require(available >= required_bytes, 'INSUFFICIENT_SPACE')


def _required_output_bytes(payload, expected, json_total):
    payload_bytes = sum(row['bytes'] for row in payload['entries'] if row['entry_kind'] == 'file')
    return (payload_bytes + 2 * json_total + len(expected) * SPACE_MEMBER_OVERHEAD
            + SPACE_SEAL_OVERHEAD + SPACE_RESERVE_BYTES + STREAM_CHUNK_LIMIT)


def write_bundle(directory, payload, observed_bytes, runtime_receipt_bytes, **final_facts):
    validate_payload_manifest(payload)
    observed = strict_json_loads(observed_bytes)
    _observed(observed, payload)
    strict_json_loads(runtime_receipt_bytes)
    final = build_final_manifest(payload, observed_bytes, runtime_receipt_bytes, **final_facts)
    payload_bytes, final_bytes = strict_json_bytes(payload), strict_json_bytes(final)
    json_total = len(payload_bytes) + len(observed_bytes) + len(runtime_receipt_bytes) + len(final_bytes)
    require(json_total <= JSON_COMBINED_LIMIT, 'SIZE_LIMIT_EXCEEDED')
    directory, create_root, space_path = _prepare_bundle_dir(Path(directory))
    expected = _expected_members(payload, observed_bytes, runtime_receipt_bytes, final_bytes)
    _space_preflight(space_path, _required_output_bytes(payload, expected, json_total))
    if create_root:
        directory.mkdir(mode=0o700)
    (directory / 'metadata').mkdir(mode=0o700)
    _write_file(directory / 'payload-manifest.json', payload_bytes)
    _write_file(directory / 'metadata/observed-format.json', observed_bytes)
    _write_file(directory / 'metadata/runtime-install-receipt.json', runtime_receipt_bytes)
    _write_file(directory / 'manifest.json', final_bytes)
    archive_path = directory / 'archive.tar'
    _create_archive(archive_path, payload, expected)
    archive_size = archive_path.stat().st_size
    seal = {'schema': SEAL_SCHEMA, 'recovery_point_id': payload['recovery_point_id'],
            'backup_operation_id': payload['backup_operation_id'], 'source_cut_id': payload['source_cut_id'],
            'point_kind': payload['point_kind'], 'parent_p0': payload['parent_p0'],
            'payload_manifest_sha256': _hash(payload_bytes),
            'observed_format_sha256': _hash(observed_bytes),
            'runtime_install_receipt_sha256': _hash(runtime_receipt_bytes),
            'manifest_sha256': _hash(final_bytes), 'archive_sha256': _hash_path(archive_path),
            'archive_bytes': archive_size, 'payload_entries': len(payload['entries']),
            'payload_bytes': sum(row['bytes'] for row in payload['entries'] if row['entry_kind'] == 'file')}
    seal_bytes = strict_json_bytes(seal)
    require(json_total + len(seal_bytes) <= JSON_COMBINED_LIMIT, 'SIZE_LIMIT_EXCEEDED')
    _write_file(directory / 'seal.json', seal_bytes)
    _sync_dir(directory / 'metadata')
    _sync_dir(directory)
    return verify_bundle(directory)


def _validate_seal(seal, payload, final, archive_path, observed_bytes, runtime_bytes):
    _closed(seal, ('schema', 'recovery_point_id', 'backup_operation_id', 'source_cut_id', 'point_kind',
                   'parent_p0', 'payload_manifest_sha256', 'observed_format_sha256',
                   'runtime_install_receipt_sha256', 'manifest_sha256', 'archive_sha256',
                   'archive_bytes', 'payload_entries', 'payload_bytes'))
    require(seal['schema'] == SEAL_SCHEMA, 'SCHEMA_MISMATCH')
    expected = {'recovery_point_id': payload['recovery_point_id'],
                'backup_operation_id': payload['backup_operation_id'],
                'source_cut_id': payload['source_cut_id'], 'point_kind': payload['point_kind'],
                'parent_p0': payload['parent_p0'],
                'payload_manifest_sha256': _hash(strict_json_bytes(payload)),
                'observed_format_sha256': _hash(observed_bytes),
                'runtime_install_receipt_sha256': _hash(runtime_bytes),
                'manifest_sha256': _hash(strict_json_bytes(final)),
                'archive_bytes': archive_path.stat().st_size,
                'payload_entries': len(payload['entries']),
                'payload_bytes': sum(row['bytes'] for row in payload['entries']
                                     if row['entry_kind'] == 'file')}
    require(all(seal[key] == value for key, value in expected.items()), 'SEAL_MISMATCH')
    require(_valid_hash(seal['archive_sha256']) and _integer(seal['archive_bytes'])
            and seal['archive_bytes'] >= 0, 'SEAL_MISMATCH')
    observed_archive_sha = _hash_path(archive_path, archive=True)
    require(observed_archive_sha == seal['archive_sha256'], 'ARCHIVE_INTEGRITY_FAILED')


def _member_metadata(member, row):
    require((member.isdir() and row['kind'] == 'directory')
            or (member.isreg() and row['kind'] == 'file'), 'UNSUPPORTED_METADATA')
    require(not member.issym() and not member.islnk(), 'UNSUPPORTED_METADATA')
    require(member.mode == row['mode'] and member.uid == row['uid'] and member.gid == row['gid'],
            'ARCHIVE_METADATA_MISMATCH')
    for key in member.pax_headers:
        lowered = key.lower()
        require('xattr' not in lowered and 'acl' not in lowered, 'UNSUPPORTED_METADATA')
    require(type(member.mtime) is int
            and member.mtime == row['mtime_ns'] // 1_000_000_000
            and member.pax_headers.get('FRIDAY.mtime_ns') == str(row['mtime_ns']),
            'ARCHIVE_METADATA_MISMATCH')


def _verify_archive(path, expected, absences):
    seen = set()
    archive_kinds = {}
    fd = None
    primary = None
    close_error = None
    try:
        try:
            fd = _open_nofollow(path)
        except OSError as exc:
            raise RecoveryFormatError('ARCHIVE_DESCRIPTOR_OPEN_FAILED') from exc
        with os.fdopen(fd, 'rb', closefd=False) as raw, tarfile.open(fileobj=raw, mode='r|') as archive:
            for member in archive:
                name = member.name
                safe_relative_path(name)
                require(name not in seen, 'ARCHIVE_DUPLICATE_MEMBER')
                seen.add(name)
                require(member.isreg() or member.isdir(), 'UNSUPPORTED_METADATA')
                require(name in expected, 'ARCHIVE_MEMBER_EXTRA')
                row = expected[name]
                _member_metadata(member, row)
                archive_kinds[name] = 'directory' if member.isdir() else 'file'
                if member.isdir():
                    require(member.size == 0, 'ARCHIVE_METADATA_MISMATCH')
                    continue
                require(member.size == row['bytes'], 'ARCHIVE_METADATA_MISMATCH')
                stream = archive.extractfile(member)
                require(stream is not None, 'ARCHIVE_MEMBER_MISSING')
                digest = hashlib.sha256()
                total = 0
                while True:
                    data = stream.read(min(COPY_CHUNK_BYTES, STREAM_CHUNK_LIMIT))
                    if not data:
                        break
                    total += len(data)
                    require(total <= row['bytes'], 'ARCHIVE_INTEGRITY_FAILED')
                    digest.update(data)
                require(total == row['bytes'], 'ARCHIVE_INTEGRITY_FAILED')
                if digest.hexdigest() != row['sha256']:
                    reason = 'ARCHIVE_JSON_COPY_MISMATCH' if name in JSON_NAMES else 'ARCHIVE_INTEGRITY_FAILED'
                    raise RecoveryFormatError(reason)
    except RecoveryFormatError as exc:
        primary = exc
    except (tarfile.TarError, EOFError) as exc:
        primary = RecoveryFormatError('ARCHIVE_TRUNCATED')
        primary.__cause__ = exc
    except OSError as exc:
        primary = RecoveryFormatError('ARCHIVE_DESCRIPTOR_READ_FAILED')
        primary.__cause__ = exc
    except Exception as exc:
        primary = exc
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError as exc:
                close_error = exc
    if primary is not None:
        if close_error is not None:
            primary.descriptor_close_error = close_error
        raise primary
    if close_error is not None:
        raise RecoveryFormatError('ARCHIVE_DESCRIPTOR_CLOSE_FAILED') from close_error
    require(seen == set(expected), 'ARCHIVE_MEMBER_MISSING')
    roster = []
    for name, kind in archive_kinds.items():
        row = expected[name]
        if 'entry' in row:
            roster.append({**row['entry'], 'entry_kind': kind})
    _validate_directory_roster(roster, absences)


def _bundle_file(path):
    require(path.is_file() and not path.is_symlink(), 'INPUT_UNAVAILABLE')
    return path


def _directory_names(path):
    fd = None
    primary = None
    close_error = None
    names = None
    try:
        try:
            fd = _open_nofollow(path, directory=True)
        except OSError as exc:
            raise RecoveryFormatError('BUNDLE_DIRECTORY_OPEN_FAILED') from exc
        before = os.fstat(fd)
        with os.scandir(fd) as entries:
            names = {entry.name for entry in entries}
        require(_snapshot(before) == _snapshot(os.fstat(fd)), 'SOURCE_METADATA_CHANGED')
    except RecoveryFormatError as exc:
        primary = exc
    except OSError as exc:
        primary = RecoveryFormatError('BUNDLE_DIRECTORY_READ_FAILED')
        primary.__cause__ = exc
    except Exception as exc:
        primary = exc
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError as exc:
                close_error = exc
    if primary is not None:
        if close_error is not None:
            primary.descriptor_close_error = close_error
        raise primary
    if close_error is not None:
        raise RecoveryFormatError('BUNDLE_DIRECTORY_CLOSE_FAILED') from close_error
    return names


def verify_bundle(directory):
    directory = _no_symlink_components(Path(directory))
    require(directory.is_dir(), 'INPUT_UNAVAILABLE')
    require(_directory_names(directory)
            == {'payload-manifest.json', 'metadata', 'manifest.json', 'archive.tar', 'seal.json'},
            'ARCHIVE_MEMBER_EXTRA')
    metadata = directory / 'metadata'
    require(metadata.is_dir() and not metadata.is_symlink()
            and _directory_names(metadata)
            == {'observed-format.json', 'runtime-install-receipt.json'}, 'ARCHIVE_MEMBER_EXTRA')
    payload_path = _bundle_file(directory / 'payload-manifest.json')
    observed_path = _bundle_file(metadata / 'observed-format.json')
    runtime_path = _bundle_file(metadata / 'runtime-install-receipt.json')
    final_path = _bundle_file(directory / 'manifest.json')
    seal_path = _bundle_file(directory / 'seal.json')
    archive_path = _bundle_file(directory / 'archive.tar')
    payload_bytes = _read_small_file(payload_path)
    observed_bytes = _read_small_file(observed_path)
    runtime_bytes = _read_small_file(runtime_path)
    final_bytes = _read_small_file(final_path)
    seal_bytes = _read_small_file(seal_path)
    require(sum(map(len, (payload_bytes, observed_bytes, runtime_bytes, final_bytes, seal_bytes)))
            <= JSON_COMBINED_LIMIT, 'SIZE_LIMIT_EXCEEDED')
    payload = validate_payload_manifest(strict_json_loads(payload_bytes))
    observed = strict_json_loads(observed_bytes)
    strict_json_loads(runtime_bytes)
    _observed(observed, payload)
    final = validate_final_manifest(strict_json_loads(final_bytes), payload)
    require(final['observed_format_sha256'] == _hash(observed_bytes)
            and final['runtime_install_receipt_sha256'] == _hash(runtime_bytes), 'SEAL_MISMATCH')
    seal = strict_json_loads(seal_bytes)
    require(strict_json_bytes(payload) == payload_bytes and strict_json_bytes(observed) == observed_bytes
            and strict_json_bytes(final) == final_bytes and strict_json_bytes(seal) == seal_bytes,
            'INVALID_JSON')
    _validate_seal(seal, payload, final, archive_path, observed_bytes, runtime_bytes)
    expected = _expected_members(payload, observed_bytes, runtime_bytes, final_bytes)
    _verify_archive(archive_path, expected, payload['absences'])
    return {'outcome': 'VERIFIED_RETRIEVABLE', 'credit': 'FORMAT_ONLY_NO_OPERATIONAL_P0_P1',
            'recovery_point_id': payload['recovery_point_id'],
            'backup_operation_id': payload['backup_operation_id'],
            'payload_manifest_sha256': seal['payload_manifest_sha256'],
            'manifest_sha256': seal['manifest_sha256'], 'archive_sha256': seal['archive_sha256'],
            'payload_entries': seal['payload_entries'], 'payload_bytes': seal['payload_bytes']}
