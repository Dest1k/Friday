"""Offline release-store and file-only installer primitives.

A matching hash proves bytes, not a publisher's authority. The only add
admission implemented here is the explicit in-process fixture test double.
"""

import contextlib
import ctypes
import fcntl
import errno
import hashlib
import json
import math
import os
import re
import stat
import time
import uuid
from collections import namedtuple
from pathlib import Path


MAX_JSON = 16 * 1024**2
_MAX_ENTRIES = 100_000
_MAX_DEPTH = 48
_MAX_FILE = 4 * 1024**3
_MAX_TREE = 16 * 1024**3
_CHUNK = 1024**2
_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_NOATIME = getattr(os, "O_NOATIME", 0)
_SHA = re.compile(r"[0-9a-f]{64}")
_GIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}")
_TREE_NAME = re.compile(r"[A-Za-z0-9_.@+=,-]{1,255}")
_RESERVED_IDS = frozenset({
    "admission", "aux", "con", "current", "latest", "manifest", "nul", "previous",
    "prn", "retire", "stage", "tmp",
    *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10)),
})

PRODUCT = "friday"
MANIFEST_FILE = "MANIFEST.json"
ADMISSION_FILE = "ADMISSION.json"
MANIFEST_KIND = "friday.product.release-manifest.v1"
ADMISSION_KIND = "friday.product.release-admission.v1"
ALLOCATION_KIND = "friday.product.release-allocation.v1"
_FixtureReleaseApproval = namedtuple("_FixtureReleaseApproval", "release_id manifest_sha admission_sha")


class ReleaseError(ValueError):
    """Fixed diagnostic reason. Never include a filename or input value."""

    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def _require(condition, reason):
    if not condition:
        raise ReleaseError(reason)


def _pairs(items):
    result = {}
    for key, value in items:
        _require(key not in result, "json_duplicate_key")
        result[key] = value
    return result


def _finite(value):
    parsed = float(value)
    _require(math.isfinite(parsed), "json_non_finite")
    return parsed


def _nonfinite(_):
    raise ReleaseError("json_non_finite")


def strict(raw):
    """Decode bounded strict UTF-8 JSON with duplicate/non-finite refusal."""
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_JSON, "json_size")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                           parse_float=_finite, parse_constant=_nonfinite)
        pending = [(value, 0)]
        nodes = 0
        while pending:
            item, depth = pending.pop()
            nodes += 1
            _require(depth <= _MAX_DEPTH and nodes <= 2_000_000, "json_limits")
            if type(item) in (dict, list):
                _require(nodes + len(pending) + len(item) <= 2_000_000, "json_limits")
            if type(item) is dict:
                for key in item:
                    key.encode("utf-8")
                pending.extend((child, depth + 1) for child in item.values())
            elif type(item) is list:
                pending.extend((child, depth + 1) for child in item)
            elif type(item) is str:
                item.encode("utf-8")
            elif type(item) is int:
                _require(-(2**63) <= item < 2**63, "json_integer_range")
        return value
    except ReleaseError:
        raise
    except (ValueError, RecursionError, OverflowError):
        raise ReleaseError("json_invalid") from None


def encoded(value):
    """Canonical representation for our own records and structured pin joins."""
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=True,
                          separators=(",", ":"), allow_nan=False).encode("ascii")
    except (TypeError, ValueError, RecursionError):
        raise ReleaseError("json_invalid") from None


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def release_id_valid(value):
    return type(value) is str and bool(_ID.fullmatch(value)) and value.lower() not in _RESERVED_IDS


def sha_valid(value):
    return type(value) is str and bool(_SHA.fullmatch(value))


def _member(name):
    _require(type(name) is str and name not in ("", ".", "..")
             and "/" not in name and "\\" not in name and "\x00" not in name
             and len(os.fsencode(name)) <= 255, "invalid_member")
    return name


def _tree_member(name):
    _member(name)
    _require(bool(_TREE_NAME.fullmatch(name)), "invalid_member")
    return name


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode)


def _version(info):
    return (*_identity(info), info.st_size, info.st_nlink, info.st_mtime_ns, info.st_ctime_ns)


def _mount(fd):
    # st_dev also matches a same-filesystem bind mount. The held fd records
    # the actual mount, without resolving an input path through procfs.
    with open(f"/proc/self/fdinfo/{fd}", encoding="ascii") as info:
        for line in info:
            if line.startswith("mnt_id:"):
                return int(line.split()[1])
    raise ReleaseError("mount_identity_unavailable")


def _safe_mode(info, is_dir):
    mode = stat.S_IMODE(info.st_mode)
    _require(info.st_uid == os.geteuid() and not mode & 0o7022,
             "unsafe_owner_or_mode")
    _require(mode & (0o500 if is_dir else 0o400) == (0o500 if is_dir else 0o400),
             "unsafe_owner_or_mode")


def _directory(info):
    _require(stat.S_ISDIR(info.st_mode), "unsafe_directory")
    _safe_mode(info, True)


def _regular(info):
    _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "unsafe_regular_file")
    _safe_mode(info, False)


def _no_extra_metadata(fd):
    # This file-only lane does not interpret ACLs, capabilities or custom
    # xattrs. Refuse them instead of silently publishing a different object.
    _require(not os.listxattr(fd), "unsupported_file_metadata")


def _named(parent_fd, name):
    return os.stat(_member(name), dir_fd=parent_fd, follow_symlinks=False)


def _same_named(parent_fd, name, fd, before):
    _require(_version(before) == _version(os.fstat(fd)) == _version(_named(parent_fd, name)),
             "object_changed")


def _same_mount(parent_fd, child_fd):
    _require(_mount(parent_fd) == _mount(child_fd), "cross_mount")


def dirfd(path):
    """Open an owned absolute directory, walking every component no-follow."""
    path = os.fspath(path)
    _require(type(path) is str and path.startswith("/") and path != "/",
             "invalid_absolute_path")
    parts = path.split("/")[1:]
    _require(len(parts) <= _MAX_DEPTH and _NOATIME, "filesystem_unsupported")
    fd = os.open("/", _DIR)
    try:
        for index, part in enumerate(parts):
            named = _named(fd, part)
            final = index + 1 == len(parts)
            if final:
                _directory(named)
            else:
                mode = stat.S_IMODE(named.st_mode)
                sticky_root = named.st_uid == 0 and bool(mode & stat.S_ISVTX)
                _require(stat.S_ISDIR(named.st_mode) and named.st_uid in (0, os.geteuid())
                         and (not mode & 0o022 or sticky_root), "unsafe_parent")
            child = os.open(part, _DIR | (_NOATIME if final else 0), dir_fd=fd)
            try:
                _require(_identity(os.fstat(child)) == _identity(named)
                         == _identity(_named(fd, part)), "parent_changed")
                if final:
                    _no_extra_metadata(child)
            except BaseException:
                os.close(child)
                raise
            os.close(fd)
            fd = child
        result, fd = fd, None
        return result
    finally:
        if fd is not None:
            os.close(fd)


def open_dir_at(parent_fd, name):
    """Return a held owned child directory on the same mount."""
    _require(_NOATIME, "filesystem_unsupported")
    before = _named(parent_fd, name)
    _directory(before)
    fd = os.open(name, _DIR | _NOATIME, dir_fd=parent_fd)
    try:
        _same_named(parent_fd, name, fd, before)
        _same_mount(parent_fd, fd)
        _no_extra_metadata(fd)
        return fd
    except BaseException:
        os.close(fd)
        raise


def open_file_at(parent_fd, name):
    """Open only a single-link owned file, without following an input symlink."""
    _require(_NOATIME, "filesystem_unsupported")
    before = _named(parent_fd, name)
    _regular(before)
    # O_PATH makes the type/inode check precede a readable open even if the
    # input member is replaced by a device/FIFO between lstat and open.
    path_fd = os.open(name, os.O_PATH | os.O_NOFOLLOW, dir_fd=parent_fd)
    try:
        _same_named(parent_fd, name, path_fd, before)
        _same_mount(parent_fd, path_fd)
        fd = os.open(f"/proc/self/fd/{path_fd}", os.O_RDONLY | os.O_NONBLOCK | _NOATIME)
        try:
            _same_named(parent_fd, name, fd, before)
            _no_extra_metadata(fd)
            return fd
        except BaseException:
            os.close(fd)
            raise
    finally:
        os.close(path_fd)


def _deadline(at):
    if at is not None:
        _require(time.monotonic() <= at, "file_deadline")


def _write_all(fd, raw):
    data = memoryview(raw)
    while data:
        count = os.write(fd, data)
        _require(count > 0, "short_write")
        data = data[count:]


def _stream(fd, *, limit=_MAX_FILE, dst_fd=None, collect=False, deadline=None):
    before = os.fstat(fd)
    _regular(before)
    _require(0 <= before.st_size <= limit, "file_size")
    digest_ = hashlib.sha256()
    total = 0
    data = bytearray() if collect else None
    while True:
        _deadline(deadline)
        block = os.pread(fd, min(_CHUNK, limit - total + 1), total)
        if not block:
            break
        total += len(block)
        _require(total <= before.st_size, "file_changed")
        digest_.update(block)
        if dst_fd is not None:
            _write_all(dst_fd, block)
        if collect:
            data.extend(block)
    _require(total == before.st_size and _version(os.fstat(fd)) == _version(before),
             "file_changed")
    return digest_.hexdigest(), bytes(data) if collect else total


def digest(fd, *, deadline=None):
    return _stream(fd, deadline=deadline)[0]


def read_at(parent_fd, name, limit=MAX_JSON, *, deadline=None):
    _deadline(deadline)
    fd = open_file_at(parent_fd, name)
    try:
        before = os.fstat(fd)
        _, raw = _stream(fd, limit=limit, collect=True, deadline=deadline)
        _same_named(parent_fd, name, fd, before)
        _deadline(deadline)
        return raw
    finally:
        os.close(fd)


def rename_new(src_fd, src, dst_fd, dst):
    """Atomically rename without replacement. The caller owns parent fsyncs."""
    _member(src)
    _member(dst)
    _same_mount(src_fd, dst_fd)
    try:
        func = ctypes.CDLL(None, use_errno=True).renameat2
    except AttributeError:
        raise ReleaseError("rename_unavailable") from None
    func.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                     ctypes.c_char_p, ctypes.c_uint)
    func.restype = ctypes.c_int
    if func(src_fd, os.fsencode(src), dst_fd, os.fsencode(dst), 1) != 0:
        number = ctypes.get_errno()
        if number == errno.EEXIST:
            raise ReleaseError("destination_exists")
        if number in (errno.EXDEV, errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP):
            raise ReleaseError("rename_unavailable")
        raise ReleaseError("rename_failed")


def write_once(parent_fd, name, raw, mode=0o600, *, before_parent_fsync=None, deadline=None):
    """Publish a bounded member no-replace and read back durable exact bytes."""
    _member(name)
    _require(type(raw) is bytes and len(raw) <= MAX_JSON
             and type(mode) is int and mode & 0o400 and not mode & ~0o755, "unsafe_write")
    _directory(os.fstat(parent_fd))
    _deadline(deadline)
    temp = ".write-" + uuid.uuid4().hex
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600,
                 dir_fd=parent_fd)
    published = False
    try:
        _write_all(fd, raw)
        os.fchmod(fd, mode)
        _no_extra_metadata(fd)
        os.fsync(fd)
        before = os.fstat(fd)
        _same_named(parent_fd, temp, fd, before)
        _deadline(deadline)
        rename_new(parent_fd, temp, parent_fd, name)
        published = True
        if before_parent_fsync is not None:
            before_parent_fsync()
        _deadline(deadline)
        os.fsync(parent_fd)
        post = _named(parent_fd, name)
        _require(_identity(post) == _identity(before) and read_at(parent_fd, name, deadline=deadline) == raw
                 and _version(_named(parent_fd, name)) == _version(post), "write_readback")
        _deadline(deadline)
    finally:
        try:
            if not published:
                named = _named(parent_fd, temp)
                if _identity(named) == _identity(os.fstat(fd)):
                    os.unlink(temp, dir_fd=parent_fd)
                    os.fsync(parent_fd)
        except FileNotFoundError:
            pass
        finally:
            os.close(fd)


def _children(fd, limit):
    names = []
    scanfd = os.open(".", _DIR | _NOATIME, dir_fd=fd)
    try:
        with os.scandir(scanfd) as entries:
            for entry in entries:
                _require(len(names) < limit, "tree_entry_limit")
                names.append(_tree_member(entry.name))
    finally:
        os.close(scanfd)
    return sorted(names)


def copy_file(src_fd, dst_fd, name, target_name=None, *, limit=_MAX_FILE, deadline=None):
    """Copy one name between held parents, exclusively, preserving exact mode."""
    target_name = name if target_name is None else target_name
    _member(target_name)
    src = open_file_at(src_fd, name)
    try:
        before = os.fstat(src)
        _require(before.st_size <= limit, "file_size")
        _directory(os.fstat(dst_fd))
        dst = os.open(target_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                      0o600, dir_fd=dst_fd)
        try:
            hash_, size = _stream(src, limit=limit, dst_fd=dst, deadline=deadline)
            _same_named(src_fd, name, src, before)
            mode = stat.S_IMODE(before.st_mode)
            os.fchmod(dst, mode)
            _no_extra_metadata(dst)
            os.fsync(dst)
            stored = os.fstat(dst)
            _same_named(dst_fd, target_name, dst, stored)
            _require(stored.st_size == size and stat.S_IMODE(stored.st_mode) == mode,
                     "copy_readback")
            os.fsync(dst_fd)
            return {"kind": "file", "mode": mode, "size": size, "sha256": hash_}
        finally:
            os.close(dst)
    finally:
        os.close(src)


def _walk(src_fd, dst_fd=None, *, deadline=None, record=None):
    rows = {}
    total = 0
    if deadline is None:
        deadline = time.monotonic() + 120.0

    def visit(src_dir, dst_dir, prefix, depth):
        nonlocal total
        _deadline(deadline)
        _require(depth <= _MAX_DEPTH, "tree_depth_limit")
        before = os.fstat(src_dir)
        _directory(before)
        _no_extra_metadata(src_dir)
        if record is not None:
            record(prefix.rstrip("/"), before)
        for name in _children(src_dir, _MAX_ENTRIES - len(rows)):
            _deadline(deadline)
            _require(len(rows) < _MAX_ENTRIES, "tree_entry_limit")
            path = prefix + name
            info = _named(src_dir, name)
            mode = stat.S_IMODE(info.st_mode)
            if stat.S_ISDIR(info.st_mode):
                child = open_dir_at(src_dir, name)
                dest = None
                try:
                    _same_named(src_dir, name, child, info)
                    rows[path] = {"kind": "dir", "mode": mode}
                    if dst_dir is not None:
                        os.mkdir(name, 0o700, dir_fd=dst_dir)
                        dest = open_dir_at(dst_dir, name)
                    visit(child, dest, path + "/", depth + 1)
                    _same_named(src_dir, name, child, info)
                    if dest is not None:
                        os.fchmod(dest, mode)
                        os.fsync(dest)
                        _same_named(dst_dir, name, dest, os.fstat(dest))
                finally:
                    os.close(child)
                    if dest is not None:
                        os.close(dest)
            else:
                _regular(info)
                limit = min(_MAX_FILE, _MAX_TREE - total)
                if dst_dir is None:
                    child = open_file_at(src_dir, name)
                    try:
                        _same_named(src_dir, name, child, info)
                        hash_, size = _stream(child, limit=limit, deadline=deadline)
                        _same_named(src_dir, name, child, info)
                    finally:
                        os.close(child)
                    row = {"kind": "file", "mode": mode, "size": size, "sha256": hash_}
                else:
                    row = copy_file(src_dir, dst_dir, name, limit=limit, deadline=deadline)
                    _require(_version(_named(src_dir, name)) == _version(info), "file_changed")
                total += row["size"]
                rows[path] = row
                if record is not None:
                    record(path, info)
        _require(_version(os.fstat(src_dir)) == _version(before), "directory_changed")
        if dst_dir is not None:
            os.fsync(dst_dir)

    visit(src_fd, dst_fd, "", 0)
    return rows


def inventory(fd, *, deadline=None, record=None):
    """Closed relative roster including empty directories and streamed files."""
    return _walk(fd, deadline=deadline, record=record)


def _has_ancestor(fd, identity):
    held = os.dup(fd)
    try:
        for _ in range(_MAX_DEPTH + 1):
            here = os.fstat(held)
            here_identity = (here.st_dev, here.st_ino)
            if here_identity == identity:
                return True
            parent = os.open("..", _DIR, dir_fd=held)
            try:
                info = os.fstat(parent)
            except BaseException:
                os.close(parent)
                raise
            if here_identity == (info.st_dev, info.st_ino):
                os.close(parent)
                return False
            os.close(held)
            held = parent
        raise ReleaseError("tree_depth_limit")
    finally:
        os.close(held)


def disjoint_dirs(first_fd, second_fd):
    first = os.fstat(first_fd)
    second = os.fstat(second_fd)
    _require(not _has_ancestor(second_fd, (first.st_dev, first.st_ino))
             and not _has_ancestor(first_fd, (second.st_dev, second.st_ino)),
             "overlapping_roots")


def copy_tree(src_fd, dst_fd, *, deadline=None):
    """Copy a closed directory into a held, empty, owned staging directory."""
    disjoint_dirs(src_fd, dst_fd)
    _directory(os.fstat(dst_fd))
    _no_extra_metadata(dst_fd)
    _require(not _children(dst_fd, 1), "stage_not_empty")
    return _walk(src_fd, dst_fd, deadline=deadline)


_PIN_PATHS = {
    "native_receipt_sha256": "metadata/native-receipt.json",
    "project_sha256": "metadata/project.json",
    "runtime_lock_sha256": "metadata/runtime-lock.json",
    "stamp_sha256": "hermes-agent/install-stamp.json",
    "source_receipt_sha256": "hermes-agent.source.json",
    "declaration_sha256": "metadata/data-format.json",
    "compatibility_sha256": "metadata/compatibility.json",
}
_OPTIONAL_PINS = frozenset({"declaration_sha256", "compatibility_sha256"})


def _closed(obj, keys, reason):
    _require(type(obj) is dict and obj.keys() == set(keys), reason)


def _manifest_rows(value):
    _closed(value, ("kind", "product", "release_id", "allocation_sha256",
                    "provenance", "managed_plugins", "entries"), "manifest_schema")
    _require(value["kind"] == MANIFEST_KIND and value["product"] == PRODUCT
             and release_id_valid(value["release_id"]) and sha_valid(value["allocation_sha256"]),
             "manifest_identity")
    provenance = value["provenance"]
    _closed(provenance, ("source_commit", "source_tree", "variant", *_PIN_PATHS),
            "provenance_schema")
    commit, tree = provenance["source_commit"], provenance["source_tree"]
    _require(type(commit) is str and type(tree) is str and len(commit) == len(tree)
             and _GIT.fullmatch(commit) and _GIT.fullmatch(tree)
             and release_id_valid(provenance["variant"]), "provenance_identity")
    plugins = value["managed_plugins"]
    _require(type(plugins) is list and 0 < len(plugins) <= _MAX_ENTRIES
             and all(release_id_valid(item) for item in plugins)
             and plugins == sorted(set(plugins)), "managed_plugins")
    plugin_set = set(plugins)
    allowed_meta = {path for key, path in _PIN_PATHS.items()
                    if path.startswith("metadata/") and provenance[key] is not None}
    entries = value["entries"]
    _require(type(entries) is list and len(entries) <= _MAX_ENTRIES, "manifest_entries")
    prior = ""
    total = 0
    rows = {}
    for entry in entries:
        _require(type(entry) is dict and type(entry.get("path")) is str
                 and entry.get("kind") in ("file", "dir"), "manifest_entry")
        file = entry["kind"] == "file"
        _closed(entry, ("path", "kind", "mode", "size", "sha256") if file
                else ("path", "kind", "mode"), "manifest_entry")
        path = entry["path"]
        parts = path.split("/")
        _require(1 <= len(parts) <= _MAX_DEPTH + 1 and path > prior, "manifest_path_order")
        for part in parts:
            _tree_member(part)
        root = parts[0]
        if root == "hermes-agent":
            _require(len(parts) > 1 or not file, "manifest_role")
        elif root == "plugins":
            _require((len(parts) == 1 and not file)
                     or (len(parts) > 1 and parts[1] in plugin_set and (len(parts) > 2 or not file)),
                     "manifest_role")
        elif root == "metadata":
            _require((len(parts) == 1 and not file) or (file and path in allowed_meta),
                     "manifest_role")
        else:
            _require(path == "hermes-agent.source.json" and file, "manifest_role")
        mode = entry["mode"]
        minimum = 0o400 if file else 0o500
        _require(type(mode) is int and not mode & ~0o755 and mode & minimum == minimum,
                 "manifest_mode")
        if file:
            size = entry["size"]
            _require(type(size) is int and 0 <= size <= _MAX_FILE
                     and sha_valid(entry["sha256"]), "manifest_file")
            total += size
            _require(total <= _MAX_TREE, "tree_byte_limit")
        rows[path] = {key: val for key, val in entry.items() if key != "path"}
        prior = path
    for role in ("hermes-agent", "metadata", "plugins", *(f"plugins/{name}" for name in plugins)):
        _require(rows.get(role, {}).get("kind") == "dir", "missing_manifest_role")
    for key, path in _PIN_PATHS.items():
        pin = provenance[key]
        if pin is None and key in _OPTIONAL_PINS:
            _require(path not in rows, "provenance_join")
        else:
            _require(sha_valid(pin) and rows.get(path, {}).get("sha256") == pin, "provenance_join")
    _require(provenance["compatibility_sha256"] is None
             or provenance["declaration_sha256"] is not None, "provenance_join")
    return rows


def _verify_fd(fd, release_id, manifest_sha, admission_sha=None, *, deadline=None, record=None):
    _require(release_id_valid(release_id) and sha_valid(manifest_sha)
             and sha_valid(admission_sha), "release_identity")
    before = os.fstat(fd)
    raw = read_at(fd, MANIFEST_FILE, deadline=deadline)
    _require(sha(raw) == manifest_sha, "manifest_sha")
    manifest = strict(raw)
    expected = _manifest_rows(manifest)
    _require(manifest["release_id"] == release_id, "manifest_identity")
    wire = read_at(fd, ADMISSION_FILE, deadline=deadline)
    wire_sha = sha(wire)
    _require(wire_sha == admission_sha, "admission_sha")
    admission = strict(wire)
    _closed(admission, ("kind", "product", "release_id", "manifest_sha256",
                        "allocation", "provenance_sha256"), "admission_schema")
    _require(admission["kind"] == ADMISSION_KIND and admission["product"] == PRODUCT
             and admission["release_id"] == release_id and admission["manifest_sha256"] == manifest_sha
             and admission["provenance_sha256"] == sha(encoded(manifest["provenance"])),
             "admission_join")
    allocation = admission["allocation"]
    _closed(allocation, ("kind", "product", "release_id", "allocator"), "allocation_schema")
    _require(allocation["kind"] == ALLOCATION_KIND and allocation["product"] == PRODUCT
             and allocation["release_id"] == release_id and release_id_valid(allocation["allocator"])
             and sha(encoded(allocation)) == manifest["allocation_sha256"], "allocation_join")
    actual = inventory(fd, deadline=deadline, record=record)
    for name, pin, length in ((MANIFEST_FILE, manifest_sha, len(raw)), (ADMISSION_FILE, wire_sha, len(wire))):
        row = actual.pop(name, {})
        _require(row.get("sha256") == pin and row.get("size") == length
                 and row.get("kind") == "file" and not row["mode"] & 0o111, "envelope_changed")
    _require(actual == expected and _version(os.fstat(fd)) == _version(before), "artifact_roster")
    return manifest


def verify_artifact(parent_fd, name, release_id, manifest_sha, admission_sha=None, *, deadline=None, record=None):
    """Read-only byte and provenance verification, not issuer authentication."""
    if deadline is None:
        deadline = time.monotonic() + 120.0
    fd = open_dir_at(parent_fd, name)
    try:
        before = os.fstat(fd)
        result = _verify_fd(fd, release_id, manifest_sha, admission_sha, deadline=deadline, record=record)
        _same_named(parent_fd, name, fd, before)
        return result
    finally:
        os.close(fd)


def add_artifact(input_parent_fd, name, store_fd, release_id, manifest_sha, admission_sha,
                 auth, *, deadline=None):
    """Synthetic custody only. An unrecognized stage is held, never replayed."""
    _require(release_id_valid(release_id) and sha_valid(manifest_sha) and sha_valid(admission_sha)
             and type(auth) is _FixtureReleaseApproval
             and auth == (release_id, manifest_sha, admission_sha), "fixture_admission_required")
    if deadline is None:
        deadline = time.monotonic() + 120.0
    _deadline(deadline)
    _directory(os.fstat(store_fd))
    _no_extra_metadata(store_fd)
    stage_name = ".stage-" + release_id
    try:
        _named(store_fd, stage_name)
    except FileNotFoundError:
        pass
    else:
        raise ReleaseError("store_stage_unresolved")
    try:
        _named(store_fd, release_id)
    except FileNotFoundError:
        pass
    else:
        # A visible existing name alone does not establish parent durability.
        # Do not retry placement, but require sync and exact named readback.
        os.fsync(store_fd)
        return verify_artifact(store_fd, release_id, release_id, manifest_sha, admission_sha,
                               deadline=deadline)
    source_fd = open_dir_at(input_parent_fd, name)
    try:
        disjoint_dirs(source_fd, store_fd)
        before_source = os.fstat(source_fd)
        manifest = _verify_fd(source_fd, release_id, manifest_sha, admission_sha, deadline=deadline)
        _same_named(input_parent_fd, name, source_fd, before_source)
        os.mkdir(stage_name, 0o700, dir_fd=store_fd)
        os.fsync(store_fd)
        stage_fd = open_dir_at(store_fd, stage_name)
        try:
            copy_tree(source_fd, stage_fd, deadline=deadline)
            _same_named(input_parent_fd, name, source_fd, before_source)
            _require(_verify_fd(stage_fd, release_id, manifest_sha, admission_sha, deadline=deadline)
                     == manifest, "store_stage_readback")
            os.fsync(stage_fd)
            before_stage = os.fstat(stage_fd)
            _same_named(store_fd, stage_name, stage_fd, before_stage)
            rename_new(store_fd, stage_name, store_fd, release_id)
            os.fsync(store_fd)
            _require(_identity(_named(store_fd, release_id)) == _identity(before_stage)
                     and verify_artifact(store_fd, release_id, release_id, manifest_sha, admission_sha,
                                         deadline=deadline) == manifest, "store_publish_readback")
            return manifest
        finally:
            os.close(stage_fd)
    finally:
        os.close(source_fd)


# File-only coordinator. Fixture providers are not product authority adapters.


_PHASES = frozenset(('release-add', 'release-verify', 'release-install', 'release-update', 'release-status'))
_SCHEMA = 'friday.release-offline.v1'
_ROLE_SOURCE = 'hermes-agent.source.json'
_MARKER = 'FRIDAY-INSTALL.json'
_POINT_FIELDS = frozenset(('recovery_point_id', 'payload_manifest_sha256', 'manifest_sha256', 'archive_sha256', 'seal_sha256', 'cut_id'))
_REQUEST_FIELDS = frozenset(('op', 'instance', 'mode', 'release_id', 'manifest_sha256', 'admission_sha256', 'preimage'))
_FS_SECONDS = 30
_MAX_OPS = 128
_MAX_EVENTS = 512
_J_LIMIT = 4 * 1024 * 1024
_J_AGG_LIMIT = 8 * 1024 * 1024
_J_SCAN_LIMIT = 48 * 1024 * 1024
# Two closed artifact-sized inventories plus, for a legacy predecessor,
# up to 65 retained directory roles originally bounded per role. Do not
# reduce the accepted release roster size when adding status proof.
_STATUS_PINS_LIMIT = _MAX_OPS * (_MAX_EVENTS + 3) + 67 * (_MAX_ENTRIES + 1) + 1024
_EVIDENCE_NODES_LIMIT = 65536


def _must(ok, reason):
    if not ok:
        raise ReleaseError(reason)


def _token(value):
    return (type(value) is str and 0 < len(value) <= 64 and
            value[0] in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789' and
            all(c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in value))


def _hex(value):
    return (type(value) is str and len(value) == 64 and
            all(c in '0123456789abcdef' for c in value) and value != '0' * 64)


def _tx_closed(value, fields):
    return type(value) is dict and value.keys() == fields


def _inside(a, b):
    return a == b or a in b.parents or b in a.parents


def _path(raw):
    _must(isinstance(raw, (str, Path)), 'ROOT_PATH_INVALID')
    raw = os.fspath(raw)
    candidate = Path(raw)
    _must(len(raw) <= 4096 and '\x00' not in raw and candidate.is_absolute() and
          candidate != Path('/') and str(candidate) == raw and '..' not in candidate.parts, 'ROOT_PATH_INVALID')
    return candidate


def _object(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid]


def _private_ordinary(st, *, directory):
    _must((stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)) and
          st.st_uid == os.geteuid() and st.st_mode & 0o077 == 0 and
          (directory or st.st_nlink == 1), 'UNSAFE_COORDINATION_OBJECT')


def _tx_identity(fd):
    return _object(os.fstat(fd))


def _tx_named(parent, name):
    try:
        return os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return None


def _closed_list(fd, maximum):
    result = []
    with os.scandir(fd) as entries:
        for entry in entries:
            _must(len(result) < maximum, 'INVENTORY_LIMIT')
            result.append(entry.name)
    return sorted(result)


def _tx_member(parent, name, *, deadline=None, record=None):
    st = _tx_named(parent, name)
    if st is None:
        if record is not None:
            record('', None)
        return None
    if stat.S_ISDIR(st.st_mode):
        fd = open_dir_at(parent, name)
        try:
            _must(_object(st) == _tx_identity(fd), 'MEMBER_DRIFT')
            actual = inventory(fd, deadline=deadline, record=record)
            _same_named(parent, name, fd, st)
            return {'id': _object(st), 'kind': 'dir', 'sha256': sha(encoded(actual))}
        finally:
            os.close(fd)
    fd = open_file_at(parent, name)
    try:
        _must(_object(st) == _tx_identity(fd), 'MEMBER_DRIFT')
        value = {'id': _object(st), 'kind': 'file', 'sha256': digest(fd, deadline=deadline), 'size': st.st_size}
        _same_named(parent, name, fd, st)
        if record is not None:
            record('', st)
        return value
    finally:
        os.close(fd)


def _pin_directory(path, fd):
    fresh = dirfd(path)
    try:
        _must(_tx_identity(fd) == _tx_identity(fresh), 'ROOT_IDENTITY_DRIFT')
        _same_mount(fd, fresh)
    finally:
        os.close(fresh)


class _Roots:
    def __init__(self, home, store, journal):
        self.home, self.store, self.journal = map(_path, (home, store, journal))
        pairs = ((self.home, self.store), (self.home, self.journal), (self.store, self.journal))
        _must(not any(_inside(a, b) for a, b in pairs), 'OVERLAPPING_ROOTS')
        self.hparent = self.sfd = self.jfd = self.ops = None
        self.deadline = time.monotonic() + _FS_SECONDS

    def __enter__(self):
        try:
            self.hparent = dirfd(self.home.parent)
            self.sfd = dirfd(self.store)
            self.jfd = dirfd(self.journal)
            self.ops = open_dir_at(self.jfd, 'operations')
            for fd in (self.hparent, self.sfd, self.jfd, self.ops):
                _private_ordinary(os.fstat(fd), directory=True)
            self.check_paths()
            return self
        except BaseException:
            _Roots.__exit__(self, None, None, None)
            raise

    def check_paths(self):
        _deadline(self.deadline)
        for path, fd in ((self.home.parent, self.hparent), (self.store, self.sfd),
                         (self.journal, self.jfd), (self.journal / 'operations', self.ops)):
            _pin_directory(path, fd)
        root_ids = [_tx_identity(fd)[:2] for fd in (self.hparent, self.sfd, self.jfd, self.ops)]
        _must(len(set(map(tuple, root_ids))) == len(root_ids), 'PHYSICAL_ROOT_ALIAS')
        for path in (self.home.parent, self.store, self.journal):
            ancestors = set()
            for ancestor in path.parents:
                st = os.stat(ancestor, follow_symlinks=False)
                ancestors.add((st.st_dev, st.st_ino))
            if path == self.home.parent:
                forbidden = (root_ids[1], root_ids[2])
            elif path == self.store:
                forbidden = (root_ids[2],)
            else:
                forbidden = (root_ids[1],)
            _must(not any(tuple(identity) in ancestors for identity in forbidden), 'PHYSICAL_ROOT_ALIAS')
        home = _tx_named(self.hparent, self.home.name)
        if home is not None:
            _private_ordinary(home, directory=True)
            hid = _object(home)[:2]
            _must(hid not in root_ids and home.st_dev == os.fstat(self.hparent).st_dev, 'PHYSICAL_ROOT_ALIAS')
            for path in (self.store, self.journal):
                for ancestor in path.parents:
                    st = os.stat(ancestor, follow_symlinks=False)
                    _must([st.st_dev, st.st_ino] != hid, 'PHYSICAL_ROOT_ALIAS')

    def __exit__(self, *exc):
        for name in ('ops', 'jfd', 'sfd', 'hparent'):
            fd = getattr(self, name)
            if fd is not None:
                os.close(fd)
                setattr(self, name, None)


def _prove_exclusive_flock(fd, *, owner, identity, deadline):
    """Prove this open file description's exclusive Linux flock at a boundary."""
    reason = 'LOCK_CUSTODY_UNPROVED'
    _must(os.getpid() == owner, reason)
    _must(time.monotonic() < deadline, 'BUDGET_EXPIRED')
    limit = 4096
    raw = bytearray()
    try:
        # `self` is the kernel procfs magic link. No caller path or PID is used
        # to select a process. Do not follow either of the remaining components.
        info_dir = os.open('/proc/self/fdinfo', _DIR)
        try:
            info = os.open(str(fd), _FILE, dir_fd=info_dir)
            try:
                _must(os.fstat(info).st_dev == os.fstat(info_dir).st_dev, reason)
                while True:
                    _must(time.monotonic() < deadline, 'BUDGET_EXPIRED')
                    block = os.read(info, limit - len(raw) + 1)
                    _must(time.monotonic() < deadline, 'BUDGET_EXPIRED')
                    if not block:   # Observe EOF, not just a promising prefix.
                        break
                    raw.extend(block)
                    _must(len(raw) <= limit, reason)
            finally:
                os.close(info)
        finally:
            os.close(info_dir)
        _must(_tx_identity(fd) == identity, 'LOCK_IDENTITY_DRIFT')
    except OSError:
        raise ReleaseError(reason) from None
    # fdinfo labels locks attached to this open file description, not every
    # lock on its inode. Refuse missing, duplicated, blocked or foreign rows.
    rows = [line.split() for line in raw.split(b'\n') if line.startswith(b'lock:')]
    dev, ino = identity[:2]
    key = f'{os.major(dev):02x}:{os.minor(dev):02x}:{ino}'.encode('ascii')
    expected = [b'FLOCK', b'ADVISORY', b'WRITE', str(owner).encode('ascii'), key, b'0', b'EOF']
    _must(raw.endswith(b'\n') and len(rows) == 1 and len(rows[0]) == 9 and
          rows[0][0] == b'lock:' and re.fullmatch(rb'[1-9][0-9]*:', rows[0][1]) is not None and
          rows[0][2:] == expected, reason)
    _must(time.monotonic() < deadline, 'BUDGET_EXPIRED')


class Lease(_Roots):
    """One actual, non-reacquirable flock context for a synthetic operation."""

    def __init__(self, home, store, journal, *, started=None):
        super().__init__(home, store, journal)
        self._created = time.monotonic() if started is None else started
        self.deadline = self._created + _FS_SECONDS
        self._owner = os.getpid()
        self._used = False
        self._claimed = False
        self._stopped = False
        self._admission = self._writer = None
        self._lock_ids = {}
        self._lock_refs = {}

    def __enter__(self):
        _must(not self._used, 'LEASE_REACQUIRE_REFUSED')
        self._used = True
        super().__enter__()
        try:
            self._lock('admission.lock', '_admission')
            self.check()
            return self
        except BaseException:
            self.__exit__()
            raise

    @staticmethod
    def _same_ofd(fd, anchor):
        query = getattr(fcntl, 'F_DUPFD_QUERY', None)
        if query is None:
            if os.uname().sysname != 'Linux':
                return False
            # Linux UAPI F_LINUX_SPECIFIC_BASE + 3. Python built against
            # older headers may omit the name even on a supporting kernel.
            query = 1027
        try:
            return fcntl.fcntl(anchor, query, fd) == 1
        except OSError:
            return False

    def _lock(self, name, slot):
        _must(slot not in self._lock_refs, 'LEASE_REACQUIRE_REFUSED')
        fd = open_file_at(self.jfd, name)
        anchor = None
        try:
            # Keep a private CLOEXEC reference to the original OFD. Confirm
            # the kernel can compare OFDs before taking any flock.
            anchor = os.dup(fd)
            _must(self._same_ofd(fd, anchor), 'LOCK_CUSTODY_UNPROVED')
            st = os.fstat(anchor)
            _private_ordinary(st, directory=False)
            named = _tx_named(self.jfd, name)
            identity = _object(st)
            _must(named is not None and _object(named) == identity, 'LOCK_IDENTITY_DRIFT')
            _must(identity not in self._lock_ids.values(), 'LOCK_IDENTITY_DRIFT')
            try:
                fcntl.flock(anchor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ReleaseError('LOCK_BUSY') from None
            self._lock_ids[name] = identity
            self._lock_refs[slot] = (fd, anchor)
            setattr(self, slot, fd)
        except BaseException:
            try:
                os.close(fd)
            finally:
                if anchor is not None:
                    os.close(anchor)
            raise

    def take_writer(self):
        self.check()
        _must(self._stopped, 'WRITER_BEFORE_STOP')
        _must(self._writer is None, 'LEASE_REACQUIRE_REFUSED')
        self._lock('writer.lock', '_writer')
        self.check(writer=True)

    def check(self, *, writer=False):
        _must(self._owner == os.getpid() and '_admission' in self._lock_refs and
              (not writer or '_writer' in self._lock_refs), 'HELD_CONTEXT_REQUIRED')
        _must(0 <= time.monotonic() - self._created < _FS_SECONDS, 'BUDGET_EXPIRED')
        self.check_paths()
        for name, slot in (('admission.lock', '_admission'), ('writer.lock', '_writer')):
            ref = self._lock_refs.get(slot)
            fd = getattr(self, slot)
            if ref is None:
                _must(fd is None, 'LOCK_CUSTODY_UNPROVED')
                continue
            original, anchor = ref
            _must(fd == original and self._same_ofd(original, anchor), 'LOCK_CUSTODY_UNPROVED')
            st = _tx_named(self.jfd, name)
            identity = self._lock_ids[name]
            _must(st is not None and _object(st) == identity, 'LOCK_IDENTITY_DRIFT')
            _prove_exclusive_flock(anchor, owner=self._owner, identity=identity, deadline=self.deadline)
            _must(self._same_ofd(original, anchor), 'LOCK_CUSTODY_UNPROVED')

    def __exit__(self, *exc):
        try:
            for slot in ('_writer', '_admission'):
                ref = self._lock_refs.pop(slot, None)
                setattr(self, slot, None)
                if ref is not None:
                    fd, anchor = ref
                    try:
                        # The exposed number may now belong to a different
                        # OFD. Only close it if it is still our original alias.
                        if self._same_ofd(fd, anchor):
                            os.close(fd)
                    finally:
                        os.close(anchor)
        finally:
            super().__exit__(*exc)


class _FixtureEvidence:
    """Only in-process, credential-free tests may supply these deferred interfaces."""

    def approve(self, phase, challenge):
        raise ReleaseError('FIXTURE_APPROVAL_REQUIRED')

    def pre_quiesce(self, observation):
        raise ReleaseError('FIXTURE_PRE_QUIESCE_REQUIRED')

    def source(self, observation):
        raise ReleaseError('FIXTURE_SOURCE_REQUIRED')

    def target(self, declaration):
        raise ReleaseError('FIXTURE_TARGET_REQUIRED')

    def custody(self, observation):
        raise ReleaseError('FIXTURE_CUSTODY_REQUIRED')


def _ondisk_roles(manifest):
    plugins = manifest['managed_plugins']
    _must(type(plugins) is list and len(plugins) <= 64 and len(set(plugins)) == len(plugins) and all(_token(p) for p in plugins), 'MANAGED_PLUGINS_INVALID')
    return sorted((_ROLE_SOURCE, 'hermes-agent', *(f'plugins/{p}' for p in plugins)))


def _role_parent(homefd, role, stack):
    if role.startswith('plugins/'):
        return stack.enter_context(_open_dir(homefd, 'plugins')), role.split('/', 1)[1]
    return homefd, role


@contextlib.contextmanager
def _open_dir(parent, name):
    fd = open_dir_at(parent, name)
    try:
        yield fd
    finally:
        os.close(fd)


def _status_record(pins, base, prefix=()):
    if pins is None:
        return None

    def record(relative, observed):
        names = prefix + (tuple(relative.split('/')) if relative else ())
        stamp = None if observed is None else _version(observed)
        key = (base, names)
        _must((key in pins or len(pins) < _STATUS_PINS_LIMIT) and
              pins.setdefault(key, stamp) == stamp, 'STATUS_OBSERVATION_DRIFT')

    return record


def _recheck_status_pins(pins, deadline):
    # One bracket, no retries: every observed version preceded this sweep.
    # A match gives a common stability cut under the protected filesystem's
    # ordinary inode/version contract. No new lock or writer effect is used.
    for (base, names), expected in pins.items():
        _deadline(deadline)
        with contextlib.ExitStack() as stack:
            parent = base
            for name in names[:-1]:
                parent = stack.enter_context(_open_dir(parent, name))
            st = os.fstat(base) if not names else _tx_named(parent, names[-1])
            _must((None if st is None else _version(st)) == expected, 'STATUS_OBSERVATION_DRIFT')
            if names and expected is not None:
                # st_dev alone does not distinguish a same-filesystem bind.
                fd = os.open(names[-1], os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
                try:
                    _same_named(parent, names[-1], fd, st)
                    _same_mount(parent, fd)
                finally:
                    os.close(fd)
    _deadline(deadline)


def _snapshot(roots, plugins, *, pins=None):
    roles = sorted((_ROLE_SOURCE, 'hermes-agent', *(f'plugins/{p}' for p in plugins)))
    home = _tx_named(roots.hparent, roots.home.name)
    home_key = (roots.home.name,)
    home_record = _status_record(pins, roots.hparent, home_key)
    if home_record is not None:
        home_record('', home)
    value = {'parent': _tx_identity(roots.hparent), 'home': None, 'plugins': None,
             'roles': {role: None for role in roles}, 'marker': None, 'empty': True}
    if home is None:
        return value
    with _open_dir(roots.hparent, roots.home.name) as hfd:
        _must(_object(home) == _tx_identity(hfd), 'HOME_IDENTITY_DRIFT')
        value.update(home=_tx_identity(hfd), marker=_tx_member(hfd, _MARKER, deadline=roots.deadline,
                     record=_status_record(pins, roots.hparent, home_key + (_MARKER,))),
                     empty=not _closed_list(hfd, 2048))
        plug = _tx_named(hfd, 'plugins')
        if home_record is not None:
            home_record('plugins', plug)
        if plug is not None:
            with _open_dir(hfd, 'plugins') as pfd:
                _must(_tx_identity(pfd)[:1] == _tx_identity(hfd)[:1], 'PARENT_MOUNT_DRIFT')
                value['plugins'] = _tx_identity(pfd)
        for role in roles:
            if role.startswith('plugins/') and plug is None:
                continue
            with contextlib.ExitStack() as stack:
                fd, leaf = _role_parent(hfd, role, stack)
                member = _tx_member(fd, leaf, deadline=roots.deadline,
                                    record=_status_record(pins, roots.hparent, home_key + tuple(role.split('/'))))
                if member is not None:
                    _must(member['id'][0] == _tx_identity(hfd)[0], 'ROLE_MOUNT_DRIFT')
                    _must(member['kind'] == ('file' if role == _ROLE_SOURCE else 'dir'), 'ROLE_TYPE_INVALID')
                value['roles'][role] = member
        _same_named(roots.hparent, roots.home.name, hfd, home)
        return value


def preimage(lease, managed_plugins):
    _must(type(lease) is Lease, 'HELD_CONTEXT_REQUIRED')
    lease.check()
    roles = _ondisk_roles({'managed_plugins': managed_plugins})
    names = [role.split('/', 1)[1] for role in roles if role.startswith('plugins/')]
    return sha(encoded(_snapshot(lease, names)))


class _Log:
    def __init__(self, fd, op, deadline):
        self.fd, self.op, self.count, self.tip = fd, op, 0, None
        self.deadline, self.total = deadline, 0

    def put(self, event, details):
        _deadline(self.deadline)
        _must(self.count < _MAX_EVENTS, 'JOURNAL_LIMIT')
        # J1 is passed as its approved immutable canonical JSON object.
        if type(details) is bytes:
            canonical = details
            details = strict(canonical)
            _must(type(details) is dict and encoded(details) == canonical, 'JOURNAL_INTENT_BYTES')
        name = f'{self.count + 1:04d}.json'
        raw = encoded({'schema': _SCHEMA, 'op': self.op, 'seq': self.count + 1,
                       'before': self.tip, 'event': event, 'details': details})
        _must(len(raw) <= _J_LIMIT and self.total + len(raw) <= _J_AGG_LIMIT, 'JOURNAL_LIMIT')
        write_once(self.fd, name, raw, deadline=self.deadline)
        _must(read_at(self.fd, name, limit=_J_LIMIT, deadline=self.deadline) == raw, 'JOURNAL_READBACK')
        self.total += len(raw)
        self.count += 1
        self.tip = sha(raw)
        return self.tip

    @staticmethod
    def read(fd, op, *, deadline, scan_budget=None, record=None):
        _deadline(deadline)
        files = _closed_list(fd, _MAX_EVENTS + 2)
        events, tip, total = [], None, 0
        for name in (name for name in files if name not in ('receipt.json', 'seal.json')):
            _deadline(deadline)
            seq = len(events) + 1
            _must(name == f'{seq:04d}.json' and seq <= _MAX_EVENTS, 'JOURNAL_SHAPE')
            raw = _journal_raw(fd, name, deadline, min(_J_LIMIT, _J_AGG_LIMIT - total), scan_budget, record)
            total += len(raw)
            row = strict(raw)
            _deadline(deadline)
            _must(_tx_closed(row, {'schema', 'op', 'seq', 'before', 'event', 'details'}) and
                  row['schema'] == _SCHEMA and row['op'] == op and type(row['seq']) is int and row['seq'] == seq and
                  row['before'] == tip and type(row['event']) is str and type(row['details']) is dict,
                  'JOURNAL_CHAIN')
            tip = sha(raw)
            events.append((row, tip))
        return events


class _JournalScan:
    def __init__(self):
        self.remaining = _J_SCAN_LIMIT


def _journal_raw(fd, name, deadline, limit, scan_budget, record=None):
    _deadline(deadline)
    if scan_budget is not None:
        limit = min(limit, scan_budget.remaining)
    st = _tx_named(fd, name)
    _must(st is not None and 0 < st.st_size <= limit, 'JOURNAL_AGGREGATE_LIMIT')
    raw = read_at(fd, name, limit=limit, deadline=deadline)
    if record is not None:
        after = _tx_named(fd, name)
        _must(after is not None and _version(st) == _version(after), 'JOURNAL_MEMBER_DRIFT')
        record(name, st)
    if scan_budget is not None:
        scan_budget.remaining -= len(raw)
    return raw


def _intent_join(events, decision_sha):
    """Check durable same-attempt J0/source/P0/J1 against the approved bytes."""
    names = ('LIFECYCLE_INTENT', 'STOP_INTENT', 'STOP_DONE', 'STOPPED_SOURCE',
             'P0_COPY_INTENT', 'P0_COPY_DONE', 'P0_SEAL_INTENT', 'P0_SEAL_DONE', 'PREPLACEMENT_INTENT')
    relevant = [row for row, _ in events if row['event'] in names]
    sequence = tuple(row['event'] for row in relevant)
    _must(sequence in (('LIFECYCLE_INTENT', 'PREPLACEMENT_INTENT'), names), 'J1_DURABLE_JOIN')
    opening, placement = relevant[0]['details'], relevant[-1]
    case = placement['details']
    request = opening['request']
    _must(sha(encoded(case)) == decision_sha and case['j0_tip'] == placement['before'] and
          case['empty'] is opening['empty'] and case['op'] == placement['op'] and
          case['mode'] == request['mode'] and case['instance'] == request['instance'] and
          case['target_release_id'] == request['release_id'] and
          case['target_manifest_sha256'] == request['manifest_sha256'] and
          case['target_admission_sha256'] == request['admission_sha256'], 'J1_DURABLE_JOIN')
    if case['empty'] is True:
        _must(len(relevant) == 2 and case['p0'] is None and case['edge'] is None, 'J1_DURABLE_JOIN')
        return case
    _must(len(relevant) == len(names), 'J1_DURABLE_JOIN')
    _, stop, stopped, source, copy_intent, copied, seal_intent, sealed, _ = [row['details'] for row in relevant]
    staged_binding = {**source, 'second_readback_sha256': source['first_readback_sha256'],
                      'kind': source['source']['kind'],
                      'historical_marker_is_evidence_only': source['source']['kind'] == 'LEGACY_SOURCE_BINDING'}
    binding_sha = sha(encoded(staged_binding))
    target = {'kind': 'QUALIFIED_TARGET_DECLARATION', **case['edge']['target']}
    _must(stop == stopped and opening['writer_roster'] == stop['writer_roster'] == source['roster'] == source['source']['writer_roster'] and
          source == copy_intent and copied['staged_sha256'] == sha(encoded(source)) and
          seal_intent['binding_sha256'] == sealed['binding_sha256'] == case['source_binding_sha256'] == binding_sha and
          case['source_cut_id'] == source['cut_id'] == sealed['p0']['p0_point']['cut_id'] and
          case['p0'] == sealed['p0']['p0_point'] and
          case['edge'] == sealed['p0']['edge'] == _compatibility_edge(request, source['source'], target) and
          all(case['source_' + field] == source['source'][field] and case['target_' + field] == target[field]
              for field in ('release_id', 'manifest_sha256', 'declaration_sha256')) and
          case['target_qualified_observation_sha256'] == sha(encoded(target)),
          'J1_DURABLE_JOIN')
    return case


def _terminal(fd, op, *, deadline, scan_budget=None, record=None):
    events = _Log.read(fd, op, deadline=deadline, scan_budget=scan_budget, record=record)
    _must(len(events) >= 5 and events[0][0]['event'] == 'LIFECYCLE_INTENT' and
          [row['event'] for row, _ in events[-3:]] == ['SEAL_DONE', 'COMMIT_COMPLETE', 'FINAL_READBACK'],
          'TERMINAL_UNCONFIRMED')
    receipt_raw = _journal_raw(fd, 'receipt.json', deadline, _J_LIMIT, scan_budget, record)
    seal_raw = _journal_raw(fd, 'seal.json', deadline, _J_LIMIT, scan_budget, record)
    receipt, seal = strict(receipt_raw), strict(seal_raw)
    seal_row, seal_tip = events[-3]
    complete, complete_sha = events[-2]
    last, _ = events[-1]
    _must(_tx_closed(receipt, {'schema','op','instance','release_id','manifest_sha256','admission_sha256','cut_id','decision_sha256','previous','inventory'}) and
          receipt['schema'] == _SCHEMA and receipt['op'] == op and _token(receipt['instance']) and
          release_id_valid(receipt['release_id']) and all(_hex(receipt[k]) for k in ('manifest_sha256','admission_sha256','decision_sha256')) and
          (receipt['cut_id'] is None or _hex(receipt['cut_id'])) and
          _tx_closed(seal, {'schema','op','instance','manifest_sha256','cut_id','receipt_sha256','before_seal'}), 'TERMINAL_JOIN')
    joined = {'receipt_sha256': sha(receipt_raw), 'seal_sha256': sha(seal_raw),
              'inventory_sha256': sha(encoded(receipt['inventory']))}
    expected_tail = ['PLACEMENT_VERIFIED', 'RECEIPT_INTENT', 'RECEIPT_DONE', 'SEAL_INTENT',
                     'SEAL_DONE', 'COMMIT_COMPLETE', 'FINAL_READBACK']
    _must([row['event'] for row, _ in events[-len(expected_tail):]] == expected_tail and
          events[-7][0]['details'] == {'inventory_sha256': joined['inventory_sha256']} and
          all(events[pos][0]['details'] == {'receipt_sha256': joined['receipt_sha256']} for pos in (-6, -5)) and
          events[-4][0]['details'] == {'receipt_sha256': joined['receipt_sha256'], 'inventory_sha256': joined['inventory_sha256']} and
          seal == {'schema': _SCHEMA, 'op': op, 'instance': receipt['instance'], 'manifest_sha256': receipt['manifest_sha256'],
                   'cut_id': receipt['cut_id'], 'receipt_sha256': joined['receipt_sha256'], 'before_seal': seal_row['before']} and
          seal_row['details'] == joined and complete['details'] == {**joined, 'seal_readback_tip': seal_tip} and
          last['details'] == {'completion_sha256': complete_sha},
          'TERMINAL_JOIN')
    intent = _intent_join(events, receipt['decision_sha256'])
    _must(receipt['instance'] == intent['instance'] and receipt['cut_id'] == intent['source_cut_id'] and
          all(receipt[field] == intent['target_' + field] for field in ('release_id', 'manifest_sha256', 'admission_sha256')),
          'TERMINAL_INTENT_JOIN')
    _deadline(deadline)
    return receipt, joined


def _history(roots, scan_budget, *, pins=None):
    """Keep only exact predecessor links and classifications, no decoded journals."""
    catalog = os.fstat(roots.ops)
    _same_named(roots.jfd, 'operations', roots.ops, catalog)
    catalog_record = _status_record(pins, roots.jfd, ('operations',))
    if catalog_record is not None:
        catalog_record('', catalog)
    consumed = set()
    history = {}
    unresolved = []
    for name in _closed_list(roots.ops, _MAX_OPS):
        _deadline(roots.deadline)
        _must(_token(name), 'HISTORY_JOIN')
        with _open_dir(roots.ops, name) as fd:
            st = os.fstat(fd)
            record = _status_record(pins, roots.jfd, ('operations', name))
            if record is not None:
                record('', st)
            try:
                receipt, joined = _terminal(fd, name, deadline=roots.deadline, scan_budget=scan_budget, record=record)
            except ReleaseError as exc:
                if exc.reason != 'TERMINAL_UNCONFIRMED':
                    raise
                _same_named(roots.ops, name, fd, st)
                unresolved.append(name)
                continue
            _same_named(roots.ops, name, fd, st)
        prior = receipt['previous']
        history[name] = (prior, joined['receipt_sha256'])
        if prior is not None:
            _must(_tx_closed(prior, {'op', 'receipt_sha256'}) and _token(prior['op']) and
                  _hex(prior['receipt_sha256']) and prior['op'] != name and prior['op'] not in consumed,
                  'HISTORY_JOIN')
            consumed.add(prior['op'])
    remaining = set(history) - consumed
    _must(len(remaining) == bool(history), 'HISTORY_JOIN')
    head = next(iter(remaining), None)
    cursor, seen = head, set()
    while cursor is not None:
        _deadline(roots.deadline)
        _must(cursor not in seen, 'HISTORY_JOIN')
        seen.add(cursor)
        prior = history[cursor][0]
        if prior is None:
            break
        cursor = prior['op']
        _must(cursor in history and history[cursor][1] == prior['receipt_sha256'], 'HISTORY_JOIN')
    _must(seen == history.keys(), 'HISTORY_JOIN')
    _same_named(roots.jfd, 'operations', roots.ops, catalog)
    return head, history, tuple(unresolved), _version(catalog)


def _previous(roots, op):
    scan_budget = _JournalScan()
    head, history, unresolved, catalog = _history(roots, scan_budget)
    _must(op not in history and op not in unresolved, 'ATTEMPT_ALREADY_EXISTS')
    _must(not unresolved, 'UNRESOLVED_PRIOR_ATTEMPT')
    if head is None:
        return None, None
    with _open_dir(roots.ops, head) as fd:
        st = os.fstat(fd)
        receipt, joined = _terminal(fd, head, deadline=roots.deadline, scan_budget=scan_budget)
        _must(history[head] == (receipt['previous'], joined['receipt_sha256']), 'HISTORY_DRIFT')
        _same_named(roots.ops, head, fd, st)
        _must(_version(os.fstat(roots.ops)) == catalog, 'HISTORY_DRIFT')
        return receipt, joined


def _owned_reply(value, deadline):
    """Detach provider values before checking them, with a bounded JSON copy."""
    nodes, size = 0, 0

    def clone(item, depth):
        nonlocal nodes, size
        _deadline(deadline)
        nodes += 1
        size += 24   # punctuation, scalar width and container overhead
        _must(depth <= _MAX_DEPTH and nodes <= _EVIDENCE_NODES_LIMIT and size <= _J_LIMIT,
              'FIXTURE_EVIDENCE_LIMIT')
        kind = type(item)
        if kind is str:
            size += len(item) * (6 if item.isascii() else 12)
            _must(size <= _J_LIMIT, 'FIXTURE_EVIDENCE_LIMIT')
            return item
        if kind is bool or item is None:
            return item
        if kind is int:
            _must(-(2**63) <= item < 2**63, 'FIXTURE_EVIDENCE_VALUE')
            return item
        if kind is list:
            return [clone(child, depth + 1) for child in item]
        _must(kind is dict, 'FIXTURE_EVIDENCE_VALUE')
        result = {}
        for key, child in item.items():
            _must(type(key) is str, 'FIXTURE_EVIDENCE_VALUE')
            result[clone(key, depth + 1)] = clone(child, depth + 1)
        return result

    try:
        _must(type(value) is dict, 'FIXTURE_EVIDENCE_VALUE')
        raw = encoded(clone(value, 0))
        _must(len(raw) <= _J_LIMIT, 'FIXTURE_EVIDENCE_LIMIT')
        detached = strict(raw)
        _deadline(deadline)
        return detached, raw
    except RuntimeError:
        raise ReleaseError('FIXTURE_EVIDENCE_CHANGED') from None


def _expect(evidence, phase, challenge, deadline):
    _deadline(deadline)
    before = encoded(challenge)
    _, accepted = _owned_reply(evidence.approve(phase, strict(before)), deadline)
    _must(accepted == before, f'{phase.upper()}_EVIDENCE_UNBOUND')
    return accepted


def _writer_roster(roster):
    return (type(roster) is list and 0 < len(roster) <= 32 and
            all(_token(item) for item in roster) and len(set(roster)) == len(roster))


def _pre_quiesce(evidence, request, prior_ref, observed, deadline):
    challenge = {'request': request, 'prior': prior_ref, 'observed_source': observed}
    answer, _ = _owned_reply(evidence.pre_quiesce(strict(encoded(challenge))), deadline)
    _must(_tx_closed(answer, {'writer_roster', 'legacy'}) and _writer_roster(answer['writer_roster']),
          'PRE_QUIESCE_ROSTER_UNBOUND')
    legacy = answer['legacy']
    if prior_ref is not None:
        _must(legacy is None, 'TYPED_SOURCE_UNBOUND')
    else:
        fields = {'owner', 'handoff_id', 'release_id', 'manifest_sha256', 'declaration_sha256', 'managed_plugins'}
        _must(_tx_closed(legacy, fields) and all(_token(legacy[key]) for key in ('owner', 'handoff_id', 'release_id')) and
              all(_hex(legacy[key]) for key in ('manifest_sha256', 'declaration_sha256')), 'LEGACY_SOURCE_ROSTER_UNBOUND')
        _ondisk_roles({'managed_plugins': legacy['managed_plugins']})
    return answer


def _expected_source(evidence, opening, previous, deadline):
    source, _ = _owned_reply(evidence.source(strict(encoded(opening))), deadline)
    _must(_tx_closed(source, {'kind','release_id','manifest_sha256','declaration_sha256','current_generation',
                           'store_id','historical_generation','historical_generation_discovered','writer_roster'}), 'SOURCE_BINDING_REQUIRED')
    _must(_token(source['release_id']) and _hex(source['manifest_sha256']) and _hex(source['declaration_sha256']) and
          _token(source['current_generation']) and _token(source['store_id']),
          'CURRENT_SOURCE_UNBOUND')
    _must(_writer_roster(source['writer_roster']) and source['writer_roster'] == opening['writer_roster'],
          'STOPPED_WRITER_ROSTER_MISMATCH')
    if source['kind'] == 'LEGACY_SOURCE_BINDING':
        legacy = opening['legacy_attribution']
        _must(previous is None and legacy is not None and
              all(legacy[k] == source[k] for k in ('release_id','manifest_sha256','declaration_sha256')) and
              source['historical_generation'] is None and source['historical_generation_discovered'] is False and
              opening['initial']['marker'] is not None and opening['initial']['marker']['kind'] == 'file' and
              all(opening['initial']['roles'][role] is not None for role in ('hermes-agent', _ROLE_SOURCE)), 'LEGACY_SOURCE_UNBOUND')
    elif source['kind'] == 'TYPED_INSTALL':
        _must(previous is not None and source['release_id'] == previous['release_id'] and
              source['manifest_sha256'] == previous['manifest_sha256'] and
              type(source['historical_generation_discovered']) is bool and
              (_token(source['historical_generation']) if source['historical_generation_discovered'] else source['historical_generation'] is None), 'TYPED_SOURCE_UNBOUND')
    else:
        raise ReleaseError('SOURCE_KIND_INVALID')
    return source


def _expected_target(evidence, request, declaration, deadline):
    pins = {'release_id': request['release_id'], 'manifest_sha256': request['manifest_sha256'],
            'declaration_sha256': declaration}
    answer, _ = _owned_reply(evidence.target(dict(pins)), deadline)
    _must(_tx_closed(answer, pins.keys() | {'kind', 'generation', 'store_id'}) and
          answer['kind'] == 'QUALIFIED_TARGET_DECLARATION' and _token(answer['generation']) and _token(answer['store_id']) and
          all(answer[key] == value for key, value in pins.items()), 'TARGET_DECLARATION_UNBOUND')
    return answer


def _compatibility_edge(request, source, target):
    fields = ('release_id', 'manifest_sha256', 'declaration_sha256', 'store_id')
    return {'operation': request['mode'], 'op': request['op'],
            'source': {**{k: source[k] for k in fields}, 'generation': source['current_generation']},
            'target': {**{k: target[k] for k in fields}, 'generation': target['generation']}}


def _bound_point(evidence, preseal, edge, cut, deadline):
    answer, _ = _owned_reply(evidence.custody(strict(encoded(preseal))), deadline)
    _must(_tx_closed(answer, {'p0_point', 'edge'}) and _tx_closed(answer['p0_point'], _POINT_FIELDS) and
          _token(answer['p0_point']['recovery_point_id']) and answer['p0_point']['cut_id'] == cut and
          all(_hex(answer['p0_point'][k]) for k in _POINT_FIELDS - {'recovery_point_id', 'cut_id'}), 'P0_POINT_UNBOUND')
    _must(answer['edge'] == edge, 'DIRECTIONAL_EDGE_UNBOUND')
    return answer


def _create_dir(parent, name):
    os.mkdir(name, 0o700, dir_fd=parent)
    with _open_dir(parent, name) as fd:
        os.fsync(fd)
        identity = _tx_identity(fd)
    os.fsync(parent)
    st = _tx_named(parent, name)
    _must(st is not None and _object(st) == identity, 'DIRECTORY_READBACK')
    return identity


def _stock_signature(fd, roles, *, deadline=None, pins=None, pinpoint=None):
    if fd is None:
        return dict.fromkeys(roles)
    result = {}
    for role in roles:
        if role.startswith('plugins/') and _tx_named(fd, 'plugins') is None:
            result[role] = None
            continue
        with contextlib.ExitStack() as stack:
            parent, name = _role_parent(fd, role, stack)
            record = None if pinpoint is None else _status_record(pins, pinpoint[0],
                                                                 pinpoint[1] + tuple(role.split('/')))
            result[role] = _tx_member(parent, name, deadline=deadline, record=record)
    return result


def _internal_signature(fd, roles, parent_id, *, deadline, pins=None, pinpoint=None):
    observed = _stock_signature(fd, roles, deadline=deadline, pins=pins, pinpoint=pinpoint)
    if fd is None:
        _must(parent_id is None, 'PLUGIN_PARENT_DRIFT')
        return observed
    expected_top = {role for role, value in observed.items() if value is not None and '/' not in role}
    record = None if pinpoint is None else _status_record(pins, *pinpoint)
    if parent_id is not None:
        expected_top.add('plugins')
        with _open_dir(fd, 'plugins') as pfd:
            _must(_tx_identity(pfd) == parent_id, 'PLUGIN_PARENT_DRIFT')
            expected_plugins = {role.split('/', 1)[1] for role, value in observed.items()
                                if value is not None and role.startswith('plugins/')}
            if record is not None:
                record('plugins', os.fstat(pfd))
            _must(set(_closed_list(pfd, 128)) == expected_plugins, 'PRIVATE_ROLE_ROSTER')
    elif record is not None:
        record('plugins', _tx_named(fd, 'plugins'))
    _must(set(_closed_list(fd, 128)) == expected_top, 'PRIVATE_ROLE_ROSTER')
    return observed


def _file_state(roots, op, receipt, *, require_permit_absent=True, pins=None):
    inv = receipt['inventory']
    _must(_tx_closed(inv, {'live','retained','stage_identity','stage_plugins','retained_identity','retained_plugins','roles'}), 'TERMINAL_INVENTORY')
    roots.check_paths()
    snap = _snapshot(roots, [role.split('/', 1)[1] for role in inv['roles'] if role.startswith('plugins/')], pins=pins)
    permit = _tx_named(roots.jfd, 'start.permit')
    _must(snap == inv['live'] and
          (not require_permit_absent or permit is None), 'TERMINAL_INVENTORY')
    j = _status_record(pins, roots.jfd)
    if j is not None:
        j('start.permit', permit)
    with _open_dir(roots.hparent, roots.home.name) as hfd:
        stage_name, retained_name = f'.friday-stage-{op}', f'.friday-retained-{op}'
        h = _status_record(pins, roots.hparent, (roots.home.name,))
        with _open_dir(hfd, stage_name) as stage:
            if h is not None:
                h(stage_name, os.fstat(stage))
            _must(_tx_identity(stage) == inv['stage_identity'] and
                  not any(_internal_signature(stage, inv['roles'], inv['stage_plugins'], deadline=roots.deadline,
                          pins=pins, pinpoint=(roots.hparent, (roots.home.name, stage_name))).values()), 'STAGE_INVENTORY')
        if inv['retained_identity'] is None:
            retained = _tx_named(hfd, retained_name)
            _must(retained is None and not any(inv['retained'].values()), 'RETAINED_INVENTORY')
            if h is not None:
                h(retained_name, retained)
        else:
            with _open_dir(hfd, retained_name) as retain:
                if h is not None:
                    h(retained_name, os.fstat(retain))
                _must(_tx_identity(retain) == inv['retained_identity'] and
                      _internal_signature(retain, inv['roles'], inv['retained_plugins'], deadline=roots.deadline,
                                          pins=pins, pinpoint=(roots.hparent, (roots.home.name, retained_name))) == inv['retained'],
                      'RETAINED_INVENTORY')
    return inv


def _check_cas(roots, plugins, agreed, *, writer=True):
    roots.check(writer=writer)
    observed = _snapshot(roots, plugins)
    _must(observed == agreed, 'LIVE_CAS_DRIFT')
    return observed


def _role_content(row):
    if row is None:
        return None
    return {key: value for key, value in row.items() if key != 'id'}


def _same_roles(a, b):
    return {k: _role_content(v) for k, v in a.items()} == {k: _role_content(v) for k, v in b.items()}


def _matches_manifest(manifest, roles):
    entries = _manifest_rows(manifest)
    for role, entry in roles.items():
        root = entries[role]
        _must(entry is not None and entry['kind'] == root['kind'] and
              stat.S_IMODE(entry['id'][2]) == root['mode'], 'ARTIFACT_ROLE_DRIFT')
        if root['kind'] == 'file':
            _must(entry['sha256'] == root['sha256'] and entry['size'] == root['size'], 'ARTIFACT_ROLE_DRIFT')
        else:
            prefix = role + '/'
            leaves = {key[len(prefix):]: value for key, value in entries.items() if key.startswith(prefix)}
            _must(entry['sha256'] == sha(encoded(leaves)), 'ARTIFACT_ROLE_DRIFT')


def execute(lease, request, evidence, *, fault=None):
    """Test-only placement of closed file roles. No product/manager/custody calls."""
    _must(type(lease) is Lease and isinstance(evidence, _FixtureEvidence), 'HELD_CONTEXT_REQUIRED')
    lease.check()
    _must(not lease._claimed, 'LEASE_ATTEMPT_CONSUMED')
    _must(_tx_closed(request, _REQUEST_FIELDS) and all(_token(request[k]) for k in ('op','instance','release_id')) and
          all(_hex(request[k]) for k in ('manifest_sha256','admission_sha256','preimage')) and
          request['mode'] in ('FRESH_INSTALL','EXISTING_UPGRADE'), 'REQUEST_INVALID')
    lease._claimed = True
    request = strict(encoded(request))
    op = request['op']
    fresh = request['mode'] == 'FRESH_INSTALL'
    manifest = verify_artifact(lease.sfd, request['release_id'], request['release_id'],
                               request['manifest_sha256'], request['admission_sha256'], deadline=lease.deadline)
    candidate_roles = _ondisk_roles(manifest)
    declaration = manifest['provenance']['declaration_sha256']
    _must(_hex(declaration), 'TARGET_DECLARATION_UNBOUND')
    previous, prior_join = _previous(lease, op)
    prior_ref = None if previous is None else {'op': previous['op'], 'receipt_sha256': prior_join['receipt_sha256']}
    prior_manifest = None
    if previous is not None:
        _must(not fresh and previous['instance'] == request['instance'], 'PREVIOUS_INSTANCE_UNBOUND')
        _file_state(lease, previous['op'], previous, require_permit_absent=False)
        prior_manifest = verify_artifact(lease.sfd, previous['release_id'], previous['release_id'],
                                         previous['manifest_sha256'], previous['admission_sha256'], deadline=lease.deadline)
        _matches_manifest(prior_manifest, {role: previous['inventory']['live']['roles'][role] for role in _ondisk_roles(prior_manifest)})
    pre_quiesce = None if fresh else _pre_quiesce(evidence, request, prior_ref, _snapshot(lease, []), lease.deadline)
    legacy = None if pre_quiesce is None else pre_quiesce['legacy']
    if prior_manifest is not None:
        source_roles = _ondisk_roles(prior_manifest)
    elif legacy is not None:
        source_roles = _ondisk_roles({'managed_plugins': legacy['managed_plugins']})
    else:
        source_roles = []
    roles = sorted(set(candidate_roles) | set(source_roles))
    target_only = sorted(set(candidate_roles) - set(source_roles))
    target_plugins = list(manifest['managed_plugins'])
    plugins = [r.split('/', 1)[1] for r in roles if r.startswith('plugins/')]
    # Occupied target-only names have no positive source ownership. Refuse even
    # before reading the contents of those entries, independently of the CAS.
    if not fresh and _tx_named(lease.hparent, lease.home.name) is not None:
        with _open_dir(lease.hparent, lease.home.name) as hfd:
            for role in target_only:
                _deadline(lease.deadline)
                if role.startswith('plugins/') and _tx_named(hfd, 'plugins') is None:
                    continue
                with contextlib.ExitStack() as stack:
                    parent, name = _role_parent(hfd, role, stack)
                    _must(_tx_named(parent, name) is None, 'TARGET_ONLY_ROLE_OCCUPIED')
    initial = _snapshot(lease, plugins)
    # The caller binds the effective managed endpoints, including those being retired.
    _must(sha(encoded(initial)) == request['preimage'], 'LIVE_CAS_DRIFT')
    _must(all(initial['roles'][role] is None for role in target_only), 'TARGET_ONLY_ROLE_OCCUPIED')
    _must(all(initial['roles'][role] is not None for role in source_roles), 'SOURCE_MANAGED_ROLE_ABSENT')
    if previous is not None:
        previous_live = previous['inventory']['live']
        _must(all(initial[k] == previous_live[k] for k in ('parent','home','plugins','marker')) and
              all(initial['roles'][role] == previous_live['roles'][role] for role in source_roles), 'PREVIOUS_ACTIVE_DRIFT')
    permit = _tx_member(lease.jfd, 'start.permit', deadline=lease.deadline)
    stage_name, retire_name = f'.friday-stage-{op}', f'.friday-retained-{op}'
    if initial['home'] is not None:
        with _open_dir(lease.hparent, lease.home.name) as hfd:
            _must(_tx_named(hfd, stage_name) is None and _tx_named(hfd, retire_name) is None, 'FOREIGN_PLACEMENT_OBJECT')
    _must(not fresh or (initial['empty'] and permit is None and previous is None), 'EMPTY_NOT_PROVEN')
    _must(fresh or initial['home'] is not None, 'EXISTING_SOURCE_ABSENT')
    _must(permit is None or permit['kind'] == 'file', 'PERMIT_PREIMAGE_INVALID')
    cut = None if fresh else sha(encoded({'op': op, 'instance': request['instance'], 'initial': request['preimage']}))
    lock_st = _tx_named(lease.jfd, 'writer.lock')
    _must(lock_st is not None, 'WRITER_LOCK_UNBOUND')
    _private_ordinary(lock_st, directory=False)
    lock_expected = _object(lock_st)
    if fresh:
        # A proven empty instance has no process to stop. Require both stable
        # locks before recording a new attempt in that branch.
        lease._stopped = True
        lease.take_writer()
        _must(lease._lock_ids['writer.lock'] == lock_expected, 'WRITER_LOCK_PREIMAGE_DRIFT')
    opening = {'request': request, 'initial': initial, 'permit': permit, 'cut_id': cut,
               'admission_lock': lease._lock_ids['admission.lock'], 'writer_lock_preimage': lock_expected,
               'writer_roster': [] if fresh else pre_quiesce['writer_roster'],
               'legacy_attribution': legacy, 'source_managed_roles': source_roles, 'target_only_absent': target_only,
               'fixture_only': True, 'empty': fresh, 'before': prior_ref, 'budget_seconds': _FS_SECONDS,
               'j0_scope': [] if fresh else ['start_permit','stop_fixture','p0_fixture'], 'h_write_set': []}
    _expect(evidence, 'begin', opening, lease.deadline)
    _must(_previous(lease, op) == (previous, prior_join), 'HISTORY_DRIFT')
    if previous is not None:
        _file_state(lease, previous['op'], previous, require_permit_absent=False)
    _check_cas(lease, plugins, initial, writer=False)
    _must(_tx_member(lease.jfd, 'start.permit', deadline=lease.deadline) == permit, 'PERMIT_PREIMAGE_DRIFT')
    lease.check(writer=fresh)
    _create_dir(lease.ops, op)
    with _open_dir(lease.ops, op) as opfd:
        log = _Log(opfd, op, lease.deadline)
        op_identity = _tx_identity(opfd)
        log.put('LIFECYCLE_INTENT', opening)
        plan = dict(initial)
        plan['roles'] = dict(initial['roles'])
        source = None
        target = None
        p0 = None
        source_binding = None

        def locate():
            st = _tx_named(lease.ops, op)
            _must(st is not None and _object(st) == op_identity, 'OPERATION_IDENTITY_DRIFT')

        def check(*, writer=True, permit_absent=True):
            locate()
            observed = _check_cas(lease, plugins, plan, writer=writer)
            if permit_absent:
                _must(_tx_named(lease.jfd, 'start.permit') is None, 'PERMIT_DRIFT')
            return observed

        def interrupt(cut_name):
            if fault is not None:
                fault(cut_name)

        if not fresh:
            if permit is not None:
                log.put('START_PERMIT_INTENT', {'permit': permit})
                check(writer=False, permit_absent=False)
                _must(_tx_member(lease.jfd, 'start.permit', deadline=lease.deadline) == permit, 'PERMIT_PREIMAGE_DRIFT')
                os.unlink('start.permit', dir_fd=lease.jfd)
                os.fsync(lease.jfd)
                check(writer=False)
                log.put('START_PERMIT_DONE', {'absent': True})
                interrupt('after_permit_removal')
            stop = {'op': op, 'cut_id': cut, 'permit_absent': True,
                    'fixture_state': 'STOPPED_FENCED', 'initial_sha256': request['preimage'],
                    'writer_roster': opening['writer_roster'],
                    'admission_lock': lease._lock_ids['admission.lock']}
            log.put('STOP_INTENT', stop)
            check(writer=False)
            _expect(evidence, 'stop', stop, lease.deadline)
            check(writer=False)
            log.put('STOP_DONE', stop)
        if not fresh:
            lease._stopped = True
            lease.take_writer()
            _must(lease._lock_ids['writer.lock'] == lock_expected, 'WRITER_LOCK_PREIMAGE_DRIFT')
            target = _expected_target(evidence, request, declaration, lease.deadline)
            source = _expected_source(evidence, opening, previous, lease.deadline)
            if prior_manifest is not None:
                _must(source['declaration_sha256'] == prior_manifest['provenance']['declaration_sha256'], 'SOURCE_DECLARATION_UNBOUND')
            first = sha(encoded(check()))
            staged = {'op': op, 'cut_id': cut, 'source_observation_id': sha(encoded([op, cut, first])),
                      'first_readback_sha256': first, 'state': 'STOPPED_FENCED', 'initial': initial,
                      'writer_lock': lease._lock_ids['writer.lock'], 'roster': source['writer_roster'], 'source': source}
            log.put('STOPPED_SOURCE', staged)
            log.put('P0_COPY_INTENT', staged)
            check()
            _expect(evidence, 'copy', staged, lease.deadline)
            check()
            log.put('P0_COPY_DONE', {'staged_sha256': sha(encoded(staged))})
            second = sha(encoded(check()))
            _must(first == second, 'SOURCE_CUT_DRIFT')
            source_binding = {**staged, 'second_readback_sha256': second, 'kind': source['kind'],
                              'historical_marker_is_evidence_only': source['kind'] == 'LEGACY_SOURCE_BINDING'}
            log.put('P0_SEAL_INTENT', {'binding_sha256': sha(encoded(source_binding))})
            check()
            _expect(evidence, 'seal', source_binding, lease.deadline)
            edge = _compatibility_edge(request, source, target)
            p0 = _bound_point(evidence, {**source_binding, 'compatibility_edge': edge}, edge, cut, lease.deadline)
            check()
            log.put('P0_SEAL_DONE', {'p0': p0, 'binding_sha256': sha(encoded(source_binding))})
        case = {'empty': fresh, 'mode': request['mode'], 'op': op, 'instance': request['instance'],
                'source_release_id': None if fresh else source['release_id'],
                'source_manifest_sha256': None if fresh else source['manifest_sha256'],
                'source_declaration_sha256': None if fresh else source['declaration_sha256'],
                'source_cut_id': cut, 'source_binding_sha256': None if fresh else sha(encoded(source_binding)),
                'target_release_id': request['release_id'], 'target_manifest_sha256': request['manifest_sha256'],
                'target_declaration_sha256': declaration, 'target_admission_sha256': request['admission_sha256'],
                'target_qualified_observation_sha256': None if fresh else sha(encoded(target)),
                'p0': None if fresh else p0['p0_point'], 'edge': None if fresh else p0['edge'], 'preimage': initial,
                'source_managed_roles': source_roles, 'target_only_absent': target_only,
                'j0_tip': log.tip, 'admission_lock': lease._lock_ids['admission.lock'],
                'writer_lock': lease._lock_ids['writer.lock'], 'budget_seconds': _FS_SECONDS,
                'write_set': {'home_if_absent': fresh, 'managed_plugins_parent_if_needed': bool(target_plugins),
                              'stage': stage_name, 'retire': None if fresh else retire_name, 'roles': roles, 'receipt': 'receipt.json', 'seal': 'seal.json'}}
        admitted = _expect(evidence, 'admit', case, lease.deadline)
        decision_sha = sha(admitted)
        check()
        log.put('PREPLACEMENT_INTENT', admitted)
        _intent_join(_Log.read(opfd, op, deadline=lease.deadline), decision_sha)

        def effect(event, detail, operation, readback):
            check()
            log.put(event + '_INTENT', detail)
            check()
            out = operation()
            result = readback(out)
            check()
            log.put(event + '_DONE', result)
            return out

        if plan['home'] is None:
            def home_plan(identity):
                plan['home'] = identity
                return {'identity': identity}
            effect('CREATE_HOME', {'initial': None}, lambda: _create_dir(lease.hparent, lease.home.name), home_plan)
        with _open_dir(lease.hparent, lease.home.name) as hfd:
            _must(_tx_identity(hfd) == plan['home'], 'HOME_IDENTITY_DRIFT')
            if target_plugins and plan['plugins'] is None:
                def plugins_plan(identity):
                    plan['plugins'] = identity
                    plan['empty'] = False
                    return {'identity': identity}
                effect('CREATE_PLUGINS', {'initial': None}, lambda: _create_dir(hfd, 'plugins'), plugins_plan)
            def add_internal(name, identity):
                st = _tx_named(hfd, name)
                _must(st is not None and _object(st) == identity, 'DIRECTORY_READBACK')
                plan['empty'] = False
                return {'identity': identity}
            sid = effect('CREATE_STAGE', {'initial': None}, lambda: _create_dir(hfd, stage_name), lambda i: add_internal(stage_name, i))
            rid = None if fresh else effect('CREATE_RETAINED', {'initial': None}, lambda: _create_dir(hfd, retire_name), lambda i: add_internal(retire_name, i))
            retained = contextlib.nullcontext(None) if fresh else _open_dir(hfd, retire_name)
            with _open_dir(hfd, stage_name) as sfd, retained as rfd, _open_dir(lease.sfd, request['release_id']) as afd:
                _must(_tx_identity(sfd) == sid and (rfd is None or _tx_identity(rfd) == rid), 'STAGE_IDENTITY_DRIFT')
                artifact_st = os.fstat(afd)

                def verify_held_artifact():
                    _same_named(lease.sfd, request['release_id'], afd, artifact_st)
                    _must(_verify_fd(afd, request['release_id'], request['manifest_sha256'],
                                     request['admission_sha256'], deadline=lease.deadline) == manifest, 'ARTIFACT_READBACK')
                    _same_named(lease.sfd, request['release_id'], afd, artifact_st)

                verify_held_artifact()
                artifact_initial = _stock_signature(afd, candidate_roles, deadline=lease.deadline)
                _matches_manifest(manifest, artifact_initial)
                stage_plan = {r: None for r in roles}
                retire_plan = {r: None for r in roles}
                stage_parent = None
                retire_parent = None

                def check_internal():
                    sst, rst = _tx_named(hfd, stage_name), _tx_named(hfd, retire_name)
                    _must(sst is not None and _object(sst) == sid and (None if rst is None else _object(rst)) == rid, 'STAGE_IDENTITY_DRIFT')
                    _must(_internal_signature(sfd, roles, stage_parent, deadline=lease.deadline) == stage_plan and
                          _internal_signature(rfd, roles, retire_parent, deadline=lease.deadline) == retire_plan,
                          'STAGED_RETAINED_DRIFT')

                def private_stage():
                    nonlocal stage_parent
                    check_internal()
                    if target_plugins:
                        stage_parent = _create_dir(sfd, 'plugins')
                    for role in candidate_roles:
                        check()
                        _same_named(lease.sfd, request['release_id'], afd, artifact_st)
                        with contextlib.ExitStack() as stack:
                            sourcefd, source_name = _role_parent(afd, role, stack)
                            destfd, dest_name = _role_parent(sfd, role, stack)
                            _must(source_name == dest_name and _tx_member(sourcefd, source_name, deadline=lease.deadline) == artifact_initial[role], 'ARTIFACT_READBACK')
                            if role == _ROLE_SOURCE:
                                copy_file(sourcefd, destfd, source_name, deadline=lease.deadline)
                            else:
                                src = stack.enter_context(_open_dir(sourcefd, source_name))
                                _create_dir(destfd, dest_name)
                                dst = stack.enter_context(_open_dir(destfd, dest_name))
                                copy_tree(src, dst, deadline=lease.deadline)
                                os.fchmod(dst, stat.S_IMODE(os.fstat(src).st_mode))
                                os.fsync(dst)
                                os.fsync(destfd)
                            staged_member = _tx_member(destfd, dest_name, deadline=lease.deadline)
                            _must(staged_member is not None and _role_content(staged_member) == _role_content(artifact_initial[role]) and
                                  stat.S_IMODE(staged_member['id'][2]) == stat.S_IMODE(artifact_initial[role]['id'][2]), 'STAGING_READBACK')
                            stage_plan[role] = staged_member
                            check_internal()
                    verify_held_artifact()
                    return {'staged': stage_plan.copy()}

                effect('STAGE_CANDIDATE', {'roles': candidate_roles}, private_stage, lambda report: report)
                if any(role.startswith('plugins/') and initial['roles'][role] is not None for role in roles):
                    def retain_plugins():
                        check_internal()
                        return _create_dir(rfd, 'plugins')
                    def bind_retire_parent(identity):
                        nonlocal retire_parent
                        retire_parent = identity
                        check_internal()
                        return {'identity': identity}
                    effect('CREATE_RETAIN_PLUGINS', {'initial': None}, retain_plugins, bind_retire_parent)
                interrupt('before_first_rename')
                for role in roles:
                    old = plan['roles'][role]
                    if old is not None:
                        _must(role in source_roles, 'RETIRE_SOURCE_OWNERSHIP_REQUIRED')
                        def retire():
                            check_internal()
                            with contextlib.ExitStack() as stack:
                                srcfd, leaf = _role_parent(hfd, role, stack)
                                dstfd, dest = _role_parent(rfd, role, stack)
                                _must(_tx_member(srcfd, leaf, deadline=lease.deadline) == old and _tx_named(dstfd, dest) is None, 'RETIRE_PREIMAGE_DRIFT')
                                rename_new(srcfd, leaf, dstfd, dest)
                                os.fsync(srcfd)
                                os.fsync(dstfd)
                                _must(_tx_named(srcfd, leaf) is None and _tx_member(dstfd, dest, deadline=lease.deadline) == old, 'RETIRE_READBACK')
                            plan['roles'][role] = None
                            retire_plan[role] = old
                            check_internal()
                            return {'role': role, 'retained': old}
                        effect('RETIRE_ROLE', {'role': role, 'expected': old}, retire, lambda report: report)
                    new = stage_plan[role]
                    if new is not None:
                        def place():
                            check_internal()
                            with contextlib.ExitStack() as stack:
                                srcfd, leaf = _role_parent(sfd, role, stack)
                                dstfd, dest = _role_parent(hfd, role, stack)
                                _must(_tx_member(srcfd, leaf, deadline=lease.deadline) == new and _tx_named(dstfd, dest) is None and
                                      (not role.startswith('plugins/') or _tx_identity(dstfd) == plan['plugins']), 'PLACE_PREIMAGE_DRIFT')
                                rename_new(srcfd, leaf, dstfd, dest)
                                os.fsync(srcfd)
                                os.fsync(dstfd)
                                _must(_tx_named(srcfd, leaf) is None and _tx_member(dstfd, dest, deadline=lease.deadline) == new, 'PLACE_READBACK')
                            stage_plan[role] = None
                            plan['roles'][role] = new
                            check_internal()
                            return {'role': role, 'active': new}
                        effect('PLACE_ROLE', {'role': role, 'expected': new}, place, lambda report: report)
                check_internal()
                verify_held_artifact()
                inventory_join = {'live': check(), 'retained': retire_plan, 'stage_identity': sid, 'stage_plugins': stage_parent,
                                  'retained_identity': rid, 'retained_plugins': retire_parent, 'roles': roles}
                _matches_manifest(manifest, {r: plan['roles'][r] for r in candidate_roles})
                _must(_same_roles({r: plan['roles'][r] for r in candidate_roles}, artifact_initial) and
                      retire_plan == initial['roles'], 'COMPOSITION_READBACK')
                log.put('PLACEMENT_VERIFIED', {'inventory_sha256': sha(encoded(inventory_join))})
                receipt = {'schema': _SCHEMA, 'op': op, 'instance': request['instance'], 'release_id': request['release_id'],
                           'manifest_sha256': request['manifest_sha256'], 'admission_sha256': request['admission_sha256'], 'cut_id': cut,
                           'decision_sha256': decision_sha, 'previous': prior_ref, 'inventory': inventory_join}
                receipt_raw = encoded(receipt)
                receipt_sha = sha(receipt_raw)
                effect('RECEIPT', {'receipt_sha256': receipt_sha},
                       lambda: write_once(opfd, 'receipt.json', receipt_raw, deadline=lease.deadline),
                       lambda _: {'receipt_sha256': sha(read_at(opfd, 'receipt.json', limit=_J_LIMIT, deadline=lease.deadline))})
                _must(read_at(opfd, 'receipt.json', limit=_J_LIMIT, deadline=lease.deadline) == receipt_raw, 'RECEIPT_READBACK')
                interrupt('receipt_before_seal')
                check_internal()
                check()
                log.put('SEAL_INTENT', {'receipt_sha256': receipt_sha, 'inventory_sha256': sha(encoded(inventory_join))})
                seal = {'schema': _SCHEMA, 'op': op, 'instance': request['instance'], 'manifest_sha256': request['manifest_sha256'],
                        'cut_id': cut, 'receipt_sha256': receipt_sha, 'before_seal': log.tip}
                seal_raw = encoded(seal)
                check_internal()
                check()
                write_once(opfd, 'seal.json', seal_raw, deadline=lease.deadline,
                           before_parent_fsync=lambda: interrupt('seal_before_parent_fsync'))
                interrupt('before_final_readback')
                check()
                _must(read_at(opfd, 'seal.json', limit=_J_LIMIT, deadline=lease.deadline) == seal_raw and
                      read_at(opfd, 'receipt.json', limit=_J_LIMIT, deadline=lease.deadline) == receipt_raw, 'SEAL_READBACK')
                check_internal()
                _file_state(lease, op, receipt)
                check()
                joined = {'receipt_sha256': receipt_sha, 'seal_sha256': sha(seal_raw), 'inventory_sha256': sha(encoded(inventory_join))}
                seal_tip = log.put('SEAL_DONE', joined)
                interrupt('before_terminal_j')
                check_internal()
                check()
                completion_sha = log.put('COMMIT_COMPLETE', {**joined, 'seal_readback_tip': seal_tip})
                # Independently re-open the complete chain and verify the new terminal record's own raw digest.
                events = _Log.read(opfd, op, deadline=lease.deadline)
                _must(events[-1][1] == completion_sha and events[-1][0]['event'] == 'COMMIT_COMPLETE', 'TERMINAL_TIP_READBACK')
                check_internal()
                _file_state(lease, op, receipt)
                check()
                log.put('FINAL_READBACK', {'completion_sha256': completion_sha})
                confirmed = status(lease, op)
                expected = {'state': 'FILE_COMMITTED', 'op': op, 'release_id': request['release_id'], **joined}
                _must(confirmed == expected, 'FINAL_READBACK_MISMATCH')
                return confirmed


def status(roots, op):
    try:
        _must(_token(op), 'OP_INVALID')
        roots.check_paths()
        if type(roots) is Lease:
            roots.check()
        pins = {}
        for root_fd in (roots.hparent, roots.sfd, roots.jfd):
            _status_record(pins, root_fd)('', os.fstat(root_fd))
        scan_budget = _JournalScan()
        scope = _history(roots, scan_budget, pins=pins)
        head, history, unresolved, catalog = scope
        _must(op in history, 'TERMINAL_UNCONFIRMED')
        current = op == head and not unresolved
        with _open_dir(roots.ops, op) as fd:
            before = os.fstat(fd)
            receipt, joined = _terminal(fd, op, deadline=roots.deadline, scan_budget=scan_budget,
                                        record=_status_record(pins, roots.jfd, ('operations', op)))
            _must(history[op] == (receipt['previous'], joined['receipt_sha256']), 'HISTORY_DRIFT')
            if not current:
                _same_named(roots.ops, op, fd, before)
                _must(_history(roots, scan_budget, pins=pins) == scope, 'HISTORY_DRIFT')
                _must(_version(os.fstat(roots.ops)) == catalog, 'HISTORY_DRIFT')
                _recheck_status_pins(pins, roots.deadline)
                if type(roots) is Lease:
                    roots.check()
                return {'state': 'HISTORICAL_FILE_COMMITTED', 'reason': 'UNRESOLVED_SUCCESSOR' if unresolved else 'SUPERSEDED',
                        'op': op, 'release_id': receipt['release_id'], **joined}
            _file_state(roots, op, receipt, pins=pins)
            manifest = verify_artifact(roots.sfd, receipt['release_id'], receipt['release_id'], receipt['manifest_sha256'],
                                       receipt['admission_sha256'], deadline=roots.deadline,
                                       record=_status_record(pins, roots.sfd, (receipt['release_id'],)))
            _matches_manifest(manifest, {role: receipt['inventory']['live']['roles'][role] for role in _ondisk_roles(manifest)})
            _file_state(roots, op, receipt, pins=pins)
            _must(_history(roots, scan_budget, pins=pins) == scope, 'HISTORY_DRIFT')
            _same_named(roots.ops, op, fd, before)
            roots.check_paths()
            _must(_version(os.fstat(roots.ops)) == catalog, 'HISTORY_DRIFT')
            _recheck_status_pins(pins, roots.deadline)
            if type(roots) is Lease:
                roots.check()
        return {'state': 'FILE_COMMITTED', 'op': op, 'release_id': receipt['release_id'], **joined}
    except (ReleaseError, OSError, KeyError, TypeError, RecursionError, ValueError):
        return {'state': 'HOLD_UNKNOWN', 'reason': 'RECONCILIATION_REQUIRED'}


def status_paths(home, store, journal, op, *, deadline=None):
    try:
        roots = _Roots(home, store, journal)
        if deadline is not None:
            roots.deadline = deadline
        with roots:
            return status(roots, op)
    except (ReleaseError, OSError, KeyError, TypeError, RecursionError, ValueError):
        return {'state': 'HOLD_UNKNOWN', 'reason': 'RECONCILIATION_REQUIRED'}


def cli(phase, input_path, *, started):
    """One dispatcher; no credentials, admission issuance, or product execution."""
    try:
        _must(phase in _PHASES and 0 <= time.monotonic() - started < _FS_SECONDS, 'REQUEST_INVALID')
        if phase in ('release-add', 'release-install', 'release-update'):
            return 2, {'state': 'HOLD', 'phase': phase, 'reason': 'OFFLINE_ADMISSION_UNBOUND'}
        path = _path(input_path)
        parent = dirfd(path.parent)
        try:
            with contextlib.closing(_FD(open_file_at(parent, path.name))) as input_fd:
                st = os.fstat(input_fd.fd)
                _private_ordinary(st, directory=False)
                _must(0 < st.st_size <= 64 * 1024, 'INPUT_LIMIT')
                data = os.read(input_fd.fd, st.st_size + 1)
                after = os.fstat(input_fd.fd)
                _must(len(data) == st.st_size and _object(after) == _object(st) and
                      after.st_size == st.st_size and after.st_ctime_ns == st.st_ctime_ns, 'INPUT_DRIFT')
            spec = strict(data)
        finally:
            os.close(parent)
        base = {'schema', 'store'}
        if phase == 'release-verify':
            _must(_tx_closed(spec, base | {'release_id','manifest_sha256','admission_sha256'}) and spec['schema'] == _SCHEMA and
                  release_id_valid(spec['release_id']) and _hex(spec['manifest_sha256']) and _hex(spec['admission_sha256']),
                  'INPUT_SHAPE')
            sfd = dirfd(_path(spec['store']))
            try:
                _private_ordinary(os.fstat(sfd), directory=True)
                manifest = verify_artifact(sfd, spec['release_id'], spec['release_id'], spec['manifest_sha256'],
                                           spec['admission_sha256'], deadline=started + _FS_SECONDS)
            finally:
                os.close(sfd)
            result = {'state': 'VERIFIED_FILE_ONLY', 'release_id': manifest['release_id'], 'manifest_sha256': spec['manifest_sha256']}
        else:
            _must(_tx_closed(spec, base | {'home','journal','op'}) and spec['schema'] == _SCHEMA, 'INPUT_SHAPE')
            result = status_paths(spec['home'], spec['store'], spec['journal'], spec['op'], deadline=started + _FS_SECONDS)
        _must(0 <= time.monotonic() - started < _FS_SECONDS, 'BUDGET_EXPIRED')
        return (0 if result['state'] in ('VERIFIED_FILE_ONLY', 'FILE_COMMITTED') else 2), result
    except ReleaseError as exc:
        return 2, {'state': 'HOLD', 'phase': phase, 'reason': exc.reason}
    except (OSError, KeyError, TypeError, RecursionError, ValueError):
        return 2, {'state': 'HOLD', 'phase': phase, 'reason': 'INPUT_OR_FILESYSTEM_REFUSED'}


class _FD:
    def __init__(self, fd):
        self.fd = fd

    def close(self):
        os.close(self.fd)
