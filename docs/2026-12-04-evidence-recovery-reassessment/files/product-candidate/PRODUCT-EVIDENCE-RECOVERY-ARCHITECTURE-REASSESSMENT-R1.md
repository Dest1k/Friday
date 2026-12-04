# FRIDAY — evidence/recovery architectural reassessment R1

**Status:** lead hypothesis for bounded original-Astra/original-Sol review; not accepted and not an implementation CONTROL.
**Scope:** architecture only. No C5/addendum, code, tests, live/VM/DEV/Gateway/native/integrated/RMQ/capture/restore/install. Four accepted components and all historical artifacts remain unchanged.
**Controlling input:** terminal C4 review SHA `4e39908c36a871641d90c937768f5df101619c8926e1f108b9ac494a51aacea3`; stop decision SHA `a7bdff543e0bf1a116addc6d38a25eb9eb8834ff5518e15322f6cd5b6e91ad5d`.

## 1. Why integration stopped converging

The accepted components each introduced a locally reasonable representation. Integration then treated those representations as independently authoritative and added crosswalks between them:

- installer journal, current/previous release projections and recovery `unresolved_journal_refs` separately represent the same release-reference occurrences;
- stopped-cut facts, observed store bindings, generation evidence, qualification-family membership and verification receipt separately reconstruct the same cut and release attribution;
- baseline/install/seed lifecycle events already exist, but a second interval-proof language was designed to restate their continuity;
- each added representation required its own schema, raw SHA wrapper, roster digest, ordering rule and detached join.

Consequently the verifier had to prove agreement between derived views, rather than verify primary facts once. The defect is not insufficient schema detail; it is multiple independently serialized sources of truth. More wrappers cannot repair that economically.

## 2. Required separation

### Mandatory operational/protective properties

1. Exact release bytes and logical user data remain distinct from physical local transaction identity and restored provenance.
2. P0 precedes first exposure/write; possible target writes require separate P1. No P0-over-P1 and no post-Source424-write code-only rollback.
3. Every original journal release reference remains classified; missing release information stays UNKNOWN and blocks dependent operations.
4. Restore authenticates the sealed selected point, its release/data declarations, full physical inventory and historical effects without access to the lost source.
5. Restore preserves UNKNOWN and never replays, acknowledges, resumes or activates automatically.
6. An independent verifier can validate exact bytes and issuer/reviewer provenance without trusting a producer summary.
7. The administrator uses the existing installer/lifecycle/recovery commands; no registry, collector, observer, framework or second service manager.

### Necessary primary evidence

- original release bytes, declaration and producer/independent-reviewer acceptance records;
- original append-only operation/lifecycle journal records;
- one new recovery-point record and exact archive member inventory, created at the stopped cut;
- one restore-provenance record for each restore;
- one verification result record for each actual verification event.

### Derived diagnostic views

OBSERVED/UNKNOWN counts, grouped current/previous/journal-referenced views, semantic projections, operator summaries and comparison tables. They are recomputed from primary records and are not independently sealed or joined as evidence.

### Implementation-generated requirements now removed

Parallel typed/unresolved journal partitions; `journal_partition_sha256`; duplicate `cut_facts` plus `observed_store_binding_evidence`; schema-wrapped copies of evidence already present in the archive; a fresh verification receipt that restates historical generation evidence; and synthetic baseline→seed→current interval-proof records when an ordinary clean STOP is available.

## 3. Single proposed evidence model

This is one replacement of the deferred integration wire, not an additional compatibility layer. Accepted G1/G2-normal APIs remain reusable internally; the stopped deferred wire is discarded rather than adapted.

### 3.1 Release evidence

The existing release family remains authoritative for release content and data-generation declarations. Producer and reviewer attestations remain distinct primary events. A recovery point references their exact archived members by `{role,path,sha256}` and carries no reformatted copy. Missing declaration/acceptance remains unqualified/UNKNOWN.

### 3.2 One occurrence roster closes joint.F1

The recovery-point record contains exactly one `journal_references[]` entry for every release-reference occurrence in the original immutable journal, in original journal order:

```text
{
  journal_event_sha256,
  reference_ordinal,
  selector={kind=CURRENT|PREVIOUS|JOURNAL_REFERENCED, source_entry_ref},
  resolution=OBSERVED{release_id,release_manifest_sha256,archive_member}
           | UNKNOWN{reason,evidence_sha256}
}
```

`(journal_event_sha256, reference_ordinal)` is occurrence identity. `source_entry_ref` retains the original payload role/path/raw SHA and fixed source slot/path/index where applicable. Ordinal uniqueness plus comparison against every original journal occurrence proves a 1:1 partition. OBSERVED and UNKNOWN use the same primary row; there is no second `unresolved_journal_refs[]` and no partition digest. Diagnostics may group these rows but cannot become evidence. Swapping two reason/evidence values changes their occurrence rows and fails exact verification.

### 3.3 One sealed cut record closes joint.F5

Each new recovery point has one schema-labeled `RecoveryPointRecord` published before its seal. It contains, directly and once:

```text
schema, recovery_point_id, operation_id, point_kind=P0|P1,
source_instance_id, source_release_binding,
cut_id, stopped_basis, writer_exclusion,
physical_inventory_sha256,
logical_cohorts[],
journal_references[],
release_evidence_members[],
parent_p0_point_ref (P1 only),
later_effects_and_unknown[],
archive_member_inventory[]
```

Each logical cohort binds its physical members and its release declaration generation by exact release-evidence member reference. `source_release_binding` is the original typed install receipt ref or attributed legacy evidence refs; no synthetic COMMITTED receipt is created. Legacy historical generation stays UNKNOWN unless an actually qualified declaration exists.

The archive contains the exact referenced original evidence members. `physical_inventory_sha256` and `archive_member_inventory[]` are the only member rosters; they cover raw custody and retrievability respectively, with no semantic duplicate. The seal covers the exact record bytes and archive digest. Detached verification reads this record and original evidence directly; it does not reconstruct a `VerifiedCut` from differently shaped projections.

`ProductVerificationReceipt`, when verification actually occurs, is a new minimal primary event: `{schema,verification_id,recovery_point_record_sha256,archive_sha256,verifier_identity,result,checked_at}`. It never re-attests generation or copies cut evidence. Its absence does not invalidate sealed evidence; a failed result blocks use.

### 3.4 Remove the seeded never-exposed branch, closing scenario.F2

For the concrete Core315→Source424 synthetic qualification, the baseline is fresh-installed, populated only by the admitted synthetic seed, then stopped through the already accepted ordinary lifecycle. P0 uses `stopped_basis=PROCESS_CLEAN_STOP` with actual writer exclusion. The existing original baseline/seed/stop journal is retained as history, but no `NeverExposedSourceProof`, closed interval records or cross-record continuity language is needed.

Fresh installation still requires the already accepted J0/J1 empty-scope evidence. That initial-placement check is not a reusable claim that later seeded data was never exposed. Any case that cannot obtain ordinary clean STOP/writer exclusion remains HOLD; it cannot select the removed shortcut.

### 3.5 Restore remains a new local genesis

The selected sealed point is verified before target effects. Restore writes exact payload/history into an empty target and emits one restore-provenance record joining source point, selected/later effects, new local install/current/locks/CAS and verification outcome. Old journals/receipts/CAS remain immutable history. No live permit, lock, PID or UNKNOWN settlement is imported.

## 4. Concrete change set if later approved

1. Replace only the unimplemented deferred Metadata G2/Recovery G3-G4 integration contract with the primary records above; do not patch C4 into C5.
2. Reuse accepted metadata declaration validation, canonical JSON, archive/PAX and raw-custody primitives, installer journal/locks/receipts and ordinary lifecycle STOP/permit handling.
3. Implement one producer/reader for `journal_references[]`, one recovery-point builder/verifier, and minimal verification/restore records in existing modules.
4. Use clean-STOP seeded baseline in the integrated scenario; delete the deferred never-exposed proof branch rather than maintaining two paths.
5. Tests focus on occurrence omission/duplicate/swap, missing original release evidence, corrupt inventory, stale parent P0, UNKNOWN preservation and no-replay. No new test framework or general validator layer.

No accepted code changes are authorized by this document. Historical formats are not migrated or rewritten; the new records apply only to newly admitted product recovery points.

## 5. Complexity and acceptance path

Expected result: three primary new record types total (`RecoveryPointRecord`, minimal verification result, restore provenance), versus the stopped family of parallel wrappers/projections/proofs. No new executable component. Existing four products remain the only runtime components.

Critical path after owner review:

1. Independent architecture decision on this exact proposal: PASS or STOP; no automatic correction series.
2. If accepted, one bounded offline implementation CONTROL for exact schemas and existing-module deltas.
3. Focused synthetic tests and non-author code review; unchanged accepted suites are rerun only as integration regression, not requalification.
4. Issue exact synthetic release evidence and independently review RMQ before qualified MIGRATE; these remain separate existing prerequisites.
5. Prepare exact clean-STOP Core315→Source424 integrated/recovery CONTROL and independent review, then obtain owner execution admission.
6. Execute admitted P0/update/P1/fresh-filesystem restore/readback/no-replay/Off case, obtain independent execution PASS, then separately seek DEV install/acceptance admission.

Any requirement for a second durable representation of the same fact, a parallel observer/collector or another crosswalk is a design rejection, not a request for another layer.

## 6. Review question

Is this replacement internally sufficient for F1/F5/F2 and the mandatory properties, with no hidden second source of truth? If exact primary evidence is still missing, identify the fact and issuer rather than adding a wrapper. If it cannot be made minimal within these existing components, return STOP.
