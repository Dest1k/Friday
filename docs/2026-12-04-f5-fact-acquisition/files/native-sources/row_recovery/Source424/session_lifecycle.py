"""SessionStore explicit suspension, crash-recovery markers, pruning and shared clock/id helpers."""

from __future__ import annotations

import logging
import copy
import hashlib
import json
import os
import posixpath
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Optional

from hermes_state_ids import new_session_id

if TYPE_CHECKING:
    from gateway.session import SessionEntry, SessionSource

# Log-record parity with the origin module.
logger = logging.getLogger("gateway.session")


def _now() -> datetime:
    """Return the current local time."""
    return datetime.now()


def _new_session_id(now: datetime) -> str:
    return new_session_id(now, hex_len=8)


def _iso(dt: Optional[datetime]) -> Optional[str]:
    return dt.isoformat() if dt else None


def _parse_iso(value) -> Optional[datetime]:
    """``datetime.fromisoformat`` that returns None for empty/malformed input."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


_MANAGED_FILE_RECOVERY = "_friday_managed_file_recovery"
_MANAGED_FILE_GENERATION = "_friday_managed_file_generation"
_MANAGED_FILE_SCHEMA = "friday.managed-file-recovery.v1"


def protected_odt_turn(token):
    """Identify a process-local F06 turn that cannot resume as a model turn."""
    return isinstance(token, str) and token.startswith("f06:")


def protected_archive_turn(token):
    """A protected archive marker survives until its exact operation is settled."""
    return isinstance(token, str) and token.startswith("a06a07:")


def _managed_text(value, maximum=4096):
    return (isinstance(value, str) and 0 < len(value) <= maximum
            and value == value.strip() and not any(ord(c) < 32 for c in value))


def _managed_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _managed_file_owner(owner):
    """Validate the typed host record, without reading policy, a store or a transcript."""
    if (not isinstance(owner, dict) or set(owner) != {
            "runtime_home", "runtime_profile", "transport_profile", "scope_key", "principal", "route"}
            or not _managed_text(owner["runtime_home"])
            or not owner["runtime_home"].startswith("/")
            or posixpath.normpath(owner["runtime_home"]) != owner["runtime_home"]
            or not _managed_text(owner["runtime_profile"], 128)
            or not _managed_text(owner["transport_profile"], 128)
            or not _managed_digest(owner["scope_key"])):
        raise ValueError("managed_file_owner_invalid")
    principal, route = owner["principal"], owner["route"]
    if (not isinstance(principal, list) or len(principal) != 4
            or any(not _managed_text(v, 128) for v in principal)
            or principal[0] not in {"telegram", "trueconf"} or principal[1] != owner["transport_profile"]
            or not isinstance(route, dict)
            or set(route) != {"transport_profile", "runtime_profile", "bot_id", "source"}
            or route["transport_profile"] != owner["transport_profile"]
            or route["runtime_profile"] != owner["runtime_profile"]
            or route["bot_id"] != principal[2]):
        raise ValueError("managed_file_owner_invalid")
    source = route["source"]
    fields = {"platform", "chat_id", "chat_type", "user_id", "thread_id", "message_id", "profile"}
    if (not isinstance(source, dict) or set(source) != fields
            or any(not _managed_text(source[k], 128) for k in fields - {"thread_id"})
            or source["platform"] != principal[0]
            or source["profile"] != owner["runtime_profile"]
            or source["user_id"] != principal[3]
            or source["chat_type"] not in {"dm", "group", "channel", "thread"}):
        raise ValueError("managed_file_owner_invalid")
    if principal[0] == "trueconf":
        from gateway.trueconf_access import valid_id, valid_scope
        if (not valid_scope(principal[2])
                or not all(valid_id(source[name]) for name in ("chat_id", "user_id", "message_id"))
                or source["thread_id"] is not None or source["chat_type"] not in {"dm", "group"}):
            raise ValueError("managed_file_owner_invalid")
    else:
        for value in (principal[2], principal[3], source["message_id"]):
            if not value.isascii() or not value.isdecimal() or int(value) <= 0:
                raise ValueError("managed_file_owner_invalid")
        try:
            if str(int(source["chat_id"])) != source["chat_id"] or int(source["chat_id"]) == 0:
                raise ValueError("managed_file_owner_invalid")
        except (TypeError, ValueError):
            raise ValueError("managed_file_owner_invalid") from None
        topic = source["thread_id"]
        if topic is not None and (not _managed_text(topic, 128) or not topic.isascii()
                                  or not topic.isdecimal() or int(topic) <= 0):
            raise ValueError("managed_file_owner_invalid")
    digest = hashlib.sha256(json.dumps(principal, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    if digest != owner["scope_key"]:
        raise ValueError("managed_file_owner_invalid")
    return copy.deepcopy(owner)


def _managed_file_artifacts(artifacts):
    if not isinstance(artifacts, list) or len(artifacts) > 10000:
        raise ValueError("managed_file_artifacts_invalid")
    result, seen = [], set()
    for row in artifacts:
        if not isinstance(row, dict) or set(row) != {"relative_path", "sha256", "bytes"}:
            raise ValueError("managed_file_artifacts_invalid")
        path = row["relative_path"]
        if (not _managed_text(path, 1024) or path.startswith("/") or "\\" in path
                or any(part in {"", ".", ".."} for part in path.split("/"))
                or posixpath.normpath(path) != path or path in seen
                or not _managed_digest(row["sha256"])
                or type(row["bytes"]) is not int or not 0 <= row["bytes"] <= 1_000_000):
            raise ValueError("managed_file_artifacts_invalid")
        seen.add(path)
        result.append(dict(row))
    return result


def _managed_owner_matches(entry, owner):
    origin = getattr(entry, "origin", None)
    key = getattr(entry, "session_key", "")
    parts = key.split(":", 2) if isinstance(key, str) else []
    if len(parts) != 3 or parts[0] != "agent":
        return False
    profile = {"main": "default", "main~": "main"}.get(parts[1], parts[1])
    if (origin is None or owner["runtime_profile"] != profile
            or owner["transport_profile"] != getattr(entry, "transport_profile", None)
            or (getattr(origin, "profile", None) or owner["transport_profile"]) != profile):
        return False
    source = owner["route"]["source"]
    platform = getattr(origin, "platform", None)
    if source["platform"] != getattr(platform, "value", platform):
        return False
    if source["platform"] == "trueconf" and getattr(origin, "scope_id", None) != owner["route"]["bot_id"]:
        return False
    # The routing origin belongs to session creation/recovery, not each inbound
    # event. Its message_id may predate the exact active turn. The live producer
    # already froze that turn's admitted message_id in owner.route.source; host
    # token/session/start/generation CAS keeps this phase on that turn. Compare
    # only the stable routing identity here, preserving the frozen message id.
    return all(source[k] == getattr(origin, k, None) for k in (
        "chat_id", "chat_type", "user_id", "thread_id"))


def managed_file_recovery_state(entry):
    """Pure no-replay fence: None (absent/stale/foreign), held, or unavailable.

    This private routing-index phase only owns model recovery. It never proves a
    document attempt, UNKNOWN, a receipt, or whole-answer delivery. Only the narrow
    host setter creates it; transcript/display/event metadata is never consulted.
    A retained host generation survives normal marker clear and is replaced by
    the next mark, so an old phase cannot suppress a later turn after its clear.
    """
    metadata = getattr(entry, "metadata", None)
    if not isinstance(metadata, dict):
        return None
    row, generation = metadata.get(_MANAGED_FILE_RECOVERY), metadata.get(_MANAGED_FILE_GENERATION)
    if (not isinstance(row, dict) or not _managed_text(generation, 128)
            or row.get("token") != generation):
        return None
    active = getattr(entry, "active_turn_token", None)
    if active is not None and active != generation:
        return None
    for name in ("session_key", "session_id"):
        if name in row and row[name] != getattr(entry, name, None):
            return None
    try:
        if (set(row) != {"schema", "phase", "token", "session_key", "session_id", "started_at",
                         "owner", "artifacts", "response_sha256"}
                or row["schema"] != _MANAGED_FILE_SCHEMA or row["phase"] != "FINAL_OUTPUT_READY"
                or not _managed_text(row["session_key"]) or not _managed_text(row["session_id"])
                or not _managed_text(row["started_at"], 128)
                or _parse_iso(row["started_at"]) is None
                or _parse_iso(row["started_at"]).utcoffset() is None
                or row["response_sha256"] is not None and not _managed_digest(row["response_sha256"])):
            return "unavailable"
        owner = _managed_file_owner(row["owner"])
        artifacts = _managed_file_artifacts(row["artifacts"])
        if not artifacts and row["response_sha256"] is None:
            return "unavailable"
        if not _managed_owner_matches(entry, owner):
            return None
        if active is not None and row["started_at"] != _iso(getattr(entry, "active_turn_started_at", None)):
            return None
        if len(json.dumps(row, ensure_ascii=False, allow_nan=False).encode()) > 65536:
            return "unavailable"
        return "held"
    except (TypeError, ValueError, KeyError, OverflowError):
        return "unavailable"


# Auto-continue freshness window (1 hour) after the ``resume_pending`` mark; ``gateway/run.py``
# bridges config.yaml ``agent.gateway_auto_continue_freshness`` into the env var at startup.
_AUTO_CONTINUE_FRESHNESS_SECS_DEFAULT = 60 * 60


def auto_continue_freshness_window() -> float:
    """Resume-scheduler freshness window; stale automation never discards the transcript."""
    raw = os.environ.get("HERMES_AUTO_CONTINUE_FRESHNESS")
    try:
        return float(raw) if raw else float(_AUTO_CONTINUE_FRESHNESS_SECS_DEFAULT)
    except (TypeError, ValueError):
        return float(_AUTO_CONTINUE_FRESHNESS_SECS_DEFAULT)


class SessionLifecycleMixin:
    """SessionStore explicit boundaries and crash-recovery markers."""

    def _is_session_ended_in_db(self, session_id: str, session_key: Optional[str] = None) -> bool:
        """True iff state.db says the session is gone: ended (non-null end_reason) or hard-deleted
        (no row in a readable owning DB). No DB or a DB error -> False (same failure mode as
        ``_prune_stale_sessions_locked``). Lets routing self-heal a session finalized or deleted
        while the gateway stays alive. Store resolved from the owning profile.

        Used by ``get_or_create_session`` to self-heal at routing time: ``_prune_stale_sessions_locked``
        only runs at startup, so a session ended in the DB while the gateway stays alive (any path that
        finalizes the row without clearing sessions.json) would otherwise be reused as a live routing key
        and silently swallow every subsequent message until the next restart (#54878 — the live-gateway
        variant of #52804/FM9). A hard delete is the same shape one step further: the row is GONE, not
        merely ended, and reusing the route makes run_agent's INSERT OR IGNORE resurrect the deleted
        session with its old id (#42422) — so a missing row is treated exactly like an ended one. DB
        errors are non-fatal — never block routing on a failed lookup.
        The store is resolved from the row's owning profile rather than the ambient scope: an unscoped
        background writer keeps its own copy of the same session, and comparing against that copy reports a
        live session as ended (#66887).

        Pass *session_key* when the owning key is known but the id may have left the routing index:
        after the self-heal re-homes the key, the id has no owner and would resolve to the launch
        store, which never holds a routed profile's rows (#118862).
        """
        db = self._db_for_key(session_key) if session_key else self._db_for_session_id(session_id)
        if not db or not session_id:
            return False
        try:
            row = db.get_session(session_id)
        except Exception:
            return False
        return row is None or row.get("end_reason") is not None

    def _route_reset_reason(self, entry: SessionEntry) -> Optional[str]:
        """Only explicit suspension replaces a routed conversation; time never does."""
        return "suspended" if entry.suspended else None

    def _update_entry(self, session_key: str, mutate) -> bool:
        """Apply ``mutate(entry)`` under ``_lock`` and full-save; False when the entry is missing
        or *mutate* returned False (nothing to persist)."""
        with self._lock:
            entry = self._entry_locked(session_key)
            if entry is None or mutate(entry) is False:
                return False
            self._save()
            return True

    def _update_all_entries_locked(self, mutate) -> int:
        """Apply ``mutate(entry) -> bool`` to every entry under ``_lock``; save once if any
        returned True. Returns the count that did."""
        with self._lock:
            self._ensure_loaded_locked()
            changed = sum(1 for entry in self._entries.values() if mutate(entry))
            if changed:
                self._save()
        return changed

    def suspend_session(self, session_key: str) -> bool:
        """Mark a session suspended so it auto-resets on next access (/stop). True if it existed.

        Used by ``/stop`` to prevent stuck sessions from being resumed after a gateway restart (#7536).
        """
        return self._update_entry(session_key, lambda e: setattr(e, "suspended", True))

    def _set_turn_marker_locked(self, session_key: str, entry: SessionEntry, token, started_at) -> None:
        """Persist the active-turn pair BEFORE publishing it in memory, so a failed write can
        neither leak an unowned token nor drop a live one. Lock held."""
        candidate = entry.to_dict()
        candidate["active_turn_token"] = token
        candidate["active_turn_started_at"] = _iso(started_at)
        metadata = None
        if token is not None:
            metadata = copy.deepcopy(entry.metadata)
            metadata[_MANAGED_FILE_GENERATION] = token
            candidate["metadata"] = metadata
        touched = _now() if started_at is not None else None
        if touched is not None:
            # Keeps the legacy 120s startup heuristic working for an older binary during a rolling
            # downgrade/upgrade window.
            candidate["updated_at"] = touched.isoformat()
        self._save_entry(session_key, entry_data=candidate, lock_held=True)
        entry.active_turn_token = token
        entry.active_turn_started_at = started_at
        if metadata is not None:
            entry.metadata = metadata
        if touched is not None:
            entry.updated_at = touched

    def mark_turn_active(
        self, session_key: str, *, protected_odt_session_id: str | None = None,
        protected_archive_session_id: str | None = None,
    ) -> Optional[str]:
        """Persist exact ownership of the running agent turn; returns the opaque token for
        :meth:`clear_turn_active`. Re-marking replaces the previous token so a stale asynchronous
        unwind cannot clear a newer turn."""
        if protected_odt_session_id is not None and protected_archive_session_id is not None:
            raise ValueError("multiple_protected_turn_types")
        token = uuid.uuid4().hex
        protected_session_id = protected_odt_session_id
        if protected_odt_session_id is not None:
            token = "f06:" + token
        elif protected_archive_session_id is not None:
            token = "a06a07:" + token
            protected_session_id = protected_archive_session_id
        with self._lock:
            entry = self._entry_locked(session_key)
            if (entry is None or protected_archive_turn(entry.active_turn_token)
                    or protected_session_id is not None
                    and (entry.session_id != protected_session_id or entry.active_turn_token
                         or entry.resume_pending or entry.suspended
                         or managed_file_recovery_state(entry) is not None)):
                return None
            # Aware UTC, unlike the local wall clock elsewhere: the next process compares it with
            # epoch transcript timestamps and may run in another zone (DST, container vs unit TZ).
            self._set_turn_marker_locked(session_key, entry, token, datetime.now(timezone.utc))
        return token

    def clear_turn_active(self, session_key: str, token: str) -> bool:
        """Compare-and-swap clear an active-turn marker; ``False`` when the entry disappeared or a
        newer turn owns it."""
        with self._lock:
            entry = self._entry_locked(session_key)
            if entry is None or entry.active_turn_token != token:
                return False
            self._set_turn_marker_locked(session_key, entry, None, None)
        return True

    def mark_managed_file_recovery(
        self, session_key: str, token: str, session_id: str, *, owner, artifacts, response_sha256=None,
    ) -> bool:
        """Persist a host final-file phase before any managed file delivery effect.

        False means the exact active token/session no longer owns the entry. Invalid
        authority, malformed current phase or conflicting same-turn snapshots raise
        ValueError; save errors propagate. Neither memory nor freshness advances on
        save failure. The caller must refuse delivery unless this returns True.
        Same-turn calls merge artifacts, preserving owner and known response. The
        native 10000-file ceiling and 65536-byte host-phase bound refuse before
        delivery; the metadata bound does not promise all such plans fit.
        Transport status remains exclusively in the ordinary native file journal.
        """
        if (not _managed_text(session_key) or not _managed_text(token, 128)
                or not _managed_text(session_id)
                or response_sha256 is not None and not _managed_digest(response_sha256)):
            raise ValueError("managed_file_recovery_invalid")
        owner, artifacts = _managed_file_owner(owner), _managed_file_artifacts(artifacts)
        if not artifacts and response_sha256 is None:
            raise ValueError("managed_file_recovery_empty")
        with self._lock:
            entry = self._entry_locked(session_key)
            if (entry is None or entry.active_turn_token != token or entry.session_id != session_id):
                return False
            if (not isinstance(entry.active_turn_started_at, datetime)
                    or entry.active_turn_started_at.utcoffset() is None
                    or not _managed_owner_matches(entry, owner)):
                raise ValueError("managed_file_recovery_owner_mismatch")
            metadata = copy.deepcopy(entry.metadata)
            generation = metadata.get(_MANAGED_FILE_GENERATION)
            if generation is not None and generation != token:
                raise ValueError("managed_file_recovery_generation_mismatch")
            metadata[_MANAGED_FILE_GENERATION] = token  # pre-upgrade active token, exact CAS above
            old = metadata.get(_MANAGED_FILE_RECOVERY)
            if isinstance(old, dict) and old.get("token") == token:
                # Validate against the new metadata only for a legacy active marker
                # that had no host generation field before this invocation.
                shadow = copy.copy(entry)
                shadow.metadata = metadata
                if managed_file_recovery_state(shadow) != "held" or old["owner"] != owner:
                    raise ValueError("managed_file_recovery_existing_invalid")
                if old["response_sha256"] is not None:
                    if response_sha256 is not None and response_sha256 != old["response_sha256"]:
                        raise ValueError("managed_file_recovery_response_conflict")
                    response_sha256 = old["response_sha256"]
                merged = {row["relative_path"]: row for row in old["artifacts"]}
                for row in artifacts:
                    if row["relative_path"] in merged and merged[row["relative_path"]] != row:
                        raise ValueError("managed_file_recovery_artifact_conflict")
                    merged[row["relative_path"]] = row
                artifacts = _managed_file_artifacts(list(merged.values()))
            row = {"schema": _MANAGED_FILE_SCHEMA, "phase": "FINAL_OUTPUT_READY", "token": token,
                   "session_key": session_key, "session_id": session_id,
                   "started_at": _iso(entry.active_turn_started_at), "owner": owner,
                   "artifacts": artifacts, "response_sha256": response_sha256}
            if len(json.dumps(row, ensure_ascii=False, allow_nan=False).encode()) > 65536:
                raise ValueError("managed_file_recovery_quota")
            metadata[_MANAGED_FILE_RECOVERY] = row
            candidate = entry.to_dict()
            candidate["metadata"] = metadata
            self._save_entry(session_key, entry_data=candidate, lock_held=True)
            entry.metadata = metadata
        return True

    def recover_interrupted_turns(self, max_age_seconds: int = 60 * 60) -> int:
        """Promote crash-left turn markers into ``resume_pending`` (unclean startup only).
        Old/invalid markers are cleared without resuming; suspended sessions are never re-armed.
        Returns the number of newly promoted sessions."""
        now, epoch_now = _now(), time.time()
        promoted = 0

        def _promote(entry: SessionEntry) -> bool:
            nonlocal promoted
            if protected_archive_turn(entry.active_turn_token):
                return False
            if protected_odt_turn(entry.active_turn_token):
                entry.active_turn_token = None
                entry.active_turn_started_at = None
                return True
            if managed_file_recovery_state(entry) in {"held", "unavailable"}:
                return False  # preserve the exact active/pending work; no delivery is inferred
            if not entry.active_turn_token:
                return False
            started_at = entry.active_turn_started_at
            # Epoch arithmetic: a pre-upgrade naive marker reads as local time, an aware one exactly.
            marker_is_stale = started_at is None or (
                max_age_seconds > 0 and epoch_now - started_at.timestamp() > max_age_seconds
            )
            if not marker_is_stale and not entry.suspended:
                if entry.resume_pending:
                    # A drain-timeout marker is more specific; keep it.
                    if entry.last_resume_marked_at is None:
                        entry.last_resume_marked_at = now
                else:
                    entry.resume_pending = True
                    entry.resume_reason = "restart_interrupted"
                    entry.last_resume_marked_at = now  # freshness starts at discovery
                    promoted += 1
            entry.active_turn_token = None
            entry.active_turn_started_at = None
            return True

        self._update_all_entries_locked(_promote)
        return promoted

    def discard_active_turn_markers(self) -> int:
        """Clear orphan turn markers after a verified clean shutdown."""
        def _discard(entry: SessionEntry) -> bool:
            if protected_archive_turn(entry.active_turn_token):
                return False
            if not entry.active_turn_token and entry.active_turn_started_at is None:
                return False
            entry.active_turn_token = None
            entry.active_turn_started_at = None
            return True
        return self._update_all_entries_locked(_discard)

    def mark_resume_pending(self, session_key: str, reason: str = "restart_timeout") -> bool:
        """Mark a session resumable after a restart interruption (keeps the session_id/transcript,
        unlike ``suspend_session``). True if marked."""
        def _apply(entry: SessionEntry):
            if (protected_odt_turn(entry.active_turn_token) or protected_archive_turn(entry.active_turn_token)
                    or entry.suspended):
                return False
            entry.resume_pending = True
            entry.resume_reason = reason
            entry.last_resume_marked_at = _now()
        return self._update_entry(session_key, _apply)

    def clear_resume_pending(self, session_key: str) -> bool:
        """Clear the resume-pending flag after a successful resumed turn; True if cleared."""
        def _apply(entry: SessionEntry):
            if not entry.resume_pending:
                return False
            entry.resume_pending = False
            entry.resume_reason = None
            entry.last_resume_marked_at = None
        return self._update_entry(session_key, _apply)

    def prune_old_entries(self, max_age_days: int) -> int:
        """Drop routing entries idle (by ``updated_at``) for more than max_age_days; suspended
        entries and entries with active background processes are kept. Only the key -> session_id
        mapping is dropped (the transcript stays). ``max_age_days <= 0`` disables. Returns count."""
        if max_age_days is None or max_age_days <= 0:
            return 0
        cutoff = _now() - timedelta(days=max_age_days)
        with self._lock:
            self._ensure_loaded_locked()
            removed_keys = [
                key for key, entry in list(self._entries.items())
                if not entry.suspended and not protected_archive_turn(entry.active_turn_token)
                # The callback is keyed by session_key, NOT session_id.
                and not self._has_active_processes_safe(entry.session_key, context="prune")
                and entry.updated_at < cutoff
            ]
            for key in removed_keys:
                self._entries.pop(key, None)
            if removed_keys:
                self._save()
        if removed_keys:
            logger.info("SessionStore pruned %d entries older than %d days",
                        len(removed_keys), max_age_days)
        return len(removed_keys)
