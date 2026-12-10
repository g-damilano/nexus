# Genuine RED transcript (slice R1, 2026-12-10)

Provenance: this is a faithful transcript of the RED run recorded at slice time, BEFORE
`src/nexus/management/provider_settings_integration.py` existed. It is sealed as a transcript,
not a re-runnable artifact: re-executing the oracle after the source module landed would pass
by construction, and deleting the delivered source to reproduce the failure is outside this
lane's write boundary. The transcript is the pre-source oracle-before record.

Command (mandatory harness shape, absolute path):

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin H:\nexus-wcc-v01\tests\test_provider_settings_integration.py
```

Recorded result:

- Collection error: `ModuleNotFoundError: No module named 'nexus.management.provider_settings_integration'`
  at oracle line 14 (`from nexus.management.provider_settings_integration import ...`).
- **Exit code: 2** (pytest collection error; not 1 — no test executed).
- Guard lines present in the run:
  - `Packaged imports: <repo>/src/nexus; offline guard active`
  - `Offline guard blocked events: []`
- Import path resolved to `src/nexus` (not the mirror), confirming the module was genuinely
  absent from the packaged source tree at RED time.

Note: the RED was recorded against the pre-fix oracle version. The oracle's parametrized
four-case test was edited AFTER this RED (duplicate-keyword `TypeError` fix, kwargs merge at
line 88) — semantics-preserving, no assertion weakened. See disclosures.md item 1. The sealed
oracle blob hash (`6716d0c32cb3e833cea157ce718e9ee4620eefcd`) corresponds to the post-fix
version that produced the all-pass replay.
