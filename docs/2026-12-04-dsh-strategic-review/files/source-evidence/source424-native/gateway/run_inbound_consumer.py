"""``post_gateway_admission``: let a plugin consume an admitted inbound message (#129958).

``GatewayInboundMixin._handle_message`` fires it once per non-internal message that survived
authorization, bot admission, pause/drain, pending-reply intercepts, the running-session lane and
idle slash-command dispatch, inside the claimed session slot. It runs under the message's ROUTED
profile and admitted-user scope: the receiving bot's handler binds the transport home (auth
reads its ``.env``), which differs from the runtime home when that bot serves a chat for another
profile. Bind the existing source capability before hook discovery or dispatch reads user state.

Fail-open: a callback that raises, times out or returns anything other than
``{"action": "handled"}`` is logged/ignored and the message proceeds to the agent, so one buggy
plugin can never blackhole a profile's traffic. The payload is a plain snapshot, never live
runner/session-store handles.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Optional, Tuple

logger = logging.getLogger(__name__)

POST_ADMISSION_HOOK = "post_gateway_admission"


def _routed_scope(runner: Any, source: Any):
    return runner._async_profile_scope_for_source(source)


async def run_post_admission_hook(
    runner: Any, event: Any, source: Any, session_key: str
) -> Tuple[bool, Optional[str]]:
    """Return ``(handled, reply)``; ``handled=False`` means run the ordinary agent turn."""
    try:
        async with _routed_scope(runner, source):
            from hermes_cli.lifecycle import ainvoke_hook, has_hook
            if not has_hook(POST_ADMISSION_HOOK):
                return False, None
            # Seal the same verified private attachment copy that the agent
            # will read before the plugin freezes its immutable input receipt.
            # The normal preprocessing call remains an idempotent recheck.
            from hermes_cli.friday_user_scope import ordinary_file_scope
            if ordinary_file_scope() is not None:
                from gateway.run_inbound_media import rehome_inbound_media_for_turn
                await rehome_inbound_media_for_turn(runner, event)
            from gateway.admitted_ingress import admitted_ingress, admitted_ingress_with_telegram_payload
            from gateway.ordinary_dm_ingress import routed_event, routed_write

            selected = routed_event(event, source, session_key)
            if selected is None:
                proof, payload = admitted_ingress(event, source, session_key), None
            else:
                proof, payload = admitted_ingress_with_telegram_payload(event, source, session_key)
            with routed_write(selected, proof, payload):
                results = await ainvoke_hook(
                    POST_ADMISSION_HOOK, session_key=session_key,
                    platform=source.platform.value if source.platform else "",
                    source=source.to_dict(), message_id=event.message_id, text=event.text or "",
                    admitted_ingress=proof,
                )
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.warning("%s failed; continuing with the agent turn", POST_ADMISSION_HOOK, exc_info=True)
        return False, None
    for result in results:
        if isinstance(result, dict) and result.get("action") == "handled":
            reply = result.get("reply")
            logger.info("%s: a plugin handled the message for session %s", POST_ADMISSION_HOOK, session_key)
            return True, reply if isinstance(reply, str) and reply.strip() else None
    return False, None
