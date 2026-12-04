"""Strict original-route, immutable-document delivery for the public plugin context."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import math
from collections.abc import Mapping
from contextlib import closing

from gateway.config import Platform
from gateway.session import SessionSource
from gateway.session_identity import canonical_identity, restore_identity


def freeze_route(route):
    """Copy only the minimal persisted native source; reject all ambiguous defaults."""
    if not isinstance(route, Mapping) or not isinstance(route.get("source"), Mapping):
        raise ValueError("original_route_required")
    fields = ("platform", "chat_id", "chat_type", "user_id", "thread_id", "message_id")
    try:
        source = {key: route["source"][key] for key in fields}
        result = {key: route[key] for key in ("transport_profile", "runtime_profile", "bot_id")}
    except KeyError:
        raise ValueError("incomplete_original_route") from None
    for value in [*result.values(), *(source[key] for key in fields if key != "thread_id")]:
        if not isinstance(value, str) or not value or value != value.strip():
            raise ValueError("invalid_original_route")
    if source["platform"] != "telegram" or source["chat_type"] not in {"dm", "group", "channel", "thread"}:
        raise ValueError("unsupported_original_route")
    for value in (result["bot_id"], source["user_id"], source["message_id"]):
        if not value.isascii() or not value.isdecimal() or int(value) <= 0:
            raise ValueError("invalid_original_identity")
    if str(int(source["chat_id"])) != source["chat_id"] or int(source["chat_id"]) == 0:
        raise ValueError("invalid_original_chat")
    topic = source["thread_id"]
    if topic is not None and (not isinstance(topic, str) or not topic.isascii()
                              or not topic.isdecimal() or int(topic) <= 0):
        raise ValueError("invalid_original_topic")
    source["profile"] = result["runtime_profile"]
    result["source"] = source
    return result


def resolve_document_route(runner, context, route):
    """Restore original transport identity, never consult a mutable latest session."""
    from hermes_constants import hermes_home_key
    route = freeze_route(route)
    profile = runner._served_profile_for_home(context._manager.home_path)
    if profile is None or profile != route["runtime_profile"]:
        raise RuntimeError("plugin_profile_not_served")
    source = SessionSource.from_dict(route["source"])
    identity = restore_identity(source, runner=runner, transport_profile=route["transport_profile"])
    if identity is None:
        # Standalone mode still requires explicit transport ownership and profile scope.
        if route["transport_profile"] != profile:
            raise RuntimeError("transport_profile_mismatch")
        adapter = runner._adapters_for_profile(profile).get(Platform.TELEGRAM)
        if adapter is None:
            raise RuntimeError("original_bot_offline")
        identity = canonical_identity(source, runner=runner, adapter=adapter,
                                      transport_profile=route["transport_profile"])
    if (identity is None or identity.transport_inferred
            or identity.runtime_profile != profile
            or hermes_home_key(identity.runtime_home) != hermes_home_key(context._manager.home_path)):
        raise RuntimeError("runtime_home_mismatch")
    adapter = runner._delivery_adapter_for(source)
    if (adapter is None or adapter.is_connected is not True
            or str(getattr(getattr(adapter, "_bot", None), "id", "")) != route["bot_id"]):
        raise RuntimeError("original_bot_offline")
    registered, owner = runner._owning_profile(adapter, source.platform)
    actual_owner = owner or getattr(runner, "_primary_profile_name", None)
    if not registered or actual_owner != route["transport_profile"]:
        raise RuntimeError("transport_owner_mismatch")
    if not runner._is_user_authorized_for_source(source, allow_adapter_delegation=False):
        raise RuntimeError("original_route_no_longer_authorized")
    return source, adapter


async def deliver_document(runner, context, *, route, data, file_name, caption, timeout,
                           authority_check=None, exact_archive_ack=False, caption_sha256=None,
                           ordinary=False):
    if (type(data) is not bytes or not isinstance(file_name, str) or not file_name
            or len(file_name) > 255 or any(ord(c) < 32 or c in "/\\" for c in file_name)
            or file_name in {".", ".."} or (caption is not None and not isinstance(caption, str))
            or isinstance(timeout, bool) or not isinstance(timeout, (int, float))
            or not math.isfinite(timeout) or timeout <= 0):
        return {"state": "FAILED", "error": "invalid_document"}
    if ((ordinary and exact_archive_ack)
            or (caption_sha256 is not None and (exact_archive_ack or not _ordinary_caption_fits(caption)
                or hashlib.sha256(caption.encode('utf-8')).hexdigest() != caption_sha256))):
        return {"state": "FAILED", "error": "invalid_document_caption"}
    try:
        route = freeze_route(route)
        source, adapter = resolve_document_route(runner, context, route)
    except Exception:  # health: allow BLE001 -- This route refusal precedes every send; safe to retry only after configuration repair.
        return {"state": "FAILED", "error": "gateway_document_route_rejected"}
    if not callable(getattr(adapter, "send_document_bytes", None)):
        return {"state": "FAILED", "error": "document_bytes_unsupported"}
    from gateway.platforms.base import SendResult, _thread_metadata_for_source
    expected = {
        "kind": "document", "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data), "file_name": file_name, "bot_id": route["bot_id"],
        "chat_id": source.chat_id, "thread_id": source.thread_id, "reply_to": source.message_id,
    }
    def check():
        if authority_check is not None:
            authority_check()
        if resolve_document_route(runner, context, route)[1] is not adapter:
            raise ValueError('original_adapter_replaced')
    metadata = _thread_metadata_for_source(source, source.message_id) or {}
    metadata['_friday_document_authority'] = (check, freeze_route(route))
    ordinary_ack = None
    if ordinary or caption_sha256 is not None:
        from plugins.platforms.telegram.telegram_document_bytes import _OrdinaryDocumentAck

        ordinary_ack = _OrdinaryDocumentAck(caption=caption if caption_sha256 is not None else None, route=route)
        metadata['_friday_ordinary_document_ack'] = ordinary_ack
    if exact_archive_ack:
        metadata['_friday_exact_archive_ack'] = True
    receipt_fields = dict(expected)
    if caption_sha256 is not None:
        receipt_fields['caption_sha256'] = caption_sha256

    def transport_observation():
        observed = ordinary_ack.observed_proof() if ordinary_ack is not None else None
        if observed is None:
            return {}
        proof, exact = observed
        if (set(proof) != expected.keys() | {"message_id"}
                or any(proof[key] != value for key, value in expected.items())):
            return {}
        message_id = proof['message_id']
        if exact:
            return {'transport_ack': {**receipt_fields, 'message_id': message_id}}
        # A native reply with optional fields omitted still proves the response ID.
        return {'transport_observation': {'message_id': message_id}}

    def unknown():
        return {"state": "UNKNOWN", "error": "document_ack_unavailable", **receipt_fields,
                **transport_observation()}

    try:
        check()
        result = await asyncio.wait_for(adapter.send_document_bytes(
            source.chat_id, data, file_name=file_name, caption=caption, reply_to=source.message_id,
            metadata=metadata), timeout)
    except Exception:  # health: allow BLE001 -- Transport failures may have committed; never expose SDK error text or traceback.
        return unknown()
    proof = result.raw_response if isinstance(result, SendResult) else None
    if (isinstance(result, SendResult) and result.success is True and isinstance(proof, dict)
            and all(proof.get(key) == value for key, value in expected.items())
            and isinstance(result.message_id, str) and result.message_id.isdecimal()
            and int(result.message_id) > 0 and proof.get("message_id") == result.message_id
            and (ordinary_ack is None or ordinary_ack.confirms(result))):
        receipt = {"state": "DELIVERED", **receipt_fields, "message_id": result.message_id}
        if ordinary:
            receipt.update(transport_observation())
        return receipt
    return unknown()


_ORDINARY_DOCUMENTS = 'ordinary_documents.v1'
_logger = logging.getLogger(__name__)


def _document_receipt_pin(receipt, row, route):
    import re
    original = route['source']
    if (receipt.get('state') != 'DELIVERED' or receipt.get('kind') != 'document'
            or not isinstance(receipt.get('message_id'), str)
            or re.fullmatch(r'[1-9][0-9]*', receipt['message_id']) is None
            or receipt.get('bot_id') != route['bot_id']
            or 'thread_id' not in receipt or receipt['thread_id'] != original['thread_id']
            or receipt.get('chat_id') != original['chat_id'] or receipt.get('reply_to') != original['message_id']
            or any(receipt.get(k) != row.get(k) for k in ('bytes', 'sha256', 'file_name', 'caption_sha256'))
            or type(receipt.get('bytes')) is not int or receipt['bytes'] < 0
            or not isinstance(receipt.get('sha256'), str)
            or re.fullmatch(r'[0-9a-f]{64}', receipt['sha256']) is None
            or not isinstance(receipt.get('file_name'), str) or not receipt['file_name']):
        raise ValueError('invalid_ordinary_document_receipt')
    return receipt['bytes'], receipt['sha256']


def _no_ordinary_document_state(state, deadline):
    """An uninitialized store permits legacy quotes; lost custody does not."""
    import os
    from hermes_constants import get_hermes_home
    from hermes_cli.friday_native_state import MAX_STATE_DIRECTORY_ENTRIES

    directory = get_hermes_home() / 'plugin-data' / state._data_namespace
    try:
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except FileNotFoundError:
        _check_document_lookup_deadline(deadline)
        return True
    try:
        with os.scandir(fd) as entries:
            for count, entry in enumerate(entries, 1):
                _check_document_lookup_deadline(deadline)
                if (count > MAX_STATE_DIRECTORY_ENTRIES or entry.name == 'state.json'
                        or entry.name.startswith(('friday-candidate-', 'friday-unknown-'))):
                    return False
        _check_document_lookup_deadline(deadline)
        return True
    finally:
        os.close(fd)


def _matches_document_scope(route, scope):
    original = route.get('source') if isinstance(route, Mapping) else None
    return isinstance(original, Mapping) and scope == (
        route.get('transport_profile'), route.get('runtime_profile'), route.get('bot_id'),
        original.get('platform'), original.get('user_id'), original.get('chat_id'),
        original.get('chat_type'), original.get('thread_id'))


def _check_document_lookup_deadline(deadline):
    import time
    if deadline is not None and time.monotonic() >= deadline:
        raise TimeoutError('ordinary_document_receipt_lookup_timeout')


class _OrdinaryDocumentJournals:
    """Read the bounded native journal files from a locked read-only snapshot."""

    def __init__(self, directory_fd, quota_bytes, deadline):
        self.directory_fd = directory_fd
        self.remaining = quota_bytes
        self.deadline = deadline

    def check_deadline(self):
        _check_document_lookup_deadline(self.deadline)

    def read(self, name):
        import os
        from hermes_cli.friday_native_state import MAX_JOURNAL, _private, _state_signature

        self.check_deadline()
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
        with os.fdopen(os.open(name, flags, dir_fd=self.directory_fd), 'rb') as stream:
            before = os.fstat(stream.fileno())
            _private(before, 0o400)
            if before.st_size > min(MAX_JOURNAL, self.remaining):
                raise ValueError('ordinary_document_history_quota')
            body = stream.read(MAX_JOURNAL + 1)
            self.remaining -= len(body)
            after = os.fstat(stream.fileno())
            named = os.stat(name, dir_fd=self.directory_fd, follow_symlinks=False)
            _private(after, 0o400)
            _private(named, 0o400)
            if (len(body) != before.st_size or _state_signature(before) != _state_signature(after)
                    or _state_signature(before) != _state_signature(named)
                    or name.rsplit('-', 1)[-1] != hashlib.sha256(body).hexdigest() + '.json'):
                raise ValueError('ordinary_document_history_changed')
        self.check_deadline()
        return body

    def names(self, prefixes):
        import os
        from hermes_cli.friday_native_state import MAX_STATE_DIRECTORY_ENTRIES

        with os.scandir(self.directory_fd) as entries:
            for count, entry in enumerate(entries, 1):
                self.check_deadline()
                if count > MAX_STATE_DIRECTORY_ENTRIES:
                    raise ValueError('ordinary_document_history_quota')
                if entry.name.startswith(prefixes):
                    yield entry.name

    def candidates(self):
        import json
        import re

        for name in self.names(('friday-candidate-',)):
            if re.fullmatch(r'friday-candidate-[0-9a-f]{64}\.json', name) is None:
                raise ValueError('ordinary_document_history_changed')
            yield json.loads(self.read(name))


def _require_ordinary_receipt_custody(journals, selection, row):
    from hermes_cli.friday_native_state import ordinary_receipt_journal

    if 'receipt_custody' not in row:
        return
    body = ordinary_receipt_journal(selection, row)
    name = 'friday-candidate-' + hashlib.sha256(body).hexdigest() + '.json'
    try:
        retained = journals.read(name)
    except FileNotFoundError:
        raise ValueError('ordinary_document_receipt_not_durable') from None
    if retained != body:
        raise ValueError('ordinary_document_receipt_custody_changed')


def _document_pin_in_snapshot(data, scope, owner_key, output_message_id, journals):
    from hermes_cli.friday_native_state import encoded

    if _ORDINARY_DOCUMENTS not in data:
        # The ordinary document and archive paths are the producers of these
        # immutable journals in this runtime's Friday namespace.
        with closing(journals.names(('friday-unknown-', 'friday-candidate-'))) as names:
            if next(names, None) is not None:
                raise ValueError('ordinary_document_state_incomplete')
        return None
    value = data[_ORDINARY_DOCUMENTS]
    if (not isinstance(value, dict) or value.get('schema') != _ORDINARY_DOCUMENTS
            or not isinstance(value.get('files'), dict)):
        raise ValueError('invalid_ordinary_document_store')
    found = []
    scoped_rows = {}
    for selection, row in value['files'].items():
        journals.check_deadline()
        route = row.get('route') if isinstance(row, dict) else None
        if not _matches_document_scope(route, scope):
            continue
        try:
            route = freeze_route(route)
        except (ValueError, TypeError):
            continue  # A partial legacy route lacks an exact original binding.
        relative = row.get('relative_path')
        if not isinstance(relative, str) or selection != hashlib.sha256(encoded([owner_key, relative])).hexdigest():
            raise ValueError('invalid_ordinary_document_selection')
        if row.get('state') not in ('DELIVERED', 'UNKNOWN'):
            continue
        scoped_rows[selection] = (row, route)
        receipt = row.get('receipt')
        if (row['state'] == 'DELIVERED' and isinstance(receipt, dict)
                and receipt.get('message_id') == output_message_id):
            pin = _document_receipt_pin(receipt, row, route)
            _require_ordinary_receipt_custody(journals, selection, row)
            found.append(pin)
    if len(found) > 1:
        raise ValueError('ambiguous_ordinary_document_receipt')
    if found:
        return found[0]
    # A journal can identify the requested output when the live row did not.
    if scoped_rows:
        return _historical_document_pin(journals, scoped_rows, output_message_id)
    return None


def delivered_document_pin(cap, source, output_message_id):
    """Read one scoped outgoing byte pin from a consistent native snapshot."""
    import time
    from hermes_cli.plugins_state import PluginState

    state = PluginState('friday_rework')
    transport, bot, user = cap.principal[1:4]
    scope = (transport, cap.profile, bot, cap.principal[0], user,
             source.chat_id, source.chat_type, source.thread_id or None)
    deadline = time.monotonic() + 2
    inspected = False

    def inspect(data, directory_fd):
        nonlocal inspected
        inspected = True
        journals = _OrdinaryDocumentJournals(directory_fd, state.quota_bytes, deadline)
        pin = _document_pin_in_snapshot(data, scope, cap.key, output_message_id, journals)
        journals.check_deadline()
        return pin

    try:
        return state._read_storage_readonly(lock_deadline=deadline, strict_json=True, inspect_locked=inspect)
    except FileNotFoundError:
        _check_document_lookup_deadline(deadline)
        if not inspected and _no_ordinary_document_state(state, deadline):
            return None
        raise ValueError('ordinary_document_state_incomplete') from None


def _historical_document_pin(journals, scoped_rows, output_message_id):
    """Prove a predecessor through the native writer's move to a different request."""
    import re
    from hermes_cli.friday_native_state import ORDINARY_DOCUMENT_RECEIPT, encoded

    pins = []
    tagged_outputs = set()
    confirmed_tagged_outputs = set()
    for item in journals.candidates():
        if not isinstance(item, dict) or not isinstance(item.get('selection'), str):
            continue
        selection = item['selection']
        if selection not in scoped_rows:
            continue
        if item.get('schema') == ORDINARY_DOCUMENT_RECEIPT:
            row = item.get('delivered_row')
            receipt = row.get('receipt') if isinstance(row, dict) else None
            if isinstance(receipt, dict) and receipt.get('message_id') == output_message_id:
                tagged_outputs.add(selection)
            continue
        receipt = item.get('receipt')
        if not isinstance(receipt, dict) or receipt.get('message_id') != output_message_id:
            continue
        latest, route = scoped_rows[selection]
        original = receipt.get('reply_to')
        if not isinstance(original, str) or re.fullmatch(r'[1-9][0-9]*', original) is None:
            raise ValueError('invalid_ordinary_document_receipt')
        if original == route['source']['message_id']:
            # Candidate files precede state replacement. The same request
            # remains unconfirmed while its current reservation is UNKNOWN.
            if latest['state'] == 'UNKNOWN':
                if 'receipt_custody' in latest:
                    raise ValueError('ordinary_document_receipt_not_durable')
                continue
            # This fallback was reached without a current receipt for this
            # output. A matching journal identifies a broken DELIVERED row.
            _document_receipt_pin(receipt, latest, route)
            raise ValueError('ordinary_document_current_receipt_inconsistent')
        successor_receipt = latest.get('receipt')
        if latest['state'] == 'DELIVERED' and isinstance(successor_receipt, dict):
            _document_receipt_pin(successor_receipt, latest, route)
        elif latest['state'] != 'UNKNOWN' or successor_receipt is not None:
            raise ValueError('invalid_ordinary_document_successor')
        older_route = dict(route, source=dict(route['source'], message_id=original))
        reservation = {'state': 'UNKNOWN', 'relative_path': latest['relative_path'],
                       'sha256': receipt.get('sha256'), 'bytes': receipt.get('bytes'),
                       'file_name': receipt.get('file_name'), 'route': older_route, 'receipt': None}
        if 'caption_sha256' in receipt:
            reservation['caption_sha256'] = receipt['caption_sha256']
        pin = _document_receipt_pin(receipt, reservation, older_route)
        tagged = dict(reservation, receipt_custody=ORDINARY_DOCUMENT_RECEIPT)
        body = encoded(tagged)
        name = 'friday-unknown-' + hashlib.sha256(body).hexdigest() + '.json'
        try:
            retained = journals.read(name)
        except FileNotFoundError:
            body = encoded(reservation)
            name = 'friday-unknown-' + hashlib.sha256(body).hexdigest() + '.json'
            try:
                retained = journals.read(name)
            except FileNotFoundError:
                raise ValueError('ordinary_document_reservation_missing') from None
        else:
            _require_ordinary_receipt_custody(journals, selection,
                                             dict(tagged, state='DELIVERED', receipt=receipt))
            confirmed_tagged_outputs.add(selection)
        if retained != body:
            raise ValueError('ordinary_document_reservation_changed')
        pins.append(pin)

    # A receipt journal can exist before the compatibility candidate and
    # current state are committed. Recognize the output without qualifying it.
    if tagged_outputs - confirmed_tagged_outputs:
        raise ValueError('ordinary_document_receipt_not_durable')
    if len(pins) > 1:
        raise ValueError('ambiguous_ordinary_document_receipt')
    return pins[0] if pins else None


def _ordinary_marker(selection):
    from hermes_cli.friday_native_state import encoded
    return encoded({'schema': 'friday.ordinary-document-attempt.v1', 'selection': selection})


def _ordinary_commit(state, value, previous, *, journals, cutoff=None, lock_deadline=None,
                     ordinary_receipt_selection=None):
    from hermes_cli.friday_native_state import observe_commit_return, require_commit_return
    limits = {} if cutoff is None else {'cutoff': cutoff}
    witness = state.set_commit(_ORDINARY_DOCUMENTS, value, expected_value=previous,
                               compare=True, journals=journals, **limits,
                               **({} if ordinary_receipt_selection is None else
                                  {'ordinary_receipt_selection': ordinary_receipt_selection}),
                               **({} if lock_deadline is None else {'lock_deadline': lock_deadline}))
    require_commit_return(state, observe_commit_return(state, witness, **limits), **limits)


def _ordinary_prior_attempt(state, cap, selection, relative, route, *, cutoff=None, lock_deadline=None):
    """Read existing bounded immutable history under its native custody lock.

    The last mutable row alone cannot detect A -> B -> replay A. Legacy row
    and receipt journals remain authoritative when no ingress marker exists.
    """
    import json
    import os
    import copy
    from hermes_cli.friday_native_state import (
        RetainedStateTransaction, MAX_JOURNAL, _private, identity,
    )
    route = freeze_route(route)
    with RetainedStateTransaction(state, cutoff=cutoff, lock_deadline=lock_deadline, lock_budget=None) as tx:
        names, _ = tx.storage_inventory()
        for name in names:
            cap.check()
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=tx.dirfd)
            try:
                before = os.fstat(fd); _private(before, 0o400)
                body = tx.read_exact(fd, MAX_JOURNAL)
                after = os.fstat(fd)
                named = os.stat(name, dir_fd=tx.dirfd, follow_symlinks=False)
                _private(after, 0o400); _private(named, 0o400)
                if (identity(before) != identity(after) or identity(before) != identity(named)
                        or before.st_size != len(body) or after.st_size != len(body)
                        or name != name.rsplit('-', 1)[0] + '-' + hashlib.sha256(body).hexdigest() + '.json'):
                    raise ValueError('ordinary_document_history_invalid')
                row = json.loads(body)
            finally:
                os.close(fd)
            if not isinstance(row, dict):
                continue
            if row.get('schema') == 'friday.ordinary-document-attempt.v1' and row.get('selection') == selection:
                if 'route' in row and freeze_route(row['route']) == route:
                    raise ValueError('delivery_requires_reconciliation')
            if row.get('relative_path') == relative and 'route' in row:
                if freeze_route(row['route']) == route:
                    raise ValueError('delivery_requires_reconciliation')
            if row.get('selection') == selection and 'receipt' in row:
                receipt = row['receipt']
                if (not isinstance(receipt, dict) or receipt.get('kind') != 'document'
                        or any(key not in receipt for key in ('reply_to', 'bot_id', 'chat_id', 'thread_id'))):
                    raise ValueError('ordinary_document_history_invalid')
                if (receipt['reply_to'] == route['source']['message_id']
                        and receipt['bot_id'] == route['bot_id']
                        and receipt['chat_id'] == route['source']['chat_id']
                        and receipt['thread_id'] == route['source']['thread_id']):
                    raise ValueError('delivery_requires_reconciliation')
        value = tx.data.get(_ORDINARY_DOCUMENTS)
        if isinstance(value, dict) and isinstance(value.get('files'), dict):
            row = value['files'].get(selection)
            if isinstance(row, dict) and row.get('state') == 'DELIVERED' and 'receipt_custody' in row:
                _document_receipt_pin(row['receipt'], row, freeze_route(row['route']))
                journals = _OrdinaryDocumentJournals(tx.dirfd, state.quota_bytes, cutoff)
                _require_ordinary_receipt_custody(journals, selection, row)
        cap.check()
        return copy.deepcopy(value)


class _DocumentHistoryTimeout(TimeoutError):
    """The read-only history phase timed out before delivery reservation."""


def _begin_ordinary_document(cap, relative, data, route, file_name, *, cutoff=None, lock_deadline=None,
                             caption_sha256=None, require_durable_receipt=False):
    """Use existing native durable CAS + immutable UNKNOWN before a send effect.

    Only a confirmed delivery permits a later original request on the same
    owned route. That request may select a revised immutable snapshot at the
    same workspace path. Unknown attempts and the same ingress stay fenced;
    native immutable journals retain earlier acknowledgements.
    """
    import copy
    from hermes_cli.plugins_state import PluginState
    from hermes_cli.friday_native_state import NativeCommitUncertain, ORDINARY_DOCUMENT_RECEIPT, encoded
    state = PluginState('friday_rework')
    selection = hashlib.sha256(encoded([cap.key, relative])).hexdigest()
    route = freeze_route(route)
    limits = {} if cutoff is None else {'cutoff': cutoff, 'lock_deadline': lock_deadline}
    try:
        previous = _ordinary_prior_attempt(state, cap, selection, relative, route, **limits)
    except (TimeoutError, NativeCommitUncertain) as exc:
        closed_read_timeout = isinstance(exc, TimeoutError) or (
            isinstance(exc.primary, TimeoutError) and not exc.replaced and not exc.secondary
        )
        if cutoff is None or not closed_read_timeout:
            raise
        raise _DocumentHistoryTimeout("ordinary_document_history_timeout") from exc
    marker = _ordinary_marker(selection)
    ingress_marker = encoded({'schema': 'friday.ordinary-document-attempt.v1',
                              'selection': selection, 'route': route})
    marker_name = 'friday-unknown-' + hashlib.sha256(marker).hexdigest() + '.json'
    if previous is not None and (not isinstance(previous, dict)
            or previous.get('schema') != _ORDINARY_DOCUMENTS or not isinstance(previous.get('files'), dict)):
        raise ValueError('ordinary_document_journal_invalid')
    value = copy.deepcopy(previous) if previous is not None else {'schema': _ORDINARY_DOCUMENTS, 'files': {}}
    # A lost/missing current state cannot erase its immutable uncertain history.
    old = value['files'].get(selection)
    if old is None and (state.data_dir / marker_name).exists():
        raise ValueError('delivery_requires_reconciliation')
    if old is not None:
        if old.get('state') != 'DELIVERED':
            raise ValueError('delivery_requires_reconciliation')
        before, after = freeze_route(old['route']), freeze_route(route)
        if (before['source']['message_id'] == after['source']['message_id']
                or {k:v for k,v in before.items() if k != 'source'} != {k:v for k,v in after.items() if k != 'source'}
                or {k:v for k,v in before['source'].items() if k != 'message_id'} !=
                   {k:v for k,v in after['source'].items() if k != 'message_id'}):
            raise ValueError('delivery_requires_reconciliation')
    if len(value['files']) >= 10000:
        raise ValueError('ordinary_document_journal_full')
    row = {'state': 'UNKNOWN', 'relative_path': relative, 'sha256': hashlib.sha256(data).hexdigest(),
           'bytes': len(data), 'file_name': file_name, 'route': freeze_route(route), 'receipt': None}
    if caption_sha256 is not None:
        row['caption_sha256'] = caption_sha256
    if require_durable_receipt:
        row['receipt_custody'] = ORDINARY_DOCUMENT_RECEIPT
    value['files'][selection] = row
    cap.check()
    _ordinary_commit(state, value, previous,
                     journals=(('unknown', marker), ('unknown', ingress_marker), ('unknown', encoded(row))),
                     **limits)
    return state, selection, value


def _ordinary_authority(adapter, source):
    """Retain the admitted ingress and recheck its live authority at the SDK boundary."""
    from types import SimpleNamespace
    from hermes_cli.friday_user_scope import current, ordinary_file_source
    from gateway.session_identity import identity_of
    cap = current(required=True)
    route = freeze_route(getattr(source, '_friday_document_route', None))
    guard_binding = getattr(source, '_friday_document_guard', None)
    if guard_binding is None:
        raise ValueError('ordinary_document_turn_guard_required')
    session_key, guard = guard_binding
    run_binding = getattr(source, '_friday_document_run', None)
    if run_binding is None:
        raise ValueError('ordinary_document_run_required')
    run_key, generation = run_binding
    if not run_key or type(generation) is not int or generation < 1:
        raise ValueError('ordinary_document_run_required')
    runner = getattr(adapter, 'gateway_runner', None)
    context = SimpleNamespace(_manager=SimpleNamespace(home_path=cap.home))
    def check():
        cap.check()
        if (getattr(source, '_friday_document_guard', None) is not guard_binding
                or adapter._active_sessions.get(session_key) is not guard or guard.is_set()
                or getattr(source, '_friday_document_run', None) is not run_binding
                or runner is None or not runner._is_session_run_current(run_key, generation)):
            raise ValueError('ordinary_document_turn_no_longer_current')
        identity = identity_of(source)
        if (current(required=True) is not cap or ordinary_file_source() is not source
                or source.platform != Platform.TELEGRAM or identity is None or identity.transport_inferred
                or identity.runtime_home != cap.home or identity.runtime_profile != cap.profile
                or identity.transport_profile != cap.principal[1] or source.user_id != cap.principal[3]
                or getattr(adapter, 'gateway_runner', None) is not runner
                or str(getattr(getattr(adapter, '_bot', None), 'id', '')) != cap.principal[2]):
            raise ValueError('original_source_required')
        actual = freeze_route({'transport_profile': identity.transport_profile,
            'runtime_profile': cap.profile, 'bot_id': cap.principal[2],
            'source': {'platform': source.platform.value, **{key: getattr(source, key) for key in
                ('chat_id', 'chat_type', 'user_id', 'thread_id', 'message_id')}}})
        if actual != route or freeze_route(getattr(source, '_friday_document_route', None)) != route:
            raise ValueError('native_original_route_required')
        if resolve_document_route(runner, context, route)[1] is not adapter:
            raise ValueError('original_adapter_replaced')
    check()
    return cap, runner, context, freeze_route(route), check


async def deliver_ordinary_document(adapter, source, path, *, caption=None, file_name=None,
                                    _s14_pair=None, _d05_writer=None,
                                    expected_sha256=None, authority_check=None,
                                    exact_archive_ack=False, _protected_copy=False):
    """Managed ordinary MEDIA uses the plugin's exact original-route byte send.

    No worker, synthetic task or product activation is introduced. The native
    source capability authorizes the own workspace, bot and original reply.
    """
    from pathlib import Path
    from hermes_cli.friday_user_scope import workspace_document
    from gateway.platforms.base import SendResult
    ordinary_settlement = not exact_archive_ack and not _protected_copy
    stage = 'authority'
    try:
        cap, runner, context, route, check_origin = _ordinary_authority(adapter, source)

        selected_delivery_check = None
        caption_sha256 = None

        def check():
            if authority_check is not None:
                authority_check()
            check_origin()
            if caption_sha256 is not None and current_publications(cap) is not conversions:
                raise ValueError('conversion_caption_turn_no_longer_current')
            if selected_delivery_check is not None:
                selected_delivery_check()

        if authority_check is not None:
            authority_check()
        stage = 'caption'
        if caption is not None:
            from hermes_cli.friday_user_scope import guard_gateway_reply
            guarded, blocked = guard_gateway_reply(source, caption)
            if blocked or guarded != caption or not _ordinary_caption_fits(caption):
                return SendResult(success=False, error='gateway_document_caption_rejected')
        stage = 'workspace_snapshot'
        from gateway.d16_followon_native import selected_delivery
        from gateway.ordinary_conversion_caption import current_publications, selected_caption_sha256

        selected = selected_delivery(adapter, source)
        conversions = current_publications(cap) if caption is not None and not exact_archive_ack else None
        if selected is None and conversions is None:
            data, relative = workspace_document(path)
            caption_sha256 = None
        else:
            data, relative, output_identity = workspace_document(path, with_identity=True)
            caption_sha256 = selected_caption_sha256(conversions, relative, data, output_identity, caption)
        if expected_sha256 is not None and hashlib.sha256(data).hexdigest() != expected_sha256:
            raise ValueError('document_snapshot_mismatch')
        stage = 'document_name'
        from gateway.run_attachment_presentation import original_document_name
        name = file_name or original_document_name(source, cap, relative, data) or Path(relative).name
        if (not isinstance(name, str) or not name or len(name) > 255
                or name in {'.', '..'} or any(ord(c) < 32 or c in '/\\' for c in name)):
            raise ValueError('invalid_document_name')
        stage = 'session_binding'
        session_id = getattr(source, '_friday_document_session_id', None)
        if not isinstance(session_id, str) or not session_id:
            raise ValueError('original_session_required')
        if _d05_writer is not None:
            from gateway.ordinary_d05_writer import snapshot
            snapshot(_d05_writer, source, cap, route, relative, name, data)
        from gateway.d16_seed_custody import observe_document_attempt
        if selected is None:
            d16_delivery = observe_document_attempt(adapter, source, cap, route, relative, name, data)
        else:
            from gateway.d16_followon_native import observe_followon_delivery, wait_followon_cutoff
            await wait_followon_cutoff(selected, source)
            check()
            d16_delivery = observe_followon_delivery(selected, source, cap, route, relative, name, data, output_identity)
            selected_delivery_check = d16_delivery.transport_check
        stage = 'recovery_owner'
        await _mark_ordinary_file_recovery(runner, source, cap, route,
            [{'relative_path': relative, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}])
        check()
        stage = 'journal_reservation'
        state, selection, reserved = _begin_ordinary_document(cap, relative, data, route, name,
                                                              caption_sha256=caption_sha256,
                                                              require_durable_receipt=ordinary_settlement)
    except Exception as exc:
        # Class/place only: never exception text, paths, route, payload or secrets.
        error_class = type(exc).__name__
        if (not error_class or len(error_class) > 64 or not error_class.isascii()
                or not all(c.isalnum() or c == '_' for c in error_class)):
            error_class = 'OTHER'
        diagnostic = {'phase': stage, 'exception_class': error_class,
                      'place': 'ordinary_document_preflight'}
        try:
            _logger.warning('ordinary_document_preflight_rejected phase=%s class=%s place=%s',
                            stage, error_class, diagnostic['place'])
        except Exception:
            pass  # Diagnostic availability must not change the safe refusal.
        return SendResult(success=False, error='gateway_document_preflight_rejected',
                          raw_response={'friday_document_preflight': diagnostic})
    # The native receipt and the local settlement are independent observations.
    # Once a send happened the existing reservation fences re-entry on every exit.
    observation = {}
    native_receipt_confirmed = False
    transcript_confirmed = False
    try:
        cap.check()
        await _ordinary_transcript(runner, session_id, relative, 'UNKNOWN', hashlib.sha256(data).hexdigest())
        timeout = 30 if selected_delivery_check is None else min(30, selected_delivery_check())
        receipt = await deliver_document(runner, context, route=route, data=data,
                                         file_name=name, caption=caption, timeout=timeout, authority_check=check,
                                         exact_archive_ack=exact_archive_ack, caption_sha256=caption_sha256,
                                         ordinary=ordinary_settlement)
        delivered = receipt.get('state') == 'DELIVERED'
        if ordinary_settlement:
            observation = {key: receipt.pop(key) for key in ('transport_ack', 'transport_observation')
                           if key in receipt}
            check()
        elif authority_check is None and selected_delivery_check is None:
            cap.check()
        else:
            check()
        if not delivered:
            return _ordinary_document_unknown(observation)
        import copy
        from hermes_cli.friday_native_state import encoded
        candidate = copy.deepcopy(reserved)
        candidate['files'][selection].update(state='DELIVERED', receipt=receipt)
        native_candidate = encoded({'selection': selection, 'receipt': receipt})
        _ordinary_commit(state, candidate, reserved, journals=(('candidate', native_candidate),),
                         ordinary_receipt_selection=selection if ordinary_settlement else None)
        native_receipt_confirmed = ordinary_settlement
        stamp, row_identity = await _ordinary_transcript(
            runner, session_id, relative, 'DELIVERED', receipt['sha256'],
            return_identity=ordinary_settlement or _d05_writer is not None or d16_delivery is not None,
        )
        if ordinary_settlement:
            _require_ordinary_transcript_identity(row_identity, session_id)
            check()
            transcript_confirmed = True
        if _d05_writer is not None:
            from gateway.ordinary_d05_writer import record_candidate as record_d05_candidate
            record_d05_candidate(_d05_writer, source, receipt, native_candidate, stamp,
                                 row_identity, check)
        if d16_delivery is not None:
            d16_delivery.capture(receipt, native_candidate, stamp, row_identity, check)
        result = SendResult(success=True, message_id=receipt['message_id'], raw_response=receipt)
        if _s14_pair is not None:
            from gateway.s14_pair_custody import record_candidate
            record_candidate(_s14_pair, source, receipt, native_candidate, check)
        return result
    except Exception:
        if observation:
            try:
                check()
            except Exception:
                observation = {}
            else:
                if native_receipt_confirmed:
                    observation['native_receipt_state'] = 'DELIVERED'
                    observation['transcript_state'] = 'CONFIRMED' if transcript_confirmed else 'UNKNOWN'
        return _ordinary_document_unknown(observation)


def _ordinary_document_unknown(observation):
    from gateway.platforms.base import SendResult

    # Incomplete settlement keeps the outer result failed. Stage evidence is
    # for presentation. Quote eligibility comes from the protected receipt store.
    evidence = {**observation, 'custody_state': 'UNKNOWN'} if observation else None
    return SendResult(success=False, error='document_delivery_UNKNOWN', raw_response=evidence)


def _require_ordinary_transcript_identity(identity, session_id):
    import re

    if (not isinstance(identity, tuple) or len(identity) != 3 or identity[0] != session_id
            or type(identity[1]) is not int or identity[1] <= 0
            or type(identity[2]) is not str or re.fullmatch(r'[0-9a-f]{32}', identity[2]) is None):
        raise ValueError('ordinary_document_transcript_unconfirmed')


async def deliver_protected_odt_copy(adapter, source, approval, receipt, *, original_route, still_current):
    """Deliver the exact encrypted copy to the original admitted upload route.

    The protected owner supplies the route frozen at the original upload, the
    retained approval and the authenticated completion. A current check binds
    the exact admitted source, approval and receipt before delivery.
    """
    from hermes_cli.friday_protected_odt import Approval, Binding, COPY
    from hermes_cli.friday_protected_odt_http import CopyResult, Receipt, Status
    from hermes_cli.friday_user_scope import current
    from gateway.platforms.base import SendResult

    try:
        if (type(approval) is not Approval or type(approval.binding) is not Binding
                or approval.operation != COPY or type(receipt) is not Receipt
                or receipt.status is not Status.ACCEPTED or receipt.original_route is not approval.binding
                or type(receipt.result) is not CopyResult or receipt.result.path != approval.destination
                or type(receipt.result.sha256) is not str or not callable(still_current)):
            raise ValueError('protected_copy_required')
        approval.check_shape()
        binding = approval.binding
        route = freeze_route(original_route)
        cap = current(required=True)
        path = cap.home / 'workspace' / approval.destination

        def check_owner():
            if (current(required=True) is not cap
                    or (cap.principal, cap.profile, cap.admission_generation, cap.directory_identity)
                    != (binding.principal, binding.profile, binding.admission_generation, binding.home_identity)
                    or freeze_route(getattr(source, '_friday_document_route', None)) != route
                    or source.chat_id != binding.chat_id or source.message_id != approval.upload_message
                    or getattr(source, '_friday_document_session_id', None) != binding.session_id
                    or still_current(source, approval, receipt) is not True):
                raise ValueError('protected_copy_owner_changed')

        return await deliver_ordinary_document(adapter, source, str(path), file_name=path.name, _protected_copy=True,
            expected_sha256=receipt.result.sha256, authority_check=check_owner)
    except Exception:
        return SendResult(success=False, error='protected_copy_preflight_rejected')


def claim_protected_odt_read(runner, owner, receipt):
    """Claim a READ projection for the same authenticated request and native owner."""
    from gateway.ordinary_f06_session import claim_receipt
    from hermes_cli.friday_protected_odt import NativeODTOwner, READ
    from hermes_cli.friday_protected_odt_http import ReadDelivery, ReadResult, Receipt, Status

    if (type(owner) is not NativeODTOwner or type(receipt) is not Receipt
            or receipt.status is not Status.ACCEPTED or type(receipt.result) is not ReadResult):
        return None
    operation = claim_receipt(runner, receipt, owner=owner)
    if operation is None:
        return None
    if operation.approval.operation != READ:
        operation.close()
        return None

    def still_current():
        # The holder revalidates the admitted capability, original SDK route and upload,
        # durable marker and exact native turn lease on the Gateway loop.
        return operation.still_current(operation.source, operation.approval, receipt)

    def finish(completed):
        if completed is True:
            operation.finish(receipt)
        else:
            operation.close()

    return ReadDelivery(still_current, finish)


def _ordinary_caption_fits(caption):
    """Keep the complete plain-text answer within the native Telegram caption budget."""
    if not isinstance(caption, str) or not caption:
        return False
    try:
        return len(caption.encode('utf-16-le')) // 2 <= 1024
    except UnicodeEncodeError:
        return False


async def deliver_ordinary_files(adapter, source, paths, *, record_delivery=None,
                                 record_document=None, caption=None):
    """Shared managed final-MEDIA dispatcher for streaming and ordinary replies.

    Unmanaged native profiles continue through their original media branches.
    All managed local media keeps immutable bytes by using native documents.
    record_document observes each Telegram document separately from any user notice.
    """
    from hermes_cli.friday_user_scope import ordinary_file_source
    admitted = getattr(source, '_friday_user_scope', None)
    if admitted is None:
        # Detect an active managed scope whose source was swapped/cleared.
        if ordinary_file_source() is not None:
            from gateway.platforms.base import SendResult
            if record_delivery: record_delivery(SendResult(success=False, error='gateway_document_route_rejected'))
            return True
        return False
    paths = list(dict.fromkeys(paths))
    if source.platform.value == "trueconf":
        if caption is not None and (len(paths) != 1 or not _ordinary_caption_fits(caption)):
            return False
        for path in paths:
            result = await adapter.deliver_scoped_document(source, path, caption=caption)
            if record_delivery is not None:
                record_delivery(result)
        return True
    if caption is not None and (len(paths) != 1 or not _ordinary_caption_fits(caption)):
        # No effect occurred: the caller may use its usual full-text + files path.
        return False
    from gateway.s14_pair_custody import begin
    pair = begin(adapter, source, paths, caption, _ordinary_authority)
    pair_kwargs = {'_s14_pair': pair} if pair is not None else {}
    if pair is None:
        from gateway.ordinary_d05_writer import begin as begin_d05_writer
        d05 = begin_d05_writer(adapter, source, paths)
        if d05 is not None:
            pair_kwargs['_d05_writer'] = d05
    outcome_count = len(paths) if not pair_kwargs else 1
    for index, path in enumerate(paths, 1):
        result = await deliver_ordinary_document(adapter, source, path, caption=caption, **pair_kwargs)
        if record_document is not None:
            record_document(path, result)
        if record_delivery is not None: record_delivery(result)
        if not result.success and result.error != 'gateway_document_caption_rejected':
            # A requested file's outcome is an ordinary reply, independently of
            # optional diagnostic suppression. Its own uncertain effect is fenced.
            position = (index, outcome_count) if outcome_count > 1 else None
            evidence = result.raw_response if isinstance(result.raw_response, dict) else {}
            await _ordinary_document_outcome(
                adapter, source, path, record_delivery, position=position,
                transport_ack_observed='transport_ack' in evidence,
                native_receipt_confirmed=evidence.get('native_receipt_state') == 'DELIVERED',
                transcript_confirmed=evidence.get('transcript_state') == 'CONFIRMED',
            )
    return True


async def notify_unavailable_ordinary_attachments(adapter, source):
    """Report omitted selections once on the admitted route, without sending their paths."""
    await _ordinary_document_outcome(adapter, source, None, None)


async def _ordinary_document_outcome(adapter, source, path, record_delivery, *, position=None,
                                     transport_ack_observed=False, native_receipt_confirmed=False,
                                     transcript_confirmed=False):
    import copy
    import os
    from hermes_cli.plugins_state import PluginState
    from hermes_cli.friday_native_state import encoded
    from gateway.platforms.base import SendResult, _thread_metadata_for_source
    try:
        # Streaming and queued replies may bypass normal adapter text dispatch.
        # Bind the incomplete result to the owning source and turn.
        source._friday_incomplete_document_turn = getattr(source, '_friday_document_turn', None)
        cap, runner, _, route, check = _ordinary_authority(adapter, source)
        session_id = getattr(source, '_friday_document_session_id', None)
        if not isinstance(session_id, str) or not session_id:
            return
        path_key = None if path is None else os.path.normpath(os.path.join(str(cap.home / 'workspace'), os.fspath(path)))
        outcome_id = hashlib.sha256(encoded([cap.key, path_key, route])).hexdigest()
        marker = encoded({'schema': 'friday.ordinary-document-outcome.v1',
                          'outcome_id': outcome_id, 'route': route, 'state': 'PENDING'})
        state = PluginState('friday_rework')
        previous = state.get(_ORDINARY_DOCUMENTS)
        if previous is not None and (not isinstance(previous, dict)
                or previous.get('schema') != _ORDINARY_DOCUMENTS or not isinstance(previous.get('files'), dict)):
            return
        value = copy.deepcopy(previous) if previous is not None else {'schema': _ORDINARY_DOCUMENTS, 'files': {}}
        outcomes = value.setdefault('outcomes', {})
        if (not isinstance(outcomes, dict) or outcome_id in outcomes or len(outcomes) >= 10000
                or (state.data_dir / ('friday-unknown-' + hashlib.sha256(marker).hexdigest() + '.json')).exists()):
            return
        outcomes[outcome_id] = {'state': 'PENDING', 'route': route}
        check()
        _ordinary_commit(state, value, previous, journals=(('unknown', marker),))
    except Exception:
        return
    result = SendResult(success=False, error='document_outcome_UNKNOWN')
    status = 'UNKNOWN'
    try:
        await _ordinary_outcome_transcript(runner, session_id, 'PENDING')
        metadata = _thread_metadata_for_source(source, source.message_id) or {}
        metadata['_friday_document_outcome'] = (check, freeze_route(route))
        check()
        if path is None:
            message = 'Не удалось подготовить одно или несколько вложений. Эти файлы не отправлены.'
        else:
            file_label = 'файла'
            if position is not None:
                index, total = position
                file_label = f'файла {index} из {total}'
            if native_receipt_confirmed:
                detail = ('Локальная проверка результата не завершилась.' if transcript_confirmed
                          else 'Обновление истории не подтверждено.')
                message = (f'Telegram подтвердил отправку {file_label}. Квитанция сохранена. '
                           f'{detail} Повторной отправки не было.')
            elif transport_ack_observed:
                message = (f'Telegram подтвердил отправку {file_label}. '
                           'Локальная фиксация доставки не подтверждена (UNKNOWN). '
                           'Повторной отправки не было.')
            else:
                message = (f'Доставка {file_label} не подтверждена (UNKNOWN) или отклонена до отправки. '
                           'Не отправляю его повторно без проверки результата.')
        sent = await asyncio.wait_for(adapter.send(route['source']['chat_id'],
            message, reply_to=route['source']['message_id'], metadata=metadata), 30)
        if isinstance(sent, SendResult):
            message_id = sent.message_id
            confirmed = (sent.success is True and isinstance(message_id, str) and message_id.isascii()
                         and message_id.isdecimal() and int(message_id) > 0)
            status = ('CONFIRMED' if confirmed else 'UNKNOWN' if sent.error == 'document_outcome_UNKNOWN'
                      or sent.success is not False else 'FAILED')
            result = SendResult(success=confirmed, message_id=message_id if confirmed else None,
                                error=None if confirmed else 'document_outcome_' + status)
    except Exception:
        result = SendResult(success=False, error='document_outcome_UNKNOWN')
    if record_delivery is not None:
        record_delivery(result)
    try:
        check()
        candidate = copy.deepcopy(value)
        candidate['outcomes'][outcome_id]['state'] = status
        receipt = encoded({'schema': 'friday.ordinary-document-outcome.v1',
                           'outcome_id': outcome_id, 'route': route, 'state': status})
        _ordinary_commit(state, candidate, value, journals=(('candidate', receipt),))
        await _ordinary_outcome_transcript(runner, session_id, status)
    except Exception:
        # PENDING is durable and blocks another status when acknowledgement or
        # custody cannot be confirmed. Never trade that fence for a retry.
        return


async def _ordinary_outcome_transcript(runner, session_id, state):
    import time
    await runner.async_session_store.append_to_transcript(session_id,
        {'role': 'assistant', 'content': '', 'timestamp': time.time(), 'display_kind': 'hidden',
         'display_metadata': {'friday_file_delivery_observation': {'outcome': {'state': state}}}})


async def _ordinary_transcript(runner, session_id, relative, state, digest, *, return_identity=False):
    """Keep host evidence out of assistant prose, retaining safe follow-up context.

    These presentation fields never authorize delivery: the durable native
    journal remains the only source for UNKNOWN/retry and route decisions.
    The empty hidden row is a private receipt, not an assistant utterance.
    Request projection omits it; public user/tool/MEDIA file anchors remain.
    Status authority stays in the journal. No unanswered user turn is manufactured
    on recovery.
    """
    import time
    stamp = time.time()
    observation = {'path': relative, 'sha256': digest, 'state': state}
    message = {'role': 'assistant', 'content': '', 'timestamp': stamp, 'display_kind': 'hidden',
               'display_metadata': {'friday_file_delivery_observation': observation}}
    if return_identity:
        identity = await runner.async_session_store.append_to_transcript(
            session_id, message, return_identity=True,
        )
    else:
        await runner.async_session_store.append_to_transcript(session_id, message)
        identity = None
    return stamp, identity


def bind_ordinary_document_source(event, source):
    """Freeze receiving SDK provenance before topic/session recovery can retarget.

    Missing proof keeps plain conversation available, but cannot authorize an
    ordinary local file effect. Called inside the already admitted native scope.
    """
    from gateway.admitted_ingress import admitted_ingress
    from hermes_cli.friday_user_scope import ordinary_file_scope
    cap = ordinary_file_scope()
    if cap is not None and source.platform.value == "trueconf":
        from gateway.trueconf_custody import admitted_route
        from hermes_cli.friday_user_scope import ScopeDenied
        source._friday_document_guard = None
        try:
            admitted_route(source, cap)
        except ScopeDenied:
            return
        source._friday_document_guard = getattr(event, '_friday_document_guard', None)
        return
    if cap is None or source.platform != Platform.TELEGRAM:
        return
    # Native continuations may reuse this mutable source. Require fresh ingress.
    source._friday_document_guard = None
    source._friday_document_route = None
    proof = admitted_ingress(event, source, '')
    if not isinstance(proof, dict):
        return
    message = proof.get('message', {})
    expected = {'bot_id': cap.principal[2], 'user_id': source.user_id,
                'chat_id': source.chat_id, 'thread_id': source.thread_id or '',
                'message_id': source.message_id}
    if (proof.get('platform') != cap.principal[0]
            or proof.get('transport_profile') != cap.principal[1]
            or proof.get('runtime_profile') != cap.profile
            or source.user_id != cap.principal[3]
            or any(message.get(k) != v for k, v in expected.items())):
        return
    source._friday_document_guard = getattr(event, '_friday_document_guard', None)
    source._friday_document_route = freeze_route({
        'transport_profile': cap.principal[1], 'runtime_profile': cap.profile,
        'bot_id': cap.principal[2], 'source': {'platform': source.platform.value,
            **{k:getattr(source,k) for k in ('chat_id','chat_type','user_id','thread_id','message_id')}}})


async def _mark_ordinary_file_recovery(runner, source, cap, route, artifacts):
    """Persist only host final-output ownership, never an ACK or answered claim.

    The exact event token is private and was bound after the turn lease. The
    original native document journal alone retains transport UNKNOWN/DELIVERED.
    """
    from gateway.session_identity import identity_of
    binding = getattr(source, '_friday_document_turn', None)
    session_id = getattr(source, '_friday_document_session_id', None)
    identity = identity_of(source)
    if (type(binding) is not tuple or len(binding) != 2
            or not all(isinstance(x, str) and x for x in binding)
            or not isinstance(session_id, str) or not session_id
            or identity is None or identity.transport_inferred
            or identity.runtime_home != cap.home or identity.runtime_profile != cap.profile
            or identity.transport_profile != cap.principal[1]
            or source.user_id != cap.principal[3]):
        raise ValueError('ordinary_file_recovery_owner_unavailable')
    cap.check()
    if source.platform.value == "trueconf":
        from gateway.trueconf_custody import recovery_route
        if recovery_route(source, cap) != route:
            raise ValueError('ordinary_file_recovery_owner_changed')
    else:
        route = freeze_route(route)
    owner = dict(runtime_home=str(cap.home), runtime_profile=cap.profile,
                 transport_profile=cap.principal[1], scope_key=cap.key,
                 principal=list(cap.principal), route=route)
    if not await runner.async_session_store.mark_managed_file_recovery(
            binding[0], binding[1], session_id, owner=owner, artifacts=artifacts):
        raise ValueError('ordinary_file_recovery_owner_changed')
    cap.check()


async def prepare_ordinary_file_recovery(runner, source, response):
    """Final-model boundary before transcript/streamed or ordinary file dispatch.

    Use the existing selected parser and immutable workspace snapshots. An
    example/quoted MEDIA string or an unavailable path is no delivery proof.
    A held phase preserves all pending/history; separate admission is needed
    to assess or deliver any still missing part, including a caption.
    """
    if getattr(source, '_friday_user_scope', None) is None or not isinstance(response, str):
        return
    from gateway.platforms.base import BasePlatformAdapter, _strip_media_directives
    from hermes_cli.friday_user_scope import workspace_document
    adapter = runner._delivery_adapter_for(source)
    if adapter is None:
        raise ValueError('ordinary_file_recovery_adapter_unavailable')
    media, remaining = adapter.extract_media(response)
    _, text = adapter.extract_images(remaining)
    local, _ = adapter.extract_local_files(_strip_media_directives(text).strip())
    paths = list(dict.fromkeys([path for path, _ in media] + local))
    if not paths:
        return
    if source.platform.value == "trueconf":
        from gateway.trueconf_custody import admitted_route, recovery_route
        from hermes_cli.friday_user_scope import current
        cap = current(required=True)
        _, owner = admitted_route(source, cap)
        if owner is not adapter:
            raise ValueError('ordinary_file_recovery_adapter_changed')
        actual_runner = adapter.gateway_runner
        route = recovery_route(source, cap)
        def check():
            admitted_route(source, cap)
    else:
        cap, actual_runner, _, route, check = _ordinary_authority(adapter, source)
    if actual_runner is not runner:
        raise ValueError('ordinary_file_recovery_runner_changed')
    artifacts = []
    for path in paths:
        check()
        data, relative = workspace_document(path)
        artifacts.append(dict(relative_path=relative, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data)))
    await _mark_ordinary_file_recovery(runner, source, cap, route, artifacts)
    check()
