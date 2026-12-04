"""Bounded, process-local evidence for an already armed Telegram wire window."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, replace
from functools import wraps
import math
from pathlib import PurePosixPath
import re
import time
from types import MappingProxyType
from weakref import ref

from gateway.session_identity import identity_of

_ROUTE = frozenset(("session_key", "source_profile", "transport_profile", "runtime_profile"))
_SCOPE = _ROUTE | {"bot_id", "authorization_home", "runtime_home"}
_DELIVERY = ContextVar("ordinary_dm_routed_writer", default=None)
_D05_CAPTION_SHA256 = "e26a90c0c880b9c99d2d3600a039514b408d6adbefb5778fb48ae620c05547d0"
_D05_SENDER_FIELDS = ("date", "caption_sha256", "file_unique_id", "file_name", "mime_type", "declared_bytes")


def ingress_scope(value):
    """Pin the private caller's route. This function grants no authorization."""
    if (type(value) is not dict or set(value) != _SCOPE or type(value["bot_id"]) is not int
            or not 0 < value["bot_id"] < 2**63
            or any(type(value[key]) is not str or "\x00" in value[key] or len(value[key]) > 512
                   for key in _SCOPE - {"bot_id"})
            or not all(value[key].strip() for key in _ROUTE - {"source_profile"})):
        raise ValueError("Exact ordinary DM ingress scope required")
    for key in ("authorization_home", "runtime_home"):
        path = PurePosixPath(value[key])
        if not path.is_absolute() or str(path) != value[key] or ".." in path.parts or path.anchor != "/":
            raise ValueError("Exact ordinary DM home required")
    return MappingProxyType(dict(value))


@dataclass
class _Dispatch:
    event_ref: object
    handoff: str = "unstarted"
    writer_task: object = None
    settled: bool = False
    s08_document: object = None
    s08_raw: object = None
    xlsx_native: object = None
    xlsx_turn: object = None
    d05_native: object = None
    d05_worker_checked: bool = False
    d01_rtf_native: object = None
    d01_rtf_publication: object = None
    d16_seed_native: object = None
    d16_seed_publication: object = None
    d16_seed_delivery: object = None
    d16_seed_attempted: bool = False
    d16_followon_native: object = None
    d16_followon_delivery: object = None
    d16_followon_attempted: bool = False


@dataclass
class _SelectedXLSXTurn:
    ingress: OrdinaryDMIngressOutcomes
    record: _Dispatch
    runner: object
    update: int
    token: object
    scope: object
    published: object
    session_id: str
    witness: object = None
    terminal: object = None

    def run(self, callback):
        from tools.scoped_xlsx_turn import observe_xlsx_turn

        with observe_xlsx_turn(self, self.session_id, self.token.owner_key,
                              self.scope, self.published) as witness:
            self.witness = witness
            return callback()

    def observe_completion(self, event, worker, response):
        from gateway.run_inbound_media import read_published_xlsx_input

        try:
            key, generation = self.token.owner_key, self.token.generation
            state = self.runner._peek_session_state(key)
            source = event.source
            if (self.ingress.select(event, source, identity_of(source), key) != self.update
                    or self.record.writer_task() is not asyncio.current_task()
                    or state is None or state.turn.event is not event
                    or state.persistent.run_generation != generation
                    or state.turn.lease_tokens.get(generation) is not self.token
                    or self.token.session_id != self.session_id
                    or self.record.xlsx_native[0] is not event.raw_message
                    or self.ingress._capture_xlsx(self.record.xlsx_native[1], event) != self.record.xlsx_native
                    or self.token.released is not False or self.token.lease.holder is not self.token
                    or not self.token.lease.lock.locked() or not worker.worker_done.is_set()
                    or not worker.executor_task.done() or worker.executor_task.cancelled()
                    or worker.timeout_fired.is_set() or worker.executor_task.result() is not response
                    or type(response) is not dict or response.get("completed") is not True
                    or response.get("failed") or response.get("interrupted")
                    or read_published_xlsx_input(event) != self.published):
                return
            self.terminal = self.witness.read_settled(self) if self.witness is not None else None
        except Exception:
            self.terminal = None
        finally:
            self.witness = None


@dataclass
class _RoutedWrite:
    evidence: OrdinaryDMIngressOutcomes
    update: int
    proof: dict
    expected_proof: dict
    payload: dict
    source: object
    task: asyncio.Task
    active: bool = True
    invoked: bool = False


class OrdinaryDMIngressOutcomes:
    def __init__(self, adapter, claim, window, armed, changed):
        self.adapter = adapter
        self.claim = claim
        self.window = window
        self.armed = armed
        self.scope = claim.ingress_scope
        self.bot = claim.updater.bot
        if type(self.bot.id) is not int or self.bot.id != self.scope["bot_id"]:
            raise ValueError("Selected Telegram receiving bot changed")
        self._seal = object()
        self._built = {}
        self._held = set()
        self._capacity_dropped = set()
        self._commits = {}
        self._admissions = None
        self._receipt_source = None
        self._s14_output = None
        self._unknown = None
        self._revision = 0
        self._changed = changed
        self._xlsx_input = None
        self._d05_cutoff = None
        self._d05_wait = None
        self._d05_worker_binding = None
        self._d01_rtf_cutoff = None
        self._d16_seed_cutoff = None
        self._d16_followon_cutoff = None
        self._d16_followon_ready = (
            asyncio.Event() if getattr(claim, "selected_d16_followon", None) is not None else None
        )

    def _enable_selected_xlsx(self, claim_sha256, scenario_sha256):
        """Bind the protected original wire arm to the exact Alder plan."""
        from tools.scoped_xlsx_turn import SCENARIO_SHA256, SOURCE_SHA256, SOURCE_BYTES

        wire = self._wire()
        if (claim_sha256 != self.claim.claim_sha256 or scenario_sha256 != SCENARIO_SHA256
                or self.claim.require_s08_document or self._xlsx_input is not None
                or self._d05_worker_binding is not None
                or self._built or wire is None or wire["state"] != "OPEN" or wire["target_update_ids"]):
            raise ValueError("s14_original_empty_wire_arm_required")
        self._xlsx_input = SOURCE_SHA256, SOURCE_BYTES

    def _capture_xlsx(self, native_update, event):
        from gateway.s08_document_custody import capture_document
        from tools.scoped_xlsx_turn import CAPTION_SHA256, SOURCE_NAME, SOURCE_MIME

        sdk = capture_document(self.adapter, native_update, event, actor=self.claim.user_id,
                               bot_id=self.scope["bot_id"], source_bytes=self._xlsx_input[1])
        if (sdk["file_name"], sdk["mime_type"], sdk["caption_sha256"]) != (
                SOURCE_NAME, SOURCE_MIME, CAPTION_SHA256):
            raise ValueError("s14_exact_sdk_xlsx_required")
        return event.raw_message, native_update, sdk

    def _capture_d05(self, native_update, event):
        from gateway.ordinary_d05_turn import SOURCE_BYTES, SOURCE_MIME, SOURCE_NAME
        from gateway.s08_document_custody import capture_document

        sdk = capture_document(self.adapter, native_update, event, actor=self.claim.user_id,
                               bot_id=self.scope["bot_id"], source_bytes=SOURCE_BYTES)
        if (sdk["file_name"], sdk["mime_type"], sdk["caption_sha256"]) != (
                SOURCE_NAME, SOURCE_MIME, _D05_CAPTION_SHA256):
            raise ValueError("d05_exact_sdk_docx_required")
        return event.raw_message, native_update, sdk

    def _bind_d05_worker(self, event, update):
        from gateway.ordinary_d05_turn import SCENARIO_SHA256, SOURCE_BYTES, SOURCE_SHA256, WorkerBinding
        from gateway.run_inbound_media import read_published_docx_input

        record = self._built[update]
        if record.d05_worker_checked:
            return None
        # A worker that starts before the original ACK is bound runs normally.
        # No later callback can retrofit a witness to that worker.
        record.d05_worker_checked = True
        cutoff = self._d05_cutoff
        if cutoff is None or record.d05_native is None:
            return None
        sender, wall_cutoff, cutoff_monotonic = cutoff
        started = sender[0]
        raw, native_update, sdk = record.d05_native
        if _d05_sender_identity(sdk) != sender:
            return None

        def check_publication(candidate):
            wire = self._wire()
            if (candidate is not event or event.raw_message is not raw or wire is None
                    or tuple(wire["target_update_ids"]) != (update,)
                    or self._d05_cutoff is not cutoff or self.window._cutoff != cutoff_monotonic
                    or not started <= time.time() <= wall_cutoff or time.monotonic() >= cutoff_monotonic
                    or self._capture_d05(native_update, event) != record.d05_native):
                return None
            return read_published_docx_input(event)

        published = check_publication(event)
        if published is None or (published.sha256, published.size_bytes) != (SOURCE_SHA256, SOURCE_BYTES):
            return None
        return WorkerBinding(SCENARIO_SHA256, self.claim.claim_sha256, raw, dict(sdk), published,
                             check_publication, started, wall_cutoff, cutoff_monotonic)

    def _read_settled_xlsx(self, claim_sha256, *, expected_wire=None):
        """Supply bounded process-local facts to the protected receiver before retirement."""
        if claim_sha256 != self.claim.claim_sha256 or self._settlement_state() != "SETTLED":
            return None
        wire = self._wire()
        if (wire is None or len(wire["target_update_ids"]) != 1
                or (expected_wire is not None and wire != expected_wire)):
            return None
        update, = wire["target_update_ids"]
        record = self._built[update]
        target = record.xlsx_turn
        if (target is None or target.terminal is None or target.token.released is not True
                or target.runner is not self.adapter.gateway_runner
                or target.runner.adapters.get(self.adapter.platform) is not self.adapter
                or target.token.owner_key != self.scope['session_key']
                or target.token.session_id != target.session_id or not target.token.lease.idle):
            return None
        state = target.runner._peek_session_state(target.token.owner_key)
        if (state is None or state.persistent.run_generation != target.token.generation
                or state.turn.event is not None or target.token.generation in state.turn.lease_tokens):
            return None
        from gateway.run_inbound_media import verify_published_xlsx_input
        from hermes_cli.friday_user_scope import _CURRENT, authority

        cap = target.scope
        ambient = _CURRENT.get()
        if ((ambient is not None and ambient is not cap)
                or str(cap.home) != self.scope['runtime_home']
                or str(cap.authorization_home) != self.scope['authorization_home']
                or cap.profile != self.scope['runtime_profile']):
            return None
        def still_current():
            return (target.runner is self.adapter.gateway_runner
                    and target.runner.adapters.get(self.adapter.platform) is self.adapter and self._wire() == wire)

        # The protected control-thread receiver has no routed task context.
        # Re-enter only the selected, already bound home for the synchronous check.
        try:
            with authority(cap.home):
                if not verify_published_xlsx_input(cap, target.published, still_current=still_current):
                    return None
        except Exception:
            return None
        return {**target.terminal, "sdk": dict(record.xlsx_native[2]),
                "turn_generation": target.token.generation, "sdk_and_worker_settled": True}

    def lost(self, reason):
        if self._unknown is None:
            self._unknown = reason
            if getattr(self.claim, "selected_c06", None) is not None:
                for record in self._built.values():
                    if hasattr(record, "c06_native"):
                        del record.c06_native
            self._revision += 1
            self._changed.set()
            if self._d05_wait is not None:
                self._d05_wait[1].set()
            if self._d16_followon_ready is not None:
                self._d16_followon_ready.set()

    def _wire(self):
        claim, adapter = self.claim, self.adapter
        arm = getattr(adapter, "_ordinary_dm_wire_arm", None)
        now = time.monotonic()
        try:
            if (self._unknown is not None or arm is None or arm.ingress is not self
                    or arm.window is not self.window
                    or getattr(adapter, "_ordinary_dm_wire_window", None) is not self.window
                    or asyncio.get_running_loop() is not claim.loop
                    or adapter._ordinary_dm_wire_updater(claim.generation) is not claim.updater
                    or getattr(adapter, "_bot", None) is not self.bot
                    or not self.armed <= now < claim.expires_monotonic
                    or claim.owner_is_current() is not True):
                self.lost("ingress_owner_generation_or_window_lost")
                return None
            wire = self.window.snapshot(now, current_generation=claim.generation, accepting=True)
            if wire["state"] == "UNKNOWN":
                self.lost("ingress_wire_coverage_lost")
                return None
            return wire
        except (Exception, asyncio.CancelledError):
            self.lost("ingress_observation_failed")
            return None

    def _selected_source(self, source):
        user = str(self.claim.user_id)
        return (getattr(getattr(source, "platform", None), "value", None) == "telegram"
                and (source.chat_type, source.user_id, source.chat_id, source.thread_id or "")
                == ("dm", user, user, ""))

    def built(self, event, *, native_update=None):
        if not self._selected_source(event.source):
            return
        wire = self._wire()
        update = event.platform_update_id
        selection = getattr(self.claim, "selected_d16_followon", None)
        if selection is not None and self._selected_source(event.source) and type(update) is int:
            from gateway.d16_followon_native import text_sha256

            if ((wire is not None and update in wire["target_update_ids"])
                    or (type(event.text) is str and text_sha256(event.text) == selection.text_sha256)):
                event.source._friday_d16_followon_ingress = (self._seal, update)
        if wire is None or type(update) is not int or update not in wire["target_update_ids"]:
            return
        if (event.internal or event.raw_message is None or event._ingress_update_id != update
                or update in self._built or len(self._built) >= self.claim.max_updates):
            self.lost("ingress_duplicate_or_unbound_native_event")
            return
        document = None
        if getattr(self.claim, "require_s08_document", False):
            from gateway.s08_document_custody import capture_document

            document = capture_document(self.adapter, native_update, event,
                                        actor=self.claim.user_id, bot_id=self.scope["bot_id"])
        xlsx_native = self._capture_xlsx(native_update, event) if self._xlsx_input is not None else None
        d05_native = self._capture_d05(native_update, event) if self._d05_worker_binding is not None else None
        d01_rtf_native = None
        if getattr(self.claim, "selected_d01_rtf", None) is not None:
            from gateway.d01_rtf_custody import SelectedRTFCandidate

            d01_rtf_native = SelectedRTFCandidate.capture(self, native_update, event)
        d16_native = None
        if getattr(self.claim, "selected_d16_seed", None) is not None:
            from gateway.d16_seed_custody import SelectedSeed

            d16_native = SelectedSeed.capture(self, native_update, event)
        d16_followon = None
        if getattr(self.claim, "selected_d16_followon", None) is not None:
            from gateway.d16_followon_native import SelectedText

            d16_followon = SelectedText.capture(self, native_update, event)
        self._built[update] = _Dispatch(ref(event), s08_document=document,
                                       s08_raw=event.raw_message if document is not None else None,
                                       xlsx_native=xlsx_native, d05_native=d05_native,
                                       d01_rtf_native=d01_rtf_native, d16_seed_native=d16_native,
                                       d16_followon_native=d16_followon)
        event._ordinary_dm_ingress_stamp = (self._seal, update)
        if getattr(self.claim, "selected_c06", None) is not None:
            from c06_ingress import capture_original

            scenario, run_id = self.claim.selected_c06
            capture_original(self, native_update, event, scenario_sha256=scenario, run_id=run_id)
        self._revision += 1

    def _stamp(self, event):
        stamp = getattr(event, "_ordinary_dm_ingress_stamp", None)
        if type(stamp) is tuple and len(stamp) == 2 and stamp[0] is self._seal:
            return stamp[1]
        return None

    def held(self, event, *, dropped=False):
        update = self._stamp(event)
        if update is None:
            if self._selected_source(event.source):
                wire = self._wire()
                claimed = getattr(event, "_ingress_update_id", None)
                if wire is not None and (claimed in wire["target_update_ids"]
                        or event._ingress_merged and claimed is None):
                    self.lost("ingress_unbound_held_event")
            return
        record = self._built[update]
        if (record.event_ref() is not event or event._ingress_merged
                or not self._selected_source(event.source)
                or event.platform_update_id != update or event._ingress_update_id != update):
            self.lost("ingress_unbound_or_merged_held_event")
            return
        if dropped:
            if update in self._capacity_dropped:
                return
            from plugins.platforms.telegram.telegram_ingress import message_provenance

            wire = self._wire()
            if (update not in self._held or record.handoff != "unstarted" or update in self._commits
                    or wire is None or update not in wire["target_update_ids"]
                    or not message_provenance(self.adapter, event)):
                self.lost("ingress_selected_held_queue_overflow_unproved")
                return
            self._held.remove(update)
            self._capacity_dropped.add(update)
        elif update in self._capacity_dropped:
            self.lost("ingress_capacity_dropped_event_reentered")
            return
        elif update not in self._held:
            self._held.add(update)
        else:
            return
        self._revision += 1
        self._changed.set()

    def select(self, event, source, identity, session_key):
        update = self._stamp(event)
        if update is None or update in self._capacity_dropped or not self._wire():
            return None
        record = self._built[update]
        if (record.event_ref() is not event or event.internal
                or record.s08_document is not None and record.s08_raw is not event.raw_message
                or event._ingress_merged or event.source is not source
                or type(event.platform_update_id) is not int or event.platform_update_id != update
                or type(event._ingress_update_id) is not int or event._ingress_update_id != update
                or not self._selected_source(source)
                or session_key != self.scope["session_key"]
                or (source.profile or "") != self.scope["source_profile"]
                or identity.adapter() is not self.adapter or identity.transport_inferred
                or str(identity.authorization_home) != self.scope["authorization_home"]
                or str(identity.runtime_home) != self.scope["runtime_home"]
                or identity.transport_profile != self.scope["transport_profile"]
                or identity.runtime_profile != self.scope["runtime_profile"]
                or event.raw_message is None or event.raw_message.get_bot() is not self.bot):
            self.lost("ingress_selected_route_or_event_changed")
            return None
        return update

    def refuse_external_word_hold(self, event):
        if self._stamp(event) is None:
            if not self._selected_source(event.source):
                return False
            wire = self._wire()
            if wire is not None and event.platform_update_id not in wire["target_update_ids"]:
                return False
        self.lost("ingress_claimed_external_word_hold")
        return True

    def handoff(self, event):
        update = self._stamp(event)
        if update is None or update in self._capacity_dropped or self._wire() is None:
            return None
        record = self._built[update]
        if record.event_ref() is not event or record.handoff != "unstarted":
            self.lost("ingress_native_handoff_reentered")
            return None
        record.handoff = "pending"
        self._revision += 1
        return record

    def handoff_returned(self, record, event, *, returned):
        if (not returned or asyncio.current_task().cancelling() or record.event_ref() is not event
                or event._gateway_accepted is not True):
            self.lost("ingress_native_handoff_unsettled")
            return
        if record.handoff != "pending" or self._wire() is None:
            self.lost("ingress_native_handoff_changed")
            return
        record.handoff = "returned"
        self._revision += 1
        self._changed.set()

    def dispatch_finished(self, event, session_key):
        update = self._stamp(event)
        if update is None:
            if session_key == self.scope["session_key"]:
                self._changed.set()
            return
        if self._wire() is None:
            return
        record = self._built[update]
        task = asyncio.current_task()
        if (session_key != self.scope["session_key"] or record.settled or record.event_ref() is not event
                or record.writer_task is None or record.writer_task() is not task or task.cancelling()
                or event.internal or event._ingress_merged or event.platform_update_id != update
                or event._ingress_update_id != update or not self._selected_source(event.source)):
            self.lost("ingress_background_writer_not_same_task")
            return
        if getattr(self.claim, "selected_c06", None) is not None:
            from c06_ingress import close_original_dispatch

            if not close_original_dispatch(self, record, event):
                self.lost("ingress_c06_original_dispatch_unproved")
                return
        record.writer_task = None
        record.s08_raw = None
        if record.xlsx_native is not None:
            raw, native_update, sdk = record.xlsx_native
            if event.raw_message is not raw or self._capture_xlsx(native_update, event)[2] != sdk:
                self.lost("ingress_xlsx_native_dispatch_event_changed")
                return
            record.xlsx_native = None, None, sdk
        if record.d05_native is not None:
            raw, native_update, sdk = record.d05_native
            if event.raw_message is not raw or self._capture_d05(native_update, event)[2] != sdk:
                self.lost("ingress_d05_native_dispatch_event_changed")
                return
            record.d05_native = None, None, sdk
        if record.d01_rtf_native is not None:
            from gateway.run_inbound_media import d01_rtf_publication_current

            if (not record.d01_rtf_native.is_original(self, event)
                    or not d01_rtf_publication_current(event, record.d01_rtf_publication)):
                self.lost("ingress_d01_rtf_original_publication_changed")
                return
            record.d01_rtf_native = replace(record.d01_rtf_native, raw=None, update=None)
        if record.d16_seed_native is not None:
            from gateway.run_inbound_media import d16_seed_publication_current

            if (not record.d16_seed_native.is_original(self, event)
                    or not d16_seed_publication_current(event, record.d16_seed_publication)):
                self.lost("ingress_d16_seed_original_publication_changed")
                return
            record.d16_seed_native = replace(record.d16_seed_native, raw=None, update=None)
        if record.d16_followon_native is not None:
            if not record.d16_followon_native.is_original(self, event):
                self.lost("ingress_d16_followon_original_text_changed")
                return
            record.d16_followon_native = replace(record.d16_followon_native, raw=None, update=None)
        record.settled = True
        self._revision += 1
        self._changed.set()

    def attempt(self, update, proof, payload, source):
        if update is None or payload is None or proof is None or not self._wire():
            return None
        message = proof["message"]
        user = str(self.claim.user_id)
        if (proof["platform"] != "telegram" or any(proof[key] != self.scope[key] for key in _ROUTE)
                or (message["bot_id"], message["user_id"], message["chat_id"], message["thread_id"],
                    message["platform_update_id"]) != (str(self.scope["bot_id"]), user, user, "", str(update))):
            self.lost("ingress_native_receipt_route_changed")
            return None

        if self._xlsx_input is not None:
            sdk = self._built[update].xlsx_native[2]
            media = message["media"]
            if (len(media) != 1 or message["message_id"] != sdk["native_message_id"]
                    or message["reply_to_message_id"] != ""
                    or payload != {"kind": "caption", "date": sdk["date"], "sha256": sdk["caption_sha256"]}):
                self.lost("s14_original_sdk_receipt_changed")
                return None
            item = media[0]
            origin = item["origin"]
            if (item["mime_type"] != sdk["mime_type"]
                    or item["content"] != {"sha256": self._xlsx_input[0], "size_bytes": self._xlsx_input[1]}
                    or any(origin[key] != message[key] for key in ("bot_id", "chat_id", "thread_id", "message_id"))
                    or any(origin[key] != sdk[key] for key in ("file_id", "file_unique_id", "declared_bytes"))):
                self.lost("s14_original_sdk_attachment_changed")
                return None
        if self._d05_worker_binding is not None:
            native = self._built[update].d05_native
            if (native is None or not _d05_document_pair(native[2], message)
                    or payload != {"kind": "caption", "date": native[2]["date"],
                                   "sha256": native[2]["caption_sha256"]}):
                self.lost("ingress_d05_original_sdk_receipt_changed")
                return None
        if getattr(self.claim, "selected_d01_rtf", None) is not None:
            from gateway.d01_rtf_custody import match_document
            from gateway.run_inbound_media import read_published_d01_rtf_input

            record = self._built[update]
            event = record.event_ref()
            native = record.d01_rtf_native
            publication = read_published_d01_rtf_input(event) if event is not None else None
            if (native is None or event is None or not native.is_original(self, event)
                    or not match_document(native.sdk, message) or payload != native.caption()
                    or publication is None or record.d01_rtf_publication is not None
                    or message["media"][0]["local_reference"] != str(publication.evidence.path)):
                self.lost("ingress_d01_rtf_original_sdk_or_publication_changed")
                return None
            record.d01_rtf_publication = publication
        if getattr(self.claim, "selected_d16_seed", None) is not None:
            from gateway.d16_seed_custody import match_document
            from gateway.run_inbound_media import read_published_d16_seed_input

            record = self._built[update]
            event = record.event_ref()
            native = record.d16_seed_native
            publication = read_published_d16_seed_input(event) if event is not None else None
            if (native is None or event is None or not native.is_original(self, event)
                    or not match_document(native.sdk, message) or payload != native.caption()
                    or publication is None or record.d16_seed_publication is not None
                    or message["media"][0]["local_reference"] != str(publication.evidence.path)):
                self.lost("ingress_d16_seed_original_sdk_or_publication_changed")
                return None
            record.d16_seed_publication = publication
        if getattr(self.claim, "selected_d16_followon", None) is not None:
            from gateway.d16_followon_native import match_text

            record = self._built[update]
            event = record.event_ref()
            native = record.d16_followon_native
            if (native is None or event is None or not native.is_original(self, event)
                    or not match_text(native.sdk, message, payload)):
                self.lost("ingress_d16_followon_original_sdk_text_changed")
                return None
        return _RoutedWrite(self, update, proof, deepcopy(proof), payload, source, asyncio.current_task())

    def readback(self):
        wire = self._wire()
        if wire is None:
            return {"state": "UNKNOWN", "reason": self._unknown}
        ids = wire["target_update_ids"]
        capacity_dropped = tuple(update for update in ids if update in self._capacity_dropped)
        capacity = {"capacity_dropped_update_ids": capacity_dropped} if capacity_dropped else {}
        missing = tuple(update for update in ids if update not in self._commits and update not in self._held
                        and update not in self._capacity_dropped)
        if wire["state"] != "LOCAL_WIRE_CLOSED" or missing:
            return {"state": "UNKNOWN", "reason": "ingress_window_or_dispositions_incomplete",
                    "missing_update_ids": missing, **capacity}
        return {
            "state": "OBSERVED_PENDING_CALLER_CLOSURE",
            "claim_sha256": self.claim.claim_sha256,
            "generation": self.claim.generation,
            "armed_monotonic": self.armed,
            "expires_monotonic": self.claim.expires_monotonic,
            "revision": self._revision,
            "wire": wire,
            "held_update_ids": tuple(update for update in ids if update in self._held),
            "committed_pairs": tuple(self._commits[update] for update in ids if update in self._commits),
            "admissions": self._admissions,
            **capacity,
        }

    def _settlement_state(self):
        adapter = self.adapter
        runner = adapter.gateway_runner
        if runner is None or runner.adapters.get(adapter.platform) is not adapter:
            return "UNKNOWN"
        wire = self._wire()
        if wire is None:
            return "UNKNOWN"
        if wire["state"] != "LOCAL_WIRE_CLOSED":
            return None
        updates = wire["target_update_ids"]
        if not updates:
            return "EMPTY"
        if any(update in self._capacity_dropped for update in updates):
            return "CAPACITY_DROPPED"
        if any(update in self._held for update in updates):
            return "HELD"
        if self._admissions is None or any(
                update not in self._commits or self._built[update].handoff != "returned"
                or not self._built[update].settled for update in updates):
            return None
        key = self.scope["session_key"]
        if (key in adapter._pending_messages or key in adapter._text_debounce
                or key in adapter._active_sessions or key in adapter._session_tasks):
            return None
        return "SETTLED"

    async def wait_for_settlement(self, deadline):
        """Wait on native changes within the already authenticated caller's deadline."""
        cutoff = self.window._cutoff
        if cutoff is None or type(deadline) not in (int, float) or not 0 <= deadline < 2**63:
            return "UNKNOWN"
        deadline = min(deadline, self.claim.expires_monotonic)
        try:
            async with asyncio.timeout(max(0, deadline - time.monotonic())):
                while time.monotonic() < deadline:
                    # The clear and read run on the owning loop without yielding.
                    self._changed.clear()
                    if self.window._cutoff != cutoff:
                        return "UNKNOWN"
                    state = self._settlement_state()
                    if time.monotonic() >= deadline:
                        break
                    if state is not None:
                        return state
                    await self._changed.wait()
        except TimeoutError:
            pass
        return "EXPIRED"


def _ingress(adapter):
    arm = getattr(adapter, "_ordinary_dm_wire_arm", None)
    return getattr(arm, "ingress", None)


def built_event(adapter, event, *, native_update=None):
    evidence = _ingress(adapter)
    if evidence is not None:
        try:
            if native_update is None:
                evidence.built(event)
            else:
                evidence.built(event, native_update=native_update)
        except (Exception, asyncio.CancelledError):
            evidence.lost("ingress_event_observation_failed")


def refuse_external_word_hold(adapter, event):
    evidence = _ingress(adapter)
    return evidence is not None and evidence.refuse_external_word_hold(event)


def begin_handoff(adapter, event):
    evidence = _ingress(adapter)
    if evidence is not None:
        try:
            record = evidence.handoff(event)
            if record is not None:
                return evidence, record
        except (Exception, asyncio.CancelledError):
            evidence.lost("ingress_handoff_observation_failed")
    return None


def end_handoff(ticket, event, *, returned):
    if ticket is not None:
        evidence, record = ticket
        try:
            evidence.handoff_returned(record, event, returned=returned)
        except (Exception, asyncio.CancelledError):
            evidence.lost("ingress_handoff_return_observation_failed")


def finished_dispatch(adapter, event, session_key):
    evidence = _ingress(adapter)
    if evidence is not None:
        try:
            evidence.dispatch_finished(event, session_key)
        except (Exception, asyncio.CancelledError):
            evidence.lost("ingress_dispatch_finalization_observation_failed")


def held_event(adapter, event, *, dropped=False):
    evidence = _ingress(adapter)
    if evidence is not None:
        try:
            evidence.held(event, dropped=dropped)
        except (Exception, asyncio.CancelledError):
            evidence.lost("ingress_hold_observation_failed")


def lost_ingress(adapter, reason):
    evidence = _ingress(adapter)
    if evidence is not None:
        evidence.lost(reason)


def routed_event(event, source, session_key):
    evidence = None
    try:
        identity = identity_of(source)
        if identity is not None:
            evidence = _ingress(identity.adapter())
        if evidence is not None:
            update = evidence.select(event, source, identity, session_key)
            if update is not None:
                return evidence, update, source
    except (Exception, asyncio.CancelledError):
        if evidence is not None:
            evidence.lost("ingress_routed_selection_failed")
    return None


def enable_d05_terminal(evidence, claim_sha256, scenario_sha256, run_id):
    """Enable D05 only while the exact protected arm is empty on its owning loop."""
    from gateway.ordinary_d05_turn import SCENARIO_SHA256

    claim = evidence.claim
    wire = evidence._wire()
    if (claim_sha256 != claim.claim_sha256 or scenario_sha256 != SCENARIO_SHA256
            or type(run_id) is not str or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", run_id) is None
            or getattr(claim, "selected_d05", None) != (scenario_sha256, run_id)
            or claim.require_s08_document or getattr(claim, "selected_s14", None) is not None
            or evidence._xlsx_input is not None or evidence._d05_worker_binding is not None
            or evidence._built or evidence.window._cutoff is not None
            or wire is None or wire["state"] != "OPEN" or wire["target_update_ids"]):
        raise ValueError("d05_original_empty_wire_arm_required")
    evidence._d05_worker_binding = evidence._bind_d05_worker


def _d05_bound_wire(evidence, claim_sha256, run_id, cutoff_monotonic):
    from gateway.ordinary_d05_turn import SCENARIO_SHA256

    if (claim_sha256 == evidence.claim.claim_sha256
            and getattr(evidence.claim, "selected_d05", None) == (SCENARIO_SHA256, run_id)
            and evidence._d05_worker_binding is not None
            and evidence.window._cutoff == cutoff_monotonic):
        return evidence._wire()
    return None


def _d05_original_attempt(clock, run):
    # R4 samples send_dispatch_at again immediately before POST.
    return clock, run["sent_task_reference"], run["send_intent_at"], run["deadline"], run["send_timeout_seconds"]


def authorize_d05_worker_wait(evidence, claim_sha256, run_id, wait_until, sender, run):
    wire = _d05_bound_wire(evidence, claim_sha256, run_id, None)
    if (wire is None or wire["state"] != "OPEN" or wire["target_update_ids"]
            or evidence._d05_wait is not None or not math.isfinite(wait_until)
            or not time.monotonic() < wait_until <= evidence.claim.expires_monotonic):
        raise ValueError("d05_exact_prewire_wait_authorization_required")
    evidence._d05_wait = (wait_until, asyncio.Event(),
                          deepcopy(_d05_original_attempt(sender["clock"], run)), deepcopy(sender))


def require_d05_prewire_cutoff(evidence, clock, run):
    wait = evidence._d05_wait
    if wait is None or wait[2] != _d05_original_attempt(clock, run) or time.monotonic() >= wait[0]:
        raise ValueError("d05_original_prewire_cutoff_required")
    return deepcopy(wait[3])


async def wait_d05_original_cutoff(runner, event, source, session_id, key, generation):
    try:
        return await _wait_d05_original_cutoff(runner, event, source, session_id, key, generation)
    except Exception:
        return False


async def _wait_d05_original_cutoff(runner, event, source, session_id, key, generation):
    # Yield only the admitted D05 writer, never Telegram polling or another worker.
    identity = identity_of(source)
    evidence = _ingress(identity.adapter()) if identity is not None else None
    wait = getattr(evidence, "_d05_wait", None)
    if wait is None:
        return False
    update = evidence.select(event, source, identity, key)
    if update is None:
        return False
    record = evidence._built[update]
    state = runner._peek_session_state(key)
    token = state.turn.lease_tokens.get(generation) if state is not None else None
    task = asyncio.current_task()

    def owns_writer():
        return (task is not None and not task.cancelling()
                and record.writer_task is not None and record.writer_task() is task and not record.settled
                and runner is evidence.adapter.gateway_runner
                and runner.adapters.get(evidence.adapter.platform) is evidence.adapter
                and evidence.adapter._session_tasks.get(key) is task
                and runner._peek_session_state(key) is state and runner._is_session_run_current(key, generation)
                and state is not None and state.turn.event is event and token is not None
                and state.turn.lease_tokens.get(generation) is token
                and token.session_id == session_id and token.owner_key == key and token.generation == generation
                and token.released is False and token.lease.holder is token and token.lease.lock.locked())

    def current():
        return (evidence._d05_wait is wait and evidence._built.get(update) is record
                and record.d05_native is not None and not record.d05_worker_checked
                and update in evidence._commits and evidence.select(event, source, identity, key) == update)

    if record.writer_task is None or record.writer_task() is not task:
        return False
    if not owns_writer():
        raise asyncio.CancelledError
    if not current():
        return False
    wait_until, ready, _, _ = wait
    if ready.is_set():
        return evidence._d05_cutoff is not None
    try:
        async with asyncio.timeout_at(wait_until):
            await ready.wait()
    except TimeoutError:
        if not owns_writer():
            raise asyncio.CancelledError
        record.d05_worker_checked = True
        return False
    if not owns_writer():
        raise asyncio.CancelledError
    return evidence._d05_cutoff is not None and current()


def _d05_sender_identity(sender):
    return tuple(sender[field] for field in _D05_SENDER_FIELDS)


def bind_d05_cutoff(evidence, claim_sha256, run_id, sender, wall_cutoff, cutoff_monotonic):
    """Bind the original ACK and wire cutoff together on the owning loop."""
    from gateway.ordinary_d05_turn import SOURCE_BYTES, SOURCE_MIME, SOURCE_NAME
    from gateway.s08_document_custody import _opaque, _positive

    if (evidence._d05_cutoff is not None or evidence.window._cutoff is not None
            or _d05_bound_wire(evidence, claim_sha256, run_id, None) is None
            or type(sender) is not dict or set(sender) != set(_D05_SENDER_FIELDS)
            or not _positive(sender["date"]) or not _opaque(sender["file_unique_id"])
            or type(sender["declared_bytes"]) is not int
            or (sender["file_name"], sender["mime_type"], sender["declared_bytes"], sender["caption_sha256"])
            != (SOURCE_NAME, SOURCE_MIME, SOURCE_BYTES, _D05_CAPTION_SHA256)
            or not all(type(value) in (int, float) and math.isfinite(value)
                       for value in (wall_cutoff, cutoff_monotonic))
            or not sender["date"] <= time.time() <= wall_cutoff
            or not time.monotonic() < cutoff_monotonic < evidence.claim.expires_monotonic):
        raise ValueError("d05_original_ack_cutoff_required")
    binding = _d05_sender_identity(sender), wall_cutoff, cutoff_monotonic
    if evidence._d05_wait is not None and time.monotonic() >= evidence._d05_wait[0]:
        raise ValueError("d05_original_prewire_cutoff_deadline_elapsed")
    evidence.window.bind_cutoff(cutoff_monotonic)
    evidence._d05_cutoff = binding
    if evidence._d05_wait is not None:
        evidence._d05_wait[1].set()


def require_d05_finalize_binding(evidence, claim_sha256, run_id, sender, wall_cutoff, cutoff_monotonic):
    """Recheck the original ACK and exact selected worker before FINALIZE can reserve."""
    wire = _d05_bound_wire(evidence, claim_sha256, run_id, cutoff_monotonic)
    if (wire is None or len(wire["target_update_ids"]) != 1
            or type(sender) is not dict or set(sender) != set(_D05_SENDER_FIELDS)
            or evidence._d05_cutoff != (_d05_sender_identity(sender), wall_cutoff, cutoff_monotonic)):
        raise ValueError("d05_finalize_original_ack_cutoff_required")
    update, = wire["target_update_ids"]
    record = evidence._built.get(update)
    worker = getattr(record, "_d05_selected_worker", None)
    if (worker is None or worker.invalid or record.d05_native is None or update not in evidence._commits
            or worker.record is not record or worker.evidence is not evidence
            or worker.event is not record.event_ref() or worker.event.raw_message is not worker.pin.raw_message
            or worker.pin.sdk != record.d05_native[2]
            or _d05_sender_identity(worker.pin.sdk) != _d05_sender_identity(sender)
            or (worker.pin.started, worker.pin.cutoff, worker.pin.deadline)
            != (sender["date"], wall_cutoff, cutoff_monotonic)):
        raise ValueError("d05_finalize_original_selected_worker_required")


def _d05_document_pair(sdk, message):
    from gateway.ordinary_d05_turn import SOURCE_BYTES, SOURCE_SHA256

    media = message["media"]
    if (len(media) != 1 or tuple(message[field] for field in (
            "platform_update_id", "message_id", "bot_id", "user_id", "chat_id", "thread_id",
            "reply_to_message_id")) != (sdk["update_id"], sdk["native_message_id"], sdk["bot_id"],
                                       sdk["actor_id"], sdk["actor_id"], "", "")):
        return False
    item = media[0]
    origin = item["origin"]
    return (item["mime_type"] == sdk["mime_type"]
            and item["content"] == {"sha256": SOURCE_SHA256, "size_bytes": SOURCE_BYTES}
            and all(origin[key] == message[key] for key in ("bot_id", "chat_id", "thread_id", "message_id"))
            and all(origin[key] == sdk[key] for key in ("file_id", "file_unique_id", "declared_bytes")))


def selected_d05_publication(event, message):
    """Pin descriptor provenance to the original SDK document and download receipt."""
    if getattr(event, "_ordinary_dm_ingress_stamp", None) is None:
        return False
    try:
        source = event.source
        identity = identity_of(source)
        evidence = _ingress(identity.adapter()) if identity is not None else None
        if evidence is None or evidence._d05_worker_binding is None:
            return False
        update = evidence.select(event, source, identity, evidence.scope["session_key"])
        native = evidence._built[update].d05_native if update is not None else None
        return (native is not None and native[0] is event.raw_message
                and evidence._capture_d05(native[1], event) == native
                and _d05_document_pair(native[2], message))
    except Exception:
        return False


def selected_xlsx_publication(event):
    """Collect descriptor provenance only for this selected original arm."""
    if getattr(event, "_ordinary_dm_ingress_stamp", None) is None:
        return False
    source = event.source
    identity = identity_of(source)
    evidence = _ingress(identity.adapter()) if identity is not None else None
    if evidence is None or evidence._xlsx_input is None:
        return False
    update = evidence.select(event, source, identity, evidence.scope["session_key"])
    return update is not None and evidence._built[update].xlsx_native is not None


def _capture_c06_worker_input(runner, event, source, session_id, key, generation):
    identity = identity_of(source)
    evidence = _ingress(identity.adapter()) if identity is not None else None
    if evidence is None or getattr(evidence.claim, "selected_c06", None) is None:
        return
    update = evidence.select(event, source, identity, key)
    if update is None:
        return
    try:
        from c06_ingress import bind_worker_original

        bind_worker_original(evidence, runner, event, session_id, key, generation, update)
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, AttributeError):
        evidence.lost("ingress_c06_original_worker_input_unproved")


def _select_xlsx_worker(runner, event, source, session_id, key, generation):
    """Bind only the exact admitted SDK event in its original background writer."""
    evidence = None
    try:
        identity = identity_of(source)
        evidence = _ingress(identity.adapter()) if identity is not None else None
        if evidence is None or evidence._xlsx_input is None:
            return None
        update = evidence.select(event, source, identity, key)
        if update is None:
            return None
        record = evidence._built[update]
        state = runner._peek_session_state(key)
        token = state.turn.lease_tokens.get(generation) if state is not None else None
        if (record.xlsx_native is None or record.xlsx_native[0] is not event.raw_message
                or evidence._capture_xlsx(record.xlsx_native[1], event) != record.xlsx_native
                or record.xlsx_turn is not None or record.settled or record.writer_task is None
                or record.writer_task() is not asyncio.current_task() or update not in evidence._commits
                or runner is not evidence.adapter.gateway_runner
                or runner.adapters.get(evidence.adapter.platform) is not evidence.adapter
                or not runner._is_session_run_current(key, generation)
                or state.turn.event is not event or token is None or token.released is not False
                or token.session_id != session_id or token.owner_key != key or token.generation != generation
                or token.lease.holder is not token or not token.lease.lock.locked()):
            evidence.lost("ingress_selected_xlsx_writer_or_lease_changed")
            return None
        from gateway.run_inbound_media import read_published_xlsx_input
        from hermes_cli.friday_user_scope import current

        source_input = read_published_xlsx_input(event)
        if source_input is None or (source_input.sha256, source_input.size_bytes) != evidence._xlsx_input:
            evidence.lost("ingress_selected_xlsx_publication_changed")
            return None
        record.xlsx_turn = _SelectedXLSXTurn(evidence, record, runner, update, token,
                                           current(required=True), source_input, session_id)
        return record.xlsx_turn
    except Exception:
        if evidence is not None:
            evidence.lost("ingress_selected_xlsx_worker_observation_failed")
        return None


def _select_d05_worker(runner, event, source, session_id, key, generation):
    """Select the original worker only on its protected D05 wire arm."""
    try:
        identity = identity_of(source)
        evidence = _ingress(identity.adapter()) if identity is not None else None
        binding = getattr(evidence, "_d05_worker_binding", None)
        if callable(binding):
            from gateway.ordinary_d05_turn import select_worker

            return select_worker(evidence, binding, runner, event, source, identity, session_id, key, generation)
    except Exception:
        return None
    return None


@contextmanager
def routed_write(selected, proof, payload):
    attempt = None
    if selected is not None:
        evidence, update, source = selected
        try:
            attempt = evidence.attempt(update, proof, payload, source)
        except (Exception, asyncio.CancelledError):
            evidence.lost("ingress_routed_receipt_observation_failed")
    token = _DELIVERY.set(attempt)
    try:
        yield
    finally:
        if attempt is not None:
            attempt.active = False
        _DELIVERY.reset(token)


def routed_admission_callback(admissions):
    """Keep the registered callback's signature and ordinary None return."""
    ordinary = admissions.record

    @wraps(ordinary)
    def callback(**kwargs):
        attempt = _DELIVERY.get()
        if (attempt is None or not attempt.active
                or kwargs.get("admitted_ingress") is not attempt.proof):
            return ordinary(**kwargs)
        evidence = attempt.evidence
        from hermes_constants import get_hermes_home

        def current_store():
            return (attempt.active and asyncio.current_task() is attempt.task
                    and evidence._wire() is not None
                    and str(get_hermes_home()) == evidence.scope["runtime_home"]
                    and (evidence._admissions is None or evidence._admissions is admissions))

        try:
            eligible = (current_store() and not attempt.invoked and attempt.update not in evidence._commits
                        and attempt.proof == attempt.expected_proof)
        except (RuntimeError, ValueError):
            eligible = False
        if not eligible:
            evidence.lost("ingress_routed_store_or_callback_changed")
            return ordinary(**kwargs)
        attempt.invoked = True
        try:
            committed = admissions.record_payload_commit(
                admitted_ingress=attempt.expected_proof, session_key=kwargs["session_key"],
                message_id=kwargs["message_id"], source=kwargs["source"],
                platform=kwargs["platform"], telegram_payload_v1=attempt.payload,
            )
        except BaseException:
            evidence.lost("ingress_writer_return_unknown")
            raise
        try:
            if (committed is None or not current_store()
                    or committed.durable.state is not admissions.state or committed.update_id != str(attempt.update)):
                evidence.lost("ingress_missing_foreign_or_late_writer_return")
            else:
                evidence._admissions = admissions
                evidence._commits[attempt.update] = committed
                if evidence._receipt_source is None:
                    evidence._receipt_source = attempt.source
                tasks = getattr(evidence.adapter, "_session_tasks", {})
                if tasks.get(evidence.scope["session_key"]) is attempt.task:
                    evidence._built[attempt.update].writer_task = ref(attempt.task)
                evidence._revision += 1
        except (Exception, asyncio.CancelledError):
            evidence.lost("ingress_writer_return_unproved")
        return None

    return callback
