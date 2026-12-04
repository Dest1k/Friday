# Сол — focused re-review deferred gates R2 и scenario corrections

**CONTROL:** `KIMI-SOL-PRODUCT-DEFERRED-GATES-DESIGN-REREVIEW-20261204-C2`.
**Scope:** независимый read-only re-review закрытия твоих двух HOLD. Кими — автор corrections/integrator; ты не участвовал в их реализации. DeepSeek/Grok не использовать. Ничего не редактируй, не запускай tests/product/VM/DEV/Gateway/manager/native/integrated/migration/real capture/restore/install и не повторяй accepted audits/9 fixture searches.

## Exact previous findings

1. Scenario HOLD `/home/jericho/.cache/FRW-SOL-PRODUCT-INTEGRATED-SCENARIO-REVIEW-20261204.p3pgpox3/REVIEW.json`, SHA `166b9fc4d2ecb69bb93743fbcee0aad6554f5dea0f073ab4debb8f24214c38b2`: F1–F4 P1 и F5 P2.
2. Joint design HOLD `/home/jericho/.cache/FRW-SOL-PRODUCT-DEFERRED-GATES-DESIGN-REVIEW-20261204.1e41_ben/REVIEW.json`, SHA `7690b2fea73c30915836817de2edc18f795947158a31b320d4c88231cba6c01d`: F1–F7 P1.

## Exact corrected subjects

1. `PRODUCT-DEFERRED-GATES-JOINT-ADDENDUM-R2.md`, SHA `a80d5723f4c79a07699cd4b4f39d5e843fff10dacdefa10e524dad0e2d551876`.
2. `PRODUCT-CORE315-SOURCE424-INTEGRATED-RECOVERY-SCENARIO-R2-CORRECTIONS.md`, SHA `91dc02ec7854e04dc401384ff0238a1834f5977e535422ce6851369bbc4306fb`.

Сохранённые базовые subjects:
- Metadata R2 `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`;
- Recovery R2 `0dada9e4745e4ed39c9ffaf1e7fd4d512cda2d5a0029aa1b0c543077359fd55d`;
- addendum R1 `35a390588aa77c713e49c724ce87694d6ed4efa2c0eb7609c1f4cf84f9cd6673`;
- scenario R1 `609eb15cb2049b22e81b89312bdd744fc75f5577eb564ef3fcbcd8497b0f529b`;
- qualification policy `6a94e8dcd4a0fb7d741b7ae21807a0ca3e0ad84cf70f834197c243fe9591f30f`.

Дополнительный первичный context: release qualification input map SHA `792cc5f4876e50f4681b45d9b2953cd55f4bc5e41d9bfa6ebf3679f193043d78`, evidence SHA `7b4b6cbe69658ef1474b77b903f32af8c7695d20b7a1eb366a2ef4d6b014fb1e`; RMQ scenario review PASS SHA `1f2c992e3a8059796c1bf198f3ada6e946ab3f83b304e8b66ce0bbe8bd714f57`; migration source review PASS SHA `73141f0c82088820cd323689f06f9e56a227af9f1277d293cfe0ba24b76626db`. RMQ execution остаётся NOT_RUN.

## Проверь только закрытие findings и отсутствие нового противоречия

### Joint F1–F7

1. Path/subject-scoped future-ref запрет разрешает required parent/historical manifest SHA, но запрещает current containing final/archive/seal/IC2/J1. Raw rows order `(physical_store_id,member_class)` unique. Product journal roster OBSERVED-only; UNKNOWN refs сохранены отдельно и блокируют dependent operations.
2. `parent_p0_full` — explicit nullable builder/writer input; P0 null, P1 independently verified six-field parent+exact three-field projection; format facts отделены от G4 actual verification.
3. `validate_stopped_cut(lease,copied,cut_facts,second)` получает immutable observe result. Provisional typed/legacy generation не требует будущий final legacy binding; после second final member подтверждает те же bindings до seal. `physical_store_ids[]` и memberships закрывают global repetition/profile aggregation.
4. `projection_spec_sha256` отделён от `StoreProjectionValue` pre/post digest. Exact fields/order/physical memberships/effect facts достаточны для одного pure pre-J1 и post-P1 comparison. `VerifiedRuntimeCompletion` — typed protected ingress, связанный с decision/target terminal/INITIAL return+latch+permit/P0/P1/writer/no-repeat, не caller JSON или READY.
5. Closed `historical_live` содержит embedded staged/first/second/same-cut objects после second и exact early-payload terminal refs. SOURCE-offline `_load_product_bundle` может reconstruct structural VerifiedCut и verify J/release proof без current authority до restore effect. UNKNOWN current не разрешает dependent genesis без exact selected release/proof.
6. Product-v2-only SHARED N/A ограничен двумя schema/FTS fields, exact ic2-shared contract и positive proven absence+raw roster; нет zero/root/UNKNOWN substitution. Negative misuse отклоняется. Если это представление неприемлемо, сохранить scoped HOLD без alternate wire.
7. PROVEN_UID grouping/ranking/join ровно `(session_id,proven_uid)`; LEGACY_TUPLE ровно `(session_id,role,content,timestamp)`; unsupported variants HOLD, content не выводится.

### Scenario F1–F5

8. Protected deployment config source+safe projection до terminal не нарушает EMPTY и не требует новый arbitrary CLI path/post-install config edit. Actual unit/permit и data-only seed readback закрыты.
9. `NeverExposedSourceProof` отличает never-started typed baseline от STOPPED_CLEAN; actual writer locks предшествуют STOPPED_FENCED, absent permit не удаляется фиктивно, STOP не вызывается. Для worked source сохранён clean-stop порядок.
10. File terminal/lock gap требует полной writer/activation closure; new INITIAL return fresh joins и durable RETURN_INTENT latch до permit без append в closed install journal.
11. MIGRATE IC2 включает runtime completion/effect/projection pins; READY=AWAITING_P1. P1 закрывает exact INITIAL permit/intent/removal/effective gate/writer fence и фактический VerifiedRuntimeCompletion; restore не требует AFTER_P1.
12. Phase deadlines/latest-effect checks/reserves охватывают P1/STOP/export/cleanup/Off; исчерпание budget не разрешает молчаливые effects. Off требует host readback State=Off/MemoryAssigned=0.
13. RMQSubject создаётся до RMQ CONTROL и ссылается на exact payload/runtime/config/fixture, не future product manifest. После independent RMQ PASS producer связывает тот же subject subset с final family. Цикла declaration↔future manifest нет.
14. Future one-shot owner/operator/producer/reviewer roster и product build receipts остаются prerequisites; corrections не создают trust/generation/artifact/live authority.

## Результат и simplicity stop

Верни `REVIEW.json` с exact SHAs, по каждым F1–F7/F1–F5 статусом closed/open и verdict:

- `PASS_OFFLINE_DEFERRED_GATES_AND_SCENARIO_R2_NO_EXECUTION_AUTHORITY` — только если далее возможны bounded offline implementation CONTROL без новых архитектурных выборов, а после code/RMQ/producer reviews можно заполнить exact execution CONTROL;
- иначе concrete HOLD с точным незакрытым original finding и минимальной поправкой.

Если обнаружено **новое семейство** дефектов или требуется новая подсистема/parallel wire, явно отметь `ARCHITECTURAL_SIMPLICITY_REASSESSMENT_REQUIRED`; Кими остановит направление для пересмотра, а не начнёт автоматический R3. Не предлагай новый observer/registry/runner/framework.

PASS не даёт implementation/live/integrated/RMQ/real capture/restore/install/migration/START authority. HOLD, P0/P1, UNKNOWN/no-replay/post-write rollback ban и RELEASE FREEZE сохраняются. Укажи live_effects=0 и отправь результат штатным reply на CONTROL.
