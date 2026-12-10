# Provider-setup obligations — run log (slice R2, 2026-12-10)

All runs use the mandated harness command shape (offline guard active, packaged imports, absolute paths):

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE PATH>
```

Repository state at slice time: branch `feature/web-control-centre-v01`, HEAD `5f074578`.
`src/nexus/management/provider_setup.py` and `nexus/management/provider_setup.py`: unmodified
(no diff vs HEAD; blob `8af801166a7e3875771020bdba9907173aea0a8f` on both copies).

## Run 1 — RED (oracle file, pre-fix oracle defects present)

Target: `tests/test_provider_setup_obligations.py`

Result: **3 failed, 20 passed**, exit code **1**. `Offline guard blocked events: []`.

Failures (all classified as oracle defects, not source gaps — see failure-classification.md):

1. `test_obligation_3_proof_expires_at_exact_boundary` — `DID NOT RAISE`
   (clock arithmetic defect: second `verify()` restamped `verified_until` from the current clock,
   so `now[0] += 2` stayed inside the fresh 300 s window.)
2. `test_obligation_4_provider_drafts_are_independent` — wrong expected phase
   (`credentials_required` is the no-row phase; a staged row is `sample_required`.)
3. `test_obligation_5_completed_setup_is_terminal_against_cancel` — `cancel_owner(OWNER)` erased
   the completed `setup_simulated` marker (oracle over-specification; see classification).

Only a pytest-asyncio `PytestDeprecationWarning` (unset `asyncio_default_fixture_loop_scope`) appeared;
harmless, pre-existing across the population.

## Run 2 — GREEN (oracle file, after the three in-test fixes)

Target: `tests/test_provider_setup_obligations.py`

Result: **23 passed**, exit code **0**. `Offline guard blocked events: []`.

## Run 3 — frozen sibling replay (R2 verification requirement)

Targets: `tests/test_provider_setup.py`, `tests/test_provider_library.py`, `tests/test_provider_library_read.py`

Result: **95 passed**, exit code **0**. `Offline guard blocked events: []`.

## Collection sanity check

`--collect-only` on the oracle file: 23 nodes listed, exit code **0**
(a pipeline `Select-String` wrapper reported 1; re-run without the wrapper confirmed 0).
