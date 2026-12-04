import os
import socket
import stat
import subprocess
from pathlib import Path

import pytest

from scripts.friday_lifecycle import (
    normalize_request,
    observe_lifecycle,
    permit_unlink_outcome,
    publish_start_permit,
    read_start_permit,
    remove_start_permit,
)


def active_evidence():
    expected = {
        "unit": "friday-gateway.service", "boot_id": "boot", "manager_epoch": "manager",
        "home": "/synthetic/hermes", "owner_uid": 1000, "release_sha256": "a" * 64,
        "runtime_sha256": "b" * 64, "profiles": ("default",), "adapters": {"telegram": "writer"},
    }
    before = {
        **{key: expected[key] for key in ("unit", "boot_id", "manager_epoch")},
        "sampled_at": 98, "load_state": "loaded", "active_state": "active", "sub_state": "running",
        "main_pid": 42, "control_pid": 0, "invocation_id": "later-invocation", "pid_start": 90,
        "cgroup": "/gateway", "jobs_pending": False, "result": "success",
        "exec_main_code": None, "exec_main_status": None,
    }
    health = {
        **before, **expected, "sampled_at": 99, "heartbeat_at": 96, "ready": True, "busy": False,
        "adapters": {"telegram": {"connected": True, "writer": "writer"}},
    }
    return expected, before, {**before, "sampled_at": 100}, health


def stopped_evidence():
    expected, before, after, health = active_evidence()
    expected.update(source_instance={**health, "sampled_at": 97}, cut_id="cut",
                    operation_id="upgrade", attempt=1)
    stopped_manager = {
        "active_state": "inactive", "sub_state": "dead", "main_pid": 0, "invocation_id": None,
        "pid_start": None, "cgroup": None, "exec_main_code": "exited", "exec_main_status": 0,
    }
    stopped = {
        "sampled_at": 99, "source_instance": expected["source_instance"].copy(),
        "source_exited": True, "cgroup_empty": True, "shutdown_complete": True,
        "hooks_ok": True, "forced": False,
    }
    fence = {key: expected[key] for key in ("unit", "boot_id", "manager_epoch", "home",
                                           "cut_id", "operation_id", "attempt")}
    fence.update(sampled_at=99, permit_present=False, policy_verified=True,
                 writers_excluded=True, continuity=True, cut_verified=True)
    return expected, {**before, **stopped_manager}, {**after, **stopped_manager}, stopped, fence


def test_current_ready_after_automatic_restart_leaves_request_unknown():
    expected, before, after, health = active_evidence()
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             health=health).state == "READY"
    assert normalize_request("unknown", expected_effect_verified=True) == "RESPONSE_UNKNOWN"
    assert normalize_request("success", expected_effect_verified=True) == "CONFIRMED"
    assert normalize_request("refused", no_effect_proved=True) == "REFUSED_NO_EFFECT"
    assert normalize_request("success") == normalize_request("refused") == "RESPONSE_UNKNOWN"
    assert normalize_request("success", expected_effect_verified=True,
                             no_effect_proved=True) == "RESPONSE_UNKNOWN"


@pytest.mark.parametrize(('field', 'value'), [
    ('main_pid', 43), ('invocation_id', 'replacement'), ('pid_start', 91),
    ('cgroup', '/other'), ('boot_id', 'rebooted'), ('jobs_pending', True), ('sampled_at', 101),
])
def test_changing_manager_instance_or_window_needs_fresh_readback(field, value):
    expected, before, after, health = active_evidence()
    after[field] = value
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             health=health).state == "TRANSITION_UNKNOWN"


@pytest.mark.parametrize(('change', 'state'), [
    ({'home': '/wrong'}, 'HOLD'), ({'release_sha256': 'c' * 64}, 'HOLD'),
    ({'runtime_sha256': 'c' * 64}, 'HOLD'), ({'owner_uid': 1001}, 'HOLD'),
    ({'main_pid': 51}, 'TRANSITION_UNKNOWN'), ({'invocation_id': 'older'}, 'TRANSITION_UNKNOWN'),
    ({'heartbeat_at': 39}, 'ACTIVE_NOT_READY'), ({'heartbeat_at': 100}, 'ACTIVE_NOT_READY'),
    ({'heartbeat_at': float('nan')}, 'ACTIVE_NOT_READY'), ({'sampled_at': 97}, 'ACTIVE_NOT_READY'),
    ({'ready': False}, 'ACTIVE_NOT_READY'), ({'profiles': ('other',)}, 'ACTIVE_NOT_READY'),
    ({'adapters': {'telegram': {'connected': True, 'writer': 'old'}}}, 'ACTIVE_NOT_READY'),
    ({'adapters': {'telegram': {'connected': False, 'writer': 'writer'}}}, 'ACTIVE_NOT_READY'),
])
def test_active_requires_current_product_identity_heartbeat_and_adapters(change, state):
    expected, before, after, health = active_evidence()
    health.update(change)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             health=health).state == state


@pytest.mark.parametrize(('busy', 'activity'), [(False, 'IDLE'), (True, 'BUSY'), (None, 'UNKNOWN')])
def test_idle_is_separate_from_ready(busy, activity):
    expected, before, after, health = active_evidence()
    health.update(busy=busy, heartbeat_at=40)  # inclusive 60-second bound
    observation = observe_lifecycle(expected, before, after, now=100, max_sample_age=5, health=health)
    assert (observation.state, observation.activity) == ('READY', activity)


def test_active_requires_pid_birth_or_invocation_and_a_pinned_expected_release():
    expected, before, after, health = active_evidence()
    for evidence in (before, after, health):
        evidence.update(invocation_id=None, pid_start=None)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             health=health).state == 'TRANSITION_UNKNOWN'
    expected.update(release_sha256=None)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             health=health).state == 'HOLD'


def test_clean_stop_requires_continuous_writer_exclusion_for_fenced_stop():
    expected, before, after, stopped, fence = stopped_evidence()
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped).state == 'STOPPED_CLEAN'
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence=fence).state == 'STOPPED_FENCED'
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence={**fence, 'permit_present': True}).state == 'STOPPED_CLEAN'


@pytest.mark.parametrize('change', [
    {'forced': True}, {'hooks_ok': False}, {'shutdown_complete': False}, {'forced': None},
])
def test_forced_or_incompletely_proved_stop_is_unqualified(change):
    expected, before, after, stopped, fence = stopped_evidence()
    stopped.update(change)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence=fence).state == 'STOPPED_UNQUALIFIED'


@pytest.mark.parametrize(('result', 'code', 'status'), [
    ('signal', 'killed', 9),
    ('exit-code', 'exited', 1),
])
def test_manager_failed_exit_is_unqualified_even_after_processes_are_gone(result, code, status):
    expected, before, after, stopped, fence = stopped_evidence()
    for evidence in (before, after):
        evidence.update(active_state='failed', sub_state='failed', result=result,
                        exec_main_code=code, exec_main_status=status)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence=fence).state == 'STOPPED_UNQUALIFIED'


@pytest.mark.parametrize(('change', 'state'), [
    ({'continuity': False}, 'HOLD'), ({'cut_id': 'other-cut'}, 'HOLD'),
    ({'writers_excluded': False}, 'STOPPED_UNQUALIFIED'),
    ({'policy_verified': False}, 'STOPPED_UNQUALIFIED'),
])
def test_fence_requires_exact_scope_and_positive_evidence(change, state):
    expected, before, after, stopped, fence = stopped_evidence()
    fence.update(change)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence=fence).state == state


@pytest.mark.parametrize('change', [
    {'cgroup_empty': False}, {'source_exited': False}, {'source_instance': {'main_pid': 55}},
])
def test_dead_state_alone_does_not_prove_original_process_and_cgroup_are_gone(change):
    expected, before, after, stopped, fence = stopped_evidence()
    stopped.update(change)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence=fence).state == 'TRANSITION_UNKNOWN'


@pytest.mark.parametrize(('field', 'value'), [
    ('main_pid', 43), ('pid_start', 91), ('invocation_id', 'other-invocation'), ('cgroup', '/other'),
])
def test_stop_readback_must_match_each_original_process_identity_field(field, value):
    expected, before, after, stopped, fence = stopped_evidence()
    stopped['source_instance'][field] = value
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence=fence).state == 'TRANSITION_UNKNOWN'


@pytest.mark.parametrize('sampled_at', [97, 101])
def test_stop_readback_outside_the_manager_bracket_is_unknown(sampled_at):
    expected, before, after, stopped, fence = stopped_evidence()
    stopped['sampled_at'] = sampled_at
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             stopped=stopped, fence=fence).state == 'TRANSITION_UNKNOWN'


def test_durable_j0_unlink_is_ordinary_progress_and_does_not_stop_activation():
    progress = {'durable_j0': True, 'continuity': True, 'unlink_readback': True, 'permit_present': False}
    assert permit_unlink_outcome(**progress) == 'J0_PERMIT_REMOVED'
    for changed in ('durable_j0', 'continuity', 'unlink_readback'):
        assert permit_unlink_outcome(**{**progress, changed: False}) == 'HOLD'
    assert permit_unlink_outcome(**{**progress, 'permit_present': True}) == 'HOLD'
    expected, before, after, health = active_evidence()
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             health=health, fence={'permit_present': False}).state == 'READY'
    before.update(active_state='activating', jobs_pending=True)
    after.update(active_state='activating', jobs_pending=True)
    assert observe_lifecycle(expected, before, after, now=100, max_sample_age=5,
                             fence={'permit_present': False}).state == 'TRANSITION_UNKNOWN'


def test_offline_lifecycle_does_not_send_or_retry_requests(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('offline lifecycle tried to contact a manager or launch a process')

    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(os, 'system', forbidden)
    monkeypatch.setattr(socket, 'socket', forbidden)
    root = permit_root(tmp_path)
    publish_start_permit(root, b'permit')
    expected, before, after, health = active_evidence()
    for readback, state in ((before, 'ACTIVE_NOT_READY'), (after, 'READY')):
        assert normalize_request('unknown') == 'RESPONSE_UNKNOWN'
        assert observe_lifecycle(expected, before, readback, now=100, max_sample_age=5,
                                 health=health).state == state
    remove_start_permit(root, b'permit')
    assert read_start_permit(root) is None


def permit_root(tmp_path):
    root = tmp_path / 'state'
    root.mkdir(mode=0o700)
    return root


def test_permit_publication_is_exclusive_exact_and_removal_requires_the_expected_bytes(tmp_path):
    root = permit_root(tmp_path)
    assert read_start_permit(root) is None
    publish_start_permit(root, b'operation / release\n')
    assert read_start_permit(root) == b'operation / release\n'
    assert (root / 'start-permit').stat().st_mode & 0o777 == 0o600
    with pytest.raises(OSError):
        publish_start_permit(root, b'replacement')
    with pytest.raises((OSError, ValueError)):
        remove_start_permit(root, b'wrong')
    assert read_start_permit(root) == b'operation / release\n'
    remove_start_permit(root, b'operation / release\n')
    assert read_start_permit(root) is None
    assert list(root.iterdir()) == []
    with pytest.raises(OSError):
        remove_start_permit(root, b'operation / release\n')


def test_explicit_product_permit_does_not_create_the_default_name(tmp_path):
    root = permit_root(tmp_path)
    permit = b'operation / release\n'
    assert read_start_permit(root, name='start.permit') is None

    publish_start_permit(root, permit, name='start.permit')
    assert {path.name for path in root.iterdir()} == {'start.permit'}
    assert read_start_permit(root, name='start.permit') == permit
    assert read_start_permit(root) is None
    with pytest.raises(FileExistsError):
        publish_start_permit(root, b'replacement', name='start.permit')

    remove_start_permit(root, permit, name='start.permit')
    assert read_start_permit(root, name='start.permit') is None
    assert list(root.iterdir()) == []


def test_permit_rejects_symlink_parent_symlink_member_and_hardlink(tmp_path):
    root = permit_root(tmp_path)
    link = tmp_path / 'root-link'
    link.symlink_to(root, target_is_directory=True)
    with pytest.raises(OSError):
        publish_start_permit(link, b'should not publish')
    outside = tmp_path / 'unrelated'
    outside.write_bytes(b'preserve')
    outside.chmod(0o600)
    permit = root / 'start-permit'
    permit.symlink_to(outside)
    with pytest.raises(OSError):
        read_start_permit(root)
    with pytest.raises(OSError):
        remove_start_permit(root, b'preserve')
    permit.unlink()
    os.link(outside, permit)
    with pytest.raises(OSError):
        read_start_permit(root)
    assert outside.read_bytes() == b'preserve'


def test_permit_rejects_noncanonical_paths_and_writable_custody(tmp_path):
    root = permit_root(tmp_path)
    with pytest.raises((OSError, ValueError)):
        publish_start_permit(root, b'permit', name='../unrelated')
    with pytest.raises((OSError, ValueError)):
        read_start_permit(root / '..' / 'state')
    root.chmod(0o770)
    with pytest.raises(OSError):
        publish_start_permit(root, b'permit')
    assert list(root.iterdir()) == []


def test_permit_directory_fsync_failure_requires_reconciliation(tmp_path, monkeypatch):
    root = permit_root(tmp_path)
    fsync = os.fsync

    def fail_directory_fsync(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError('synthetic directory sync failure')
        fsync(fd)

    monkeypatch.setattr(os, 'fsync', fail_directory_fsync)
    with pytest.raises(OSError, match='synthetic directory sync failure'):
        publish_start_permit(root, b'permit')
    assert read_start_permit(root) == b'permit'
    with pytest.raises(FileExistsError):
        publish_start_permit(root, b'permit')
    with pytest.raises(OSError, match='synthetic directory sync failure'):
        remove_start_permit(root, b'permit')
    assert read_start_permit(root) is None
    assert permit_unlink_outcome(durable_j0=True, continuity=True, unlink_readback=False,
                                 permit_present=False) == 'HOLD'


@pytest.mark.parametrize('permit_name', ['start-permit', 'start.permit'])
def test_unit_template_renders_stock_service_without_administrative_effects(tmp_path, permit_name):
    path = (Path(__file__).resolve().parents[1]
            / 'deploy/systemd/user/friday-gateway.service.template')
    home = tmp_path / 'home'
    permit = tmp_path / 'state' / permit_name
    rendered = path.read_text().replace('@HERMES_HOME@', str(home)).replace('@START_PERMIT@', str(permit))
    lines = rendered.splitlines()
    assert all(value in lines for value in (
        f'AssertPathExists={permit}', 'Type=notify', 'NotifyAccess=main', 'Restart=always',
        'KillMode=control-group', 'KillSignal=SIGTERM', 'SendSIGKILL=yes', 'FinalKillSignal=SIGKILL',
    ))
    assert all(any(line.startswith(prefix) for line in lines) for prefix in (
        'TimeoutStartSec=', 'TimeoutStopSec=', 'WatchdogSec=', 'RestartSec=',
        'StartLimitIntervalSec=', 'StartLimitBurst=', 'ExecStart=',
    ))
    assert '@HERMES_HOME@' not in rendered and '@START_PERMIT@' not in rendered
    assert 'systemctl' not in rendered and 'enable --now' not in rendered
    assert not any(line.startswith(('ExecStop=', 'ExecStopPost=', 'ExecStartPre=', 'ExecStartPost='))
                   for line in lines)
