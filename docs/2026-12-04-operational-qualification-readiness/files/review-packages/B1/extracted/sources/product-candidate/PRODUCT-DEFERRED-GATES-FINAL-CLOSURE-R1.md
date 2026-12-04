# Deferred product gates — final closed-contract closure R1

**Статус:** focused closure после original-Sol re-review HOLD `07d7cd2310fb4ca189cb25b97b7f125aea646e9d2c74450b906f37674e6c7376` и internal HOLD `03c3aaec2cc1dcfda8fe89249b155bf251f704e844e4a3580cb83bbf554c78c7`; design only.

Controlling additions к addendum R2 `a80d5723f4c79a07699cd4b4f39d5e843fff10dacdefa10e524dad0e2d551876`, scenario corrections `91dc02ec7854e04dc401384ff0238a1834f5977e535422ce6851369bbc4306fb` и carrier supplement `96d78c227ed8ef1f30eb3bccc2a055e88ebbf7db77b2555cf8d66b0e39d992bf`. Closed F2/F3/F6/F7 и scenario config/return не пересматриваются. Новых подсистем нет.

## 1. Journal roster полностью разбивается на OBSERVED и UNKNOWN

`historical_live.unresolved_journal_refs[]` имеет closed item:

```text
journal_entry_ref={payload_role_id,relative_path,raw_sha256}
journal_event_sha256
reference_kind=CURRENT|PREVIOUS|JOURNAL_REFERENCED
reference_status=UNKNOWN
unknown_reason=RELEASE_ID_UNATTESTED|MANIFEST_UNAVAILABLE|BYTES_NOT_RETRIEVABLE
evidence_sha256
```

Product `historical_live` дополнительно содержит `journal_partition_sha256`.

Verifier читает **каждую** release-reference запись в полном immutable historical J roster и относит её ровно к одному классу:

- typed OBSERVED current/previous/journal_referenced с полным release tree; либо
- closed unresolved_journal_refs item с исходной journal_entry_ref.

Отсутствие release ID text не удаляет запись из partition. `journal_partition_sha256=D(sorted complete entry refs + assigned class/status)`; counts и unique journal_event_sha проверяются. Duplicate/conflict/omission отклоняется. UNKNOWN сохраняется и блокирует dependent upgrade/release-dependent genesis без удаления исторической записи.

## 2. Один StoreProjectionValue на edge и all-selected MIGRATE digest

### 2.1 Scope и stable roster

`StoreProjectionValue` не имеет верхнего `scope_class`. Его область — один `(store_kind,edge_id)` и полный sorted `logical_memberships[]={physical_store_id,scope_class,store_kind}`. Так SESSION_STATE edge охватывает GLOBAL+PROFILE+SHARED одним value.

`physical_member_roster_sha256` вычисляется только над stable semantic roster:

```text
D([{physical_store_id,members[]={member_class,presence}}])
```

Он не включает raw SHA, size, device/inode, timestamps или live identity. Raw bytes/identity/timestamps проверяются отдельно в protected same-cut `physical_raw_custody`; semantic форма не подменяет raw custody и наоборот.

### 2.2 Несколько MIGRATE rows

Каждая selected MIGRATE row получает собственный actual `post_projection_sha256`. Общий `VerifiedRuntimeCompletion.actual_post_projection_sha256` равен:

```text
D(sort_by_(store_kind,edge_id)([
  {store_kind,edge_id,projection_spec_sha256,actual_post_projection_sha256}
  for every selected MIGRATE row
]))
```

WRITE rows не включаются в MIGRATE aggregate и остаются в exact decision отдельно. Опущенная/duplicate row или другой original decision/P1 => HOLD. MATCH содержит и per-row values, и aggregate.

### 2.3 Resolved RMQ no-repeat evidence

Protected reader разрешает `no_repeat_evidence_sha256` только в closed independently accepted outcome:

```text
schema=friday.source424.rmq-outcome-evidence.v1
rmq_subject_sha256,runtime_completion_contract_sha256,no_repeat_evidence_sha256
outcome=COMPLETE_NO_REPLAY_AND_NO_REPEAT_PASS
q0_point,q1_point,q2_point
independent_rmq_review_sha256
target_payload_tree_sha256,native_receipt_sha256,runtime_tree_sha256
config_sha256,unit_sha256,fixture_sha256,semantic_contract_sha256
allowed_write_classes[],allowed_effect_classes[]
```

Verifier сравнивает exact payload/native/runtime/config/unit/fixture/semantic/effect equivalence с integrated decision/target/INITIAL/P1. Отдельно доказываются фактические INITIAL/P1 completion/effects и writer reconciliation; RMQ capability само по себе не является actual completion. Missing/mismatch сохраняет HOLD без START/replay.

## 3. Exact historical bytes, generation и полный J prefix

### 3.1 Canonical framing

Каждый wrapper `{object,raw_sha256}` в product final historical_live использует:

```text
encoding=FRIDAY_CANONICAL_JSON_V1
exact_bytes=g1.strict_json_bytes(object)
raw_sha256=SHA256(exact_bytes)
```

Object embedded в final; detached reader deterministic восстанавливает bytes и hash. Noncanonical/extra/missing fields отклоняются.

`historical_live` дополнительно содержит:

```text
cut_facts={object,raw_sha256}
observed_store_binding_evidence[]={object,raw_sha256}
qualification_family_ref={payload_role_id,relative_path,raw_sha256}
journal_partition_sha256
typed_terminal.journal_prefix_sha256
typed_terminal.journal_event_refs[]
```

`cut_facts.object` — exact inherited VerifiedCutFacts/VerifiedCut closed value, включая `observed_store_bindings[]{store_kind,release_id,generation_id,evidence_sha256,physical_store_ids[]}`. `observed_store_binding_evidence[]` содержит protected same-cut attribution objects и их physical memberships; qualification_family_ref связывает exact accepted declaration/member в archive. Staged pre-copy generation не выдумывается: эти поздние proof objects создаются после second и находятся в final, а observed descriptor не служит собственным comparator.

### 3.2 Непрерывный prior J

`typed_terminal.journal_event_refs[]` — ordered complete refs от J0 через J1, placement, receipt, seal, seal-readback, COMMIT_COMPLETE и final tip. Каждый ref:

```text
{sequence,event_name,payload_role_id,relative_path,raw_sha256,previous_event_sha256}
```

`journal_prefix_sha256=D(complete ordered journal_event_refs)`. Receipt SHA равен selected typed member; seal-readback и все intermediate members обязаны присутствовать в early historical payload/archive. Нельзя проверить только terminal tip без непрерывного prefix.

SOURCE-offline loader reconstruct structural VerifiedCut из exact cut_facts/binding evidence/qualification+observations и проверяет полный J prefix до restore effect. Missing generation proof, qualification member или intermediate J event отклоняет до SQLite/INCOMPLETE. Sealed records не дают current held authority.

## 4. QualifiedDeclaration и P1 parent carriers — обязательные supplements

1. `QualifiedDeclaration.migration_declaration` — conditional closed value из carrier supplement: declaration/runtime/RMQ SHAs и exact rows с projection_spec/pre/post/effect_rule. `validate_release_declaration` заполняет его из exact admitted member; consumers не reopen path. MATCH возвращает declaration/completed-runtime/RMQ joins.
2. `copy_stopped_source(...,parent_p0: VerifiedPoint|None=None)` для P1 получает independently verified historical P0 до copy. `CopiedSource` несёт `parent_p0_full,parent_p0_verification_sha256`; observe/cut сохраняют, seal передаёт `copied.parent_p0_full` builder/writer. Caller JSON запрещён.
3. `SEALED_HISTORICAL` fresh verify использует final historical_live+archive. Producer custody.verification_output — additional durable receipt, не единственный evidence carrier и не future final ref. Его exact full point/cut pins сверяются при наличии; fresh historical verify обязателен независимо.

## 5. Never-exposed basis в existing Lifecycle→G2→Recovery

Product typed source branch получает explicit:

```text
stop_basis=PROCESS_CLEAN_STOP|NEVER_EXPOSED_COMMITTED_ABSENCE
```

Старые fixture readers не меняются; product default отсутствует.

`NeverExposedSourceProof` включает не только booleans, а protected continuity chain:

```text
baseline_from_absence_J0_J1_refs
baseline_receipt/seal/final_tip/inventory/safe_config refs
baseline_to_seed_closed_scope_sha256
seed_operation_id,seed_intent_sha256,seed_result_sha256,seed_role_roster_sha256
seed_to_current_closed_scope_sha256
unit_sha256,boot_id,manager_epoch
current_permit_absence/no_jobs/no_writers evidence refs
current_root_lock_CAS_observation_sha256
admission_sha256
```

- Допустим только exact synthetic typed fresh baseline P0. P1, legacy, worked source и production STOP не могут выбрать этот basis.
- Baseline terminal→exclusive admitted data seed→current staged source должны иметь непрерывно закрытый writer/activation scope. Seed — завершённая bounded writer operation с собственным intent/result; booleans без refs недостаточны.
- Existing Lifecycle normalization принимает typed proof и возвращает STOPPED_FENCED с basis только после actual writer locks/current unit/permit/roots/CAS joins. Он никогда не возвращает STOPPED_CLEAN для never-started source.
- Existing G2 StoppedSource product variant и Recovery copy/observe/second/seal/historical_live проверяют один и тот же proof SHA и continuity на каждом шаге. Нет STOP/unlink при proven absent permit.
- Любой prior activation, неизвестный writer, разрыв baseline→seed→current или proof mismatch => NO P0. Для worked source действует PROCESS_CLEAN_STOP.

## 6. Effect-level budgets и cutoff semantics

Перед **каждым** уже объявленным mutation вызывается одна логическая проверка `effect_deadline+needed_remainder+reserve` с exact effect name. Обязательные effects включают:

- J0/J1 append+fsync, stage/retire/place/receipt/seal;
- RETURN_INTENT, permit publish, START_INTENT и possible START dispatch;
- P1 lifecycle intent, permit removal, STOP intent/dispatch, P1 custody/seal;
- restore INCOMPLETE/payload/genesis/provenance;
- evidence export writes, owned cleanup/unmount и poweroff.

Каждый effect имеет свой phase deadline и минимальный admitted remainder, включая последующие обязательные safety reserves.

- После **local phase cutoff** новый effect этого класса запрещён; разрешён только predeclared read-only reconcile этой фазы. Последующие отдельно перечисленные safety effects возможны лишь если их собственные prerequisites/deadlines/reserves и hard_end ещё действуют. Пропущенный success prerequisite не обходится.
- Export, cleanup/unmount и poweroff не являются read-only и подчиняются собственным cutoff.
- После **hard_end** разрешены только read-only observation/reconcile и сохранение существующего состояния без новых writes/deletes/unmount/poweroff/dispatch. Фактическое состояние фиксируется HOLD; новый CONTROL нужен для любого позднего effect.
- Off PASS требует своевременный admitted poweroff и host readback State=Off/MemoryAssigned=0. Недостаток времени не превращает poweroff в implicit exception.

## 7. RMQSubject и output crosswalk

`RMQSubject` содержит exact prior review roles:

```text
prior_source_review_sha256
prior_fixture_contract_review_sha256
```

Это reviews исходных source/fixture inputs, не приёмка собственного subject. Отдельный `rmq_subject_review_sha256` хранится снаружи в RMQ CONTROL и связывает exact RMQSubject bytes.

Все RMQ inputs, Q0/Q1/Q2 и §6 runtime-migration-qualification output используют `rmq_subject_sha256`. Поля future `target_manifest_sha256` из output удаляются; `target_release_id` если сохраняется — только provenance text из subject, не final family admission.

После independent RMQ execution PASS closed output получает собственный `independent_rmq_review_sha256`. Final family crosswalk выполняется только затем:

```text
final product family
  -> same payload/native/runtime/config/unit/fixture/semantic/effect subset
  -> verified RMQ output.rmq_subject_sha256 + independent_rmq_review_sha256
```

Нет future manifest/self-review cycle.

## 8. Final test additions и stop rule

Существующие test modules должны добавить positive/negative cases для:

- complete journal OBSERVED+UNKNOWN partition, omitted UNKNOWN без release ID, duplicate/conflict;
- SESSION_STATE value с GLOBAL+PROFILE+SHARED memberships, stable roster отдельно от raw custody, multi-row MIGRATE aggregate и RMQ outcome equivalence/mismatch;
- canonical historical framing, detached generation proof и missing intermediate J event;
- QualifiedDeclaration migration carrier и P1 full-parent orchestration;
- never-exposed baseline→seed→current continuity и reject P1/legacy/worked/broken continuity;
- каждый effect-level cutoff, особенно RETURN/P1 intent+permit removal/export/cleanup/poweroff и read-only после hard_end;
- RMQ output без future manifest и final-family post-PASS crosswalk.

Все исправления остаются в существующих producer/verifier/history/coordinator. Original-Sol re-review подтвердил `architectural_simplicity_reassessment_required=false`. Любое новое семейство defects или дополнительная подсистема означает STOP/reassessment, не автоматический новый цикл.
