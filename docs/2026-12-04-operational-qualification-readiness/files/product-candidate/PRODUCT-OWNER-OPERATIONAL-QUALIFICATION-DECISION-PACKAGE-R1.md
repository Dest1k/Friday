# Owner decision package — synthetic operational qualification / STOP-TRUST

**Status:** prepared decision content only; no raw authorization, deployment custody, grant, window or effect is issued. Every UNBOUND value must be filled from actual protected evidence before the corresponding exact CONTROL review. This document must never be signed as one blanket approval.

## 1. Common scope and roles

- Scope: `SYNTHETIC_FRW_OR8_QUAL_ONLY`; existing VM `FRW-OR8-QUAL`, ID `f92beedc-fd24-4309-9ba9-f7be9f5a20b2`. DEV, production, standing trust and real user data are excluded.
- Issuer: owner identity ref and raw owner authorization SHA — **UNBOUND**.
- Protected deployment/custody: actual root identity/deployment SHA and protected custody policy — **UNBOUND**. Filesystem mode, UID 0 or a transport envelope alone is not authority.
- Operator: existing synthetic VM operator, exact identity ref and actual UID/GID — **UNBOUND** until execution-context readback.
- Producer: original Astra for ordinary product build/payload and declaration subjects, except any subject she did not produce; exact subject/producer binding required.
- Independent reviewer: original Sol only where he is not issuer/producer/author of the exact subject. Sol-authored lifecycle/unit/hook subjects require a separately named non-author reviewer in the exact CONTROL. Kimi coordinates but cannot independently approve Kimi-authored integration.
- Every reviewer attestation binds raw subject/build/declaration/provenance/payload and resolved identity; no reviewer role is inherited between phases.

Common phase fields: exact phase/op/attempt/instance/request SHA, issuer/operator/deployment, boot/manager epoch, roots/unit/writer/custody roster, allowed writes/effects/dispatch count, issued/expiry/hard-end clocks, evidence retention, cleanup/Off and exact independently reviewed CONTROL SHA.

## 2. Separate owner decisions

| Decision | Exact scope if later approved | Explicitly not granted |
|---|---|---|
| **D0 — one-shot roster** | Approve only the resolved issuer/operator/producer/reviewer identities and protected custody for named synthetic subjects. Raw roster SHA and subject list must be attached. | No release placement, service action, window, standing trust or phase effect. |
| **D1 — Core315 release-add** | `ADD_ARTIFACT` for exact Core315 v2 manifest/admission/build→payload and independently accepted family; store+journal only under one op/attempt. | H/data placement, START, Source424, RMQ or DEV. |
| **D2 — Baseline Materialization** | Exact B1 result: `PLACE_EMPTY`, protected config/unit materialization/load with permit absent, fresh typed receipt/seal/COMMIT_COMPLETE, one admitted data-only seed and detached readback. Separate absolute window/resources. | Core315 START/STOP, P0/P1, Source424 exposure, enablement or future F2 credit. |
| **D3 — F2 Activation/Clean STOP** | Exact B1 result and independently accepted effective unit/hook map; one permit, at most one START and one separately journaled STOP, zero external/network/model/new delivery/ACK/resume/obligation effects, continuous custody to the named terminal/handoff. | Retry, P0, integrated update, DEV or clean credit after forced/unknown shutdown. |
| **D4 — native RMQ** | Exact pre-final `rmq_subject_sha256`, not a future final manifest; separately granted RQ0, INITIAL, STOP/Q1, settled fixed gate/RQ2 and STOP/Q2 with predeclared reader/effect boundaries. Independent subject review and exact absolute window required. | Product install/update, final family authority, DEV, generated current/historical generation or third START. |
| **D5 — Integrated/Recovery** | Exact qualified Core315/Source424 pair and B typed stopped source; a distinct Source424 `ADD_ARTIFACT` op/attempt limited to store+journal before any H/stage/retire/data exposure; separately granted P0, placement, INITIAL return, P1 after any possible target write, fresh-filesystem restore/readback/no-replay, evidence export, owned cleanup and verified Off. | DEV legacy attribution/install, automatic AFTER_P1, code-only rollback or replay. |
| **D6 — DEV** | Not covered by this package. Requires actual legacy handoff/data custody, independent integrated PASS and separate exact install/acceptance CONTROLs. | Any current DEV effect. |

D5 completion requires owned cleanup and positive host readback `State=Off/MemoryAssigned=0`. If Off is not admitted or not verified, the actual terminal state is recorded and the result remains HOLD/no complete operational PASS; a poweroff command alone is insufficient.

## 3. Required owner inputs at the readiness point

1. Approve or reject D0 role/custody roster by exact raw SHA; provide the protected issuer/deployment evidence, not merely a typed name in chat.
2. For each subsequent phase separately, approve the exact reviewed CONTROL SHA, operator, absolute start/end, resource pin and retention/effect ceiling. Roster approval cannot be reused as phase approval.
3. Confirm every subject-specific reviewer substitution where Sol is an author; reviewer independence is part of the exact grant.
4. Select practical VM resources after fresh host readback. 4 vCPU/dynamic RAM max 4 GiB is a ceiling, not a default or current configuration; VM remains Off when unused.
5. Preserve UNKNOWN/no-replay/P0/P1 and separate DEV decisions regardless of approval of any earlier phase.

## 4. Current readiness

D0–D5 are **not yet approval candidates**: exact A/B/C product bytes, reviews, protected deployment and execution geometry remain UNBOUND. This package consolidates the decisions so the owner need not arbitrate routine engineering steps. Kimi will present the exact subjects and separate CONTROL SHAs only after the offline candidate and independent reviews are complete. No owner action is requested by this draft itself.
