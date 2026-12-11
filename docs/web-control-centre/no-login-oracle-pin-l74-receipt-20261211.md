# No-login oracle pin — L70 minor unpinned item (lane L74, BUILD)

Receipt: NEXUS-NO-LOGIN-ORACLE-PIN-L74-20261211-01
Date: 2026-12-11. Branch `feature/web-control-centre-v01`. Orchestrator is the
sole committer; this lane committed and pushed nothing. Writes restricted to
`tests/test_management_no_login_posture.py`, this receipt, and the evidence dir
below. No docker; no live/deployment activity; the transaction suite (lane L72)
was not run — only the no-login suite.

## Pin

- HEAD at lane start (pin recorded): `bb2d0747f542fe18bb73ae20d09b0eb5d1cc552b`.
  The branch advanced during the lane from concurrent lanes (orchestrator
  commits); HEAD at this lane's final verification: `0fefb1823694ca5d74cc99fa8a7a7a04634b5cdc`.
- Module blob invariant across both: `HEAD:scripts/management_no_login_posture.py`
  = `bb2d0747f542fe18bb73ae20d09b0eb5d1cc552b` at start AND at `0fefb182`;
  working copy `git hash-object` = same; `git diff HEAD --
  scripts/management_no_login_posture.py` empty at both. The module is
  byte-unmodified at landing (`evidence/.../module-unmodified-l74.txt`).

## Finding addressed (L70 citation)

`docs/web-control-centre/independent-review-l70-receipt-20261211.md`, Q1 "minor
unpinned items": `project_disclosure_binding`'s non-dict `observed` branch
(scripts/management_no_login_posture.py, module lines 319–322) "has no test".

## Pinned behavior (observed, not assumed)

Executed the module over eight non-dict inputs (`None`, `"expert"`, `42`, `3.5`,
`[]`, `True`, `b"expert"`, a set) before writing any test
(`evidence/.../observed-behavior-l74.txt`). Observed: **uniform fail-closed
outcome, no exception** — `mode="simple"`, `posture="fail_closed_default"`,
`code="fail_closed_default"`, `expert_disclosure_eligible=False`,
`privileges_granted=False`, plus the base authority denials (contract id,
`PENDING_AUTHORIZATION`, gates G06/G07/G09/G13/G14, `live_posture_changed=False`,
`transition_authorized=False`, all 9 FLAGS False). Since the behavior IS
fail-closed, it was pinned per the lane mandate; no contract defect requiring
orchestrator decision was found.

Three tests appended as a clearly-labelled section "--- 8. L70 oracle pin:
project_disclosure_binding non-dict input path ---" (diff in
`evidence/.../test-diff-l74.txt`):

1. `test_l70_nondict_observed_fails_closed_uniformly` — exact fail-closed
   vocabulary for all eight non-dict inputs.
2. `test_l70_nondict_observed_carries_denied_authority` — `_assert_denied_authority`
   holds for every non-dict input.
3. `test_l70_nondict_observed_never_raises_and_never_echoes` — hostile canary
   strings and `object()` as input: no raise, fixed vocabulary, no canary echo.

## Test results

Exact harness, never bare pytest:
`$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_no_login_posture.py`

- **45 passed** (42 existing + 3 new), **0 failed, 0 regressions**, exit 0
  (`evidence/.../test-output-l74.txt`).
- Guard lines present verbatim: `Packaged imports: <repo>/src/nexus; offline
  guard active` and `Offline guard blocked events: []`.

## Mirror parity

N/A — tests/ only; `src/nexus` and `nexus/` mirrors untouched by this lane.

## Credential scan

CLEAN. Pattern scan (URL-userinfo passwords, PEM private-key headers,
assignment-style secrets, AWS/GitHub/OpenAI token shapes) over the modified
test file and all evidence files found no credential literals; the only
credential-shaped strings remain the pre-existing disclosed fixture canaries on
`.invalid` (test lines 55–65). No credential literals written by this lane.

## Boundary confirmation

Written by this lane, exactly:
- `tests/test_management_no_login_posture.py` (appended section 8 only)
- `docs/web-control-centre/no-login-oracle-pin-l74-receipt-20261211.md`
- `docs/web-control-centre/evidence/no-login-oracle-pin-l74-20261211/`
  (`module-unmodified-l74.txt`, `test-diff-l74.txt`, `test-output-l74.txt`,
  `observed-behavior-l74.txt`)

No CURRENT-STATUS, ledger, acceptance register, receipt of other lanes, module
files, or `tests/test_management_deployment_transaction.py` (lane L72's
concurrent file) modified or read for editing. No commits, no pushes, no docker.

## Non-claims (explicit)

- No auth switch: no route, session-gate or server change; the module remains a
  pure fixture-only seam.
- No H4 closure; no gate advancement (G06/G07/G09/G13/G14 remain open);
  host qualification stays PENDING_AUTHORIZATION.
- The contract remains fixture-only: these tests pin projection behavior over
  fixture inputs, never a host observation or readiness.
- The acceptance register was not touched; no method certification or human
  acceptance by inference.
- No live/deployment/native-method authority exercised or implied; no live
  server provisioning.
- Only the no-login suite was replayed (45 tests); the full regression population
  was not re-run by this lane.
