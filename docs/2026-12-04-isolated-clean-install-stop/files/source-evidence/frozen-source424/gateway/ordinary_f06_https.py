"""Dedicated direct-TLS listener on the Gateway loop holding protected custody."""

import asyncio
from contextvars import ContextVar
from dataclasses import replace
import logging
from functools import partial
from urllib.parse import urlsplit

from gateway.ordinary_f06_session import find_native_session
from hermes_cli.friday_dashboard_tls import checked_server_context
from hermes_cli.friday_protected_odt_http import (
    PATH, ProtectedChannel, ProtectedODTIngress, _REQUEST_REFUSALS, _Refused, _check_headers,
    _header_values, _respond, _same_origin_credential, _verified_principal,
)


MINI_APP_PATH = "/protected-odt/"
TICKET_PATH = "/v1/protected-odt/ticket"
_START_SECONDS = 5.0
_ROLLBACK_SECONDS = 1.0
_FIELDS = {"enabled", "transport_profile", "bot_id", "max_age_seconds", "host", "port", "public_url", "tls"}
_REQUEST_ROUTE = ContextVar("protected_odt_https_request_route", default=None)
logger = logging.getLogger(__name__)


class F06HTTPS:
    def __init__(self, runner, *, home, tls, host, port, public_url, channel, miniapp,
                 route_current=None):
        authority = urlsplit(public_url).netloc
        if (public_url != "https://" + authority or type(channel) is not ProtectedChannel
                or not channel.ready() or channel.origin != public_url.encode("ascii")
                or not callable(miniapp)):
            raise ValueError("protected_odt_https_authority_refused")
        self._runner = runner
        self._loop = asyncio.get_running_loop()
        self._host, self._port, self._authority = host, port, authority.encode("ascii")
        self._channel = replace(channel, find_native_session=partial(find_native_session, runner))
        self._ingress = ProtectedODTIngress(self._channel)
        self._miniapp = miniapp
        self._tls_settings = (home, tls, host, port, public_url)
        self._route_current = route_current
        self._listener = self._state = None
        self._bind_task = self._join_task = None
        self._close_failed = False
        self._closing = False
        self._start_settled = asyncio.Event()
        self._start_settled.set()

    def _can_serve(self, *, require_progress=False, adapter=None):
        if self._closing or self._runner._startup_should_abort():
            return False
        if self._route_current is None:
            return adapter is None
        current = self._route_current(require_progress=require_progress)
        return current is not None and (adapter is None or current[0] is adapter)

    def _admitted(self, adapter=None):
        return (asyncio.get_running_loop() is self._loop
                and getattr(self._runner, "_protected_odt_channel", None) is self._channel
                and self._can_serve(require_progress=True, adapter=adapter))

    def _archive_handler(self, scope, route):
        from gateway.ordinary_archive_issuer import operation_for_event

        runner = self._runner
        attached = []
        for key, agent in runner._running_agent_items():
            state = runner._peek_session_state(key)
            if state is None or state.turn.agent is not agent:
                continue
            operation = operation_for_event(state.turn.event)
            if (operation is not None and operation.runner is runner and operation.key == key
                    and operation.state is state and operation.agent_slot is agent
                    and operation._protected_input is not None):
                attached.append(operation)
        if not attached:
            return None

        headers = _header_values(scope)
        if scope["path"] == PATH:
            credential, _ = _check_headers(headers, self._channel.origin)
        else:
            credential = _same_origin_credential(headers, self._channel.origin)
            if (headers.get(b"content-length", b"0") != b"0" or b"content-encoding" in headers
                    or b"content-type" in headers):
                raise _Refused(400)
        principal = _verified_principal(self._channel, credential)
        matches = [operation for operation in attached if operation.binding.principal == principal]
        if not matches:
            return None
        from gateway.ordinary_archive_input import _ProtectedInput
        from gateway.ordinary_f06_session import _operations_for

        # Shared ticket and input paths must have exactly one owner before
        # a request body can be read.
        if len(matches) != 1 or any(_operations_for(runner, principal)):
            raise _Refused(409)
        operation = matches[0]
        interaction = operation._protected_input
        if (type(interaction) is not _ProtectedInput or interaction.operation is not operation
                or interaction._owner is not self or interaction._route is not route
                or not interaction._current()):
            raise _Refused(403)
        return interaction

    async def __call__(self, scope, receive, send):
        path = scope.get("path")
        if (not self._admitted() or scope.get("type") != "http" or scope.get("scheme") != "https"
                or path not in (MINI_APP_PATH, TICKET_PATH, PATH)
                or scope.get("raw_path") != path.encode("ascii")
                or scope.get("query_string") != b"" or scope.get("root_path") != ""):
            return await _respond(send, 404, "unavailable")
        headers = scope["headers"]
        hosts = [value for name, value in headers if name.lower() == b"host"]
        origins = [value for name, value in headers if name.lower() == b"origin"]
        if hosts != [self._authority]:
            return await _respond(send, 403, "forbidden")
        if path == MINI_APP_PATH:
            if origins not in ([], [self._channel.origin]):
                return await _respond(send, 403, "forbidden")
            if scope.get("method") != "GET":
                return await _respond(send, 405, "method_not_allowed")
            return await self._miniapp(scope, receive, send)
        if origins != [self._channel.origin]:
            return await _respond(send, 403, "forbidden")
        if scope.get("method") != "POST":
            return await _respond(send, 405, "method_not_allowed")
        if self._route_current is None:
            return await self._ingress(scope, receive, send)
        route = self._route_current()
        if route is None:
            return await _respond(send, 404, "unavailable")
        token = _REQUEST_ROUTE.set(route)
        try:
            try:
                archive = self._archive_handler(scope, route)
            except _Refused as refusal:
                return await _respond(send, refusal.status, _REQUEST_REFUSALS[refusal.status])
            except Exception:
                return await _respond(send, 503, "unavailable")
            handler = self._ingress if archive is None else archive
            return await handler(scope, receive, send)
        finally:
            _REQUEST_ROUTE.reset(token)

    async def start(self):
        """Bind only on the owner loop. Leave Gateway signals and shutdown to Gateway."""
        import uvicorn
        from uvicorn.server import ServerState

        if (asyncio.get_running_loop() is not self._loop or self._listener is not None
                or self._state is not None or not self._can_serve()
                or getattr(self._runner, "_protected_odt_channel", None) is not None):
            raise RuntimeError("protected_odt_https_owner_refused")
        config = uvicorn.Config(
            self, interface="asgi3", http="h11", ws="none", lifespan="off", root_path="",
            proxy_headers=False, forwarded_allow_ips="", log_config=None,
            log_level=None, server_header=False, timeout_keep_alive=2,
        )
        config.load()
        if config.loaded_app is not self:
            raise RuntimeError("protected_odt_https_middleware_refused")
        self._state = ServerState()
        self._start_settled.clear()

        def protocol():
            connection = config.http_protocol_class(config=config, server_state=self._state, app_state={})
            # Uvicorn's config-level access switch mutates process-wide logging.
            connection.access_log = False
            return connection

        try:
            context = await asyncio.to_thread(checked_server_context, *self._tls_settings)
            if not self._can_serve():
                raise RuntimeError("protected_odt_https_owner_refused")
            self._listener = await self._loop.create_server(
                protocol, host=self._host, port=self._port, ssl=context,
                ssl_handshake_timeout=3, start_serving=False,
            )
            if not self._can_serve():
                raise RuntimeError("protected_odt_https_owner_refused")
            await self._listener.start_serving()
            if (not self._can_serve() or getattr(self._runner, "_protected_odt_channel", None) is not None):
                raise RuntimeError("protected_odt_https_owner_refused")
            self._runner._protected_odt_channel = self._channel
        except BaseException:
            self.close()
            raise
        finally:
            self._start_settled.set()

    def close(self):
        """Revoke admission and disconnect peers without cancelling any native worker."""
        if asyncio.get_running_loop() is not self._loop:
            raise RuntimeError("protected_odt_https_owner_refused")
        self._closing = True
        if getattr(self._runner, "_protected_odt_channel", None) is self._channel:
            self._runner._protected_odt_channel = None
        if self._listener is not None:
            self._listener.close()
            self._listener.abort_clients()

    async def wait_closed(self):
        """Join transport and handler tasks without taking native STOP ownership."""
        if asyncio.get_running_loop() is not self._loop or not self._closing:
            raise RuntimeError("protected_odt_https_owner_refused")
        if self._bind_task is not None:
            await asyncio.wait((self._bind_task,))
            if not self._bind_task.cancelled():
                self._bind_task.exception()
        await self._start_settled.wait()
        if self._listener is not None:
            await self._listener.wait_closed()
        if self._state is not None and self._state.tasks:
            await asyncio.wait(tuple(self._state.tasks))


def _registry_adapter(runner, profile):
    from gateway.config import Platform

    registry = runner.adapters if profile == "default" else runner._profile_adapters.get(profile, {})
    return registry.get(Platform.TELEGRAM)


def _serving_route(runner, profile, bot_id):
    """Follow the configured receiver while requiring fresh native polling progress."""
    from plugins.platforms.telegram.adapter import TelegramAdapter

    owner_loop = asyncio.get_running_loop()

    def registered():
        adapter = _registry_adapter(runner, profile)
        if (runner._running is not True or not isinstance(adapter, TelegramAdapter)
                or adapter.gateway_runner is not runner or not adapter.is_connected
                or adapter._teardown_started or adapter.has_fatal_error):
            return None
        app, bot, lease = adapter._app, adapter._bot, adapter._receipt_writer_lease
        if (app is None or not app.running or bot is None or app.bot is not bot or bot.id != bot_id
                or lease is None or lease.adapter is not adapter or lease.loop is not owner_loop
                or lease.bot_id != str(bot_id) or not lease.startup_done.is_set() or not lease.accepts(app)):
            return None
        return adapter, app, bot, lease

    last_actor = registered()
    if last_actor is None:
        raise ValueError("protected_odt_https_route_refused")
    last_generation = last_actor[0]._polling_generation
    last_progress = last_actor[0]._polling_progress_event

    def current(*, require_progress=True):
        nonlocal last_actor, last_generation, last_progress
        actor = registered()
        if actor is None:
            return None
        adapter, app, bot, _ = actor
        if not require_progress:
            return actor
        generation, progress = adapter._polling_generation, adapter._polling_progress_event
        updater = app.updater
        if (type(generation) is not int or generation < 1
                or updater is None or not updater.running or updater.bot is not bot
                or not adapter._polling_progress_accepting or adapter.send_path_degraded
                or adapter._polling_last_progress_monotonic is None or not progress.is_set()):
            return None
        # A successor must carry its own native progress witness. Holding the
        # previous witness across a changed generation or actor grants no access.
        if progress is last_progress:
            if generation != last_generation or any(part is not prior for part, prior in zip(actor, last_actor)):
                return None
            return last_actor
        elif adapter is last_actor[0] and generation <= last_generation:
            return None
        last_actor, last_generation, last_progress = actor, generation, progress
        return last_actor

    return current


async def _accept_owned_receipt(runner, receipt):
    """Settle exact native rejections and guarded COPY using the existing delivery sink."""
    from gateway.ordinary_f06_session import claim_receipt
    from gateway.run_plugin_delivery import deliver_protected_odt_copy
    from hermes_cli.friday_protected_odt import COPY
    from hermes_cli.friday_protected_odt_http import Status

    operation = claim_receipt(runner, receipt)
    if operation is None:
        return False
    completed = False
    try:
        if receipt.status is Status.ACCEPTED:
            if operation.approval.operation != COPY:
                return False
            async with runner._async_profile_scope_for_source(operation.source):
                delivery = await deliver_protected_odt_copy(
                    operation.adapter, operation.source, operation.approval, receipt,
                    original_route=operation.original_route, still_current=operation.still_current,
                )
            if delivery.success is not True:
                return False
        elif receipt.status not in (Status.REJECTED, Status.REFUSED):
            return False
        completed = operation.finish(receipt) is True
        return completed
    finally:
        if not completed:
            operation.close()


def _prepare_owned_https(runner, spec):
    from gateway.ordinary_f06_session import take_native_ticket
    from gateway.run_plugin_delivery import claim_protected_odt_read
    from hermes_cli.friday_protected_odt_app import miniapp
    from hermes_cli.friday_protected_odt_telegram import build_telegram_verifier
    from hermes_constants import get_process_hermes_home

    if (type(spec) is not dict or set(spec) != _FIELDS or spec["enabled"] is not True
            or not runner.config.multiplex_profiles or runner._primary_profile_name != "default"
            or type(spec["host"]) is not str or type(spec["port"]) is not int
            or not 1 <= spec["port"] <= 65535 or type(spec["public_url"]) is not str):
        raise ValueError("protected_odt_https_configuration_refused")
    profile, bot_id = spec["transport_profile"], spec["bot_id"]
    verify = build_telegram_verifier(profile, bot_id, max_age_seconds=spec["max_age_seconds"])
    route_current = _serving_route(runner, profile, bot_id)

    def verify_current(credential):
        route = route_current()
        return verify(credential) if route is not None and route is _REQUEST_ROUTE.get() else None

    channel = ProtectedChannel(
        spec["public_url"].encode("ascii"), verify_current, partial(find_native_session, runner),
        runner._run_in_executor_with_context, partial(_accept_owned_receipt, runner),
        take_native_ticket=partial(take_native_ticket, runner),
        accept_read=partial(claim_protected_odt_read, runner),
    )
    return F06HTTPS(
        runner, home=get_process_hermes_home() / "protected-odt", tls=spec["tls"], host=spec["host"],
        port=spec["port"], public_url=spec["public_url"], channel=channel, miniapp=miniapp,
        route_current=route_current,
    )


def https_ready_for(runner, adapter):
    owner = getattr(runner, "_protected_odt_https", None)
    return owner is not None and adapter is not None and owner._admitted(adapter)


async def start_owned_https(runner):
    """Optional F06 startup, after the ordinary serving Gateway is ready."""
    spec = getattr(getattr(runner, "config", None), "protected_odt_https", None)
    if spec is None or (type(spec) is dict and spec.get("enabled") is False):
        return
    if (runner._running is not True or runner._startup_should_abort()
            or getattr(runner, "_protected_odt_https", None) is not None
            or getattr(runner, "_protected_odt_channel", None) is not None):
        return
    try:
        owner = _prepare_owned_https(runner, spec)
        runner._protected_odt_https = owner
        owner._bind_task = asyncio.create_task(owner.start())
        done, _ = await asyncio.wait((owner._bind_task,), timeout=_START_SECONDS)
        if done and not owner._bind_task.cancelled():
            owner._bind_task.result()
            return
    except Exception:
        pass  # Owner inputs and TLS errors can contain private paths or data.
    logger.warning("Protected ODT HTTPS activation unavailable")
    await settle_owned_https(runner, _ROLLBACK_SECONDS)


def close_owned_https(runner):
    """Revoke only the exact runner-owned listener before any teardown await."""
    owner = getattr(runner, "_protected_odt_https", None)
    if owner is None:
        return False
    if owner._join_task is None and not owner._close_failed:
        try:
            owner.close()
        except Exception:
            owner._close_failed = True
            raise
        owner._join_task = asyncio.create_task(owner.wait_closed())
    return True


def https_close_confirmed(runner):
    owner = getattr(runner, "_protected_odt_https", None)
    if owner is None:
        return True
    join = owner._join_task
    if join is None or not join.done() or join.cancelled() or join.exception() is not None:
        return False
    runner._protected_odt_https = None
    return True


async def settle_owned_https(runner, timeout):
    """Observe existing transport cleanup within a deadline without cancelling it."""
    try:
        if close_owned_https(runner):
            owner = runner._protected_odt_https
            if owner._join_task is not None and not owner._join_task.done() and timeout > 0:
                await asyncio.wait((owner._join_task,), timeout=timeout)
        return https_close_confirmed(runner)
    except Exception:
        return False

