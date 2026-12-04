# B handoff — PARTIAL_UNREVIEWED

Stopped for immediate resource handoff. This is not an integrated, native, runtime, or release PASS. No independent review, Git commit/push, publication, DEV/VM/runtime operation, or production data access was performed.

## Exact state

- Working source: `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/B/hermes-agent`
- Read-only parent: `/home/jericho/.cache/FRW-RELEASE-NATIVE-CANDIDATE-1204.BlAT53/parent/hermes-agent`
- Full current source/test diff: `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/B/B-SOURCE.diff`
- Diff SHA256: `2a7aa8e3a8ed9c55351892f3d7a0d0ce179f75d872a27b7390fbdf7a1e67bcc2`; mode `0664`.
- Per-file base/current SHA256 and modes: `B-HANDOFF.json` (`files`). Twenty-two existing files changed; no new source/test module was added.
- Raw logs preserved under `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/B/logs/`; every completed invocation and count is indexed in `B-HANDOFF.json` (`tests.runs`). Generated caches/duration artifacts remain in B as ordered; only those artifacts are excluded from the diff.

## Implemented, but not integrated end-to-end

- Base/FIFO: pre-cut owner binding, explicit cutoff refusal before command intercepts, task registration before head removal, rollback on creation failure, retained head/tail startup without a new human event, and startup-restore transfer results.
- Telegram: producer stop followed by exact queued-update snapshot; only retained objects/existing claims continue after cutoff; deferred transport drain does not cancel receivers through an outer waiter. Album `False` is re-held and a positive handoff survives waiter cancellation.
- API/Bot Chat: delivery identity is minted before DB/mailbox I/O; request reservations release only after actual worker/task registration or verified mailbox commit/readback. Custody UNKNOWN stays held. Mailbox admission/claim/terminal/cancel writes require exact readback.
- Spool: stable occurrence IDs are persisted before DB I/O; SessionDB receipt is transactional, idempotent, and post-commit read back. Known-not-started text uses non-model `accepted_work_custody`, never ordinary `role=user` recovery. Reset/origin mismatches and unsupported/native/media/UNKNOWN payloads remain held. Per-session ordering, blocked heads, typed transcript fields, and directory fsync are implemented.

## Required A/C joins

A must wire these existing-owner interfaces into its lifecycle; B did not edit `run.py`, `run_startup.py`, `run_shutdown.py`, or A/C files.

1. Cut external ingress before active-work drain. For Telegram call `await adapter.cutoff_external_ingress()`; for other Base owners call `adapter.begin_accepted_work_cutoff()`. A false `transport_closed` is non-clean.
2. Call `await adapter.drain_accepted_transport()` under the original deadline, then `runner._start_accepted_fifo_work()`. The latter returns actual `started` task references and `held` failures. Held/pending work must remain non-clean and visible to `_drain_active_agents`; its current early return for zero running agents is not sufficient.
3. Repeat transport/FIFO inspection until no accepted work remains, then perform C's physical producer/writer joins and A's DB/status/log close. Only afterward call ordinary adapter `disconnect()`/terminal teardown. Never cancel a durable receiver merely because an outer waiter was cancelled.
4. Replace startup queue pop-first behavior: peek the head, call `await runner._transfer_startup_restore_head(event)`, and remove only that same head after `accepted` or explicit `refused`. Keep `held` queued. Normal ACL/command processing remains unchanged.
5. C needs no new B API. It must physically join its producers/writers without cancelling B's retained session/mailbox receivers or treating wrapper completion as physical completion.

Exact result shapes are in `B-HANDOFF.json` (`interfaces`).

## Verification and known defects

- Final focused green runs include Base 6/6, spool 14/14 plus pending-queue 6/6, API 26/26, Telegram album route 29/29, Telegram cutoff route 7/7, and mailbox disk 16/16. The broad run recorded 192 passed, 2 failed, 2 skipped; its spool fixture failure was corrected and that file then passed 14/14.
- Final controlled parent-derived red run: 14/14 selected new controls failed, as intended. The earlier direct-parent attempt was invalid evidence because of cache permissions/import ambiguity; it is retained and labelled invalid in JSON.
- Real PTB `tests/plugins/test_telegram_update_admission.py`, real Telegram/network, VM, service, model, and runtime behavior: **NOT_RUN**. The admitted interpreter lacks PTB/tornado. Mock/stand-in Telegram route tests are not real Telegram proof.
- Pre-existing parent-identical failures: five TUI mailbox tests fail on missing `_friday_check_session`; `test_restart_from_served_profile_chat_restarts_the_host_gateway` fails with no watcher environment; `test_clean_shutdown_marker.py` fails because its mocked drain returns a list while A-owned `run_shutdown.py` expects a mapping. None was repaired.
- Initial/superseded implementation failures and all raw counts remain indexed; no failed history was removed.

## Remaining work

A lifecycle integration and C physical joins are unfinished; independent Sol review of exact integrated bytes is absent. A fresh admitted PTB/tornado environment, full integrated native tests, and any future separately admitted live/VM qualification remain required. No candidate identity or release eligibility is asserted.
