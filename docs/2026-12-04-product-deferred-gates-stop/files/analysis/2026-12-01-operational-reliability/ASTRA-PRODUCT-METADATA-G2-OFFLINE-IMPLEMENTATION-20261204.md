# Астра — Metadata G2 bounded offline implementation CONTROL

**CONTROL:** `KIMI-ASTRA-PRODUCT-METADATA-G2-OFFLINE-IMPLEMENTATION-20261204-C1`.
**Активация:** отправляется только после original-Sol final design PASS C3. До отправки этот файл — подготовленный draft. Реализация только в рабочем checkout, без live/VM/DEV/Gateway/manager/native/integrated/migration/real capture/restore/install. DeepSeek/Grok не использовать.

## Exact design basis

- Metadata R2 SHA `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`;
- Recovery R2 SHA `0dada9e4745e4ed39c9ffaf1e7fd4d512cda2d5a0029aa1b0c543077359fd55d`;
- addendum R1 `35a390588aa77c713e49c724ce87694d6ed4efa2c0eb7609c1f4cf84f9cd6673`;
- addendum R2 `a80d5723f4c79a07699cd4b4f39d5e843fff10dacdefa10e524dad0e2d551876`;
- carrier supplement `96d78c227ed8ef1f30eb3bccc2a055e88ebbf7db77b2555cf8d66b0e39d992bf`;
- final closure `fae5ec76b24ddc6743a5194466b122589b89da3c5a1a677aaf4d48598c69a309`;
- original-Sol final PASS event `KIMI-SOL-PRODUCT-DEFERRED-GATES-FINAL-CLOSURE-REVIEW-20261204-C3` должен быть получен и проверен Кими до отправки.

## Разрешённые изменения только

- `scripts/product_metadata.py`, starting SHA `74727228c5bb5906e51e706038f7ab7c5dcad6b82fde0c83a6eed739c542fde8`;
- `tests/test_product_metadata.py`, starting SHA `9e0e7cd479311455ae6978701dad6b942fab0f40b80b9df7dcd574805fdbbabd`.

Не менять Recovery/installer/lifecycle files, accepted architecture, DRAFT declarations, fixtures или historical evidence. Не выпускать generations/declarations/attestations/artifacts/grants. Не читать installed trees, real user rows, credentials или arbitrary paths.

## Обязательный результат

1. G1 public APIs/vectors/closed behavior сохранить. G2 raw intake — bounded bytes, closed schemas, safe errors, no duplicate/float/nonfinite/raw secrets.
2. Producer/reviewer attestation, qualified family/declaration, runtime receipt, legacy binding, observed v2 и restore provenance validators по exact design.
3. Tagged normal|legacy source conversion, staged/enriched separation, current observed generation+physical memberships, historical UNKNOWN без fabricated values.
4. Exact full P0/IC2 tuple, per-store WRITE/MIGRATE, migration declaration carrier+projection spec/pre/post, QualifiedDeclaration closed runtime/RMQ value и typed actual post-P1 consumer.
5. Full parent/journal/historical evidence joins, SHARED exact N/A conditions и all fail-closed reasons по final closure.
6. Нет file effects/CLI/daemon/collector/exporter в Metadata.

Добавить focused inline pytest cases для всех positive/negative branches, включая G1 regression, normal+legacy, full parent, cut/generation membership, migration rows/carrier, RMQ mismatch, SHARED N/A misuse, historical reopen proof and no digest cycles. Использовать `tmp_path`/monkeypatch и credential-free fixtures; никакого fixture framework.

## Проверка и RESULT

Existing interpreter:

```bash
PYTHONDONTWRITEBYTECODE=1 /home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python -B -m pytest -q -p no:cacheprovider -o addopts='' tests/test_product_metadata.py
```

Также AST/diff-check, zero cache/pyc, exact new SHAs/snapshots/log. Не повторять другие accepted suites и 9 legacy cases. Author tests не являются independent PASS.

Вернуть RESULT штатным reply: changed files+SHAs/snapshots, tests/log counts, design coverage, residual limits, live_effects=0. После автора требуется отдельный non-author/original-Sol code review; installer integration начинается по следующему CONTROL и не входит сюда.
