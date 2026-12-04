# Kimi-owned B — accepted-work custody offline implementation CONTROL

CONTROL `KIMI-B-ACCEPTED-WORK-OFFLINE-IMPLEMENTATION-20261204-C1`. Exact accepted design SHA `b5bf4d07e516557e5de28249bb2a9d745d6c4119f0fb86a6f8c947c5e341420c`; independent Sol review SHA `e6f483ee237b2f7ccaf37ea8eff48eb38a5888216dec55d15616160f9877fbed`; native C2 map SHA `498af8798591bf9be77b2233522a47db46f59bc93cc3fe5400c2de8279e34020`.

Work only in `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/B/hermes-agent`. Parent `/home/jericho/.cache/FRW-RELEASE-NATIVE-CANDIDATE-1204.BlAT53/parent/hermes-agent` read-only. Read current accepted design/review and all applicable AGENTS before edits.

## Scope

Only existing B files named by Sol: Telegram adapter/update_admission/receipt_writer_lease/telegram_ingress/telegram_held_inbound; Base/run_turn/run_inbound/run_busy; existing api_server/api_server_runs (no new API); bot_live_delivery; tui session_notifications; shutdown_flush/session_recovery/session_transcript/session_lifecycle; hermes_state_messages; corresponding existing native tests. Do not edit run.py, run_startup.py, run_shutdown.py or A/C files. Any extra reachable file requires a concrete note to Kimi, not silent expansion.

Implement actual C2 behavior, not evidence-only fields:
- External ingress cut before drain; preserve pre-cut transport owner/ACL/profile/session/reset generation. No late admission/ACK and no new human event required for accepted FIFO head+tail.
- Atomic owner/task registration before queue removal; no pop-before-spawn or cancellation of a durable receiver by outer waiter. Stable occurrence/request identity before I/O. No duplicate/resend or replay on UNKNOWN.
- Telegram polling/webhook/PTB queue, waiting processors, reconnect/lease, startup restore and deferred album ownership; exact pre-cut claims. PTB byte inputs exist separately, but no real Telegram credit or network.
- API mailbox reservation retained until actual task or verified durable receiver commit/readback, including cancellation/SSE/Bot Chat. No local API development or UserScope redesign.
- Both spool readers: strict receiving transaction+readback before source removal; representable known-not-started custody must not become model-executable user input. Unsupported native/media/UNKNOWN remains held/non-clean, no universal spool/store.

Use existing owners and A lifecycle interfaces; no new registry/manager/framework. B may expose small existing-owner transfer results consumed by A, but must not write A files. Document required A calls precisely in `B-INTERFACES.md`; do not wait for owner.

## Tests and output

Use canonical `scripts/run_tests.sh`, never bare pytest/activate/PM sync. `HERMES_PYTHON=/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python`, env-i/fresh controlled homes, no retries, -j1, own copy + controlled /var/tmp scratch. Run changed-area real imports/native suites and red-on-parent where applicable. Existing test venv lacks PTB/tornado: real PTB tests NOT_RUN until a separately admitted isolated test environment; do not claim mocks as full Telegram. No service/Gateway/VM/systemd/model/network/install/START/STOP/production SQLite.

Return `B-RESULT.json`, interface doc, exact changed per-file before/after SHA/mode, full clean diff against parent, raw test commands/logs, limitations. Remove own generated pycache/test artifacts from source copy before diff; preserve raw logs outside. No candidate/release identity, no code commit/publication. Original Sol independently reviews integration; no self-PASS.
