"""Offline interpretation of ordinary lifecycle evidence.

Callers supply normalized readbacks in one monotonic clock domain and retain
the operation, dispatch and writer custody. This module has no manager client.
"""

import ctypes
import errno
import os
import secrets
import stat
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import PurePosixPath


_SCOPE = ("unit", "boot_id", "manager_epoch")
_PROCESS = ("main_pid", "invocation_id", "pid_start", "cgroup")
_MANAGER = (*_SCOPE, *_PROCESS, "load_state", "active_state", "sub_state",
            "control_pid", "jobs_pending", "result", "exec_main_code", "exec_main_status")
_PRODUCT = ("home", "release_sha256", "runtime_sha256", "owner_uid")
_HEARTBEAT_MAX_AGE = 60


@dataclass(frozen=True)
class LifecycleObservation:
    state: str
    activity: str = "UNKNOWN"


def _seconds(value):
    return type(value) in (int, float) and 0 <= value <= 10**12


def _within(observation, earliest, latest):
    if not isinstance(observation, dict):
        return False
    timestamp = observation.get("sampled_at")
    return _seconds(timestamp) and earliest <= timestamp <= latest


def _same_fields(expected, actual, fields):
    return all(key in expected and key in actual
               and type(expected[key]) is type(actual[key])
               and expected[key] == actual[key] for key in fields)


def _text(value):
    return type(value) is str and bool(value)


def _digest(value):
    return (_text(value) and len(value) == 64
            and all(character in "0123456789abcdef" for character in value))


def _product_pinned(expected):
    home = expected.get("home")
    uid = expected.get("owner_uid")
    profiles = expected.get("profiles")
    return (
        _text(home) and home.startswith("/") and not home.startswith("//") and "\0" not in home
        and str(PurePosixPath(home)) == home and ".." not in PurePosixPath(home).parts
        and _digest(expected.get("release_sha256")) and _digest(expected.get("runtime_sha256"))
        and type(uid) is int and uid >= 0
        and type(profiles) is tuple and all(_text(profile) for profile in profiles)
    )


def _process_proved(observation):
    pid = observation.get("main_pid")
    birth = observation.get("pid_start")
    invocation = observation.get("invocation_id")
    cgroup = observation.get("cgroup")
    return (
        type(pid) is int and pid > 0
        and (invocation is None or _text(invocation))
        and (birth is None or (_seconds(birth) and birth <= observation["sampled_at"]))
        and (cgroup is None or _text(cgroup))
        and (invocation is not None or birth is not None)
    )


def _active(expected, before, manager, health, now):
    if not _process_proved(before):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    if not _within(health, before["sampled_at"], manager["sampled_at"]):
        return LifecycleObservation("ACTIVE_NOT_READY")
    if not _same_fields(manager, health, (*_SCOPE, *_PROCESS)):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    if not _same_fields(expected, health, _PRODUCT):
        return LifecycleObservation("HOLD")
    heartbeat = health.get("heartbeat_at")
    if not (
        manager["sub_state"] == "running"
        and health.get("ready") is True
        and _seconds(heartbeat)
        and heartbeat <= health["sampled_at"] and now - heartbeat <= _HEARTBEAT_MAX_AGE
        and _same_fields(expected, health, ("profiles",))
    ):
        return LifecycleObservation("ACTIVE_NOT_READY")
    adapters = health.get("adapters")
    expected_adapters = expected.get("adapters")
    if not isinstance(adapters, dict) or not isinstance(expected_adapters, dict):
        return LifecycleObservation("ACTIVE_NOT_READY")
    for name, owner in expected_adapters.items():
        observed = adapters.get(name)
        if not (isinstance(observed, dict) and observed.get("connected") is True
                and _text(owner) and observed.get("writer") == owner):
            return LifecycleObservation("ACTIVE_NOT_READY")
    busy = health.get("busy")
    if busy is None or type(busy) is not bool:
        return LifecycleObservation("READY")
    activity = "BUSY" if busy else "IDLE"
    return LifecycleObservation("READY", activity)


def _stopped(expected, manager, stopped, fence, earliest, latest):
    if (manager["sub_state"] not in ("dead", "failed")
            or type(manager["main_pid"]) is not int or manager["main_pid"] != 0):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    source = expected.get("source_instance")
    if not _within(source, 0, earliest) or not _process_proved(source):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    if not _within(stopped, earliest, latest):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    observed_source = stopped.get("source_instance")
    if not (isinstance(observed_source, dict)
            and _same_fields(expected, source, (*_SCOPE, *_PRODUCT))
            and _same_fields(source, observed_source, (*_SCOPE, *_PROCESS, *_PRODUCT))
            and stopped.get("source_exited") is True
            and stopped.get("cgroup_empty") is True):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    if not (
        stopped.get("forced") is False
        and manager["active_state"] == "inactive" and manager["sub_state"] == "dead"
        and stopped.get("shutdown_complete") is True
        and stopped.get("hooks_ok") is True
        and manager["result"] == "success"
        and manager["exec_main_code"] == "exited"
        and type(manager["exec_main_status"]) is int and manager["exec_main_status"] == 0
    ):
        return LifecycleObservation("STOPPED_UNQUALIFIED")
    if fence is None:
        return LifecycleObservation("STOPPED_CLEAN")
    attempt = expected.get("attempt")
    if not (_within(fence, earliest, latest)
            and _text(expected.get("cut_id")) and _text(expected.get("operation_id"))
            and type(attempt) is int and attempt > 0
            and _same_fields(expected, fence, (*_SCOPE, "home", "cut_id", "operation_id", "attempt"))
            and fence.get("continuity") is True):
        return LifecycleObservation("HOLD")
    if fence.get("permit_present") is True:
        return LifecycleObservation("STOPPED_CLEAN")
    if not (fence.get("permit_present") is False and fence.get("policy_verified") is True
            and fence.get("writers_excluded") is True and fence.get("cut_verified") is True):
        return LifecycleObservation("STOPPED_UNQUALIFIED")
    return LifecycleObservation("STOPPED_FENCED")


def observe_lifecycle(expected, before, after, *, now, max_sample_age,
                      health=None, stopped=None, fence=None):
    """Classify a bounded observation of one unit, independently of any request.

    Two manager readbacks bracket product/shutdown/custody observations. Optional
    process identifiers are explicit None when unavailable. The caller supplies
    the pinned expected scope, product identity, required adapter writer IDs,
    and (for stop) the original source instance captured before shutdown.
    """
    if not (isinstance(expected, dict) and all(_text(expected.get(k)) for k in _SCOPE)
            and _product_pinned(expected)
            and _seconds(now) and _seconds(max_sample_age) and max_sample_age > 0):
        return LifecycleObservation("HOLD")
    if not (_within(before, now - max_sample_age, now)
            and _within(after, before["sampled_at"], now)
            and _same_fields(before, after, _MANAGER)):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    if not _same_fields(expected, after, _SCOPE):
        return LifecycleObservation("HOLD")
    if (after["load_state"] != "loaded" or after["jobs_pending"] is not False
            or type(after["control_pid"]) is not int or after["control_pid"] != 0):
        return LifecycleObservation("TRANSITION_UNKNOWN")
    earliest, latest = before["sampled_at"], after["sampled_at"]
    if after["active_state"] == "active":
        return _active(expected, before, after, health, now)
    if after["active_state"] in ("inactive", "failed"):
        return _stopped(expected, after, stopped, fence, earliest, latest)
    return LifecycleObservation("TRANSITION_UNKNOWN")


def normalize_request(response, *, expected_effect_verified=False, no_effect_proved=False):
    """Classify a request using only request-specific evidence.

    A later READY observation is neither an input nor proof of this request.
    """
    if (response == "success" and expected_effect_verified is True
            and no_effect_proved is False):
        return "CONFIRMED"
    if (response == "refused" and no_effect_proved is True
            and expected_effect_verified is False):
        return "REFUSED_NO_EFFECT"
    return "RESPONSE_UNKNOWN"


def permit_unlink_outcome(*, durable_j0, continuity, unlink_readback, permit_present):
    """Interpret the caller's exact J0 unlink readback without inferring STOP."""
    if (durable_j0 is True and continuity is True and unlink_readback is True
            and permit_present is False):
        return "J0_PERMIT_REMOVED"
    return "HOLD"


_PERMIT_ROOT_MODE = 0o700
_PERMIT_FILE_MODE = 0o600
_PERMIT_MAX_BYTES = 4096


def _check_permit_name(name):
    if (not isinstance(name, str) or name in ('', '.', '..')
            or '/' in name or '\0' in name):
        raise ValueError('start permit must be a direct child of its root')


def _check_permit_contents(contents):
    if type(contents) is not bytes or not 0 < len(contents) <= _PERMIT_MAX_BYTES:
        raise ValueError('start permit contents must be 1–4096 bytes')


@contextmanager
def _permit_directory(root):
    path = os.fspath(root)
    if (not isinstance(path, str) or not path.startswith('/')
            or path == '/' or path.startswith('//') or '\0' in path
            or os.path.normpath(path) != path):
        raise ValueError('start permit root must be an absolute canonical path')

    uid = os.geteuid()
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open('/', flags)
    try:
        for component in path[1:].split('/'):
            parent = os.fstat(fd)
            if (parent.st_uid not in (0, uid)
                    or (parent.st_mode & 0o022 and not parent.st_mode & stat.S_ISVTX)):
                raise PermissionError('start permit ancestor lacks protected custody')
            # A trusted sticky ancestor preserves root- or caller-owned entries.
            child_fd = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = child_fd
        info = os.fstat(fd)
        if info.st_uid != uid or stat.S_IMODE(info.st_mode) != _PERMIT_ROOT_MODE:
            raise PermissionError('start permit root must be owned and mode 0700')
        yield fd
    finally:
        os.close(fd)


def _check_named_permit_root(root, directory):
    with _permit_directory(root) as named:
        if not os.path.samestat(os.fstat(directory), os.fstat(named)):
            raise PermissionError('start permit root changed')


def _permit_file_stamp(info):
    return (info.st_dev, info.st_ino, info.st_uid, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read_permit_entry(directory, name):
    try:
        named = os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return None
    if (not stat.S_ISREG(named.st_mode) or named.st_uid != os.geteuid()
            or stat.S_IMODE(named.st_mode) != _PERMIT_FILE_MODE or named.st_nlink != 1
            or not 0 < named.st_size <= _PERMIT_MAX_BYTES):
        raise PermissionError('start permit has invalid file custody or size')

    stamp = _permit_file_stamp(named)
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(fd, 'rb') as file:
        if _permit_file_stamp(os.fstat(fd)) != stamp:
            raise PermissionError('start permit changed before reading')
        contents = file.read(_PERMIT_MAX_BYTES + 1)
        after = os.fstat(fd)
        named_after = os.stat(name, dir_fd=directory, follow_symlinks=False)
        if (len(contents) != named.st_size or _permit_file_stamp(after) != stamp
                or _permit_file_stamp(named_after) != stamp):
            raise PermissionError('start permit changed while reading')
    return contents, after


def _rename_permit_noreplace(directory, source, target):
    # Linux RENAME_NOREPLACE publishes a single-link inode in one operation.
    rename = getattr(ctypes.CDLL(None, use_errno=True), 'renameat2', None)
    if rename is None:
        raise OSError(errno.ENOSYS, 'atomic start permit publication unavailable')
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                       ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(directory, os.fsencode(source), directory, os.fsencode(target), 1) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), target)


def read_start_permit(root, *, name='start-permit') -> bytes | None:
    """Read exact bytes or confirm absence in an explicitly owned root."""
    _check_permit_name(name)
    with _permit_directory(root) as directory:
        entry = _read_permit_entry(directory, name)
        _check_named_permit_root(root, directory)
        return None if entry is None else entry[0]


def publish_start_permit(root, contents, *, name='start-permit') -> None:
    """Publish under caller-held exclusion and confirm durable named custody."""
    _check_permit_name(name)
    _check_permit_contents(contents)
    with _permit_directory(root) as directory:
        staged_name = '.start-permit-' + secrets.token_hex(16)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        fd = os.open(staged_name, flags, _PERMIT_FILE_MODE, dir_fd=directory)
        published = False
        created = None
        try:
            with os.fdopen(fd, 'wb') as file:
                created = os.fstat(fd)
                os.fchmod(fd, _PERMIT_FILE_MODE)
                file.write(contents)
                file.flush()
                os.fsync(fd)
                staged = os.fstat(fd)
                named_stage = os.stat(staged_name, dir_fd=directory, follow_symlinks=False)
                if _permit_file_stamp(staged) != _permit_file_stamp(named_stage):
                    raise PermissionError('staged start permit changed')
                _check_named_permit_root(root, directory)
                _rename_permit_noreplace(directory, staged_name, name)
                published = True
                os.fsync(directory)
                entry = _read_permit_entry(directory, name)
                if (entry is None or entry[0] != contents
                        or not os.path.samestat(staged, entry[1])):
                    raise RuntimeError('published start permit readback mismatch')
                _check_named_permit_root(root, directory)
        finally:
            if not published and created is not None:
                try:
                    leftover = os.stat(staged_name, dir_fd=directory, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    if os.path.samestat(created, leftover):
                        os.unlink(staged_name, dir_fd=directory)


def remove_start_permit(root, expected, *, name='start-permit') -> None:
    """Remove the expected permit under caller-held exclusion and read back absence."""
    _check_permit_name(name)
    _check_permit_contents(expected)
    with _permit_directory(root) as directory:
        entry = _read_permit_entry(directory, name)
        if entry is None:
            raise FileNotFoundError(errno.ENOENT, 'expected start permit is absent', name)
        contents, info = entry
        if contents != expected:
            raise ValueError('start permit contents do not match expected bytes')
        _check_named_permit_root(root, directory)
        named = os.stat(name, dir_fd=directory, follow_symlinks=False)
        if _permit_file_stamp(named) != _permit_file_stamp(info):
            raise PermissionError('start permit changed before removal')
        os.unlink(name, dir_fd=directory)
        os.fsync(directory)
        if _read_permit_entry(directory, name) is not None:
            raise RuntimeError('removed start permit remains present')
        _check_named_permit_root(root, directory)
