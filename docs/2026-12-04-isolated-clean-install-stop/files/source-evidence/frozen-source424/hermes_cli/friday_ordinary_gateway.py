"""Ordinary receiving phases over the installed native owner and user policies.

This is a receiving/admin scope, never worker readiness or release acceptance.
The installer binds deployment data once; native onboarding retains its own
operator sessions, config CAS, disabled-first setup, pairing and generations.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys

STAGE = 'TELEGRAM_ORDINARY'
SCHEMA = 'friday.ordinary-telegram.v1'
TRUECONF_STAGE = 'TELEGRAM_TRUECONF_ORDINARY'
TRUECONF_SCHEMA = 'friday.ordinary-telegram-trueconf.v1'
TRUECONF_SCOPE = 'TELEGRAM_TRUECONF_RECEIVERS_AND_AUTHENTICATED_ONBOARDING_ONLY'
TRUECONF_PROFILE_SCHEMA = 'friday.product-profile.v2'
ORDINARY_STAGES = (STAGE, TRUECONF_STAGE)
_PHASE_FIELDS = {'schema', 'scope', 'configuration_sha256', 'credential_files',
                 'profile_sha256', 'source_receipt_sha256', 'baseline', 'history', 'operator_entry'}
_UNIT_BIRTH = None


def require(ok, code):
    from hermes_cli.friday_credential_admission import require as check
    check(ok, 'ordinary_gateway_' + code)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def boot_mode_probe(home):
    """Inert, fresh ordinary-boot mode input; never a receiving capability.

    Avoid loading listeners/plugins/credentials merely to decide which home
    must receive the REAL config load. Do not seed/backup config or retain a
    parsed config cache here. The caller must complete source proof before
    entering a secret scope and retain full admission in the actual load.
    """
    from hermes_cli import friday_dashboard_owner as owner
    from hermes_cli.friday_credential_admission import private_home
    from gateway.config import _coerce_bool, _env_multiplex_profiles_override
    from gateway.config_loader import _bridge_lookup
    from hermes_cli.config_effective import _effective
    from utils import fast_safe_load
    import pickle
    home = Path(home)
    if home != owner.SOURCE.parent:
        return None
    marker_path = home/'FRIDAY-INSTALL.json'
    if not marker_path.exists() and not marker_path.is_symlink():
        return None
    marker_raw = owner.read_owned(marker_path, private=True)
    marker = json.loads(marker_raw)
    if marker.get('completion_stage') not in ORDINARY_STAGES:
        return None
    private_home(home)
    require(marker.get('home') == str(home)
            and marker.get('state') == 'INSTALLED_TEMPLATE_INCOMPLETE'
            and marker.get('runtime_ready') is False
            and marker.get('worker_state') == 'BOTH_WORKERS_PREPARATION_PENDING',
            'phase_scope_changed')
    raw = owner.read_owned(home/'config.yaml', private=True)
    require(b'${' not in raw, 'config_interpolation_refused')
    authored = fast_safe_load(raw.decode('utf-8-sig'))
    require(type(authored) is dict, 'config_mapping_required')
    effective = _effective(authored)
    require(type(effective) is dict, 'config_mapping_required')
    legacy_path = home/'gateway.json'
    legacy_raw = (owner.read_owned(legacy_path, private=True)
                  if legacy_path.exists() or legacy_path.is_symlink() else b'')
    try:
        legacy = json.loads(legacy_raw.decode('utf-8-sig')) if legacy_raw else {}
    except (ValueError, UnicodeError):
        legacy = {}  # Same malformed-legacy fallback as the native loader.
    require(type(legacy) is dict, 'legacy_config_mapping_required')
    found, value = _bridge_lookup(effective, effective.get('gateway'), legacy,
                                  'multiplex_profiles', 'gwdata')
    data = dict(legacy)
    if found:
        data['multiplex_profiles'] = value
    nested = data.get('gateway')
    value = data.get('multiplex_profiles')
    if value is None and isinstance(nested, dict):
        value = nested.get('multiplex_profiles')
    env = _env_multiplex_profiles_override()
    if env is not None:
        value = env
    mode = None if value is None else _coerce_bool(value, True)
    if marker.get('completion_stage') == TRUECONF_STAGE:
        require(mode is True, 'trueconf_native_multiplex_required')
    def binding_bytes(value):
        # Dump only; never deserialize. Encode each branch independently so
        # parser alias identities cannot affect the digest. Sort unordered sets
        # (including fresh NaN members) while preserving sequence/mapping order
        # and concrete safe YAML types. The effective config itself is untouched.
        kind = (type(value).__module__, type(value).__qualname__)
        if isinstance(value, dict):
            body = tuple((binding_bytes(k), binding_bytes(v)) for k, v in value.items())
        elif isinstance(value, (list, tuple)):
            body = tuple(binding_bytes(item) for item in value)
        elif isinstance(value, (set, frozenset)):
            body = tuple(sorted(binding_bytes(item) for item in value))
        else:
            return pickle.dumps(value, protocol=4)
        return pickle.dumps((kind, body), protocol=4)
    return {'multiplex_profiles': mode,
            'binding': (sha(marker_raw), sha(raw), sha(legacy_raw),
                        sha(binding_bytes(effective)))}


def normalized_configuration(cfg):
    """Only native onboarding's committed identity collections are mutable.

    Channel, local route, templates/tools, operator and every other setting stay
    in the deployment binding. Removed fields are checked relationally below.
    """
    value = copy.deepcopy(cfg)
    gateway = value.setdefault('gateway', {})
    gateway.pop('profile_routes', None)
    settings = value['plugins']['entries']['friday_rework']['settings']
    settings.pop('user_isolation', None)
    settings['admin'].pop('profiles', None)
    for row in settings['product_access']['accounts']:
        row.pop('runtime_profiles', None)
    return sha(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode())



# This UI-only pair has no provider, credential, tool, or network meaning. Keep
# normalized_configuration unchanged: existing install receipts still name the
# original complete configuration, including an omitted theme.
DASHBOARD_APPEARANCE_THEMES = frozenset({'default', 'default-large'})


def configuration_matches(cfg, expected):
    """Prove the original deployment hash with only an allowed theme changed.

    Reconstruct the three permitted original theme states independently. Never
    adopt the current configuration as a new seal or remove the dashboard map:
    its auth/URL/TLS fields and all other settings remain inside the old hash.
    Exact legacy configurations (including other themes) remain valid unchanged.
    """
    if normalized_configuration(cfg) == expected:
        return True
    dashboard = cfg.get('dashboard')
    if (type(dashboard) is not dict or type(dashboard.get('theme')) is not str
            or dashboard['theme'] not in DASHBOARD_APPEARANCE_THEMES):
        return False
    for original in (None, 'default', 'default-large'):
        sealed = copy.deepcopy(cfg)
        if original is None:
            sealed['dashboard'].pop('theme', None)
        else:
            sealed['dashboard']['theme'] = original
        if normalized_configuration(sealed) == expected:
            return True
    return False


def phase_binding(marker):
    stage = marker.get('completion_stage')
    require(stage in ORDINARY_STAGES and marker.get('state') == 'INSTALLED_TEMPLATE_INCOMPLETE'
            and marker.get('runtime_ready') is False
            and marker.get('worker_state') == 'BOTH_WORKERS_PREPARATION_PENDING', 'phase_scope_changed')
    phase = marker.get('ordinary_gateway')
    if stage == TRUECONF_STAGE:
        fields, schema, scope = _PHASE_FIELDS | {'trueconf'}, TRUECONF_SCHEMA, TRUECONF_SCOPE
    else:
        fields, schema, scope = _PHASE_FIELDS, SCHEMA, 'TELEGRAM_RECEIVER_AND_AUTHENTICATED_ONBOARDING_ONLY'
    require(type(phase) is dict and set(phase) == fields
            and phase['schema'] == schema and phase['scope'] == scope, 'deployment_binding_required')
    return phase


def trueconf_receiver(home, config, phase):
    """Return the typed receiver identity and its exact owned CA bytes."""
    from gateway.trueconf_access import TrueConfAccess
    from hermes_cli.friday_credential_admission import CredentialDenied
    from hermes_cli.friday_dashboard_owner import read_owned

    try:
        access = TrueConfAccess.from_config(config)
    except ValueError:
        raise CredentialDenied('ordinary_gateway_trueconf_product_receiver_required') from None
    binding = phase['trueconf']
    require(type(binding) is dict and set(binding) == {'scope_id', 'server_url', 'tls'}
            and binding['scope_id'] == access.scope_id
            and binding['server_url'] == access.server_url, 'trueconf_receiver_binding_changed')
    tls = binding['tls']
    require(type(tls) is dict, 'trueconf_tls_binding_required')
    if tls == {'mode': 'system'}:
        require('tls_ca_file' not in config.extra, 'trueconf_tls_binding_changed')
        return access, None
    require(set(tls) == {'mode', 'path', 'sha256'} and tls['mode'] == 'private-ca'
            and isinstance(tls['path'], str) and config.extra.get('tls_ca_file') == tls['path']
            and isinstance(tls['sha256'], str) and re.fullmatch('[0-9a-f]{64}', tls['sha256']) is not None,
            'trueconf_tls_binding_required')
    path = Path(tls['path'])
    require(path.is_absolute() and str(path) == tls['path'] and path.is_relative_to(home)
            and path.resolve() == path and path != home, 'trueconf_tls_path_refused')
    ca = read_owned(path, private=True)
    require(sha(ca) == tls['sha256'], 'trueconf_tls_binding_changed')
    return access, ca


def trueconf_managed_tls(config, access):
    """Prove current managed source and bind exact trust before the wire opens."""
    import ssl
    from agent.secret_scope import current_secret_scope_home
    from hermes_cli.friday_credential_admission import channel_identity, managed
    from hermes_constants import get_hermes_home

    home = get_hermes_home()
    if not managed(home):
        return None
    require(current_secret_scope_home() == str(home), 'trueconf_channel_scope_home_mismatch')
    phase = check(home, role=False)
    require(phase['schema'] == TRUECONF_SCHEMA, 'trueconf_protected_phase_required')
    observed, ca = trueconf_receiver(home, config, phase)
    require(observed == access, 'trueconf_native_account_mismatch')
    channel_identity('trueconf', observed.scope_id, effective=config)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    if ca is None:
        # OpenSSL's compiled locations ignore ambient SSL_CERT_FILE/SSL_CERT_DIR.
        paths = ssl.get_default_verify_paths()
        system_file, system_dir = paths.openssl_cafile, paths.openssl_capath
        cafile = system_file if system_file and Path(system_file).is_file() else None
        capath = system_dir if system_dir and Path(system_dir).is_dir() else None
        require(cafile is not None or capath is not None, 'trueconf_system_ca_unavailable')
        context.load_verify_locations(cafile=cafile, capath=capath)
    else:
        context.load_verify_locations(cadata=ca.decode('ascii'))
    return context


def dynamic_configuration(cfg, base, *, trueconf=None):
    """Check native prepare's route/account/profile references, including tombstones.

    This does not enable a user. Native product state, PairingStore, profile
    setup and per-event retained generation checks remain the authority.
    """
    from hermes_cli.friday_product_access import principal_id, profile_name
    settings = cfg['plugins']['entries']['friday_rework']['settings']
    policy = settings['product_access']
    require(policy.get('enabled') is True, 'product_access_required')
    accounts = policy['accounts']
    expected_channels = {'telegram'} if trueconf is None else {'telegram', 'trueconf'}
    require(type(accounts) is list and len(accounts) == len(expected_channels),
            'single_telegram_account_required' if trueconf is None else 'two_channel_accounts_required')
    declared = {}
    for account in accounts:
        require(type(account) is dict and set(account) == {'platform','transport_profile','account_id','runtime_profiles'}
                and isinstance(account['platform'], str) and account['platform'] in expected_channels - declared.keys()
                and account['transport_profile'] == 'default'
                and isinstance(account['account_id'], str) and bool(account['account_id']), 'account_scope_changed')
        declared[account['platform']] = account
    if trueconf is not None:
        require(declared['trueconf']['account_id'] == trueconf.scope_id, 'trueconf_account_scope_changed')
    isolation = settings.get('user_isolation')
    if isolation is None:
        bindings = []
    else:
        require(type(isolation) is dict and set(isolation) == {'enabled','bindings'}
                and isolation['enabled'] is True and type(isolation['bindings']) is list,
                'isolation_required')
        bindings = isolation['bindings']
    require(len(bindings) <= 10000, 'isolation_limit')
    profiles = []; routes = []; users = set()
    by_channel = {name: [] for name in declared}
    from hermes_cli.friday_user_scope import SAFE, BROWSER_TOOLS
    for row in bindings:
        require(type(row) is dict and set(row) == {'platform','transport_profile','account_id','user_id','runtime_profile','tools'}
                and isinstance(row['platform'], str) and row['platform'] in declared, 'binding_account_mismatch')
        platform = row['platform']
        account = declared[platform]
        require(all(row[k] == account[k] for k in ('transport_profile', 'account_id')), 'binding_account_mismatch')
        if platform == 'trueconf':
            require(trueconf.permits_user_role(row['user_id'], 'user'), 'trueconf_binding_principal_refused')
        profile = profile_name(row['runtime_profile'])
        subject = (platform, row['user_id'])
        require(profile != 'default' and profile not in profiles and subject not in users
                and type(row['tools']) is list and bool(row['tools'])
                and len(set(row['tools'])) == len(row['tools']) and set(row['tools']) <= (SAFE | BROWSER_TOOLS),
                'binding_scope_mismatch')
        browser = set(row['tools']) & BROWSER_TOOLS
        require(not browser or browser == BROWSER_TOOLS, 'binding_browser_family_mismatch')
        profiles.append(profile); users.add(subject)
        by_channel[platform].append(profile)
        key = principal_id(platform, 'default', account['account_id'], row['user_id'])
        routes.append(dict(name='friday-' + key, platform=platform, bot_profile='default',
                           user_id=row['user_id'], profile=profile, enabled=True))
    require(type(base) is dict and set(base) == {'runtime_profiles','admin_profiles','telegram_allowed_users'}
            and type(base['runtime_profiles']) is list and type(base['admin_profiles']) is list,
            'baseline_required')
    for name in base['runtime_profiles'] + base['admin_profiles']:
        profile_name(name)
    require(declared['telegram']['runtime_profiles'] == base['runtime_profiles'] + by_channel['telegram']
            and (trueconf is None
                 or declared['trueconf']['runtime_profiles'] == ['default'] + by_channel['trueconf'])
            and settings['admin']['profiles'] == base['admin_profiles'] + profiles
            and cfg['gateway'].get('profile_routes', []) == routes, 'onboarding_relations_changed')
    return profiles


def configuration_contract(cfg, base, *, phase=None):
    from hermes_cli.friday_credential_admission import local_route, profile_policy
    from hermes_constants import get_hermes_home
    home = get_hermes_home()
    contract = profile_policy(home, cfg)
    dual = phase is not None and phase['schema'] == TRUECONF_SCHEMA
    expected_channels = {'telegram', 'trueconf'} if dual else {'telegram'}
    require(contract is not None and contract['profile'] == 'default'
            and set(contract['required_scoped_names']['channels']) == expected_channels, 'receiving_scope_changed')
    local_route(cfg)
    settings = cfg['plugins']['entries']['friday_rework']['settings']
    require(settings.get('runtime') == {'enabled': False}
            and 'worker_requirements' not in settings,
            'workers_not_disabled')
    telegram = cfg['platforms']['telegram']
    require(telegram.get('enabled') is True and telegram.get('extra', {}).get('drop_pending_on_cold_boot') is False
            and telegram.get('extra', {}).get('unauthorized_dm_behavior') == 'pair'
            and not telegram.get('webhook_url') and not telegram.get('webhook_secret')
            and not telegram.get('extra', {}).get('webhook_url')
            and not telegram.get('extra', {}).get('webhook_secret')
            and 'telegram' not in cfg and 'telegram' not in cfg['gateway']
            and 'platforms' not in cfg['gateway'],
            'pending_preservation_required')
    require(cfg['gateway'].get('multiplex_profiles') is True
            and cfg['gateway'].get('systemd_watchdog_seconds') == 30, 'native_notify_owner_required')
    trueconf = None
    if dual:
        from gateway.trueconf_access import profile_config
        require('trueconf' not in cfg and 'trueconf' not in cfg['gateway'], 'trueconf_channel_alias_refused')
        trueconf, _ = trueconf_receiver(home, profile_config(cfg), phase)
    dynamic_configuration(cfg, base, trueconf=trueconf)
    return contract


def invocation(home, contract, phase):
    """Admit the native service's run role and exact ordinary operator commands."""
    args = list(sys.argv[1:])
    if args[:1] in (['-p'], ['--profile']):
        require(args[1:2] == ['default'], 'foreign_profile')
        args = args[2:]
    exact = [
        ['gateway','install','--no-start-now','--no-start-on-login'],
        ['gateway','start'], ['gateway','status'], ['gateway','stop'], ['gateway','uninstall'], ['gateway','restart'],
        ['gateway','run'],
    ]
    dash = contract['native_dashboard']
    exact.append(['dashboard','--host',dash['host'],'--port',str(dash['port']),'--no-open'])
    exact.append(['dashboard','--status'])
    if args not in exact:
        require(phase['schema'] == SCHEMA, 'native_role_required')
        entry = phase['operator_entry']
        from hermes_cli.friday_dashboard_owner import read_owned
        require(type(entry) is dict and set(entry) == {'script','input'}
                and Path(sys.argv[0]).resolve() == Path(entry['script']['path'])
                and len(args) == 5 and args[:2] == ['start-telegram','--input']
                and args[2] == entry['input']['path'] and args[3] == '--deadline'
                and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', args[4]) is not None, 'native_role_required')
        require(all(type(ref) is dict and set(ref) == {'path','sha256'}
                    and sha(read_owned(Path(ref['path']), private=name == 'input')) == ref['sha256']
                    for name,ref in entry.items()), 'operator_entry_changed')
    if args == ['gateway','restart']:
        restart_inputs(home)
    if args == ['gateway','run']:
        from hermes_cli import gateway
        expected = gateway.get_service_name() + '.service'
        rows = Path('/proc/self/cgroup').read_text().splitlines()
        global _UNIT_BIRTH
        birth = {"pid": os.getpid(), "birth_ticks": int(Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19]),
                 "unit": expected, "boot_id": Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
        require(len(rows) == 1 and rows[0].startswith('0::/')
                and rows[0].rsplit('/',1)[-1] == expected, 'native_user_unit_required')
        birth["cgroup"] = rows[0][3:]
        invocation_id = os.environ.get("INVOCATION_ID", "") if _UNIT_BIRTH is None else _UNIT_BIRTH["invocation_id"]
        birth["invocation_id"] = invocation_id
        require(_UNIT_BIRTH == birth or (_UNIT_BIRTH is None
                and re.fullmatch('[0-9a-f]{32}', invocation_id) is not None), 'native_user_unit_required')
        _UNIT_BIRTH = birth  # Native dotenv deliberately removes nonglobal environment names.


def receiver_invocation():
    """Return the service identity admitted before native dotenv cleanup."""
    return dict(_UNIT_BIRTH) if _UNIT_BIRTH is not None else None


def check(home, marker=None, *, role=True):
    from hermes_cli import friday_dashboard_owner as owner
    from hermes_cli.friday_credential_admission import configuration
    home = Path(home)
    require(home == owner.SOURCE.parent and home.resolve() == home, 'authorization_home_required')
    marker = marker if marker is not None else json.loads(owner.read_owned(home/'FRIDAY-INSTALL.json', private=True))
    phase = phase_binding(marker)
    require(phase['source_receipt_sha256'] == marker.get('source_receipt_sha256')
            and owner.source_identity(home)['receipt'] == phase['source_receipt_sha256'], 'source_changed')
    require(sha(owner.read_owned(home/'FRIDAY-PROFILE.json', private=True)) == phase['profile_sha256'], 'profile_changed')
    require(type(phase['credential_files']) is dict and set(phase['credential_files']) == {'.env','auth.json'},
            'credential_inventory_required')
    for name, expected in phase['credential_files'].items():
        path = home/name
        current = (credential_identity(home)[0] if name == '.env' else
                   sha(owner.read_owned(path, private=True)) if path.exists() or path.is_symlink() else None)
        require(current == expected, 'credentials_changed')
    history = phase['history']
    require(type(history) is dict and 'preparation/ordinary-gateway/before/FRIDAY-INSTALL.json' in history,
            'history_required')
    for name, pin in history.items():
        path = Path(name)
        require(not path.is_absolute() and '..' not in path.parts
                and (name.startswith('preparation/ordinary-gateway/before/')
                     or (len(path.parts) == 1 and name.startswith('FRIDAY-INSTALL.')
                         and name != 'FRIDAY-INSTALL.json')), 'history_path_refused')
        require(sha(owner.read_owned(home/path, private=True)) == pin, 'history_changed')
    old = json.loads(owner.read_owned(home/'preparation/ordinary-gateway/before/FRIDAY-INSTALL.json', private=True))
    require(old.get('completion_stage') == 'CLI_HOST_ONLY'
            and old.get('original_attempt') == marker.get('original_attempt')
            and old.get('cli_segment') == marker.get('cli_segment'), 'historical_scope_changed')
    allowlist_current(home, phase['baseline']['telegram_allowed_users'])
    cfg = configuration(home, read_only=not role)
    require(configuration_matches(cfg, phase['configuration_sha256']), 'configuration_changed')
    contract = configuration_contract(cfg, phase['baseline'], phase=phase)
    if role:
        invocation(home, contract, phase)
    return phase


def admin_profiles(home, cfg, value):
    """Permit exactly the profiles written by native operator onboarding."""
    phase = check(home, role=False)
    if phase['schema'] == TRUECONF_SCHEMA:
        require(configuration_matches(cfg, phase['configuration_sha256']), 'configuration_changed')
        configuration_contract(cfg, phase['baseline'], phase=phase)
    else:
        dynamic_configuration(cfg, phase['baseline'])
    admin = cfg['plugins']['entries']['friday_rework']['settings']['admin']
    return admin == {'enabled':True, 'operators':[value['operator']], 'profiles':admin['profiles']}


def configuration_identity(home):
    """Stable native identify binding across validated onboarding commits."""
    phase = check(home, role=False)
    return phase['configuration_sha256']


def credential_identity(home):
    """Bind all secret values; native pairing alone may mirror its allowlist."""
    from hermes_cli.friday_credential_admission import owned_values
    from gateway.pairing import _split_allowlist
    values = owned_values(Path(home))
    users = _split_allowlist(values.pop('TELEGRAM_ALLOWED_USERS',''))
    require('*' not in users, 'wildcard_allowlist_refused')
    return sha(json.dumps(values,sort_keys=True,separators=(',', ':')).encode()), users


def allowlist_current(home, baseline):
    from hermes_constants import get_hermes_dir
    from hermes_cli.friday_dashboard_owner import read_owned
    _binding, users = credential_identity(home)
    path = get_hermes_dir('platforms/pairing','pairing',home=Path(home))/'telegram-approved.json'
    approved = json.loads(read_owned(path,private=True)) if path.exists() or path.is_symlink() else {}
    require(type(approved) is dict and type(baseline) is list
            and all(isinstance(k,str) and k and k != '*' for k in [*baseline,*approved]),
            'native_allowlist_invalid')
    require(set(users) <= set(baseline) | set(approved), 'native_allowlist_grant_missing')


def receiving_pairing_store(runner, source):
    """Friday ordinary pairings belong to the bot's receiving authorization home.

    Runtime routing cannot move or invent a grant. Non-Friday/native deployments
    retain their donor store selection. No store is created by this read path.
    """
    from gateway.session_identity import identity_of
    from hermes_cli import friday_dashboard_owner as owner
    from hermes_constants import get_hermes_dir
    identity = identity_of(source)
    if identity is None:
        return False, None
    root = Path(identity.authorization_home)
    marker_path = root/'FRIDAY-INSTALL.json'
    if not marker_path.exists() and not marker_path.is_symlink():
        return False, None
    marker = json.loads(owner.read_owned(marker_path,private=True))
    if marker.get('completion_stage') not in ORDINARY_STAGES:
        return False, None
    if (root != owner.SOURCE.parent or identity.transport_profile != 'default'
            or not identity.multiplexed or identity.transport_inferred
            or getattr(getattr(source,'platform',None),'value',None) != 'telegram'):
        return True, None
    stores = getattr(runner,'pairing_stores',None) or {}
    store = stores.get(identity.transport_profile) or getattr(runner,'pairing_store',None)
    expected = get_hermes_dir('platforms/pairing','pairing',home=root)
    if store is None or getattr(store,'_dir',None) != expected:
        return True, None
    return True, store


def restart_inputs(home):
    """Restart only the exact existing native user unit and proved owner.

    The donor then keeps its graceful drain, planned stop, replacement and
    token-lock lifecycle. Refuse adoption/refresh of a foreign unit or owner.
    This preflight has no start, restart, signal, unit write or grant effect.
    """
    from hermes_cli import gateway as gw
    from gateway import host_rendezvous as hr
    from hermes_cli.friday_dashboard_owner import read_owned
    from hermes_cli.friday_credential_admission import configuration
    # Unit generation runs during bootstrap, before channel secret scope exists.
    # Revalidate the deployment and bind this read before using its nonsecret
    # watchdog setting; full gateway config would re-enter restart admission.
    phase = check(home, role=False)
    cfg = configuration(home)
    require(configuration_matches(cfg, phase['configuration_sha256']), 'configuration_changed')
    configuration_contract(cfg, phase['baseline'], phase=phase)
    expected = gw.generate_systemd_unit(
        system=False, watchdog_seconds=cfg['gateway'].get('systemd_watchdog_seconds'))
    unit = gw.get_systemd_unit_path(system=False)
    dropins = unit.parent / (unit.name + '.d')
    require(gw.supports_systemd_services() and unit.exists()
            and not gw.get_systemd_unit_path(system=True).exists()
            and not gw.has_legacy_hermes_units() and not gw.has_conflicting_systemd_units()
            and not dropins.is_symlink() and (not dropins.exists() or not any(dropins.iterdir())),
            'restart_native_user_unit_required')
    actual = read_owned(unit).decode('utf-8-sig')
    norm = lambda text: gw._normalize_service_definition(gw._strip_optional_systemd_directives(text))
    require(not unit.stat().st_mode & 0o022 and gw._hermes_home_pinned_by_unit(unit) == str(home)
            and norm(actual) == norm(expected), 'restart_foreign_unit_refused')
    record = hr.read_record(hr.ROLE_GATEWAY,include_stale=True)
    require(record is not None and record.home == str(home) and 'default' in record.profiles
            and record.protocol_version == 1 and record.start_time is not None
            and hr.liveness_is_proven(record) and hr.record_token_is_consistent(record),
            'restart_native_owner_unproved')
    props = gw._read_systemd_unit_properties(system=False,
        properties=('ActiveState','SubState','MainPID','InvocationID'))
    require(props.get('ActiveState') == 'active' and props.get('SubState') == 'running'
            and props.get('MainPID') == str(record.pid)
            and re.fullmatch('[0-9a-f]{32}',props.get('InvocationID','')) is not None,
            'restart_native_incarnation_unproved')
