# FRIDAY — minimum product operational architecture R1

**Status:** proposed integration; all component prerequisites are accepted in bounded scopes, integrated independent acceptance pending.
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

### Four identities

1. **Release content identity:** opaque release ID + final artifact manifest + source/native/project/variant/runtime/declaration provenance.
2. **Logical data identity:** observed same-cut cohorts/format/effects and exact release-owned generation/compatibility declarations.
3. **Live physical transaction identity:** current local objects, held descriptors/locks, parent/inode observations, fresh non-null CAS and operation journal for this installation/attempt.
4. **Restored provenance:** source point/cut/effects plus a new restore/install/genesis identity and fresh non-null local current/locks/CAS. Historical CAS/receipts remain immutable evidence. New and old CAS are not compared as a restore proof.

## 4. Ordinary component interfaces

### Installer → lifecycle: quiesce

Input is exact instance/unit/home/source release binding, op/attempt, permitted manager scope and an opaque held-coordination context. Lifecycle returns either a typed `STOPPED_FENCED` with current/source identity, absent permit, clean source-instance stop, settled jobs/hooks, writer exclusion and issuer evidence, or an unqualified/UNKNOWN outcome. It does not receive a future target receipt at this stage.

### Installer + lifecycle → recovery: source P0/IC2

Before any H/data effect, installer supplies a **pre-effect source binding** under its already held locks:

- exact source instance/H/current release or separately attributed legacy binding;
- current native/project/variant/runtime and local legacy evidence as applicable;
- non-null current/binding/root/lock observations and fresh source CAS;
- `STOPPED_FENCED`, boot/manager epoch and complete writer roster;
- selected source `cut_id`, complete layout/absence inventory and allowed read-only copy scope.

Recovery verifies/copies/seals P0 within this same coordination context. It does not acquire a second exclusive flock on locks already held by the coordinator and does not release/reacquire the installer fence. Read-only observations may use additional shared/read descriptors only where compatible with the accepted lock contract. Loss of continuity is HOLD, not a serialized-JSON substitute for a held lock.

IC2 receives exact `{source_release_id, source_manifest_sha256, source_declaration_sha256, target_release_id, target_manifest_sha256, target_declaration_sha256, source_cut_id, p0_id, operation}` plus observed cohort/effect evidence. Its ALLOW binds this tuple; matching native/project/variant pins alone are insufficient. UNKNOWN/MISMATCH/missing declaration blocks before exposure/write.

For first legacy→release handoff, source identity comes from real legacy install/source/marker evidence under a separately accepted writer handoff. No new target receipt or historical generation is invented to make P0 possible.

### Installer → recovery/lifecycle: post-placement target evidence

Only after physical placement and full active+retained verification does installer publish the typed target instance receipt and commit seal. Those artifacts join target instance/op/manifest/cut, P0/IC2 or fresh-empty admission, active/retained roster, durability and previous journal tip.

- Recovery uses source evidence for P0 and target receipt+seal only for later P1/subsequent custody.
- Return-to-service lifecycle receives exact target receipt+seal, fresh physical readback, recovery/meta gates and durable `target_write_possible` latch, with permit still absent.
- Restored genesis is a separate recovery contract and is never substituted for either source or target receipt above.

## 5. First-effect journal and terminal commit — mandatory integration correction

The existing protected J journal is opened before **any** associated filesystem effect, including creation of H, H/plugins parents, staging/retire names or candidate directories. Its durable attempt record is fsynced and read back before the first effect and contains:

- exact instance/op/attempt/boot/epoch, branch `FRESH_INSTALL | EXISTING_UPGRADE`, source/target IDs/manifests and bounded deadline;
- exact initial presence/absence roster of every managed endpoint/parent and expected local historical objects;
- lock/owner identities and continuous writer-fence/lifecycle evidence;
- source cut/P0/IC2 tuple or explicit fresh-empty admission;
- complete allowed write set, staging/retire/live names, permitted metadata deltas and terminal receipt/seal scope.

Every effect class has a named durable boundary:

```text
intent -> owned effect -> file/directory fsync -> exact readback -> journal phase append/fsync
```

This applies to parent creation, candidate staging, old→retire, candidate→live, adjacent source receipt placement and local receipt/seal publication. Compare-before-each-effect uses held parents/locks and applicable fresh CAS; expected parent metadata deltas are explicit, not ignored as drift.

A fresh process may only read/reconcile an interrupted phase. An EMPTY admission cannot be reused when J has an unresolved attempt or the initial presence/absence roster changed. Missing intent plus unexpected objects is FOREIGN/UNKNOWN, never automatic cleanup or replay.

The local instance receipt is written to a same-filesystem owned temporary member, fsynced, published no-replace, parent-fsynced and read back by exact bytes/scope. Its publication and journal readback are durable before seal creation. The terminal commit seal binds receipt raw SHA, instance/op/manifest/cut and verified journal tip, and is published/read back with the same durability rule. `FILE_COMMITTED` requires seal plus complete active+retained physical inventory; a receipt or seal alone is insufficient.

Focused offline tests must cut immediately before the first rename, between local-receipt publication and seal, and after seal before final readback. All produce deterministic read-only reconciliation without replay.

## 6. Administrative flows

### Fresh install

Under stable locks, prove the declared managed/data scope EMPTY and non-exposed, with no previous writer/permit/conflicting history. An explicit empty-cohort admission binds from-absence, target/instance/attempt and first-placement rights. No predecessor/P0/generation is fabricated. First-effect journal still precedes every H/stage object. Permit remains absent until committed target evidence and a separate return decision.

### Existing-data update

1. Freeze competing administration, take stable admission/writer coordination and record intent.
2. Remove/fsync/read back start permit; settle already activating jobs, then issue at most one admitted stop when required.
3. Require `STOPPED_FENCED`, pre-effect source binding and continuous writer exclusion.
4. Complete and independently check P0 plus exact IC2 ALLOW before any stage/exposure/data write.
5. Run journaled whole-role transitions, preserve stable data and historical markers, verify active+retained composition and publish receipt/seal.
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
- No durable first-effect intent → no filesystem effect.
- Lost lock/fence/writer continuity, unexpected parent/object or stale CAS → HOLD_UNKNOWN, never replay.
- Missing/unsealed/mixed receipt/current/retained state → no FILE_COMMITTED.
- Possible Source424 write → separate P1/raw custody, no P0-over-P1 and no code-only Core315 rollback/start.
- Lost lifecycle response → preserve request UNKNOWN, read-only reconcile, no blind retry even when later current health is READY.
- Restored provenance incomplete/divergent → `start_eligible=false`; no automatic activation.
- OR7 prototype and all historical receipts/journals/CAS/HOLDs remain unchanged.

## 10. Integrated independent-review questions

1. Do source P0/IC2 and post-placement target receipt now have distinct, temporally possible inputs without circular dependency?
2. Can recovery operate under the coordinator's held lock context without release/reacquire or a conflicting second flock?
3. Does durable J intent precede every H/stage/retire effect, including fresh install, and make interruption/reuse of EMPTY fail closed?
4. Are local receipt and terminal seal separately durable/read back and joined before FILE_COMMITTED?
5. Are lifecycle quiesce and return-to-service inputs distinct, with ordinary current READY separate from historical RESPONSE_UNKNOWN and latch before permit?
6. Does IC2 ALLOW bind exact source/target releases+manifests+declarations+cut+P0+operation?
7. Are fresh install, legacy handoff, existing upgrade and restored genesis distinct without fabricated identity/generation?
8. Are Metadata G1 and Recovery G1 correctly isolated from deferred product integration and real operations?
9. Is the resulting admin surface minimal enough for ordinary operation, with no second installer/service manager/backup framework?
10. Are P0/P1, UNKNOWN/no-replay, post-write rollback ban and every live/install/restore admission preserved?
