import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from gateway.config import PlatformConfig
from gateway.platforms import api_server_runs as runs
from gateway.platforms import api_server
from gateway.platforms.api_server import APIServerAdapter
from tools import bot_live_delivery as mailbox


@pytest.mark.asyncio
@pytest.mark.parametrize("damaged", [{}, {"status": "unrecognized"}], ids=["missing_status", "unknown_status"])
async def test_malformed_accepted_receipt_must_remain_unknown_and_held(tmp_path, damaged):
    adapter = APIServerAdapter(PlatformConfig(enabled=True))
    owner = dict(profile_home=str(tmp_path.resolve()), session_id="chat", lease_id="lease", live_session_id="live")
    record = mailbox.deliver_to_live_owner(tmp_path, owner, "accepted once", delivery_id="b" * 32)
    ticket = mailbox._root(tmp_path) / f"{record['delivery_id']}.json"
    ticket.write_text(json.dumps(damaged), encoding="utf-8")
    run = SimpleNamespace(run_id="run_" + record["delivery_id"], session_id="chat", put_event=Mock())
    task = asyncio.create_task(
        runs._execute_run_via_live_owner(adapter, run, tmp_path, record, _api_server=api_server)
    )
    adapter._active_run_tasks[run.run_id] = task
    try:
        await task
        actual = {
            "status": adapter._run_statuses[run.run_id].get("status"),
            "delivery_custody": adapter._run_statuses[run.run_id].get("delivery_custody"),
            "held": adapter._held_live_bot_admissions,
            "active_work": adapter.active_agent_work_count(),
        }
        assert actual == {
            "status": "running",
            "delivery_custody": "unknown",
            "held": {record["delivery_id"]: (tmp_path, "chat")},
            "active_work": 1,
        }
    finally:
        adapter._run_idempotency_store.close()
