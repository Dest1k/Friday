# Original Sol — B invalid-receipt custody correction C1

CONTROL `KIMI-SOL-B-UNKNOWN-CUSTODY-FIX-20261204-C1`, shared task `KIMI-OR8-SOL-ARCHITECTURE-20261202`, attempt 1, epoch 5. EF already confirmed applies. This is a concrete defect correction, not a new architecture cycle.

Independent non-author review `/home/jericho/.cache/FRW-INDEPENDENT-B-FINAL-REVIEW-1204.oCKA7R/REVIEW.json`, SHA `d5f8cdcf54c7f895a3b51aab0b618b4f019f454ae8d0eee3e53f9b42650e0d4a`, verdict HOLD_CONCRETE_CODE_DEFECT.

P1: `gateway/platforms/api_server_runs.py:937-966` mishandles a semantically invalid receipt after accepted Bot Chat delivery. Missing `status` raises KeyError at `tools/bot_live_delivery.py:382`; unknown status enters terminal failed. The run is retired without exact custody. Independent probe `/home/jericho/.cache/FRW-INDEPENDENT-B-FINAL-REVIEW-1204.oCKA7R/probes/test_independent_b_final_review.py`, SHA `ab7a8c55fb3fc4804559e7e572ee504f1531830ba252e9d0d377a2f22e606e1f`, reproduced 0 passed / 2 failed: `status=failed, delivery_custody=None, held={}, active_work=0`.

Required: invalid/missing/unrecognized terminal receipt means retained `delivery_custody=unknown`, exact `(delivery_id, home, session_id)` binding and active-work retention while possibly executing accepted work is unresolved. No terminal failed retirement, source removal, replay or second admission. Preserve valid terminal behavior and existing parent-identical noncritical backlog dispositions.

You are again sole writer of `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/B/hermes-agent`; previous B result/diff/log artifacts are immutable. Read the review and probe, reproduce on current B, implement the minimal existing-owner correction and focused regressions. Run the corrected probe, focused/API and applicable broad suites on exact new bytes using the canonical native runner and existing admitted isolation. Use the existing PTB venv read-only if a shared Bot Chat path is touched; no network/live Telegram. No TCP/service/VM/runtime/install/START/STOP/DEV/data/Git effects.

Return a new `B-CUSTODY-FIX-RESULT.json`, exact previous-final→fixed and parent→fixed diffs, per-file SHA/mode, interfaces, raw logs/counts and remaining issues in a new cache root. At most `OFFLINE_B_AUTHOR_READY`; agent-49 will independently re-review the correction. Send RESULT with `reply_to` this CONTROL and marker `b_custody_fix`. Do not review your own B and do not modify A/C/D/payload roots.
