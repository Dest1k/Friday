# Астра — release qualification input map и STOP-TRUST check

**CONTROL:** `KIMI-ASTRA-PRODUCT-RELEASE-QUALIFICATION-INPUTS-20261204-C1`.
**Scope:** read-only, exact known materials only. Не собирать/изменять release artifact, не выпускать declarations/generation/attestations, не менять code/tests/evidence. Нет live/VM/DEV/Gateway/manager/native/integrated/migration/real capture/restore/install. Не повторять native byte audits, historical attestation или 9 legacy fixture searches. DeepSeek/Grok не использовать.

Подготовить только `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-RELEASE-QUALIFICATION-INPUT-MAP-R1.md` и машиночитаемый JSON evidence/RESULT с exact SHAs.

## Контекст

- Metadata/integration R2 SHA `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`, §§2,6 product manifest v2/family/authority.
- Synthetic qualification policy draft SHA `6a94e8dcd4a0fb7d741b7ae21807a0ca3e0ad84cf70f834197c243fe9591f30f`.
- Core315 accepted native+project inputs и R3 staging `e74db56fb7cea36feda854a585d00b4f3b29844c852c6faa02386ed4eb1ac81a`; Source424 protected-A identity/private variants и accepted IC1/IC2 evidence. OR7 A только exact byte/source reference, не whole product package/installer.
- Existing locked runtime/dependency inventories и draft declarations: Core315 draft SHA `e9587e75a1610a7ddf5d8d32648658b8e9c77eca39d81aaaa7ada9ce8a6831e1`, Source424 draft SHA `a03c3a3c7f2ea1f67e0b494a04b8956712a9039a96da4d1171c6d0b36c13e671`.
- Source424 migration completion source review PASS SHA `73141f0c82088820cd323689f06f9e56a227af9f1277d293cfe0ba24b76626db`; RMQ scenario PASS SHA `1f2c992e3a8059796c1bf198f3ada6e946ab3f83b304e8b66ce0bbe8bd714f57`. RMQ execution ещё NOT_RUN, поэтому migration declaration остаётся будущей.

## Требуется

1. Для Core315 reference и Source424 protected-A перечислить exact byte/provenance roles для product manifest v2: native/project/runtime/stamp/source receipt/declaration/install descriptor/release provenance/builder receipt/producer/reviewer/migration conditional member. Дать actual saved source path+SHA где существует.
2. Отделить уже accepted bytes от новых product-owned records, которые должны быть созданы producer позже. Не выдумывать builder receipt или issuer identity. Не запрашивать повторный export имеющихся native/project bytes.
3. Проверить, есть ли в existing admitted materials точный builder/compose evidence, достаточный для `release_builder_receipt_sha256` и payload tree join каждого release. Если нет — назвать конкретную missing role и минимальный новый producer evidence, не новый builder/framework.
4. Проверить source_refs для historical/reference Core315 manifest и новой qualification family: что можно связать без переписывания historical bytes и без второго release ID в S.
5. STOP-TRUST: существует ли уже допущенный protected operator custody и проверяемые owner/producer/reviewer identity refs для одного synthetic owner CONTROL. Не читать secrets/credentials и не исследовать всю VM. Если текущего trust root нет, предложить минимальное явное owner решение: точный synthetic one-shot issuer/operator/producer/reviewer roster в Baseline/RMQ/Integrated CONTROL; standing trust не создавать.
6. Определить, какие входы могут быть подготовлены offline после code/design PASS без RMQ, а какие обязаны ждать independent RMQ PASS/runtime completion contract. Не создавать цикл declaration↔integrated result.
7. Дать minimal dependency DAG и итог: `SUFFICIENT_WITH_NAMED_NEW_PRODUCT_RECORDS` либо `BLOCKED_MISSING_EXACT_ROLES`, с конкретным списком. Не утверждать qualified/current/install credit.
8. Указать exact protected-A 35-variant evidence и Source424 artifact source без повторной квалификации. Для Core315 reference использовать уже принятый 17 931-role native artifact и 712 project roles.

Результат будет использоваться для будущего producer assignment и independent review. Верни штатный RESULT reply с document/evidence SHAs, списком прочитанных inputs, missing roles, owner decision if any и live_effects=0. Если данных недостаточно, не сканируй архив шире known paths и зафиксируй конкретный пробел.
