# ND-05 routing-scope qualification fence — slice receipt (L19)

Date: 2026-12-10. Branch: `feature/web-control-centre-v01`.
Base at slice start: `1702efa4` (L30 S1 landing). During the slice the
orchestrator landed `4067e09b` (docs-only status fold; no runtime code), so
the baseline comparison at `1702efa4` remains valid for runtime behavior.

**Status: everything below is UNCOMMITTED, left for orchestrator review.
Single agent — no independent-review claim. No commit/push/merge/deploy/live
VPN action taken.**

## Deliverables (git hash-object, verified byte-identical mirrors)

| File | Hash | Role |
|---|---|---|
| `src/nexus/management/qualification_fence.py` | `1e4e50e90fb2945cd67e35d8cd490a18174243de` | pure fence module (new) |
| `nexus/management/qualification_fence.py` | `1e4e50e90fb2945cd67e35d8cd490a18174243de` | mirror, byte-identical |
| `src/nexus/management/server.py` | `17bfda929eac08b1e3ab185c14bd84e2ebbe894f` | fence wired in `protect()` (modified) |
| `nexus/management/server.py` | `17bfda929eac08b1e3ab185c14bd84e2ebbe894f` | mirror, byte-identical |
| `tests/test_server_qualification_fence.py` | `4e758e4612a7ea711809346023ac752480efdb43` | frozen oracle tests (new, 7) |
| `tests/test_management_server.py` | `4f0bb452bbc94592a6769cbc4335a1d8c598a959` | 7 ND-05 requests now attested (modified) |

See `mirror-hash-verification.txt` for the raw `git hash-object` output.

## Contract decisions (frozen by the oracle tests)

1. **Header-based attestation**: `X-Nexus-Routing-Scope-Attestation: nexus.routing-scope/1`.
   Body-carried attestation is NOT valid (handlers reject unknown body fields).
2. **Fixed reason vocabulary** (never echoes caller text):
   `routing_scope_attestation_missing`, `routing_scope_attestation_ambiguous`,
   `routing_scope_attestation_invalid`. Refusal: 403 JSON
   `{"error": <fixed text>, "reason": <code>}` raised inside `protect()` so
   security headers still apply.
3. **Duplicate header lines → ambiguous** even when both values are valid;
   wrong/empty value → invalid; missing → missing.
4. **Placement**: after the CSRF block, before the instrumented-operation map;
   refusal raises before `request["management_event"]` is set → the no-event
   invariant holds structurally. Order: session-auth 401 → CSRF 403 → fence 403.
5. **Fenced operations (4)**: `POST /api/services`, `PUT /api/services`,
   `POST /api/service-control/plan`, `POST /api/service-control/action`.
6. **Oracle fixture note**: `expected_configuration_revision` must be the
   STRING `"0"` (`control_request` requires `str`; int raises ValueError → 400).

## Frozen oracle tests (7, `tests/test_server_qualification_fence.py`)

- `test_pure_evaluation_vocabulary` — pure evaluator, fixed codes only.
- `test_unattested_fenced_operations_refused_without_side_effects` — 403 +
  fixed reason; `/api/events` page byte-identical before/after (no-event oracle).
- `test_wrong_attestation_value_refused_and_body_is_not_attestation` — invalid
  value; body-carried attestation refused.
- `test_duplicate_attestation_headers_refused` — pair-list mock request via
  `CIMultiDictProxy` (dict merge cannot express duplicates); ambiguous.
- `test_attested_request_reaches_handler` — attested plan on fresh ledger →
  409 `service_not_managed` (any non-403 proves handler reached).
- `test_authentication_and_csrf_precede_fence` — 401/403 still precede fence.
- `test_unfenced_endpoints_unaffected` — no fence on other routes.

## Test results (safe_pytest harness, `J:\GitHub\nexus\.venv`, replay command
`python -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin …`)

1. **Required files** — `required-tests.txt`:
   `tests/test_server_qualification_fence.py` + `tests/test_management_server.py`
   → **23 passed**, 0 failed.
2. **Out-of-boundary impact sweep** — `cross-file-impact-sweep.txt`:
   12 test files issuing ND-05 HTTP requests → **119 failed / 329 passed** (448 total).
3. **Baseline, same population** — `baseline-same-population.txt`:
   detached worktree at `1702efa4` (pre-fence), same 12 files →
   **448 passed**, 0 failed. Worktree removed after capture.
4. **Failure attribution** — all 119 sweep failures are fence-caused:
   - `failed-test-list.txt`: all 119 FAILED node ids.
   - `failure-lines.txt` (`--tb=line`): 67 failures show the exact refusal body
     `{"error": "Routing scope attestation is required.", "reason":
     "routing_scope_attestation_missing"}`; the remainder are `403 == <expected>`
     status mismatches.
   - Ambiguous categories individually verified fence-caused:
     `events_http:186` (CancelledError stub never reached — refused pre-handler),
     `events_http:233/247` (0 recorded events — no-event invariant across files),
     `service_control_http:387` (task completes immediately — refused before
     control-lock block).
   - `representative-failure-tracebacks.txt`: full tracebacks for 6 tests across
     6 affected files.
   - Baseline 448/448 vs fenced 329/448 ⇒ delta is exactly the 119 fence
     refusals; no unrelated regression in this population.

## Out-of-boundary cross-file impact (FLAGGED — not fixed here)

Write boundary for this slice: fence src+mirror, `server.py`+mirror, the two
test files above, this evidence dir. The 11 test files below fail SOLELY
because their authenticated ND-05 requests lack the attestation header;
remediation is a follow-up slice (add `X-Nexus-Routing-Scope-Attestation` to
those requests) under separate authority:

- `tests/test_management_service_control_http.py` — 79
- `tests/test_management_events_http.py` — 22
- `tests/test_management_events_config_failure.py` — 6
- `tests/test_management_profile_batch.py` — 4
- `tests/test_management_profile_upload.py` — 2
- `tests/test_management_security_review.py` — 1
- `tests/test_state_recreation.py` — 1
- `tests/test_management_accounts_integration.py` — 1
- `tests/test_management_credential_onboarding_http.py` — 1
- `tests/test_credential_qualification_integration.py` — 1
- `tests/test_management_conflict_workspace.py` — 1

Known unrelated baseline failure (`test_connection_executor.py::test_probe_egress_identity_binds_interface`,
L23 baseline `896b1c0c`: 9 failed / 3604 passed) is outside this population and
was not touched. Other lanes' dirty/untracked files were not modified.
