# Recovery G3/G4 — bounded offline implementation CONTROL

**CONTROL:** `KIMI-RECOVERY-G3-G4-OFFLINE-IMPLEMENTATION-20261204-C1`.
**Author:** Kimi-owned Recovery design author agent-34, resume existing context. **Reviewer:** отдельный non-author. DeepSeek/Grok не использовать.
**Активация:** только после original-Sol final design PASS C3. До этого draft. Нет live/VM/DEV/Gateway/manager/native/integrated/migration/real capture/restore/install/START.

## Exact design basis

Metadata R2 `069855085d565afe0be60f5b5fe55cacfd7a7700a6de3f666ff5889bcbed73e6`; Recovery R2 `0dada9e4745e4ed39c9ffaf1e7fd4d512cda2d5a0029aa1b0c543077359fd55d`; addendum R1 `35a390588aa77c713e49c724ce87694d6ed4efa2c0eb7609c1f4cf84f9cd6673`; addendum R2 `a80d5723f4c79a07699cd4b4f39d5e843fff10dacdefa10e524dad0e2d551876`; carrier `96d78c227ed8ef1f30eb3bccc2a055e88ebbf7db77b2555cf8d66b0e39d992bf`; final closure `fae5ec76b24ddc6743a5194466b122589b89da3c5a1a677aaf4d48598c69a309`. Кими проверяет original-Sol C3 PASS до выдачи задания.

## Изменения только в owned files

- `scripts/friday_recovery.py`, start `c35cb9678f575983633f9421d8ab0fd6bd3c562ea73dde606b832d1e302f3cdb`;
- `scripts/friday_recovery_format.py`, start `8c04b8a985e887aec40dc2f5955959c261b23d833280e670d95f2c69e351f9f3`;
- `tests/test_product_recovery.py`, start `428d7273e73bf83613b1198456406c34673be0e911cd195ee810af509f46e881`;
- `tests/test_product_recovery_format.py`, start `aef88850690ee0d1909516fc49bd98a07a2ea88b2994762b44ab8639289e4cd3`.

Metadata/installer/lifecycle files не менять. Accepted old APIs/bytes/evidence не переписывать. Новых modules/CLI/frameworks нет.

## Обязательный результат

1. Explicit product observed-v2/bundle-v3/seal-v3 APIs при byte-compatible old v2. Full parent, journal partition, selected member, release trees, semantic projection+physical rosters и no fallback.
2. Producer copy→observe→cut_facts→second→validate_cut→legacy member→observed→seal same cut→full verify. Integrated held context без reacquire, standalone отдельно.
3. Один private fixed SQLite runner на detached copies, exact two named contracts, four-DB real-format fixture+toy, safe SQL/normalization, occurrence key, SHARED N/A proof, no raw rows/secrets/original DB argv/Python sqlite fallback.
4. SOURCE-offline historical_live canonical evidence+generation+full J prefix, fresh genesis typed pins, full raw/provenance/effect gates до SQLite.
5. G4 dispositions/reconciliation, stable instance cross-kind lineage, full P0/P1/effect proof, post-MIGRATE actual projection+VerifiedRuntimeCompletion через existing Metadata seam. Нет replay/ACK/resume/START/rollback/migration execution.
6. Durable evidence до owned scratch cleanup, populated WAL без WAL-R2, raw-only old G2 compatibility только tests.

Host synthetic CLI exactly `/usr/bin/sqlite3`, SHA `40dc30c573e5bd89d3578f4b89adb9ebd92c9216f3347aae5c1821e7d4ca0ff2`, full version 3.46.1; никакого PATH lookup или 3.53.1-equivalence credit. Future guest pin отдельно.

Добавить в existing pytest modules всю R2/final closure matrix, сохраняя 85 shared+60 raw G2 cases. Использовать credential-free tmp_path и accepted synthetic fixture streaming; не создавать fixture framework или новую среду.

## Проверка и результат

```bash
PYTHONDONTWRITEBYTECODE=1 /home/jericho/jericho/Friday_rework/.runtime/friday-normal-both-workers-frw032/installs/45eb40fd2d5351a9/test-environment/gen-2a3735d1074e4fcdbde221129bab21c7/venv/bin/python -B -m pytest -q -p no:cacheprovider -o addopts='' tests/test_product_recovery_format.py tests/test_product_recovery.py tests/test_product_metadata.py
```

Если parallel Metadata implementation ещё не интегрирован, сначала focused format/recovery tests по фактически готовым interfaces, затем финальная совместная команда после Metadata author result; не создавать substitute Metadata module. Зафиксировать любую промежуточную NOT_RUN область и не выдавать её за PASS.

Вернуть author RESULT с exact changed SHAs/snapshots/logs, actual counts/warnings, test coverage, residual NOT_RUN, AST/diff-check, zero cache/pyc и live_effects=0. Требуется отдельный non-author code review/reproduction; author result не independent/operational PASS.
