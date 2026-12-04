"""Inbound attachment re-homing for multiplexed gateways (moved out of ``gateway/run_inbound.py``)."""

from __future__ import annotations

import asyncio
import logging
import hashlib
import json
import os
import re
import shutil
import stat
import time
import uuid
from contextlib import contextmanager, nullcontext
from contextvars import Context, copy_context
from dataclasses import dataclass, field
from threading import Event
from pathlib import Path
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from gateway.platforms.event import MessageEvent

# Log-record parity with the origin module.
logger = logging.getLogger("gateway.run")

# Match the ordinary own-workspace read_file backend. A cache receipt is never
# a capability to expose an arbitrary host file or an unbounded download.
READABLE_ATTACHMENT_BYTES = 1_000_000
_ODT_MIME = "application/vnd.oasis.opendocument.text"
_D16_SEED_PUBLICATION = "_friday_published_d16_seed_input"
_ODT_PUBLICATION = "_friday_published_odt_input"
_F04_PDF_PUBLICATION = "_friday_published_f04_pdf_input"
_F04_PDF_PENDING = "_friday_pending_f04_pdf_input"


@dataclass(frozen=True, slots=True)
class PublishedXLSXInput:
    """Host evidence from the verified workspace file descriptor."""

    path: Path
    sha256: str
    size_bytes: int
    source_identity: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class _AttachmentProjection:
    original_paths: tuple[str, ...]
    original_text: str | None
    paths: tuple[str, ...]
    text: str | None
    receipts: tuple[tuple[str, dict], ...]

    def apply(self, event, cap):
        from hermes_cli.friday_user_scope import ScopeDenied

        if tuple(event.media_urls) != self.original_paths or event.text != self.original_text:
            raise ScopeDenied()
        event._telegram_media_receipts.update(self.receipts)
        event.text = self.text
        event.media_urls = list(self.paths)
        # This only presents the verified path. It does not grant file access.
        event._friday_owned_attachment_paths = (cap, frozenset(self.paths))


@dataclass(slots=True)
class _DocxWorkspacePublication:
    """One publication and its factual outcome, owned by the current admitted event."""

    cutoff: float
    authorization_context: Context | None
    check_current: Callable[[], bool]
    stopped: Event
    attachment: tuple[str, str, str, str] | None = None
    attempted: bool = False
    skipped: bool = False
    link_attempted: bool = False
    link_inode: tuple[int, int] | None = None
    already_present: bool = False
    parent_synced: bool = False
    received_created: bool = False
    directory_synced: bool = False
    closed: bool = False
    confirmed: bool = False
    failure: type[Exception] | None = None
    event: object | None = None
    owner: object | None = None
    evidence: PublishedXLSXInput | None = None
    directories: tuple[tuple[int, int], tuple[int, int]] | None = None
    projected_files: tuple[PublishedXLSXInput, ...] = ()
    file_effects: dict[str, tuple[str, tuple[int, int] | None]] = field(default_factory=dict)
    verified_files: dict[str, PublishedXLSXInput] = field(default_factory=dict)
    synced_files: set[str] = field(default_factory=set)
    projection: _AttachmentProjection | None = None

    def check(self, *, deadline=True):
        from hermes_cli.friday_user_scope import _ScopeCancelled, _ScopeDeadlineExceeded

        if self.stopped.is_set() or not self.check_current():
            raise _ScopeCancelled()
        if deadline and time.monotonic() >= self.cutoff:
            raise _ScopeDeadlineExceeded()

    @contextmanager
    def hold(self, event, cap):
        self.attempted = True
        self.event, self.owner = event, cap
        self.check()
        pending_error = None
        with cap._retain_workspace_publication(
            cutoff=self.cutoff, authorization_context=self.authorization_context,
        ) as check_authority:
            def check():
                self.check()
                check_authority()
                self.check()

            try:
                yield check
            except BaseException as cause:
                # Native close is a separate observation from the publication.
                pending_error = cause
        self.closed = True
        if pending_error is not None:
            raise pending_error

    def project(self, event):
        from hermes_cli.friday_user_scope import ScopeDenied

        if self.event is not event or not self.closed or self.projection is None:
            raise ScopeDenied()
        self.check()
        self.projection.apply(event, self.owner)
        self.projection = None
        self.confirmed = True

    def verify(self, event, cap):
        from hermes_cli.friday_user_scope import ScopeDenied

        if self.event is not event or self.owner is not cap:
            raise ScopeDenied()
        if not self.confirmed:
            raise (self.failure or ScopeDenied)()
        # The original cutoff covers publication. An already confirmed event
        # can re-read its pinned bytes under current access without publishing.
        self.check(deadline=False)
        if (self.evidence is None or self.directories is None
                or event.media_urls != [str(evidence.path) for evidence in self.projected_files]
                or not all(_verify_published_input(cap, evidence, expected_directories=self.directories)
                           for evidence in self.projected_files)):
            raise ScopeDenied()
        self.check(deadline=False)


@dataclass(frozen=True, slots=True)
class PublishedD01RTFInput:
    """Private custody of the original publication in its admitted workspace."""

    evidence: PublishedXLSXInput
    directories: tuple[tuple[int, int], tuple[int, int]]
    owner: object


@dataclass(frozen=True, slots=True)
class PublishedODTInput:
    """Original Telegram ODT custody. Only the stock codec can establish encryption."""

    evidence: PublishedXLSXInput
    directories: tuple[tuple[int, int], tuple[int, int]]
    owner: object
    chat_id: str
    thread_id: str
    upload_message: str
    file_id: str
    file_unique_id: str


def _file_identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_nlink, info.st_uid, info.st_gid)


def _owned(info, *, directory=False):
    from hermes_cli.friday_user_scope import ScopeDenied
    if (info.st_uid != os.getuid() or info.st_mode & 0o077
            or (directory and not stat.S_ISDIR(info.st_mode))
            or (not directory and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1))):
        raise ScopeDenied()


def _absolute_directory(path):
    """Pin every component; O_NOFOLLOW on just the leaf misses parent escapes."""
    from hermes_cli.friday_user_scope import ScopeDenied
    path = Path(path)
    if not path.is_absolute() or any(p in {'.', '..'} for p in path.parts):
        raise ScopeDenied()
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        _owned(os.fstat(fd), directory=True)
        return fd
    except BaseException:
        os.close(fd)
        raise


def _verified_bytes(directory, parts, content, *, capture_path=None, optional_capture=False):
    from hermes_cli.friday_user_scope import ScopeDenied
    fd = os.dup(directory)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
            _owned(os.fstat(fd), directory=True)
        item = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            before = os.fstat(item)
            _owned(before)
            if before.st_size != content['size_bytes']:
                raise ScopeDenied()
            data = bytearray()
            while len(data) <= content['size_bytes']:
                chunk = os.read(item, min(65536, content['size_bytes'] + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
            after = os.fstat(item)
            _owned(after)
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                    after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise ScopeDenied()
            digest = hashlib.sha256(data).hexdigest()
            if len(data) != content['size_bytes'] or digest != content['sha256']:
                raise ScopeDenied()
            if capture_path is not None:
                try:
                    identity = _file_identity(after)
                    named = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
                    if identity != _file_identity(before) or identity != _file_identity(named):
                        raise ScopeDenied()
                    return PublishedXLSXInput(capture_path, digest, len(data), identity)
                except OSError:
                    if not optional_capture:
                        raise
                    return None
            return bytes(data)
        finally:
            os.close(item)
    finally:
        os.close(fd)


def _staging_name_matches(directory, name, item):
    try:
        named = os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return os.path.samestat(named, os.fstat(item))


def _publish_received(directory, name, data, content, *, capture_path=None, optional_capture=False,
                      private_docx_stage=False, docx_publication=None, primary_docx=False, check_before_link=None):
    """Publish complete bytes without replacing an existing user file."""
    from hermes_cli.friday_user_scope import ScopeDenied
    # The confined reader reserves dot-prefixed names. Keep both names on the same dirfd.
    prefix = '.friday-docx-' if private_docx_stage else 'incoming_'
    temporary = prefix + uuid.uuid4().hex
    item = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                   0o600, dir_fd=directory)
    try:
        try:
            with os.fdopen(item, 'wb', closefd=False) as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if private_docx_stage:
                _owned(os.fstat(item))
                if not _staging_name_matches(directory, temporary, item):
                    raise ScopeDenied()
            if docx_publication is not None:
                staged_inode = _directory_identity(os.fstat(item))
                check_before_link()
                docx_publication.file_effects[name] = ("attempted", staged_inode)
                if primary_docx:
                    docx_publication.link_attempted = True
            created = True
            try:
                os.link(temporary, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
            except FileExistsError:
                created = False
                if docx_publication is not None:
                    docx_publication.file_effects[name] = ('existing', None)
                    if primary_docx:
                        docx_publication.already_present = True
            else:
                if docx_publication is not None:
                    docx_publication.file_effects[name] = ("linked", staged_inode)
                    if primary_docx:
                        docx_publication.link_inode = staged_inode
        finally:
            if not private_docx_stage or _staging_name_matches(directory, temporary, item):
                os.unlink(temporary, dir_fd=directory)
        # Also verifies an existing deterministic name on retries; never trust an
        # existing pathname just because its name contains a digest.
        verified = _verified_bytes(directory, (name,), content, capture_path=capture_path,
                                   optional_capture=optional_capture)
        if capture_path is not None and verified is not None and created:
            try:
                if verified.source_identity != _file_identity(os.fstat(item)):
                    raise ScopeDenied()
            except OSError:
                if not optional_capture:
                    raise
                verified = None
        if docx_publication is not None and verified is not None:
            docx_publication.verified_files[name] = verified
        if primary_docx:
            docx_publication.evidence = verified
        os.fsync(directory)
        if docx_publication is not None:
            docx_publication.synced_files.add(name)
        if primary_docx:
            docx_publication.directory_synced = True
            if not created:
                # An unproved existing file is a fact, not a receipt for this event.
                raise ScopeDenied()
        if capture_path is not None and verified is not None:
            return verified, created
    finally:
        os.close(item)


def _direct_odt_upload(event, message):
    raw = event.raw_message
    doc = getattr(raw, "document", None)
    if (event.source.chat_type != "dm" or message.get("chat_id") != message.get("user_id")
            or getattr(event.message_type, "value", None) != "document"
            or getattr(raw, "edit_date", None) is not None
            or getattr(raw, "media_group_id", None) is not None
            or getattr(raw, "forward_origin", None) is not None
            or getattr(raw, "business_connection_id", None) is not None
            or getattr(doc, "mime_type", None) != _ODT_MIME):
        return None
    media = message.get("media")
    if not isinstance(media, list) or len(media) != 1 or not isinstance(media[0], dict):
        return None
    item = media[0]
    origin = item.get("origin")
    if not isinstance(origin, dict) or item.get("mime_type") != _ODT_MIME:
        return None
    file_id = getattr(doc, "file_id", None)
    file_unique_id = getattr(doc, "file_unique_id", None)
    file_size = getattr(doc, "file_size", None)
    if (origin.get("message_id") != message.get("message_id")
            or origin.get("file_id") != file_id or origin.get("file_unique_id") != file_unique_id
            or type(file_size) is not int or file_size <= 0 or origin.get("declared_bytes") != file_size):
        return None
    return (message["chat_id"], message["thread_id"], message["message_id"],
            file_id, file_unique_id)


def _rehome_trueconf_attachments(event, cap):
    from gateway.trueconf_access import valid_id
    from gateway.trueconf_custody import FileReceipt, admitted_route
    from hermes_cli.friday_user_scope import ScopeDenied, _workspace_directory

    route, adapter = admitted_route(event.source, cap)
    receipts = getattr(event, '_trueconf_files', ())
    paths = event.media_urls
    if (not isinstance(receipts, tuple) or not 0 < len(paths) == len(receipts) <= 10
            or event.message_id != route.message or len(set(paths)) != len(paths)):
        raise ScopeDenied()
    workspace = cap.home / 'workspace'
    received = workspace / 'received'
    staged = []
    for raw, receipt in zip(paths, receipts, strict=True):
        if (type(receipt) is not FileReceipt or not valid_id(receipt.file_id)
                or type(receipt.size) is not int or not 0 <= receipt.size <= READABLE_ATTACHMENT_BYTES
                or not re.fullmatch('[0-9a-f]{64}', receipt.sha256)):
            raise ScopeDenied()
        content = {'size_bytes': receipt.size, 'sha256': receipt.sha256}
        name = re.sub(r'[^A-Za-z0-9_.-]', '_', receipt.name).lstrip('.')
        suffix = Path(name).suffix[:12]
        name = Path(name).stem[:140] + suffix
        key = [cap.key, route.chat, route.message, receipt.file_id, receipt.sha256]
        digest = hashlib.sha256(json.dumps(key, separators=(',', ':')).encode()).hexdigest()
        dest = received / ('trueconf_' + digest + '_' + (name or 'attachment.bin'))
        if raw == str(dest):
            directory, relative = received, (dest.name,)
        elif raw == receipt.cache_path:
            cache_file = Path(raw)
            if not adapter.permits_cache_path(cache_file):
                raise ScopeDenied()
            directory, relative = cache_file.parent, (cache_file.name,)
        else:
            raise ScopeDenied()
        if not relative or any(part in {'.', '..'} or part.startswith('.') for part in relative):
            raise ScopeDenied()
        fd = _absolute_directory(directory)
        try:
            data = _verified_bytes(fd, relative, content)
        finally:
            os.close(fd)
        staged.append((dest, data, content, receipt))
    root = _workspace_directory(cap)
    try:
        try:
            os.mkdir('received', mode=0o700, dir_fd=root)
        except FileExistsError:
            pass
        child = os.open('received', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
        try:
            _owned(os.fstat(child), directory=True)
            for dest, data, content, _ in staged:
                cap.check()
                _publish_received(child, dest.name, data, content)
        finally:
            os.close(child)
    finally:
        os.close(root)
    event.media_urls = [str(dest) for dest, _, _, _ in staged]
    event._friday_owned_attachment_paths = (cap, frozenset(event.media_urls))
    event._trueconf_published_files = (route, tuple((str(dest), receipt) for dest, _, _, receipt in staged))


def _has_docx_parts(data):
    """Recognize the Word container of MIME-classified bytes without extracting it."""
    from io import BytesIO
    from zipfile import BadZipFile, ZipFile

    if not data.startswith(b"PK\x03\x04"):
        return False
    required = {"[Content_Types].xml", "_rels/.rels", "word/document.xml"}
    try:
        with ZipFile(BytesIO(data)) as package:
            names = package.namelist()
            return all(names.count(name) == 1 for name in required)
    except (BadZipFile, NotImplementedError, UnicodeDecodeError):
        return False


def _rehome_user_attachments(event, cap, *, docx_publication=None, require_docx_owner=False,
                             defer_docx_projection=False):
    """Admitted native Telegram bytes become ordinary files in this user's home.

    Native ingress is captured before changing media paths. Both its SDK-bound
    route/origin and the adapter's download receipt must prove the exact bytes.
    The workspace file plus normal transcript path survive process restarts;
    there is no new file permission, cache allowlist or session-only read grant.
    """
    from gateway.admitted_ingress import admitted_ingress
    from gateway.platforms.base import SUPPORTED_DOCUMENT_TYPES
    from gateway.session_identity import identity_of
    from hermes_cli.friday_user_scope import ScopeDenied, _same_scope, _workspace_directory
    from hermes_constants import get_routing_process_hermes_home
    if docx_publication is not None and docx_publication.attempted:
        docx_publication.verify(event, cap)
        return
    source = event.source
    if getattr(event, '_friday_own_quote_refused', False):
        raise ScopeDenied()
    if source.platform.value == 'trueconf':
        _rehome_trueconf_attachments(event, cap)
        return
    f04_target = getattr(event, '_ordinary_f04_host_target', None)
    pending_pdf = getattr(event, _F04_PDF_PENDING, None)
    if pending_pdf is not None:
        delattr(event, _F04_PDF_PENDING)
    identity = identity_of(source)
    if (not _same_scope(getattr(source, '_friday_user_scope', None), cap)
            or identity is None or identity.transport_inferred or not identity.multiplexed
            or identity.authorization_home != cap.authorization_home or identity.runtime_home != cap.home):
        raise ScopeDenied()
    # This invokes the same native provenance producer as the plugin ingress,
    # even when no post-admission plugin hook is installed.
    proof = admitted_ingress(event, source, '')
    if not isinstance(proof, dict):
        raise ScopeDenied()
    message = proof.get('message')
    if (proof.get('platform') != 'telegram' or cap.principal[0] != 'telegram'
            or proof.get('transport_profile') != cap.principal[1]
            or proof.get('runtime_profile') != cap.profile
            or proof.get('source_profile') not in ('', cap.profile)
            or not isinstance(message, dict)
            or message.get('bot_id') != cap.principal[2] or message.get('user_id') != cap.principal[3]
            or message.get('chat_id') != source.chat_id
            or message.get('thread_id') != (source.thread_id or '')):
        raise ScopeDenied()
    paths = event.media_urls
    media = message.get('media')
    if (not isinstance(paths, list) or not 0 < len(paths) <= 64
            or not isinstance(media, list) or len(media) != len(paths)
            or any(not isinstance(p, str) for p in paths) or len(set(paths)) != len(paths)):
        raise ScopeDenied()
    cache = Path(get_routing_process_hermes_home()) / 'cache'
    workspace = cap.home / 'workspace'
    received = workspace / 'received'
    reply = getattr(getattr(event, 'raw_message', None), 'reply_to_message', None)
    sender = getattr(reply, 'from_user', None)
    own_document = (getattr(reply, 'document', None) is not None
                    and getattr(sender, 'is_bot', None) is True
                    and str(getattr(sender, 'id', '')) == message['bot_id'])
    document = getattr(getattr(event, 'raw_message', None), 'document', None)
    original_name = getattr(document, 'file_name', None)
    declared_mime = getattr(document, 'mime_type', None)
    docx_mime = SUPPORTED_DOCUMENT_TYPES['.docx']
    ordinary_direct = (
        source.chat_type == 'dm' and message['chat_id'] == message['user_id']
        and getattr(event, '_ordinary_dm_ingress_stamp', None) is None
    )
    extensionless_docx = (
        ordinary_direct and isinstance(original_name, str) and original_name
        and not os.path.splitext(original_name)[1]
        and isinstance(declared_mime, str) and declared_mime.lower() == docx_mime
    )
    staged = []
    for raw, item in zip(paths, media):
        if (len(raw) > 4096 or any(ord(c) < 32 for c in raw) or str(Path(raw)) != raw
                or not Path(raw).is_absolute() or not isinstance(item, dict)
                or item.get('local_reference') != raw):
            raise ScopeDenied()
        receipt = event._telegram_media_receipts.get(raw)
        origin, content = item.get('origin'), item.get('content')
        if (not isinstance(receipt, dict) or not isinstance(origin, dict) or not isinstance(content, dict)
                or receipt.get('origin') != {k: v for k, v in origin.items() if k != 'thread_id'}
                or receipt.get('content') != content or set(content) != {'size_bytes', 'sha256'}
                or type(content['size_bytes']) is not int or not 0 <= content['size_bytes'] <= READABLE_ATTACHMENT_BYTES
                or not isinstance(content['sha256'], str) or re.fullmatch('[0-9a-f]{64}', content['sha256']) is None
                or origin.get('bot_id') != message['bot_id'] or origin.get('chat_id') != message['chat_id']
                or origin.get('thread_id') != message['thread_id']
                or origin.get('message_id') not in {message.get('message_id'), message.get('reply_to_message_id')}
                or not all(isinstance(origin.get(k), str) and origin[k] for k in ('file_id', 'file_unique_id'))
                or (origin.get('declared_bytes') is not None and (
                    type(origin['declared_bytes']) is not int or origin['declared_bytes'] != content['size_bytes']))):
            raise ScopeDenied()
        key = {'principal': cap.key, 'chat_id': message['chat_id'], 'thread_id': message['thread_id'],
               'origin': origin, 'content': content}
        digest = hashlib.sha256(json.dumps(key, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        suffix = Path(raw).suffix.lower()
        if re.fullmatch(r'\.[a-z0-9]{1,12}', suffix) is None:
            suffix = '.bin'
        display = re.sub(r'^telegram_[0-9a-f]{64}_', '', Path(raw).name)
        display = re.sub(r'^(?:doc|img|video|audio)_[0-9a-f]{12}_?', '', display)
        stem = re.sub(r'[^A-Za-z0-9_.-]', '_', Path(display).stem).lstrip('.')[:80] or 'attachment'
        destination = received / ('telegram_' + digest + '_' + stem + suffix)
        # Only the actual launch cache or this exact already-staged attachment
        # is readable. A receipt never opens another profile's cache/home.
        if Path(raw) == destination:
            root, relative = received, (destination.name,)
        else:
            root = cache
            try:
                relative = Path(raw).relative_to(cache).parts
            except ValueError:
                raise ScopeDenied() from None
        if not relative or any(p in {'.', '..'} or p.startswith('.') for p in relative):
            raise ScopeDenied()
        root_fd = _absolute_directory(root)
        try:
            data = _verified_bytes(root_fd, relative, content)
        finally:
            os.close(root_fd)
        if (extensionless_docx and root == cache and origin['message_id'] == message['message_id']
                and item['mime_type'] == docx_mime and _has_docx_parts(data)):
            destination = destination.with_suffix('.docx')
        if own_document and origin['message_id'] == message['reply_to_message_id']:
            from gateway.run_plugin_delivery import delivered_document_pin
            try:
                pin = delivered_document_pin(cap, source, origin['message_id'])
                if pin is not None and pin != (content['size_bytes'], content['sha256']):
                    raise ScopeDenied()
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                event._friday_own_quote_refused = True
                raise ScopeDenied() from None
        staged.append((raw, destination, data, content, receipt))
    from gateway.ordinary_dm_ingress import selected_d05_publication, selected_xlsx_publication
    from gateway.ordinary_f04_xlsx import original_scan_publication, selected_publication as selected_f04_xlsx
    capture_s14 = selected_xlsx_publication(event)
    capture_xlsx = ((capture_s14 or selected_f04_xlsx(event)) and len(staged) == 1 and staged[0][1].suffix == '.xlsx'
                   and getattr(document, 'mime_type', None) == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                   and media[0]['origin'].get('message_id') == message.get('message_id')
                   and getattr(document, 'file_id', None) == media[0]['origin']['file_id']
                   and getattr(document, 'file_unique_id', None) == media[0]['origin']['file_unique_id'])
    from gateway.d16_seed_custody import selected_publication as selected_d16_seed
    capture_d16 = (len(staged) == 1 and staged[0][1].suffix == '.docx'
                   and selected_d16_seed(event, message))
    capture_docx = (len(staged) == 1 and staged[0][1].suffix == '.docx'
                    and selected_d05_publication(event, message))
    from gateway.d01_rtf_custody import selected_publication as selected_d01_rtf
    capture_rtf = (len(staged) == 1 and staged[0][1].suffix == '.rtf'
                   and selected_d01_rtf(event, message))
    odt_upload = (_direct_odt_upload(event, message)
                  if len(staged) == 1 and staged[0][1].suffix == ".odt" else None)
    capture_odt = odt_upload is not None
    capture_pdf = (len(staged) == 1 and staged[0][1].suffix == '.pdf'
                   and selected_f04_xlsx(event, suffix='.pdf')
                   and media[0]['origin'].get('message_id') == message.get('message_id')
                   and getattr(document, 'file_id', None) == media[0]['origin']['file_id']
                   and getattr(document, 'file_unique_id', None) == media[0]['origin']['file_unique_id'])
    # The admission hook can publish before bind_turn. Keep that first attempt
    # on this event alone until the normal, bound preparation validates it.
    early_pdf = (f04_target is None and not hasattr(event, '_friday_owned_attachment_paths') and len(staged) == 1
                 and staged[0][1].suffix == '.pdf' and original_scan_publication(event, message))
    observe_pdf = capture_pdf or early_pdf
    capture_c06 = False
    if (len(staged) == 1 and not (capture_xlsx or capture_d16 or capture_docx or capture_rtf or capture_odt or observe_pdf)
            and getattr(event, '_ordinary_dm_ingress_stamp', None) is not None):
        from c06_ingress import selected_publication as selected_c06_publication

        capture_c06 = selected_c06_publication(event, message)
    # Supplemental observation cannot prevent the ordinary attachment from being admitted.
    optional_capture = (capture_c06 or capture_docx or capture_d16 or capture_rtf or capture_odt
                        or observe_pdf or (capture_xlsx and not capture_s14))

    def matches_direct_docx(index):
        origin = staged[index][4]['origin']
        return (
            ordinary_direct and not event.internal and not event._ingress_merged
            and document is not None and event.message_type.value == 'document'
            and media[index]['mime_type'] == docx_mime
            and origin['message_id'] == message['message_id']
            and origin['file_id'] == document.file_id and origin['file_unique_id'] == document.file_unique_id
        )

    direct = [index for index in range(len(staged)) if matches_direct_docx(index)]
    direct_docx = [index for index in direct if staged[index][1].suffix == '.docx']
    if require_docx_owner and direct_docx and docx_publication is None:
        raise ScopeDenied()
    if docx_publication is not None and docx_publication.attachment is not None:
        if len(direct) != 1:
            raise ScopeDenied()
        selected, = direct
        receipt = staged[selected][4]
        origin = receipt['origin']
        attachment = (origin['message_id'], origin['file_id'], origin['file_unique_id'],
                      receipt['content']['sha256'])
        if attachment != docx_publication.attachment:
            raise ScopeDenied()
        # Keep the existing fallback for verified plain bytes with a misleading
        # MIME and extensionless display name. No other loss of the target may
        # route the publication to the generic writer.
        if not direct_docx and (not extensionless_docx or Path(staged[selected][0]).parent == received):
            if not docx_publication.skipped:
                raise ScopeDenied()

    guarded = docx_publication if direct_docx else None
    primary = None
    if guarded is not None:
        if len(direct_docx) != 1 or guarded.skipped:
            raise ScopeDenied()
        primary, = direct_docx
    elif docx_publication is not None:
        docx_publication.skipped = True
        if defer_docx_projection:
            return
    published_input = None
    scoped_files = []
    directories = None
    scope = guarded.hold(event, cap) if guarded is not None else nullcontext(cap.check)
    with scope as check:
        check()
        root_fd = _workspace_directory(cap)
        try:
            try:
                os.mkdir('received', mode=0o700, dir_fd=root_fd)
            except FileExistsError:
                pass
            else:
                if guarded is not None:
                    guarded.received_created = True
                    os.fsync(root_fd)
                    guarded.parent_synced = True
            received_fd = os.open('received', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd)
            try:
                received_info = os.fstat(received_fd)
                _owned(received_info, directory=True)
                if guarded is not None:
                    guarded.directories = (_directory_identity(os.fstat(root_fd)),
                                           _directory_identity(received_info))
                for index, (_, destination, data, content, _) in enumerate(staged):
                    check()
                    published_input = _publish_received(
                        received_fd, destination.name, data, content,
                        capture_path=destination if guarded is not None or capture_xlsx or optional_capture else None,
                        optional_capture=optional_capture, private_docx_stage=index in direct_docx,
                        docx_publication=guarded, primary_docx=index == primary,
                        check_before_link=check if guarded is not None else None,
                    )
                    if guarded is not None:
                        if published_input is None:
                            raise ScopeDenied()
                        scoped_files.append(published_input[0])
                check()
                # Do not publish a path for a directory exchanged during the copy.
                current_fd = _absolute_directory(received)
                try:
                    actual, pinned = os.fstat(current_fd), os.fstat(received_fd)
                    if (actual.st_dev, actual.st_ino) != (pinned.st_dev, pinned.st_ino):
                        raise ScopeDenied()
                finally:
                    os.close(current_fd)
                if published_input is not None:
                    try:
                        current_workspace = _workspace_directory(cap)
                        try:
                            named_workspace = os.stat(workspace, follow_symlinks=False)
                            workspace_info = os.fstat(root_fd)
                            if (not os.path.samestat(workspace_info, os.fstat(current_workspace))
                                    or not os.path.samestat(workspace_info, named_workspace)):
                                raise ScopeDenied()
                            if guarded is not None:
                                for evidence in scoped_files:
                                    leaf = os.stat(evidence.path.name, dir_fd=received_fd, follow_symlinks=False)
                                    if _file_identity(leaf) != evidence.source_identity:
                                        raise ScopeDenied()
                                check()
                            if (guarded is not None or capture_docx or capture_d16 or capture_rtf
                                    or capture_odt or observe_pdf or capture_c06):
                                directories = (_directory_identity(workspace_info), _directory_identity(pinned))
                        finally:
                            os.close(current_workspace)
                    except OSError:
                        if not optional_capture:
                            raise
                        published_input = None
            finally:
                os.close(received_fd)
        finally:
            os.close(root_fd)
    if guarded is not None:
        guarded.check()
        if published_input is None or directories is None or not guarded.directory_synced:
            raise ScopeDenied()
        if guarded.directories != directories:
            raise ScopeDenied()
        guarded.projected_files = tuple(scoped_files)
        guarded.projection = _attachment_projection(event, staged, workspace, message)
        if not defer_docx_projection:
            guarded.project(event)
        return

    # Host-only F04 evidence consumes the exact immutable values just verified
    # above. It never opens a receipt path or changes ordinary presentation.
    from gateway.ordinary_f04_bridge import capture_verified_ingress
    capture_verified_ingress(event, proof, staged)
    _attachment_projection(event, staged, workspace, message).apply(event, cap)
    if early_pdf:
        raw, destination, _, _, _ = staged[0]
        original = None
        if published_input is not None and published_input[1] and Path(raw) != destination:
            original = (event, cap, destination, published_input[0], directories)
        setattr(event, _F04_PDF_PENDING, (source, event._ordinary_f04_original_stamp, original))
    elif capture_pdf:
        raw, destination, _, _, _ = staged[0]
        if (published_input is None or f04_target['receipt'] is None
                or f04_target['row']['error'] is not None or f04_target['row']['disarmed']):
            setattr(event, _F04_PDF_PUBLICATION, None)
        elif pending_pdf is not None:
            original_source, original_stamp, original = pending_pdf
            evidence, created = published_input
            if (original is None or original[0] is not event or original[1] is not cap
                    or source is not original_source
                    or getattr(event, '_ordinary_f04_original_stamp', None) is not original_stamp
                    or created or Path(raw) != destination or original[2:] != (destination, evidence, directories)):
                original = None
            setattr(event, _F04_PDF_PUBLICATION, original)
        else:
            _remember_published_input(event, cap, destination, published_input, _F04_PDF_PUBLICATION, directories)
    elif capture_rtf:
        if published_input is None:
            event._friday_published_d01_rtf_input = None
        else:
            _remember_published_input(event, cap, staged[0][1], published_input,
                                      '_friday_published_d01_rtf_input', directories)
    elif capture_d16:
        if published_input is None:
            setattr(event, _D16_SEED_PUBLICATION, None)
        else:
            _remember_published_input(event, cap, staged[0][1], published_input,
                                      _D16_SEED_PUBLICATION, directories)
    elif capture_docx:
        if published_input is None:
            event._friday_published_docx_input = None
        else:
            _remember_published_input(event, cap, staged[0][1], published_input,
                                      '_friday_published_docx_input', directories)
    elif capture_odt:
        if published_input is None:
            setattr(event, _ODT_PUBLICATION, None)
        else:
            _remember_published_input(event, cap, staged[0][1], published_input,
                                      _ODT_PUBLICATION, directories, odt_upload)
    elif capture_c06:
        if published_input is None:
            event._friday_published_c06_input = None
        else:
            _remember_published_input(event, cap, staged[0][1], published_input,
                                      '_friday_published_c06_input', directories)
    elif published_input is not None:
        _remember_published_input(event, cap, staged[0][1], published_input,
                                  '_friday_published_xlsx_input')
    elif optional_capture:
        event._friday_published_xlsx_input = None


def _attachment_projection(event, staged, workspace, message):
    rewritten = []
    retained = []
    text = event.text
    for index, (raw, destination, _, _, receipt) in enumerate(staged):
        rewritten.append(str(destination))
        # Keep the origin receipt too. Remapping a verified byte copy lets the
        # native producer prove this same event on an idempotent second call.
        retained_receipt = {'origin': dict(receipt['origin']), 'content': dict(receipt['content'])}
        photo_selection = receipt.get('selected_photo')
        if isinstance(photo_selection, dict):
            # Preserve the host-only getFile witness across early re-home.
            retained_receipt['selected_photo'] = dict(photo_selection)
        presentation = receipt.get('presentation')
        if isinstance(presentation, dict):
            retained_presentation = {}
            original_filename = presentation.get('original_filename')
            if isinstance(original_filename, str):
                retained_presentation['original_filename'] = original_filename
            delivery = presentation.get('telegram_delivery')
            if delivery in ('photo', 'document'):
                retained_presentation['telegram_delivery'] = delivery
            if retained_presentation:
                retained_receipt['presentation'] = retained_presentation
        retained.append((str(destination), retained_receipt))
        if not text:
            continue
        mime = event.media_types[index] if index < len(event.media_types) else None
        if not (mime or "").lower().startswith("image/"):
            text = text.replace(raw, str(destination))
        elif receipt['origin']['message_id'] == message.get('reply_to_message_id'):
            # Telegram only appends this terminal note for a cached replied-to
            # image. Keep the authored text and every other path literal intact.
            note = text.rsplit("\n\n", 1)[-1]
            note_suffix = f"' saved at: {raw}]"
            if note.startswith("[Replied-to image '") and note.endswith(note_suffix):
                relative = destination.relative_to(workspace).as_posix()
                text = text.removesuffix(note_suffix) + f"' saved at: {relative}]"
    return _AttachmentProjection(tuple(event.media_urls), event.text, tuple(rewritten), text, tuple(retained))


def _directory_identity(info):
    return info.st_dev, info.st_ino


def _remember_published_input(event, cap, destination, publication, attribute, *custody):
    from hermes_cli.friday_user_scope import _same_scope

    evidence, created = publication
    record = (event, cap, destination, evidence, *custody)
    previous = getattr(event, attribute, record if created else None)
    # Only an actual publication can establish provenance on the first call.
    if (previous is None or previous[0] is not event or not _same_scope(previous[1], cap)
            or previous[2:] != record[2:]):
        record = None
    setattr(event, attribute, record)


def read_published_xlsx_input(event: MessageEvent) -> PublishedXLSXInput | None:
    """Read this original event's verified XLSX evidence within the admitted user scope."""
    return _read_published_input(event, "_friday_published_xlsx_input")


def read_published_docx_input(event: MessageEvent) -> PublishedXLSXInput | None:
    """Reopen the original D05 publication within its pinned scope and directories."""
    return _read_published_input(event, "_friday_published_docx_input", pin_directories=True)


def read_published_f04_pdf_input(event: MessageEvent):
    """Reopen the original selected PDF with its owner and directory pins."""
    attribute = _F04_PDF_PUBLICATION
    evidence = _read_published_input(event, attribute, pin_directories=True)
    if evidence is None:
        return None
    _, _, _, _, directories = getattr(event, attribute)
    return evidence, directories


def read_published_d16_seed_input(event: MessageEvent):
    return _read_owned_publication(event, _D16_SEED_PUBLICATION)


def d16_seed_publication_current(event, publication):
    return _owned_publication_current(event, publication, _D16_SEED_PUBLICATION)


def verify_published_d16_seed_input(publication, *, still_current):
    return _verify_owned_publication(publication, still_current=still_current)


def read_published_d01_rtf_input(event: MessageEvent) -> PublishedD01RTFInput | None:
    """Read a descriptor witness only while the original routed scope is active."""
    return _read_owned_publication(event, "_friday_published_d01_rtf_input")


def _read_owned_publication(event, attribute):
    evidence = _read_published_input(event, attribute, pin_directories=True)
    if evidence is None:
        return None
    _, owner, _, _, directories = getattr(event, attribute)
    return PublishedD01RTFInput(evidence, directories, owner)


def read_published_odt_input(event: MessageEvent) -> PublishedODTInput | None:
    """Resolve the original event's ODT inside its currently admitted user scope."""
    record = getattr(event, _ODT_PUBLICATION, None)
    if record is None or record[0] is not event:
        return None
    _, owner, _, evidence, directories, upload = record
    publication = PublishedODTInput(evidence, directories, owner, *upload)
    if not odt_publication_current(event, publication):
        return None
    if _read_published_input(event, _ODT_PUBLICATION, pin_directories=True, custody_items=2) is None:
        return None
    return publication


def odt_publication_current(event: MessageEvent, publication: PublishedODTInput) -> bool:
    """Tie revalidation to the original event, retained publication and SDK receipt."""
    from gateway.admitted_ingress import admitted_ingress
    from hermes_cli.friday_user_scope import _same_scope

    record = getattr(event, _ODT_PUBLICATION, None)
    if record is None or type(publication) is not PublishedODTInput:
        return False
    original, owner, path, evidence, directories, upload = record
    if (original is not event or owner is not publication.owner
            or not _same_scope(getattr(event.source, "_friday_user_scope", None), owner)
            or event.media_urls != [str(path)] or evidence != publication.evidence
            or directories != publication.directories
            or upload != (publication.chat_id, publication.thread_id, publication.upload_message,
                          publication.file_id, publication.file_unique_id)):
        return False
    proof = admitted_ingress(event, event.source, "")
    if (proof is None or proof["platform"] != owner.principal[0]
            or proof["transport_profile"] != owner.principal[1] or proof["runtime_profile"] != owner.profile
            or proof["source_profile"] not in ("", owner.profile)):
        return False
    message = proof["message"]
    return ((message["bot_id"], message["user_id"]) == owner.principal[2:]
            and _direct_odt_upload(event, message) == upload
            and message["media"][0].get("content") == {
                "sha256": evidence.sha256, "size_bytes": evidence.size_bytes})


def d01_rtf_publication_current(event, publication):
    """Bind the background completion to the descriptor observed before the turn."""
    return _owned_publication_current(event, publication, "_friday_published_d01_rtf_input")


def _owned_publication_current(event, publication, attribute):
    from hermes_cli.friday_user_scope import _same_scope

    record = getattr(event, attribute, None)
    if publication is None or record is None:
        return False
    original, owner, path, evidence, directories = record
    return (original is event and _same_scope(owner, publication.owner)
            and _same_scope(getattr(event.source, '_friday_user_scope', None), publication.owner)
            and event.media_urls == [str(path)] and evidence == publication.evidence
            and directories == publication.directories)


def verify_published_d01_rtf_input(publication, *, still_current):
    """Reopen the same owned inode without a new scope or file capability."""
    return _verify_owned_publication(publication, still_current=still_current)


def verify_published_odt_input(event: MessageEvent, publication: PublishedODTInput, *, still_current) -> bool:
    """Recheck descriptor evidence while the caller holds the original turn."""
    try:
        if not still_current() or not odt_publication_current(event, publication):
            return False
        return _verify_owned_publication(publication, still_current=lambda: (
            still_current() and odt_publication_current(event, publication)))
    except (OSError, ValueError):
        return False


def _verify_owned_publication(publication, *, still_current):
    from hermes_cli.friday_user_scope import _CURRENT, authority

    cap = publication.owner
    ambient = _CURRENT.get()
    if ambient is not None and ambient is not cap:
        return False
    with authority(cap.home):
        return _verify_published_input(cap, publication.evidence, still_current=still_current,
                                       expected_directories=publication.directories)


def _read_published_input(event, attribute, *, pin_directories=False, custody_items=1):
    from hermes_cli.friday_user_scope import ScopeDenied, _same_scope, current

    record = getattr(event, attribute, None)
    if record is None or record[0] is not event:
        return None
    _, owner, destination, evidence, *custody = record
    try:
        cap = current(required=True)
        if (not _same_scope(owner, cap)
                or not _same_scope(getattr(event.source, '_friday_user_scope', None), cap)
                or event.media_urls != [str(destination)]
                or destination.parent != cap.home / 'workspace' / 'received'):
            return None
        directories = custody[0] if pin_directories and len(custody) == custody_items else None
        if pin_directories and directories is None:
            return None
        if _verify_published_input(cap, evidence, expected_directories=directories):
            return evidence
    except (ScopeDenied, OSError, ValueError):
        return None


def verify_published_xlsx_input(cap, evidence, *, still_current=None):
    return _verify_published_input(cap, evidence, still_current=still_current)


def verify_published_f04_pdf_input(cap, evidence, directories, *, still_current):
    if directories is None:
        return False
    return _verify_published_input(cap, evidence, still_current=still_current, expected_directories=directories)


def _verify_published_input(cap, evidence, *, still_current=None, expected_directories=None):
    """Recheck canonical workspace, received directory and leaf across the exact read."""
    from contextlib import ExitStack
    from hermes_cli.friday_user_scope import _workspace_directory

    cap.check()
    if evidence.path.parent != cap.home / 'workspace' / 'received':
        return False
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as owned:
        workspace = _workspace_directory(cap)
        owned.callback(os.close, workspace)
        directory = os.open('received', flags, dir_fd=workspace)
        owned.callback(os.close, directory)
        directory_info = os.fstat(directory)
        _owned(directory_info, directory=True)
        if (expected_directories is not None
                and expected_directories != (_directory_identity(os.fstat(workspace)),
                                             _directory_identity(directory_info))):
            return False
        content = {'sha256': evidence.sha256, 'size_bytes': evidence.size_bytes}
        verified = _verified_bytes(directory, (evidence.path.name,), content, capture_path=evidence.path)
        cap.check()
        if still_current is not None and not still_current():
            return False
        current_workspace = _workspace_directory(cap)
        owned.callback(os.close, current_workspace)
        current_directory = os.open('received', flags, dir_fd=current_workspace)
        owned.callback(os.close, current_directory)
        _owned(os.fstat(current_directory), directory=True)
        leaf = os.stat(evidence.path.name, dir_fd=current_directory, follow_symlinks=False)
        named_workspace = os.stat(cap.home / 'workspace', follow_symlinks=False)
        named_directory = os.stat('received', dir_fd=current_workspace, follow_symlinks=False)
        return (verified == evidence and _file_identity(leaf) == evidence.source_identity
                and os.path.samestat(os.fstat(workspace), os.fstat(current_workspace))
                and os.path.samestat(os.fstat(workspace), named_workspace)
                and os.path.samestat(os.fstat(directory), os.fstat(current_directory))
                and os.path.samestat(os.fstat(directory), named_directory))


def owned_attachment_model_path(event, path):
    """Project only this event's verified own attachment into the file-tool namespace."""
    owned = getattr(event, '_friday_owned_attachment_paths', None)
    if owned is None:
        return None  # Unmanaged/unverified paths retain the existing cache adapter.
    from hermes_cli.friday_user_scope import current, _same_scope, ScopeDenied
    cap = current(required=True)
    owner, paths = owned
    if (not _same_scope(owner, cap)
            or not _same_scope(getattr(event.source, '_friday_user_scope', None), cap)):
        raise ScopeDenied()
    if path not in paths:
        return None
    try:
        return Path(path).relative_to(cap.home / 'workspace').as_posix()
    except ValueError:
        raise ScopeDenied() from None


def owned_attachment_display_name(event, path):
    """Return this verified attachment's original name for presentation, never for file access."""
    if owned_attachment_model_path(event, path) is None:
        return None
    receipts = getattr(event, '_telegram_media_receipts', None)
    receipt = receipts.get(path) if isinstance(receipts, dict) else None
    presentation = receipt.get('presentation') if isinstance(receipt, dict) else None
    original = presentation.get('original_filename') if isinstance(presentation, dict) else None
    if not isinstance(original, str) or not 0 < len(original) <= 4096:
        return None
    return re.sub(r'[^\w.\- ]', '_', original).strip() or None


def owned_attachment_image_reference(event, path):
    """Describe the verified image delivery method next to its scoped file reference."""
    relative = owned_attachment_model_path(event, path)
    if relative is None:
        return None
    receipts = getattr(event, '_telegram_media_receipts', None)
    receipt = receipts.get(path) if isinstance(receipts, dict) else None
    presentation = receipt.get('presentation') if isinstance(receipt, dict) else None
    delivery = presentation.get('telegram_delivery') if isinstance(presentation, dict) else None
    if delivery == 'photo':
        return f'{relative} [Telegram photo rendition]'
    if delivery == 'document':
        return f'{relative} [Telegram file attachment]'
    return relative


async def rehome_inbound_media_for_turn(runner, event: MessageEvent) -> None:
    """Share the original managed DOCX publication across the two turn consumers."""
    from gateway.run_inbound import _OrdinaryDocxRehomeOwner
    from hermes_cli.friday_user_scope import (
        ScopeDenied, _ScopeCancelled, _ScopePrivacyUnavailable, ordinary_file_scope, policy,
    )

    owner = getattr(event, '_friday_docx_rehome_owner', None)
    publication = getattr(event, '_friday_docx_workspace_publication', None)
    if owner is None:
        if publication is not None or getattr(event, '_friday_docx_rehome_started', False):
            raise ScopeDenied()
        rehome_inbound_media(event, require_docx_owner=True)
        return
    if type(owner) is not _OrdinaryDocxRehomeOwner:
        raise ScopeDenied()
    cutoff = owner.begin_rehome()
    if cutoff is None:
        raise _ScopeCancelled()
    if publication is None:
        publication = _DocxWorkspacePublication(cutoff, None, owner.still_current, Event(), owner.attachment)
        event._friday_docx_workspace_publication = publication
    elif (type(publication) is not _DocxWorkspacePublication
          or publication.check_current is not owner.still_current or publication.cutoff != cutoff
          or publication.attachment != owner.attachment):
        raise ScopeDenied()

    def run():
        if publication.failure is not None and not publication.confirmed:
            raise publication.failure()
        if publication.skipped:
            return
        if ordinary_file_scope() is not owner.capability:
            raise ScopeDenied()
        if not (publication.attempted or publication.skipped):
            publication.check()

            def capture_configuration():
                if policy(owner.capability.authorization_home) is None:
                    raise ScopeDenied()
                return copy_context()

            try:
                publication.authorization_context = runner._under_authorization_profile(
                    event.source, capture_configuration,
                )
            except Exception:  # health: allow BLE001 -- Do not expose configuration errors or credentials.
                publication.failure = _ScopePrivacyUnavailable
                raise _ScopePrivacyUnavailable() from None
        try:
            rehome_inbound_media(
                event, docx_publication=publication, require_docx_owner=True, defer_docx_projection=True,
            )
        finally:
            publication.authorization_context = None

    worker = asyncio.create_task(asyncio.to_thread(run))
    try:
        await asyncio.shield(worker)
    except asyncio.CancelledError:
        publication.stopped.set()
        # The worker owns descriptors and can have crossed link. Wait for its
        # cooperative stop and recorded result before the turn gives up custody.
        while not worker.done():
            try:
                await asyncio.shield(worker)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if worker.done() and not worker.cancelled():
            worker.exception()
        publication.projection = None
        raise
    if not owner.still_current():
        publication.projection = None
        raise _ScopeCancelled()
    if publication.skipped:
        rehome_inbound_media(event, require_docx_owner=True)
    elif publication.projection is not None:
        try:
            publication.project(event)
        except ScopeDenied as cause:
            publication.failure = type(cause)
            publication.projection = None
            raise


def rehome_inbound_media(event: MessageEvent, *, docx_publication=None, require_docx_owner=False,
                         defer_docx_projection=False) -> None:
    """Move adapter-cached attachments into the ACTIVE profile's ``cache/`` and repoint the event.

    An authenticated ordinary user instead receives verified, private workspace
    copies, readable by the existing confined own-workspace file tool.

    Adapters download and cache an attachment BEFORE the gateway routes the event to a profile, so
    on a multiplexed gateway the file lands under the launch home while the routed turn's sandbox
    mounts (``get_cache_directory_mounts``) and vision's ``_media_cache_roots`` resolve the routed
    profile's ``cache/`` — the agent is handed a mounted, empty directory (#101134). Runs inside the
    routed scope at the shared preprocessing choke point (every adapter, every media kind); a no-op
    when the active home is the launch home, and idempotent (a moved entry is no longer under it).
    """
    from hermes_cli.friday_user_scope import (
        ScopeDenied, _ScopeCancelled, _ScopeDeadlineExceeded, _ScopePrivacyUnavailable, ordinary_file_scope,
    )
    if docx_publication is not None and type(docx_publication) is not _DocxWorkspacePublication:
        raise ScopeDenied()
    if not event.media_urls and not (docx_publication is not None and docx_publication.attempted):
        return
    cap = ordinary_file_scope()
    if cap is not None:
        try:
            _rehome_user_attachments(
                event, cap, docx_publication=docx_publication, require_docx_owner=require_docx_owner,
                defer_docx_projection=defer_docx_projection,
            )
        except ScopeDenied as cause:
            if docx_publication is not None and docx_publication.attempted and not docx_publication.confirmed:
                kind = type(cause)
                docx_publication.failure = kind if kind in (
                    _ScopeCancelled, _ScopeDeadlineExceeded, _ScopePrivacyUnavailable,
                ) else ScopeDenied
            raise
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            if docx_publication is not None and docx_publication.attempted and not docx_publication.confirmed:
                docx_publication.failure = ScopeDenied
            raise ScopeDenied() from None
        return
    if docx_publication is not None and docx_publication.attempted:
        raise ScopeDenied()
    from hermes_constants import get_hermes_home, get_routing_process_hermes_home, hermes_home_key
    active, launch = Path(get_hermes_home()), Path(get_routing_process_hermes_home())
    if hermes_home_key(active) == hermes_home_key(launch):
        return
    from tools.credential_files import to_agent_visible_cache_path
    rewritten = list(event.media_urls)
    for i, raw in enumerate(event.media_urls):
        src = Path(raw)
        try:
            rel = src.relative_to(launch / "cache")
        except ValueError:
            continue
        dest = active / "cache" / rel
        try:
            if not src.is_file():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest))
        except OSError:
            logger.warning("Could not move inbound attachment %s into the routed profile's cache", raw, exc_info=True)
            continue
        rewritten[i] = str(dest)
        if event.text and raw in event.text:  # note an adapter already baked in (observed/replied media)
            event.text = event.text.replace(raw, to_agent_visible_cache_path(str(dest)))
    event.media_urls = rewritten
