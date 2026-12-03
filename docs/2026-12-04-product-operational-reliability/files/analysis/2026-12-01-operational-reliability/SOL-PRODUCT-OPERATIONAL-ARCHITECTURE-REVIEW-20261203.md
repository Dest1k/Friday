# Sol — integrated product operational architecture review

**CONTROL:** `KIMI-SOL-PRODUCT-OPERATIONAL-ARCH-REVIEW-20261203-C1`.
**Scope:** independent integrated architecture review only. Kimi authored the integration; you did not. No code/tests/live/VM/DEV/Gateway/product/native/integrated execution, real backup/restore or installation. DeepSeek/Grok not used.

## Exact integrated subject

`analysis/2026-12-01-operational-reliability/product-candidate/PRODUCT-OPERATIONAL-ARCHITECTURE-R1.md`
SHA-256 `15da76956fde4023ee7461c39020d7a442a2b9f7702c74947882f1bb4f2f34a9`.

This integration stops isolated installer revisions. It incorporates the accepted component scopes and resolves your two remaining Installer R2 P1s at the integration layer; no new adapter/service/backup/metadata platform is introduced.

## Independently accepted component evidence

- Ordinary lifecycle R1 SHA `4b7ad90a3d78fe185c3d8b2d4d49008ff168e62a9bbe6de804652f605475c823`, independent PASS review `b44345c2d92be1929f7318b816f84bef8cefbaca62774bbd8d4e8ecbd535efdc`. You authored the component; use its independently accepted version as interface evidence, not a self-review substitute.
- Metadata R2 SHA `c7bfa169f2fe3fc14057448c22c977a3a52b1fe602be82dfd73b91690283f390`, independent PASS review `51433ed72e799fb78a0e25ff26ef9378bbfbce75dcaba18a2a76694f479aa045`, initial G1 only. G1 implementation is separately running and receives its own code review.
- Recovery R2 SHA `de332a6fcea100e84ca6a358648311fadcdfa67a952a21ec875e0dd4b92ba808`, independent PASS review `2c282361b636a9b48e269a37c404869231f8c1a93014f2e9c58a040cca8d34a3`, initial format-only G1 only. G1 implementation is separately running. G2–G4 require this integrated field-level acceptance.
- Installer R2 SHA `9a6f76a02aec4be0080b2813a78a5eaf6d2565c452686caaa50801171ebd5d55`; your review `d4cba7cac8daa46857e6ec8e8eb9f3616a9229b1043b28494a9dc5dfdf3a077c` passed most subpoints but retained FIRST-EFFECT-AND-TERMINAL-JOURNAL and P0-SOURCE-AND-TARGET-RECEIPT-INTERFACE P1s. Integrated §§4–6 are the proposed correction; do not require another isolated installer document.

## Integrated review questions

1. Pre-effect source binding/P0/IC2 and post-placement target receipt/seal are temporally distinct: P0 never needs the future target receipt; legacy handoff has real attributed source evidence without fabricated generation.
2. Recovery verifies/copies under the coordinator's continuously held coordination context without release/reacquire or a second conflicting exclusive flock. Serialized JSON is not a lock substitute; lost continuity fails closed.
3. J durable attempt intent precedes every H/stage/retire effect, including fresh install. Every effect has intent→effect→fsync→readback→journal boundary; unresolved J/initial-roster drift blocks EMPTY reuse and replay.
4. Local instance receipt and terminal commit seal have separate durable no-replace publication/readback and journal joins before FILE_COMMITTED; complete active+retained inventory remains mandatory. Fault cuts before first rename and between receipt/seal are covered.
5. Lifecycle quiesce receives source/current evidence; return-to-service receives target receipt+seal+fresh readback+target_write_possible latch with permit absent. Ordinary current READY remains separate from original RESPONSE_UNKNOWN and does not clear historical B8 HOLD.
6. IC2 ALLOW binds exact source/target release IDs, final manifests, declarations, source cut, P0 and operation; matching native/project/variant pins alone are insufficient.
7. Fresh install, existing/legacy upgrade and restored genesis are distinct. Restore creates fresh non-null local genesis/current/locks/CAS with previous=null, immutable old history and one canonical byte-identical provenance export; no auto-start/replay.
8. Offline implementation boundaries are correct: accepted Metadata G1 and Recovery G1 may proceed independently; installer/lifecycle and Recovery G2 synthetic work require this integrated PASS. G3/G4 and all real operations remain separately gated as written.
9. The existing sole installer dispatcher, real H/S/J layout, four recovery verbs, stock lifecycle permit and release/backup-owned metadata form a minimal ordinary-admin product without a second installer, service manager, backup framework or qualification infrastructure.
10. P0/P1, UNKNOWN/no-replay, post-Source424-write code-only rollback ban, OR7 immutability and every live/install/real restore admission remain intact.

Return `REVIEW.json` with verdict `PASS_INTEGRATED_ARCHITECTURE` or concrete P0/P1/P2 HOLD, exact subject/component SHAs and source reasoning. PASS permits only the explicitly bounded offline implementation scopes in integrated §8 and independent code reviews; it grants no live/native/integrated/real restore/install authority. Record live_effects=0 and RELEASE FREEZE unchanged.
