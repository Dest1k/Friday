# Addendum to product installer architecture assignment

**CONTROL:** `KIMI-ASTRA-PRODUCT-INSTALLER-ARCH-ADDENDUM-20261203-C1`.
**Parent:** `KIMI-ASTRA-PRODUCT-INSTALLER-ARCH-20261203-C1` / assignment SHA `f608f435b656db59818b9c0125668da3ec843081234280398b2ffa119ded7c3e`.

Repository convention check found existing product implementation and tests that must be included in the reuse analysis before proposing new files:

- `scripts/friday_install.py` — existing finite installation/composition, failure receipts, conservative reconciliation, source verification and operator boundaries;
- `scripts/friday_native.py`, `scripts/friday_start.py`, `scripts/friday_ordinary_install.py` and adjacent deployment/systemd files as relevant;
- `tests/test_native_installer.py`, `tests/test_install_recovery.py`, `tests/test_installer_lifetime.py`, `tests/test_installer_boundaries.py`, `tests/test_installer_cli_diagnostics.py` and related existing tests. The project already uses pytest and synthetic `tmp_path` checks.

The architecture must explicitly classify useful existing functions/modules for reuse alongside OR7 primitives. Do not create a parallel second installer merely because the existing implementation is large or historically native-qualified in a different scope. Identify concrete defects/gaps for the new release-store/update/recovery purpose and propose the smallest extension/refactor only where justified. Preserve existing accepted behavior and tests; do not rewrite the installer wholesale.

This addendum does not authorize implementation before independent architecture acceptance and grants no live/install/native/integrated authority.
