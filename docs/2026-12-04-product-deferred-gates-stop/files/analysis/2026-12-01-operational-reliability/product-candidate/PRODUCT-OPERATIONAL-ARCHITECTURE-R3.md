# FRIDAY — minimum product operational architecture R1

**Status:** proposed R3 focused integration correction after R2 external HOLD; independent R3 review pending.
**Supersession:** R2 SHA `e26c3280d8895e0ec01c7480975d03998cbe17ecdccdb225decab522c65cb355` and original-Sol HOLD `b179de1aaadd54899a668f1d67260c2c37a9905927b1bea385abf71b332177b5` remain immutable history. R1 SHA `15da76956fde4023ee7461c39020d7a442a2b9f7702c74947882f1bb4f2f34a9` and its HOLD are also preserved. R3 replaces earlier integrations only for future implementation after a new PASS.
**Scope:** product architecture and bounded offline implementation planning only. No live/native/integrated execution, real backup/restore or installation authority. OR7 and historical evidence remain immutable. DeepSeek/Grok are not used.

## 1. Required outcome

One ordinary-admin product path must support verified release addition, fresh install, existing-data update, full stopped backup and fresh-filesystem restore without per-version installer branches or neural-team participation.

The design has four product components, not four new platforms:

1. Existing `scripts/friday_install.py` remains the sole installer dispatcher. A typed release lane is recognized before legacy spec decoding/Budget. Missing release-store/whole-role transaction logic may live in import-only `scripts/friday_release.py`; no second CLI/bootstrap/start/stop.
2. Product-specific recovery has exactly `backup`, `verify`, `restore`, `readback`. It is not a generic backup service, backend API, scheduler or cloud/archive framework.
3. Ordinary lifecycle uses stock user systemd, a correctly declared `Type=notify` unit and persistent positive `AssertPathExists` start permit outside code/data restore targets. No replacement service manager, monitor or old B8 causal/debug proof.
4. Metadata is produced by release/install/backup operations. Release declarations and ordinary stopped-backup descriptors replace the dependency on a nonexistent historical attestation; no collector/exporter/daemon.

## 2. Controlling component evidence

| Component | Exact subject | Independent status and use here |
| --- | --- | --- |
| Installer R2 | `PRODUCT-INSTALLER-ARCHITECTURE-R2.md`, SHA `9a6f76a02aec4be0080b2813a78a5eaf6d2565c452686caaa50801171ebd5d55` | Original-Sol review `d4cba7cac8daa46857e6ec8e8eb9f3616a9229b1043b28494a9dc5dfdf3a077c` retains two integration P1s. All explicitly passed subpoints are reused; §5–6 below are normative corrections, not an isolated installer R3. |
| Ordinary lifecycle R1 | `PRODUCT-LIFECYCLE-ARCHITECTURE-R1.md`, SHA `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823` | `PASS_ARCHITECTURE`, review `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`. Its current-instance health and request-UNKNOWN separation is controlling. Historical B8 HOLD is not cleared. |
| Metadata R2 | `PRODUCT-METADATA-ARCHITECTURE-R2.md`, SHA `c7bfa169f2fe3fc14057448c22c977a3a52b1fe602be82dfd73b91690283f390` | `PASS_ARCHITECTURE` for initial G1 only, review `51433ed72e799fb78a0e25ff26ef9378bbfbce75dcaba18a2a76694f479aa045`. G1 may be implemented independently; product-command integration is deferred. |
| Recovery R2 | `PRODUCT-RECOVERY-ARCHITECTURE-R2.md`, SHA `de332a6fcea100e84ca6a358648311fadcdfa67a952a21ec875e0dd4b92ba808` | `PASS_ARCHITECTURE` for initial G1 only, review `2c282361b636a9b48e269a37c404869231f8c1a93014f2e9c58a040cca8d34a3`. G1 may be implemented independently; G2–G4 require this integrated acceptance and exact field-level pins. |

This integration supersedes conflicting interface fragments of Installer R2 only after its own independent acceptance. Earlier component bytes/reviews remain historical and are not edited.

## 3. Filesystem, ownership and identity model

### Stable roots

- **H**: real stable Hermes home. Updated code occupies `H/hermes-agent`, managed children of `H/plugins`, and separately declared adjacent source-receipt roles. Stable global/profile/shared data, workspaces, caches and obligations are never replaced as a code bundle.
- **S**: protected versioned release store outside H. Release IDs are externally allocated product-scoped opaque IDs. The final manifest binds exact release metadata; detached admission binds ID plus final manifest SHA and provenance, avoiding digest cycles.
- **J**: protected installer state outside code/data restore targets: stable admission/writer locks, current local instance receipt, operation journal/seals, lifecycle start permit and bounded evidence. Service/data writers cannot modify S or J.
- **Recovery custody**: sealed product points outside H/S/J live targets. Historical restore evidence occupies its own namespace; fresh local installer state is not written into old journals.

Physical roots never overlap. Native-internal `install-stamp.json` travels within the verified native-tree rename. Adjacent `hermes-agent.source.json` is separate. Historical `FRIDAY-INSTALL.json` is retained as evidence and never adopted as the new typed instance receipt. Plugins update only declared managed children, not the whole plugins parent or unrelated plugins.

### Tagged legacy source-binding variant and staged formation

First legacy→release handoff uses one versioned `friday.product.legacy-source-binding.v1`, produced by the existing installer release-lane coordinator. It is not a COMMITTED install receipt and never rewrites `FRIDAY-INSTALL.json`.

**The final binding does not exist before copying.** After accepted writer handoff, STOP and acquisition of source writer locks, the coordinator first publishes an ex ante stopped source observation containing new `source_observation_id`, instance/H, op/attempt, `cut_id`, actual held non-null current/root/lock/CAS observations, `STOPPED_FENCED`, writer roster and the first same-cut readback digest. Recovery may begin protected copying only from this staged observation.

Before P0 seal, the coordinator performs the second same-cut readback and finalizes the canonical legacy binding with:

- the staged source observation and both same-cut readback digests;
- exact legacy native/source receipt, project/variant and runtime/unit evidence with real byte/identity pins, plus immutable legacy marker as evidence only;
- handoff ID and owner attribution;
- externally attributed exact historical release ID/artifact manifest when actually proven, otherwise explicit UNKNOWN and dependent IC2 HOLD;
- fresh non-null source current observation/binding, roots/locks/CAS under the continuously held context.

The binding contains no future observed-descriptor, payload/final manifest, archive or P0-seal digest. Recovery then stores its bytes as `metadata/legacy-source-binding.json` and binds its raw SHA into observed-format and final-manifest source joins without a cycle.

### Tagged normal|legacy wire — deferred G2 only

The following integrated wire extension applies to deferred product integration G2; it does **not** retrofit or invalidate accepted Metadata/Recovery G1 validators/code:

```text
source_binding = TYPED_INSTALL {
  runtime_install_receipt_sha256 = OBSERVED_SHA256,
  legacy_source_binding_sha256 = NOT_APPLICABLE
}
| LEGACY_SOURCE_BINDING {
  runtime_install_receipt_sha256 = NOT_APPLICABLE_LEGACY_SOURCE_BINDING,
  legacy_source_binding_sha256 = OBSERVED_SHA256,
  legacy_source_binding_member = metadata/legacy-source-binding.json
}
```

`metadata/observed-format.json` and Recovery final manifest must use the same tagged kind, raw binding SHA, member and `source_observation_id/cut_id`; typed-receipt absence alone is never evidence of legacy. The legacy member is present only in the legacy branch, and normal typed receipts use the original closed G1-compatible fields. Both consumers verify the binding bytes, two readbacks and same-cut joins before P0 seal. There is no reference from the binding to its future descriptor/final manifest.

For Metadata `evaluate_upgrade`, a deferred pure conversion supplies normalized source facts from this tagged wire. No synthetic COMMITTED receipt is emitted. `historical_generation_discovered=false` and historical value UNKNOWN/null remain valid mandatory provenance for `LEGACY_NEWLY_QUALIFIED_DECLARATION`; historical UNKNOWN itself is not a rejection.

ALLOW instead requires a current qualified source declaration, exact same-cut **observed current store generation bindings**, target declaration and an explicit qualified directional edge whose DECLARED source/target store endpoints match those current bindings and releases. Unknown/mismatched current generation, missing qualified declaration or missing edge remains HOLD. Incomplete marker/project/runtime evidence, null CAS/roots/locks, divergent two-readback cuts or treating the old marker itself as COMMITTED also reject before placement.

Focused synthetic cases must prove: (a) historical UNKNOWN with proven current qualified generations+edge can pass when every other gate holds; (b) the same historical UNKNOWN with unknown current generation or absent edge fails; (c) marker-as-COMMITTED, mixed wire kinds, wrong member/SHA, future-manifest reference and divergent staged/final readbacks fail.

### Four identities

1. **Release content identity:** opaque release ID + final artifact manifest + source/native/project/variant/runtime/declaration provenance.
2. **Logical data identity:** observed same-cut cohorts/format/effects and exact release-owned generation/compatibility declarations.
3. **Live physical transaction identity:** current local objects, held descriptors/locks, parent/inode observations, fresh non-null CAS and operation journal for this installation/attempt.
4. **Restored provenance:** source point/cut/effects plus a new restore/install/genesis identity and fresh non-null local current/locks/CAS. Historical CAS/receipts remain immutable evidence. New and old CAS are not compared as a restore proof.

## 4. Ordinary component interfaces

### Installer → lifecycle: quiesce

Input is exact instance/unit/home and raw pre-quiesce source identity evidence, op/attempt, permitted manager scope and an opaque held-admission context. It does not require the later post-STOP writer-lock observations or final legacy/P0 binding. Lifecycle returns either a typed `STOPPED_FENCED` with current/source identity, absent permit, clean source-instance stop, settled jobs/hooks, writer exclusion and issuer evidence, or an unqualified/UNKNOWN outcome. It does not receive a future target receipt at this stage.

### Installer + lifecycle → recovery: source P0/IC2

Before any H/data effect, installer supplies a **pre-effect source binding** under its already held locks:

- exact source instance/H/current release or separately attributed legacy binding;
- current native/project/variant/runtime and local legacy evidence as applicable;
- non-null current/binding/root/lock observations and fresh source CAS;
- `STOPPED_FENCED`, boot/manager epoch and complete writer roster;
- selected source `cut_id`, complete layout/absence inventory and allowed read-only copy scope.

Recovery verifies/copies/seals P0 within this same coordination context. **For an integrated installer update this paragraph normatively overrides Recovery R2's standalone lock-acquisition branch:** it does not acquire a second exclusive flock on locks already held by the coordinator and does not release/reacquire the installer fence. Read-only observations may use additional shared/read descriptors only where compatible with the accepted lock contract. Loss of continuity is HOLD, not a serialized-JSON substitute for a held lock.

A standalone ordinary backup instead uses its own admission: take stable admission before quiesce, settle/stop the source, then acquire the source writer locks in the accepted order only after their process owners have stopped. The same fence persists through copying, pre-seal non-null re-observation and any subsequent placement phase. Integrated and standalone modes produce the same typed custody evidence but never mix acquisition modes. Focused synthetic tests reject JSON-as-lock, loss of held context, reacquisition attempts and source-writer lock acquisition before STOP.

IC2 receives exact `{source_release_id, source_manifest_sha256, source_declaration_sha256, target_release_id, target_manifest_sha256, target_declaration_sha256, source_cut_id, p0_point, operation}` plus observed cohort/effect evidence. `p0_point` is the complete protected reference `{recovery_point_id, payload_manifest_sha256, manifest_sha256, archive_sha256, seal_sha256, cut_id}`; its accepted seal and same-cut observation are verified in the held context before ALLOW. Its ALLOW binds this tuple and the exact P0 bytes/descriptor, not merely a point label; matching native/project/variant pins alone are insufficient. UNKNOWN/MISMATCH/missing declaration or an incomplete P0 join blocks before exposure/write.

For first legacy→release handoff, source identity comes from real legacy install/source/marker evidence under a separately accepted writer handoff. No new target receipt or historical generation is invented to make P0 possible.

### Installer → recovery/lifecycle: post-placement target evidence

Only after physical placement and full active+retained verification does installer publish the typed target instance receipt and commit seal. Those artifacts join target instance/op/manifest/cut, P0/IC2 or fresh-empty admission, active/retained roster, durability and previous journal tip.

- Recovery uses source evidence for P0 and target receipt+seal only for later P1/subsequent custody.
- Return-to-service lifecycle receives exact target receipt+seal, fresh physical readback, recovery/meta gates and durable `target_write_possible` latch, with permit still absent.
- Restored genesis is a separate recovery contract and is never substituted for either source or target receipt above.

## 5. Two-phase operation journal and terminal completion — mandatory integration correction

One op/attempt uses one pre-existing protected J root and two distinct durable intent phases. Creating the J operation record is itself reconciled by the existing journal bootstrap; no H/stage effect is needed to bootstrap J.

### J0 — lifecycle intent before permit/STOP

Before permit unlink, STOP or any associated recovery-custody write, J0 `LIFECYCLE_INTENT` is published, fsynced and read back. It binds:

- exact instance/op/attempt/boot/epoch and bounded source clocks/deadline;
- pre-quiesce raw source/unit/service/permit preimages and expected source state, known lock-object identities and held admission, or fresh EMPTY stable-parent/admission evidence without requiring a nonexistent source current;
- conditional initial observations: non-null existing-source current/root/known lock facts and complete writer roster, or proven fresh absence of those source objects; no post-STOP writer-lock/final-binding fact is required in J0;
- allowed lifecycle and recovery-custody effects, with an explicitly **empty H/stage/retire write set**;
- lock/owner identities and the accepted integrated/standalone acquisition mode.

J0 covers permit removal, already-activating-job settlement, at most one admitted STOP, stopped/writer readbacks and protected P0 copying outside H. For an existing source, after STOP the coordinator acquires source writer locks in the accepted order and publishes an ex ante stopped source phase with `source_observation_id/cut_id`, actual held non-null current/root/lock/CAS observations, `STOPPED_FENCED` and the first same-cut readback digest; recovery copies only after this record. Typed installs join the existing runtime receipt, while legacy uses the staged observation described in §3 and finalizes its canonical binding only at the second pre-seal readback. For a fresh instance with no prior unit/permit/writer, J0 instead records proven EMPTY/non-exposed preflight and that no STOP/source current is applicable. Loss of permit/fence before J1 leaves a read-only interrupted J0; it never authorizes placement.

### J1 — pre-placement intent after admission

Only after STOPPED_FENCED plus exact P0 point/IC2 ALLOW, or the separate fresh-empty admission, J1 `PREPLACEMENT_INTENT` is published/fsynced/read back before the first H, parent, stage or retire effect. J1 references the terminal J0 phase and binds:

- branch `FRESH_INSTALL | EXISTING_UPGRADE`, source/target IDs/manifests/declarations and bounded deadline;
- exact source cut and full `p0_point`+accepted seal+IC2 tuple, or explicit fresh-empty admission;
- exact initial presence/absence roster of every managed endpoint/parent and expected local historical objects;
- held lock/owner identities and continuous writer-fence evidence;
- complete allowed write set, staging/retire/live names, permitted metadata deltas and terminal receipt/seal scope.

For fresh install J1 references J0 EMPTY preflight rather than inventing P0. An EMPTY admission cannot be reused when J has an unresolved attempt or the initial presence/absence roster changed. Missing intent plus unexpected objects is FOREIGN/UNKNOWN, never automatic cleanup or replay.

### Effects and terminal completion

Every effect class has a named durable boundary:

```text
intent -> owned effect -> file/directory fsync -> exact readback -> journal phase append/fsync
```

This applies to parent creation, candidate staging, old→retire, candidate→live, adjacent source receipt placement and local receipt/seal publication. Compare-before-each-effect uses held parents/locks and applicable fresh CAS; expected parent metadata deltas are explicit, not ignored as drift. A fresh process may only read/reconcile an interrupted phase.

The local instance receipt is written to a same-filesystem owned temporary member, fsynced, published no-replace, parent-fsynced and read back by exact bytes/scope. Its publication and journal readback are durable before seal creation. The terminal commit seal binds receipt raw SHA, instance/op/manifest/cut and verified journal tip, and is published no-replace with the same file+parent fsync/readback rule.

After seal parent fsync and exact seal+complete active+retained inventory readback, J writes `COMMIT_COMPLETE` binding receipt/seal/inventory and the **pre-completion seal-readback journal tip**, never its own hash. After append/fsync, the completion record's computed SHA becomes the new terminal J tip and is independently read back. `FILE_COMMITTED` requires that durable completion record and post-publication tip. A visible receipt/seal without proven parent durability, inventory join, terminal J completion or final-tip readback remains read-only HOLD, never PASS.

Focused offline tests must cut before the first rename, between local-receipt publication and seal, after seal before parent fsync, before terminal J completion, immediately after permit removal before J1, and after seal before final readback. All produce deterministic read-only reconciliation without replay.

## 6. Administrative flows

### Fresh install

Under stable locks, prove the declared managed/data scope EMPTY and non-exposed, with no previous writer/permit/conflicting history. An explicit empty-cohort admission binds from-absence, target/instance/attempt and first-placement rights. No predecessor/P0/generation is fabricated. Durable J0 EMPTY preflight precedes lifecycle/custody effects and durable J1 empty admission precedes every H/stage object. Permit remains absent until committed target evidence and a separate return decision.

### Existing-data update

1. Freeze competing administration, take stable admission/writer coordination and publish durable J0 lifecycle intent before permit removal, STOP or recovery-custody writes.
2. Remove/fsync/read back start permit; settle already activating jobs, then issue at most one admitted stop when required.
3. Require `STOPPED_FENCED`, pre-effect source binding and continuous writer exclusion.
4. Complete and independently check P0 plus exact IC2 ALLOW before any stage/exposure/data write.
5. Publish durable J1 pre-placement intent with the exact P0 point/IC2 admission, then run journaled whole-role transitions, preserve stable data and historical markers, verify active+retained composition and publish receipt/seal plus terminal COMMIT_COMPLETE.
6. Keep permit absent at `FILE_COMMITTED`; separately decide return. Record `target_write_possible` before permit publication or any other target-writer boundary.
7. Ordinary READY uses current manager/process/release/product health. Original `START_RESPONSE_UNKNOWN` remains distinct and never licenses a second dispatch.

### Restore after filesystem loss

Recovery verifies a sealed point and typed effect admission, restores only into an empty non-exposed target, and creates new local install/genesis/current/locks/CAS with `previous=null`. Old previous/current/journals/locks/CAS are byte-preserved history, not a live rollback edge. One canonical `metadata/restore-provenance.json` is authoritative; optional export is byte-identical and checked against actual genesis. No permit/enablement/PID/socket/held lock is imported as live authority. No automatic START, ACK, resume or redelivery occurs.

## 7. Metadata and backup acquisition

Release-owned `data-format.json` declares format/generation/directional compatibility with exact commit/receipt/artifact lineage and positive producer+independent-reviewer acceptance. Legacy Core315/Source424 may receive only new qualified declarations with historical generation explicitly UNKNOWN; no old numeric value is invented.

Current observed metadata is a byproduct of the same stopped product backup used for recovery. One `cut_id` binds global/profile/shared session/route/delivery stores, WAL/SHM/sidecars, cache/workspace/effect classes and install receipt refs. Before such a separately admitted cut, current deployment/cohort compatibility remains UNKNOWN and dependent upgrade is HOLD. No standalone metadata sweep or maintenance cycle is added.

## 8. Bounded offline implementation sequence

### Already independently accepted: Metadata G1

One stdlib import-safe `scripts/product_metadata.py`, `tests/test_product_metadata.py` and DRAFT credential-free legacy inputs. No raw attestation/receipt/restore validators, product integration, generation assignment or runtime claims. Separate non-author code review is required after author tests.

### Recovery G1 — only after Recovery R2 PASS

Recovery-owned format only in `scripts/friday_recovery_format.py` and `tests/test_product_recovery_format.py`: strict closed JSON, unique point/operation IDs, inventory/absence classes, acyclic manifests/seal, bounded PAX creation/full member verification and corruption refusals. No restore/genesis/SQLite/valid P0/P1 claim. Later G2–G4 require exact integrated pins and remain synthetic tmp_path only.

### Installer/lifecycle — only after this integrated architecture PASS

- bounded typed release-lane delta in existing `scripts/friday_install.py`;
- import-only `scripts/friday_release.py` if the accepted implementation boundary still requires it;
- focused `tests/test_friday_release.py` plus preserved existing installer/recovery/boundary suites;
- lifecycle unit template and pure normalization/permit/state tests under the accepted ordinary lifecycle implementation plan, without manager contact;
- synthetic file-only fresh/upgrade/journal/CAS/receipt/seal/lock-handoff/fault tests, no installed tree, product runtime or real installation.

No implementation package adds a parallel CLI, adapter family, observer/collector, metadata daemon, backup backend framework or qualification subsystem. Real systemd/Gateway/VM cases, current stopped backup, real restore and installation each need separate exact admissions and independent execution review.

## 9. Fail-closed invariants

- No P0/IC2 for existing data → no H/data effect.
- No durable J0 lifecycle intent before permit/STOP/custody effects → no lifecycle/recovery effect; no durable J1 pre-placement intent → no H/stage/retire effect.
- Lost lock/fence/writer continuity, unexpected parent/object or stale CAS → HOLD_UNKNOWN, never replay.
- Missing/unsealed/mixed receipt/current/retained state or absent durable COMMIT_COMPLETE → no FILE_COMMITTED.
- Possible Source424 write → separate P1/raw custody, no P0-over-P1 and no code-only Core315 rollback/start.
- Lost lifecycle response → preserve request UNKNOWN, read-only reconcile, no blind retry even when later current health is READY.
- Restored provenance incomplete/divergent → `start_eligible=false`; no automatic activation.
- OR7 prototype and all historical receipts/journals/CAS/HOLDs remain unchanged.

## 10. Integrated independent-review questions

1. Do staged pre-copy source observation and final pre-seal legacy binding have temporally possible inputs, with tagged normal|legacy wire joins and pure conversion without fake COMMITTED or future-manifest digest cycles?
2. Can integrated recovery operate under the coordinator's held context without release/reacquire or a conflicting second flock, while standalone backup takes stable admission before quiesce and source writer locks only after STOP?
3. Do durable J0 and J1 intents precede their respective lifecycle/custody and H/stage/retire effects without a pre-quiesce/pre-placement cycle, and make interruption/reuse of EMPTY fail closed?
4. Are local receipt and terminal seal separately durable/read back, and is durable COMMIT_COMPLETE after seal parent-fsync+full inventory required before FILE_COMMITTED?
5. Are lifecycle quiesce and return-to-service inputs distinct, with ordinary current READY separate from historical RESPONSE_UNKNOWN and latch before permit?
6. Does IC2 ALLOW bind exact source/target releases+manifests+declarations+cut+operation and the complete P0 point reference including payload/final manifest/archive/seal verified in the held context?
7. Are fresh install, legacy handoff, existing upgrade and restored genesis distinct, with historical UNKNOWN preserved but current qualified store generations+edge required for ALLOW and no fabricated identity/generation?
8. Are Metadata G1 and Recovery G1 correctly isolated from deferred product integration and real operations?
9. Is the resulting admin surface minimal enough for ordinary operation, with no second installer/service manager/backup framework?
10. Are P0/P1, UNKNOWN/no-replay, post-write rollback ban and every live/install/restore admission preserved?
