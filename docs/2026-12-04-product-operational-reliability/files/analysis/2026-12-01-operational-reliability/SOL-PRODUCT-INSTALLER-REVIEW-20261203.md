# Sol — independent review of product installer architecture R1

**CONTROL:** `KIMI-SOL-PRODUCT-INSTALLER-REVIEW-20261203-C1`.
**Scope:** independent architecture review only; you did not implement installer architecture. No code, live/VM/DEV/Gateway/product/native/integrated execution, real backup/restore or installation. DeepSeek/Grok not used.

## Exact subjects

- Installer architecture: `analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-INSTALLER-ARCHITECTURE-R1.md`, SHA `b379f8089c66bcb663be91171b55f2946b5d83bd673a51bc1035402fd738176e`.
- Original-Astra author RESULT `/home/jericho/.cache/FRW-ASTRA-PRODUCT-INSTALLER-ARCH-C1-1203.4Uv2Y3Ko/RESULT.json`, SHA `54eca0698fd8abf106bd99fd77795b4fa7a1520bd2ce09429e5f9c4e2493ae3f`.
- Assignment SHA `f608f435b656db59818b9c0125668da3ec843081234280398b2ffa119ded7c3e` and existing-implementation addendum SHA `f81dec9c1c129a282348257c1a514c835cf0e5f5f66430c594644f544675ef36`.
- Your ordinary lifecycle architecture, for interface consistency only: `product-candidate/PRODUCT-LIFECYCLE-ARCHITECTURE-R1.md`, SHA `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823`.
- Metadata architecture SHA `a45e67b3c23dcd8ff6abf159acdbb8527fa2bd6775243d7b393a6bfc46589e83` and accepted Core315/staging/runtime pins in the author RESULT.

## Review questions

1. Is the OR7 reuse matrix technically accurate and minimal: strict JSON/digests, nofollow/dirfd/inventory, durable writes/fsync/rename, release/environment verification, locks/CAS/journal/seals/retained previous; no fixture catalog/cache/inert home/old same-inode restore requirement?
2. Existing `scripts/friday_install.py`, `friday_native.py`, `friday_start.py`, related deployment files and existing pytest installer/recovery tests were explicitly added by owner addendum. Does the proposal adequately classify/reuse them, or would proposed `scripts/friday_release.py` become an unjustified parallel second installer? Require concrete existing-code gaps and minimal integration rather than wholesale rewrite or duplication.
3. Does version-independent artifact admission really allow new releases without installer code changes and without fabricated IDs/generations? Are artifact/native/project/variant/runtime/data-compatibility provenance and supported Linux environment boundaries sufficient?
4. Is physical layout correct: stable real `H/hermes-agent`, `H/plugins`, preserved user data/workspaces/caches, release store/admin evidence outside targets, retained previous and no selector-symlink trust path?
5. Are file transactions bounded and auditable: exact parent/identity checks, locks/fresh physical CAS, durable intent, P0 before earliest exposure, per-role transitions, commit/seal and fail-closed interruption/HOLD_UNKNOWN without unknown-effect replay?
6. Are recovery identities correctly separated: live CAS protects current transaction only; future B6 fresh-FS restore gets new local binding/provenance and does not rewrite historical receipts/journals/CAS or require old CAS equality?
7. Interface table §7 still mentions old causal job/terminal START evidence. Reconcile it with the new ordinary lifecycle architecture: normal current manager/process/product-health readiness, permanent start permit and UNKNOWN request outcome without B8 debug grammar/first-invocation proof. Historical B8 HOLD remains unchanged.
8. Are IC2 and recovery interfaces sufficient but not duplicative? Missing/incompatible metadata must stop before exposure/write; restored state never auto-starts.
9. Is the proposed offline package small and consistent with existing pytest/tmp_path conventions, with no Gateway/systemd/product execution or real install/restore? Identify any excess schema, CLI or module surface.

Return `REVIEW.json` with verdict PASS_ARCHITECTURE or concrete P0/P1/P2 HOLD, exact subject SHAs and source evidence. PASS permits only integration of the accepted architecture and later limited offline implementation; it is not install/native/integrated/live authority. Record live_effects=0 and RELEASE FREEZE unchanged.
