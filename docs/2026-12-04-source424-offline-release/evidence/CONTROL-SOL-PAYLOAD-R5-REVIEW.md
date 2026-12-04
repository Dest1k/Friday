# Original Sol — payload R5 safe-name review

CONTROL `KIMI-SOL-PAYLOAD-R5-REVIEW-20261204-C1`, task `KIMI-OR8-SOL-ARCHITECTURE-20261202`, attempt 1, epoch 5. Kimi authored R5; you are non-author reviewer. EF confirmed applies.

Subject `/home/jericho/.cache/FRW-PAYLOAD-R5-1204.xyt9Vn` read-only. RESULT-R5.json SHA `df754d12c0df49fe48717b8974c867b5e288f979e2056ae514afa52a5f57559d`.

- R4 source `885c1f96833a80ad27ac9827f82f7a92648898b091cc460552aaeed7bb5b33bb` → R5 `4541a07f326010c6db4ea76f93c69eeff959592bf092c9586f4f34205654eca5`.
- R4 tests `740afded845fec2b7a42e77fbc090d45eb7e72c486c4250dd7f4378ea7aaa46f` → R5 `27e0e381742d2114679ee389787e361f8b7a8cbf96fa5f3380fc897c3f7a61b0`.
- R4→R5 diff SHA `70843e5f3d826390221c2e249a7cbcd083ad496f7cb7983ace53fe8c5e46b249`.
- Accepted R4 review SHA `f277def42eb39309b75fd9f3ab4b40676f397e520ad3be374fa3fe33bdd6b688`.

Actual native metadata review found three existing Source424 names rejected by the previous alphabet: `[email protected]`, `email = 615759+mkoistinen@users.noreply.github.com`, `{ID}+{username}@users.noreply.github.com`. R5 adds only space, braces and square brackets; `_member` still rejects empty/dot/slash/backslash/NUL. The new test assembles all three shapes and verifies bytes plus negative controls.

Independently verify the exact diff and run focused/full using `/home/jericho/jericho/.venv/bin/python`, fresh basetemp, bytecode/plugin cache disabled, no network/install. Author counts 45 and 133. Verdict `PASS_OFFLINE_PAYLOAD_ASSEMBLER_R5` or concrete HOLD with path/line/repro. No edits, actual payload, D2 merge, release/grants/runtime/DEV/VM/Git effects. New REVIEW.json/raw logs in your own root; send RESULT with reply_to this CONTROL and marker `payload_r5`.
