import copy
import errno
import hashlib
import json
import os
from pathlib import Path
import uuid

import pytest

from scripts import friday_recovery as recovery
from scripts import friday_recovery_format as g1


INTERFACE_SHA = '77' * 32


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ids(number):
    return {'recovery_point_id': f'rp-00000000-0000-4000-8000-{number:012d}',
            'backup_operation_id': f'backup-00000000-0000-4000-8000-{number + 100:012d}',
            'source_cut_id': f'cut-{number}'}


def make_root(base, name, kind, number):
    root = base / name
    root.mkdir(mode=0o700, parents=True)
    if kind == 'CODE':
        directories = ('hermes-agent', 'plugins', 'plugins/friday_rework')
        files = {'hermes-agent/main.py': f'synthetic-code-{number}'.encode(),
                 'plugins/friday_rework/plugin.yaml': b'synthetic: true',
                 'hermes-agent.source.json': b'{"synthetic-source":true}'}
    elif kind == 'UPDATE_HISTORY':
        directories = ('journal',)
        files = {'current.json': g1.strict_json_bytes({'old_current': number}),
                 'cas.json': g1.strict_json_bytes({'old_cas': number}),
                 'journal/000.json': g1.strict_json_bytes({'old_intent': number}),
                 'commit-seal.json': g1.strict_json_bytes({'old_seal': number}),
                 'update.lock': b'', 'writer.lock': b''}
    else:
        directories = ('cache', 'cache/empty', 'workspaces', 'sessions')
        files = {'state.db': f'{name}-main-{number}'.encode(), 'state.db-wal': b'',
                 'state.db-shm': f'{name}-shm-{number}'.encode(),
                 'workspaces/document.txt': f'{name}-document-{number}'.encode(),
                 'sessions/obligations.json': g1.strict_json_bytes({
                     'synthetic_unknown': 'STOP_RESPONSE_UNKNOWN' if number else None,
                     'delivered': number, 'turn_owned_unknown': number}),
                 'gateway_state.json': g1.strict_json_bytes({'stopped': True, 'cut': number})}
    for relative in directories:
        (root / relative).mkdir(mode=0o700)
    for relative, data in files.items():
        (root / relative).write_bytes(data)
        (root / relative).chmod(0o600)
    return {'role_id': name, 'role_kind': kind, 'source_path': str(root), 'target_role': name}


def point(bundle):
    final = g1.strict_json_loads((bundle['path'] / 'manifest.json').read_bytes())
    return {'recovery_point_id': bundle['payload']['recovery_point_id'],
            'payload_manifest_sha256': final['payload_manifest_sha256'],
            'manifest_sha256': bundle['verification']['manifest_sha256']}


def full_pins(bundle):
    raw_seal = (bundle['path'] / 'seal.json').read_bytes()
    final = g1.strict_json_loads((bundle['path'] / 'manifest.json').read_bytes())
    return {**point(bundle), 'archive_sha256': bundle['verification']['archive_sha256'],
            'observed_format_sha256': final['observed_format_sha256'],
            'seal_sha256': sha(raw_seal)}


def make_bundle(tmp_path, number=0, parent=None, wire_kind='TYPED_INSTALL'):
    base = tmp_path / f'sources-{number}'
    roots = [make_root(base, 'global', 'GLOBAL', number),
             make_root(base, 'profile', 'PROFILE', number),
             make_root(base, 'shared', 'SHARED', number),
             make_root(base, 'code', 'CODE', number),
             make_root(base, 'history', 'UPDATE_HISTORY', number)]
    absences = [{'role_id': 'global', 'path': 'state.db-journal',
                 'absence_class': 'SQLITE_SIDECAR'},
                {'role_id': 'global', 'path': 'transient.sock',
                 'absence_class': 'TRANSIENT_RUNTIME'}]
    payload = g1.inventory_roots(roots, **ids(number), point_kind='P0' if parent is None else 'P1',
                                 parent_p0=None if parent is None else point(parent),
                                 required_absences=absences,
                                 source_observations={'historical_receipt_sha256': '88' * 32})
    observation_id = f'observation-{number}'
    runtime = g1.strict_json_bytes({'synthetic_test_double': True,
                                    'source_observation_id': observation_id,
                                    'cut_id': payload['source_cut_id'], 'install_id': 'synthetic-install'})
    observed = g1.strict_json_bytes({
        'recovery_point_id': payload['recovery_point_id'],
        'backup_operation_id': payload['backup_operation_id'],
        'payload_manifest_sha256': sha(g1.strict_json_bytes(payload)),
        'source_observation_id': observation_id, 'cut_id': payload['source_cut_id'],
        'source_binding': {'kind': wire_kind,
                           'runtime_install_receipt_sha256': sha(runtime),
                           'legacy_source_binding_sha256': 'NOT_APPLICABLE'},
        'synthetic_metadata_test_double': True})
    release = {'release_id': ('11' if number == 0 else '22') * 32,
               'manifest_sha256': ('33' if number == 0 else '44') * 32}
    final_facts = {'semantic_contract_sha256': '55' * 32,
                   'source_cut': {'cut_id': payload['source_cut_id'],
                                  'cut_sha256': sha(f'cut-{number}'.encode()),
                                  'point_kind': payload['point_kind'], 'stopped_at': 'synthetic-time',
                                  'source_live_observation_sha256': '66' * 32,
                                  'writer_exclusion_sha256': '99' * 32},
                   'release_selection': {'current': release, 'previous': None,
                                         'journal_referenced': []},
                   'logical_data': {'cohort_descriptor_sha256': 'aa' * 32,
                                    'generation_declaration_sha256': 'bb' * 32},
                   'protected_roles': [],
                   'historical_live': {'current_sha256': 'cc' * 32,
                                       'journal_tree_sha256': 'dd' * 32,
                                       'CAS_sha256': None if number == 0 else 'ee' * 32,
                                       'absence_reason': 'synthetic-historical-evidence'}}
    path = tmp_path / f'bundle-{number}'
    path.mkdir(mode=0o700)
    verification = g1.write_bundle(path, payload, observed, runtime, **final_facts)
    return {'path': path, 'payload': payload, 'observed': observed, 'runtime': runtime,
            'verification': verification, 'parent': parent}


def accounted(count, value):
    return {'status': 'ACCOUNTED', 'count': count, 'sha256': sha(value.encode())}


def reconciliation(status, selected, later, relation, unknown=()):
    return {'schema': 'friday.product-effect-reconciliation.v1', 'status': status,
            'selected_point': selected, 'later_point': later,
            'review_or_admission_sha256': '12' * 32,
            'obligations': accounted(len(unknown), 'obligations'),
            'attempts_ACK_receipts': accounted(len(unknown), 'attempts-ack'),
            'UNKNOWN_classes': {'status': 'PRESERVED', 'classes': list(unknown),
                                'sha256': sha('unknown-classes'.encode())},
            'pending_resume': {'status': 'NO_DISPATCH', 'sha256': '13' * 32},
            'no_replay': {'new_delivery_attempts': 0, 'new_ACKs': 0,
                          'new_resume_dispatches': 0, 'new_obligations': 0},
            'source_later_relationship': relation, 'protected_dependencies': [],
            'reason': 'synthetic-explicit-complete-reconciliation'}


def make_admissions(tmp_path, bundle, mode='NO_LATER', p1=None):
    target = tmp_path / f'target-{uuid.uuid4().hex}'
    target.mkdir(mode=0o700)
    info = target.stat()
    selected = point(bundle)
    restore_id = f'restore-{uuid.uuid4()}'
    target_admission = {'schema': recovery.TARGET_ADMISSION_SCHEMA,
                        'target_admission_id': f'target-{uuid.uuid4().hex}', 'restore_id': restore_id,
                        'path': str(target),
                        'root_identity': [info.st_dev, info.st_ino, info.st_uid, info.st_gid],
                        'uid': info.st_uid, 'gid': info.st_gid, 'mode': 0o700,
                        'non_exposed': True, 'start_permit_absent': True, 'writers_absent': True,
                        'selected_point': selected,
                        'target_layout_sha256': bundle['payload']['layout_sha256'],
                        'genesis_interface_sha256': INTERFACE_SHA,
                        'requested_at': 'synthetic-restore-time', 'expected_export': None}
    if mode == 'NO_LATER':
        disposition = 'PROVEN_NO_LATER_EFFECTS'
        later = selected
        relation = {'same_installation_lineage': True, 'cut_order': 'NO_LATER_CUT',
                    'source_point': selected, 'later_point': later,
                    'parent_p0_relation': 'NO_LATER_EFFECTS'}
        proof = {'schema': 'friday.product-no-later-effects-proof.v1', 'status': disposition,
                 'selected_point': selected, 'cut_id': bundle['payload']['source_cut_id'],
                 'no_later_effects': True, 'evidence_sha256': '14' * 32}
        status = 'NO_LATER_EFFECTS_VERIFIED'
        sealed_p1 = None
        unknown = ()
    else:
        disposition = 'SEALED_P1_PRESENT'
        if mode == 'UNKNOWN':
            disposition = 'UNKNOWN_HOLD'
        later = point(p1)
        selected_is_p0 = bundle['payload']['point_kind'] == 'P0'
        relation = {'same_installation_lineage': True,
                    'cut_order': 'P0_BEFORE_P1' if selected_is_p0 else 'SAME_AS_SELECTED_P1',
                    'source_point': selected, 'later_point': later,
                    'parent_p0_relation': 'PARENT_OF_LATER' if selected_is_p0
                                          else 'SAME_AS_SELECTED_LATER'}
        proof = {'schema': 'friday.product-sealed-p1-proof.v1',
                 'status': 'SEALED_P1_PRESENT', 'selected_point': selected, 'later_point': later,
                 'p1_seal_sha256': full_pins(p1)['seal_sha256'], 'evidence_sha256': '15' * 32}
        status = 'RECONCILED_FOR_SELECTED_POINT'
        sealed_p1 = {'bundle_path': str(p1['path']), **full_pins(p1),
                     'full_verification_receipt_sha256': sha(g1.strict_json_bytes(p1['verification']))}
        unknown = ('STOP_RESPONSE_UNKNOWN',)
    record = reconciliation(status, selected, later, relation, unknown)
    effect = {'schema': recovery.EFFECT_ADMISSION_SCHEMA,
              'effect_admission_id': f'effect-{uuid.uuid4().hex}', 'restore_id': restore_id,
              'target_admission_sha256': sha(g1.strict_json_bytes(target_admission)),
              'selected_point': selected, 'disposition': disposition,
              'disposition_proof': {'proof_sha256': sha(g1.strict_json_bytes(proof)), 'proof': proof},
              'source_later_relationship': relation, 'sealed_p1': sealed_p1,
              'effect_reconciliation': {'record_sha256': sha(g1.strict_json_bytes(record)),
                                        'record': record}}
    return {'target': target, 'target_admission': target_admission, 'effect': effect, 'p1': p1}


class SyntheticGenesis:
    def __init__(self, admissions, bundle, mutation=None, fault=None):
        self.interface_sha256 = INTERFACE_SHA
        self.paths = {'current': 'live/J/current.json', 'binding': 'live/J/binding.json',
                      'update_lock': 'live/J/update.lock', 'writer_lock': 'live/J/writer.lock',
                      'journal': 'live/J/genesis/journal.json', 'seal': 'live/J/genesis/seal.json'}
        self.mutation = mutation
        self.fault = fault
        self.install_id = f'install-{uuid.uuid4()}'
        self.operation_id = f'genesis-{uuid.uuid4()}'
        self.target = admissions['target']
        self.target_admission = admissions['target_admission']
        self.release = g1.strict_json_loads((bundle['path'] / 'manifest.json').read_bytes())[
            'release_selection']['current']
        self.current = {'schema': recovery.CURRENT_SCHEMA,
                        'origin_restore_id': self.target_admission['restore_id'], 'previous': None,
                        'release': self.release, 'new_install_id': self.install_id,
                        'genesis_operation_id': self.operation_id}
        if mutation == 'previous':
            self.current['previous'] = {'release_id': '00' * 32, 'manifest_sha256': '00' * 32}
        elif mutation == 'wrong_origin':
            self.current['origin_restore_id'] = f'restore-{uuid.uuid4()}'
        self.current_bytes = g1.strict_json_bytes(self.current)
        self.binding = {'schema': recovery.BINDING_SCHEMA,
                        'restore_id': self.target_admission['restore_id'],
                        'target_root_identity': self.target_admission['root_identity'],
                        'target_layout_sha256': self.target_admission['target_layout_sha256'],
                        'current_sha256': sha(self.current_bytes)}
        self.binding_bytes = g1.strict_json_bytes(self.binding)
        self.journal = {'schema': recovery.JOURNAL_SCHEMA, 'operation': self.operation_id,
                        'restore_id': self.target_admission['restore_id'],
                        'current_sha256': sha(self.current_bytes)}
        self.journal_bytes = g1.strict_json_bytes(self.journal)
        self.seal = {'schema': recovery.SEAL_SCHEMA, 'operation': self.operation_id,
                     'journal_sha256': sha(self.journal_bytes)}
        if mutation == 'wrong_seal':
            self.seal['journal_sha256'] = '00' * 32
        self.seal_bytes = g1.strict_json_bytes(self.seal)

    def write(self, name, data):
        g1._write_file(self.target / self.paths[name], data)

    def materialize(self, _context):
        if self.mutation != 'missing_current' and self.fault != 'before_current':
            self.write('current', b'null' if self.mutation == 'null_current' else self.current_bytes)
        if self.fault == 'after_current':
            raise RuntimeError('after-current')
        self.write('binding', self.binding_bytes)
        self.write('update_lock', b'')
        if self.mutation != 'missing_writer':
            self.write('writer_lock', b'')
        if self.fault == 'after_locks':
            raise RuntimeError('after-locks')
        self.write('journal', self.journal_bytes)
        self.write('seal', self.seal_bytes)
        if self.mutation == 'extra_file':
            self.write('journal', self.journal_bytes) if False else g1._write_file(
                self.target / 'live/J/extra', b'extra')
        if self.fault == 'after_seal':
            raise RuntimeError('after-seal')

    def observe(self, _context, expected_cas):
        cas = copy.deepcopy(expected_cas)
        install_id, operation_id = self.install_id, self.operation_id
        if self.mutation == 'null_install':
            install_id = None
        elif self.mutation == 'null_operation':
            operation_id = None
        elif self.mutation == 'null_cas':
            cas = None
        elif self.mutation and self.mutation.startswith('wrong_cas_'):
            field = self.mutation.removeprefix('wrong_cas_')
            if field == 'lock':
                cas['active_lock_identities']['update'] = [0, 0, 0, 0]
            elif field == 'root':
                cas['target_root_identity'] = [0, 0, 0, 0]
            elif field == 'inventory':
                cas['restored_payload_inventory_sha256'] = '00' * 32
            else:
                cas['current_sha256'] = '00' * 32
        return {'status': 'GENESIS_COMMITTED', 'new_install_id': install_id,
                'genesis_operation_id': operation_id, 'cas': cas}


def restore(bundle, admissions, factory=None, export=None):
    if factory is None:
        factory = SyntheticGenesis(admissions, bundle)
    if export is not None:
        admissions['target_admission']['expected_export'] = {
            'path': str(export), 'role': 'PROVENANCE_EXPORT', 'byte_identical_required': True}
        admissions['effect']['target_admission_sha256'] = sha(
            g1.strict_json_bytes(admissions['target_admission']))
    return recovery.restore_bundle(bundle=bundle['path'], target=admissions['target'],
                                   target_admission=admissions['target_admission'],
                                   effect_admission=admissions['effect'], genesis_factory=factory,
                                   export_path=export)


def readback(bundle, admissions, factory, external=None):
    return recovery.readback_bundle(bundle=bundle['path'], target=admissions['target'],
                                    target_admission=admissions['target_admission'],
                                    effect_admission=admissions['effect'], genesis_factory=factory,
                                    external_record=external)


def assert_pre_effect_empty(admissions):
    assert admissions['target'].is_dir()
    assert list(admissions['target'].iterdir()) == []


def test_happy_full_p0_fresh_fs_restore_export_and_raw_readback(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    export = tmp_path / 'restore-provenance-export.json'
    result = restore(bundle, admissions, factory, export)
    target = admissions['target']
    internal = target / recovery.PROVENANCE_PATH
    record_bytes = internal.read_bytes()
    record = g1.strict_json_loads(record_bytes)
    assert result['restore_mode'] == 'STOPPED_FULL' and result['start_eligible'] is False
    assert export.read_bytes() == record_bytes
    assert record['schema'] == recovery.RESTORED_STATE_SCHEMA
    assert 'restore_record_sha256' not in record and 'closed_target_inventory_sha256' not in record
    history = target / '.friday-recovery/history' / bundle['payload']['recovery_point_id'] / 'history'
    assert (history / 'current.json').read_bytes() == (
        Path(bundle['payload']['roots'][4]['source_path']) / 'current.json').read_bytes()
    assert not (target / 'live/J/current.json').read_bytes() == (history / 'current.json').read_bytes()
    assert (target / 'live/J/update.lock').stat().st_ino != (history / 'update.lock').stat().st_ino
    source_inode = (Path(bundle['payload']['roots'][0]['source_path']) / 'state.db').stat().st_ino
    assert (target / 'roots/global/state.db').stat().st_ino != source_inode
    answer = readback(bundle, admissions, factory, export)
    assert answer['outcome'] == 'RAW_READBACK_PASS_STOPPED_NO_START_AUTHORITY'
    assert answer['semantic_readback'] == 'DEFERRED_G3'
    assert answer['closed_target_inventory_sha256'] == result['closed_target_inventory_sha256']
    assert answer['new_delivery_attempts'] == answer['new_ACKs'] == answer['new_resume_dispatches'] == 0


def test_valid_sealed_later_p1_makes_selected_p0_inspection_only(tmp_path):
    p0 = make_bundle(tmp_path, 0)
    p1 = make_bundle(tmp_path, 1, parent=p0)
    admissions = make_admissions(tmp_path, p0, 'INSPECTION', p1)
    factory = SyntheticGenesis(admissions, p0)
    before = (p0['path'] / 'seal.json').read_bytes(), (p1['path'] / 'seal.json').read_bytes()
    result = restore(p0, admissions, factory)
    assert result['restore_mode'] == 'INSPECTION_ONLY'
    assert before == ((p0['path'] / 'seal.json').read_bytes(), (p1['path'] / 'seal.json').read_bytes())
    assert readback(p0, admissions, factory)['start_eligible'] is False


def test_selected_p1_full_restore_preserves_later_unknown(tmp_path):
    p0 = make_bundle(tmp_path, 0)
    p1 = make_bundle(tmp_path, 1, parent=p0)
    admissions = make_admissions(tmp_path, p1, 'SELECTED_P1', p1)
    factory = SyntheticGenesis(admissions, p1)
    result = restore(p1, admissions, factory)
    assert result['restore_mode'] == 'STOPPED_FULL'
    data = (admissions['target'] / 'roots/global/sessions/obligations.json').read_bytes()
    assert b'STOP_RESPONSE_UNKNOWN' in data
    assert readback(p1, admissions, factory)['unknown_classes_preserved'] is True


def test_unknown_hold_refuses_before_target_effect(tmp_path):
    p0, p1 = make_bundle(tmp_path, 0), make_bundle(tmp_path, 1)
    admissions = make_admissions(tmp_path, p0, 'UNKNOWN', p1)
    with pytest.raises(recovery.RecoveryG2Error, match='LATER_EFFECTS_UNKNOWN'):
        restore(p0, admissions)
    assert_pre_effect_empty(admissions)


def test_missing_effect_admission_refuses_before_target_effect(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    admissions['effect'] = None
    with pytest.raises(recovery.RecoveryG2Error, match='EFFECT_ADMISSION_REQUIRED'):
        restore(bundle, admissions)
    assert_pre_effect_empty(admissions)


@pytest.mark.parametrize('field', ['proof_sha256', 'record_sha256'])
def test_nested_admission_raw_hash_mismatch_refuses_before_effect(tmp_path, field):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    wrapper = admissions['effect']['disposition_proof' if field == 'proof_sha256'
                                   else 'effect_reconciliation']
    wrapper[field] = '00' * 32
    reason = 'EFFECT_ADMISSION_INVALID' if field == 'proof_sha256' else 'EFFECT_RECONCILIATION_INVALID'
    with pytest.raises(recovery.RecoveryG2Error, match=reason):
        restore(bundle, admissions)
    assert_pre_effect_empty(admissions)


@pytest.mark.parametrize('field', ['obligations', 'attempts_ACK_receipts', 'UNKNOWN_classes',
                                   'pending_resume', 'no_replay'])
def test_incomplete_reconciliation_refuses_before_effect(tmp_path, field):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    record = admissions['effect']['effect_reconciliation']['record']
    del record[field]
    with pytest.raises(recovery.RecoveryG2Error, match='EFFECT_RECONCILIATION_INVALID'):
        restore(bundle, admissions)
    assert_pre_effect_empty(admissions)


def test_missing_unsealed_and_unrelated_p1_refuse_before_effect(tmp_path):
    p0, other = make_bundle(tmp_path, 0), make_bundle(tmp_path, 2)
    p1 = make_bundle(tmp_path, 1, parent=other)
    admissions = make_admissions(tmp_path, p0, 'INSPECTION', p1)
    with pytest.raises(recovery.RecoveryG2Error, match='P1_LINEAGE_MISMATCH'):
        restore(p0, admissions)
    assert_pre_effect_empty(admissions)


def test_unsealed_p1_refuses_before_effect(tmp_path):
    p0 = make_bundle(tmp_path, 0)
    p1 = make_bundle(tmp_path, 1, parent=p0)
    admissions = make_admissions(tmp_path, p0, 'INSPECTION', p1)
    archive = p1['path'] / 'archive.tar'
    data = bytearray(archive.read_bytes())
    data[100] ^= 1
    archive.write_bytes(data)
    with pytest.raises(recovery.RecoveryG2Error, match='P1_NOT_SEALED_OR_RETRIEVABLE'):
        restore(p0, admissions)
    assert_pre_effect_empty(admissions)


@pytest.mark.parametrize('field', ['root_identity', 'selected_point', 'target_layout_sha256'])
def test_stale_target_admission_refuses_before_effect(tmp_path, field):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    admissions['target_admission'][field] = [0, 0, 0, 0] if field == 'root_identity' else (
        '00' * 32 if field.endswith('sha256') else {})
    with pytest.raises(recovery.RecoveryG2Error, match='TARGET_ADMISSION_INVALID'):
        restore(bundle, admissions)
    assert_pre_effect_empty(admissions)


def test_nonempty_target_and_second_restore_refuse_overlay(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    (admissions['target'] / 'occupied').write_bytes(b'P1')
    with pytest.raises(recovery.RecoveryG2Error, match='TARGET_NOT_EMPTY'):
        restore(bundle, admissions)
    assert (admissions['target'] / 'occupied').read_bytes() == b'P1'


GENESIS_NEGATIVE_REASONS = {
    mutation: 'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED'
    for mutation in ('null_install', 'null_operation', 'null_cas', 'null_current',
                     'missing_current', 'missing_writer', 'previous', 'wrong_origin', 'wrong_seal',
                     'wrong_cas_current', 'wrong_cas_lock', 'wrong_cas_root', 'wrong_cas_inventory')
}


@pytest.mark.parametrize('mutation', sorted(GENESIS_NEGATIVE_REASONS))
def test_null_missing_or_wrong_genesis_rejects_without_provenance(tmp_path, mutation):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle, mutation=mutation)
    with pytest.raises(recovery.RecoveryG2Error) as caught:
        restore(bundle, admissions, factory)
    assert caught.value.reason == GENESIS_NEGATIVE_REASONS[mutation]
    assert not (admissions['target'] / recovery.PROVENANCE_PATH).exists()
    assert (admissions['target'] / recovery.INCOMPLETE_PATH).exists()


def test_genesis_history_active_collision_refuses_before_effect(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    factory.paths['current'] = '.friday-recovery/history/old/current.json'
    with pytest.raises(recovery.RecoveryG2Error, match='LOCAL_GENESIS_FAILED'):
        restore(bundle, admissions, factory)
    assert_pre_effect_empty(admissions)


def test_extra_genesis_file_fails_closed_inventory(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle, mutation='extra_file')
    with pytest.raises(recovery.RecoveryG2Error, match='RAW_INVENTORY_MISMATCH'):
        restore(bundle, admissions, factory)
    assert not (admissions['target'] / recovery.PROVENANCE_PATH).exists()


def test_bundle_member_drift_refuses_before_target_effect(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    archive = bundle['path'] / 'archive.tar'
    data = bytearray(archive.read_bytes())
    data[100] ^= 1
    archive.write_bytes(data)
    with pytest.raises(recovery.RecoveryG2Error, match='BUNDLE_NOT_VERIFIED'):
        restore(bundle, admissions)
    assert_pre_effect_empty(admissions)


def test_restored_member_drift_and_extra_files_fail_readback(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    (admissions['target'] / 'roots/global/state.db').write_bytes(b'drift')
    with pytest.raises(recovery.RecoveryG2Error, match='RAW_INVENTORY_MISMATCH'):
        readback(bundle, admissions, factory)


def test_unexplained_extra_target_file_fails_readback(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    (admissions['target'] / 'extra').write_bytes(b'extra')
    with pytest.raises(recovery.RecoveryG2Error, match='RAW_INVENTORY_MISMATCH'):
        readback(bundle, admissions, factory)


def test_export_mismatch_and_overwrite_are_refused(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    export = tmp_path / 'export.json'
    restore(bundle, admissions, factory, export)
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_PROVENANCE_EXPORT_FAILED'):
        recovery.export_restore_record(admissions['target'], export, admissions['target_admission'])
    export.write_bytes(export.read_bytes()[:-1] + b' ')
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_RECORD_EXPORT_MISMATCH'):
        readback(bundle, admissions, factory, export)


def test_internal_provenance_divergence_is_refused(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    path = admissions['target'] / recovery.PROVENANCE_PATH
    record = g1.strict_json_loads(path.read_bytes())
    record['restore_id'] = f'restore-{uuid.uuid4()}'
    path.write_bytes(g1.strict_json_bytes(record))
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_PROVENANCE_MISMATCH'):
        readback(bundle, admissions, factory)


def test_readback_is_read_only_on_target(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)

    def snapshot():
        return {str(path.relative_to(admissions['target'])): (
            path.stat().st_ino, path.stat().st_mode, path.stat().st_mtime_ns,
            None if path.is_dir() else path.read_bytes())
            for path in admissions['target'].rglob('*')}

    before = snapshot()
    assert readback(bundle, admissions, factory)['outcome'].startswith('RAW_READBACK_PASS')
    assert snapshot() == before


@pytest.mark.parametrize('fault', ['after_current', 'after_locks', 'after_seal'])
def test_genesis_durability_faults_leave_incomplete_without_provenance(tmp_path, fault):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle, fault=fault)
    with pytest.raises(recovery.RecoveryG2Error, match='LOCAL_GENESIS_FAILED'):
        restore(bundle, admissions, factory)
    assert not (admissions['target'] / recovery.PROVENANCE_PATH).exists()
    assert (admissions['target'] / recovery.INCOMPLETE_PATH).exists()


def test_before_provenance_publication_fault_has_no_authoritative_record(tmp_path, monkeypatch):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    monkeypatch.setattr(recovery, '_publish_no_replace',
                        lambda *_args: (_ for _ in ()).throw(OSError('cut-before-provenance')))
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_PROVENANCE_UNSEALED'):
        restore(bundle, admissions, factory)
    assert not (admissions['target'] / recovery.PROVENANCE_PATH).exists()


def test_after_publication_cleanup_fault_cannot_get_readback_credit(tmp_path, monkeypatch):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    monkeypatch.setattr(recovery, '_remove_incomplete',
                        lambda _target: (_ for _ in ()).throw(OSError('cut-after-publication')))
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_FAILED_INCOMPLETE'):
        restore(bundle, admissions, factory)
    assert (admissions['target'] / recovery.PROVENANCE_PATH).exists()
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_FAILED_INCOMPLETE'):
        readback(bundle, admissions, factory)


def test_export_failure_preserves_internal_only_readback(tmp_path, monkeypatch):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    export = tmp_path / 'export.json'
    monkeypatch.setattr(recovery, 'export_restore_record',
                        lambda *_args: (_ for _ in ()).throw(OSError('export-cut')))
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_PROVENANCE_EXPORT_FAILED') as caught:
        restore(bundle, admissions, factory, export)
    answer = readback(bundle, admissions, factory)
    assert answer['outcome'] == 'RAW_READBACK_PASS_STOPPED_NO_START_AUTHORITY'
    assert answer['export_evidence'] == 'ADMITTED_EXPORT_NOT_PRESENT_INTERNAL_ONLY'
    assert caught.value.evidence['internal_provenance_sha256'] == answer['restore_record_sha256']
    assert caught.value.evidence['expected_export'] == answer['expected_export']
    assert answer['start_eligible'] is False


def test_legacy_wire_is_explicitly_deferred_before_target_effect(tmp_path):
    bundle = make_bundle(tmp_path, wire_kind='LEGACY_SOURCE_BINDING')
    admissions = make_admissions(tmp_path, bundle)
    with pytest.raises(recovery.RecoveryG2Error, match='LEGACY_WIRE_DEFERRED'):
        restore(bundle, admissions)
    assert_pre_effect_empty(admissions)


def test_missing_p1_is_not_assumed_no_later_effects(tmp_path):
    p0 = make_bundle(tmp_path, 0)
    p1 = make_bundle(tmp_path, 1, parent=p0)
    admissions = make_admissions(tmp_path, p0, 'INSPECTION', p1)
    admissions['effect']['sealed_p1'] = None
    with pytest.raises(recovery.RecoveryG2Error, match='P1_REQUIRED'):
        restore(p0, admissions)
    assert_pre_effect_empty(admissions)


def test_effect_target_admission_hash_mismatch_refuses_before_effect(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    admissions['effect']['target_admission_sha256'] = '00' * 32
    with pytest.raises(recovery.RecoveryG2Error, match='EFFECT_ADMISSION_INVALID'):
        restore(bundle, admissions)
    assert_pre_effect_empty(admissions)


def test_active_current_mutation_stales_fresh_cas_and_readback(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    current = admissions['target'] / 'live/J/current.json'
    provenance = admissions['target'] / recovery.PROVENANCE_PATH
    provenance_before = (provenance.read_bytes(), provenance.stat().st_mtime_ns)
    value = g1.strict_json_loads(current.read_bytes())
    value['previous'] = {'release_id': '00' * 32, 'manifest_sha256': '00' * 32}
    current.write_bytes(g1.strict_json_bytes(value))
    with pytest.raises(recovery.RecoveryG2Error) as caught:
        readback(bundle, admissions, factory)
    assert caught.value.reason == 'LOCAL_GENESIS_NON_NULL_CONTRACT_FAILED'
    assert (provenance.read_bytes(), provenance.stat().st_mtime_ns) == provenance_before


def test_malformed_provenance_missing_required_field_is_refused(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    path = admissions['target'] / recovery.PROVENANCE_PATH
    value = g1.strict_json_loads(path.read_bytes())
    del value['optional_external_export']
    path.write_bytes(g1.strict_json_bytes(value))
    with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_PROVENANCE_MISMATCH'):
        readback(bundle, admissions, factory)


@pytest.mark.parametrize('mutation', ['none_to_export', 'export_to_none', 'replace_path'])
@pytest.mark.parametrize('supply_external', [False, True])
def test_posthoc_export_field_divergence_always_refuses(tmp_path, mutation, supply_external):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    original_export = tmp_path / 'original-export.json' if mutation != 'none_to_export' else None
    restore(bundle, admissions, factory, original_export)
    internal = admissions['target'] / recovery.PROVENANCE_PATH
    record = g1.strict_json_loads(internal.read_bytes())
    posthoc = tmp_path / 'posthoc-export.json'
    external = original_export
    if mutation == 'none_to_export':
        record['optional_external_export'] = {'path': str(posthoc), 'role': 'PROVENANCE_EXPORT',
                                               'byte_identical_required': True}
        external = posthoc
    elif mutation == 'export_to_none':
        record['optional_external_export'] = None
    else:
        record['optional_external_export'] = {'path': str(posthoc), 'role': 'PROVENANCE_EXPORT',
                                               'byte_identical_required': True}
    record_bytes = g1.strict_json_bytes(record)
    internal.write_bytes(record_bytes)
    if mutation == 'none_to_export' and supply_external:
        with pytest.raises(recovery.RecoveryG2Error, match='RESTORE_PROVENANCE_EXPORT_FAILED'):
            recovery.export_restore_record(admissions['target'], posthoc,
                                           admissions['target_admission'])
        g1._write_file(posthoc, record_bytes)
    with pytest.raises(recovery.RecoveryG2Error) as caught:
        readback(bundle, admissions, factory, external if supply_external else None)
    assert caught.value.reason == 'RESTORE_PROVENANCE_MISMATCH'


def _custody_snapshot(paths):
    snapshot = {}
    for path in paths:
        info = path.stat()
        content = None if path.is_dir() else g1._read_small_file(path)
        snapshot[str(path)] = (info.st_ino, info.st_mode, info.st_atime_ns, info.st_mtime_ns,
                               content)
    return snapshot


def test_readback_preserves_all_target_and_bundle_atime_and_metadata(tmp_path):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    target = admissions['target']
    paths = [target, *target.rglob('*'), bundle['path'], *bundle['path'].rglob('*')]
    old_atime = 1_600_000_000_123_456_789
    for path in paths:
        os.utime(path, ns=(old_atime, path.stat().st_mtime_ns))
    before = _custody_snapshot(paths)
    answer = readback(bundle, admissions, factory)
    after = _custody_snapshot(paths)
    assert answer['outcome'] == 'RAW_READBACK_PASS_STOPPED_NO_START_AUTHORITY'
    assert after == before
    assert all(after[str(path)][2] == old_atime for path in paths)


def test_public_readback_target_noatime_open_failure_is_typed(tmp_path, monkeypatch):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    target = admissions['target']
    original = recovery.g1._open_nofollow
    calls = []

    def denied(path, *args, **kwargs):
        if Path(path) == target:
            calls.append(path)
            raise PermissionError(errno.EPERM, 'synthetic-target-noatime-denied')
        return original(path, *args, **kwargs)

    monkeypatch.setattr(recovery.g1, '_open_nofollow', denied)
    before = target.stat().st_atime_ns
    with pytest.raises(recovery.RecoveryG2Error) as caught:
        readback(bundle, admissions, factory)
    assert caught.value.reason == 'TARGET_DESCRIPTOR_OPEN_FAILED'
    assert len(calls) == 1 and target.stat().st_atime_ns == before


def test_public_readback_target_root_close_failure_is_typed_once(tmp_path, monkeypatch):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    target = admissions['target']
    original_open = recovery.g1._open_nofollow
    original_close = recovery.os.close
    root = []
    closes = []

    def track_open(path, *args, **kwargs):
        fd = original_open(path, *args, **kwargs)
        if Path(path) == target:
            root.append(fd)
        return fd

    def close_fault(fd):
        if root and fd == root[0]:
            closes.append(fd)
            original_close(fd)
            raise OSError(errno.EIO, 'synthetic-target-root-close')
        return original_close(fd)

    monkeypatch.setattr(recovery.g1, '_open_nofollow', track_open)
    monkeypatch.setattr(recovery.os, 'close', close_fault)
    before = target.stat().st_atime_ns
    with pytest.raises(recovery.RecoveryG2Error) as caught:
        readback(bundle, admissions, factory)
    assert caught.value.reason == 'TARGET_DESCRIPTOR_CLOSE_FAILED'
    assert closes == root and len(closes) == 1
    assert target.stat().st_atime_ns == before


def test_public_readback_target_scandir_read_failure_is_typed(tmp_path, monkeypatch):
    bundle = make_bundle(tmp_path)
    admissions = make_admissions(tmp_path, bundle)
    factory = SyntheticGenesis(admissions, bundle)
    restore(bundle, admissions, factory)
    target = admissions['target']
    original_open = recovery.g1._open_nofollow
    original_scandir = recovery.os.scandir
    root = []

    def track_open(path, *args, **kwargs):
        fd = original_open(path, *args, **kwargs)
        if Path(path) == target:
            root.append(fd)
        return fd

    def read_fault(path):
        if root and path == root[0]:
            raise OSError(errno.EIO, 'synthetic-target-scandir-read')
        return original_scandir(path)

    monkeypatch.setattr(recovery.g1, '_open_nofollow', track_open)
    monkeypatch.setattr(recovery.os, 'scandir', read_fault)
    with pytest.raises(recovery.RecoveryG2Error) as caught:
        readback(bundle, admissions, factory)
    assert caught.value.reason == 'TARGET_DESCRIPTOR_READ_FAILED'
