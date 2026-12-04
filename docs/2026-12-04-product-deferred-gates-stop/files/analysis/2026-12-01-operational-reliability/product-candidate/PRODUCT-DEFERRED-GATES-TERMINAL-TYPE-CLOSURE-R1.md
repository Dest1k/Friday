# Deferred gates — terminal type closure R1

**Статус:** последняя focused type closure после original-Sol C3 HOLD `55b7cd184b5283982906d1ba6d75d32bea443b36c1567151f436af47fd8fa6a1`; design only. Если следующий review не закрывает оставшиеся original findings — Architectural Simplicity STOP и blocker report, без нового цикла.

Controlling additions к final closure `fae5ec76b24ddc6743a5194466b122589b89da3c5a1a677aaf4d48598c69a309` и carrier `96d78c227ed8ef1f30eb3bccc2a055e88ebbf7db77b2555cf8d66b0e39d992bf`. Закрытые findings не расширяются.

## 1. Journal partition по occurrence, не по event/release

Каждая release-reference occurrence имеет closed identity:

```text
occurrence_id={
  journal_event_sha256,
  reference_slot=SOURCE|TARGET|LIST_ITEM,
  schema_path,                  # fixed closed JSON path внутри event
  list_index=null|nonnegative integer
}
```

- SOURCE/TARGET используют `list_index=null`; LIST_ITEM требует schema-defined list+exact index.
- Каждая occurrence классифицируется независимо и дедуплицируется по canonical occurrence_id, даже внутри одного J1 event.
- OBSERVED assignment содержит exact `{release_id,manifest_sha256,release_archive_root_id}` для этого slot. UNKNOWN assignment — closed unresolved item с reason/evidence; отсутствие source release ID не удаляет occurrence.
- `journal_partition_sha256=D_Product(PartitionObject)`:

```text
PartitionObject={
 schema:"friday.product.journal-release-partition.v1",
 occurrences[]={occurrence_id,journal_entry_ref,assignment}
}
```

`occurrences` отсортированы по `(journal_event_sha256,reference_slot,schema_path,list_index)`; verifier проверяет complete roster и exact selector+assignment каждой occurrence. Смешанный OBSERVED target+UNKNOWN source в одном event обязателен как positive partition/negative dependent-upgrade test.

## 2. Product-only object digest domain

Новые digests не вызывают G1 `canonical_safe_digest` с array root. Используется closed product-only функция:

```python
canonical_product_digest_object(value) -> Sha256
```

Она:

1. принимает только object с recognized product-v2 schema и closed fields;
2. валидирует types/unique/order перед digest;
3. сериализует normalized object существующим `_raw_json`;
4. вычисляет `SHA256(DOMAIN_SEPARATOR + canonical_object_bytes)`.

Старые G1 functions/vectors не меняются.

Exact wrappers:

```text
StableRosterObject={
 schema:"friday.product.physical-member-roster.v1",
 physical_stores[]={physical_store_id,members[]={member_class,presence}}
}
physical_member_roster_sha256=canonical_product_digest_object(StableRosterObject)

ActualMigrateSetObject={
 schema:"friday.product.migrate-actual-projection-set.v1",
 rows[]={store_kind,edge_id,projection_spec_sha256,actual_post_projection_sha256}
}
VerifiedRuntimeCompletion.actual_post_projection_sha256=
 canonical_product_digest_object(ActualMigrateSetObject)
```

`physical_stores` sorted by physical_store_id; members by member_class; rows by `(store_kind,edge_id)`. Входные rows обязаны уже находиться в declared canonical order; out-of-order input отклоняется даже если resort дал бы тот же digest. Duplicate/mixed runtime/RMQ pins и order-equivalence negative controls обязательны.

## 3. Explicit runtime_completion в pure comparator

Единственный signature:

```python
evaluate_post_migrate_projection(*, decision, target, actual, point,
                                 runtime_completion: VerifiedRuntimeCompletion)
```

`VerifiedRuntimeCompletion` дополнительно содержит обязательный `rmq_subject_sha256`.

- Existing Recovery `verify_post_migrate_point` передаёт тот же typed object в comparator; оба сверяют decision/target/declaration/selected rows/runtime/RMQ/P0/P1/full aggregate.
- Existing protected P1 reader заранее связывает actual runtime/no-repeat/writer proof и resolved RMQ outcome; comparator чистый и не reopen path.
- Mixed/missing runtime/RMQ pins, caller JSON, READY-only или restore-equality-only => HOLD. MATCH возвращает completed runtime/RMQ/declaration/aggregate joins.
- Scenario F4 использует этот же comparator на same decision/terminal/return/latch/P1 без extra START/rollback.

## 4. Один detached VerifiedCut и разделённые J/publication refs

`historical_live.cut_facts` заменяется одним closed:

```text
verified_cut={
  encoding=FRIDAY_CANONICAL_JSON_V1,
  object=VerifiedCut,                  # только post-second shape
  raw_sha256=SHA256(g1.strict_json_bytes(object))
}
```

VerifiedCut обязан содержать first/second_readback_sha256,same_cut_proof_sha256 и полный observed_store_bindings; VerifiedCutFacts как alternative запрещён.

Каждый generation evidence item closed:

```text
observed_store_binding_evidence[]={
  release_id,store_kind,generation_id,
  physical_store_ids[],
  evidence_object={schema,instance_id,cut_id,source_observation_id,
                   qualification_family_ref,protected_attribution},
  evidence_sha256
}
```

`evidence_sha256=canonical_product_digest_object` над closed object wrapper с exact fields; совпадает с соответствующим VerifiedCut row. Полный `(release_id,store_kind)` roster и physical memberships должны совпасть; missing/duplicate/uncovered physical ID отклоняется. Qualification family ref проверяется в archive.

### J chain versus published bytes

`typed_terminal.journal_event_refs[]` содержит только ordered chained events J0/J1/placement/receipt-publication/seal-publication/seal-readback/COMMIT_COMPLETE/final tip с previous_event_sha256.

Отдельно:

```text
typed_terminal.published_objects={
  receipt_ref={payload_role_id,relative_path,raw_sha256},
  seal_ref={payload_role_id,relative_path,raw_sha256}
}
```

Receipt/seal-publication/readback events связываются с этими raw object refs по exact bytes+event payload SHA. Raw receipt/seal не притворяются chain events; промежуточный missing event или object отклоняется.

### Fresh verification receipt

`verify_product_bundle` возвращает canonical closed `ProductVerificationReceipt` без self-hash. Его `verification_receipt_sha256=SHA256(g1.strict_json_bytes(receipt))`; fresh `VerifiedPoint` использует именно этот SHA. Optional original producer receipt сравнивается по full point/cut/observed/semantic joins. Fresh verifier read-only и не создаёт current/write authority. Missing generation/J evidence отклоняет до SQLite/INCOMPLETE.

## 5. Never-exposed stop-basis proof carrier

Existing product staged, second, VerifiedCut и historical_live содержат один closed:

```text
stop_basis_proof_ref={
  schema:"friday.product.never-exposed-source-proof.v1",
  proof_sha256
}
```

`historical_live.never_exposed_proof={object,raw_sha256}` содержит canonical object и exact protected refs на:

- baseline from-absence J0/J1+receipt/seal/final tip/inventory/config;
- baseline→seed closed interval records;
- one admitted seed intent/result+complete role roster;
- seed→current closed interval records;
- unit/permit/activation and current writer locks/roots/CAS evidence.

Staged/second/VerifiedCut/historical proof SHA совпадают, но verifier обязан разрешить и проверить original records/identities/intervals, а не только repeated digest.

Proof semantics:

```text
no_prior_activation=true
no_unadmitted_prior_writer=true
allowed_prior_writer_operations=[exact one admitted seed_operation_id]
```

Это разрешает только named synthetic data seed и запрещает любой другой writer/process. Basis только exact typed synthetic P0; P1/legacy/worked source отклоняются. Detached missing/foreign/rebound proof, wrong seed, open interval или unadmitted writer отклоняются до P0/target effect.

## 6. Terminal focused tests

В существующих modules:

1. Same J1 event mixed OBSERVED target+UNKNOWN source без source release ID; occurrence selector/assignment/dedup/partition digest.
2. StableRoster/ActualMigrateSet object digest, out-of-order/duplicate/mixed RMQ negatives, old G1 vectors unchanged.
3. Comparator explicit runtime_completion+rmq_subject через Recovery caller; mixed/missing pins и no path reopen.
4. Post-second-only VerifiedCut, exact per-generation evidence/membership, missing intermediate J event и separate raw receipt/seal refs; fresh verification receipt SHA.
5. Stop-basis proof carrier через staged/second/cut/history; exact one admitted seed writer и detached missing/foreign/rebound cases.

Если эти closed types не получают external PASS, направление останавливается с сохранением всех artifacts/verdicts. Никаких новых подсистем или автоматических successors.
