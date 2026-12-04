# F5 primary facts / F2 admission prerequisites — consolidated result

**Status:** consolidated fact/acquisition result; original-Sol confirmed six F5 areas and left one P1 in the author matrix real-procedure wording. The mandatory P1/STOP-TRUST clarification below is preserved without an author-matrix R2 or implementation PASS. F2 admission prerequisites remain HOLD. No implementation or execution authority.
**Primary author result:** Astra `F5-FACT-SOURCE-MATRIX.json`, SHA `e7910a9e930df6c871e765401066e9dc7bfa1c760c3d48624e59fc1b4e87a09b`.
**F5 independent review:** Sol `F5-FACT-SOURCE-REVIEW.json`, SHA `a2662f57c4a1b4b0cc9695fb6a41781c658148441b0e3e9e69110164611011d0`, overall `HOLD`; Q1–Q5 and Q7 PASS, Q6 P1 HOLD.
**F2 independent review:** Sol `F2-PREREQUISITES-REVIEW.json`, SHA `85be6c82c39f9b8d7fcb82389a5f65687995ce1e9dba7aac41c36402715451a9`, verdict `HOLD`.
**Scope:** concrete facts, existing/missing sources and lawful acquisition only. No general architecture reassessment, C5, evidence wrappers or new collector/exporter/manager.

## 1. Bottom line

F5 current-format readback is **conditionally feasible**, but is not executable as a supported product path today. Historical legacy generation remains UNKNOWN. Current compatibility and historical origin are separate questions:

- current compatibility requires a complete observed physical roster, one authenticated stopped cut, direct per-store measurements, positive installed-source attribution and an independently qualified directional endpoint/edge;
- MIGRATE additionally requires actual before→after transform/effect proof and independent RMQ/no-repeat evidence;
- after **any possible target write**, including a WRITE/no-migration edge, separate protected P1 and later-effect/UNKNOWN reconciliation are mandatory;
- historical generation cannot be recovered from current SQLite bytes, file UUIDs, trigger text, ACKs or a newly issued declaration.

No durable per-store product-generation or transition migration-completion receipt was found in the reviewed native paths. The native `db_file_generation` is a random per-file UUID and derived `application_id`, used for file/WAL replacement safety (`hermes_state.py:1166-1206`), not a data-format/release generation. Schema 31 and FTS 3 occur in both Core315/Source424 and cannot discriminate the transition.

For the real installation, a unique format-class match without authentic installed-source attribution is **not product upgrade ALLOW**. If required legacy handoff/source attribution cannot be obtained, the result remains a measured format class plus STOP-GENERATION; no historical facts are invented.

## 2. Necessary fact → source → current availability

| Primary fact | Authoritative source / acquisition | Already present | Missing now |
|---|---|---|---|
| **ROSTER** | Effective protected deployment, installer/coordinator and actual store selectors. Resolve every home/profile/shared/optional role, aliases and each MAIN/WAL/SHM/JOURNAL/sidecar with explicit absence and identity/SHA. | Native path-resolution code and exact synthetic four-store fixture are available; raw inventory primitives are accepted in their scoped suites. | Actual same-cut physical roster for current installation; lazy/unopened profiles and optional writer applicability. |
| **CUT** | Existing installer J0, stock systemd/process settlement, Lifecycle observations and continuously held writer locks; staged and post-second readbacks under one instance/op/attempt/boot/cut. | Offline lifecycle classifier, permit/lock helpers and contracts exist. | Real current STOPPED_FENCED facts and continuous custody. A sentinel, old STOP or two JSON snapshots is not a held fence. |
| **BYTE_CUSTODY** | Recovery no-follow/no-atime protected copies of every member; immutable raw inventory/archive/readback. SQLite only on a separate disposable copy. | Accepted raw format/copy/retrievability and synthetic raw restore primitives. | Accepted G3/G4 physical generation producer/consumer for an actual cut. Current product route is not now-executable. |
| **MEASURED_FORMAT** | Fixed approved role-specific queries on scratch copies with a separately pinned reader; integrity, catalog/columns/indexes/triggers and role-specific semantics/effects. | Native source identifies measurable classes; synthetic fixture/oracle covers declared cases. | Actual per-physical measurements on one admitted current cut and coverage for uncovered shapes/roles/WAL cases. |
| **ATTRIBUTION_AND_DECLARATION** | Typed install terminal or admitted legacy handoff joined to the cut; original product build/payload, release family, producer and independent-reviewer acceptance, exact measured endpoint and directional edge. | Accepted native/project/runtime source bytes and historical provenance inputs exist. | Product build→payload joins, issued qualified families/admissions, current installed-source attribution and measured-current binding. DRAFT declarations give no credit. |
| **TRANSFORM_EFFECTS** | Separate admitted native execution with exact P0/P1, pre/post store correspondence, actual writes/effects and obligations/ACK/receipt/resume/UNKNOWN conservation; RMQ Q0→Q1→Q2 for MIGRATE. | Source424 static completion contract and independently reviewed RMQ scenario exist. | RMQ execution, actual migration completion/P1 and no-repeat evidence. READY or source-code capability is not completion. A qualified WRITE/no-migration edge does not need a fake transform receipt. |

## 3. What must be measured per physical store

The fixed synthetic case contains four physical DBs: one root/global, two profile DBs and one shared DB. Route and delivery ledgers normally alias the root physical DB; they are logical roles, not extra fixture DBs.

| Store/role | Direct observations required | Important limit |
|---|---|---|
| **GLOBAL_SESSION** — root/launch/default `state.db` | Actual path/aliases and companions; catalog/columns/index/trigger; occurrence column and exact trigger class; UID/representative/dedup/order; applicable FTS/catalog health. | Schema31/FTS3 are equal across releases. Trigger or UUID does not prove all rows migrated or future START safe. |
| **PROFILE_SESSIONS_EACH** — every resolved `profiles/<name>/state.db` | Repeat the full global/session observations independently for each physical profile and prove required absence/nondefault paths. | One profile cannot represent all. Lazy/unopened profiles may retain another format; failed lookup must not silently select default. |
| **GATEWAY_ROUTE_LEDGER** — normally root physical alias | Route scope/key/entry/session ID, owner profile/origin class, route→owning session join, active/pending/suspended/resume state and relevant JSON mirror/import provenance. | A table created by common DDL is not necessarily the authoritative route. Missing row origin stays UNKNOWN. Managed reset counters are not release generations. |
| **GATEWAY_DELIVERY_LEDGER** — normally process-launch root alias | Obligation/session/platform/adapter/owner, states and attempts; managed ACK column presence vs actual bound ACK; delivered/uncertain/turn-owned UNKNOWN and inbound receipts separately. | Source424 can add nullable ACK without any ACK event. Counts/current state cannot reconstruct missing per-attempt history. Never resend to test. |
| **SHARED_HOSTED_ROOMS** — native `shared-state.db` | Actual root and all profile writers; hosted-room tables/index/trigger/integrity/FKs and admitted legacy-import class; predecessor/root relations and all companions. | SessionDB31/FTS markers are not expected here. Import markers/counts prove only their scoped import, not product generation or old content. |
| **Conditional cron/API roles** — `cron/deliveries.db`, `cron/executions.db`, `response_store.db` | Prove out-of-scope/absence for exact synthetic config, or bind applicability, writers, sidecars and approved role-specific projections in real deployment. | They have no SessionDB version/FTS marker. If enabled in reality but uncovered by an approved contract, preserve raw role and block current/upgrade claim. |

## 4. Existing product versus missing capability

**Available as inputs:** exact native/source/project/runtime bytes; native path and schema/migration implementations; credential-free synthetic fixture and fixed no-replay oracle; accepted Metadata G1 pure validators; Recovery raw manifests/PAX/copy/retrievability and scoped synthetic raw restore; ordinary lifecycle pure normalizer/permit helpers; static Source424 completion review and RMQ scenario review.

**Missing as supported current evidence:** actual product release build/family/trust issuance; current typed baseline or authenticated legacy handoff; accepted G3/G4 fixed semantic producer integrated with product commands; actual current stopped cut and per-store measurements; qualified declarations/edges; RMQ execution and actual P1/no-repeat where MIGRATE applies.

**Unobtainable even with a perfect copy:** historical generation/origin absent from all surviving records; individual historical delivery attempts never persisted as events. Current post-state and aggregate counters cannot recreate them. These limits are scoped to the reviewed paths/materials, not a universal claim about every possible external archive.

## 5. Ordinary acquisition method

This is a future supported recovery/readback procedure, not a command available today:

1. Under separate exact admission, resolve effective release/config/unit/manager/process, full writers/activators and physical store roster. Publish the already accepted J0 before permit/STOP/custody effects.
2. Obtain ordinary clean STOP or matching existing positive stopped evidence. Acquire and continuously hold writer exclusion; capture first non-null source/readback observations.
3. Copy all MAIN/WAL/SHM/JOURNAL/sidecars with no-follow/no-atime protected descriptors and before/open/after hashes. Preserve immutable custody bytes unchanged.
4. On a separate owned scratch copy with matching companion names, run only preapproved fixed role-specific queries with a pinned approved executable and read-only/query-only settings. Original DBs and frozen custody copies are never opened by SQLite. No checkpoint, VACUUM, repair, compaction, journal recovery, sidecar regeneration or replay.
5. Preserve raw results in custody; report only safe classes/counts/blinded digests, not user rows/account identifiers/content. If an intact WAL view cannot be checked without forbidden writes, preserve it and return HOLD.
6. While the original fence remains held, perform the second complete source readback and verify byte/identity/metadata stability. Independent verification of the selected point and lineage precedes dependent use.

The reader is environment-specific. Host SQLite 3.46.1 is only a historical synthetic-design pin; guest 3.45.1 is static fit only; locked product CPython/SQLite 3.53.1 is not automatically the Recovery executable. Pin the actual guest and real reader path/SHA/full version plus exact query contract before use.

## 6. Synthetic and real paths

### FRW-OR8-QUAL

Existing VM/staged native/project/runtime and fixture are sufficient starting inputs; no new external environment is required. Before readback, separately issue/qualify the product release and trust roster, create the typed fresh Core315 baseline/seed and prove installation-boundary stability. F2 requires matching genuine stopped evidence or a separately admitted Core315 START/clean STOP phase. RMQ is a separate native synthetic case and must pass independently before any qualified MIGRATE declaration; integrated/recovery comes afterward.

The accepted fixture excludes populated WAL, several occurrence edge cases and hosted-room transformations. These remain HOLD/uncovered, not silently generalized to the real deployment.

### Actual installation

Requires its own stopped maintenance/data-custody admission, actual operator/window/scope/retention, full effective writer/store inventory and independently accepted product readback route. Repeat the same copy-only fixed-query method for every real store; do not transfer synthetic counts or paths.

For legacy, preserve `historical_generation_discovered=false` and UNKNOWN/null. A new declaration can describe current-compatible format classes, not backdate history. Product update still needs authentic current installed-source attribution and a qualified endpoint/edge. If original/current handoff cannot positively attribute the source, no ALLOW. If a required real optional store or writer cannot be covered, no representative-only PASS.

**Independent P1 clarification to the author matrix:** after any possible Source424/target write, separate protected P1 and reconciled later effects/UNKNOWN are required regardless of WRITE versus MIGRATE. An unqualified cut permits only separately admitted raw custody and dependent HOLD. This requirement is carried into the consolidated result without reissuing the matrix or claiming independent PASS on revised bytes.

Before any real or synthetic effect, STOP-TRUST must be closed independently: a scope-limited owner issuer, actual protected deployment custody root, named operator, verifiable producer and independent reviewer, exact build/payload/declaration and raw release/phase-grant joins. Selecting an operator, window or retention period alone grants no issuer or phase authority.

## 7. F2 minimum admission prerequisites after independent review

Sol's exact F2 prerequisite review is `HOLD`; it does not authorize START, STOP or P0. The following are mandatory additions/clarifications to the lead prerequisite list:

1. **Durable one-shot rights:** protected INITIAL intent and target-write-possible latch before permit; verify loaded `AssertPathExists`, committed/current identity, no unresolved attempt/jobs and same-boot custody. Consume START right on possible dispatch. Publish/fsync/readback separate J0 with exact permit preimage before unlink/STOP/custody, then bind one STOP right after settled/idle and permit absence.
2. **Zero-effect minimal case:** no external send/network/model/dispatch and no new delivery attempts/ACK/resume/obligations. Only exact bounded local STARTUP/HEALTH/shutdown writes. If the effective Core315/config cannot prove this, NO START. `Restart=always`, pending jobs and manager reactivation must be closed by effective policy, not post-hoc NRestarts.
3. **Positive Core315 shutdown source:** before admission map exact effective unit/hooks and every child/writer to available manager/product records. Native Core315 renderer contains KillMode=mixed and ignored ExecStop/ExecStopPost; marker/cleanup helpers can return 0 despite unsuccessful stop or SIGKILL. Exact effective unit must not inherit ambiguous hooks. Actual planned STOP must prove original instance, successful required hooks/children/writers and no forced fallback; any forced signal loses clean credit.
4. **Protected config/seed:** protected install-time config and safe projection before terminal, exact relative seed roles/scopes/provenance and before/after hashes, then proof that config/source/project/receipt/seal/current/CAS/locks/unit remained unchanged. Bind oracle to exact roots/clocks and run semantic readback only on detached copies.
5. **Fence and time/resources:** continuous held fence to separately admitted P0 or exact reviewed custody handoff; no silent continuity after unlocking. Exact effect cutoffs/reserves for launch, STOP, handoff, evidence and separately admitted cleanup/Off under one hard_end. Choose minimum practically sufficient CPU/RAM/space after fresh host readback; 4 vCPU/max4 GiB is not an applied configuration.

No new manager/observer/collector/emulator is required by this review. If zero startup effects or positive shutdown cannot be proved with ordinary effective policy, F2 remains NO START/HOLD.

## 8. Operator decisions required

1. Close STOP-TRUST with exact trusted issuer/custody, producer and independent reviewer, build→payload and authorized release/phase grants; then issue/review the synthetic product family and approve Baseline Materialization separately.
2. After an exact effect-boundary/shutdown-source plan exists, review and approve one synthetic F2 activation CONTROL with zero external/replay effects, one-shot intents and absolute resources/window.
3. Approve bounded implementation of the already scoped product G3/G4 fixed readback only after separate design/implementation admission; pin each environment's SQLite reader. Nothing in this report implements it.
4. Admit and execute RMQ separately before qualified MIGRATE; retain STOP-MIGRATION-RETURN until independent PASS.
5. For real acquisition, choose the data-custody operator, exact roots/writers/scope/window/retention and legacy handoff/source evidence, plus the trusted issuer and raw phase grant above. Require protected P1/later-effect reconciliation after any possible target write, including WRITE. If authentic attribution or necessary store coverage cannot be supplied, retain STOP rather than request a substitute evidence layer.

## 9. Technical feasibility

- **Synthetic current-format readback:** conditionally feasible with existing OS/SQLite tools and the future accepted product readback seam; not now executable.
- **Legacy current compatibility:** feasible only with authentic current source attribution, complete measured store coverage and qualified directional edge. Historical generation can remain UNKNOWN throughout.
- **Historical origin/per-attempt reconstruction:** unobtainable from current bytes when the original events/records are absent.
- **F2 START/clean STOP:** conditionally possible with stock systemd and the accepted lifecycle shape, but currently HOLD and subject to the zero-effect and positive Core315 shutdown prerequisites above.

No product code, tests, VM/service/native/integrated/RMQ/capture/restore/install operations or real-data reads were performed. P0/P1, UNKNOWN/no-replay, post-Source424-write rollback ban, separate admissions and RELEASE FREEZE remain unchanged.
