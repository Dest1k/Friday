# Kimi-owned C — concrete physical producer joins offline implementation CONTROL

CONTROL `KIMI-C-PHYSICAL-JOINS-OFFLINE-IMPLEMENTATION-20261204-C1`. Exact accepted design SHA `b5bf4d07e516557e5de28249bb2a9d745d6c4119f0fb86a6f8c947c5e341420c`; independent Sol review SHA `e6f483ee237b2f7ccaf37ea8eff48eb38a5888216dec55d15616160f9877fbed`; native C2 map SHA `498af8798591bf9be77b2233522a47db46f59bc93cc3fe5400c2de8279e34020`.

Work only in `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/C/hermes-agent`. Parent `/home/jericho/.cache/FRW-RELEASE-NATIVE-CANDIDATE-1204.BlAT53/parent/hermes-agent` read-only. Read accepted design/review and all applicable AGENTS.

## Scope and behavior

Only existing C files named by Sol: run_adapters; control_socket/d02_receiver_control/run_profile_reconcile; hosted_room_native; hosted_room_service/driver; cron scheduler/scheduler_thread/bot_chat_delivery; mcp_tool_loop/mcp_tool_lifecycle; nous_auth_keepalive; corresponding existing native tests. Other reachable owner requires exact note to Kimi, no silent expansion. Never edit A runner/startup/shutdown or B files.

Implement C2 at existing owners:
- Fatal adapter/reconnect/control initiators request-and-return with preserved reason; no awaiting a STOP owner that must drain the caller. Track actual task/child handles at creation, not wrappers/client replies.
- Late-start fence for Room/cron housekeeping/reconnect/MCP; join physical task/thread/process and real close result within original D supplied by A. Cancellation/timeout is not physical completion.
- Control socket D02 tracks handler → loop task → actual private pool child through reply timeout/disconnect. No custody release before child completion.
- Cron/bot maintenance cannot become invisible because jobs list is empty; no restart_if_dead after stop. MCP closes actual clients/pools/loop/thread before clearing globals; keepalive/auth writers stop with checkable result.
- Preserve scoped/external/embedded ownership and unrelated profiles. No global process kill/new registry/service manager. Failure returns non-clean to A; never clean/75/restart because wrapper ended.

Document any needed A calls in `C-INTERFACES.md`; do not wait for owner. Do not implement evidence-only records in place of actual joins.

## Tests/output

Canonical `scripts/run_tests.sh`, no bare pytest/activate/PM sync. `HERMES_PYTHON=/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python`, env-i/fresh controlled homes, retries0, -j1, own copy + controlled /var/tmp scratch. Real changed imports and existing gateway shutdown/Room/reconnect/cron/MCP/control suites; red-on-parent where applicable. No native service/Gateway/VM/systemd/model/network/install/START/STOP/production SQLite. Synthetic temporary resources in existing tests allowed.

Return `C-RESULT.json`, interface doc, per-file before/after SHA/mode, clean full diff against parent, raw logs/commands and unresolved physical facts. Remove own generated pycache/test artifacts from source before diff. No candidate/release identity, no code commit/publication, no self-PASS; original Sol independently reviews integration.
