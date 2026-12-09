# ND-04 local vertical journey — fixture-only slice receipt (2026-12-09)

Receipt: NEXUS-ND04-LOCAL-JOURNEY-FIXTURE-20261209-01
Base HEAD: 06b04ebb (feature/web-control-centre-v01); now atop 9640e66c (parallel ND-10/ND-07 landings, none touching these paths). Deliverables uncommitted — orchestrator commits.
Scope (one line): pure fixture-only projection of the trusted-local access-gate decision, Simple/Expert disclosure eligibility, and stable startup/launch posture per DEPLOYMENT-SPECIFICATION.md §0.8 ND-04 row (line 111); contract id `nexus.local-journey/1`.

## Owned paths (exclusive; nothing else touched)

| Path | Lines | Role |
|---|---|---|
| `scripts/management_local_journey.py` | 223 | Pure projection module; fixed vocabulary only; never inspects hosts/processes/sockets/files/state/env; all authority flags hardcoded False; `host_qualification=PENDING_AUTHORIZATION` |
| `tests/test_management_local_journey.py` | 324 | Frozen oracle written before module; 30 tests: gate precedence (loopback-qualified no-gate; remote gated; unknown/ambiguous/malformed fail closed BLOCKED; server profile keeps gate), disclosure eligibility (expert only on explicit request; simple default; unknown mode fail-closed), startup states (started / already_running / failed_start distinct; failed never running), adversarial sanitization (paths, credential URLs, arbitrary strings, 9 hostile canaries absent from every projection), determinism + non-mutation, all-False flags |
| `docs/web-control-centre/nd-04-local-journey-fixture-slice-20261209.md` | this file | Compact receipt |

## Exact replay (PowerShell, from repo root; `;` not `&&`)

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_local_journey.py; "EXIT=$LASTEXITCODE"
```

- Local-journey oracle: **30 passed**, exit 0, `Offline guard blocked events: []`.
- Regression (same command shape, `tests/test_management_routing_scope.py`): **33 passed**, exit 0, guard list empty — no regression.
- Orchestrator review finding (rev 01): `project_access_gate`/`project_local_journey` echoed raw caller-supplied `profile`/`invocation` strings. Fixed: tokens emitted only when the pair is a member of PAIRS, else None; oracle extended with a hostile-profile canary test and a fixed-vocabulary round-trip test (frozen oracle otherwise unchanged). Replay re-verified above.
- Single-agent implementation; orchestrator lands. No independent review claimed.

## PENDING_AUTHORIZATION gates (remain open; owned by qualified runs)

G06/G07/G09/G13/G14 — actual browser flow, real host reboot, live loopback qualification, negative remote/origin exposure tests, unchanged protected server path qualification. This slice projects decisions only; no live operation, deployment or acceptance implied.

## ND-04 comparison directive note (fixture-only)

Section 0.8 (line 118) requires comparing **actual task flows, not only static screenshots**. Flow-level comparison (install→first access→usable service on loopback, and remote-origin negatives) is deferred to qualified runs with actual browser/reboot observations. This seam projects gate/disclosure decisions only and must not be read as flow-comparison evidence.

## Next frontier

Qualified ND-03 shared-lifecycle/installer seam feeding real startup observations into `project_startup`; then authorized browser flow qualification for the access-gate decision under G06/G07/G09/G13/G14. No new module before that qualification.
