# C physical joins — immediate handoff

**Status: PARTIAL_UNREVIEWED. No integrated, native-acceptance, runtime, or release PASS.**
This is a preservation handoff ordered after the final cron/MCP command failed. No further source edit, test, cleanup, or repair cycle was performed.

## Exact roots and artifacts

- Working root: `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/C`
- Source root: `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/C/hermes-agent`
- Read-only parent: `/home/jericho/.cache/FRW-RELEASE-NATIVE-CANDIDATE-1204.BlAT53/parent/hermes-agent`
- Current source/test diff: `C-DIFF.patch`, SHA-256 `2d97182dc1e93394c00786d54b7648d9b0e7c2efffdf4f143ace514631db37e8`
- A integration contract: `C-INTERFACES.md`, SHA-256 `3785ba131c9c39a4149fcc55e697ff6c162f15b846b5bff16aa37b693fb20d49`
- Machine-readable handoff: `C-HANDOFF.json`, SHA-256 `0eb2331ae290be57a47725b910fada4b45a8b241b80c4137a23c853aba684245`
- File inventory: `evidence/file-inventory.json`, SHA-256 `69235a1709808e02f6bff0995ea8ea5c778abc2036cfdabf5278aab82ed4cbb2`

The diff covers all 22 current source/test differences against that parent. Generated cache/test artifacts are omitted from the diff and deliberately left in place. There are no new source files. No Git commit/push, publication, DEV/VM/runtime, native service/Gateway, systemd, model/network/install, production-SQLite, or parent/current/A/B source effects were made.

## Modified files at handoff

| Path | Current SHA-256 | Mode | Parent SHA-256 |
|---|---|---:|---|
| `cron/bot_chat_delivery.py` | `1cf92083585ab9371730f56a9efc84b2ef10440a9deead62c5bcc92ce7c2897b` | 0600 | `ef08e527110e16b47bf97f362379dd87eb4c160a4f10008e23654b725da753cd` |
| `cron/scheduler.py` | `6484502b9d9c3c59e8838e4758b1f08d5a4b56bdf024523c351e33913e9b09df` | 0600 | `23613f2d1619fbe0be247c519bbac72f648085998a112bf42fbbf27b3e307327` |
| `cron/scheduler_thread.py` | `897be267e35e58af61f46122152d035179f385667ed77fee7b92cb488e9c990e` | 0600 | `1c84afc3895f01d5a903d1279def301d74d6d402b86eff44e7c0fd0eecd4bb73` |
| `gateway/control_socket.py` | `abd8aa23484b2f5cd229f8bd46714edfb980a90f5b8533263e2a56b323477f24` | 0600 | `2d914059ca27929028012ad7454aebc9f3aa52fb110ed78219b097bb7abad2cb` |
| `gateway/d02_receiver_control.py` | `6c9cdb1e2d5a0b2a0c2a2f22205dd388f14a0290460437c6c4f9e378b4b2a09d` | 0600 | `83c5e6e7ee1577adf65bb08f56ea67713f35edcd0c0289a28970c9e7a8916b26` |
| `gateway/hosted_room_native.py` | `821819e93ad55d2a555bcc0e7a0d9348614641b3a8337916db858d038b2c2cdd` | 0600 | `a4de8e23d52be298bea960958c9346d0e91c885a460bf48119196c111ed93fe2` |
| `gateway/run_adapters.py` | `6eb36910754407ff3063cd9139b957dd12e09c6f786aa3fe1413340cbee5be5b` | 0600 | `e37bd6e4295a6d003d5a209866cc06e37b5268f88554defd1c49df9b0f3a018f` |
| `gateway/run_profile_reconcile.py` | `46f0758cb92a5200f0b330e7a8cb52f3324f74c4a32064c0a5ed11625cae6ba9` | 0600 | `6581d5ba21c18ad2b3c323111c2a5c4d2b97f1161326a7bb0dc0efae2efbaff1` |
| `hermes_cli/nous_auth_keepalive.py` | `b2cdad9843e686a763fa93a945e9f87e3982a0810715df5208546ead12c9d1c4` | 0600 | `dc008bf8be7b93492c2b67c1cae69c62c4400e0745365262f7382f1af7befaeb` |
| `tests/cron/test_restart_safe_worker.py` | `fc23904fe6000c43dc7f06cd244402944585099c3ce20f1feaec8cc43cf8e7c2` | 0600 | `adc78012cf12441a5c6613864d964d6de0cdb7b552f9863c2f50e57f9bb65549` |
| `tests/cron/test_retirement_dispatch.py` | `952c4154a629d5e52a2a3bbab6a79013d161eabdc6d9101b6d35a43c50d50b69` | 0600 | `32becf8e463918f499fa8bee1981a89996c5b95a63860f88659d44ff1b74bc7d` |
| `tests/cron/test_ticker_startup_survival.py` | `17989b30872271c8a7a0204cc845e2dd4e2a4051b52def676f6323c657bd361b` | 0600 | `e5fff501c09991182980d208d1556290c1e1d9b6eaf7966f3444a3ae8e4e958e` |
| `tests/gateway/test_control_socket.py` | `35bb04f62901207a1df9f443415c32f759e1a766f949ae7bf67c4cb7fb174ae3` | 0600 | `c7783901095d00c14377f8b7dfa45a02e18da47bb1c2a978733b21b3529048f5` |
| `tests/gateway/test_hosted_room_gateway_lifecycle.py` | `71b3338094baecfcc014a0c7008c58af3eb46cea061a09c300d0b1387fc6ccfd` | 0600 | `343c6b2d7fff14745cb09c67c6906c6b396281ef9dc05dca0c9cfab68cf7a464` |
| `tests/gateway/test_multiplex_hot_serve.py` | `39193c51d4e13274a8e70b793b74a4add56d154eb93580fd23b1feca0cbf03a7` | 0600 | `ea47e00d06272cbb4e06099089290970c5a7ed5f79b130706c3b0aedc0147c0c` |
| `tests/gateway/test_platform_reconnect.py` | `6f7939bdce465fd5201cfeca85ef20de7989b6aee526fc855b6ceeefeb93971d` | 0600 | `9e95f8abfbae3707bd9e74eaa2d8c2bef67066a04b580f49b681890f9701d231` |
| `tests/hermes_cli/test_nous_auth_keepalive.py` | `d6913db7744a364411df9d6a098e3ec92c60c7ac548c2bda7740a90125c3ddd6` | 0600 | `1750df546eac6ebdce9b277641decbd03b8ab833779d1dfe43b4dff3152c6daa` |
| `tests/tools/test_mcp_initial_connect_shutdown.py` | `53eab1f6df5856cd74c783aab46bcff46802330cc0254167940dfc858efa1455` | 0600 | `a71efe0672c6f376dd98b782e55279b94851068187f03858a7e925ba73c692df` |
| `tests/tools/test_mcp_stability.py` | `af523e31256186ac31231f96b5d36caf4f16934c02115d34d3efa72f758a1776` | 0600 | `e7852cf2b23548b80f5fafcbd5b9d1f53a205cf263e29b9e388b1e82a24562a7` |
| `tools/mcp_tool_lifecycle.py` | `c242cba64da6100f83ddff497dad13f96d9773f975a75388d14e23651d39a56d` | 0600 | `2b2a68ace269edfc2ea8866fe960f9cb8914ee33fa3fbacb34dea48d7dbabd09` |
| `tools/mcp_tool_loop.py` | `435a27dd8c3598bbb5e0a18c2613617e7ed99d75f5bee2c25dca922a016ebe11` | 0600 | `ac176bdb5084871fa3040510045f68f87ba5348328251c28389f60f3bac7d272` |
| `tui_gateway/hosted_room_driver.py` | `8a42752d4674f47ed710f3b6d961f10153b921d84966f30d5887c9b6500a57bf` | 0600 | `46c1cec92aa1d53999c074742d40b2dec3d63d9debf81171af682441dfc6725e` |

Parent modes are `0400`; current modes are `0600` for every row. Full byte counts and machine-readable modes are in the JSON inventory.

## Implemented but not integrated/accepted

- Fatal/startup initiators latch reason and return the actual stop task without awaiting its drain of the caller.
- Fatal/cleanup/reconnect/profile loop handles are retained; late reconnect/publication is fenced; pending joins return `False`.
- Control tracks connection and private handler-pool work. D02 retains loop/private-child handles across reply timeout and joins the private worker thread.
- Native Room admission is fenced under its service lock through runtime/RPC joins; stopped runtime instances cannot restart.
- Cron ticker stop fences restart and joins its exact thread. Detached Bot Chat remains tracked. Cron final settlement covers real futures, launcher/acknowledged worker processes, and pool threads rather than empty job IDs or terminal rows.
- MCP removes only successfully closed clients, retains failed/pending work, drains tasks, closes its loop, joins its thread, and reports scoped child survivors with zombie-aware group checks.
- Nous keepalive stop returns a physical boolean, retains live threads on timeout, and fences late starts.

## Tests actually run

Every test used canonical `scripts/run_tests.sh`, the pinned interpreter, `env -i`, controlled isolated homes, `HERMES_TEST_FILE_RETRIES=0`, and `-j 1`. Exact argv, environment, cwd, log paths, and log SHA-256 values are in `C-HANDOFF.json`.

| Run | Actual result |
|---|---|
| `focused-01` | 120 passed, 10 failed; one MCP collection error. Historical intermediate state. |
| `focused-02` | 88 passed, 9 failed. Historical intermediate state. |
| `mcp-03` | 19 passed, 0 failed in `test_mcp_stability.py`. This is only an offline file result, not native acceptance. |
| `broad-04` | 262 passed, 5 failed, 1 skipped; `test_restart_safe_worker.py` also timed out at 300s and was SIGKILLed without a completed file verdict. |
| Parent existing reconnect, first attempt | NOT_RUN: inherited non-writable scratch directory caused `.pytest-cache` PermissionError before collection. |
| Parent existing reconnect, corrected scratch | 0 passed, 2 failed, 31 deselected; identical parent-red `MagicMock`/`asyncio.shield` failures. |
| Parent new contracts | 0 passed, 15 failed on a disposable parent copy with C tests overlaid; expected red-on-parent evidence only. |
| Final `cron-mcp-repair-05` / `bash-1lapalya` | **FAILED / NOT_RUN for `test_restart_safe_worker.py`**: 300s timeout, process tree SIGKILLed. The two MCP files supplied 36 passes (32 + 4); the summary's `0 failed` does not make the command or cron file a pass. |

Final command, exactly as represented by its resolved argv/environment:

```bash
env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/var/tmp/c-physical-joins.1NMxtL/home HERMES_HOME=/var/tmp/c-physical-joins.1NMxtL/hermes HERMES_RUNTIME_DIR=/var/tmp/c-physical-joins.1NMxtL/runtime TMPDIR=/var/tmp/c-physical-joins.1NMxtL/tmp LANG=C.UTF-8 TZ=UTC HERMES_PYTHON=/home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python HERMES_TEST_FILE_RETRIES=0 PYTHONDONTWRITEBYTECODE=1 bash scripts/run_tests.sh -j 1 tests/cron/test_restart_safe_worker.py tests/tools/test_mcp_death_supervisor.py tests/tools/test_mcp_initial_connect_shutdown.py -x
```

Raw logs are under `evidence/logs/`; the final log is `evidence/logs/cron-mcp-repair-05.log`, SHA-256 `583e5708271eb658783d5e936555767c46ba1310d5d6c3cbec08e0daab2541b2`. The non-Git runner's `fatal: not a git repository` cache-probe message appears before test launch and is preserved, not hidden.

## Unfinished work and dependencies

- A has not integrated or checked the new calls in runner/startup/shutdown/DB/status/log ordering. No end-to-end STOP was run.
- The restart-safe cron timeout remains unresolved and unlocalized; the final partial output showed 12 dots but has no valid file result. No new repair is authorized by this handoff.
- The exact final 22-file delta has no complete integrated or broad rerun and no independent review.
- The broad A-owned clean-shutdown-marker `active_agents` list/`.items` failure is recorded but not parent-classified and was not edited by C.
- Windows named-pipe, real systemd/cgroup, native service/VM/runtime, real model/network/Telegram, production data, and guest physical proof are NOT_RUN.
- A must read `C-INTERFACES.md`, supply original monotonic D, stop housekeeping/watchers first, invoke and check every listed join, propagate `False` as non-clean, and join A-created MCP helper threads before DB/terminal release.
- B has no direct C API and no B file changed. B must preserve accepted-work ownership and actual handles so A can drain accepted work before C producer/DB finalization.
- After integration and a future admitted cron diagnosis, the exact integrated bytes require focused/broad offline reruns and original-Sol independent review. No candidate/release identity is issued here.
