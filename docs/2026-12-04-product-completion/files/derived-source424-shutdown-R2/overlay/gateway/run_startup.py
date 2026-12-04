"""Startup sequence, resume/restore and handoff methods for GatewayRunner.

Split out of ``gateway/run.py``; bound onto ``GatewayRunner`` via the MRO.
``gateway.run`` internals are imported lazily inside method bodies (import cycle),
so ``patch("gateway.run.X")`` keeps intercepting them at call time.
"""

from __future__ import annotations

import asyncio
import dataclasses
import faulthandler
import hashlib
import json
import threading
import uuid
import logging
import os
import signal
import time
from contextlib import nullcontext, suppress
from contextvars import copy_context
from pathlib import Path
from agent.i18n import t
from gateway.config import Platform
from gateway.delivery import looks_like_telegram_private_chat_id
from gateway.platforms.base import BasePlatformAdapter
from gateway.platforms.event import MessageEvent, MessageType
from gateway.session import SessionSource, build_session_key
from gateway.restart import (
    DEFAULT_GATEWAY_CRON_DRAIN_TIMEOUT, GATEWAY_FATAL_CONFIG_EXIT_CODE, is_global_startup_conflict
)
from gateway.run_shutdown import _log_suppressed, _send_error
from gateway.shutdown_watchdog import (
    DEFAULT_HEARTBEAT_INTERVAL_S, DEFAULT_LOOP_WATCHDOG_INTERVAL_S,
    DEFAULT_LOOP_WATCHDOG_MAX_STRIKES, DEFAULT_LOOP_WATCHDOG_TIMEOUT_S, loop_heartbeat_forever,
)
from typing import Any, Dict, Optional, Tuple

# Log-record parity with the origin module.
logger = logging.getLogger("gateway.run")


def recover_left_core_in(home: Path, *, hydrate_secrets: bool = True) -> None:
    """Install the catalog plugin of every feature that left core (Home Assistant) *home* uses, in
    *home*'s runtime scope (its config, secrets and allow_lazy_installs); once per process per home.
    Blocking: call it off the event loop."""
    from gateway.run import _profile_runtime_scope
    from hermes_cli.left_core_migration import recover_at_startup
    with _profile_runtime_scope(Path(home), hydrate_secrets=hydrate_secrets):
        recover_at_startup()


def recover_left_core_at_gateway_start() -> None:
    """Left-core migration for the homes whose platform config the runner loads first: the launch
    home and the default root (the multiplex primary; a named launcher is then served as a
    secondary). Every secondary runs :func:`recover_left_core_in` before its plugins are discovered,
    so a platform plugin it gets starts its adapter in the same gateway start."""
    from hermes_cli.left_core_migration import recover_at_startup
    from hermes_constants import get_default_hermes_root, get_hermes_home
    recover_at_startup()
    root = Path(get_default_hermes_root())
    if root.resolve() != Path(get_hermes_home()).resolve():
        recover_left_core_in(root)


class GatewayStartupMixin:
    """Startup sequence, resume/restore and handoff methods for GatewayRunner."""

    def _delivery_boot_sweep_begin(self):
        """Current-process evidence only; a new start invalidates every prior observation.

        No disk success receipt is written or restored. The existing authenticated
        loop projection binds this generation to its answering PID/birth/boot.
        """
        generation = uuid.uuid4().hex
        self._delivery_boot_sweep_observation = dict(
            schema="frw.gateway.delivery-boot-sweep.v1", scope="full_boot",
            start_generation=generation, start_monotonic=time.monotonic(),
            startup_outcome="running", claim_outcome="not_run", enabled=None,
            sweep_outcome="not_run", returned_success=False,
            sweep_started_monotonic=None, sweep_finished_monotonic=None,
            target_scope_sha256=None, target_count=None,
            resume_clear="not_run", failure_phase=None,
            startup_finished_monotonic=None,
        )
        self._delivery_boot_sweep_entered = (generation, threading.Event())
        return generation

    def _delivery_boot_sweep_update(self, generation, **fields):
        current = getattr(self, "_delivery_boot_sweep_observation", None)
        if generation is not None and current is not None and current["start_generation"] == generation:
            # Replace, never mutate: the readonly loop projection takes a coherent copy.
            self._delivery_boot_sweep_observation = dict(current, **fields)

    def _delivery_boot_sweep_readonly(self):
        current = getattr(self, "_delivery_boot_sweep_observation", None)
        if current is None:
            return None
        entered = getattr(self, "_delivery_boot_sweep_entered", None)
        if entered is None or entered[0] != current["start_generation"]:
            raise RuntimeError("delivery_boot_sweep_generation_unavailable")
        result = dict(current, entered=entered[1].is_set(),
                      failed_resume_latch=getattr(self, "_delivery_resume_recovery_failed", False))
        if current is not self._delivery_boot_sweep_observation:
            raise RuntimeError("delivery_boot_sweep_projection_racing")
        return result

    @staticmethod
    def _delivery_boot_target_scope(targets):
        # Only a domain-separated commitment to platform/profile labels is exposed;
        # no chat IDs, paths, content, arguments or credential material.
        rows = sorted([list(target) for target in targets], key=lambda row: (row[0], row[1] or ""))
        raw = json.dumps(rows, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        return hashlib.sha256(b"frw.delivery-target-scope.v1\0" + raw).hexdigest()

    @staticmethod
    def _log_agent_budget() -> None:
        """Report the ENFORCED per-turn budget: ``agent.max_turns`` is bridged into
        ``HERMES_MAX_ITERATIONS`` before this runs, so the env slot already carries the config value;
        resolve it the same way the turn loop does (``none``/``unlimited`` spellings included) instead of
        ``int()`` on the raw string with an invented ``500`` default (#116888)."""
        from hermes_cli.config import TURN_LIMIT_UNLIMITED, resolve_turn_limit
        limit = resolve_turn_limit(os.getenv("HERMES_MAX_ITERATIONS"))
        logger.info("Agent budget: max_iterations=%s (agent.max_turns from config.yaml, else the HERMES_MAX_ITERATIONS bridge)",
                    "unlimited" if limit == TURN_LIMIT_UNLIMITED else limit)

    # A configured platform failed non-retryably this boot and is parked: every "we are serving"
    # status stamp (startup, drain release, scale-to-zero wake) must say ``degraded``, not ``running``.
    _startup_parked_platforms: bool = False

    def _serving_state(self) -> str:
        return "degraded" if self._startup_parked_platforms else "running"

    async def _run_startup_resume_event(
        self, adapter: BasePlatformAdapter, event: MessageEvent, session_key: str,
    ) -> None:
        """Dispatch one synthetic startup resume and wait for its agent turn (inbound stays queued
        until it finishes, else a user message can race it)."""
        from gateway.run import _AGENT_PENDING_SENTINEL
        try:
            await adapter.handle_message(event)
            session_tasks = getattr(adapter, "_session_tasks", {})
            task = session_tasks.get(session_key) if isinstance(session_tasks, dict) else None
            if task is not None:
                await asyncio.shield(task)
        finally:
            # Release the pre-claimed slot if handle_message raised before _handle_message took ownership.
            _pre_state = self._peek_session_state(session_key)
            if (_pre_state.turn.agent if _pre_state else None) is _AGENT_PENDING_SENTINEL:
                self._release_running_agent_state(session_key)

    def _queue_startup_restore_event(self, event: MessageEvent) -> None:
        queue = getattr(self, "_startup_restore_queue", None)
        if queue is None:
            queue = self._startup_restore_queue = []
        queue.append(event)
        with suppress(Exception):
            source = event.source
            logger.info(
                "Queued inbound message during gateway startup restore: platform=%s chat=%s",
                source.platform.value if source and source.platform else "unknown",
                source.chat_id if source else "unknown",
            )

    async def _drain_startup_restore_queue(self) -> int:
        """Replay inbound messages queued while startup auto-resume ran."""
        drained = 0
        queue = getattr(self, "_startup_restore_queue", None) or []
        while queue:
            if self._startup_should_abort():
                return drained
            event = queue.pop(0)
            try:
                source = getattr(event, "source", None)
                adapter = self._intake_adapter_for(source)
                if adapter is None:
                    logger.debug(
                        "Dropping startup-restore queued message: adapter unavailable for %s",
                        getattr(getattr(source, "platform", None), "value", None),
                    )
                    continue
                # Mark the replay so _handle_message does not re-queue it while the restore gate is closed.
                with suppress(Exception):
                    setattr(event, "_hermes_startup_restore_replay", True)
                await adapter.handle_message(event)
            except Exception:
                # One bad replay must not abort the drain: the remaining queued
                # events still deserve their turn, and a raise here used to skip
                # the gate release in _finish_startup_restore entirely.
                logger.warning("Startup-restore queued replay failed; continuing drain", exc_info=True)
                continue
            drained += 1
        return drained

    @staticmethod
    def _start_free_tier_bootstrap() -> None:
        """One bootstrap per process. `run_bootstrap` already records its own failure in the boot record
        and never raises, so this is a plain call; it exists as a method so tests can seam it."""
        from hermes_cli.free_tier_bootstrap import run_bootstrap
        run_bootstrap(announce=False)

    def _start_startup_warmup(self) -> None:
        """Kick off the boot turn-machinery warm-up so it overlaps the network-bound platform
        connects; ``_finish_startup_restore`` awaits it (bounded)."""
        from gateway.run import _startup_warmup_timeout_secs
        if _startup_warmup_timeout_secs() <= 0:
            self._startup_warmup_task = None
            return
        self._startup_warmup_task = asyncio.ensure_future(self._warm_turn_prerequisites())

    async def _run_boot_probe_in_launch_scope(self, fn):
        """Run a boot-time probe on the default executor under the LAUNCH profile's scope when
        multiplexing (the ``_discover_gateway_mcp_tools`` shape). Boot probes (``check_fn``s, the
        free-tier bootstrap) read profile-scoped secrets; an unscoped read under multiplex fails
        closed, so routing overrides resolve as absent and default routing applies. ``copy_context``
        carries the contextvars across the executor hop; single-profile keeps environ semantics."""
        loop = asyncio.get_running_loop()
        if getattr(self.config, "multiplex_profiles", False):
            from gateway.run import _async_profile_runtime_scope
            from hermes_constants import get_hermes_home
            try:
                async with _async_profile_runtime_scope(get_hermes_home()):
                    return await loop.run_in_executor(None, copy_context().run, fn)
            except Exception:
                # Same fallback as load_gateway_config_for_runner: a scope that cannot be built must not
                # abort startup; the probe runs unscoped as it did before.
                logger.debug("multiplex launch-scope entry failed for boot probe %s; running unscoped",
                             getattr(fn, "__name__", fn), exc_info=True)
        return await loop.run_in_executor(None, copy_context().run, fn)

    async def _run_free_tier_bootstrap(self) -> None:
        """The free-tier bootstrap mints the Portal identity through the same profile-scoped routing
        overrides the warm-up resolves, so it takes the same launch-profile binding."""
        await self._run_boot_probe_in_launch_scope(self._start_free_tier_bootstrap)

    async def _warm_turn_prerequisites(self) -> None:
        """Initialize turn machinery on an executor thread before the gate opens. Never raises: a
        failed warm-up degrades to lazy init and must not block startup."""
        from gateway.run import _warm_turn_machinery_sync
        with _log_suppressed(
            logging.WARNING, "Turn-machinery warm-up failed; first inbound turn will initialize lazily",
            exc_info=True,
        ):
            t0 = time.monotonic()
            tool_count = await self._run_boot_probe_in_launch_scope(_warm_turn_machinery_sync)
            logger.info(
                "Turn machinery warmed in %.1fs (%d tool schema(s) materialized)",
                time.monotonic() - t0, tool_count,
            )

    async def _await_startup_warmup(self) -> None:
        """Bounded wait for the boot warm-up. On timeout the gate opens anyway (availability outranks
        prompt completeness for a WEDGED init); the warm-up continues and a late failure is logged."""
        from gateway.run import _startup_warmup_timeout_secs
        task = getattr(self, "_startup_warmup_task", None)
        if task is None or task.done():
            return
        timeout = _startup_warmup_timeout_secs()
        if timeout <= 0:
            return
        await self._wait_bounded_or_release(
            {task}, timeout,
            "Turn-machinery warm-up still running after %.0fs; opening inbound gate anyway — the "
            "first turn may see lazily initialized machinery (#99373). Warm-up continues in the background.",
            "boot turn-machinery warm-up failed after gate release", level=logging.DEBUG,
        )

    async def _wait_bounded_or_release(
        self, tasks: set, timeout: float, warn_fmt: str, late_msg: str, *,
        level: int = logging.WARNING, track: bool = False,
    ) -> set:
        """``asyncio.wait`` (which, unlike wait_for/gather+timeout, does NOT cancel on timeout) with
        the gate-release warning + late-failure callback every boot gate uses. Returns ``done``.
        ``warn_fmt`` takes ``%.0fs`` (timeout) and optionally ``%d`` (pending count). A non-positive
        ``timeout`` opts out of the bound ("wait forever")."""
        if timeout <= 0:
            await asyncio.gather(*tasks, return_exceptions=True)
            return set(tasks)
        done, pending = await asyncio.wait(tasks, timeout=timeout)
        if pending:
            args = (timeout, len(pending)) if warn_fmt.count("%") > 1 else (timeout,)
            await asyncio.to_thread(logger.warning, warn_fmt, *args)
            late = self._late_failure_callback(late_msg, level=level)
            for task in pending:
                task.add_done_callback(late)
                if track:
                    self._retain_background_task(task)
        return done

    async def _finish_startup_restore(self) -> None:
        """Wait (BOUNDED by ``_startup_restore_drain_timeout_secs``) for startup auto-resume, then
        release + drain inbound. On timeout the gate opens and resume turns finish in the background
        (NOT cancelled) — safe because ``_schedule_resume_pending_sessions`` claims each
        ``_running_agents`` slot SYNCHRONOUSLY first, so drained inbound queues behind."""
        from gateway.run import _startup_restore_drain_timeout_secs
        drained = 0
        try:
            tasks = list(getattr(self, "_startup_restore_tasks", []) or [])
            if tasks:
                # Tasks outliving the gate get a late-failure callback (their done-callback only discards them).
                done = await self._wait_bounded_or_release(
                    set(tasks), _startup_restore_drain_timeout_secs(),
                    "Startup-restore gate released after %.0fs with %d boot auto-resume turn(s) "
                    "still running; draining inbound queue now (resume slots already claimed, so no "
                    "duplicate agents). Slow turn(s) continue in the background.",
                    "background startup auto-resume task failed after gate release", level=logging.DEBUG,
                )
                report = self._late_failure_callback("startup auto-resume task failed", level=logging.DEBUG)
                for task in done:
                    report(task)
            self._startup_restore_tasks = []
            if self._startup_should_abort():
                return
            # Warm the turn machinery BEFORE the queue drains: inbound turns must not build skeleton prompts.
            await self._await_startup_warmup()
            if self._startup_should_abort():
                return
            drained = await self._drain_startup_restore_queue()
        finally:
            # The inbound gate must open no matter what raised above it (bounded wait, warm-up,
            # drain): a stuck _startup_restore_in_progress would queue every non-internal inbound
            # forever (run_inbound.py reads this flag first). See #116514.
            self._startup_restore_in_progress = False
        if drained:
            logger.info("Drained %d inbound message(s) queued during startup restore", drained)

    @staticmethod
    def _late_failure_callback(message: str, *, level: int = logging.WARNING):
        """Done-callback for boot-path tasks that outlive the startup-restore gate: surface a late
        failure otherwise swallowed once the task leaves ``_background_tasks``. Cancellation is
        expected (shutdown), not an error."""
        def _report(task: "asyncio.Task") -> None:
            if task.cancelled():
                return
            exc = task.exception()
            if exc is not None:
                logger.log(level, message, exc_info=(type(exc), exc, exc.__traceback__))
        return _report

    async def _run_owned_startup_cleanup(self, awaitable, message: str):
        """Retain cleanup independently of caller/background cancellation until it settles.

        This is only cleanup custody, not a background send or a replacement stop task.
        Individual adapter operations retain their existing configured deadlines.
        """
        tasks = getattr(self, "_startup_cleanup_tasks", None)
        if tasks is None:
            tasks = self._startup_cleanup_tasks = set()
        task = self._track_task_in(tasks, asyncio.create_task(awaitable))
        task.add_done_callback(self._late_failure_callback(message))
        def _remember_failure(done):
            if done.cancelled() or done.exception() is not None:
                self._startup_cleanup_failure = message
        task.add_done_callback(_remember_failure)
        return await asyncio.shield(task)

    async def _release_unsent_boot_claims(self, claimed: list) -> None:
        """Release only rows the caller has established were never dispatched."""
        async def _release():
            first_error = None
            for row in claimed:
                if row.get("adopted"):
                    continue
                try:
                    await self._release_runtime_claim_quiet(
                        row["obligation_id"], "boot claim release failed for %s",
                        row.get("last_error") or "startup_stopped",
                    )
                except BaseException as error:
                    logger.error("Unsent obligation %s cleanup interrupted; release unconfirmed", row["obligation_id"], exc_info=True)
                    if first_error is None:
                        first_error = error
            if first_error is not None:
                raise first_error
        if claimed:
            await self._run_owned_startup_cleanup(_release(), "startup unsent claim cleanup failed")

    async def _await_startup_boot_sends(self, *, planned_restart_notification_pending: bool) -> None:
        """Run boot-path sends without letting them pin the inbound restore gate (one Telegram
        flood-control sleep must not freeze inbound on every platform): same bounded wait as the
        resume gate, sends finish in the background on timeout. The ledger claim + ``resume_pending``
        clear run INLINE before the send task exists — deferring it let a hung notification expire the
        gate with zero rows claimed, so answered turns were replayed AND redelivered.

        ``_send_restart_notification`` and ``_redeliver_pending_obligations`` used to be awaited inline
        *before* ``_finish_startup_restore`` released the gate. See #91969.
        """
        from gateway.run import _startup_restore_drain_timeout_secs
        if self._startup_should_abort():
            return
        observation = getattr(self, "_delivery_boot_sweep_observation", None)
        boot_generation = observation["start_generation"] if observation is not None else None
        claimed = await self._claim_pending_obligations(_boot_generation=boot_generation)

        async def _boot_sends() -> None:
            redelivery_started = False
            try:
                if self._startup_should_abort():
                    return
                await self._send_restart_notification()
                if self._startup_should_abort():
                    return
                if planned_restart_notification_pending:
                    await self._replay_pending_planned_restart_notification()
                    if self._startup_should_abort():
                        return
                redelivery_started = True
                await self._redeliver_claimed_obligations(claimed)
            finally:
                if not redelivery_started:
                    await self._release_unsent_boot_claims(claimed)

        if not hasattr(self, "_startup_cleanup_tasks"):
            self._startup_cleanup_tasks = set()
        boot_task = self._retain_background_task(self._track_task_in(
            self._startup_cleanup_tasks, asyncio.create_task(_boot_sends()),
        ))
        boot_task.add_done_callback(self._late_failure_callback("boot-path send failed"))
        timeout = _startup_restore_drain_timeout_secs()
        if timeout <= 0:
            await boot_task  # unbounded: a failing send surfaces here (unlike the gate path)
            return
        try:
            await self._wait_bounded_or_release(
                {boot_task}, timeout,
                "Boot-path sends still running after %.0fs; releasing inbound gate so other platforms are not "
                "frozen. Restart notification / obligation redelivery continue in the background.",
                "background boot-path send failed after gate release: see traceback", track=True,
            )
        except asyncio.CancelledError:
            boot_task.cancel()
            raise

    @staticmethod
    def _delivery_resume_generation(entry):
        return tuple(getattr(entry, key, None) for key in (
            "session_key", "session_id", "transport_profile", "last_resume_marked_at",
            "updated_at", "active_turn_token", "active_turn_started_at"))

    async def _clear_resume_pending_for_claimed_obligations(
        self, claimed: list, *, require_success: bool = False
    ) -> list:
        """Clear resume flags and return rows safe to redeliver. Startup recovery is best-effort;
        runtime reconnect recovery (``require_success``) is stricter: if the session-store write
        fails the response must not be sent, or the turn could be resumed too."""
        sendable = []
        for row in claimed:
            session_key = row.get("session_key") or ""
            if not session_key:
                sendable.append(row)
                continue
            if row.get("platform") == "telegram":
                # Snapshot values, not the mutable SessionEntry: a failed save can
                # already have changed its in-memory resume_pending field.
                with self.session_store._lock:
                    self.session_store._ensure_loaded_locked()
                    entry = self.session_store._entries.get(session_key)
                    if entry is not None:
                        veto = getattr(self, "_delivery_resume_veto", None)
                        if veto is None:
                            veto = self._delivery_resume_veto = set()
                        veto.add(self._delivery_resume_generation(entry))
            try:
                await self.async_session_store.clear_resume_pending(session_key)
            except Exception:
                logger.debug("clear_resume_pending failed for %s", session_key, exc_info=True)
                if require_success:
                    continue
            sendable.append(row)
        return sendable

    async def _claim_pending_obligations(self, *, _boot_generation=None) -> list:
        """Claim recoverable delivery-ledger rows and clear their ``resume_pending`` flags (pure DB
        work, no sends). Must run INLINE BEFORE ``_schedule_resume_pending_sessions`` and the
        abandonable boot-send task: these sessions already produced their answer, so the resume path
        must not re-run (re-pay for) the turn however long the sends take. Mid-send / rejected rows
        carry a visible recovered-reply marker (gateway/delivery_ledger.py). Returns the rows.

        A session with a recoverable obligation already produced its answer — the turn completed and only
        delivery is owed — so clearing ``resume_pending`` here prevents the resume path from re-running (and
        re-paying for) a turn whose output we hold, regardless of how long the sends ahead of redelivery
        take (#91969). Flood-refused rows adopted inside their wait come back flagged ``adopted``: their
        flags are cleared here too, and ``_redeliver_claimed_obligations`` leaves them to the timer.
        """
        self._delivery_boot_sweep_update(_boot_generation, claim_outcome="running", sweep_outcome="checking")
        phase = "gate"
        try:
            from gateway.delivery_ledger import ledger_enabled, sweep_recoverable
            if not await asyncio.to_thread(ledger_enabled):
                self._delivery_boot_sweep_update(_boot_generation, enabled=False,
                    sweep_outcome="disabled", claim_outcome="returned")
                return []
            self._delivery_boot_sweep_update(_boot_generation, enabled=True)
            phase = "target_scope"
            # Claim only rows whose exact transport owner is connected: platform-only filtering would spend
            # a disconnected bot's retry budget because another bot on that platform is online.
            _profile_adapters = getattr(self, "_profile_adapters", None) or {}
            _pval = lambda p: getattr(p, "value", str(p))  # noqa: E731
            _deliverable_targets = {(_pval(p), "default") for p in self.adapters}
            # Legacy rows (no adapter_profile) are unambiguous only without multiplexing; else fail closed.
            if not _profile_adapters:
                _deliverable_targets.update((_pval(p), None) for p in self.adapters)
            for _profile, _adapters in _profile_adapters.items():
                _deliverable_targets.update((_pval(p), _profile) for p in _adapters)
            # Observation commits to the EXACT existing target set passed below.
            # Generic/manual claims and scoped reconnect do not certify a full boot.
            target_scope = None
            if _boot_generation is not None:
                try:
                    target_scope = self._delivery_boot_target_scope(_deliverable_targets)
                except Exception:
                    pass  # Observation failure cannot change the delivery policy.
            self._delivery_boot_sweep_update(_boot_generation,
                target_scope_sha256=target_scope,
                target_count=len(_deliverable_targets), sweep_outcome="running",
                sweep_started_monotonic=time.monotonic())
            entered = getattr(self, "_delivery_boot_sweep_entered", None)
            def _sweep():
                if _boot_generation is not None and entered is not None and entered[0] == _boot_generation:
                    # Synchronous invocation boundary; this is not a commit receipt.
                    entered[1].set()
                return sweep_recoverable(None,
                    deliverable_platforms={platform for platform, _ in _deliverable_targets},
                    deliverable_targets=_deliverable_targets)
            phase = "sweep"
            claimed = await asyncio.to_thread(_sweep)
        except Exception:
            self._delivery_boot_sweep_update(_boot_generation, sweep_outcome="exception",
                claim_outcome="exception", failure_phase=phase,
                sweep_finished_monotonic=time.monotonic())
            # An unavailable ledger is not an empty ledger. Without its answered-turn
            # snapshot, Telegram auto-resume could regenerate and send a second answer.
            self._delivery_resume_recovery_failed = True
            logger.warning("delivery ledger sweep failed; withholding Telegram auto-resume", exc_info=True)
            return []
        except BaseException:
            # Cancellation may leave the executor call running. Never turn it into
            # a successful return; its later outcome is not observed here.
            self._delivery_boot_sweep_update(_boot_generation, sweep_outcome="interrupted",
                claim_outcome="interrupted", failure_phase=phase,
                sweep_finished_monotonic=time.monotonic())
            raise
        self._delivery_boot_sweep_update(_boot_generation, sweep_outcome="returned_success",
            returned_success=True, sweep_finished_monotonic=time.monotonic(),
            resume_clear="not_needed" if not claimed else "running")
        try:
            if claimed:
                # Clear resume_pending for EVERY claimed row before any send: the answer is in the ledger.
                # Claiming already spent one of the row's redelivery attempts — the answer is in the ledger, so the
                # resume path must never re-run these turns (#91969).
                await self._clear_resume_pending_for_claimed_obligations(claimed)
        except BaseException as error:
            self._delivery_boot_sweep_update(_boot_generation,
                resume_clear="exception" if isinstance(error, Exception) else "interrupted",
                claim_outcome="exception" if isinstance(error, Exception) else "interrupted")
            raise
        self._delivery_resume_recovery_failed = False
        self._delivery_boot_sweep_update(_boot_generation, claim_outcome="returned",
            resume_clear="best_effort_returned" if claimed else "not_needed")
        return claimed

    @staticmethod
    async def _release_runtime_claim_quiet(obligation_id, log_fmt: str, error: str = "send_path_degraded") -> bool:
        """Release an unsent runtime delivery-ledger claim; log-only on failure. ``error`` is what the row
        goes back to ``failed`` with: the claim's own pre-claim error when the caller knows it, so a
        flood-refused row keeps its ``flood_control:<seconds>`` and stays on the flood timer's list (the
        release re-stamps ``updated_at``, so it waits the platform's figure once more); else
        ``send_path_degraded``."""
        from gateway.delivery_ledger import release_runtime_claim
        try:
            released = await asyncio.to_thread(release_runtime_claim, obligation_id, error)
        except Exception:
            logger.warning(log_fmt, obligation_id, exc_info=True)
            return False
        if not released:
            logger.warning("Unsent obligation %s claim release unconfirmed: exact owner/state predicate refused", obligation_id)
        return bool(released)

    def _schedule_flood_redelivery(self, platform, *, profile: Optional[str] = None) -> None:
        """Wake one deadline-driven ledger worker per bot identity, never sleep in a send."""
        from gateway.delivery_ledger import flood_retry_delay, pending_retries
        target = platform if isinstance(platform, Platform) else Platform(str(platform))
        key = (target.value, profile or "default")
        pending = getattr(self, "_flood_redelivery_tasks", None)
        if pending is None:
            pending = self._flood_redelivery_tasks = {}
            self._flood_redelivery_wakes = {}
        wakes = self._flood_redelivery_wakes
        if key in pending:
            # Remember refusals arriving during a threaded SELECT or a send. An empty stale
            # snapshot cannot retire this worker until it has observed the wake.
            wakes[key].set()
            return None
        wake = wakes[key] = asyncio.Event()

        async def _redeliver_after_wait():
            try:
                while getattr(self, "_running", False):
                    wake.clear()
                    waiting = await asyncio.to_thread(pending_retries)
                    deadlines = [r["not_before"] for r in waiting
                                 if (r["platform"], r["profile"]) == key]
                    if not deadlines:
                        if wake.is_set():
                            continue
                        return
                    delay = flood_retry_delay(min(deadlines) - time.time())
                    try:
                        await asyncio.wait_for(wake.wait(), timeout=delay)
                        continue  # A shorter sibling may now be due first.
                    except asyncio.TimeoutError:
                        pass
                    if getattr(self, "_running", False):
                        await self._redeliver_failed_obligations_for_platform(target, profile=profile)
            finally:
                pending.pop(key, None)
                wakes.pop(key, None)

        task = asyncio.create_task(_redeliver_after_wait(), name="flood-redelivery:%s:%s" % key)
        pending[key] = task
        # The gateway's ordinary shutdown drain must cancel sleeping timers too.
        background = getattr(self, "_background_tasks", None)
        if background is not None:
            self._track_task_in(background, task)

    async def _arm_flood_timers_for_waiting_rows(self) -> None:
        """Recover adopted, newly refused/rejected and unsent released rows without blocking the loop."""
        from gateway.delivery_ledger import pending_retries
        for row in await asyncio.to_thread(pending_retries):
            self._schedule_flood_redelivery(row["platform"], profile=row["profile"])

    async def _redeliver_claimed_obligations(self, claimed: list) -> int:
        """Redeliver final responses for claimed rows (network half of the split): runs inside the
        bounded boot-send task, so a flood-limited send can be abandoned by the restore gate without
        reopening the turn-replay window. Returns the redelivered count."""
        # No early return on an empty claim: the boot sweep may have ADOPTED flood-refused rows that are
        # not due yet, and those still need their timer armed below.
        try:
            from gateway.delivery_ledger import (
                RECOVERED_MARKER, delivery_acknowledged, mark_delivered, mark_failed,
                telegram_text_no_effect, telegram_text_send_scope)
        except Exception:
            logger.debug("delivery ledger import failed", exc_info=True)
            await self._release_unsent_boot_claims(claimed)
            return 0
        redelivered = 0
        untouched = 0
        try:
            for index, row in enumerate(claimed):
                untouched = index
                if row.get("adopted"):
                    # Adopted at boot inside its flood wait: its resume flag is cleared with the others, and
                    # the timer armed below sends it once the platform's deadline has passed.
                    continue
                if self._startup_should_abort():
                    return redelivered
                adapter = await self._obligation_adapter(row)
                if self._startup_should_abort():
                    return redelivered
                if adapter is None:
                    untouched = index + 1
                    continue
                content = row["content"]
                if row.get("needs_marker"):
                    content = row.get("marker", RECOVERED_MARKER) + content
                metadata = {"thread_id": row["thread_id"]} if row.get("thread_id") else None
                # From this point the current send is uncertain even if cancellation interrupts it.
                untouched = index + 1
                try:
                    with telegram_text_send_scope(row["platform"] == "telegram"):
                        result = await adapter.send(chat_id=row["chat_id"], content=content, metadata=metadata)
                except Exception as send_err:
                    logger.warning("obligation %s: redelivery send raised: %s", row["obligation_id"], send_err)
                    result = None
                with _log_suppressed(logging.DEBUG, "delivery ledger update failed", exc_info=True):
                    if result is not None and delivery_acknowledged(row["platform"], result):
                        await asyncio.to_thread(mark_delivered, row["obligation_id"])
                        redelivered += 1
                        logger.info(
                            "Redelivered recovered final response to %s:%s (obligation %s, attempt %d)",
                            row["platform"], row["chat_id"], row["obligation_id"], row["attempts"],
                        )
                    else:
                        await asyncio.to_thread(
                            mark_failed, row["obligation_id"], str(getattr(result, "error", "") or "send failed"),
                            no_effect=telegram_text_no_effect(result)
                        )
        finally:
            await self._release_unsent_boot_claims(claimed[untouched:])
        if self._startup_should_abort():
            return redelivered
        # Whatever is still waiting on a flood penalty or a retry backoff (adopted at boot, skipped as not
        # yet due, refused again just now) gets a timer, so no rejected reply waits for the next restart.
        with _log_suppressed(logging.DEBUG, "arming flood redelivery timers failed", exc_info=True):
            await self._arm_flood_timers_for_waiting_rows()
        return redelivered

    async def _obligation_adapter(self, row: dict):
        """Resolve the adapter for a claimed ledger row, or None when it cannot be delivered now."""
        try:
            platform = Platform(row["platform"])
        except Exception:
            logger.debug("obligation %s: unknown platform %r", row["obligation_id"], row.get("platform"))
            return None
        if "profile" in row:
            adapter = self._authorization_adapter(platform, row.get("profile"))
        else:
            # Startup rows preserve the historical default-adapter route.
            adapter = self.adapters.get(platform)
        # A claim (runtime or boot) whose adapter vanished before dispatch was never sent: release it
        # without spending an attempt so the reconnect sweep, which only takes 'failed' rows, delivers it
        # instead of it waiting 'attempting' for the next restart.
        # Only a flood row keeps its error (the platform's wait must be honoured); any other row
        # becomes reconnect-only, or the redelivery timer would claim and release it until the
        # adapter is back.
        if adapter is None:
            from gateway.delivery_ledger import is_flood_error

            last_error = row.get("last_error")
            await self._release_runtime_claim_quiet(
                row["obligation_id"], "failed to release undispatched runtime obligation %s",
                error=last_error if is_flood_error(last_error) else "send_path_degraded",
            )
        return adapter

    async def _redeliver_pending_obligations(self) -> int:
        """Claim + redeliver in one call. Stable shape for tests/external callers; the startup path
        calls the halves separately so the DB half runs inline before the abandonable send task."""
        return await self._redeliver_claimed_obligations(await self._claim_pending_obligations())

    async def _redeliver_failed_obligations_for_platform(
        self, platform: Platform, *, profile: Optional[str] = None,
    ) -> int:
        """Replay one adapter identity's transient failures after reconnect: the startup sweep cannot
        claim live-owner rows, so ``send_path_degraded`` responses would otherwise stay failed until
        the next restart. Best-effort; reuses the startup redelivery contract."""
        try:
            from gateway.delivery_ledger import ledger_enabled, sweep_failed_for_runtime
            if not await asyncio.to_thread(ledger_enabled):
                return 0
            claimed = await asyncio.to_thread(sweep_failed_for_runtime, platform.value, profile=profile)
        except Exception:
            logger.debug(
                "runtime delivery ledger sweep failed after %s reconnect", platform.value, exc_info=True,
            )
            return 0
        if not claimed:
            return 0
        # Clear before any send so the reconnect path cannot both redeliver AND resume the same turn.
        sendable = await self._clear_resume_pending_for_claimed_obligations(claimed, require_success=True)
        sendable_ids = {row["obligation_id"] for row in sendable}
        for row in claimed:
            if row["obligation_id"] not in sendable_ids:
                await self._release_runtime_claim_quiet(
                    row["obligation_id"], "failed to release runtime delivery claim %s",
                    error=row.get("last_error") or "send_path_degraded",
                )
        return await self._redeliver_claimed_obligations(sendable)

    def _resume_pending_candidates(self, platform=None) -> Optional[list]:
        """Snapshot resume-pending entries (optionally scoped to ``platform``); None when
        enumeration failed or the restart-loop breaker tripped for this boot."""
        try:
            with self.session_store._lock:  # noqa: SLF001 — snapshot under lock
                self.session_store._ensure_loaded_locked()  # noqa: SLF001
                candidates = [
                    entry for entry in self.session_store._entries.values()  # noqa: SLF001
                    if entry.resume_pending
                    and not entry.suspended
                    and entry.origin is not None
                    and entry.resume_reason in self._AUTO_RESUME_REASONS
                    and (platform is None or entry.origin.platform == platform)
                ]
        except Exception as exc:
            logger.warning("Failed to enumerate resume-pending sessions: %s", exc)
            return None
        # Restart-loop breaker: only boots WITH restart-interrupted sessions count; when tripped, skip
        # auto-resume for THIS boot only (inbound still served; sessions stay resume_pending).
        if candidates:
            try:
                from gateway import restart_loop_guard as _rlg
                _max_restarts, _window, _max_gap = self._restart_loop_guard_config()
                if _rlg.check_and_record(_max_restarts, _window, max_gap_seconds=_max_gap):
                    return None
            except Exception as exc:  # noqa: BLE001 — breaker must fail OPEN
                logger.debug("Restart-loop guard check skipped: %s", exc)
        return candidates

    def _resume_owner_authorized(self, session_key: str, source) -> bool:
        """Validate the session owner against the CURRENT allowlist: a session created before the
        allowlist existed (or whose owner was since removed) must not silently receive a full agent
        response just because it carries a resume marker."""
        try:
            if self._is_user_authorized_for_source(source):
                return True
            logger.warning(
                "Skipping auto-resume for %s: session owner is no "
                "longer authorized under the current allowlist", session_key,
            )
        except Exception as exc:
            logger.warning("Skipping auto-resume for %s: authorization check failed: %s", session_key, exc)
        return False

    def _schedule_resume_pending_sessions(self, platform=None) -> int:
        """Auto-continue fresh restart-interrupted sessions: synthesize an empty-text turn (the
        ``_is_resume_pending`` injection path owns the wording). Sessions whose adapter is offline stay
        ``resume_pending`` for the reconnect watcher, which re-calls this scoped to that ``platform``;
        sessions with a running agent are skipped so none is resumed twice."""
        from gateway.run import (
            _AGENT_PENDING_SENTINEL, _auto_continue_freshness_window, _is_fresh_gateway_interruption,
        )
        from gateway.session_lifecycle import managed_file_recovery_state, protected_archive_turn
        window = _auto_continue_freshness_window()
        candidates = self._resume_pending_candidates(platform)
        if candidates is None:
            return 0
        scheduled = 0
        for entry in candidates:
            if protected_archive_turn(getattr(entry, "active_turn_token", None)):
                continue
            if managed_file_recovery_state(entry) is not None:
                # Includes a normal marker clear with an existing pending flag;
                # only a genuinely new host turn invalidates this generation.
                continue
            if (getattr(self, "_delivery_resume_recovery_failed", False)
                    and entry.origin.platform == Platform.TELEGRAM):
                continue  # retain the marker until a successful ledger recovery
            if self._delivery_resume_generation(entry) in getattr(self, "_delivery_resume_veto", ()):
                continue  # this exact answered generation is owned by the delivery ledger
            # Epoch math: the marker was stamped naive-local by the previous process, possibly
            # on the other side of a DST change; wall-clock subtraction is off by the shift.
            marker = entry.last_resume_marked_at or entry.updated_at
            if not _is_fresh_gateway_interruption(marker, window_secs=window):
                continue
            # Already being resumed (e.g. scheduled at startup, still in-flight) — no second turn.
            if self._is_session_running(entry.session_key):
                continue
            source = self._restored_source(entry)
            adapter = self._delivery_adapter_for(source)
            if adapter is None:
                logger.debug(
                    "Skipping auto-resume for %s: adapter not ready for %s", entry.session_key,
                    getattr(source.platform, "value", source.platform),
                )
                continue
            if not self._resume_owner_authorized(entry.session_key, source):
                continue
            # Claim the slot *before* spawning so an inbound message arriving before the task's first
            # await queues instead of building a duplicate AIAgent.
            _resume_state = self._session_state(entry.session_key)
            _resume_state.turn.agent = _AGENT_PENDING_SENTINEL
            _resume_state.turn.started_ts = time.time()
            self._persist_active_agents()
            # Empty-text internal event: the _is_resume_pending branch prepends the reason-aware note.
            event = MessageEvent(text="", message_type=MessageType.TEXT, source=source, internal=True)
            task = self._retain_background_task(
                asyncio.create_task(self._run_startup_resume_event(adapter, event, entry.session_key))
            )
            if getattr(self, "_startup_restore_in_progress", False):
                tasks = getattr(self, "_startup_restore_tasks", None)
                if tasks is None:
                    tasks = self._startup_restore_tasks = []
                tasks.append(task)
            scheduled += 1
        if scheduled:
            logger.info("Scheduled auto-resume for %d restart-interrupted session(s)", scheduled)
        return scheduled

    def _startup_should_abort(self) -> bool:
        return self._restart_requested or self._draining or self._shutdown_event.is_set()

    def _startup_take_adapter_custody(self, adapter, platform):
        """Own raw resources before a connect/cleanup can first suspend."""
        if not hasattr(self, "_startup_cleanup_tasks"):
            self._startup_cleanup_tasks = set()
        if not hasattr(self, "_startup_unconfirmed_adapters"):
            self._startup_unconfirmed_adapters = {}
        if not hasattr(self, "_startup_adapter_teardowns"):
            self._startup_adapter_teardowns = {}
        if not hasattr(self, "_startup_connect_tasks"):
            self._startup_connect_tasks = {}
        self._startup_unconfirmed_adapters[id(adapter)] = (platform, adapter)
        return self._startup_unconfirmed_adapters

    def _startup_cleanup_uncertain(self, platform) -> None:
        reason = "Startup adapter %s cleanup unconfirmed" % platform.value
        logger.error("%s; retaining ownership and refusing successful shutdown", reason)
        self._exit_with_failure = True
        self._exit_reason = reason
        self._shutdown_event.set()

    async def _startup_teardown_adapter(self, adapter, platform, *, cancel_background=True) -> bool:
        """One retained teardown per raw adapter; failure never authorizes a blind retry."""
        custody = self._startup_take_adapter_custody(adapter, platform)
        key = id(adapter)
        task = self._startup_adapter_teardowns.get(key)
        if task is None:
            async def _teardown():
                confirmed = False
                try:
                    # A detached connect may still allocate resources. Never race it with disconnect.
                    if any(not t.done() for t in self._startup_connect_tasks.get(key, ())):
                        return False
                    cancelled = not cancel_background
                    if cancel_background:
                        with _log_suppressed(logging.DEBUG, "✗ %s background-task cancel error: %s", platform.value):
                            cancelled = await self._await_adapter_cleanup_with_timeout(
                                adapter.cancel_background_tasks(), self._adapter_disconnect_timeout_secs(),
                            )
                    disconnected = await self._safe_adapter_disconnect(adapter, platform)
                    confirmed = cancelled and disconnected
                    return confirmed
                finally:
                    if confirmed:
                        custody.pop(key, None)
                        self._startup_connect_tasks.pop(key, None)
                    else:
                        self._startup_cleanup_uncertain(platform)
            task = self._track_task_in(self._startup_cleanup_tasks, asyncio.create_task(_teardown()))
            self._startup_adapter_teardowns[key] = task
            task.add_done_callback(self._late_failure_callback("startup adapter teardown failed"))
        result = await asyncio.shield(task)
        if result:
            custody.pop(key, None)
        return result


    def _startup_retry_entry(self, platform, adapter, platform_config, *, queued: bool = True) -> dict:
        """``_failed_platforms`` entry for a platform that failed at startup (first retry in 30s)."""
        return self._reconnect_queue_entry(platform, adapter, platform_config, attempts=1, delay=30, queued=queued)

    async def _abort_startup_if_shutdown_requested(
        self, adapter: Optional[BasePlatformAdapter] = None, platform: Optional[Platform] = None
    ) -> bool:
        """Clean up and exit startup when restart/shutdown begins mid-startup."""
        if not self._startup_should_abort():
            return False
        if adapter is not None and platform is not None:
            await self._startup_teardown_adapter(adapter, platform)
        stop_task = self._stop_task
        current_task = asyncio.current_task()
        if current_task in getattr(self, "_startup_cleanup_tasks", ()):
            # stop joins retained startup owners; they must never await stop themselves.
            return True
        if stop_task is not None and stop_task is not current_task:
            await asyncio.shield(stop_task)
        elif stop_task is None and not self._shutdown_event.is_set():
            # The stop coroutine owns _stop_task; caller cancellation must not cancel cleanup.
            await asyncio.shield(self.stop(
                restart=self._restart_requested, detached_restart=self._restart_detached,
                service_restart=self._restart_via_service,
            ))
        return True

    def _start_loop_liveness_guards(self, loop: asyncio.AbstractEventLoop) -> None:
        """Arm the selector floor and out-of-loop watchdog before adapters. Disabled entirely with
        ``gateway.loop_watchdog: false`` in config.yaml (config-only knob).

        See #69089.
        """
        from gateway.shutdown_watchdog import _arm_loop_floor_timer, start_loop_liveness_watchdog
        config = getattr(self, "config", None)
        if config is not None and not getattr(config, "loop_watchdog", True):
            return
        if getattr(self, "_loop_floor_timer_handle", None) is None:
            with _log_suppressed(logging.DEBUG, "Failed to arm gateway loop floor timer", exc_info=True):
                self._loop_floor_timer_handle = _arm_loop_floor_timer(loop)
        watchdog = getattr(self, "_loop_liveness_watchdog", None)
        if watchdog is None or not watchdog.is_alive():
            try:
                # getattr defaults cover config=None test paths; loaded values are already clamped.
                self._loop_liveness_watchdog = start_loop_liveness_watchdog(
                    loop,
                    probe_interval=float(getattr(
                        config, "loop_watchdog_probe_interval_s", DEFAULT_LOOP_WATCHDOG_INTERVAL_S
                    )),
                    probe_timeout=float(getattr(
                        config, "loop_watchdog_probe_timeout_s", DEFAULT_LOOP_WATCHDOG_TIMEOUT_S
                    )),
                    max_strikes=int(getattr(
                        config, "loop_watchdog_max_strikes", DEFAULT_LOOP_WATCHDOG_MAX_STRIKES
                    )),
                )
            except Exception:
                logger.debug("Failed to start gateway loop liveness watchdog", exc_info=True)

    def _stop_loop_liveness_guards(self) -> None:
        """Disarm lifetime liveness guards before shutdown can load the loop — including the
        heartbeat writer, which would otherwise make a draining gateway look healthy to probes."""
        for attr, method, what in (
            ("_loop_liveness_watchdog", "stop", "stop gateway loop liveness watchdog"),
            ("_loop_floor_timer_handle", "cancel", "cancel gateway loop floor timer"),
            ("_loop_heartbeat_task", "cancel", "cancel gateway loop heartbeat task"),
        ):
            guard = getattr(self, attr, None)
            setattr(self, attr, None)
            if guard is not None:
                with _log_suppressed(logging.DEBUG, "Failed to %s", what, exc_info=True):
                    getattr(guard, method)()

    async def _consume_clean_shutdown_marker(self, marker_path) -> int:
        """Discard orphan turn markers before consuming a clean-exit receipt. Raises (fail closed):
        continuing with the old receipt would let a later unclean exit masquerade as clean."""
        discarded = await self.async_session_store.discard_active_turn_markers()
        marker_path.unlink()
        return discarded

    async def _recover_unclean_sessions(self) -> tuple[int, int]:
        """Recover only the turns the dead process left marked: one whose reply is already in the
        transcript is owed delivery, not a new answer; any other resumes once. An unmarked session
        finished its turn (the marker is held until the reply is ledgered), so nothing re-runs it —
        the old 120 s recency sweep re-answered every recently active chat. Returns (resumed,
        ledgered)."""
        from gateway.run import _float_env
        resumed = ledgered = 0
        max_age = max(60 * 60, int(max(1.0, _float_env("HERMES_AGENT_TIMEOUT", 1800)) * 2))
        with _log_suppressed(logging.WARNING, "Crash-left reply recovery on startup failed: %s"):
            ledgered = await self._ledger_crash_left_replies(max_age)
        with _log_suppressed(logging.WARNING, "Exact active-turn recovery on startup failed: %s"):
            resumed = await self.async_session_store.recover_interrupted_turns(max_age_seconds=max_age)
        return resumed, ledgered

    async def _ledger_crash_left_replies(self, max_age_seconds: int) -> int:
        """Settle every marked turn whose final reply was persisted and clear its marker, so
        auto-resume does not regenerate it: a reply live delivery would have suppressed is owed
        nothing, any other goes to the delivery ledger for the boot sweep. Without the ledger a
        presentable reply stays marked and resumes."""
        from gateway.delivery_ledger import compute_obligation_id, ledger_enabled, record_crash_left_reply
        from gateway.session_lifecycle import managed_file_recovery_state, protected_archive_turn, protected_odt_turn
        ledger_on = await asyncio.to_thread(ledger_enabled)
        cutoff = time.time() - max_age_seconds  # older markers are cleared, never acted on
        with self.session_store._lock:  # noqa: SLF001 — snapshot under lock
            self.session_store._ensure_loaded_locked()  # noqa: SLF001
            marked = [
                (e.session_key, e.session_id, e.active_turn_token, e.active_turn_started_at, e.origin,
                 e.transport_profile, managed_file_recovery_state(e))
                for e in self.session_store._entries.values()  # noqa: SLF001
                if e.active_turn_token and e.active_turn_started_at and e.origin and not e.suspended
            ]
        ledgered = 0
        for key, session_id, token, started_at, origin, profile, file_phase in marked:
            if protected_odt_turn(token) or protected_archive_turn(token):
                continue
            if file_phase is not None:
                # Host output phase is neither a text obligation nor an ACK.
                # Retain the exact marker/history for separately admitted recovery.
                logger.warning("Managed-file output recovery held: %s", file_phase)
                continue
            started = started_at.timestamp()  # aware UTC marker; a pre-upgrade naive one reads as local
            if started < cutoff:
                continue
            text = self._crash_left_reply(await self.async_session_store.load_transcript(session_id),
                                          started, origin)
            if text is None or (text and not ledger_on):
                continue  # no final reply to deliver: the turn resumes
            if text:
                await asyncio.to_thread(
                    record_crash_left_reply,
                    obligation_id=compute_obligation_id(key, f"crash:{token}", text), session_key=key,
                    platform=str(getattr(origin.platform, "value", origin.platform)), chat_id=origin.chat_id,
                    thread_id=origin.thread_id, content=text, since=started, adapter_profile=profile)
            if await self.async_session_store.clear_turn_active(key, token) and text:
                ledgered += 1
        return ledgered

    def _crash_left_reply(self, history: list, started: float, origin) -> Optional[str]:
        """What a crash-left turn owes, judged as live delivery would have: ``None`` when it never
        persisted a final reply after *started*; ``""`` when nothing would have been presented (a
        silence marker on a machinery turn or on a turn the adapter reported as not addressed to the
        bot, a muted diagnostic wake); else the text to send, with any other bare silence marker
        replaced by the same notice the live path sends."""
        from gateway.platforms.base import _strip_media_directives
        from gateway.response_filters import (
            is_intentional_silence_response, is_machinery_display_kind, silence_allowed,
        )
        from gateway.run import _sanitize_gateway_final_response
        from gateway.run_turn import _unexpected_silence_reply
        from gateway.warning_notifications import diagnostic_turn_muted
        from hermes_cli.timefmt import coerce_epoch
        visible = [m for m in history if m.get("role") not in ("session_meta", "system")]
        last = visible[-1] if visible else {}
        if (last.get("role") != "assistant" or last.get("tool_calls") or not isinstance(last.get("content"), str)
                or (coerce_epoch(last.get("timestamp")) or 0) < started):
            return None
        prompt = next((m for m in reversed(visible) if m.get("role") == "user"), {})
        if is_machinery_display_kind(prompt.get("display_kind")):
            try:  # the owning profile's display policy, as the adapter reads it at delivery
                scope = self._media_delivery_scope_for_source(origin)
            except Exception:
                logger.debug("Crash-left reply: no routed scope for %s", origin.chat_id, exc_info=True)
                scope = nullcontext()
            with scope:
                if diagnostic_turn_muted(prompt.get("display_metadata"), origin.platform):
                    return ""
        if is_intentional_silence_response(last["content"]):
            silent_ok = silence_allowed(
                prompt.get("display_kind"), (prompt.get("display_metadata") or {}).get("reply_expected"))
            return "" if silent_ok else _unexpected_silence_reply()
        return _strip_media_directives(_sanitize_gateway_final_response(origin.platform, last["content"])).strip() or None

    def _start_hosted_room_worker_sync(self):
        """Start the local Group Chat worker without importing the dashboard."""
        from hermes_cli.friday_user_scope import policy
        from hermes_constants import get_hermes_home
        route = "native" if policy(get_hermes_home()) is not None else "legacy"
        bound_route = getattr(self, "_hosted_room_worker_route", None)
        if bound_route is not None and bound_route != route:
            raise RuntimeError("Group Chat worker route changed while it was owned")
        self._hosted_room_worker_route = route
        if route == "native":
            from gateway.hosted_room_native import get_native_room_service
            service = get_native_room_service(self)
        else:
            # Unmanaged local and peer rooms keep their existing session
            # backend and topology. This branch supplies no product grant.
            import tui_gateway.server  # noqa: F401
            from tui_gateway import methods_groups
            service = methods_groups.get_hosted_room_service()
            if service is None:
                service = methods_groups.start_hosted_room_service()
            if service is None:
                raise RuntimeError("Group Chat worker has no bound session backend")
        status = service.runtime.status()
        if not status.get("running") or status.get("stopping"):
            raise RuntimeError("Group Chat worker did not start")
        return service

    async def _ensure_hosted_room_worker(self):
        if self._startup_should_abort():
            return None
        owner = getattr(self, "_hosted_room_start_owner", None)
        if owner is None or owner.done():
            owner = self._hosted_room_start_owner = asyncio.create_task(
                asyncio.to_thread(self._start_hosted_room_worker_sync)
            )
        return await asyncio.shield(owner)

    async def _hosted_room_worker_watcher(self, interval: float = 1.0) -> None:
        """Keep the room worker alive for the messaging gateway lifetime."""
        while self._running:
            await self._ensure_hosted_room_worker()
            await asyncio.sleep(interval)

    async def _stop_hosted_room_worker(self, timeout: float = 5.0) -> bool:
        """Pause room execution durably without interrupting accepted turns."""
        route = getattr(self, "_hosted_room_worker_route", None)
        if route == "native":
            from gateway.hosted_room_native import stop_native_room_service
            return await asyncio.to_thread(stop_native_room_service, self, timeout=timeout)
        if route == "legacy":
            from tui_gateway import methods_groups
            return await asyncio.to_thread(methods_groups.stop_hosted_room_service, timeout=timeout)
        return getattr(self, "_hosted_room_start_owner", None) is None

    def _start_loop_heartbeat_task(self) -> None:
        """Start the loop-liveness heartbeat task (idempotent, best-effort). An asyncio task so a
        frozen loop stops refreshing ``state/gateway.heartbeat``; cancelled with the others in stop().

        See #66892.
        """
        with _log_suppressed(logging.DEBUG, "Failed to start gateway loop heartbeat", exc_info=True):
            _existing_hb = getattr(self, "_loop_heartbeat_task", None)
            if _existing_hb is not None and not _existing_hb.done():
                return
            task = self._loop_heartbeat_task = asyncio.create_task(
                loop_heartbeat_forever(
                    interval_s=DEFAULT_HEARTBEAT_INTERVAL_S,
                    start_time=getattr(self, "_gateway_started_at", 0.0),
                )
            )
            # PERMANENT watcher tag so the scale-to-zero idle check doesn't count it as busy forever.
            task._hermes_supervised_watcher = True  # type: ignore[attr-defined]
            _bg = getattr(self, "_background_tasks", None)
            if _bg is not None:
                self._track_task_in(_bg, task)

    def _open_faulthandler_log(self):
        """Open (append) ``<log_dir>/gateway_faulthandler.log``, creating the directory."""
        from gateway.run import get_hermes_home
        log_dir = getattr(self.config, "log_dir", None) or os.path.join(str(get_hermes_home()), "logs")
        os.makedirs(log_dir, exist_ok=True)
        return open(os.path.join(log_dir, "gateway_faulthandler.log"), "a", encoding="utf-8")  # windows-footgun: ok (append log writer, not a read)

    def _start_install_faulthandler(self) -> None:
        """Enable faulthandler (stderr or a log file) plus the SIGUSR2 stack-dump hook."""
        # sys.stderr may be None (Windows VBS / pythonw / detached service): fall back to a log file.
        try:
            # Enable faulthandler for stack dumps on freezes/crashes (#70344). Falls back to a log file when
            # sys.stderr is None (Windows VBS / pythonw / detached service) — otherwise the gateway would
            # die here and take every adapter offline. See #71671.
            faulthandler.enable()
        except (RuntimeError, ValueError, OSError):
            with _log_suppressed(logging.DEBUG, "faulthandler.enable() unavailable", exc_info=True):
                faulthandler.enable(file=self._open_faulthandler_log(), all_threads=True)
        # SIGUSR2 stack dump to file for service managers that drop stderr; POSIX-only.
        # chain=False: SIGUSR2's default disposition is "terminate", so chaining to it
        # dumps the stacks and then kills the gateway the operator was trying to inspect.
        _sigusr2 = getattr(signal, "SIGUSR2", None)
        if _sigusr2 is not None and hasattr(faulthandler, "register"):
            with _log_suppressed(logging.DEBUG, "Could not set up faulthandler file logging", exc_info=True):
                faulthandler.register(
                    _sigusr2, file=self._open_faulthandler_log(), all_threads=True, chain=False,
                )

    async def _start_log_startup_environment(self) -> None:
        """Bind the gateway loop, disarm the startup watchdog, and log the startup environment."""
        if self._startup_should_abort():
            return
        try:
            self._gateway_loop = asyncio.get_running_loop()
        except RuntimeError:
            self._gateway_loop = None
        if self._gateway_loop is not None:
            self._start_loop_liveness_guards(self._gateway_loop)
            # Loop live: the loop-liveness watchdog takes over from the startup watchdog. Disarm even
            # when loop guards are config-disabled; only inside this branch (no live loop = stay armed).
            with _log_suppressed(logging.DEBUG, "Startup watchdog disarm failed", exc_info=True):
                from hermes_startup_watchdog import disarm_startup_watchdog
                disarm_startup_watchdog()
        logger.info("Session storage: %s", self.config.sessions_dir)
        self._start_log_systemd_timing_alignment()
        self._start_log_retired_session_reset()
        self._log_agent_budget()
        # Warn prominently when redaction is opted out; the redactor snapshots its state at import time,
        # so this line is the source of truth for the process lifetime.
        with suppress(Exception):
            # Redaction status: ON by default (#17691).
            _redact_raw = os.getenv("HERMES_REDACT_SECRETS", "true")
            if _redact_raw.lower() in {"1", "true", "yes", "on"}:
                logger.info(
                    "Secret redaction: ENABLED (tool output, logs, and chat "
                    "responses are scrubbed before delivery)"
                )
            else:
                logger.warning(
                    "Secret redaction: DISABLED (HERMES_REDACT_SECRETS=%s). API keys and tokens may appear "
                    "verbatim in chat output, session JSONs, and logs. Set security.redact_secrets: true "
                    "in config.yaml to re-enable.", _redact_raw,
                )
        with suppress(Exception):
            from hermes_cli.profiles import get_active_profile_name
            _profile = get_active_profile_name()  # launch profile, pre-identity (boot log)
            if _profile and _profile != "default":
                logger.info("Active profile: %s", _profile)
        if self._startup_should_abort():
            return
        try:
            from gateway.status import publish_runtime_status, flush_runtime_status_async
            # Enqueue before yielding, so a later stop snapshot always follows this one.
            # reload_existing preserves the initial disk merge under the existing status lock.
            publish_runtime_status(
                gateway_state="starting",
                exit_reason=None,
                clear_profile_platforms=True,
                reload_existing=True,
            )
            if not await asyncio.wait_for(flush_runtime_status_async(timeout=2.0), timeout=2.0):
                logger.warning("Timed out persisting initial gateway runtime status")
        except asyncio.TimeoutError:
            logger.warning("Timed out persisting initial gateway runtime status")
        except Exception:
            logger.debug("Initial gateway runtime-status write failed", exc_info=True)
        if self._startup_should_abort():
            return
        with _log_suppressed(logging.DEBUG, "gateway health OTLP export startup failed", exc_info=True):
            from hermes_cli.config import load_config
            from agent.monitoring.gateway_health_export import start_gateway_health_export
            self._gateway_health_export_runtime = start_gateway_health_export(load_config())
            if getattr(self._gateway_health_export_runtime, "enabled", False):
                logger.info("Gateway health OTLP export: enabled")
        # Supply-chain advisories: log only (never block startup or surface to users; only the operator can act).
        with _log_suppressed(logging.DEBUG, "security advisory check failed at gateway startup", exc_info=True):
            from hermes_cli.security_advisories import detect_compromised, gateway_log_message
            _adv_msg = gateway_log_message(detect_compromised())
            if _adv_msg:
                logger.warning("%s", _adv_msg)
                logger.warning("Run `hermes doctor` on the gateway host for full remediation steps.")

    def _start_log_retired_session_reset(self) -> None:
        """Warn per served profile whose config still declares an idle/daily ``session_reset``,
        unless the plugin that honours it is enabled. Never raises."""
        with _log_suppressed(logging.DEBUG, "retired session_reset check failed", exc_info=True):
            from gateway.config_loader import read_yaml_layers
            from hermes_cli.profiles import profiles_to_serve
            from hermes_cli.session_reset_retirement import format_notice, reset_plugin_enabled, retired_reset_policy
            hits = [(name, found) for name, home in profiles_to_serve(bool(self.config.multiplex_profiles))
                    if (found := retired_reset_policy(read_yaml_layers(home)))]
            if hits and not reset_plugin_enabled():
                for name, (path, mode) in hits:
                    logger.warning("Profile %s: %s", name, format_notice(path, mode))

    def _start_log_systemd_timing_alignment(self) -> None:
        """Warn when systemd's TimeoutStopSec does not cover the drain window (a unit file from before
        an upgrade may encode the old default, so SIGKILL hits mid-drain). Never raises."""
        with _log_suppressed(logging.DEBUG, "check_systemd_timing_alignment failed: %s"):
            from gateway.shutdown_forensics import check_systemd_timing_alignment
            _alignment = check_systemd_timing_alignment(
                self._restart_drain_timeout,
                getattr(self, "_cron_drain_timeout", DEFAULT_GATEWAY_CRON_DRAIN_TIMEOUT),
            )
            if _alignment is not None and _alignment.get("mismatch"):
                logger.warning(
                    "Stale systemd unit detected: %s has TimeoutStopSec=%.0fs but drain_timeout=%.0fs "
                    "cron_drain_timeout=%.0fs (expected >=%.0fs). systemd may SIGKILL the gateway "
                    "mid-drain. Run `hermes gateway install --force` to regenerate the unit, or shorten "
                    "agent.restart_drain_timeout / agent.cron_drain_timeout.",
                    _alignment.get("unit", "(unknown)"), _alignment["timeout_stop_sec"],
                    _alignment["drain_timeout"],
                    _alignment.get("cron_drain_timeout", DEFAULT_GATEWAY_CRON_DRAIN_TIMEOUT),
                    _alignment["expected_min"],
                )

    # Builtin platforms whose ``<P>_ALLOWED_USERS`` / ``<P>_ALLOW_ALL_USERS`` env vars count as an
    # allowlist / open-access opt-in; plugin platforms are appended at check time.
    _ALLOWLIST_ENV_PLATFORMS = (
        "TELEGRAM", "DISCORD", "WHATSAPP", "WHATSAPP_CLOUD", "SLACK", "SIGNAL", "EMAIL", "SMS",
        "MATTERMOST", "MATRIX", "DINGTALK", "FEISHU", "WECOM", "WECOM_CALLBACK", "WEIXIN",
        "BLUEBUBBLES", "QQ", "YUANBAO",
    )
    _BUILTIN_ALLOWED_USERS_VARS = tuple(f"{p}_ALLOWED_USERS" for p in _ALLOWLIST_ENV_PLATFORMS) + (
        "SIGNAL_GROUP_ALLOWED_USERS", "TELEGRAM_GROUP_ALLOWED_USERS",
        "TELEGRAM_GROUP_ALLOWED_CHATS", "GATEWAY_ALLOWED_USERS",
    )
    _BUILTIN_ALLOW_ALL_VARS = tuple(f"{p}_ALLOW_ALL_USERS" for p in _ALLOWLIST_ENV_PLATFORMS)

    def _start_check_access_policy(self) -> bool:
        """Warn about missing allowlists; return True when startup must be refused."""
        from gateway.run import (
            _OWN_POLICY_OPEN_ENV, _own_policy_open_startup_violation, _write_runtime_status_quiet
        )
        # Plugin platforms declare their own allowed_users_env / allow_all_env.
        allowed_vars = list(self._BUILTIN_ALLOWED_USERS_VARS)
        allow_all_vars = ["GATEWAY_ALLOW_ALL_USERS", *self._BUILTIN_ALLOW_ALL_VARS]
        with suppress(Exception):
            from gateway.platform_registry import platform_registry
            entries = platform_registry.plugin_entries()
            allowed_vars += [e.allowed_users_env for e in entries if e.allowed_users_env]
            allow_all_vars += [e.allow_all_env for e in entries if e.allow_all_env]
        # An API-server/webhook/local-only gateway has no messaging sender to gate, so the
        # reminder would be unactionable monitoring noise (#115439).
        non_messaging = {Platform.LOCAL, Platform.API_SERVER, Platform.WEBHOOK}
        has_messaging = any(
            cfg.enabled and platform not in non_messaging for platform, cfg in self.config.platforms.items()
        )
        if has_messaging and not any(os.getenv(v) for v in allowed_vars) and not any(
            os.getenv(v, "").lower() in {"true", "1", "yes"} for v in allow_all_vars
        ):
            logger.warning(
                "No env user allowlists configured. Messaging platforms default to pairing/allowlist "
                "policies and will deny unknown senders unless you configure platform allowlists (e.g., "
                "TELEGRAM_ALLOWED_USERS=your_id) or explicitly opt in with GATEWAY_ALLOW_ALL_USERS=true "
                "plus dm_policy/group_policy: open on the platform."
            )
        reason = _own_policy_open_startup_violation(self.config)
        if reason:
            platform_value = reason.split(":", 1)[0]
            allow_all_env = next(
                (env[2] for p, env in _OWN_POLICY_OPEN_ENV.items() if p.value == platform_value), None
            )
            logger.error(
                "Refusing to start: %s has dm_policy/group_policy set to 'open' "
                "but neither GATEWAY_ALLOW_ALL_USERS nor %s is enabled.", platform_value,
                allow_all_env or "a platform allow-all flag",
            )
            _write_runtime_status_quiet(gateway_state="startup_failed", exit_reason=reason)
            self._request_clean_exit(reason)
            return True
        return False

    @staticmethod
    def _start_register_plugins_relay_hooks() -> None:
        """Plugin discovery, relay registration and shell-hook/webhook registration. Never raises."""
        # Discover plugins before shell hooks (plugin block decisions win ties). Explicit: the gateway
        # lazily imports run_agent, so model_tools' discover_plugins() side-effect may not have run.
        with _log_suppressed(logging.WARNING, "plugin discovery failed at gateway startup", exc_info=True):
            from hermes_cli.plugins import discover_plugins
            discover_plugins()
        # Relay entrypoints share the effective profile opt-out, including when a
        # deployment injects a URL. No URL or explicitly disabled -> no side effects.
        try:
            from gateway.relay import (
                register_relay_adapter, relay_url, self_provision_relay, send_relay_policy
            )
            # Relay self-provision sets GATEWAY_RELAY_* in os.environ BEFORE registration reads them.
            self_provision_relay()
            if register_relay_adapter():
                logger.info("relay adapter registered (connector at %s)", relay_url())
                # Declare the relevance policy to the connector so the SAME behavior governs relay delivery.
                send_relay_policy()
        except Exception:
            logger.warning("relay adapter registration failed at gateway startup", exc_info=True)
        GatewayStartupMixin._register_launch_profile_config_hooks()

    @staticmethod
    def _register_launch_profile_config_hooks() -> None:
        """The launch profile's ``hooks:`` block, registered under ITS runtime scope when multiplexing.

        Startup runs before any turn scope exists and ``get_secret`` fails closed outside a scope
        while multiplexing is on, so the launch profile needs the scope secondaries already get
        (``_start_secondary_profile_adapters``) or its ``secret_env`` targets cannot resolve.
        """
        from agent.secret_scope import is_multiplex_active
        if not is_multiplex_active():
            GatewayStartupMixin._register_config_hooks(
                "shell-hook/webhook registration failed at gateway startup", level=logging.WARNING)
            return
        from gateway.run import _profile_runtime_scope
        from hermes_constants import get_process_hermes_home
        with _profile_runtime_scope(get_process_hermes_home()):
            GatewayStartupMixin._register_config_hooks(
                "shell-hook/webhook registration failed at gateway startup", level=logging.WARNING)

    @staticmethod
    def _register_config_hooks(fail_fmt: str, *fail_args, level: int = logging.DEBUG) -> None:
        """Register declarative shell hooks + outbound webhooks from the CURRENT scope's config.

        Gateway has no TTY, so consent must come from --accept-hooks, HERMES_ACCEPT_HOOKS, or
        hooks_auto_accept: true; ``accept_hooks=False`` lets register_from_config resolve env + config.
        Never raises (logged at ``level``).
        """
        try:
            from hermes_cli.config import load_config
            from agent.shell_hooks import register_from_config
            from agent.outbound_webhooks import register_from_config as register_outbound_webhooks
            _hooks_cfg = load_config()
            register_from_config(_hooks_cfg, accept_hooks=False)
            register_outbound_webhooks(_hooks_cfg)
        except Exception:
            logger.log(level, fail_fmt, *fail_args, exc_info=True)

    def _recover_secondary_process_checkpoints(self, process_registry) -> int:
        """Replay every SERVED secondary profile's ``processes.json`` under its own scope.
        The launch profile's file was already read by ``recover_from_checkpoint`` above."""
        if not getattr(self.config, "multiplex_profiles", False):
            return 0
        from gateway.run import _multiplex_profile_homes, _profile_runtime_scope
        from hermes_constants import get_hermes_home
        launch_home = get_hermes_home().resolve()
        recovered = 0
        for profile_name, profile_home in _multiplex_profile_homes(self.config):
            if Path(profile_home).resolve() == launch_home:
                continue
            try:
                with _profile_runtime_scope(Path(profile_home), {}):
                    recovered += process_registry.recover_from_checkpoint()
            except Exception:
                logger.warning("Process checkpoint recovery for profile %r failed", profile_name, exc_info=True)
        return recovered

    async def _start_recover_previous_run(self) -> None:
        """Plugins, relay, hooks, then crash/clean-exit recovery of processes and sessions."""
        from gateway.run import _hermes_home
        self._start_register_plugins_relay_hooks()
        # Plugins that load later (force re-discovery, install/enable nudge) re-wire live adapters (#87770).
        with _log_suppressed(logging.WARNING, "plugin re-wire subscription failed", exc_info=True):
            from hermes_cli.plugins import get_plugin_manager
            self._subscribe_plugin_rewire(get_plugin_manager())
        self.hooks.discover_and_load()
        # Recover background processes from checkpoint (crash recovery). ``_checkpoint_path`` is
        # scope-relative, so a served secondary's turn wrote ITS home's processes.json; recover each
        # served profile's file under its scope or those processes are never re-adopted.
        with _log_suppressed(logging.WARNING, "Process checkpoint recovery: %s"):
            from tools.process_registry import process_registry
            recovered = process_registry.recover_from_checkpoint()
            recovered += self._recover_secondary_process_checkpoints(process_registry)
            if recovered:
                logger.info("Recovered %s background process(es) from previous run", recovered)
        # A previous-life marker can skip turn recovery only with a confirmed
        # terminal outcome captured before this process claimed the ledger.
        _clean_marker = _hermes_home / ".clean_shutdown"
        if getattr(self, "_previous_gateway_exit", None) == "clean" and _clean_marker.exists():
            logger.info("Previous gateway exited cleanly — skipping session suspension")
            try:
                discarded = await self._consume_clean_shutdown_marker(_clean_marker)
            except Exception as exc:
                logger.error(
                    "Clean-start marker cleanup failed; refusing startup so the "
                    "clean-exit receipt cannot mask a later unclean exit: %s", exc,
                )
                raise RuntimeError("clean-start recovery cleanup failed") from exc
            if discarded:
                logger.info("Discarded %d orphan active-turn marker(s) after clean shutdown", discarded)
        else:
            _clean_marker.unlink(missing_ok=True)
            resumed, ledgered = await self._recover_unclean_sessions()
            if resumed + ledgered:
                logger.info(
                    "Recovered %d interrupted turn(s) from previous run (%d to resume, %d reply(ies) "
                    "owed delivery)", resumed + ledgered, resumed, ledgered,
                )
        if self._startup_should_abort():
            return
        # Stuck-loop detection: a session active across 3+ consecutive restarts is auto-suspended.
        with _log_suppressed(logging.DEBUG, "Stuck-loop detection failed: %s"):
            # Auto-suspend it so the user gets a clean slate on the next message. See #7536.
            stuck = self._suspend_stuck_loop_sessions()
            if stuck:
                logger.warning("Auto-suspended %d stuck-loop session(s)", stuck)

    async def _start_prefilter_platforms(self) -> Tuple[bool, int, list, list]:
        """Create + wire an adapter per enabled platform (no connects). Returns
        (aborted, enabled_platform_count, multiplex_skipped_platforms, pending_connects)."""
        from gateway.run import _platform_has_bot_credential
        from gateway.run_adapters import _adapter_unavailable_message
        enabled_platform_count = 0
        _multiplex_on = self._multiplex_on()
        _multiplex_skipped_platforms: list[Platform] = []
        _pending_connects = []  # (platform, platform_config, adapter); connected concurrently later
        for platform, platform_config in self.config.platforms.items():
            if await self._abort_startup_if_shutdown_requested():
                return True, enabled_platform_count, _multiplex_skipped_platforms, _pending_connects
            if not platform_config.enabled:
                continue
            # Multiplex: a platform enabled in the shared config.yaml may hold its token only in a
            # secondary profile's .env; an empty primary would queue a reconnect loop that never heals.
            # Starting that primary adapter with an empty token fails immediately and queues an infinite
            # reconnect loop that can never heal (#64674). Secondary profiles still start their own adapters
            # under _profile_runtime_scope with the real token -- skip the empty primary instead of failing
            # loudly.
            if _multiplex_on and not _platform_has_bot_credential(platform, platform_config):
                logger.info(
                    "Skipping %s on default profile: no bot credential in this "
                    "profile's secrets. Secondary multiplexed profiles that "
                    "provide the token will still connect.", platform.value,
                )
                _multiplex_skipped_platforms.append(platform)
                continue
            enabled_platform_count += 1
            adapter = self._create_adapter(platform, platform_config)
            if not adapter:
                # Distinguish between missing builtin deps and missing plugin
                if platform.value in {m.value for m in Platform.__members__.values()}:
                    logger.warning("No adapter available for %s", platform.value)
                else:
                    logger.warning(
                        "No adapter for '%s' -- is the plugin installed? "
                        "(platform is enabled in config.yaml but no plugin registered it)", platform.value,
                    )
                # Only a platform that can heal on its own is queued for the reconnect watcher; either way
                # flag it so the unserved enabled platform is visible.
                heals = self._adapter_may_heal(platform, platform_config)
                self._update_platform_runtime_status(
                    platform.value, platform_state="retrying" if heals else "fatal",
                    error_code="adapter_unavailable",
                    error_message=_adapter_unavailable_message(platform, retrying=heals),
                    needs_attention=True,
                )
                if heals:
                    self._failed_platforms[platform] = self._startup_retry_entry(platform, None, platform_config)
                continue
            # Under multiplexing the default profile needs the same whole-handler runtime scope as a
            # secondary (authorization and prompt rendering run before the agent-turn scope).
            self._startup_take_adapter_custody(adapter, platform)
            self._wire_adapter_handlers(adapter)
            _pending_connects.append((platform, platform_config, adapter))
        return False, enabled_platform_count, _multiplex_skipped_platforms, _pending_connects

    async def _start_connect_pending(self, _pending_connects: list) -> Optional[list]:
        """Retain the complete raw batch through connect, caller cancellation and teardown."""
        if not _pending_connects:
            return []
        for p, _cfg, adapter in _pending_connects:
            self._startup_take_adapter_custody(adapter, p)
        caller_cancelled = False

        async def _connect_one_startup(p, p_cfg, adp):
            if self._startup_should_abort():
                return (p, adp, p_cfg, "aborted", None)
            logger.info("Connecting to %s...", p.value)
            self._update_platform_runtime_status(
                p.value, platform_state="connecting", error_code=None, error_message=None,
            )
            try:
                ok = await self._connect_initial_adapter_with_timeout(adp, p)
            except Exception as exc:
                return (p, adp, p_cfg, "exception", exc)
            return (p, adp, p_cfg, "ok" if ok else "failed", None)

        async def _connect_and_collect():
            task_map = {}
            try:
                for p, cfg, adapter in _pending_connects:
                    task = self._track_task_in(self._startup_cleanup_tasks,
                        asyncio.create_task(_connect_one_startup(p, cfg, adapter)))
                    self._startup_connect_tasks.setdefault(id(adapter), set()).add(task)
                    task_map[task] = (p, cfg, adapter)
                pending = set(task_map)
                while pending:
                    done, pending = await asyncio.wait(pending, timeout=0.05)
                    if caller_cancelled or self._startup_should_abort():
                        return None
                return [t.exception() or t.result() for t in task_map]
            finally:
                if caller_cancelled or self._startup_should_abort():
                    pending = {t for t in task_map if not t.done()}
                    for task in pending:
                        task.cancel()
                    if pending:
                        timeout = self._adapter_disconnect_timeout_secs()
                        # Preserve configured nonpositive opt-out; stop's remaining drain still bounds its join.
                        await asyncio.wait(pending, timeout=timeout if timeout > 0 else None)
                    for p, _cfg, adapter in _pending_connects:
                        await self._startup_teardown_adapter(adapter, p)
        try:
            return await self._run_owned_startup_cleanup(
                _connect_and_collect(), "startup raw connect owner failed",
            )
        except asyncio.CancelledError:
            caller_cancelled = True
            self._shutdown_event.set()
            raise


    def _startup_queue_transient_failure(
        self, platform, adapter, platform_config, message: str, startup_retryable_errors: list
    ) -> None:
        """Mark a platform ``retrying`` with ``message`` and queue it in ``_failed_platforms``."""
        self._update_platform_runtime_status(
            platform.value, platform_state="retrying", error_code=None, error_message=message,
        )
        startup_retryable_errors.append(f"{platform.value}: {message}")
        self._failed_platforms[platform] = self._startup_retry_entry(platform, adapter, platform_config)

    async def _start_aggregate_connect_results(
        self, _raw: list, startup_retryable_errors: list, startup_nonretryable_errors: list
    ) -> int:
        """Apply connect outcomes to shared state single-threaded (exactly as the original serial
        loop did); returns the connected adapter count."""
        caller_cancelled = False
        custody = getattr(self, "_startup_unconfirmed_adapters", None)
        if custody is None:
            custody = self._startup_unconfirmed_adapters = {}

        for item in _raw:
            if not isinstance(item, Exception) and item[3] != "aborted":
                self._startup_take_adapter_custody(item[1], item[0])

        async def _disconnect(adapter, platform):
            await self._startup_teardown_adapter(adapter, platform, cancel_background=False)

        async def _aggregate():
            next_raw = 0
            try:
                connected_count = 0
                for index, _item in enumerate(_raw):
                    if caller_cancelled or self._startup_should_abort():
                        return connected_count
                    next_raw = index + 1
                    if isinstance(_item, Exception):
                        # Unexpected escape from _connect_one_startup (shouldn't happen); log and skip.
                        logger.error("Unexpected startup connect error: %s", _item)
                        continue
                    platform, adapter, platform_config, outcome, exc = _item
                    if outcome == "aborted":
                        continue
                    if outcome == "exception":
                        logger.error("\u2717 %s error: %s", platform.value, exc)
                        # An adapter that raised mid-connect may still hold a ClientSession/subprocess; treat
                        # unexpected exceptions as transient and queue for retry.
                        await _disconnect(adapter, platform)
                        if caller_cancelled or self._startup_should_abort():
                            continue
                        self._startup_queue_transient_failure(
                            platform, adapter, platform_config, str(exc), startup_retryable_errors
                        )
                        continue
                    if outcome == "ok":
                        self._publish_primary_adapter(platform, adapter)
                        custody.pop(id(adapter), None)
                        self._startup_connect_tasks.pop(id(adapter), None)
                        connected_count += 1
                        # connect() may return True on a degraded (unconfirmed) receive path; don't stamp "connected".
                        _degraded = adapter.send_path_degraded
                        self._update_platform_runtime_status(
                            platform.value, platform_state="retrying" if _degraded else "connected", error_code=None,
                            error_message=adapter.DEGRADED_STATUS_MESSAGE if _degraded else None,
                        )
                        logger.info("\u2713 %s connected%s", platform.value, " (degraded)" if _degraded else "")
                        continue
                    # outcome == "failed"
                    logger.warning("\u2717 %s failed to connect", platform.value)
                    # A failed connect() may have allocated ClientSessions / poll tasks / subprocesses.
                    await _disconnect(adapter, platform)
                    if caller_cancelled or self._startup_should_abort():
                        continue
                    if not adapter.has_fatal_error:
                        # No fatal error info means likely a transient issue -- queue for retry
                        self._startup_queue_transient_failure(
                            platform, adapter, platform_config, "failed to connect", startup_retryable_errors
                        )
                        continue
                    # A live foreign token holder is an ownership conflict, not a blip: retryable only for
                    # MID-RUN reconnects; at startup route it non-retryable so the gateway exits 78, not deaf.
                    _retryable = adapter.fatal_error_retryable and not is_global_startup_conflict(adapter.fatal_error_code)
                    self._update_platform_runtime_status(
                        platform.value, platform_state="retrying" if _retryable else "fatal",
                        error_code=adapter.fatal_error_code, error_message=adapter.fatal_error_message,
                    )
                    target = startup_retryable_errors if _retryable else startup_nonretryable_errors
                    target.append(f"{platform.value}: {adapter.fatal_error_message}")
                    if _retryable:
                        self._failed_platforms[platform] = self._startup_retry_entry(
                            platform, adapter, platform_config, queued=False
                        )
                return connected_count
            finally:
                first_error = None
                for pending in _raw[next_raw:]:
                    if isinstance(pending, Exception) or pending[3] == "aborted":
                        continue
                    platform, adapter = pending[:2]
                    custody[id(adapter)] = (platform, adapter)
                    try:
                        if await self._startup_teardown_adapter(adapter, platform):
                            custody.pop(id(adapter), None)
                        else:
                            logger.error("Startup adapter %s teardown unconfirmed; retaining raw-adapter custody", platform.value)
                    except BaseException as error:
                        logger.error("Startup adapter %s teardown failed; retaining raw-adapter custody", platform.value, exc_info=True)
                        if first_error is None:
                            first_error = error
                if first_error is not None:
                    raise first_error

        try:
            return await self._run_owned_startup_cleanup(_aggregate(), "startup raw-adapter cleanup failed")
        except asyncio.CancelledError:
            caller_cancelled = True
            raise

    def _startup_fail_fatal_config(self, reason: str) -> None:
        """Record a fatal-config startup failure (exit 78) and request a clean exit."""
        from gateway.run import _write_runtime_status_quiet
        _write_runtime_status_quiet(gateway_state="startup_failed", exit_reason=reason)
        self._exit_code = GATEWAY_FATAL_CONFIG_EXIT_CODE
        self._request_clean_exit(reason)
        self._startup_restore_in_progress = False

    async def _start_secondary_profiles(
        self, connected_count: int, _multiplex_skipped_platforms: list
    ) -> Tuple[bool, int]:
        """Bring up multiplexed secondary-profile adapters. Returns (aborted, connected_count)."""
        from gateway.run import MultiplexConfigError
        from tools.process_registry import process_registry as _pr
        # The launch profile's durable completions replay here, not at import (#123265); the
        # secondaries' ledgers are replayed by _restore_secondary_completion_ledgers below.
        _pr.restore_completions()
        # Secondary-profile adapters connect under their own home + credential scope.
        try:
            connected_count += await self._start_secondary_profile_adapters()
        except MultiplexConfigError as e:
            # Invalid multiplexer config — abort cleanly rather than run a half-wired gateway.
            logger.error("Gateway multiplexer config error: %s", str(e))
            self._startup_fail_fatal_config(str(e))
            return True, connected_count
        except Exception as e:
            logger.error("Secondary-profile adapter startup failed: %s", e, exc_info=True)
        finally:
            # Startup authority is one phase: from here on every adapter retry is non-evicting.
            self._platform_lock_takeover_on_start = False
        # A platform skipped on the primary should have been picked up by a secondary owning the token;
        # if none did, the platform is enabled in config.yaml yet silently unserved — surface it loudly so
        # the operator sees a config problem instead of a quiet dead channel (#64674 follow-up).
        for _skipped in _multiplex_skipped_platforms:
            if not any(_skipped in _profile_map for _profile_map in self._profile_adapters.values()):
                logger.warning(
                    "%s is enabled but no profile (default or secondary) provided a bot credential for it — "
                    "the platform is not being served. Add its token to the profile that should "
                    "own it, or disable the platform.", _skipped.value,
                )
        # The mirror image: a SECONDARY enabled shared ingress (WhatsApp/Relay) that only the default can run.
        for _line in self._unserved_shared_ingress_warnings():
            logger.warning(_line)
        return False, connected_count

    def _start_handle_no_connections(
        self, connected_count: int, enabled_platform_count: int, startup_retryable_errors: list,
        startup_nonretryable_errors: list,
    ) -> bool:
        """Log/degrade when a configured platform failed to start; return True when startup must exit.

        The SHARED gate for every platform, not the api_server path: a configured platform that never
        came up must leave a loud, observable trace (ERROR + a ``degraded`` runtime state) even while
        sibling platforms serve normally. One WARNING next to "Gateway running with N platform(s)" let
        a gateway with no API server at all look healthy for half an hour (api_server lost the bind
        race against the gateway it was replacing, and nothing retried).
        """
        from gateway.run import _write_runtime_status_quiet
        if connected_count != 0:
            if startup_nonretryable_errors:
                # Parked fatal failures never heal on their own, so the platforms still serving must
                # not be reported as a healthy run. Retryable peers are deliberately left alone: the
                # reconnect watcher recovers them and their platform entry already says "retrying".
                self._startup_parked_platforms = True
                logger.error(
                    "%d configured platform(s) failed to start and are parked (fix the reported error, "
                    "then `hermes gateway restart`): %s. The gateway is DEGRADED — it serves the "
                    "remaining platform(s) with those unserved.",
                    len(startup_nonretryable_errors), "; ".join(startup_nonretryable_errors),
                )
            return False
        if startup_nonretryable_errors and not startup_retryable_errors:
            reason = "; ".join(startup_nonretryable_errors)
            logger.error("Gateway hit a non-retryable startup conflict: %s", reason)
            self._startup_fail_fatal_config(reason)
            return True
        if startup_nonretryable_errors:
            # Mixed (some fatal, some transient): exiting 78 would take the gateway PERMANENTLY down
            # over a blip. Log the fatal side loudly and fall through to the degraded/retry path.
            self._startup_parked_platforms = True
            logger.error(
                # WhatsApp enabled but never paired) while others hit merely transient errors (e.g. Telegram
                # TimedOut during polling startup). Exiting with GATEWAY_FATAL_CONFIG_EXIT_CODE here is
                # wrong in both supervision worlds: under supervisors that honor the exit-78 contract
                # (systemd RestartPreventExitStatus, s6 finish→125 since #51228) the gateway goes
                # PERMANENTLY down over a network blip; under anything else it crash-loops. Either way the
                # retryable platforms never get their retry. Log the fatal side loudly, then fall through to
                # the degraded/retry path below: the reconnect watcher recovers the retryable platforms; the
                # non-retryable ones remain fatal-parked and visible in runtime status.
                "%d platform(s) fatally misconfigured and parked: %s. "
                "Staying alive so retryable platforms can recover.",
                len(startup_nonretryable_errors), "; ".join(startup_nonretryable_errors),
            )
        if enabled_platform_count <= 0:
            logger.warning("No messaging platforms enabled.")
            logger.info("Gateway will continue running for cron job execution.")
            return False
        if startup_retryable_errors:
            # All retryable: stay alive (cron runs, watcher recovers) rather than systemd restart-loop.
            logger.warning(
                "Gateway started with no connected platforms — %d platform(s) queued for retry: %s",
                len(startup_retryable_errors), "; ".join(startup_retryable_errors),
            )
            _write_runtime_status_quiet(gateway_state="degraded", exit_reason=None)
        # No adapter for any enabled platform: fleet nodes share one config.yaml but hold a subset of
        # credentials, so degrade gracefully.
        logger.warning(
            # Fall through to the normal "running" state — reconnect watcher takes it from here. In fleet
            # deployments the same config.yaml is shared across nodes that may only have credentials for a
            # subset of platforms. Rather than failing hard, degrade gracefully and allow cron jobs to run
            # (#5196).
            "No adapter could be created for any of the %d configured platform(s). "
            "Check that required dependencies are installed and credentials are set. "
            "Gateway will continue for cron job execution; platforms whose plugin may still register "
            "are queued for background retry.", enabled_platform_count,
        )
        return False

    async def _start_post_connect_services(self, connected_count: int) -> None:
        """Room worker, heartbeat, gateway:startup hook, channel directory, /update notice."""
        if self._startup_should_abort():
            return
        from gateway.run import _hermes_home
        try:
            await self._ensure_hosted_room_worker()
        except Exception:
            logger.error(
                "Group Chat worker failed to start; mutating Group Chat commands "
                "will fail closed until supervision recovers it", exc_info=True,
            )
        if self._startup_should_abort():
            return
        self._spawn_supervised(
            self._hosted_room_worker_watcher, "hosted_room_worker",
            on_spawn=lambda task: setattr(self, "_hosted_room_worker_task", task),
        )
        self._start_loop_heartbeat_task()
        from gateway.run_heartbeat_restore import restore_heartbeat_watches
        self._start_heartbeat_poller()  # Keep retrying even when the first scan is empty.
        await restore_heartbeat_watches(self)
        if self._startup_should_abort():
            return
        hook_count = len(self.hooks.loaded_hooks)
        if hook_count:
            logger.info("%s hook(s) loaded", hook_count)
        await self.hooks.emit("gateway:startup", {"platforms": [p.value for p in self.adapters]})
        if self._startup_should_abort():
            return
        if connected_count > 0:
            logger.info("Gateway running with %s platform(s)", connected_count)
        # Initial channel directory for send_message name resolution
        with _log_suppressed(logging.WARNING, "Channel directory build failed: %s"):
            from gateway.channel_directory import build_channel_directory
            directory = await build_channel_directory(self.adapters)
            ch_count = sum(len(chs) for chs in directory.get("platforms", {}).values())
            logger.info("Channel directory built: %d target(s)", ch_count)
        if self._startup_should_abort():
            return
        # Restarting after a /update still in progress: keep watching so we notify when it finishes.
        notified = await self._send_update_notification()
        if self._startup_should_abort():
            return
        if not notified and any(
            (_hermes_home / name).exists()
            for name in (".update_pending.json", ".update_pending.claimed.json")
        ):
            self._schedule_update_notification_watch()

    async def _start_finish_wiring(self, connected_count: int) -> None:
        """Post-connect wiring: services, boot notifications, startup restore, recovered watchers."""
        if self._startup_should_abort():
            return
        from gateway.run import _planned_restart_notification_pending, _restart_notification_pending
        await self._start_post_connect_services(connected_count)
        if self._startup_should_abort():
            return
        # Let fresh adapters settle before lifecycle sends (helps Discord thread deliveries).
        if connected_count > 0:
            await asyncio.sleep(1.0)
        if self._startup_should_abort():
            return
        # Before _send_restart_notification() unlinks the marker: did we boot from a chat /restart?
        # One-shot signal for _is_stale_restart_redelivery.
        if _restart_notification_pending():
            self._booted_from_restart = True
        # Boot-path adapter.send() calls must not pin the inbound restore gate (a Telegram flood-
        # control sleep here once froze every platform).
        # Restart notification, home-channel startup notice, and obligation redelivery all call
        # adapter.send(). Bound them the same way _finish_startup_restore bounds resume turns. See #91969.
        await self._await_startup_boot_sends(
            planned_restart_notification_pending=_planned_restart_notification_pending(),
        )
        if self._startup_should_abort():
            return
        # Auto-resume restart-interrupted sessions (ledger-answered ones were cleared above); a failed
        # auto-resume stays visible on the next user message.
        self._schedule_resume_pending_sessions()
        await self._finish_startup_restore()
        if self._startup_should_abort():
            return
        # Surface state.db init failures to messaging platforms before the user loses data.
        # See #88235.
        await self._send_session_db_warning_notifications()
        if self._startup_should_abort():
            return
        # Resume recovered process watchers. Detach the batch atomically (fresh list, not clear(): a
        # concurrent append during the yield must not be lost); yield every 100 to keep the loop live.
        with _log_suppressed(logging.ERROR, "Recovered watcher setup error: %s"):
            from tools.process_registry import process_registry
            watchers = process_registry.pending_watchers
            process_registry.pending_watchers = []
            consumed = 0
            try:
                for watcher in watchers:
                    if self._startup_should_abort():
                        return
                    self._spawn_supervised(
                        lambda w=watcher: self._run_process_watcher(w),
                        f"process_watcher:{watcher.get('session_id')}", restart=False,
                    )
                    consumed += 1
                    logger.info("Resumed watcher for recovered process %s", watcher.get("session_id"))
                    if consumed % 100 == 0:
                        await asyncio.sleep(0)
            finally:
                # Keep unconsumed recovery work, including on cancellation, ahead of fresh appends.
                process_registry.pending_watchers[0:0] = watchers[consumed:]

    # Long-lived supervised watchers spawned at the end of start(), in order; supervised name = method
    # name minus the leading underscore.
    _PRE_RECONNECT_WATCHERS = (
        "_session_housekeeping_watcher", "_model_catalog_refresh_watcher", "_session_stall_watcher",
        "_kanban_notifier_watcher", "_kanban_dispatcher_watcher",
    )
    _POST_RECONNECT_WATCHERS = (
        "_handoff_watcher", "_async_delegation_watcher", "_loop_wakeup_watcher", "_profile_reconcile_watcher",
    )

    def _start_spawn_background_watchers(self) -> None:
        """Spawn the long-lived supervised background watchers."""
        for method in self._PRE_RECONNECT_WATCHERS:
            self._spawn_supervised(getattr(self, method), method[1:])
        if self._failed_platforms:
            logger.info(
                "Starting reconnection watcher for %d failed platform(s): %s",
                len(self._failed_platforms), ", ".join(p.value for p in self._failed_platforms),
            )
        # Supervised: an escaping exception is restarted with backoff instead of stranding queued
        # platforms (the ensure hook only runs on a NEW fatal). ``on_spawn`` keeps the handle current.
        self._spawn_reconnect_watcher()
        for method in self._POST_RECONNECT_WATCHERS:
            self._spawn_supervised(getattr(self, method), method[1:])
        # Scale-to-zero watcher ONLY when opted in, messaging is relay-only/absent, and a wakeUrl exists.
        try:
            if self._scale_to_zero_should_arm():
                logger.info(
                    "scale-to-zero: armed (idle timeout %.0fs) — watching for idle",
                    self._scale_to_zero_idle_timeout_seconds(),
                )
                self._spawn_supervised(self._scale_to_zero_watcher, "scale_to_zero_watcher")
            else:
                # Say WHY an OPTED-IN instance didn't arm (non-opted stays silent).
                self._log_scale_to_zero_not_armed_reason()
        except Exception:  # noqa: BLE001 - arming must never block startup
            logger.debug("scale-to-zero: arm check failed at startup", exc_info=True)
        # Drain-control watcher: reconciles new-turn acceptance with the dashboard's ``.drain_request.json``
        # marker (prior-instantiation markers are ignored via epoch).
        self._spawn_supervised(self._drain_control_watcher, "drain_control_watcher")

    @staticmethod
    async def _start_flush_runtime_status() -> None:
        """Bound startup on the latest diagnostic snapshot, never on filesystem health."""
        try:
            from gateway.status import flush_runtime_status_async
            if not await asyncio.wait_for(flush_runtime_status_async(timeout=2.0), timeout=2.0):
                logger.warning("Timed out flushing final startup runtime status")
        except asyncio.TimeoutError:
            logger.warning("Timed out flushing final startup runtime status")
        except Exception:
            logger.debug("Final startup runtime-status flush failed", exc_info=True)

    async def start(self) -> bool:
        """Start the gateway; bounded code-position samples never imply readiness."""
        # Observe only this startup owner and its existing owned cleanup tasks. A sample
        # witnesses loop dispatch at that instant; missing samples remain UNKNOWN.
        boot_generation = self._delivery_boot_sweep_begin()
        observer_handle = None
        observer_stopped = False
        observer_count = 0
        observer_impl = "RAISED"
        observer_flush = "RAISED"
        try:
            from types import CoroutineType, GeneratorType
            observer_loop = asyncio.get_running_loop()
            observer_owner = asyncio.current_task()
            observer_codes = (
                ("/gateway/run_startup.py", "startup"),
                ("/gateway/run_adapters.py", "adapters"),
                ("/plugins/platforms/telegram/adapter.py", "telegram"),
                ("/gateway/run_heartbeat_restore.py", "heartbeat"),
                ("/gateway/channel_directory.py", "directory"),
                ("/gateway/status.py", "status"),
            )
            observer_stages = {
                "_start_impl": "startup",
                "_start_log_startup_environment": "environment",
                "_start_recover_previous_run": "recover",
                "_run_free_tier_bootstrap": "bootstrap",
                "_start_prefilter_platforms": "prefilter",
                "_start_connect_pending": "connect",
                "_start_aggregate_connect_results": "aggregate",
                "_start_secondary_profiles": "secondary",
                "_start_finish_wiring": "wiring",
                "_start_post_connect_services": "postconnect",
                "_await_startup_boot_sends": "boot_sends",
                "_finish_startup_restore": "restore",
                "_send_session_db_warning_notifications": "db_notice",
                "_start_flush_runtime_status": "final_flush",
            }

            def _sample_startup_await() -> None:
                nonlocal observer_handle, observer_count
                observer_handle = None
                if observer_stopped or observer_count >= 45:
                    return
                observer_count += 1
                try:
                    owners = [observer_owner]
                    scanned = 0
                    clipped = 0
                    owned = getattr(self, "_startup_cleanup_tasks", None)
                    if type(owned) is set:
                        for task in owned:
                            if scanned >= 16 or len(owners) >= 4:
                                clipped = 1
                                break
                            scanned += 1
                            if type(task) is asyncio.Task and task is not observer_owner and not task.done():
                                owners.append(task)
                    chains = []
                    phase = "unknown"
                    for slot, task in enumerate(owners):
                        if type(task) is not asyncio.Task:
                            continue
                        awaited = task.get_coro()
                        positions = []
                        for depth in range(8):
                            if type(awaited) is CoroutineType:
                                frame, following = awaited.cr_frame, awaited.cr_await
                            elif type(awaited) is GeneratorType:
                                frame, following = awaited.gi_frame, awaited.gi_yieldfrom
                            else:
                                positions.append("opaque")
                                break
                            if frame is None:
                                positions.append("closed")
                                break
                            code = frame.f_code
                            label = "external"
                            line = 0
                            for suffix, fixed_label in observer_codes:
                                if code.co_filename.endswith(suffix):
                                    label = fixed_label
                                    line = frame.f_lineno if 0 <= frame.f_lineno <= 10000000 else 0
                                    if slot == 0:
                                        phase = observer_stages.get(code.co_name, phase)
                                    break
                            positions.append("%s:%d" % (label, line))
                            if following is None:
                                break
                            awaited = following
                        else:
                            positions.append("depth_cap")
                        chains.append("%d[%s]" % (slot, ",".join(positions)))
                    logger.warning(
                        "FRW_STARTUP_AWAIT_V1 event=SAMPLE sample=%d mono_ns=%d phase=%s scanned=%d clipped=%d chains=%s",
                        observer_count, time.monotonic_ns(), phase, scanned, clipped, "|".join(chains),
                    )
                except Exception:
                    # No exception text, task names, raw paths, locals or user objects.
                    pass
                if not observer_stopped and observer_count < 45:
                    try:
                        observer_handle = observer_loop.call_later(2.0, _sample_startup_await)
                    except Exception:
                        pass

            observer_handle = observer_loop.call_soon(_sample_startup_await)
        except Exception:
            pass
        try:
            logger.warning("FRW_STARTUP_AWAIT_V1 event=BEGIN mono_ns=%d", time.monotonic_ns())
        except Exception:
            pass
        try:
            result = await self._start_impl()
            observer_impl = "TRUE" if result is True else "FALSE" if result is False else "OTHER"
            self._delivery_boot_sweep_update(boot_generation, startup_outcome=(
                "aborted" if self._startup_should_abort() else
                "returned_true" if result is True else "returned_false" if result is False else "returned_other"))
            return result
        except BaseException as error:
            self._delivery_boot_sweep_update(boot_generation, startup_outcome=(
                "exception" if isinstance(error, Exception) else "interrupted"))
            raise
        finally:
            try:
                # Preserve the original Source95 final flush and all cancellation behavior.
                await self._start_flush_runtime_status()
                observer_flush = "RETURNED"
            except BaseException as error:
                self._delivery_boot_sweep_update(boot_generation, startup_outcome=(
                    "exception" if isinstance(error, Exception) else "interrupted"))
                raise
            finally:
                self._delivery_boot_sweep_update(boot_generation, startup_finished_monotonic=time.monotonic())
                observer_stopped = True
                if observer_handle is not None:
                    observer_handle.cancel()
                try:
                    logger.warning(
                        "FRW_STARTUP_AWAIT_V1 event=END mono_ns=%d impl=%s flush=%s",
                        time.monotonic_ns(), observer_impl, observer_flush,
                    )
                except Exception:
                    pass

    async def _start_impl(self) -> bool:
        # MCP discovery can yield while shutdown completes. Do not re-arm guards or
        # publish starting state after a stop that is already latched.
        if await self._abort_startup_if_shutdown_requested():
            return True
        logger.info("Starting Hermes Gateway...")
        self._start_install_faulthandler()
        await self._start_log_startup_environment()
        if await self._abort_startup_if_shutdown_requested():
            return True
        if self._start_check_access_policy():
            return True
        await self._start_recover_previous_run()
        if await self._abort_startup_if_shutdown_requested():
            return True
        # The gateway is a boot owner of the Nous free tier, beside `cmd_chat` and `hermes serve`: every
        # demand-time site (provider resolution, /login, the connector token) is a read that needs the
        # identity to already exist. Blocking here, before any adapter connects, is what keeps a fast
        # first DM from arriving with nothing to resolve. With the launch gate unset this is a local
        # inventory and no network.
        await self._run_free_tier_bootstrap()
        if await self._abort_startup_if_shutdown_requested():
            return True
        # Serialize startup restore against inbound: adapters receive as soon as they connect, so inbound
        # queues until every synthetic resume turn has finished.
        self._startup_restore_in_progress = True
        self._startup_restore_queue = []
        self._startup_restore_tasks = []
        # Fresh boot: the gate opens while the turn machinery is still cold (skeleton prompts). Warm NOW
        # to overlap the connects; _finish_startup_restore awaits it (bounded).
        self._start_startup_warmup()
        startup_nonretryable_errors: list[str] = []
        startup_retryable_errors: list[str] = []
        self._startup_parked_platforms = False  # fresh boot: no platform has failed yet
        (
            _aborted, enabled_platform_count, _multiplex_skipped_platforms, _pending_connects
        ) = await self._start_prefilter_platforms()
        if _aborted:
            return True
        if await self._abort_startup_if_shutdown_requested():
            return True
        _raw = await self._start_connect_pending(_pending_connects)
        if _raw is None:
            return True
        connected_count = await self._start_aggregate_connect_results(
            _raw, startup_retryable_errors, startup_nonretryable_errors
        )
        if await self._abort_startup_if_shutdown_requested():
            return True
        _aborted, connected_count = await self._start_secondary_profiles(
            connected_count, _multiplex_skipped_platforms
        )
        if _aborted:
            return True
        if await self._abort_startup_if_shutdown_requested():
            return True
        if self._start_handle_no_connections(
            connected_count, enabled_platform_count, startup_retryable_errors, startup_nonretryable_errors
        ):
            return True
        if await self._abort_startup_if_shutdown_requested():
            return True
        self.delivery_router.adapters = self.adapters
        self._wire_teams_pipeline_runtime()
        self._running = True
        self._install_plugin_message_injector()
        # A boot that could not start every configured platform is not a normal run: stamp ``degraded``
        # so ``gateway status`` / /api/status / the health snapshot surface it, instead of only a log
        # line next to "Gateway running with N platform(s)".
        self._update_runtime_status(self._serving_state())
        await self._start_finish_wiring(connected_count)
        if await self._abort_startup_if_shutdown_requested():
            return True
        self._start_spawn_background_watchers()
        from hermes_cli.observability.shared_metrics_startup import record_process_ready
        record_process_ready("gateway_boot", background=True)
        logger.info("Press Ctrl+C to stop")
        return True

    @dataclasses.dataclass
    class _HandoffDestination:
        """Resolved destination for one handoff row."""
        platform: Platform
        platform_name: str
        transport: Any
        home: Any
        home_chat_id: str
        effective_thread_id: Optional[str]
        source: SessionSource
        handoff_config: Any

    def _handoff_resolve_scope(self, profile_name: Optional[str]):
        """Return (config, adapters) for the profile that queued the handoff. For a secondary
        profile the watcher already entered _profile_runtime_scope, so a fresh load resolves THAT
        profile's config; fail closed — self.config would deliver to the WRONG chat."""
        from gateway.run import load_gateway_config
        if not profile_name or profile_name == "default":
            return self.config, self.adapters
        secondary = (self._profile_adapters or {}).get(profile_name)
        if not secondary:
            raise RuntimeError(f"profile '{profile_name}' has no live adapters in this gateway")
        try:
            return load_gateway_config(), secondary
        except Exception as exc:
            logger.error(
                "Handoff: could not load config for profile %s; failing the handoff instead of "
                "delivering via the primary's config", profile_name, exc_info=True,
            )
            raise RuntimeError(f"could not load config for profile '{profile_name}': {exc}") from exc

    async def _handoff_resolve_destination(
        self, row: Dict[str, Any], profile_name: Optional[str]
    ) -> "GatewayStartupMixin._HandoffDestination":
        """Resolve platform, transport, home channel, thread and destination source for a row."""
        from gateway.delivery import resolve_delivery_transport
        cli_session_id = row["id"]
        platform_name = (row.get("handoff_platform") or "").strip().lower()
        if not platform_name:
            raise RuntimeError("handoff_platform is empty")
        try:
            platform = Platform(platform_name)
        except (ValueError, KeyError):
            raise RuntimeError(f"unknown platform '{platform_name}'")
        handoff_config, handoff_adapters = self._handoff_resolve_scope(profile_name)
        # Alias-aware transport: a relay-fronted gateway registers ONE Platform.RELAY adapter fronting
        # N logical platforms, so a literal adapters.get() would miss a deliverable one.
        transport = resolve_delivery_transport(platform, handoff_config, handoff_adapters)
        if not transport:
            raise RuntimeError(f"platform '{platform_name}' is not active in this gateway")
        home = handoff_config.get_home_channel(platform)
        if not home or not home.chat_id:
            raise RuntimeError(
                f"no home channel configured for {platform_name}; run /sethome on the desired chat first"
            )
        home_chat_id = str(home.chat_id)
        # Fresh thread for the handoff's own scrollback; None when unsupported or creation failed.
        cli_title = row.get("title") or cli_session_id[:8]
        try:
            new_thread_id = await transport.adapter.create_handoff_thread(
                home_chat_id, t("gateway.startup.handoff_thread_title", title=cli_title),
            )
        except Exception as exc:
            logger.debug("Handoff: create_handoff_thread raised on %s: %s", platform_name, exc, exc_info=True)
            new_thread_id = None
        effective_thread_id = new_thread_id or (str(home.thread_id) if home.thread_id else None)
        # Telegram private-chat DM topics use the DM-topic source shape (user_id == chat_id) so the
        # synthetic turn binds the same key later inbound turns arrive on (`dm`, not `thread`).
        is_telegram_private_chat = (
            platform == Platform.TELEGRAM and looks_like_telegram_private_chat_id(home_chat_id)
        )
        is_thread = bool(new_thread_id) and not is_telegram_private_chat
        chat_type = "thread" if is_thread else "dm"
        scope_id = None
        if platform == Platform.TELEGRAM and not is_telegram_private_chat:
            # The Telegram adapter keys forum-topic replies ``group:<chat>:<topic>`` (never
            # ``thread``); bind the handoff on the same slot.
            chat_type = "group"
        if platform == Platform.SLACK:
            # Slack keys a thread reply on the parent channel's type ("dm" for a D… channel, else
            # "group") plus the workspace id — never on a "thread" slot. Mirror the adapter's inbound
            # source shape or the first reply after a restart lands on a different key (#111896).
            chat_type = "dm" if home_chat_id.startswith("D") else "group"
            scope_for_chat = getattr(transport.adapter, "scope_id_for_chat", None)
            scope_id = home.scope_id or (scope_for_chat(home_chat_id) if callable(scope_for_chat) else None)
        if platform == Platform.MATRIX:
            # Matrix likewise keys an in-thread reply on the ROOM's type (#112918); the adapter's
            # get_chat_info reports "dm"/"group" for the home room.
            chat_type = "dm" if await self._handoff_home_is_dm(transport.adapter, home_chat_id) else "group"
        # Discord builds in-thread messages with ``chat_id == thread id``: key on the thread's OWN id.
        dest_source = SessionSource(
            platform=platform,
            chat_id=str(effective_thread_id) if (
                is_thread and platform == Platform.DISCORD and effective_thread_id
            ) else home_chat_id,
            chat_name=home.name,
            chat_type=chat_type,
            user_id=home_chat_id if is_telegram_private_chat else "system:handoff",
            user_name="Handoff", thread_id=effective_thread_id, profile=profile_name,
            scope_id=scope_id,
        )
        return self._HandoffDestination(
            platform=platform, platform_name=platform_name, transport=transport, home=home,
            home_chat_id=home_chat_id, effective_thread_id=effective_thread_id, source=dest_source,
            handoff_config=handoff_config,
        )

    @staticmethod
    async def _handoff_home_is_dm(adapter, home_chat_id: str) -> bool:
        """Whether the home chat is a DM by the adapter's own ``get_chat_info`` (``type: "dm"``);
        unknown/failed → not a DM, the common handoff target."""
        try:
            info = await adapter.get_chat_info(home_chat_id)
        except Exception:
            logger.debug("Handoff: get_chat_info failed for %s", home_chat_id, exc_info=True)
            return False
        return isinstance(info, dict) and info.get("type") == "dm"

    def _handoff_session_key(self, dest, profile_name: Optional[str]) -> str:
        """Destination session_key by the adapters' own rules. Thread keys omit user_id so the next
        message shares it. Namespaced to the queuing profile (else a multiplexed gateway builds
        ``agent:main:...`` while the profile's adapter routes on ``agent:<profile>:...``); the store
        resolver is only the root fallback. The isinstance check is load-bearing: a Mock store returns
        a truthy MagicMock."""
        platform_cfg = dest.handoff_config.platforms.get(dest.platform)
        extra = platform_cfg.extra if platform_cfg else {}
        handoff_profile = profile_name if (profile_name and profile_name != "default") else None
        if handoff_profile is None:
            try:
                store = getattr(self.async_session_store, "_store", self.async_session_store)
                resolver = getattr(store, "_resolve_profile_for_key", None)
                # Resolve the bound text channel's channel_prompt so voice input gets the same per-channel
                # context as typed messages (#50149).
                if callable(resolver):
                    resolved = resolver(dest.source)
                    if isinstance(resolved, str) and resolved.strip():
                        handoff_profile = resolved
            except Exception:
                logger.debug("Handoff: could not resolve profile namespace", exc_info=True)
        return build_session_key(
            dest.source, group_sessions_per_user=extra.get("group_sessions_per_user", True),
            thread_sessions_per_user=extra.get("thread_sessions_per_user", False), profile=handoff_profile,
        )

    async def _process_handoff(self, row: Dict[str, Any], profile_name: Optional[str] = None) -> None:
        """Execute one handoff row; raises on failure (caller marks failed). ``profile_name`` (None =
        root) is the profile whose store queued it — load-bearing under multiplex: secondaries live in
        ``_profile_adapters`` and the key must be namespaced ``agent:<profile>:...`` or nobody reads it."""
        cli_session_id = row["id"]
        dest = await self._handoff_resolve_destination(row, profile_name)
        session_key = self._handoff_session_key(dest, profile_name)
        # Ensure a session_store entry exists for this key; switch_session then re-points it.
        await self.async_session_store.get_or_create_session(dest.source)
        # switch_session ends the prior session and reopens the CLI session under the new key.
        switched = await self.async_session_store.switch_session(
            session_key, cli_session_id, preserve_prompt_pin=False,
        )
        if switched is None:
            raise RuntimeError(f"could not switch session key {session_key} → {cli_session_id}")
        # Evict the cached AIAgent (rebuild against the CLI session_id, like /resume) and clear stale
        # running-agent state so the synthetic turn isn't queued behind it.
        self._evict_cached_agent(session_key)
        self._release_running_agent_state(session_key)
        cli_title = row.get("title") or cli_session_id[:8]
        synthetic_event = MessageEvent(
            text=(
                f"[Session was just handed off from CLI (\"{cli_title}\") to this "
                f"channel. The full prior conversation history is loaded above. "
                f"Briefly confirm you're working here and summarize what we were "
                f"working on, so the user can continue from this device.]"
            ),
            source=dest.source,
            internal=True,
        )
        logger.info(
            "Handoff: dispatching synthetic turn for CLI session %s → %s "
            "(home=%s, thread=%s, session_key=%s)",
            cli_session_id, dest.platform_name, dest.home.chat_id, dest.effective_thread_id, session_key,
        )
        # Inline _handle_message keeps success/failure observable (handle_message would detach it).
        response_text = await self._handle_message(synthetic_event)
        if not response_text:
            # Streaming may have delivered inline; the agent ran without raising — success.
            return
        # Reply into the new thread (else the home channel) via the resolved transport, so a relay-fronted
        # logical platform is stamped on the outbound frame.
        send_metadata = {"thread_id": dest.effective_thread_id} if dest.effective_thread_id else None
        try:
            result = await dest.transport.send(
                dest.platform, str(dest.home.chat_id), response_text, send_metadata,
            )
        except Exception as exc:
            raise RuntimeError(f"adapter.send failed: {exc}") from exc
        if not getattr(result, "success", True):
            raise RuntimeError(f"adapter.send failed: {_send_error(result)}")
