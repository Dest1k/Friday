# Deferred gates — closed carrier supplement R1

**Статус:** focused supplement к addendum R2 `a80d5723f4c79a07699cd4b4f39d5e843fff10dacdefa10e524dad0e2d551876`; design only. Закрывает internal non-author HOLD `03c3aaec2cc1dcfda8fe89249b155bf251f704e844e4a3580cb83bbf554c78c7` без нового wire/subsystem.

## 1. QualifiedDeclaration переносит exact migration member

`validate_release_declaration` формирует один closed `QualifiedDeclaration` с дополнительным conditional value:

```text
migration_declaration = null | {
  declaration_sha256,
  runtime_completion_contract_sha256,
  rmq_subject_sha256,
  rows[] = {
    source_release_id,store_kind,edge_id,
    source_generation_id,target_generation_id,
    projection_spec_sha256,
    pre_projection_sha256,post_projection_sha256,
    effect_rule
  }
}
```

- `null` допустим только при отсутствии MIGRATE edges; при MIGRATE exact admitted `provenance/migration-declaration.json` member обязателен.
- Validator читает exact admitted member bytes один раз через existing protected release family, проверяет raw SHA, closed rows, unique endpoints и manifest membership. Последующие pure consumers не reopen path и не принимают caller JSON.
- `runtime_completion_contract_sha256` и `rmq_subject_sha256` должны соответствовать independently accepted RMQ evidence на том же payload/runtime/config/fixture subset до конструирования QualifiedDeclaration. Static source PASS или self-attested record недостаточны.
- `evaluate_upgrade` выбирает rows только из этого value; selected decision row связывает declaration/runtime/RMQ SHAs.
- `evaluate_post_migrate_projection` использует ту же row и требует equality decision/target/row/runtime/RMQ pins с `VerifiedRuntimeCompletion`.
- `VerifiedMigrationReadback.MATCH` дополнительно возвращает `migration_declaration_sha256,completed_runtime_contract_sha256,rmq_subject_sha256` для PostMigrationProof. HOLD не получает success digest.
- Alias `expected_projections` не создаётся.

## 2. Verified full parent проходит через P1 orchestration

Единственный producer entry:

```python
copy_stopped_source(*, lease, staged, custody,
                    semantic_contract, sqlite_executable,
                    parent_p0: VerifiedPoint | None = None) -> CopiedSource
```

- P0: `parent_p0=None`; CopiedSource/final `parent_p0_full=null`.
- P1: `parent_p0` обязан быть independently verified historical P0 `VerifiedPoint`, полученным через existing protected custody/verify path до первого P1 source copy. Caller dict/JSON не принимается.
- `CopiedSource` содержит `parent_p0_full` six-field pin и `parent_p0_verification_sha256`; observe/validate_cut сохраняют их без изменения.
- `seal_stopped_point` вызывает builder/writer с `parent_p0_full=copied.parent_p0_full`; никакого отдельного caller parent аргумента на seal.
- Builder требует exact three-field projection и full six-field equality из addendum R2. Format verifier даёт structural facts; G4 сверяет реальную historical P0 verification и current P1 lineage.
- Typed P0→P1 и legacy P0→typed P1 используют один механизм; stable instance/cut sequence проверяются отдельно.

## 3. Historical reopen использует final historical_live, не новый member

Выбирается original-Sol F5/addendum R2 carrier: exact first/second/same-cut и terminal refs находятся в closed final `historical_live` и early payload/archive. Дополнительный verification member не создаётся.

- Producer `custody.verification_output` остаётся durable receipt с full VerifiedPoint+VerifiedCut facts и raw SHA; он не является единственным источником historical bytes и не вставляется обратно в final/seal.
- `SEALED_HISTORICAL` заново выполняет `verify_product_bundle` на exact archive/final/observed/selected member и reconstruct structural VerifiedCut из final historical_live. Получается только historical authority.
- Original `custody.verification_output`, если передан через existing protected custody, сверяется по exact full point/cut/observed/semantic pins как additional receipt; его отсутствие не заменяется caller JSON и не ослабляет fresh full verification. Отсутствие необходимых final/payload evidence отказывает.
- `UPGRADE_CURRENT` дополнительно требует live held lease/current generation. Restore/readback всегда выполняет raw/provenance/genesis/effect gates до SQLite и не получает current/START authority из reopen.

## 4. Обязательные focused tests

В существующих test modules добавить:

1. QualifiedDeclaration с exact migration member успешно поставляет rows/runtime/RMQ; missing member, ambiguous row, wrong raw SHA/runtime/RMQ, caller JSON substitute и path reopen отклоняются до J1.
2. Post-P1 MATCH возвращает completed runtime/RMQ/declaration joins; decision/target/runtime mismatch, READY-only и restore-equality-only не проходят.
3. Typed/legacy P0 null parent; typed P1 и legacy→typed P1 переносят exact verified full parent через copy→cut→seal→builder.
4. Одинаковые three-field parent с разными archive/seal/cut, missing/caller/mixed parent отклоняются до seal/target effect.
5. Typed/legacy SEALED_HISTORICAL успешно reopen из final historical_live+archive; missing/mixed first/second/same-cut/J refs отклоняются до SQLite/payload effect. Reopen не создаёт current/START authority.
6. Producer verification receipt mismatch отклоняется; fresh historical full verification не требует старый SOURCE или старый S.

Это завершает передачу уже согласованных objects в существующих APIs. Новых parallel wires, registry, observer, runner или fixture framework нет. Дальнейшее новое семейство findings требует Architectural Simplicity STOP/reassessment, а не автоматического расширения.
