# Transport note — cross-critique C1 → C2

Initial independent positions were successfully returned by original Astra and original Sol and were read by exact paths/SHA. No issue with those result bytes.

The first cross-critique assignments used peer kind `REVIEW` with event IDs `KIMI-ASTRA-DSH-CROSS-CRITIQUE-20261204-C1` and `KIMI-SOL-DSH-CROSS-CRITIQUE-20261204-C1`. They produced queue/message files but no `started` event and no result. They are not treated as completed work.

Read-only diagnosis of `/home/jericho/.jericho/runtime/friday-kimi-peer-wake.py:27-40` established that ordinary new assignments are accepted only for kinds `TASK` and `CONTROL`; `REVIEW` is accepted only for the historic OR1 prefix/path. This is a routing compatibility condition, not a policy denial and not a work refusal.

The same unchanged assignment files were then delivered as `CONTROL`:

- `KIMI-ASTRA-DSH-CROSS-CRITIQUE-20261204-C2`, envelope SHA-256 `bfcd44e96206f6d4ddac44a8ff2cae3d8cb07fdbbc2fa9ffca6a3a84765381e1`, reply-to C1.
- `KIMI-SOL-DSH-CROSS-CRITIQUE-20261204-C2`, envelope SHA-256 `77cf6c83d16653858116fb191073f6212e0d409cd50ccac87a46ac7ec763e002`, reply-to C1.

Wake journal at `2026-12-04T12:39:27+03:00` recorded actual `started` for both recipients. No duplicate review result is requested from C1; C1 remains an inert transport record. No service/configuration/source/product/DEV changes were made. Grok and DeepSeek were not used.
