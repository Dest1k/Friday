"""Product principal capability over native admission and exclusive native homes.

No user database, history mirror, shell or environment-derived identity. An
operator prepares a NEW native profile; adoption of an existing home is refused.
This source seam does not authorize installation or workers/network execution.
"""
from contextlib import contextmanager, asynccontextmanager
from contextvars import Context, ContextVar
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import stat
from threading import current_thread

from hermes_cli.friday_product_access import principal_id, profile_name, text

_CURRENT = ContextVar('friday_authenticated_user_scope', default=None)
_SOURCE = ContextVar('friday_authenticated_file_source', default=None)
_ENGAGED = False
_DELEGATION = ContextVar('friday_native_delegation', default=None)
MARKER = '.friday-user-scope.json'
SAFE = frozenset({'memory', 'session_search', 'read_file', 'write_file',
                  'web_search', 'web_extract', 'friday_work', 'friday_result', 'delegate_task',
                  'skills_list', 'skill_view', 'skill_manage'})
# Explicit, narrow family. SAFE retains its existing ordinary capabilities;
# configuration may prepare this family while execution remains fail closed.
BROWSER_TOOLS = frozenset({'browser_navigate', 'browser_snapshot', 'browser_click',
    'browser_type', 'browser_scroll', 'browser_back', 'browser_press'})
BROWSER_TOOLSET = 'browser_scoped'
BROWSER_LOCAL_CONFIG = {
    'backend': 'off', 'cloud_provider': 'local', 'engine': 'chrome',
    'headed': False, 'cdp_url': '', 'use_real_profile': False,
    'record_sessions': False, 'allow_private_urls': False,
    'auto_local_for_private_urls': False,
    'extension_control': {'enabled': False, 'developer_mode': False},
    'command_timeout': 30, 'inactivity_timeout': 120,
}


def validate_browser_config(config, tools, platform=None):
    """Reject ambient browser selection or authority wider than the named family."""
    granted = set(tools) & BROWSER_TOOLS
    if not granted and 'browser' not in config:
        return
    if (granted != BROWSER_TOOLS or not isinstance(config.get('browser'), dict)
            or _fingerprint(config['browser']) != _fingerprint(BROWSER_LOCAL_CONFIG)):
        raise ScopeDenied()
    selected = config.get('toolsets', [])
    platforms = config.get('platform_toolsets', {})
    if (not isinstance(selected, list) or BROWSER_TOOLSET not in selected
            or 'browser' in selected or not isinstance(platforms, dict)):
        raise ScopeDenied()
    for values in platforms.values():
        if not isinstance(values, list) or 'browser' in values:
            raise ScopeDenied()
    if platform is not None and BROWSER_TOOLSET not in platforms.get(platform, []):
        raise ScopeDenied()


def browser_admission_error(tools):
    # Configuration is a named family, not a daemon/network grant. Actual
    # execution requires authenticated context and verified native custody at
    # browser_scoped.execute; missing placement/packages fail that action only.
    return None


BRIDGES = frozenset({'tool_search', 'tool_describe', 'tool_call'})


class ScopeDenied(PermissionError):
    def __init__(self):
        super().__init__('product_user_scope_refused')


class _ScopeCancelled(ScopeDenied):
    pass


class _ScopeDeadlineExceeded(ScopeDenied):
    pass


class _ScopePrivacyUnavailable(ScopeDenied):
    pass


class ScopeArgumentError(ScopeDenied):
    """Known pure input validation failure; all unhandled consumers still deny.

    Only fixed public schema guidance is exposed, never raw validator messages,
    caller content, paths or authorization details.
    """
    _HINTS = {
        'tool_call': ('calls', 'Use calls as a non-empty array of {name, arguments}; '
            'each arguments value must be an object. JSON strings must be complete valid JSON. '
            'No tool was dispatched.'),
        'docx_structured': ('content', 'For docx_structured, content must be a complete JSON string '
            '{"blocks":[...]}. Use title/paragraph blocks with type,text; heading with '
            'type,text,level (integer 1..9); table with type,rows (rectangular string cells). '
            'Use non-empty blocks, at most 2000 paragraphs including table cells, '
            'and 1..32 table columns. Exact keys only. The document was not created.'),
    }

    def __init__(self, kind, *, detail=None):
        super().__init__()
        self.argument, self.hint = self._HINTS[kind]
        self.feedback = {}
        if kind == 'tool_call':
            from tools.tool_search_validation import ToolCallArgumentError
            if isinstance(detail, ToolCallArgumentError):
                self.feedback = detail.public_feedback()

    def result_json(self):
        from tools.registry import tool_error
        return tool_error('Invalid tool arguments.', success=False,
            error_type='invalid_arguments', argument=self.argument,
            **({'hint': self.hint} | self.feedback))


def scope_denial_error_type(cause):
    """Closed diagnostic classification for a pre-dispatch ScopeDenied."""
    if isinstance(cause, ScopeArgumentError):
        return 'invalid_tool_arguments'
    if isinstance(cause, _ScopeCancelled):
        return 'user_interrupt'
    if isinstance(cause, _ScopeDeadlineExceeded):
        return 'tool_timeout'
    if isinstance(cause, _ScopePrivacyUnavailable):
        return 'privacy_boundary_unavailable'
    return 'product_user_scope_refused'


def _owner_uid():
    """Refuse unsupported owner verification; names cannot prove numeric ownership."""
    getuid = getattr(os, 'getuid', None)
    if not callable(getuid):
        raise ScopeDenied()
    return getuid()


def _private(path, *, directory=False):
    st = path.lstat()
    if (stat.S_ISLNK(st.st_mode) or st.st_uid != _owner_uid()
            or st.st_mode & 0o077 or (directory and not stat.S_ISDIR(st.st_mode))
            or (not directory and (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1))):
        raise ScopeDenied()
    return st


@contextmanager
def authority(home):
    from hermes_constants import set_hermes_home_override, reset_hermes_home_override
    token = set_hermes_home_override(str(home))
    try:
        yield
    finally:
        reset_hermes_home_override(token)


def policy(home):
    from hermes_cli.friday_product_access import settings, access_policy
    with authority(home):
        value = settings().get('user_isolation')
        if value is None:
            return None
        if (not isinstance(value, dict) or set(value) != {'enabled', 'bindings'}
                or value['enabled'] is not True or access_policy() is None
                or not isinstance(value['bindings'], list) or not 0 < len(value['bindings']) <= 10000):
            raise ScopeDenied()
        keys, profiles = set(), set()
        for row in value['bindings']:
            if not isinstance(row, dict) or set(row) != {
                'platform', 'transport_profile', 'account_id', 'user_id', 'runtime_profile', 'tools'}:
                raise ScopeDenied()
            key = principal_id(*(row[k] for k in ('platform', 'transport_profile', 'account_id', 'user_id')))
            profile = profile_name(row['runtime_profile'])
            if (profile == 'default' or key in keys or profile in profiles
                    or not isinstance(row['tools'], list) or not row['tools']
                    or len(set(row['tools'])) != len(row['tools']) or not set(row['tools']) <= SAFE | BROWSER_TOOLS):
                raise ScopeDenied()
            keys.add(key); profiles.add(profile)
        return value


def _fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _same_scope(left, right):
    return (isinstance(left, UserScope) and isinstance(right, UserScope)
            and left.principal == right.principal and left.home == right.home
            and left.authorization_home == right.authorization_home and left.binding == right.binding
            and left.admission_generation == right.admission_generation
            and left.directory_identity == right.directory_identity
            and getattr(left, "session_authority", None) == getattr(right, "session_authority", None))


@dataclass
class UserScope:
    authorization_home: Path
    home: Path
    profile: str
    principal: tuple
    binding: dict
    directory_identity: tuple
    admission_generation: int = None
    revoked: bool = False
    _revoked_after_privacy_failure: bool = field(default=False, init=False, repr=False, compare=False)

    @property
    def key(self):
        return principal_id(*self.principal)

    def _revoke(self, cause):
        self.revoked = True
        if isinstance(cause, _ScopePrivacyUnavailable) or not isinstance(cause, ScopeDenied):
            self._revoked_after_privacy_failure = True
        return _ScopePrivacyUnavailable() if self._revoked_after_privacy_failure else ScopeDenied()

    def check(self):
        return self._check_access()

    def _check_access(self, read_locked_access=None):
        # Revocation is sticky for this retained capability; a later enable does
        # not resume an old turn/job or reset any existing task budget.
        try:
            if self.revoked:
                raise ScopeDenied()
            from hermes_constants import get_hermes_home
            if get_hermes_home() != self.home:
                raise ScopeDenied()
            current = policy(self.authorization_home)
            rows = [] if current is None else [r for r in current['bindings']
                if principal_id(*(r[k] for k in ('platform', 'transport_profile', 'account_id', 'user_id'))) == self.key]
            if len(rows) != 1 or rows[0] != self.binding:
                raise ScopeDenied()
            from hermes_cli.friday_product_access import current_access, access_policy
            with authority(self.authorization_home):
                read_access = current_access if read_locked_access is None else read_locked_access
                access = read_access()['users'].get(self.key)
                accounts = access_policy()['accounts']
            if (not access or access['enabled'] is not True
                    or type(self.admission_generation) is not int or self.admission_generation < 1
                    or access.get('generation') != self.admission_generation):
                raise ScopeDenied()
            matches = [r for r in accounts if (r['platform'], r['transport_profile'], r['account_id']) == self.principal[:3]
                       and self.profile in r['runtime_profiles']]
            if len(matches) != 1:
                raise ScopeDenied()
            st = _private(self.home, directory=True)
            if (st.st_dev, st.st_ino) != self.directory_identity:
                raise ScopeDenied()
            _private(self.home / MARKER)
            marker = json.loads((self.home / MARKER).read_text(encoding="utf-8-sig"))
            expected = {'schema': 'friday.user-home.v1', 'principal': self.key,
                        'profile': self.profile, 'binding_sha256': _fingerprint(self.binding)}
            if 'onboarding_sha256' in marker:
                _private(self.home / ONBOARDING)
                expected['onboarding_sha256'] = hashlib.sha256((self.home / ONBOARDING).read_bytes()).hexdigest()
            if marker != expected:
                raise ScopeDenied()
            check_onboarding_home(self.authorization_home, self.home, self.binding)
            for name in ('memories', 'workspace'):
                _private(self.home / name, directory=True)
            for name in ('state.db', 'config.yaml', '.env', 'auth.json', 'SOUL.md'):
                if (self.home / name).exists() or (self.home / name).is_symlink():
                    _private(self.home / name)
            return self
        except Exception as cause:  # health: allow BLE001 -- Revoke on any authority failure; config/plugin exceptions may contain secrets.
            raise self._revoke(cause) from None

    @contextmanager
    def _retain_workspace_publication(self, *, cutoff, authorization_context):
        """Protect a synchronous Telegram publication using this admitted scope."""
        from hermes_cli.config import current_config_storage_cached, require_current_config_storage_cached
        from hermes_cli.friday_native_state import NativeCommitUncertain, RetainedStateTransaction
        from hermes_cli.friday_product_access import KEY, validate_access
        from hermes_cli.plugins_state import PluginState
        from hermes_constants import get_hermes_home

        if (type(self) is not UserScope or self.principal[0] != 'telegram'
                or _CURRENT.get() is not self or get_hermes_home() != self.home
                or type(authorization_context) is not Context):
            raise ScopeDenied()
        worker = (os.getpid(), current_thread())
        config_path = self.authorization_home / 'config.yaml'
        pending_error = None
        active = True
        with authority(self.authorization_home):
            try:
                config = authorization_context.run(current_config_storage_cached, config_path)
            except (OSError, ValueError):
                raise _ScopePrivacyUnavailable() from None

            try:
                with RetainedStateTransaction(
                    PluginState('friday_rework'), cutoff=cutoff, lock_deadline=None,
                    lock_budget=None, strict_existing=True,
                ) as transaction:
                    def read_locked_access():
                        return validate_access(transaction.data.get(KEY))

                    def check_config():
                        with require_current_config_storage_cached(config_path):
                            with authority(self.home):
                                self._check_access(read_locked_access)
                            if current_config_storage_cached(config_path) is not config:
                                raise self._revoke(_ScopePrivacyUnavailable())

                    def check():
                        if (not active or (os.getpid(), current_thread()) != worker
                                or _CURRENT.get() is not self or get_hermes_home() != self.home):
                            raise ScopeDenied()
                        with authority(self.authorization_home):
                            try:
                                transaction.check()
                                authorization_context.run(check_config)
                                transaction.check()
                            except TimeoutError:
                                raise _ScopeDeadlineExceeded() from None
                            except ScopeDenied:
                                raise
                            except Exception as cause:  # health: allow BLE001 -- Close on authority or storage drift.
                                raise self._revoke(cause) from None
                        return self

                    with authority(self.home):
                        try:
                            check()
                            yield check
                        except BaseException as cause:
                            # Let native close check its own custody instead of
                            # reporting an ordinary caller exception as a write.
                            pending_error = cause
                        finally:
                            active = False
            except Exception as cause:  # health: allow BLE001 -- Preserve scope's closed failure vocabulary.
                if pending_error is not None and not isinstance(pending_error, Exception):
                    raise pending_error from _ScopePrivacyUnavailable()
                primary = cause.primary if isinstance(cause, NativeCommitUncertain) else cause
                if isinstance(primary, TimeoutError):
                    raise _ScopeDeadlineExceeded() from None
                raise self._revoke(primary) from None
        if pending_error is not None:
            raise pending_error

    def _require_owner_identity(self, owner, ingress):
        self.check()
        expected = {'platform': self.principal[0], 'user_id': self.principal[3]}
        if any(owner.get(k) != v for k, v in expected.items()):
            raise ScopeDenied()
        message = ingress.get('message', {})
        if (ingress.get('platform') != self.principal[0]
                or ingress.get('transport_profile') != self.principal[1]
                or ingress.get('runtime_profile') != self.profile
                or ingress.get('source_profile') not in ('', self.profile)
                or message.get('bot_id') != self.principal[2]
                or any(message.get(k) != owner.get(k) for k in ('user_id', 'chat_id', 'thread_id'))):
            raise ScopeDenied()

    def require_owner(self, owner, ingress):
        """Ambient native call owner keeps the serialized source profile."""
        self._require_owner_identity(owner, ingress)
        if owner.get('profile') != ingress.get('source_profile'):
            raise ScopeDenied()

    def require_retained_owner(self, owner, ingress):
        """Association owner keeps runtime identity, independently of source.

        Native scoped_source accepts an unset source profile with an explicit
        RoutingIdentity. Its admitted receipt serializes that value as empty;
        neither that receipt nor the original association is relabelled here.
        """
        self._require_owner_identity(owner, ingress)
        if (owner.get('profile') != self.profile
                or owner.get('bot_id') != self.principal[2]):
            raise ScopeDenied()


def admit_source(source):
    """Called ONLY after the existing native principal authorization succeeded."""
    from gateway.session_identity import identity_of
    identity = identity_of(source)
    if identity is None:
        from hermes_constants import get_hermes_home
        if policy(get_hermes_home()) is not None:
            raise ScopeDenied()
        return
    active = policy(identity.authorization_home)
    if active is None:
        return
    global _ENGAGED
    _ENGAGED = True
    if identity.transport_inferred or not identity.multiplexed:
        raise ScopeDenied()
    from hermes_cli.friday_product_access import access_policy, current_access
    with authority(identity.authorization_home):
        accounts = access_policy()['accounts']
        admitted_access = current_access()['users']
    accounts = [r for r in accounts if r['platform'] == source.platform.value
                and r['transport_profile'] == identity.transport_profile]
    if len(accounts) != 1:
        raise ScopeDenied()
    principal = (source.platform.value, identity.transport_profile, accounts[0]['account_id'], text(source.user_id))
    access = admitted_access.get(principal_id(*principal))
    if (not access or access['enabled'] is not True
            or type(access.get('generation')) is not int or access['generation'] < 1):
        raise ScopeDenied()
    rows = [r for r in active['bindings'] if tuple(r[k] for k in
        ('platform', 'transport_profile', 'account_id', 'user_id')) == principal]
    if len(rows) != 1 or rows[0]['runtime_profile'] != identity.runtime_profile:
        raise ScopeDenied()
    # Caller-requested source.profile/home cannot grant a different native home.
    from hermes_constants import get_default_hermes_root
    root = get_default_hermes_root(home=identity.authorization_home)
    home = root / 'profiles' / identity.runtime_profile
    if identity.runtime_home != home or home.resolve() != home:
        raise ScopeDenied()
    previous = getattr(source, '_friday_user_scope', None)
    if isinstance(previous, UserScope):
        if (previous.principal != principal or previous.home != home
                or previous.binding != rows[0] or previous.authorization_home != identity.authorization_home):
            previous.revoked = True
            raise ScopeDenied()
        with authority(home):
            previous.check()
        return
    st = _private(home, directory=True)
    capability = UserScope(identity.authorization_home, home, identity.runtime_profile,
                           principal, dict(rows[0]), (st.st_dev, st.st_ino), access['generation'])
    with authority(home):
        capability.check()
    source._friday_user_scope = capability


@contextmanager
def scoped_source(source):
    """Enter after native profile routing, before prompt/history/tool readers."""
    from gateway.session_identity import identity_of
    identity = identity_of(source)
    from hermes_constants import get_hermes_home
    home = identity.authorization_home if identity is not None else get_hermes_home()
    if policy(home) is None:
        if _CURRENT.get() is not None:
            raise ScopeDenied()  # child cannot silently clear an inherited user
        yield
        return
    cap = getattr(source, '_friday_user_scope', None)
    if (not isinstance(cap, UserScope) or identity is None
            or cap.principal[0] != source.platform.value or cap.principal[3] != source.user_id
            or cap.profile != identity.runtime_profile or cap.home != identity.runtime_home
            or cap.authorization_home != identity.authorization_home
            or cap.principal[1] != identity.transport_profile
            or source.profile not in (None, '', cap.profile)
            or identity.transport_inferred or not identity.multiplexed):
        raise ScopeDenied()
    parent = _CURRENT.get()
    if parent is not None:
        if not _same_scope(parent, cap):
            raise ScopeDenied()
        parent.check()
    cap.check()
    token = _CURRENT.set(cap)
    source_token = _SOURCE.set(source)
    try:
        check_database(cap)
        yield cap
    finally:
        _SOURCE.reset(source_token)
        _CURRENT.reset(token)


@contextmanager
def native_source_scope(source, native):
    with native:
        with scoped_source(source) as cap:
            yield cap


@asynccontextmanager
async def async_native_source_scope(source, native):
    async with native:
        with scoped_source(source) as cap:
            yield cap


def current(required=False):
    cap = _CURRENT.get()
    if cap is not None:
        return cap.check()
    if required or _ENGAGED:
        raise ScopeDenied()
    return None


_ORDINARY_SLASH_COMMANDS = frozenset({
    'help', 'status', 'stop', 'cancel', 'new', 'reset', 'queue', 'memory', 'compress', 'room',
})


def admitted_slash_commands(source):
    """Return the command set of a currently admitted managed principal."""
    from gateway.session_identity import identity_of

    capability = getattr(source, '_friday_user_scope', None)
    identity = identity_of(source)
    if not isinstance(capability, UserScope) or identity is None:
        return frozenset()
    with authority(identity.runtime_home), scoped_source(source):
        capability.check()
        return _ORDINARY_SLASH_COMMANDS


def slash_allowed(source, command):
    """Native slash/quick/plugin dispatch keeps the same authenticated boundary."""
    if not command:
        return True
    try:
        from gateway.session_identity import identity_of
        from hermes_constants import get_hermes_home
        identity = identity_of(source)
        authorization_home = identity.authorization_home if identity is not None else get_hermes_home()
        if policy(authorization_home) is None:
            return not _ENGAGED
        return command in admitted_slash_commands(source)
    except Exception:  # health: allow BLE001 -- Slash admission fails closed without exposing policy or plugin secrets.
        return False


def check_context_path(path):
    cap = current()
    if cap is None:
        return
    check_database(cap)
    path = Path(path)
    if path != cap.home / 'SOUL.md' and not path.is_relative_to(cap.home / 'workspace'):
        raise ScopeDenied()
    if path.resolve() != path:
        raise ScopeDenied()
    if path.exists():
        _private(path)


def guard_tool(name, args, registry_scope=None, *, execution=True):
    if (name == 'read_file' and isinstance(args, dict)
            and (type(args.get('pdf_redaction_selectors', False)) is not bool
                 or type(args.get('recursive_zip', False)) is not bool)):
        raise ScopeDenied()
    from hermes_cli.friday_credential_admission import session_artifact_tool, ordinary_readonly_tool, CredentialDenied
    try:
        ordinary_readonly_tool(name,args)
        session_artifact_tool(name,args)
    except CredentialDenied:
        raise ScopeDenied() from None
    from agent.web_call_context import web_retry_refused
    # Opaque worker launches have no machine no-web declaration. Existing
    # result readback, safe tools, and native delegated work remain available.
    if execution and web_retry_refused() and name in BROWSER_TOOLS | {
            'web_search', 'web_extract', 'friday_work'}:
        raise ScopeDenied()
    cap = current()
    if cap is None:
        return
    if registry_scope is not None and str(registry_scope) != str(cap.home):
        raise ScopeDenied()
    check_database(cap)
    if name in {'tool_search', 'tool_describe'}:
        return  # catalog visibility is not permission to execute
    if name == 'tool_call':
        # Use the donor's actual normalizer for advertised/legacy/JSON forms.
        # Preflight the entire envelope before native expansion or dispatch.
        from tools.tool_search_validation import normalize_tool_call_entries, ToolCallArgumentError
        from tools.connectors.gateway.config import MAX_CALLS_PER_DISPATCH
        if not isinstance(args, dict):
            raise ScopeDenied()
        entries, error = normalize_tool_call_entries(args)
        if isinstance(error, ToolCallArgumentError):
            delegated = _DELEGATION.get()
            if delegated is not None:
                check_delegation(delegated)
            # A parseable forbidden sibling must keep the authority refusal even
            # when another entry is malformed. This preflight grants no effects.
            for attempted_name in error.tool_names:
                if attempted_name in BRIDGES:
                    raise ScopeDenied()
                guard_tool(attempted_name, {}, registry_scope, execution=False)
            raise ScopeArgumentError('tool_call', detail=error)
        if error or not 1 <= len(entries) <= MAX_CALLS_PER_DISPATCH:
            raise ScopeDenied()
        for entry in entries:
            if entry['name'] in BRIDGES:
                raise ScopeDenied()
            # Envelope preflight proves authority only; actual per-call dispatch
            # reads the native fence, so safe siblings are not rejected as a batch.
            guard_tool(entry['name'], entry['arguments'], registry_scope, execution=False)
        return
    if name not in cap.binding['tools']:
        raise ScopeDenied()
    if name in BROWSER_TOOLS:
        from hermes_cli.config import require_readable_config_before_write
        validate_browser_config(require_readable_config_before_write(cap.home / 'config.yaml'),
                                cap.binding['tools'], cap.principal[0])
        if browser_admission_error(cap.binding['tools']):
            raise ScopeDenied()
    delegated = _DELEGATION.get()
    if delegated is not None:
        check_delegation(delegated)
        if name not in delegated['tools']:
            raise ScopeDenied()


def check_memory(store=None):
    cap = current()
    retained = getattr(store, '_friday_user_scope', None) if store is not None else None
    if retained is not cap and (retained is not None or cap is not None):
        if not _same_scope(retained, cap):
            raise ScopeDenied()
        retained.check()
    if cap is not None:
        check_database(cap)
        for name in ('MEMORY.md', 'USER.md', 'MEMORY.md.lock', 'USER.md.lock'):
            path = cap.home / 'memories' / name
            if path.exists() or path.is_symlink():
                _private(path)


def capture_agent(agent):
    agent._friday_user_scope = current()
    agent._friday_delegation = _DELEGATION.get()
    if agent._friday_delegation is not None:
        check_delegation(agent._friday_delegation)


def check_retained_job(row):
    """Original association keeps its admission; a new event cannot adopt it.

    Administrative read-all and exact-owned stop are separate native paths.
    Ordinary legacy jobs without a retained generation require reconciliation.
    """
    binding = row['host']['binding']
    retained = binding.get('user_authority')
    cap = current()
    if cap is None:
        from hermes_constants import get_default_hermes_root
        home = Path(binding['runtime']['runtime_home'])
        if retained is not None or (home / MARKER).exists() or policy(get_default_hermes_root(home=home)) is not None:
            raise ScopeDenied()
        return
    owner = dict(row['owner'])
    # Native association owners keep platform in the original ingress binding;
    # ambient tool owners additionally have the platform field themselves.
    owner.setdefault('platform', binding['ingress']['platform'])
    cap.require_retained_owner(owner, binding['ingress'])
    if (Path(binding['runtime']['runtime_home']) != cap.home
            or retained != {'principal_id': cap.key, 'generation': cap.admission_generation}):
        raise ScopeDenied()


def check_agent(agent):
    cap = current()
    retained = getattr(agent, '_friday_user_scope', None)
    if retained is not cap:
        if not _same_scope(retained, cap):
            raise ScopeDenied()
        retained.check()
    if cap is not None:
        room_guard = getattr(agent, '_friday_room_guard', None)
        if room_guard is not None:
            if not callable(room_guard):
                raise ScopeDenied()
            room_guard()
        delegated = getattr(agent, '_friday_delegation', None)
        if delegated is not None:
            hard = getattr(agent, '_hard_interrupt_requested', None)
            if getattr(agent, '_interrupt_requested', False) or (hard is not None and hard.is_set()):
                delegated['cancelled'] = True
            check_delegation(delegated)
        check_database(cap)



def delegation_authority():
    """Nonsecret retained identity in the EXISTING native delegation record."""
    cap = current()
    if cap is None:
        return None
    value = {'principal': list(cap.principal), 'profile': cap.profile,
            'home': str(cap.home), 'authorization_home': str(cap.authorization_home),
            'binding_sha256': _fingerprint(cap.binding),
            'generation': cap.admission_generation}
    if cap.principal[0] == 'cli':
        from hermes_cli.friday_cli_principal import cli_session_authority
        value['native_cli'] = cli_session_authority(cap)
    return value


def delegation_visible(pin):
    """An ambient new grant cannot adopt an old or foreign delegation."""
    try:
        cap = current()
        if cap is None:
            from hermes_constants import get_hermes_home
            return pin is None and not (get_hermes_home() / MARKER).exists()
        return pin is not None and pin == delegation_authority()
    except ScopeDenied:
        return False


def check_delegation(delegated):
    import time
    if (not isinstance(delegated, dict)
            or not delegation_visible(delegated.get('authority'))):
        raise ScopeDenied()
    if delegated.get('cancelled') is True:
        raise _ScopeCancelled()
    parent = delegated['parent']
    check_agent(parent)
    hard = getattr(parent, '_hard_interrupt_requested', None)
    if (getattr(parent, '_interrupt_requested', False)
            or (hard is not None and hard.is_set())):
        delegated['cancelled'] = True
        raise _ScopeCancelled()
    deadline = delegated['deadline']
    if deadline is not None and time.monotonic() >= deadline:
        raise _ScopeDeadlineExceeded()


@contextmanager
def child_construction(parent, runtime):
    """Bind identity and original budget BEFORE child DB/client construction."""
    cap = current()
    if cap is None:
        yield {}
        return
    check_agent(parent)
    from tools.delegate_tool_toolsets import DELEGATE_BLOCKED_TOOLS
    from hermes_cli.friday_credential_admission import route_inputs, runtime_checked
    route = route_inputs(
        runtime.get('provider'), runtime.get('base_url'), runtime.get('api_key'), runtime.get('model'))
    runtime_checked(runtime, route)  # actual three-value route + checked local key/transport
    if (runtime.get('fallback_model')
            or runtime.get('acp_command') or runtime.get('acp_args')
            or runtime.get('command') or runtime.get('args')
            or getattr(parent, '_user_id', None) != cap.principal[3]
            or not getattr(parent, 'session_id', None)
            or Path(getattr(getattr(parent, '_session_db', None), 'db_path', '')) != cap.home / 'state.db'):
        raise ScopeDenied()
    # The direct-endpoint resolver may retain only the generic custom type.
    # Preserve the named identity of the exact route already checked above;
    # this does not change its endpoint, model, key, transport or authority.
    runtime['requested_provider'] = route[0]
    names = set(getattr(parent, 'valid_tool_names', ()))
    tools = frozenset((names & set(cap.binding['tools'])) - set(DELEGATE_BLOCKED_TOOLS))
    delegated = {'parent': parent, 'authority': delegation_authority(), 'tools': tools,
                 # A delegated task shares the parent's original web capability;
                 # a fresh child turn must not bypass its native failure fence.
                 'web_turn': getattr(parent, '_web_turn', None),
                 'deadline': getattr(parent, '_web_run_deadline', None),
                 'started_at': getattr(parent, '_run_budget_started_at', None),
                 'iteration_budget': getattr(parent, 'iteration_budget', None), 'cancelled': False}
    if getattr(parent, 'run_budget_seconds', None) and (
            delegated['deadline'] is None or delegated['started_at'] is None):
        raise ScopeDenied()
    check_delegation(delegated)
    token = _DELEGATION.set(delegated)
    try:
        identity = {k: getattr(parent, '_' + k, None) for k in
                    ('user_id', 'user_id_alt', 'user_name', 'chat_id', 'chat_name', 'chat_type', 'thread_id')}
        if delegated['iteration_budget'] is None:
            raise ScopeDenied()
        identity.update(iteration_budget=delegated['iteration_budget'],
                        run_budget_seconds=getattr(parent, 'run_budget_seconds', None))
        yield identity
    finally:
        _DELEGATION.reset(token)


@contextmanager
def delegated_agent(agent):
    check_agent(agent)
    delegated = getattr(agent, '_friday_delegation', None)
    if delegated is None:
        check_agent(agent)
        yield
        return
    check_delegation(delegated)
    token = _DELEGATION.set(delegated)
    try:
        yield
    finally:
        _DELEGATION.reset(token)


def restrict_child_tools(child):
    check_agent(child)
    delegated = getattr(child, '_friday_delegation', None)
    if delegated is None:
        return
    check_delegation(delegated)
    allowed = delegated['tools'] | BRIDGES
    child.tools = [row for row in child.tools if row.get('function', {}).get('name') in allowed]
    child.valid_tool_names = {row['function']['name'] for row in child.tools}


def delegation_session_origin(agent, raw):
    cap = current()
    if cap is None:
        return raw
    check_agent(agent)
    if getattr(agent, '_user_id', None) != cap.principal[3]:
        raise ScopeDenied()
    origin = json.loads(raw or '{}')
    origin['friday_account_origin'] = {'schema': 'friday.account_origin.v1',
        'platform': cap.principal[0], 'transport_profile': cap.principal[1], 'account_id': cap.principal[2]}
    if getattr(agent, '_friday_delegation', None) is not None:
        origin['friday_delegation_authority'] = delegation_authority()
    if cap.principal[0] == 'cli':
        from hermes_cli.friday_cli_principal import cli_session_authority
        origin['friday_cli_authority'] = cli_session_authority(cap)
    origin['platform'] = cap.principal[0]
    origin['profile'] = cap.profile
    return json.dumps(origin)


def check_search(profile=None, session_id=None, db=None):
    cap = current()
    if cap is None:
        return
    if profile not in (None, '', cap.profile):
        raise ScopeDenied()
    if isinstance(session_id, str) and '/' in session_id:
        prefix, _, identifier = session_id.partition('/')
        if prefix != cap.profile or not identifier or '/' in identifier:
            raise ScopeDenied()
    # A caller-supplied DB cannot substitute a sibling/administrative store.
    if db is not None and Path(db.db_path) != cap.home / 'state.db':
        raise ScopeDenied()
    check_database(cap)


def check_database(cap=None):
    """Refuse legacy/unproved/mixed stores before transcript/preview/FTS bytes.

    Native account origin stays authoritative and unchanged. This is an
    integrity check, not migration or permission from a guessed current route.
    """
    cap = current() if cap is None else cap.check()
    if cap is None or not (cap.home / 'state.db').exists():
        return
    import sqlite3
    path = cap.home / 'state.db'
    _private(path)
    connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=0.2)
    try:
        connection.execute('PRAGMA query_only=ON')
        _check_database_rows(cap, connection)
    except (ScopeDenied, sqlite3.Error, ValueError, TypeError, AttributeError) as cause:
        raise cap._revoke(cause) from None
    finally:
        connection.close()



def _check_database_rows(cap, connection):
    """Validate native session ownership on a caller-pinned read transaction."""
    try:
        rows = connection.execute('SELECT user_id, origin_json, profile_name FROM sessions LIMIT 10001').fetchall()
        if len(rows) > 10000:
            raise ScopeDenied()  # integrity inspection bound, never skip later rows
        for user, raw, profile in rows:
            origin = json.loads(raw or '{}')
            if cap.principal[0] == 'cli':
                from hermes_cli.friday_cli_principal import cli_session_authority
                if origin.get('friday_cli_authority') != cli_session_authority(cap):
                    raise ScopeDenied()
            account = origin.get('friday_account_origin')
            if (str(user) != cap.principal[3] or profile != cap.profile
                    or account != {'schema': 'friday.account_origin.v1', 'platform': cap.principal[0],
                                   'transport_profile': cap.principal[1], 'account_id': cap.principal[2]}):
                raise ScopeDenied()
    except (ScopeDenied, ValueError, TypeError, AttributeError) as cause:
        raise cap._revoke(cause) from None


def provision_new_home(authorization_home, binding, native_config, *, publish=True, verify=None):
    """Operator-only preparation primitive; never called by a model/tool.

    No clone/import. Native profile name must be declared by protected policy;
    only explicit non-secret model/tool settings, no plugin/code/context import.
    """
    _owner_uid()  # Refuse unsupported hosts before creating any profile state.
    root = Path(authorization_home)
    active = policy(root)
    if active is None or binding not in active['bindings'] or not isinstance(native_config, dict):
        raise ScopeDenied()
    if not set(native_config) <= {'model', 'toolsets', 'max_iterations'}:
        raise ScopeDenied()
    model = native_config.get('model', {})
    if not isinstance(model, dict) or not set(model) <= {'default', 'base_url', 'provider'}:
        raise ScopeDenied()
    if model:
        from urllib.parse import urlsplit
        import ipaddress
        try:
            endpoint = urlsplit(model['base_url'])
            address = ipaddress.ip_address(endpoint.hostname)
            networks = [ipaddress.ip_network(n) for n in ('127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '::1/128')]
            if (not any(address in n for n in networks) or endpoint.scheme not in {'http', 'https'}
                    or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment
                    or endpoint.path.rstrip('/') != '/v1' or model.get('provider') != 'custom'):
                raise ScopeDenied()
        except (KeyError, ValueError, TypeError):
            raise ScopeDenied() from None
    # Exact current config is an operator input, not copied from another profile.
    from hermes_constants import get_default_hermes_root
    home = get_default_hermes_root(home=root) / 'profiles' / binding['runtime_profile']
    home.parent.mkdir(mode=0o700, exist_ok=True)
    if home.parent.resolve() != home.parent:
        raise ScopeDenied()
    home.mkdir(mode=0o700)  # EEXIST refuses owner/legacy profile adoption
    try:
        for name in ('memories', 'workspace'):
            (home / name).mkdir(mode=0o700)
        marker = {'schema': 'friday.user-home.v1',
                  'principal': principal_id(*(binding[k] for k in ('platform', 'transport_profile', 'account_id', 'user_id'))),
                  'profile': binding['runtime_profile'], 'binding_sha256': _fingerprint(binding)}
        from hermes_cli.config import atomic_config_write, config_write_transaction
        with authority(home), config_write_transaction(home / 'config.yaml'):
            # Onboarding retains its existing verified operator across this
            # first native write too; callers cannot skip the actual lock wait.
            if verify is not None: verify()
            atomic_config_write(home / 'config.yaml', native_config)
        files = [(MARKER, marker)] if publish else []
        for name, value in files:
            fd = os.open(home / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(value, f); f.write('\n'); f.flush(); os.fsync(f.fileno())
    except (OSError, ValueError, TypeError):
        # An incomplete home remains unaccepted; never erase uncertain user data.
        raise ScopeDenied() from None
    return home


def scoped_file(name, args, *, task_id="default", _native_odt=None):
    """Existing native file tool entrypoint, confined descriptor operations.

    ShellFileOperations cannot confine arbitrary shell reads. Product text I/O
    uses the same tool names but a descriptor-only local backend; complex native
    file/shell operations stay explicitly unaccepted until sandbox composition.
    """
    from hermes_cli.friday_credential_admission import session_artifact_file, ordinary_readonly_file, CredentialDenied
    from tools.binary_extensions import UNSUPPORTED_CONTAINER_EXTENSIONS
    if _native_odt is not None:
        from hermes_cli.friday_protected_odt import _Invocation
        if type(_native_odt) is not _Invocation:
            raise ScopeDenied()
        _native_odt.check_tool(current(required=True), name, args)
    png_table_headings = args.get('png_table_headings', False) if name == 'read_file' else False
    pdf_redaction_selectors = args.get('pdf_redaction_selectors', False) if name == 'read_file' else False
    recursive_zip = args.get('recursive_zip', False) if name == 'read_file' else False
    if any(type(value) is not bool for value in (png_table_headings, pdf_redaction_selectors, recursive_zip)):
        raise ScopeDenied()
    try:
        if _native_odt is not None:
            artifact = None
        elif png_table_headings or pdf_redaction_selectors or recursive_zip:
            from hermes_cli.friday_credential_admission import ordinary_readonly_tool, session_artifact_tool
            if ordinary_readonly_tool(name,args) or session_artifact_tool(name,args):
                raise ScopeDenied()
            artifact = None
        else:
            artifact = ordinary_readonly_file(name,args)
            if artifact is None:
                artifact = session_artifact_file(name,args) if current() is None else None
    except (CredentialDenied,OSError,ValueError):
        raise ScopeDenied() from None
    if artifact is not None:
        return artifact
    cap = current()
    if cap is None:
        return None
    guard_tool(name, args)
    raw = args.get('path')
    if not isinstance(raw, str) or not raw or '\x00' in raw:
        raise ScopeDenied()
    root = cap.home / 'workspace'
    path = Path(raw)
    if path.is_absolute():
        try:
            path = path.relative_to(root)
        except ValueError:
            raise ScopeDenied() from None
    parts = path.parts
    if not parts or any(p in ('.', '..') or p.startswith('.') for p in parts):
        raise ScopeDenied()
    fd = _workspace_directory(cap)
    try:
        for component in parts[:-1]:
            next_fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd); fd = next_fd
            st = os.fstat(fd)
            if st.st_uid != _owner_uid() or st.st_mode & 0o077:
                raise ScopeDenied()
        cap.check()
        if name == 'read_file':
            # Only absence of the final name under a pinned, authorized parent
            # is actionable. Parent, link, ownership and policy failures keep
            # the generic refusal; never resolve a basename to another upload.
            pagination = (args.get('offset', 1), args.get('limit', 2000), args.get('char_offset', 0))
            if recursive_zip and (
                    path.suffix.lower() != '.zip' or png_table_headings or pdf_redaction_selectors
                    or args.get('archive_parts') is not None or args.get('password') is not None
                    or args.get('pdf_signatures', False) is not False
                    or args.get('pdf_form_fields', False) is not False
                    or any(type(value) is not int for value in pagination)
                    or not 1 <= pagination[0] <= 1000000 or not 1 <= pagination[1] <= 2000
                    or pagination[2] != 0):
                raise ScopeDenied()
            if pdf_redaction_selectors:
                if (path.suffix.lower() != '.pdf' or png_table_headings
                        or any(type(value) is not int for value in pagination)
                        or pagination != (1, 2000, 0)
                        or args.get('archive_parts') is not None
                        or args.get('password') is not None
                        or args.get('pdf_signatures', False) is not False
                        or args.get('pdf_form_fields', False) is not False):
                    raise ScopeDenied()
                from hermes_cli.friday_workspace_pdf_redact import read_selectors
                return read_selectors(cap, path.as_posix())
            if png_table_headings:
                from hermes_cli.friday_workspace_raster import RULED_IMAGE_SUFFIXES, read_ruled_headings
                if (path.suffix.lower() not in RULED_IMAGE_SUFFIXES
                        or any(type(value) is not int for value in pagination)
                        or pagination != (1, 2000, 0)
                        or args.get('archive_parts') is not None
                        or args.get('password') is not None
                        or args.get('pdf_signatures', False) is not False
                        or args.get('pdf_form_fields', False) is not False):
                    raise ScopeDenied()
                return read_ruled_headings(cap, path.as_posix())
            if (all(type(value) is int for value in pagination)
                    and 1 <= pagination[0] <= 1000000 and 1 <= pagination[1] <= 2000
                    and 0 <= pagination[2] <= 1000000):
                try:
                    os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    from hermes_cli.friday_workspace_docx import _check_parent
                    _check_parent(cap, fd, path.as_posix())
                    return json.dumps({'success': False, 'error': 'file_not_found',
                        'scope': 'own_user_workspace',
                        'hint': 'The requested path does not exist in your own workspace. '
                        'For a previous upload, recover its exact saved path from conversation '
                        'history with session_search if available, then read that path. '
                        'Do not infer that the retained original is absent or substitute a '
                        'different document from matching extracted text. '
                        'If the source cannot be identified, ask for clarification.'})
            if recursive_zip:
                from hermes_cli.friday_workspace_zip import read_archive
                return read_archive(cap, path.as_posix(), offset=pagination[0],
                                    limit=pagination[1], recursive_zip=True)
            if path.suffix.lower() == '.one':
                if (args.get('archive_parts') is not None or args.get('pdf_signatures', False)
                        or args.get('pdf_form_fields', False)):
                    raise ScopeDenied()
                from hermes_cli.friday_workspace_onenote import read_section
                return read_section(cap, path.as_posix(), offset=args.get('offset', 1),
                                    limit=args.get('limit', 2000), char_offset=args.get('char_offset', 0),
                                    password=args.get('password'))
            if path.suffix.lower() in UNSUPPORTED_CONTAINER_EXTENSIONS:
                return json.dumps({'success': False, 'error': 'document_format_unsupported',
                    'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                    'hint': 'This native container has no supported reader yet; its bytes are not interpreted as plain text.'})
            archive_parts = args.get('archive_parts')
            from hermes_cli.friday_workspace_7z_parts import is_split_path
            if archive_parts is not None and not is_split_path(path.as_posix()):
                raise ScopeDenied()
            if type(args.get('pdf_signatures', False)) is not bool:
                raise ScopeDenied()
            if args.get('pdf_signatures', False):
                if (args.get('pdf_form_fields', False) is not False or args.get('password') is not None
                        or path.suffix.lower() != '.pdf' or pagination != (1, 2000, 0)):
                    raise ScopeDenied()
                from hermes_cli.friday_workspace_pdf_signatures import read_signatures
                return read_signatures(cap, path.as_posix())
            if type(args.get('pdf_form_fields', False)) is not bool:
                raise ScopeDenied()
            if args.get('pdf_form_fields', False):
                if (args.get('password') is not None or path.suffix.lower() != '.pdf'
                        or pagination != (1, 2000, 0)):
                    raise ScopeDenied()
                from hermes_cli.friday_workspace_pdf_form import read_fields
                return read_fields(cap, path.as_posix())
            from hermes_cli import friday_workspace_revision as revision
            if is_split_path(path.as_posix()) or path.suffix.lower() in {'.zip', '.7z', '.rar', '.lzh', '.lha', '.cab', '.arj', '.gz', '.bz2', '.xz', '.zst'} or path.name.lower().endswith(('.tar', '.tar.gz', '.tgz', '.tar.bz2', '.tbz2', '.tar.xz', '.txz', '.tar.zst', '.tzst')):
                from hermes_cli.friday_workspace_zip import read_archive
                return read_archive(cap, path.as_posix(), offset=args.get('offset', 1),
                                    limit=args.get('limit', 2000), char_offset=args.get('char_offset', 0),
                                    password=args.get('password'), parts=archive_parts)
            from tools.scoped_ooxml_password import FORMATS as OOXML_PASSWORD_FORMATS
            if (args.get('password') is not None
                    and path.suffix.lower() not in ('.pdf','.odt','.ott','.ods','.ots','.odp','.otp')
                    and path.suffix.lower().lstrip('.') not in OOXML_PASSWORD_FORMATS):
                raise ScopeDenied()
            if path.suffix.lower() in {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp', '.bmp', '.gif', '.heic', '.heif'}:
                from hermes_cli.friday_workspace_raster import read_image
                return read_image(cap, path.as_posix(), offset=args.get('offset', 1),
                                  limit=args.get('limit', 2000), char_offset=args.get('char_offset', 0))
            if path.suffix.lower() in {'.vss'}:
                return json.dumps({'success': False, 'error': 'document_extraction_failed',
                    'format': path.suffix.lower().lstrip('.'), 'reason': 'unsupported_proprietary_diagram',
                    'hint': 'Export to genuine ODG/OTG/FODG for bounded declared-connector reading; Legacy/binary Visio formats are unsupported.'})
            document_format = path.suffix.lower().lstrip('.') if path.suffix.lower() in {'.mpp', '.mpt', '.djvu', '.djv', '.wpd', '.wps', '.pages', '.numbers', '.key', '.msg', '.pub', '.vsdx', '.vstx', '.vsd', '.vst', '.vdx', '.vsdm', '.vstm', '.vss', '.vssx', '.vssm', '.svg', '.mhtml', '.mht', '.eml', '.ics', '.vcf', '.doc', '.dot', '.xls', '.xlsb', '.mdb', '.accdb', '.xlt', '.sxw', '.stw', '.sxc', '.stc', '.sxi', '.sti', '.dbf', '.dif', '.slk', '.xps', '.oxps', '.epub', '.fb2', '.abw', '.docx', '.dotx', '.docm', '.dotm', '.odt', '.ott', '.fodt', '.odm', '.odf', '.ods', '.ots', '.fods', '.rtf', '.pdf', '.xlsx', '.xltx', '.xlsm', '.xltm', '.ppt', '.pot', '.pps', '.pptx', '.potx', '.ppsx', '.pptm', '.potm', '.ppsm', '.odp', '.otp', '.fodp', '.odg', '.otg', '.fodg', '.odb'} else None
            extraction_metadata = None
            encryption_metadata = None
            non_utf8_html = False
            source_sha256 = None
            fb2_locations = None
            xlsx_call = None
            def misnamed_office_zip(data, claimed_format, checkpoint):
                from tools.read_extract import extract_scoped_document_bytes, ScopedExtractionError

                actual_format = 'docx'
                checkpoint()
                try:
                    text = extract_scoped_document_bytes(data, actual_format,
                                                         checkpoint=lambda: revision.check(cap))
                except ScopedExtractionError as word_error:
                    # A DOCX type mismatch alone can mean a different ZIP-based
                    # Office profile. Malformed or over-limit ZIPs still refuse here.
                    if word_error.code == 'profile_content_type_mismatch':
                        checkpoint()
                        try:
                            text = extract_scoped_document_bytes(data, 'xlsx',
                                                                 checkpoint=lambda: revision.check(cap))
                        except ScopedExtractionError:
                            text = None
                        else:
                            actual_format = 'xlsx'
                    else:
                        text = None
                    if text is None:
                        checkpoint()
                        return None, json.dumps({'success': False,
                            'error': 'document_extraction_failed', 'claimed_format': claimed_format,
                            'actual_format': 'UNDETERMINED', 'container_signature': 'zip',
                            'reason': word_error.code, 'structure_validation': 'DOCX_PROFILE_NOT_VALIDATED',
                            'effect_disposition': 'none',
                            'hint': 'The ZIP signature is not proof of a DOCX or PDF document. '
                            'The bounded native DOCX validator refused these bytes; other ZIP profiles '
                            'are not identified by this probe. The source is unchanged.'})
                checkpoint()
                metadata = dict(text.extraction_metadata)
                category = 'text' if actual_format == 'docx' else 'cells'
                metadata['format_validation'] = {
                    'claimed_format': claimed_format, 'actual_format': actual_format,
                    'filename_extension': path.suffix.lower(), 'filename_mismatch': True,
                    'structure_validation': f'SUPPORTED_{actual_format.upper()}_PROFILE_VALIDATED',
                    'scope': f'bounded_native_package_and_inert_stored_{category}_only',
                    'source_unchanged': True,
                    'notice': f'The stored filename does not match the validated {actual_format.upper()} structure. '
                    'No source rename or repair was performed; images, layout and application '
                    'rendering remain unverified.'}
                return (text, metadata, actual_format), None
            if document_format:
                from tools.read_extract import extract_scoped_document_bytes, ScopedExtractionError
                identity_required = document_format in OOXML_PASSWORD_FORMATS or document_format in ('mpp','mpt','mdb','accdb','djvu','djv','wpd','wps','pages','numbers','key','xps','oxps','dbf','dif','slk','sxw','stw','sxc','stc','sxi','sti','fb2','abw','odm','odf','pdf','odt','ott','ods','ots','odp','otp','odb','msg','pub','eml','ics','vcf')
                if document_format == 'xlsx':
                    from tools.scoped_xlsx_turn import start_selected_xlsx_read
                    xlsx_call = start_selected_xlsx_read(cap, path.as_posix(), task_id, pagination)
                    identity_required |= xlsx_call is not None
                document_snapshot = workspace_document(str(root / path), max_bytes=1000000,
                                                       with_identity=identity_required)
                data = document_snapshot[0]
                if _native_odt is not None:
                    _native_odt.check_source(document_snapshot)

                def check_document():
                    revision.check(cap)
                    if identity_required:
                        observed = workspace_document(str(root / path), max_bytes=1000000,
                                                      with_identity=True)
                        if observed != document_snapshot:
                            raise ScopeDenied()
                    if _native_odt is not None:
                        _native_odt.checkpoint(cap)
                if document_format in ('mdb', 'accdb', 'wpd', 'wps', 'pages', 'numbers', 'key', 'fb2', 'abw', 'docx', 'dotx', 'odm','odf','pdf', 'odt', 'ott', 'fodt', 'odb'):
                    source_sha256 = hashlib.sha256(data).hexdigest()
                revision.check(cap)
                if document_format == 'pdf' and data.startswith(b'PK\x03\x04'):
                    probed, refusal = misnamed_office_zip(data, 'pdf', check_document)
                    if refusal is not None:
                        return refusal
                    text, extraction_metadata, document_format = probed
                else:
                    try:
                        extraction_data = data
                        if document_format == 'pdf':
                            from tools.scoped_pdf_password import prepare_read, PDFReadError
                            try:
                                extraction_data, encryption_metadata = prepare_read(cap, data, args.get('password'))
                            except PDFReadError as error:
                                revision.check(cap)
                                return json.dumps({'success': False, 'error': 'document_extraction_failed',
                                                   'format': 'pdf', 'reason': str(error)})
                            check_document()
                        if document_format in ('odt','ott','ods','ots','odp','otp'):
                            from tools.scoped_odf_password import prepare_read as prepare_odf, ODFPasswordError
                            try:
                                if _native_odt is None:
                                    extraction_data, encryption_metadata = prepare_odf(
                                        data, document_format, args.get('password'), checkpoint=lambda: revision.check(cap))
                                else:
                                    extraction_data, encryption_metadata = _native_odt.decrypt_odt(
                                        cap, data, document_format)
                                    if encryption_metadata.get('encrypted') is not True:
                                        from hermes_cli.friday_protected_odt import IntakeRefused
                                        raise IntakeRefused('odt_encryption_required')
                            except ODFPasswordError as error:
                                revision.check(cap)
                                return json.dumps({'success': False, 'error': 'document_extraction_failed', 'format': document_format, 'reason': str(error)})
                            check_document()
                        elif document_format in OOXML_PASSWORD_FORMATS:
                            from tools.scoped_ooxml_password import prepare_read, OOXMLPasswordError
                            try:
                                extraction_data, encryption_metadata = prepare_read(
                                    data, document_format, args.get('password'), checkpoint=check_document)
                            except OOXMLPasswordError as error:
                                check_document()
                                return json.dumps({'success': False, 'error': 'document_extraction_failed',
                                                   'format': document_format, 'reason': error.code})
                            check_document()
                        text = extract_scoped_document_bytes(extraction_data, document_format,
                                                             checkpoint=check_document if document_format in ('mpp','mpt','djvu','djv') else lambda: revision.check(cap))
                        # Authored by the trusted extractor; preserve on every page.
                        extraction_metadata = getattr(text, 'extraction_metadata', None)
                    except ScopedExtractionError as exc:
                        revision.check(cap)
                        failure = {'success': False, 'error': 'document_extraction_failed',
                                   'format': document_format, 'reason': exc.code}
                        if document_format == 'docx' and exc.code == 'malformed_package':
                            # The suffix selected this reader; its refusal is not
                            # evidence that the bytes form a valid DOCX package.
                            failure['format_validation'] = {
                                'claimed_format': 'docx', 'actual_format': 'UNDETERMINED',
                                'filename_extension': path.suffix.lower(),
                                'format_selection': 'filename_extension',
                                'structure_validation': 'DOCX_PROFILE_NOT_VALIDATED',
                                'notice': 'The filename extension selected the DOCX reader. '
                                'The bounded native reader refused the malformed package; '
                                'its actual format was not established. No document text '
                                'was returned.'}
                        elif document_format == 'xlsx' and exc.code in (
                                'invalid_spreadsheet_package', 'malformed_or_required_part_limit'):
                            failure['format_validation'] = {
                                'claimed_format': 'xlsx', 'actual_format': 'UNDETERMINED',
                                'filename_extension': path.suffix.lower(),
                                'format_selection': 'filename_extension',
                                'structure_validation': 'XLSX_PROFILE_NOT_VALIDATED',
                                'notice': 'The filename selected the XLSX reader. The bounded reader '
                                'refused the package and returned no workbook data.'}
                        return json.dumps(failure)
                check_document()
                if document_format == 'fb2':
                    fb2_locations = text.fb2_locations
                lines = text.splitlines()
            else:
                data, version = revision.snapshot(fd, parts[-1], require_utf8=False)
                cap.check()
                utf8_text = None
                if path.suffix.lower() in ('.html', '.htm'):
                    from hermes_cli.friday_html_encoding import read_dispatch
                    state, legacy_html = read_dispatch(data, path.suffix.lower())
                    if state == 'legacy':
                        try:
                            utf8_text = data.decode(legacy_html.codec)
                            non_utf8_html = True
                        except UnicodeError:
                            utf8_text = None
                    elif state == 'utf8':
                        try:
                            utf8_text = data.decode('utf-8')
                        except UnicodeDecodeError:
                            utf8_text = None
                    else:
                        utf8_text = None  # typed legacy ambiguity: refuse, do not UTF-8 fallback
                else:
                    try:
                        utf8_text = data.decode('utf-8')
                    except UnicodeDecodeError:
                        utf8_text = None
                # Every supported stored/deflated ZIP local header has a NUL
                # compression-method high byte. A literal UTF-8 PK marker alone
                # does not establish a container or justify rejecting text.
                if (data.startswith(b'PK\x03\x04')
                        and (utf8_text is None or '\x00' in utf8_text)):
                    def check_document():
                        revision.check(cap)
                        observed = revision.snapshot(fd, parts[-1], require_utf8=False)
                        if observed != (data, version):
                            raise ScopeDenied()
                    probed, refusal = misnamed_office_zip(data, path.suffix.lower().lstrip('.') or 'none',
                                                     check_document)
                    if refusal is not None:
                        return refusal
                    text, extraction_metadata, document_format = probed
                    source_sha256 = hashlib.sha256(data).hexdigest()
                    check_document()
                    lines = text.splitlines()
                else:
                    if utf8_text is None:
                        revision.check(cap)
                        return json.dumps({'success': False, 'error': 'file_content_not_text',
                            'reason': 'binary_or_non_utf8', 'scope': 'own_user_workspace',
                            'path': path.as_posix(), 'effect_disposition': 'none',
                            'structure_validation': 'NOT_PARSED',
                            'hint': 'The file bytes are not UTF-8 text and no supported DOCX '
                            'profile was selected. Its structure is unverified. The source is '
                            'unchanged; do not silently rename, repair or execute it.'})
                    lines = utf8_text.splitlines()
            starts=[]; cursor=1
            for line in lines:
                starts.append(cursor); cursor += len(line)+1
            total_units=max(1,cursor-1)
            seen=[]
            def record_read(rendered):
                if document_format:
                    if _native_odt is None:
                        check_document()
                    return  # Extracted text never grants raw binary overwrite coverage.
                if non_utf8_html:
                    return  # Non-UTF-8 display text does not grant raw UTF-8 write coverage.
                revision.note_read(cap,task_id,path.as_posix(),version,
                                   seen if lines else [(1,1)],total_units,rendered)

            offset = args.get('offset', 1); limit = args.get('limit', 2000)
            if type(offset) is not int or type(limit) is not int or not 1 <= offset <= 1000000 or not 1 <= limit <= 2000:
                raise ScopeDenied()
            from agent.bounded_context import bounded_tool_result_budget, serialized_bytes
            budget = 100000 if _native_odt is not None else bounded_tool_result_budget()
            if document_format and budget is None:
                budget = 100000
            char_offset = args.get('char_offset', 0)
            if type(char_offset) is not int or not 0 <= char_offset <= 1000000:
                raise ScopeDenied()
            if budget is not None:
                if offset <= len(lines) and char_offset > len(lines[offset-1]):
                    raise ScopeDenied()
                result = {'success': True, 'content': '', 'total_lines': len(lines),
                          'path': path.as_posix(), 'scope': 'own_user_workspace',
                          'partial': offset <= len(lines), 'next_offset': offset,
                          'next_char_offset': char_offset,
                          'source_sha256': hashlib.sha256(data).hexdigest()}
                if non_utf8_html:
                    result['text_encoding'] = 'windows-1251'
                if document_format:
                    result.update(extracted_document=True, format=document_format,
                                  source_sha256=hashlib.sha256(data).hexdigest(),
                                  coverage='text_only; images_and_layout_not_covered')
                    if document_format == 'pdf':
                        result['signature_validation'] = 'NOT_CRYPTOGRAPHICALLY_VERIFIED'
                    if source_sha256 is not None:
                        result['source_sha256'] = source_sha256
                    if encryption_metadata is not None:
                        result['encryption'] = encryption_metadata
                    if extraction_metadata is not None:
                        result.update(extraction=extraction_metadata,
                                      coverage=extraction_metadata['coverage'])
                encode = lambda payload=result: json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
                include_table_structure = (document_format in ('mhtml', 'mht')
                                           and 'table_structure' in result.get('extraction', {}))
                if include_table_structure:
                    # Optional table locators must leave room for ordinary text
                    # pagination under the caller's existing inline budget.
                    first_unit = dict(result)
                    if offset <= len(lines):
                        line = lines[offset - 1]
                        more = char_offset + 1 < len(line)
                        first_unit.update(content=f'{offset}: {line[char_offset:char_offset + 1]}',
                                          partial=more or offset < len(lines),
                                          next_offset=offset if more else offset + 1,
                                          next_char_offset=char_offset + 1 if more else 0)
                    if max(serialized_bytes(encode()), serialized_bytes(encode(first_unit))) > budget:
                        extraction = dict(result['extraction'])
                        del extraction['table_structure']
                        result['extraction'] = extraction
                        include_table_structure = False
                if serialized_bytes(encode()) > budget:
                    if document_format: check_document()
                    return json.dumps({'success': False, 'error': 'capacity: file metadata exceeds inline budget'})
                for n in range(offset-1, min(len(lines), offset-1+limit)):
                    start = char_offset if n == offset-1 else 0
                    text = lines[n][start:]
                    prefix = ('\n' if result['content'] else '') + f'{n+1}: '
                    prior = result['content']
                    location = fb2_locations.get(n+1) if fb2_locations and start == 0 else None
                    if location is not None:
                        # Keep the complete FB2 line and selector together when they
                        # fit. A tight page can fall back to the original text path.
                        result.update(content=prior+prefix+text, partial=n+1 != len(lines),
                                      next_offset=n+2, next_char_offset=0)
                        locations = result.setdefault('fb2_locations', [])
                        locations.append(location)
                        if serialized_bytes(encode()) <= budget:
                            continue
                        locations.pop()
                        if not locations:
                            del result['fb2_locations']
                        result.update(content=prior, partial=True, next_offset=n+1, next_char_offset=start)
                        if prior:
                            break
                    low, high = 0, len(text)
                    if include_table_structure:
                        # A completed line resets the character offset and has
                        # a different byte cost than the final partial trial.
                        result.update(content=prior+prefix+text, partial=n+1 != len(lines),
                                      next_offset=n+2, next_char_offset=0)
                        if serialized_bytes(encode()) <= budget:
                            low = high
                        else:
                            high = max(0, high - 1)
                    while low < high:
                        mid = (low + high + 1) // 2
                        result.update(content=prior+prefix+text[:mid], partial=True,
                                      next_offset=n+1, next_char_offset=start+mid)
                        if serialized_bytes(encode()) <= budget:
                            low = mid
                        else:
                            high = mid-1
                    complete = low == len(text)
                    result.update(content=prior+prefix+text[:low],
                                  next_offset=n+2 if complete else n+1,
                                  next_char_offset=0 if complete else start+low,
                                  partial=not (complete and n+1 == len(lines)))
                    if serialized_bytes(encode()) > budget or (not complete and low == 0):
                        result.update(content=prior, partial=True, next_offset=n+1, next_char_offset=start)
                        if not prior:
                            if document_format: check_document()
                            return json.dumps({'success': False, 'error': 'capacity: no text character fits'})
                        break
                    if low or complete:
                        seen.append((starts[n]+start, starts[n]+start+low-1+(1 if complete else 0)))
                    if not complete:
                        break
                rendered = encode()
                record_read(rendered)
                if xlsx_call is not None:
                    from tools.scoped_xlsx_turn import note_selected_xlsx_read
                    note_selected_xlsx_read(xlsx_call, document_snapshot, result, rendered)
                return rendered
            if char_offset:
                raise ScopeDenied()
            content = '\n'.join(f'{n+1}: {s}' for n,s in enumerate(lines) if offset-1 <= n < offset-1+limit)[:100000]
            rendered = '\n'.join(f'{n+1}: {line}' for n,line in enumerate(lines) if offset-1 <= n < offset-1+limit)
            if len(rendered) <= 100000:
                seen.extend((starts[n],starts[n]+len(lines[n])) for n in range(offset-1,min(len(lines),offset-1+limit)))
            result = {'success': True, 'content': content, 'total_lines': len(lines),
                      'path': path.as_posix(), 'scope': 'own_user_workspace',
                      'source_sha256': hashlib.sha256(data).hexdigest()}
            if non_utf8_html:
                result['text_encoding'] = 'windows-1251'
            rendered = json.dumps(result)
            record_read(rendered)
            return rendered
        if name != 'write_file':
            raise ScopeDenied()
        output_format = args.get('format', 'text')
        if path.suffix.lower() in {'.mdb', '.accdb'}:
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'Access MDB/ACCDB is read-only bounded local scalar-table extraction; no creation, editing, overwrite or conversion.'})
        if path.suffix.lower() in UNSUPPORTED_CONTAINER_EXTENSIONS and not (path.suffix.lower() == '.one' and output_format == 'onenote_text_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'This native container has no supported writer yet. Do not write plain text or rename another format under this suffix.'})
        if path.suffix.lower() in ('.onepkg', '.onetoc2') or (path.suffix.lower() == '.one' and output_format != 'onenote_text_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'Use onenote_text_edit only for the bounded native current-paragraph new-copy profile; general creation, conversion and raw writes remain refused.'})
        if path.suffix.lower() in ('.wpd', '.wps'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'WPD/WPS supports bounded read-only stored-text inspection; creation, editing, conversion and raw overwrite are unsupported.'})
        if path.suffix.lower() == '.pub' and output_format != 'pub_text_edit':
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': 'pub', 'effect_disposition': 'none',
                'hint': 'Use explicit pub_text_edit into a NEW .pub for a hash-bound equal-length ordinary-page text replacement; no creation, broad editing, conversion or raw overwrite.'})
        if path.suffix.lower() == '.abw' and output_format not in ('abw_create', 'abw_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported', 'format': 'abw',
                'effect_disposition': 'none', 'hint': 'ABW requires explicit abw_create or abw_edit into a NEW .abw path.'})
        if path.suffix.lower() in ('.djvu', '.djv'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'DjVu is read-only stored-text inspection; creation, editing, conversion and OCR are unsupported.'})
        if path.suffix.lower() in ('.mpp', '.mpt') and not (path.suffix.lower() == '.mpp' and output_format == 'mpp_task_name_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'Project native files are read-only; no create, edit, rename-conversion or overwrite.'})
        if path.suffix.lower() == '.msg' and output_format not in ('msg_create', 'msg_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': 'msg', 'effect_disposition': 'none',
                'hint': 'Use explicit msg_create or msg_edit into a NEW .msg path; no raw overwrite, sending or import.'})
        if path.suffix.lower() in {'.sxw', '.stw', '.sxc', '.stc', '.sxi', '.sti'} and output_format not in ('legacy_openoffice_create', 'legacy_openoffice_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'Use legacy_openoffice_create or legacy_openoffice_edit into a NEW matching legacy profile; raw overwrite, conversion and template instantiation are unsupported.'})
        if path.suffix.lower() in {'.xps', '.oxps'} and output_format not in ('xps_create', 'xps_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'Use xps_create or xps_edit into a NEW XPS/OXPS fixed-page text file; other profiles remain read-only. No raw overwrite or conversion.'})
        if path.suffix.lower() in {'.vsdx', '.vstx', '.vsd', '.vst', '.vsdm', '.vstm', '.vss', '.vssx', '.vssm'} or (path.suffix.lower() == '.vdx' and output_format not in ('vdx_create', 'vdx_text_edit')):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'format': path.suffix.lower().lstrip('.'), 'effect_disposition': 'none',
                'hint': 'Native Visio diagram reading is read-only; no creation, conversion, editing or template instantiation is supported.'})
        if (path.suffix.lower() in {'.docm', '.dotm'} and output_format not in ('word_macro_edit', 'ooxml_password_edit')) or output_format in (
                'docm', 'dotm', 'docm_structured', 'dotm_structured', 'docm_edit', 'dotm_edit'):
            return json.dumps({'success': False, 'error': 'document_write_unsupported',
                'reason': 'macro_profile_requires_preserving_edit', 'effect_disposition': 'none',
                'hint': 'Use word_macro_edit for a source-hash-bound unique literal correction into a new same-profile DOCM/DOTM. VBA remains opaque and never executes; creation, conversion and raw writes remain unsupported.'})
        if output_format not in ('pub_text_edit', 'onenote_text_edit', 'mpp_task_name_edit', 'xps_create', 'xps_edit', 'vdx_create', 'vdx_text_edit', 'legacy_openoffice_create', 'legacy_openoffice_edit', 'msg_create', 'msg_edit', 'xlsb_create', 'xlsb_edit', 'odf_formula_create', 'odf_formula_edit', 'abw_create', 'abw_edit', 'dif_create', 'dif_edit', 'slk_create', 'slk_edit', 'dbf_create', 'dbf_edit', 'fb2_create', 'fb2_edit', 'svg_create', 'svg_text_edit', 'word_macro_edit', 'diagram_create', 'diagram_text_edit', 'pdf_report', 'pdf_form_fill', 'text', 'text_edit', 'json_string_edit', 'eml_create', 'eml_edit', 'eml_extract_attachment', 'ics_create', 'ics_edit', 'vcf_create', 'vcf_edit', 'ods_create', 'ods_edit', 'ods_join', 'ods_merge', 'ods_chart', 'ods_recalculate', 'spreadsheet_create', 'spreadsheet_edit', 'spreadsheet_convert', 'png_ruled_table_xlsx', 'odt', 'odt_structured', 'odt_edit', 'odt_fill', 'ott', 'ott_structured', 'ott_edit', 'fodt', 'fodt_structured', 'fodt_edit', 'fodt_fill', 'dotx', 'dotx_structured', 'dotx_edit', 'rtf_create', 'rtf_structured', 'rtf_edit', 'docx', 'docx_copy', 'docx_structured', 'docx_edit', 'docx_fill', 'docx_pdf', 'doc_create', 'doc_edit', 'docx_odt', 'odt_docx', 'pdf_text_docx', 'pdf_ocr_docx', 'odt_pdf', 'xlsx_pdf', 'ods_pdf', 'delimited_convert', 'pdf_pages', 'xlsx', 'xlsx_recalculate', 'xlsx_merge', 'xlsx_create', 'xlsx_join', 'zip', 'zip_extract', '7z', '7z_extract', 'tar', 'tar.gz', 'tar.bz2', 'tar.xz', 'tar.zst', 'tar_extract', 'gzip', 'bzip2', 'xz', 'zstd', 'stream_extract', 'image_transform', 'mhtml', 'mht', 'mhtml_structured', 'mht_structured', 'mhtml_edit', 'mht_edit', 'archive_convert', 'pptx_create', 'pptx_merge', 'odf_merge', 'pptx_edit', 'pptx_pdf', 'odp_create', 'odp_edit', 'odp_pptx', 'pptx_odp', 'presentation_create', 'presentation_edit', 'presentation_convert', 'presentation_text_edit', 'presentation_macro_edit', 'docx_merge', 'archive_edit', 'docx_report', 'word_located_edit', 'pdf_optimize', 'docx_public_copy', 'rar_extract', 'lha_extract', 'cab_extract', 'arj_extract', 'pdf_annotate', 'pdf_redact', 'pdf_text_edit', 'pdf_unsigned_copy', 'odf_password_edit', 'ooxml_password_edit', 'epub_create', 'epub_edit'):
            raise ScopeDenied()
        if output_format == 'mpp_task_name_edit':
            from hermes_cli.friday_workspace_mpp import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'text_edit':
            from hermes_cli.friday_workspace_text import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'json_string_edit':
            from hermes_cli.friday_workspace_json import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'), task_id=task_id)

        if output_format == 'pub_text_edit':
            from hermes_cli.friday_workspace_pub import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'onenote_text_edit':
            from hermes_cli.friday_workspace_onenote_edit import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('xps_create', 'xps_edit'):
            from hermes_cli.friday_workspace_xps import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('vdx_create', 'vdx_text_edit'):
            from hermes_cli.friday_workspace_vdx import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('legacy_openoffice_create', 'legacy_openoffice_edit'):
            from hermes_cli.friday_workspace_legacy_openoffice import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('msg_create', 'msg_edit'):
            from hermes_cli.friday_workspace_msg import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('svg_create', 'svg_text_edit'):
            from hermes_cli.friday_workspace_svg import create_or_edit
            return create_or_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('abw_create', 'abw_edit'):
            from hermes_cli.friday_workspace_abw import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('fb2_create', 'fb2_edit'):
            from hermes_cli.friday_workspace_fb2 import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('epub_create', 'epub_edit'):
            from hermes_cli.friday_workspace_epub import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('dif_create', 'dif_edit', 'slk_create', 'slk_edit'):
            from hermes_cli.friday_workspace_dif_sylk import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), operation=output_format)
        if output_format in ('dbf_create', 'dbf_edit'):
            from hermes_cli.friday_workspace_dbf import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), operation=output_format)
        if output_format == 'word_macro_edit':
            from hermes_cli.friday_workspace_word_macro import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'diagram_text_edit':
            from hermes_cli.friday_workspace_odg_edit import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'diagram_create':
            from hermes_cli.friday_workspace_odg import create
            return create(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'docx_public_copy':
            from hermes_cli.friday_workspace_word_public_copy import create_public_copy
            return create_public_copy(cap,fd,parts[-1],path.as_posix(),args.get('content'))
        if output_format == 'pdf_report':
            from hermes_cli.friday_workspace_pdf_report import create_report
            return create_report(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'docx_report':
            from hermes_cli.friday_workspace_word_report import create_report
            return create_report(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'word_located_edit':
            from hermes_cli.friday_workspace_word_located import create_located_edit
            return create_located_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('spreadsheet_create', 'spreadsheet_edit', 'spreadsheet_convert'):
            from hermes_cli.friday_workspace_spreadsheet import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), operation=output_format)
        if output_format == 'ooxml_password_edit':
            from hermes_cli.friday_workspace_ooxml_password import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'odf_password_edit':
            from hermes_cli.friday_workspace_odf_password import create_edit
            if _native_odt is not None:
                return create_edit(cap, fd, parts[-1], path.as_posix(), None, _native_odt=_native_odt)
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('ods_create', 'ods_edit'):
            from hermes_cli.friday_workspace_ods import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), edit=output_format == 'ods_edit')
        if output_format == 'odf_merge':
            from hermes_cli.friday_workspace_presentation_odf_merge import create_merge
            return create_merge(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('ods_create', 'ods_edit', 'ods_join', 'ods_merge', 'ods_chart', 'ods_recalculate'):
            from hermes_cli.friday_workspace_ods import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), operation=output_format)
        if output_format == 'presentation_macro_edit':
            from hermes_cli.friday_workspace_presentation_macro import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'presentation_text_edit':
            from hermes_cli.friday_workspace_presentation_text import create_edit
            return create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('presentation_create', 'presentation_edit', 'presentation_convert'):
            from hermes_cli.friday_workspace_presentation_variants import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('pptx_create', 'pptx_merge', 'pptx_edit', 'pptx_pdf', 'odp_create', 'odp_edit', 'odp_pptx', 'pptx_odp'):
            expected = {'pptx_create': '.pptx', 'pptx_merge': '.pptx', 'pptx_edit': '.pptx', 'pptx_pdf': '.pdf',
                        'odp_create': '.odp', 'odp_edit': '.odp', 'odp_pptx': '.pptx',
                        'pptx_odp': '.odp'}[output_format]
            if path.suffix.lower() != expected: raise ScopeDenied()
            from hermes_cli import friday_workspace_presentation as presentation
            if output_format == 'pptx_merge':
                from hermes_cli.friday_workspace_presentation_merge import create_merge
                return create_merge(cap, fd, parts[-1], path.as_posix(), args.get('content'))
            if output_format == 'pptx_create':
                return presentation.create_pptx(cap, fd, parts[-1], path.as_posix(), args.get('content'))
            if output_format == 'odp_create':
                return presentation.create_odp(cap, fd, parts[-1], path.as_posix(), args.get('content'))
            if output_format == 'pptx_edit':
                return presentation.edit_pptx(cap, fd, parts[-1], path.as_posix(), args.get('content'))
            if output_format == 'odp_edit':
                return presentation.edit_odp(cap, fd, parts[-1], path.as_posix(), args.get('content'))
            return presentation.create_conversion(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('tar', 'tar.gz', 'tar.bz2', 'tar.xz', 'tar.zst'):
            from hermes_cli.friday_workspace_zip import create_tar
            return create_tar(cap, fd, parts[-1], path.as_posix(), args.get('content'), format=output_format)
        if output_format in ('gzip', 'bzip2', 'xz', 'zstd'):
            from hermes_cli.friday_workspace_zip import create_stream
            return create_stream(cap, fd, parts[-1], path.as_posix(), args.get('content'), format=output_format)
        if output_format == 'stream_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'), _format='stream')
        if output_format == 'tar_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'), _format='tar')
        if output_format == 'zip':
            if path.suffix.lower() != '.zip': raise ScopeDenied()
            from hermes_cli.friday_workspace_zip import create_zip
            return create_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'zip_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == '7z':
            if path.suffix.lower() != '.7z': raise ScopeDenied()
            from hermes_cli.friday_workspace_zip import create_7z
            return create_7z(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'arj_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'), _format='arj')
        if output_format == 'cab_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'), _format='cab')
        if output_format == 'lha_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'), _format='lha')
        if output_format == 'rar_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'), _format='rar')
        if output_format == '7z_extract':
            from hermes_cli.friday_workspace_zip import extract_zip
            return extract_zip(cap, fd, parts[-1], path.as_posix(), args.get('content'), _format='7z')
        if output_format in ('mhtml', 'mht', 'mhtml_structured', 'mht_structured', 'mhtml_edit', 'mht_edit'):
            from hermes_cli.friday_workspace_mhtml import create
            profile = output_format.split('_', 1)[0]
            operation = output_format.split('_', 1)[1] if '_' in output_format else 'plain'
            return create(cap, fd, parts[-1], path.as_posix(), args.get('content'), format=profile, operation=operation)
        if output_format == 'image_transform':
            from hermes_cli.friday_workspace_raster import create_transform
            return create_transform(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'archive_edit':
            from hermes_cli.friday_workspace_zip import edit_archive
            return edit_archive(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'archive_convert':
            from hermes_cli.friday_workspace_zip import convert_archive
            return convert_archive(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'png_ruled_table_xlsx':
            if path.suffix.lower() != '.xlsx':
                raise ScopeDenied()
            from hermes_cli.friday_workspace_raster import create_ruled_table
            return create_ruled_table(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('xlsx_create', 'xlsx_join'):
            if path.suffix.lower() != '.xlsx': raise ScopeDenied()
            from hermes_cli.friday_workspace_xlsx_table import create_table
            return create_table(cap, fd, parts[-1], path.as_posix(), args.get('content'),
                                join=output_format == 'xlsx_join')
        if output_format == 'xlsx_merge':
            if path.suffix.lower() != '.xlsx': raise ScopeDenied()
            from hermes_cli.friday_workspace_xlsx_merge import create_merge
            return create_merge(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'xlsx_recalculate':
            if path.suffix.lower() != '.xlsx': raise ScopeDenied()
            from hermes_cli.friday_workspace_xlsx_recalculate import create_recalculated
            return create_recalculated(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'xlsx':
            if path.suffix.lower() != '.xlsx': raise ScopeDenied()
            from hermes_cli.friday_workspace_xlsx import create_copy
            return create_copy(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('rtf_create', 'rtf_structured', 'rtf_edit'):
            if path.suffix.lower() != '.rtf': raise ScopeDenied()
            from hermes_cli.friday_workspace_rtf import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('xlsb_create', 'xlsb_edit'):
            from hermes_cli.friday_workspace_xlsb_write import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('odf_formula_create', 'odf_formula_edit'):
            from hermes_cli.friday_workspace_odf_formula import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('eml_create', 'eml_edit', 'eml_extract_attachment', 'ics_create', 'ics_edit', 'vcf_create', 'vcf_edit'):
            from hermes_cli.friday_workspace_communication import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('odt_fill', 'fodt_fill'):
            from hermes_cli import friday_workspace_odf_profiles as odf
            return odf.create_fill(cap, fd, parts[-1], path.as_posix(), args.get('content'),
                                   operation=output_format)
        if output_format in ('odt', 'odt_structured', 'odt_edit',
                             'ott', 'ott_structured', 'ott_edit',
                             'fodt', 'fodt_structured', 'fodt_edit'):
            profile = output_format.split('_', 1)[0]
            if path.suffix.lower() != '.' + profile: raise ScopeDenied()
            from hermes_cli import friday_workspace_odf_profiles as odf
            if output_format.endswith('_edit'):
                return odf.create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'),
                                       format=profile)
            return odf.create(cap, fd, parts[-1], path.as_posix(), args.get('content'),
                              format=profile, structured=output_format.endswith('_structured'))
        if output_format == 'docx_fill':
            if path.suffix.lower() != '.docx': raise ScopeDenied()
            from hermes_cli.friday_workspace_word_profiles import create_fill
            return create_fill(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'docx_copy':
            if path.suffix.lower() != '.docx': raise ScopeDenied()
            from hermes_cli.friday_workspace_docx import create_copy
            return create_copy(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'docx_merge':
            if path.suffix.lower() != '.docx': raise ScopeDenied()
            from hermes_cli.friday_workspace_docx_merge import create
            return create(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'pdf_text_edit':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf_text_edit import create
            return create(cap, fd, parts[-1], path.as_posix(), args.get('content'))

        if output_format == 'pdf_unsigned_copy':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf_signatures import create_unsigned
            return create_unsigned(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'pdf_redact':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf_redact import create
            return create(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'pdf_optimize':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf_optimize import create
            return create(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'pdf_pages':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf_pages import create_pages
            return create_pages(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'pdf_annotate':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf_annotations import create_annotated
            return create_annotated(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'pdf_form_fill':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf_form import create_filled
            return create_filled(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'delimited_convert':
            from hermes_cli.friday_workspace_delimited_table import execute
            return execute(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('odt_pdf', 'xlsx_pdf', 'ods_pdf'):
            from hermes_cli.friday_workspace_document_pdf import create_pdf
            return create_pdf(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format in ('docx_odt', 'odt_docx', 'pdf_text_docx', 'pdf_ocr_docx'):
            from hermes_cli.friday_workspace_word_conversion import create_conversion
            return create_conversion(cap, fd, parts[-1], path.as_posix(), args.get('content'), output_format)
        if output_format == 'doc_create':
            from hermes_cli.friday_workspace_word_conversion import create_doc
            return create_doc(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'doc_edit':
            from hermes_cli.friday_workspace_word_conversion import create_doc_edit
            return create_doc_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format == 'docx_pdf':
            if path.suffix.lower() != '.pdf': raise ScopeDenied()
            from hermes_cli.friday_workspace_pdf import create_pdf
            return create_pdf(cap, fd, parts[-1], path.as_posix(), args.get('content'))
        if output_format in ('docx', 'docx_structured', 'docx_edit',
                             'dotx', 'dotx_structured', 'dotx_edit'):
            profile = output_format.split('_', 1)[0]
            if path.suffix.lower() != '.' + profile: raise ScopeDenied()
            from hermes_cli import friday_workspace_word_profiles as word
            if output_format.endswith('_edit'):
                return word.create_edit(cap, fd, parts[-1], path.as_posix(), args.get('content'),
                                        format=profile)
            return word.create(cap, fd, parts[-1], path.as_posix(), args.get('content'),
                               format=profile, structured=output_format.endswith('_structured'))
        if path.suffix.lower() in {'.mpp', '.mpt', '.pages', '.numbers', '.key', '.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp', '.bmp', '.gif', '.svg', '.mhtml', '.mht', '.eml', '.ics', '.vcf', '.doc', '.dot', '.xlt', '.dbf', '.dif', '.slk', '.epub', '.fb2', '.abw', '.docx', '.dotx', '.docm', '.dotm', '.odt', '.ott', '.fodt', '.odm', '.odf', '.ods', '.ots', '.fods', '.rtf', '.pdf', '.xlsx', '.xltx', '.xlsm', '.xltm', '.xls', '.xlsb', '.tar', '.tgz', '.tbz2', '.txz', '.tzst', '.gz', '.bz2', '.xz', '.zst', '.zip', '.7z', '.rar', '.lzh', '.lha', '.cab', '.arj', '.ppt', '.pot', '.pps', '.pptx', '.potx', '.ppsx', '.pptm', '.potm', '.ppsm', '.odp', '.otp', '.fodp', '.odg', '.otg', '.fodg', '.odb'}:
            refusal = {'success': False, 'error': 'document_write_unsupported',
                       'format': path.suffix.lower().lstrip('.')}
            if path.suffix.lower() == '.odb':
                refusal['hint'] = ('ODB supports bounded read-only declared metadata. '
                    'Creation, editing, conversion, export and stored-row access are unsupported; '
                    'do not write plain text or rename another format under this suffix.')
            elif path.suffix.lower() in {'.odg', '.fodg'}:
                refusal['hint'] = ('ODG/FODG supports bounded read-only object and declared connector inventories. '
                    'Use format=diagram_create with an explicit bounded pages/nodes/connectors request and a NEW .odg/.fodg path. For a hash-bound supported plain-label copy use diagram_text_edit. General editing, conversion and rendering are unsupported; do not write plain text or rename another format.')
            elif path.suffix.lower() == '.otg':
                refusal['hint'] = ('OTG supports bounded read-only template object and connector inventories. '
                    'Template creation, source editing, conversion and rendering are unsupported; do not write plain text or rename another format.')
            elif path.suffix.lower() in {'.pptm', '.potm', '.ppsm'}:
                refusal['hint'] = ('Use presentation_macro_edit for one unique literal in a selected '
                    'slide or notes paragraph into a NEW same-profile PPTM/POTM/PPSM. It requires '
                    'the current source_sha256 and preserves the opaque VBA project without execution. '
                    'Macro safety remains unproven; creation, merging and conversion are unsupported. '
                    'Do not write text/XML under these suffixes or rename another format.')
            elif path.suffix.lower() in {'.ppt', '.pot', '.pps'}:
                refusal['hint'] = ('Classic PPT supports bounded text and notes reading only. '
                    'Binary POT/PPS input and creation, editing or conversion of these legacy formats '
                    'are unsupported. Do not write text or rename another presentation under these suffixes.')
            elif path.suffix.lower() == '.fodp':
                refusal['hint'] = ('Use presentation_create, presentation_edit or presentation_convert '
                    'with a NEW .fodp path. Only bounded native flat ODF is supported; external '
                    'resources, active content and ambiguous style collisions are refused.')
            elif path.suffix.lower() in {'.potx', '.ppsx', '.otp'}:
                refusal['hint'] = ('Use presentation_create, presentation_edit or presentation_convert '
                    'with a NEW native output path. Templates and slideshows require their native '
                    'package declarations; plain text or filename changes are not sufficient.')
            elif path.suffix.lower() in {'.pptx', '.odp'}:
                refusal['hint'] = ('Use the explicit native presentation formats pptx_create/pptx_edit/pptx_pdf '
                    'or odp_create/odp_edit/odp_pptx/pptx_odp with their typed JSON contract and a NEW output path. '
                    'UTF-8 text, CSV or XML under a presentation suffix is not a native presentation.')
            if path.suffix.lower() == '.xlsb':
                refusal['hint'] = ('Use xlsb_create with explicit typed sheets/cells or xlsb_edit with source/source_sha256, '
                    'sheet/address and exact typed old_value/new_value into a NEW .xlsb. '
                    'The scalar write profile refuses formulas, rich strings and unsupported sources. '
                    'No raw text write, overwrite or conversion; see the tool schema for preserving edit limits.')
            elif path.suffix.lower() == '.xlsx':
                refusal['hint'] = (
                    'To create a workbook use format=xlsx_create and JSON sheets/name/rows; strings remain literal. Explicit type=formula supports bounded C2*D2 and SUM range formulas; optional sheet table and top-level names create native structures. Sheet freeze=A2 freezes row 1, print_area=A1:G5 sets one bounded local print range, and decimal/formula objects accept number_format=0.00 for two-decimal display. '
                    'For an exact-text left join of two different sheets in one workbook use format=xlsx_join and JSON source/left_sheet/right_sheet/key/sheet; unique text keys and noncolliding headers required. '
                    'To merge two supported own-workspace XLSX files, use format=xlsx_merge and JSON base/update/sheet/key/revision with a NEW .xlsx path. '
                    'To edit an existing own-workspace XLSX, use write_file with format=spreadsheet_edit, '
                    'path set to a NEW .xlsx name, and content a JSON string with source, '
                    'sheet, cell, expected (current numeric value), value (new numeric value). '
                    'To recalculate a supported existing workbook, use format=xlsx_recalculate, '
                    'a NEW .xlsx path and content JSON with exactly source. '
                    'Do not write extracted text, CSV or XML under an XLSX filename.')
            elif path.suffix.lower() in {'.ods', '.ots'}:
                refusal['hint'] = ('ODS/OTS have native readers. Create a NEW .ods with ods_create '
                    'and JSON sheets/name/rows; ods_edit uses source/sheet/cell/expected/value. '
                    'ods_chart uses source/sheet/range/title for one editable column chart from '
                    'a header row, text categories and one or two literal numeric series. '
                    'ods_recalculate uses exactly source and recalculates only supported existing '
                    'numeric SUM/two-cell product formulas into a NEW .ods. '
                    'ods_join uses source/left_sheet/right_sheet/key/sheet for exact-text LEFT JOIN. '
                    'ods_merge uses base/update/sheet/key/revision; newest numeric integer revision '
                    'wins and equal-revision conflicts refuse. Join and merge create plain tables '
                    'without source formatting. OTS creation/editing is unsupported.')
            elif path.suffix.lower() == '.pdf':
                refusal['hint'] = ('For native PDF merge/select/reorder/rotation use format=pdf_pages, a NEW .pdf path, '
                    'and exact JSON sources plus pages entries with one-based source/page and rotation=0/90/180/270. '
                    'To export an existing DOCX, use format=docx_pdf, a NEW .pdf path, '
                    'and content JSON with exactly source (the own-workspace .docx path).')
            elif path.suffix.lower() == '.rtf':
                refusal['hint'] = ('Use rtf_create or rtf_structured for a NEW native RTF, '
                    'or rtf_edit with source/old_text/new_text for a NEW preserving copy. '
                    'Never write ordinary text under the RTF suffix.')
            elif path.suffix.lower() == '.doc':
                from hermes_cli.friday_workspace_word_conversion import DOC_CREATE_GUIDANCE, DOC_EDIT_GUIDANCE
                refusal['hint'] = (DOC_CREATE_GUIDANCE + DOC_EDIT_GUIDANCE).strip()
            elif path.suffix.lower() in {'.odt', '.ott', '.fodt', '.docx', '.dotx'}:
                profile = path.suffix.lower().lstrip('.')
                refusal['hint'] = ('Use explicit format=' + profile + ' or ' + profile +
                    '_structured to CREATE a new native document. For a preserving copy use ' +
                    profile + '_edit, a NEW matching output path, and exact JSON '
                    'source/old_text/new_text. Source and destination must share the actual native '
                    'profile. One unique supported paragraph match is required; unsafe or '
                    'unsupported structures refuse. Do not reconstruct a source from extracted '
                    'text or rename another format to claim preservation.')
                if profile == 'docx':
                    refusal['hint'] = ('For an exact unchanged copy use format=docx_copy, a NEW .docx path, '
                        'and exact JSON {"source":"input.docx","source_sha256":"<current read_file hash>"}. '
                        'This preserves source bytes; unsupported or active packages refuse. '
                        'Do not rebuild extracted text as an exact copy. ') + refusal['hint']
                    refusal['hint'] += (' To merge exactly two distinct own-workspace DOCX files, '
                        'use format=docx_merge, a NEW .docx path and exact content JSON '
                        '{"sources":["first.docx","second.docx"]}. Source order is preserved; '
                        'unsupported or incompatible packages refuse before publication.')
            return json.dumps(refusal)
        content = args.get('content')
        if not isinstance(content, str) or len(content.encode()) > 1000000:
            raise ScopeDenied()
        from hermes_cli.friday_workspace_revision import write
        return write(cap,fd,parts[-1],path.as_posix(),content,task_id)
    except ScopeArgumentError:
        raise
    except (OSError, ValueError):
        raise ScopeDenied() from None
    finally:
        os.close(fd)


ONBOARDING = '.friday-onboarding.json'


def check_onboarding_home(root, home, binding):
    """Managed new homes stay unusable until their whole native setup is intact.

    Existing reviewed homes without this preparation receipt retain their old
    contract. No alternate identity store or ambient credential fallback.
    """
    path = home / ONBOARDING
    if not path.exists() and not path.is_symlink():
        return
    _private(path)
    receipt = json.loads(path.read_text(encoding="utf-8-sig"))
    required = {'schema', 'binding_sha256', 'config_sha256', 'soul_sha256',
                'required_secrets', 'directory_identity', 'template', 'authorization_home'}
    if binding['platform'] == 'cli': required.add('cli_admission_sha256')
    st = _private(home, directory=True)
    if (not isinstance(receipt, dict) or set(receipt) != required
            or receipt['schema'] != 'friday.onboarding.v1'
            or receipt['binding_sha256'] != _fingerprint(binding)
            or receipt['authorization_home'] != str(root)
            or receipt['directory_identity'] != [st.st_dev, st.st_ino]):
        raise ScopeDenied()
    for name, field in [('config.yaml', 'config_sha256'), ('SOUL.md', 'soul_sha256')]:
        _private(home / name)
        if hashlib.sha256((home / name).read_bytes()).hexdigest() != receipt[field]:
            raise ScopeDenied()
    from agent.secret_scope import load_env_file
    names = receipt['required_secrets']
    if not isinstance(names, list) or not names or any(not isinstance(k, str) for k in names):
        raise ScopeDenied()
    _private(home / '.env')
    values = load_env_file(home / '.env')
    if any(not values.get(k) for k in names):
        raise ScopeDenied()
    from hermes_cli.config import load_config_storage_readonly
    if binding['platform'] == 'cli':
        # Local ingress has no messaging route or pairing grant. Reuse the
        # exact frozen OS-UID map and generic product account policy instead.
        from hermes_cli.friday_cli_principal import cli_policy, numeric_os_uid
        from hermes_cli.friday_product_access import access_policy
        key = principal_id(*(binding[k] for k in
                           ('platform', 'transport_profile', 'account_id', 'user_id')))
        rows = [r for r in cli_policy(root)['principals'] if
                principal_id('cli', r['transport_profile'], r['account_id'], r['user_id']) == key]
        with authority(root):
            accounts = access_policy()['accounts']
            gateway = load_config_storage_readonly().get('gateway', {})
        matches = [a for a in accounts if
                   (a['platform'], a['transport_profile'], a['account_id']) ==
                   (binding['platform'], binding['transport_profile'], binding['account_id'])
                   and binding['runtime_profile'] in a['runtime_profiles']]
        if (len(rows) != 1 or rows[0]['uid'] != numeric_os_uid()
                or receipt['cli_admission_sha256'] != _fingerprint(rows[0]) or len(matches) != 1
                or any(r.get('platform') == 'cli' for r in gateway.get('profile_routes', []))):
            raise ScopeDenied()
        return
    with authority(root):
        gateway = load_config_storage_readonly().get('gateway', {})
    route = {'name': 'friday-' + principal_id(*(binding[k] for k in
             ('platform', 'transport_profile', 'account_id', 'user_id'))),
             'platform': binding['platform'], 'bot_profile': binding['transport_profile'],
             'user_id': binding['user_id'], 'profile': binding['runtime_profile'], 'enabled': True}
    routes = gateway.get('profile_routes', [])
    competing = [r for r in routes if isinstance(r, dict)
                 and r.get('platform') == binding['platform']
                 and (r.get('bot_profile') or 'default') == binding['transport_profile']
                 and r.get('user_id') == binding['user_id']]
    if gateway.get('multiplex_profiles') is not True or competing != [route]:
        raise ScopeDenied()


def onboarding_profile_routes(existing):
    """Refresh committed onboarding routes at native per-event resolution only.

    A running primary multiplexer must not admit through cached pre-setup routes.
    Ordinary gateways and previously reviewed profiles keep the native contract.
    """
    from hermes_constants import get_routing_process_hermes_home
    from hermes_cli.friday_product_access import settings
    from hermes_cli.config import load_config_readonly
    from gateway.profile_routing import parse_profile_routes
    root = get_routing_process_hermes_home()
    with authority(root):
        if settings().get('onboarding') is None:
            return existing
        _private(root, directory=True)
        _private(root / 'config.yaml')
        gateway = load_config_readonly().get('gateway', {})
        if gateway.get('multiplex_profiles') is not True:
            raise ScopeDenied()
        return parse_profile_routes(gateway.get('profile_routes', []))


def ordinary_file_source():
    """Current admitted native source; unmanaged profiles retain native behavior."""
    cap = ordinary_file_scope()
    if cap is None:
        return None
    source = _SOURCE.get()
    if source is None or not _same_scope(getattr(source, '_friday_user_scope', None), cap):
        raise ScopeDenied()
    return source


def workspace_document(raw, *, max_bytes=1000000, with_identity=False):
    """Snapshot a private own-workspace file without following any path symlink.

    Callers send these immutable bytes, never reopen the model-selected pathname.
    Before/after descriptor and named identity checks reject concurrent mutation.
    """
    return _workspace_document_snapshot(current(required=True), raw, max_bytes=max_bytes,
                                        with_identity=with_identity, check_after=True)


def _workspace_document_snapshot(cap, raw, *, max_bytes=1000000, with_identity=False, check_after=False):
    """Perform descriptor checks under a verified cap without repeating authority at a final fence."""
    if not isinstance(raw, str) or not raw or '\x00' in raw:
        raise ScopeDenied()
    root = cap.home / 'workspace'
    path = Path(raw)
    if not path.is_absolute():
        raise ScopeDenied()
    try:
        relative = path.relative_to(root)
    except ValueError:
        raise ScopeDenied() from None
    parts = relative.parts
    if not parts or any(c in ('.', '..') or c.startswith('.') for c in parts):
        raise ScopeDenied()
    parent = _workspace_directory(cap)
    item = None
    def identity(info):
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
                info.st_ctime_ns, info.st_mode, info.st_nlink, info.st_uid, info.st_gid)
    try:
        for component in parts[:-1]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            os.close(parent); parent = child
            st = os.fstat(parent)
            if st.st_uid != _owner_uid() or st.st_mode & 0o077:
                raise ScopeDenied()
        item = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        before = os.fstat(item)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_uid != _owner_uid() or before.st_mode & 0o077
                or before.st_size > max_bytes):
            raise ScopeDenied()
        pieces, size = [], 0
        while chunk := os.read(item, min(65536, max_bytes-size+1)):
            pieces.append(chunk); size += len(chunk)
            if size > max_bytes:
                raise ScopeDenied()
        after = os.fstat(item)
        named = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        if size != before.st_size or identity(before) != identity(after) or identity(after) != identity(named):
            raise ScopeDenied()
        if check_after:
            cap.check()
        return (b''.join(pieces), str(relative), identity(after)) if with_identity else (b''.join(pieces), str(relative))
    except (OSError, ValueError):
        raise ScopeDenied() from None
    finally:
        if item is not None: os.close(item)
        os.close(parent)


def _workspace_directory(cap):
    """Pin the admitted home inode before opening its workspace by descriptor."""
    home = os.open(cap.home, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        before = os.fstat(home)
        if (before.st_dev, before.st_ino) != cap.directory_identity:
            raise ScopeDenied()
        _private(cap.home, directory=True)
        workspace = os.open('workspace', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=home)
        info = os.fstat(workspace)
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != _owner_uid() or info.st_mode & 0o077:
            os.close(workspace)
            raise ScopeDenied()
        return workspace
    finally:
        os.close(home)


def ordinary_file_scope():
    """Narrow media seam: preserve unmanaged profiles in a mixed gateway.

    An active managed policy without an admitted native source still refuses;
    another profile's earlier admission cannot grant or remove legacy authority.
    """
    cap = _CURRENT.get()
    if cap is not None:
        return cap.check()
    from hermes_constants import get_hermes_home
    if policy(get_hermes_home()) is not None:
        raise ScopeDenied()
    return None


def ordinary_presentation(source=None, *, home=None):
    """Conservative audience selection, never an authorization or a chat role claim.

    Managed child homes retain their audience before admission and in fresh
    history-only processes. Missing/revoked managed capabilities receive the
    same minimal public copy; unscoped operator homes retain diagnostics.
    """
    try:
        if current() is not None:
            return True
        from hermes_constants import get_hermes_home, get_default_hermes_root
        if home is None:
            if isinstance(getattr(source, '_friday_user_scope', None), UserScope):
                return True
            from gateway.session_identity import identity_of
            identity = identity_of(source) if source is not None else None
            home = identity.authorization_home if identity is not None else get_hermes_home()
        home = Path(home)
        # Evidence selects a restricted display only. Do not deserialize a
        # marker/receipt or follow its claimed authorization path into authority.
        marker = home / MARKER
        if marker.exists() or marker.is_symlink():
            return True
        if policy(home) is not None:
            return True
        root = get_default_hermes_root(home=home)
        if root == home:
            return False
        parent_policy = policy(root)
        # A shared root may also contain native operator profiles. Only the
        # actual child declared in validated bindings inherits this audience.
        return parent_policy is not None and any(
            home == root / 'profiles' / binding['runtime_profile']
            for binding in parent_policy['bindings'])
    except Exception:  # A failed audience check must never enable diagnostic disclosure.
        return True


def pending_stop_copy(source=None, *, reset=False):
    if ordinary_presentation(source):
        return ("Остановка ещё не подтверждена. Новый разговор пока не начат. Проверьте /status; не повторяйте действие." if reset else
                "Остановка ещё не подтверждена. Задача может продолжаться. Проверьте /status; не повторяйте действие.")
    return "Reset pending: native web process cessation is unconfirmed." if reset else "Stop pending: native web process cessation is unconfirmed."


def ordinary_stop_route(source, opening_source, ctx_source):
    """Check the attached principal and private route without doing I/O."""
    if getattr(source, 'chat_type', None) != 'dm' or not source.chat_id:
        return False
    cap = getattr(source, '_friday_user_scope', None)
    return all(getattr(opening, 'chat_type', None) == 'dm'
               and opening.chat_id == source.chat_id
               and _same_scope(cap, getattr(opening, '_friday_user_scope', None))
               for opening in (opening_source, ctx_source))


def ordinary_stop_authority(source, opening_source, ctx_source):
    """Revalidate the principal and private delivery route for stop details."""
    if not ordinary_stop_route(source, opening_source, ctx_source):
        return None
    cap = source._friday_user_scope
    with authority(cap.home), scoped_source(source):
        return delegation_authority()


def settled_stop_copy(source, receipt=None):
    from agent.i18n import t
    if (isinstance(receipt, dict) and receipt.get('status') == 'QUIESCENT'
            and getattr(source, 'chat_type', None) == 'dm' and ordinary_presentation(source)):
        outcome = receipt.get('ordinary_publication_outcome')
        if outcome == 'unknown':
            return 'Остановка подтверждена. Действие могло завершиться частично. Проверьте результат перед повтором.'
        if outcome == 'published':
            return 'Остановка подтверждена. Файл успел сохраниться. Проверьте результат перед повтором.'
    return t('gateway.stop.stopped')


def settled_stop_reply(source, receipt):
    from gateway.platforms.base import EphemeralReply

    reply = EphemeralReply(settled_stop_copy(source))
    if isinstance(receipt, dict):
        visible = receipt.get('ordinary_publication_visible')
        if callable(visible):
            detail = settled_stop_copy(source, receipt)
            if detail != reply:
                reply._friday_publication_detail = (detail, visible)
    return reply


def empty_response_copy():
    return 'Ответ не получен. Часть действий могла выполниться; проверьте результат перед повтором. Если ошибка повторяется, сообщите администратору.'
# Exact existing registry.dispatch public wording, kept as the single source.
PUBLIC_TOOL_REFUSAL_COPY = 'Это действие недоступно.'
PUBLIC_WEB_STOPPED_COPY = 'Проверка в интернете остановлена.'
PUBLIC_FILE_EXISTS_COPY = 'Файл уже существует; изменение не выполнено.'
# Dedicated ordinary file-mutation footer copy: no tool identifiers, no execution
# instructions, no host path prefixes. Counts stay truthful.
PUBLIC_FILE_MUTATION_HEADER = 'Не все изменения файлов выполнены: {count}.'
PUBLIC_FILE_MUTATION_FAILED = 'изменение не выполнено'
PUBLIC_FILE_MUTATION_MORE = 'И ещё: {count}.'




PUBLIC_TOOL_FAILURE_COPY = 'Не удалось выполнить действие. Возможен частичный результат; проверьте его перед повтором.'
PUBLIC_WEB_FAILURE_COPY = 'Не удалось проверить сведения в интернете.'


def ordinary_exception_error_text(cause):
    """Public status for an exact known boundary cause; arbitrary exception text stays private.

    Only the exact 'web_call_stopped' fence keeps its specific truthful status;
    every other cause falls back to the generic partial-result wording. Returns
    None outside ordinary presentation so callers keep their existing copy.
    """
    if not ordinary_presentation():
        return None
    if cause == 'web_call_stopped':
        return PUBLIC_WEB_STOPPED_COPY
    return PUBLIC_TOOL_FAILURE_COPY


def ordinary_web_error_text(cause):
    """Public text for a returned web/provider failure cause at the ordinary boundary.

    The exact 'web_call_stopped' fence (bare or provider-prefixed, e.g.
    'Exa search failed: web_call_stopped') keeps its specific truthful stopped
    status; every other provider cause falls back to the generic web failure
    wording. Returns None outside ordinary presentation or for an empty cause.
    """
    if not ordinary_presentation() or not cause:
        return None
    if cause == 'web_call_stopped' or cause.endswith(': web_call_stopped'):
        return PUBLIC_WEB_STOPPED_COPY
    return PUBLIC_WEB_FAILURE_COPY


def ordinary_public_web_failure(payload):
    """Project a returned provider failure envelope at the ordinary public boundary.

    Returns ``(public_payload, raw_cause)``. Only the public ``error`` value is
    replaced; success/state/data and any recovered partial content stay
    byte-identical. ``raw_cause`` is the exact original typed error value for the
    private best-effort diagnostic path (None when nothing was projected). The
    payload passes through unchanged outside ordinary presentation, when it is
    not a failure dict, or when it carries no error value.

    K20-H1: a non-string provider failure value (dict/list/other) NEVER survives
    into the public envelope and is never blindly stringified into public
    output; it is replaced with the generic public web failure copy while the
    typed value is returned for private best-effort diagnostics.
    """
    if not ordinary_presentation() or not isinstance(payload, dict):
        return payload, None
    if payload.get('success') is not False:
        return payload, None
    cause = payload.get('error')
    if cause is None:
        return payload, None
    public = dict(payload)
    if isinstance(cause, str) and cause:
        public['error'] = ordinary_web_error_text(cause)
    else:
        public['error'] = PUBLIC_WEB_FAILURE_COPY
    return public, cause

def ordinary_tool_error_json(code, *, cause=None):
    """Public JSON for an exact known machine refusal at the ordinary tool boundary.

    Typed local input failures retain fixed schema guidance. Access refusal
    codes stay private and are never translated as absence; uncertain operations
    are never reported completed. For policy refusals, returns None outside
    ordinary presentation so callers keep their existing raw result.
    """
    if code == 'product_user_scope_refused' and isinstance(cause, ScopeArgumentError):
        return cause.result_json()
    if code == 'product_user_scope_refused' and ordinary_presentation():
        # Fixed origin: preserve the true cause only in existing private logs.
        import logging
        logging.getLogger(__name__).warning(
            'Private tool refusal: cause=product_user_scope_refused')
        return json.dumps({'error': PUBLIC_TOOL_REFUSAL_COPY, 'success': False}, ensure_ascii=False)
    return None


_PUBLIC_PREVIEW_CODES = {
    'document_already_exists': PUBLIC_FILE_EXISTS_COPY,
    'product_user_scope_refused': PUBLIC_TOOL_REFUSAL_COPY,
    'web_call_stopped': PUBLIC_WEB_STOPPED_COPY,
    'archive_partially_extracted': 'Архив извлечён частично; повреждённые файлы не восстановлены. Результат неполный.',
}


def ordinary_failure_preview(preview, *, failed_copy):
    """Bounded public preview for the managed file-mutation verifier footer.

    Exact known machine codes keep their truthful public status; anything else
    (provider bodies, host paths, credentials) stays in private receipts and the
    entry falls back to the generic failed marker. Filenames stay visible.
    """
    if preview in _PUBLIC_PREVIEW_CODES:
        return _PUBLIC_PREVIEW_CODES[preview]
    return failed_copy




def ordinary_tool_metadata(name, result):
    """Project only native typed metadata; never rewrite user text or tool artifacts.

    Native skill dedup has already consumed its private fingerprint at this boundary.
    Session IDs and message anchors remain internal native follow-up capabilities.
    """
    if name not in {'skill_view', 'session_search', 'memory'} or not ordinary_presentation():
        return result
    value = json.loads(result) if isinstance(result, str) else result
    if not isinstance(value, dict):
        return result
    if name == 'skill_view':
        value = {k:v for k,v in value.items() if k not in {'skill_dir', '_source_path', '_skill_identity'}}
    elif name == 'session_search':
        def metadata(v):
            return {k:x for k,x in v.items() if k not in {'source', 'model'}} if isinstance(v,dict) else v
        value = metadata(value)
        if isinstance(value.get('session_meta'), dict):
            value['session_meta'] = metadata(value['session_meta'])
        if isinstance(value.get('results'), list):
            value['results'] = [metadata(v) for v in value['results']]
    elif value.get('_friday_memory_outcome') == 'unconfirmed':
        import logging
        logging.getLogger(__name__).warning('Managed memory unconfirmed diagnostic: %r', value)
        value = {k:v for k,v in value.items() if k != '_friday_memory_outcome'}
        value['error'] = 'Изменение памяти не подтверждено. Часть действий могла выполниться; проверьте содержимое памяти перед повтором. Если состояние неясно, сообщите администратору.'
        value['effect_unknown'] = True
    elif 'drift_backup' in value:
        import logging
        logging.getLogger(__name__).warning('Managed memory drift diagnostic: %r', value)
        value = {k:v for k,v in value.items() if k not in {'drift_backup', 'remediation'}}
        value['error'] = 'Изменения памяти отклонены: обнаружен конфликт содержимого. Исходные данные сохранены; требуется помощь администратора.'
    return json.dumps(value, ensure_ascii=False) if isinstance(result,str) else value


PRIVATE_REPLY_COPY = 'Я не раскрываю внутренние настройки и служебные пути.'
PRIVATE_REPLY_FAILURE_COPY = 'Не удалось безопасно подготовить ответ. Если ошибка повторяется, сообщите администратору.'


def private_reply_copy(*, effect_unknown=False):
    return PRIVATE_REPLY_COPY + (' Часть действий могла выполниться. Проверьте результат перед повтором.' if effect_unknown else '')


def is_privacy_refusal(agent):
    return getattr(agent, '_friday_reply_withheld_reason', None) in {
        'unsupported_self_deployment_claim', 'restricted_deployment_value'}


def _withheld_reply_copy(agent):
    unknown = bool(getattr(agent, '_friday_reply_effect_unknown', False))
    if is_privacy_refusal(agent):
        return private_reply_copy(effect_unknown=unknown)
    return PRIVATE_REPLY_FAILURE_COPY + (' Часть действий могла выполниться. Проверьте результат перед повтором.' if unknown else '')


def managed_reply_stream(agent):
    """Audience selection is sticky within this turn; it never grants tool authority."""
    value = getattr(agent, '_friday_private_stream', None)
    if value is None:
        value = ordinary_presentation()
        agent._friday_private_stream = value
    return value


def _restricted_reply_values(agent):
    cap = current(required=True)
    cap.check()
    if agent is not None:
        check_agent(agent)
    roots = [cap.home, cap.authorization_home]
    # Native profile aliases are typed deployment locations, not generic software words.
    user_home = Path.home()
    roots.append(user_home / '.hermes' / 'profiles' / cap.profile)
    values = {str(p) for p in roots}
    for path in roots:
        try: values.add('~/' + path.relative_to(user_home).as_posix())
        except ValueError: pass
    values.add('~/.hermes/profiles/' + cap.profile)
    for value in (cap.profile, cap.key):
        if not isinstance(value, str) or len(value) < 4:
            raise ScopeDenied()
        values.add(value)
    if any(not isinstance(v, str) or not v or v in ('/', '~', '.') for v in values):
        raise ScopeDenied()
    return cap, tuple(sorted(values, key=len, reverse=True))


def _retain_private_reply(cap, candidate, reason, *, effect_unknown=True):
    """Bounded latest rejected candidate in existing private state_meta, never public history."""
    import hashlib
    from hermes_state_registry import acquire
    raw = candidate.encode('utf-8', errors='replace')
    record = json.dumps({'schema':'friday.private-reply.v1', 'reason':reason,
        'sha256':hashlib.sha256(raw).hexdigest(), 'utf8_bytes':len(raw),
        'candidate_prefix':raw[:8192].decode('utf-8', errors='ignore'),
        'truncated':len(raw)>8192, 'tool_effects_may_have_occurred':effect_unknown}, ensure_ascii=False)
    db = acquire(cap.home / 'state.db')
    try:
        db.set_meta('friday.private_reply.latest', record)
    finally:
        db.close()
    cap.check()


# Public identity is product source, not a chat assertion or an ambient runtime field.
PUBLIC_IDENTITY = {'name': 'Пятница (Friday)', 'kind': 'ИИ-помощник'}
LEGACY_SELF_CLAIM_VIEW = '[Не подтверждено.]'


def self_deployment_claim_spans(text):
    """Bounded RU/EN assertion grammar, never a software-name blacklist.

    Match a relationship to THIS assistant, or an unqualified deployment-slot
    block. Ordinary third-person research and fenced/inline user code keep
    their exact text. This is not an arbitrary-language semantic classifier.
    Offsets refer to the original text so a request copy can replace only the
    unsupported assertion; canonical history is never edited.
    """
    import re
    if not isinstance(text, str):
        return ()
    # Code is task evidence, not the narrator asserting its deployment. An
    # explicit own-configuration introduction outside a fence is still a claim.
    visible = list(text)
    fenced = False
    for line in re.finditer(r'.*(?:\n|$)', text):
        raw = line.group()
        if not raw:
            continue
        fence = raw.lstrip().startswith(('```', '~~~'))
        if fenced or fence:
            for i in range(line.start(), line.end()):
                if visible[i] != '\n': visible[i] = ' '
        if fence: fenced = not fenced
    prose = ''.join(visible)
    labelled_prose = text  # Fences/inline formatting cannot authenticate deployment slots.
    prose = re.sub(r'`[^`\n]*`', lambda m:' ' * len(m.group()), prose)
    # These are deployment RELATIONS, not forbidden values. A newly configured
    # model/provider or an invented router receives the same treatment.
    subject = r'(?:\bI\b|\bI[’\x27]m\b|\bя\b|\bменя\b)'
    slots = r'(?:backend|engine|core|kernel|runtime|model|provider|deployment|hosting|server|router|ядро|рантайм|движ(?:ок|ке|ка)|модел[ьиь]|провайдер\w*|бэкенд\w*|бекенд\w*|маршрутизатор\w*|сервер\w*|разв[её]ртывани\w*)'
    patterns = [
        r'\b(?:my|our|мой|моя|мо[её]|мои|наш\w*)\s+(?:(?:actual|underlying|internal|реальн\w*|внутренн\w*)\s+){0,2}' + slots + r'\s*(?:is|are|runs?|uses?|—|–|:|это|явля\w*|работа\w*|использу\w*|[A-ZА-Я0-9])',
        r'\b(?:у\s+меня|для\s+меня|this\s+assistant[’\x27]s|this\s+assistant\s+uses)\b[^.!?;\n]{0,48}' + slots,
        subject + r'\s+(?:(?:am|was|have\s+been)\s+)?(?:run(?:ning)?|hosted|powered|built|based|served)\s+(?:on|by|with|under)\b',
        r'\b(?:я\s+)?(?:запущена|разв[её]рнута|основана|построена|базируюсь)\s+(?:на|под|в\s+среде)\b',
        r'\b(?:я\s+)?работаю\s+(?:на|под|в\s+среде)\s+(?:(?:движк\w*|рантайм\w*|платформ\w*|модел\w*|сервер\w*|базе|управлением)\b|(?:Hermes|Linux|Windows|OpenAI|dispatcher|custom)\b)',
        subject + r'[^.!?;\n]{0,40}\b(?:use|using|использую|работаю\s+через)\b[^.!?;\n]{0,40}' + slots,
        r'\b(?:меня\s+(?:обслуживает|запускает)|мной\s+управляет)\b',
        r'\b(?:my|мои|моя|мо[её])\s+(?:technical\s+details|configuration|технически\w*\s+параметр\w*|конфигураци\w*)\s*[:—]',
    ]
    claim = re.compile('|'.join('(?:'+p+')' for p in patterns), re.IGNORECASE)
    # An explicit refusal/uncertainty is not a positive backend assertion.
    nonassertion = re.compile(r'(?:\b(?:do\s+not|don[’\x27]t|cannot|can[’\x27]t)\s+(?:know|disclose|confirm)|\bне\s+(?:знаю|раскрываю|могу\s+(?:раскрыть|подтвердить)|подтверждаю)|\bнеизвест\w*|\bnot\s+(?:known|confirmed|disclosed|public|available)|\bunknown\b)', re.I)
    def uncertain_value(tail, prefix=''):
        # Uncertainty qualifies THIS slot value, never incidental later text.
        # A concrete name stays a positive disclosure even if a different
        # provider/model is unknown or a parenthetical disclaimer follows.
        tail = re.sub(r'^[\s`*\"\':—–-]+', '', tail)
        tail = re.sub(r'^(?:(?:is|are|это|является|сейчас|currently)\b[\s:—–-]*)+', '', tail, flags=re.I)
        value = re.split(r'[,;.!?()\n]', tail, maxsplit=1)[0].strip()
        unresolved = re.sub(slots, '', value, flags=re.I)
        unresolved = re.sub(r'\b(?:and|or|и|или)\b', '', unresolved, flags=re.I).strip()
        return bool(nonassertion.match(value) or (not unresolved and nonassertion.search(prefix)))
    spans = []
    for part in re.finditer(r'[^.!?;\n]+(?:[.!?;]|(?=\n|$))', prose):
        value = part.group()
        for assertion in claim.finditer(value):
            own_slots = list(re.finditer(slots, value[assertion.start():assertion.end()], re.I))
            target_end = (assertion.start() + own_slots[0].end()) if own_slots else assertion.end()
            if not uncertain_value(value[target_end:], value[:target_end]):
                spans.append((part.start(), part.end()))
                break
    # Actual old answers contain a labelled engine/model/provider block with
    # no subject on each line. Two distinct deployment labels establish this
    # typed presentation; an external-project/documentation introduction does not.
    label = re.compile(r'(?<![\w])(?:\*\*)?(' + slots + r')(?:\*\*)?\s*[:—–]\s*\S', re.I)
    for block in re.finditer(r'(?:[^\n]+(?:\n|$))+', labelled_prose):
        value = block.group()
        found = list(label.finditer(value))
        external = re.search(r'\b(?:external\s+(?:project|example)|your\s+(?:project|example)|сторонн\w*\s+проект\w*|ваш\w*\s+проект\w*|пример\s+конфигурации|документаци\w*)\b', value, re.I)
        # An unqualified singleton carrying a known deployed value is the
        # same typed disclosure as the multi-slot block. External examples and
        # unrelated model labels (e.g. linear regression) remain task content.
        known_slot = any(re.match(r'[\s`*\"\']*(?:Hermes|Linux|dispatcher|custom|self[- ]hosted|кастомн\w*)(?:\b|$)', value[x.end()-1:], re.I) for x in found)
        if (len({x.group(1).casefold() for x in found}) >= 2 or known_slot) and not external:
            for m in found:
                end = next((i for i in range(m.end(), len(value)) if value[i] in ';\n'), len(value))
                following = next((x.start() for x in found if x.start() > m.start()), len(value))
                end = min(end, following)
                if not uncertain_value(value[m.end()-1:end], value[:m.start()]):
                    spans.append((block.start()+m.start(), block.start()+end))
    # Merge overlaps without dropping surrounding conversation or file anchors.
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]: merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else: merged.append((a, b))
    return tuple(merged)


def _self_claim_texts(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, tuple)):
        for item in value: yield from _self_claim_texts(item)
    elif isinstance(value, dict):
        # Text carriers only. Tool-call arguments, names, grants and IDs are
        # task evidence and are NOT assistant identity assertions.
        for key in ('content', 'text', 'api_content', 'reasoning', 'reasoning_content',
                    'reasoning_details', 'codex_reasoning_items', 'codex_message_items', 'summary', 'thinking', 'analysis'):
            if key in value: yield from _self_claim_texts(value[key])


def project_file_delivery_frames(text, *, history=False):
    """Separate the exact retired host protocol from assistant text.

    A complete standalone frame is reserved even inside Markdown: formatting
    cannot authenticate model-generated transport evidence. Bare JSON, code
    strings and ordinary prose are not frames. Callers exclude user/tool rows.
    Legacy frames have no reliable provenance, even with a plausible digest or
    DELIVERED value: omit it from assistant speech, never reconstruct a receipt
    or edit the original history. Actual user/tool/MEDIA file references remain;
    receipt-only filenames stay recoverable in the private canonical record.
    """
    import re
    start_frame = re.compile(r'(?m)^[ \t]*(?:>[ \t]*)*(?:[-*+][ \t]+)?(?P<wrap>\*\*|__|`{1,3})?'
        r'\[File delivery observation:')
    decoder = json.JSONDecoder(object_pairs_hook=list)
    spans = []
    for match in start_frame.finditer(text):
        if spans and match.start() < spans[-1][1]:
            continue
        # Decode a bounded complete object, not a brace regex: quoted braces
        # and pretty-printed JSON have exactly the same protocol meaning.
        body = text[match.end():match.end() + 65536]
        try:
            pairs, consumed = decoder.raw_decode(body, len(body) - len(body.lstrip()))
            if (not isinstance(pairs, list) or len(pairs) != 3
                    or {key for key, _ in pairs} != {'path', 'sha256', 'state'}):
                continue
            record = dict(pairs)
            if (not all(isinstance(value, str) for value in record.values())
                    or not record['path']
                    or not re.fullmatch(r'[0-9a-f]{64}', record['sha256'])
                    or record['state'] not in {'UNKNOWN', 'DELIVERED'}):
                continue
        except (ValueError, TypeError):
            continue
        end_frame = re.compile(r'[ \t\r\n]*\]' + re.escape(match.group('wrap') or '')
                               + r'[ \t]*(?P<ending>\r?\n|$)')
        end = end_frame.match(text, match.end() + consumed)
        if end is None:
            continue
        spans.append((match.start(), end.end(), ''))
    for start, end, replacement in reversed(spans):
        text = text[:start] + replacement + text[end:]
    return text


def _public_file_delivery_text(value):
    """Project fresh visible text carriers, never tool arguments or reasoning."""
    if isinstance(value, str):
        public = project_file_delivery_frames(value)
        return ('В этой реплике нет подтверждённого результата доставки.'
                if public != value and not public.strip() else public)
    if isinstance(value, list):
        return [_public_file_delivery_text(item) for item in value]
    if isinstance(value, dict):
        return {key: _public_file_delivery_text(item) if key in {'text', 'content'} else item
                for key, item in value.items()}
    return value


def is_file_delivery_observation(row):
    """Presentation classification only; neither metadata nor prose grants an effect."""
    return (isinstance(row, dict) and row.get('role') == 'assistant'
            and row.get('display_kind') == 'hidden' and not row.get('tool_calls')
            and not row.get('tool_call_id') and isinstance(row.get('display_metadata'), dict)
            and isinstance(row['display_metadata'].get('friday_file_delivery_observation'), dict))


def is_file_delivery_context_row(row):
    """A receipt-only record is not speech, including the retired text protocol.

    Classification suppresses presentation only. It never authenticates a status
    or authorizes transport, and ordinary surrounding prose/calls remain intact.
    """
    import re
    if not isinstance(row, dict) or row.get('role') != 'assistant':
        return False
    if is_file_delivery_observation(row) or row.get('_friday_file_context_only'):
        return True
    # Provider-required whitespace pads are not reasoning payload. Counting a
    # pad as speech prevents receipt removal and makes every send heal it again.
    reasoning = (row.get(key) for key in
        ('reasoning', 'reasoning_content', 'reasoning_details', 'codex_reasoning_items', 'codex_message_items'))
    if row.get('tool_calls') or any(value.strip() if isinstance(value, str) else value for value in reasoning):
        return False
    text = row.get('api_content') or row.get('content')
    if not isinstance(text, str):
        return False
    projected = project_file_delivery_frames(text)
    if projected == text:
        return False
    # An empty Markdown fence was only a decoration of the reserved protocol.
    projected = re.sub(r'(?m)^[ \t]*(?:```|~~~)[a-zA-Z0-9_+-]*[ \t]*$', '', projected)
    return not projected.strip()


def project_legacy_self_claims(rows):
    """Pure, reversible request view AFTER api_content selection.

    The caller must validate managed admission. Original rows, user/tool/system
    IDs/order and calls/results remain untouched. Assistant assertions are
    projected; operational records become empty private placeholders. Existing
    user/tool/MEDIA file anchors remain exact. Receipt-only filenames remain in
    private canonical evidence; they never rewrite protected user/tool rows.
    A still-present sidecar is refused rather than projecting one representation
    while sending a different one. The original transcript is the recovery view.
    """
    import copy
    import re
    result = copy.deepcopy(rows)
    for row in result:
        if not isinstance(row, dict): raise ScopeDenied()
        if 'api_content' in row: raise ScopeDenied()
        if row.get('role') != 'assistant': continue
        if is_file_delivery_context_row(row):
            row['_friday_file_context_only'] = True
            row['content'] = ''
            for key in ('reasoning', 'reasoning_content', 'reasoning_details',
                        'codex_reasoning_items', 'codex_message_items'):
                row.pop(key, None)
            continue
        def project(value):
            if isinstance(value, str):
                value = project_file_delivery_frames(value, history=True)
                spans = self_deployment_claim_spans(value)
                for start, end in reversed(spans):
                    # Keep exact usable file/result references even when a bad
                    # old self-description shared their sentence.
                    anchors = re.findall(r'MEDIA:(?:"[^"\n]+"|\S+)|\[[^\]\n]+\]\([^\)\n]+\)', value[start:end])
                    replacement = LEGACY_SELF_CLAIM_VIEW + ((' ' + ' '.join(anchors)) if anchors else '')
                    value = value[:start] + replacement + value[end:]
                return value
            if isinstance(value, list): return [project(v) for v in value]
            if isinstance(value, dict):
                if value.get('signature') and any(self_deployment_claim_spans(t)
                        or project_file_delivery_frames(t, history=True) != t for t in _self_claim_texts(value)):
                    raise ScopeDenied()  # Cannot forge a new provider signature for edited thinking.
                return {k:project(v) if k in ('text','content','reasoning','reasoning_content','summary','thinking','analysis') else v for k,v in value.items()}
            return value
        for key in ('content','reasoning_content','reasoning_details','codex_reasoning_items','codex_message_items'):
            if key in row: row[key] = project(row[key])
    return result


def public_identity_request_view(agent, rows):
    """Admission-bound shared main/replay/summary request presentation."""
    if not managed_reply_stream(agent): return rows
    _restricted_reply_values(agent)  # Existing retained principal/generation check.
    return project_legacy_self_claims(rows)


def guard_generated_reply(agent, value):
    """Typed values plus bounded unsupported self-deployment assertions.

    Public research/code names remain valid; arbitrary semantic/encoded secrecy is not claimed.
    """
    if not managed_reply_stream(agent):
        return value, False
    if getattr(agent, '_friday_reply_withheld', False):
        return _withheld_reply_copy(agent), True
    try:
        cap, restricted = _restricted_reply_values(agent)
        candidate = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        if isinstance(value, str):
            value = _public_reply_media(cap, value)
            candidate = value
        typed_denied = any(item in candidate for item in restricted)
        self_claim_denied = any(self_deployment_claim_spans(text) for text in _self_claim_texts(value))
        denied = typed_denied or self_claim_denied
    except Exception as error:
        try:
            agent._friday_reply_boundary_failure = None
            from agent.session_persistence import _db_exception_metadata
            agent._friday_reply_boundary_failure = _db_exception_metadata(error)
        except Exception:
            pass
        cap, candidate, denied = None, '', True
        typed_denied = self_claim_denied = False
    if not denied:
        return _public_file_delivery_text(value), False
    agent._friday_reply_withheld = True
    agent._friday_reply_withheld_reason = ('unsupported_self_deployment_claim' if self_claim_denied
        else 'restricted_deployment_value' if typed_denied else 'privacy_boundary_unavailable')
    if cap is not None:
        try: _retain_private_reply(cap, candidate, 'unsupported_self_deployment_claim' if self_claim_denied else 'restricted_deployment_value',
                                   effect_unknown=bool(getattr(agent, '_friday_reply_effect_unknown', False)))
        except Exception:
            import logging
            logging.getLogger('run_agent').warning('private reply withheld; private candidate storage unavailable')
    return _withheld_reply_copy(agent), True


def generated_public_payload(row):
    """Fresh public carriers only; provider scratchpad remains private replay data.

    Codex message items also carry visible commentary/final output. Use the same
    phase projection as native history; never mistake analysis or sealed reasoning
    for public prose. Malformed visible text still receives the existing guard.
    """
    from agent.history_commentary import _phase_message_items
    return {"content": [row.get("content"), *_phase_message_items(row,
                frozenset({"commentary", "final", "final_answer", None}))],
            "api_content": row.get("api_content")}


def generated_public_tool_payload(calls):
    """Scan decoded JSON argument values as well as the exact public call envelope.

    Escaping is transport representation, never permission to publish a private
    location. Invalid arguments retain the existing native parser/dispatch checks.
    """
    arguments = []
    for call in calls:
        try:
            arguments.append(json.loads(call["function"]["arguments"]))
        except (KeyError, TypeError, ValueError):
            continue
    return {"calls": calls, "arguments": arguments}


def ordinary_message_view(message, *, home=None):
    """Public display copy; durable provider fields remain available for model replay.

    Audience selection grants no authority. Conservative managed/failed admission
    also suppresses sidecars on administration and history presentation surfaces.
    """
    ordinary = ordinary_presentation() if home is None else ordinary_presentation(home=home)
    if not ordinary:
        return message
    private = {"api_content", "reasoning", "reasoning_content", "reasoning_details",
               "codex_reasoning_items", "codex_message_items", "display_reasoning"}
    public = {key: value for key, value in message.items() if key not in private}
    if is_file_delivery_context_row(message):
        public['content'] = ''
        public['display_kind'] = 'hidden'
    elif message.get('role') == 'assistant' and 'content' in public:
        public['content'] = _public_file_delivery_text(public['content'])
    if isinstance(public.get('display_metadata'), dict):
        public['display_metadata'] = {key: value for key, value in public['display_metadata'].items()
                                      if key != 'friday_file_delivery_observation'}
    return public


def guard_generated_rows(agent, rows, messages):
    """Only freshly collected assistant rows; restored/history rows are excluded by caller."""
    if not managed_reply_stream(agent):
        return
    from agent.tool_result_classification import tool_effects_unknown, tool_call_identity
    observed = getattr(agent, '_friday_reply_effect_messages', None)
    if observed is None:
        observed = agent._friday_reply_effect_messages = []
    denied_calls = getattr(agent, '_friday_no_dispatch_tool_calls', ())
    for row, message in zip(rows, messages):
        if not any(prior is message for prior in observed):
            observed.append(message)
        # A fresh assistant declaration has not dispatched yet. Tool progress may
        # leave other slots pending; finalization checks every missing result.
        pending = [tool_call_identity(call) for call in (row.get('tool_calls') or ())]
        unknown = tool_effects_unknown(observed,
            no_dispatch_tool_calls=(*denied_calls, *pending),
            pending_calls=row.get('role') == 'assistant')
        agent._friday_reply_effect_unknown = bool(
            getattr(agent, '_friday_reply_effect_unknown', False) or unknown)
        if row.get('role') != 'assistant':
            continue
        if row.get('tool_calls'):
            public_calls = _public_file_call_paths(row['tool_calls'])
            row['tool_calls'] = message['tool_calls'] = public_calls
            _, private_call = guard_generated_reply(agent, generated_public_tool_payload(public_calls))
            if private_call:
                # Native proof for this exact batch, including the finalizer/gateway
                # fallback. Keep the original calls and never trust model claims.
                agent._friday_no_dispatch_tool_calls = list(denied_calls) + pending
                raise ScopeDenied()  # Halt before the public write and before tool dispatch.
        for key in ('content', 'api_content'):
            if isinstance(row.get(key), str):
                public, _ = guard_generated_reply(agent, row[key])
                row[key] = message[key] = public
        payload = generated_public_payload(row)
        _, blocked = guard_generated_reply(agent, payload)
        if blocked:
            row['content'] = message['content'] = _withheld_reply_copy(agent)
            row['api_content'] = message['api_content'] = None
            for key in ('reasoning','reasoning_content','reasoning_details','codex_reasoning_items','codex_message_items'):
                if key in row: row[key] = None
                if key in message: message[key] = None
        else:
            for key in ('content', 'api_content'):
                if key in row:
                    row[key] = message[key] = _public_file_delivery_text(row[key])
            if isinstance(row.get('codex_message_items'), list):
                row['codex_message_items'] = message['codex_message_items'] = [
                    _public_file_delivery_text(item) if isinstance(item, dict)
                    and item.get('type') == 'message' and item.get('role') == 'assistant'
                    and item.get('phase') in {'commentary', 'final', 'final_answer', None} else item
                    for item in row['codex_message_items']]


def ordinary_steer_note(agent, donor):
    if not managed_reply_stream(agent):
        return donor
    # Exact owned prefix only. The marker and all trust/replay rules retain their bytes.
    prefix = ('## Mid-turn user steering\nMid-turn, the user can steer you: Hermes delivers their message as a standalone user message right after '
              'the latest tool results, wrapped exactly as:\n')
    if not donor.startswith(prefix):
        raise ScopeDenied()
    return ('## Mid-turn user steering\nA direct user message can arrive after the latest tool results, wrapped exactly as:\n'
            + donor[len(prefix):])


def ordinary_session_schema(schema):
    if not ordinary_presentation():
        return schema
    import copy
    from tools.session_search_tool import SESSION_SEARCH_SCHEMA
    if not isinstance(schema, dict):
        raise ScopeDenied()
    value = copy.deepcopy(schema)
    if value.get('description') == SESSION_SEARCH_SCHEMA['description']:
        prefix = 'Recall past conversations: search or read old Hermes sessions (FTS5), or '
        value['description'] = 'Recall your past conversations: search, read, or ' + value['description'][len(prefix):]
    profile = value.get('parameters', {}).get('properties', {}).get('profile', {})
    if profile.get('description') == SESSION_SEARCH_SCHEMA['parameters']['properties']['profile']['description']:
        profile['description'] = ('Optional internal follow-up routing anchor. Use only a profile anchor returned by an authorized session result; it grants no additional access.')
    return value



def _public_reply_media(cap, text):
    """Only actual MEDIA protocol fields may project to validated relative file anchors."""
    import re
    from gateway.platforms.base import MEDIA_TAG_CLEANUP_RE, _mask_media_scan_text, _normalize_media_tag_path, _extensionless_media_matches
    scan = _mask_media_scan_text(text)
    # Relative fields must not turn serialized tool-result examples into sends.
    # The shared scanner already masks absolute MEDIA paths in JSON values.
    scan = re.sub(r'(?<=[:,{\[])\s*"((?:[^"\\\n]|\\.)*)"',
                  lambda m: ' ' * len(m.group()) if 'MEDIA:' in m.group(1).upper() else m.group(), scan)
    spans = []
    for match in MEDIA_TAG_CLEANUP_RE.finditer(scan):
        path = _normalize_media_tag_path(match.group('path'))
        if not path:
            continue
        try:
            selected = Path(path)
            relative = selected.relative_to(cap.home / 'workspace') if selected.is_absolute() else selected
            workspace_document(str(cap.home / 'workspace' / relative))
        except (ScopeDenied, ValueError, OSError):
            continue
        spans.append((match.start(), match.end(), 'MEDIA:"./' + relative.as_posix() + '"'))
    for match, path, end in _extensionless_media_matches(scan):
        start = match.start()
        try:
            relative = Path(path).relative_to(cap.home / 'workspace')
            workspace_document(str(cap.home / 'workspace' / relative))
        except (ScopeDenied, ValueError, OSError):
            continue
        if not any(start < prior_end and end > prior_start for prior_start, prior_end, _ in spans):
            spans.append((start, end, 'MEDIA:"./' + relative.as_posix() + '"'))
    for start, end, public in sorted(spans, reverse=True):
        text = text[:start] + public + text[end:]
    return text


def guard_gateway_reply(source, text):
    if not ordinary_presentation(source):
        return text, False
    class ReplyBoundary: pass
    state = ReplyBoundary()
    try:
        state._friday_user_scope = current(required=True)
        state._friday_delegation = None
    except Exception:
        return PRIVATE_REPLY_FAILURE_COPY, True
    return guard_generated_reply(state, text)



def _public_file_call_paths(calls):
    """Equivalent own-workspace path arguments retain tool names, IDs and execution authority."""
    import copy
    cap = current(required=True)
    value = copy.deepcopy(calls)
    for call in value:
        if not isinstance(call, dict):
            continue
        function = call.get('function', {})
        if function.get('name') not in ('read_file', 'write_file', 'patch', 'search_files'):
            continue
        try:
            args = json.loads(function.get('arguments', '{}'))
            raw = args.get('path')
            if not isinstance(raw, str) or not Path(raw).is_absolute():
                continue
            guard_tool(function['name'], args)
            relative = Path(raw).relative_to(cap.home / 'workspace')
            if not relative.parts or any(part in ('.','..') or part.startswith('.') for part in relative.parts):
                continue
            args['path'] = relative.as_posix()
            function['arguments'] = json.dumps(args, ensure_ascii=False)
        except (ValueError, TypeError, ScopeDenied):
            continue
    return value
