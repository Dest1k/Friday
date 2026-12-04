# Product candidate — synthetic qualification policy R1

**Статус:** draft для independent review; ничего не выпускает и не присваивает generation. Область только exact credential-free `FRW-OR8-QUAL` Core315→Source424 protected-A synthetic case. DEV/current deployment, historical discovery, standing admin trust и routine production updates не входят.

## 1. Источники полномочий и роли

- Product owner утверждает эту test-only policy и конечные declarations через exact Baseline/Integrated CONTROL SHA. До этого все существующие Core315/Source424 declarations остаются `DRAFT_UNATTESTED`.
- Release producer формирует immutable reference/product artifact, builder receipt, declaration и producer attestation. Предлагаемая функциональная роль — original Astra, если она не участвует в independent review этих bytes.
- Independent reviewer не участвует в построении/выпуске artifact/declaration и проверяет первичные bytes/evidence. Предлагаемая роль — original Sol после завершения producer work.
- Кими связывает exact SHAs и CONTROL, но не подписывает собственное решение как independent review.
- Для одного synthetic перехода trust root — явный owner CONTROL с exact producer/reviewer/operator identities и artifact hashes. Он не создаёт standing trust или общий production admission framework.

## 2. Release identity

1. Core315 reference и Source424 protected-A получают новые opaque product release IDs через existing allocator; OR7 A/B/C IDs/generation labels не переиспользуются.
2. Final manifests закрывают exact native/project/runtime/variant/provenance/payload roster. Source424 сохраняет 35 retained private variants.
3. Core315 historical/native/project bytes не переписываются. Новая qualification family ссылается на exact historical/reference bytes по raw SHA и хранится отдельно от исторического artifact.
4. Producer/reviewer/builder evidence и final manifest образуют ациклический lineage. Checksum без admitted issuer identity не является authority.

## 3. Test-only generation policy

1. `historical_generation_discovered=false`, `historical_generation_value={status:UNKNOWN,value:null}` для обоих releases. SQLite schema 31, FTS 3, OR7 labels и source receipt numbers не дают generation.
2. После завершения exact real-format synthetic contract review producer allocates a fresh opaque UUID-derived generation ID for every declared physical/logical store endpoint. IDs являются новыми qualification labels, не найденными historical numbers и не применяются к DEV.
3. Core315 и Source424 endpoint IDs различны, даже если schema/FTS совпадают. Одинаковый текстовый label не связывает разные stores автоматически.
4. `status=DECLARED` допускается только когда store roster, format/migration declarations, evidence refs и positive producer+independent PASS закрыты. Unknown roster/ledger/projection остаётся UNKNOWN и блокирует dependent edge.
5. Current observed generation при backup должно происходить из same-cut typed/legacy evidence, joined к qualified declaration и каждому physical store. Recovery не выводит generation из SQL.

## 4. Directional edges

- Каждый required store получает explicit source/target release+generation endpoints и уникальный `edge_id`; fan-out по совпадающим labels запрещён.
- `WRITE/COMPATIBLE` допустим только при доказанных preconditions и exact source format/effect projections.
- `MIGRATE/REQUIRES_MIGRATION` допустим для file placement только при manifest-bound migration declaration, fixed pre/post projections, known preconditions, exact Source424 runtime completion contract и no-replay/effect rule.
- `READ`, `RESTORE_ONLY`, reverse или INCOMPATIBLE не разрешают update placement. Missing/ambiguous evidence => HOLD.
- Конкретный класс SESSION_STATE/ROUTE_LEDGER/DELIVERY_LEDGER edge не выбирается этой policy заранее. Он фиксируется после independent review exact real-format synthetic schema/ORACLE и Source424 startup migration evidence. Существующие `DRAFT_REVIEW_REQUIRED` поля не заполняются догадкой.

## 5. Migration declaration и доказательства

1. `provenance/migration-declaration.json` присутствует только при MIGRATE edges и имеет exact closed schema из Metadata/integration R2.
2. `pre_projection_sha256` и `post_projection_sha256` относятся к accepted fixed safe semantic specifications, не caller SQL и не результату будущего integrated run.
3. До integrated CONTROL producer обязан предоставить offline synthetic source→target migration evidence на exact real-format fixture, включая obligations/attempts/ACK/receipts/delivered/uncertain/turn-owned UNKNOWN/pending resume conservation.
4. `runtime_completion_contract_sha256` закрывает фактический Source424 completion criterion и доказательство, что ordinary later START не повторяет migration как новую попытку. Current READY сам по себе недостаточен.
5. Integrated P1 readback сравнивает actual target projection с этими pre-existing expectations. Несовпадение сохраняет P1/UNKNOWN и запрещает Core315 code-only rollback/START.

## 6. Attestation acceptance

Producer PASS проверяет exact source inputs, payload tree, builder receipt, declaration, fixed contracts и evidence. Independent PASS повторяет критические joins/mutations на exact bytes и подтверждает:

- release/variant/native/project/runtime identity;
- historical UNKNOWN и отсутствие fabricated generation;
- closed per-store declarations/edges/migration rows;
- fixed projections и независимость reviewer;
- scope `SYNTHETIC_FRW_OR8_QUAL_ONLY`, отсутствие DEV/install authority;
- P0/P1, UNKNOWN/no-replay и post-write rollback ban.

Review artifact связывает raw declaration/family/manifest SHAs. Любое изменение требует нового family/digest и нового producer+independent review; released bytes не редактируются.

## 7. Минимальный пакет до CONTROL

- exact Core315 reference и Source424 protected-A artifacts+manifests+admissions;
- builder receipt и exact source/provenance roster;
- qualified declarations+producer/reviewer attestations;
- per-store generation mapping и directional edges;
- conditional migration declaration+runtime completion contract;
- fixed semantic contracts и offline expected vectors;
- credential-free synthetic fixture/coverage limitations;
- scoped verdicts, explicit exclusions и owner policy approval request.

Без любого обязательного компонента соответствующая ветка остаётся HOLD. Эта policy не требует повторного historical attestation/export, нового collector, signer service, migration runner или qualification framework.
