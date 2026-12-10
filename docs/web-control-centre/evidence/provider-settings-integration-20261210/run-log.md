# Provider-settings integration — run log (slice R1, 2026-12-10)

All runs use the mandatory harness shape (offline guard active, packaged imports, absolute paths):

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE PATH>
```

Repository state for the sealed replay: branch `feature/web-control-centre-v01`,
HEAD `716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d`.

HEAD moved during this slice (checkpoint at slice start recorded `fbb0f5c7`; the orchestrator
landed L37 `ca5da693` and L39 `31c81aed`, then folded status at `716aacb4`). All sealed replay
numbers below come from ONE consolidated run performed at `716aacb4` after the landing fold,
so every figure derives from a single recorded tree state.

## Intermediate state (superseded, disclosed)

The first fresh replay after the initial implementation (before the `primary_action` fix)
recorded **1 failed, 12 passed, exit code 1**: sole failure
`test_pending_operation_leaves_the_surface_unchanged` at oracle line 152
(`assert None == 'complete'` — `primary_action` wrongly folded the pending override).
This was fixed by making `primary_action` row-derived (see disclosures.md item 2). The
consolidated run below supersedes this intermediate result.

## Consolidated sealed replay at HEAD 716aacb4

| File | Result | Exit | Guard lines |
|---|---|---|---|
| `tests/test_provider_settings_integration.py` (NEW oracle) | 13 passed in 0.69s | 0 | `Packaged imports: <repo>/src/nexus; offline guard active` / `Offline guard blocked events: []` |
| `tests/test_provider_setup_obligations.py` (R2 landed oracle) | 23 passed in 1.12s | 0 | same |
| `tests/test_provider_setup.py` | 32 passed in 1.43s | 0 | same |
| `tests/test_admin_password_auth.py` | 27 passed in 5.57s | 0 | same |
| `tests/test_provider_library.py` | 55 passed in 0.46s | 0 | same |
| `tests/test_management_server.py` | 16 passed, 1 warning in 1.10s | 0 | same |
| `tests/test_management_visual_contract.py` | 15 passed in 0.10s | 0 | same |
| `tests/test_management_workspace.py` | 75 passed in 0.33s | 0 | same |
| `tests/test_management_service_control_http.py` | 96 passed, 1 warning in 4.63s | 0 | same |

Totals: 13 (new oracle) + 23 (R2 obligations) + 32 (provider setup) + 284
(baseline five files 188 + service-control HTTP 96) = **352 passed, 0 failed, all exit 0,
offline guard `[]` in every run**. The historical "311" figure in
`provider-setup-state-v1.md` predates test-only additions; exact current per-file counts are
recorded above rather than a stale population label.

The two warnings are pre-existing `PytestDeprecationWarning` (asyncio fixture loop scope) from
`test_management_server.py` and `test_management_service_control_http.py`; unrelated to this
slice and not introduced by it.

Import resolution: every run printed `Packaged imports: <repo>/src/nexus` — the oracle and all
siblings import from `src/nexus`, not the `nexus/` mirror.
