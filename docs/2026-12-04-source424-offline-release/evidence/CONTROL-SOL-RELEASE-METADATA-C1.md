# Original Sol — actual offline release metadata C1

CONTROL `KIMI-SOL-RELEASE-METADATA-20261204-C1`, shared task `KIMI-OR8-SOL-ARCHITECTURE-20261202`, attempt 1, epoch 5. EF already confirmed applies. This is concrete build-input implementation, not a new architecture or operational admission.

## Exact accepted inputs

- Reviewed native source `/home/jericho/.cache/FRW-RELEASE-CANDIDATE-BUILD-1204.wibOcy/candidate/hermes-agent`, content SHA `2c29078ae35eb3aa89df8ed34a6c064d0dd9d16a1eaaece5568cf1c3e85874fc`; 18006 files + 1225 dirs after only documented generated-artifact exclusions.
- Pre-stamp receipt `/home/jericho/.cache/FRW-RELEASE-CANDIDATE-BUILD-1204.wibOcy/NATIVE-CANDIDATE-RECEIPT.json`, SHA `25dfb9dfcbf368b0b0bb87bb4639c9cf5e9a6cd38b788bd43c45bf79294b8205`, identity scope `REVIEWED_SOURCE_BEFORE_BUILD_STAMP`.
- Independent native review `/home/jericho/.cache/FRW-INDEPENDENT-INTEGRATED-NATIVE-REVIEW-1204.HC0hyb/REVIEW.json`, SHA `e8783a8bac9c60888e1ce96d992e5f772dff9e009d0b9b0f7c69892e45331971`, verdict `PASS_OFFLINE_INTEGRATED_NATIVE`.
- Parent→integrated diff SHA `e9038ccdef4cc2524486e9bcd309681d2a5a016f9002f7c97b7f99e337823868`.
- Accepted input index `/home/jericho/.cache/FRW-RELEASE-BUILD-INPUTS-1204.owT3v9/INPUT-INDEX.json`, SHA `340c26ab38ae3c07c65176925ebe0189b908af4b2d7bcd6fde665cb7abe1d773`. Follow its exact accepted project map/parent receipt/plugin/runtime paths.
- D2 product `/home/jericho/.cache/FRW-RELEASE-IMPLEMENTATION-1204.B55K4bH2/D2/product`, independent review SHA `2338fc8445bea963092f49559dcd769af04a3dbbf81de913a564637cfb7fcb72`, verdict `PASS_OFFLINE_PRODUCT_D2_ACCEPTED_SOURCE424`.

## Implement in your own new cache root

The reviewed source and all existing inputs are read-only. Make your own stamped native copy. Do not change the reviewed source, D2, B, accepted Source424 root or DEV. Kimi remains the single integrator for actual payload effects and final stamped candidate identity.

Produce actual raw members, with exact readback and SHA/mode:

1. `install-stamp.json` inside your stamped native copy, using existing native `scripts/write_install_stamp.py` / D2 `friday_native.install_stamp` conventions. Explicitly preserve truthful upstream parent + reviewed derived layer identity; no new Git commit. Avoid implicit host Git/env detection for unspecified fields. Record actual `builtAt` and all inputs. This is a build-time stamp, not installed/runtime proof.
2. `hermes-agent.source.json` as a truthful `friday.hermes-source.v1` source-only receipt for the reviewed candidate. Preserve parent provenance and append the exact integrated derived layer. Ensure its full current file map/count/lock selection describes your stamped source inputs, not stale parent bytes. Produce the derived lock/selection document you use. No new commit claim, dependencies_installed/services_started=false.
3. `metadata/runtime-lock.json`: actual build-time lock joining accepted CPython 3.14.7+20260901, SQLite 3.53.1, accepted 66+4 dependency inventory and their exact paths/SHA. Do not claim live runtime compatibility/admission beyond accepted evidence.
4. `metadata/data-format.json` for the selected empty synthetic/test-only FRW-OR8-QUAL fresh case, using existing `product_metadata.validate_release_data_format`. No historical user data, migration/P0/P1 or real production facts. Declaration is not target qualification or grant.

Use only existing primitives and stdlib; do not create a new product subsystem or modify product/native source code. Run focused semantic/readback checks sufficient for these raw members. Return `RELEASE-METADATA-RESULT.json`, all raw member paths/SHA/modes, exact commands/logs, unresolved semantic facts and your stamped native tree path. Do not issue final candidate identity, release ID/allocation, payload, grants or operational admission; do not run actual assembly, native/Gateway/service, VM/systemd, model/network, install/START/STOP, production SQLite or Git.

Kimi will compute the final stamped candidate identity and assemble the actual payload. A fresh non-author reviewer will independently verify your metadata and the resulting payload; you do not accept your own implementation. Send normal RESULT with `reply_to` this CONTROL and marker `release_metadata`.
