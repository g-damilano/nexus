# ND-05 Attestation Remediation Receipt — 2026-12-10

Lane scope: test-header additions only. Orchestrator is sole committer/pusher; this lane committed
and pushed nothing. Branch: `feature/web-control-centre-v01`. All lane work remains UNCOMMITTED at
slice end.

## Mission

Add the ND-05 routing-scope attestation header `X-Nexus-Routing-Scope-Attestation: nexus.routing-scope/1`
to authenticated requests in the failing ND-05 test population (11 files, 119 fence-caused failures at
before-state) so the feature branch returns to green, with before/after replay evidence sealed and this
receipt written. Header additions only — no assertion weakened, deleted or altered; no edits under
`src/nexus/`, `nexus/`, `server.py`, the harness, or L33/L36-owned files.

## Oracle decisions

1. **File-list typo corrected.** The mission listed `tests/test_management_credential_qualification_integration.py`,
   which does not exist. The real file (matching the L19 receipt and its 1-failure count) is
   `tests/test_credential_qualification_integration.py`; that file was used.
2. **Population is 11 files.** The frozen before-replay covers `tests/test_management_credential_onboarding_http.py`
   (1 failure) in addition to the 10 named files; it inherits the attestation via the shared `Requests`
   helper in `tests/test_management_profile_upload.py`, so it needed no edit.
3. **Fence contract read from source** (read-only): `src/nexus/management/qualification_fence.py` line 10
   `FENCE_CONTRACT = "nexus.routing-scope/1"`, line 11 `ATTESTATION_HEADER = "X-Nexus-Routing-Scope-Attestation"`;
   fenced ops `POST/PUT /api/services`, `POST /api/service-control/plan`, `POST /api/service-control/action`;
   refusal 403 `{"error": "Routing scope attestation is required.", "reason": <missing|ambiguous|invalid>}`.
   Fence runs AFTER session-auth 401 and CSRF 403, so pre-existing auth/CSRF-rejection assertions are unaffected.
4. **Editing idiom.** Import `ATTESTATION_HEADER, FENCE_CONTRACT` from `nexus.management.qualification_fence`
   and add `ATTESTATION_HEADER: FENCE_CONTRACT` to authenticated default/inline header dicts — never to
   unauthenticated or CSRF-rejection request builders.
5. **Shared-helper coverage (4 files, zero edits).** `test_management_events_http.py` and
   `test_management_events_config_failure.py` inherit via `Requests` from `test_management_service_control_http.py`;
   `test_management_profile_batch.py` and `test_management_credential_onboarding_http.py` inherit via `Requests`
   from `test_management_profile_upload.py`. Out-of-boundary importers of these helpers issue no fenced
   operations, so the default-dict change cannot alter their outcomes (verified before editing).
6. **`test_management_conflict_workspace.py`** needed no out-of-boundary edit: its `Browser` (imported from
   out-of-boundary `test_management_server.py`, NOT edited) merges caller headers into authenticated defaults;
   the file-local `headers` dict got the attestation, and the one headerless legacy expert call received an
   explicit `headers={ATTESTATION_HEADER: FENCE_CONTRACT}` argument.
7. **Intervening commits validated.** HEAD moved `aa88638a` → `fbb0f5c7` during the slice (orchestrator L33
   landing + status fold). `git diff --name-only aa88638a fbb0f5c7` touched ONLY L33-owned files and status
   docs — no contact with this population, the fence source, the harness, or the guard population. Before/after
   comparison valid.

## Changes (7 files edited; 4 inherited)

`git diff --stat`: 7 files changed, 18 insertions(+), 5 deletions(-). Content reviewed line-by-line:
imports and header-dict entries only.

| File | Change |
|---|---|
| `tests/test_management_service_control_http.py` | import + default-dict header in `Requests.request` (shared) |
| `tests/test_management_profile_upload.py` | import + default-dict header in `Requests.request` (shared) |
| `tests/test_management_security_review.py` | import + default-dict header in `LocalRequests.request` |
| `tests/test_state_recreation.py` | import + module-level `request()` headers dict |
| `tests/test_management_accounts_integration.py` | import + `Browser.request` inline headers dict |
| `tests/test_credential_qualification_integration.py` | import + `Browser.request` inline headers dict |
| `tests/test_management_conflict_workspace.py` | import + local `headers` dict + explicit headers on legacy PUT call |

Unedited (inherited): `test_management_events_http.py`, `test_management_events_config_failure.py`,
`test_management_profile_batch.py`, `test_management_credential_onboarding_http.py`.

## Results — before/after replay (mandatory pattern, per-file, exit codes captured)

Invocation per file: `$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P
scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE test file path>`.

| File | Before (fail/pass) | After | Exit (before → after) |
|---|---|---|---|
| `test_management_service_control_http.py` | 79 / 17 | 96 passed | 1 → 0 |
| `test_management_events_http.py` | 22 / 26 | 48 passed | 1 → 0 |
| `test_management_events_config_failure.py` | 6 / 16 | 22 passed | 1 → 0 |
| `test_management_profile_batch.py` | 4 / 97 | 101 passed | 1 → 0 |
| `test_management_profile_upload.py` | 2 / 41 | 43 passed | 1 → 0 |
| `test_management_security_review.py` | 1 / 29 | 30 passed | 1 → 0 |
| `test_state_recreation.py` | 1 / 36 | 37 passed | 1 → 0 |
| `test_management_accounts_integration.py` | 1 / 0 | 1 passed | 1 → 0 |
| `test_management_credential_onboarding_http.py` | 1 / 26 | 27 passed | 1 → 0 |
| `test_credential_qualification_integration.py` | 1 / 0 | 1 passed | 1 → 0 |
| `test_management_conflict_workspace.py` | 1 / 31 | 32 passed | 1 → 0 |

Totals: before 119 failed / 319 passed → after 0 failed / 438 passed; every after-total equals the frozen
before fail+pass per file. No failure was found that was NOT fence-caused; none required an out-of-boundary fix.

**Regression guard (unchanged population):** `test_server_qualification_fence.py` 7 passed, exit 0;
`test_management_server.py` 16 passed, exit 0 — 23-pass population intact.

**Guard lines** confirmed present in every run (before, after, and guard replays):
`Packaged imports: <repo>/src/nexus; offline guard active` and `Offline guard blocked events: []`.

Known unrelated baseline failure `test_connection_executor.py::test_probe_egress_identity_binds_interface`
is outside this population and untouched.

## Evidence (sealed; never edited in place)

Directory: `docs/web-control-centre/evidence/nd05-attestation-remediation-20261210/`

- `before-replay.txt` — frozen before-state at HEAD `aa88638a`: 11 files, 119 FAILED, per-file counts and
  exit codes, guard lines.
- `before-failed-tests.txt` — 119 FAILED test identifiers.
- `after-replay.txt` — after-state at HEAD `fbb0f5c7`: 0 failures, per-file counts, exit codes, guard lines.
- `regression-guard-replay.txt` — guard population replay, 23 passes, exit 0, guard lines.
- `boundary-record.txt` — scope record: edited/inherited files, forbidden-scope verification, fence-ordering
  safety, shared-helper safety, intervening-commit validation.
- `hash-record.txt` — FIRST seal attempt; contained two truncated/incorrect hash lines and garbled
  placeholders (credential_onboarding, conflict_workspace). Retained untouched per the no-in-place-edit
  rule; SUPERSEDED by `hash-record-authoritative.txt` (exact hashes generated directly from
  `git hash-object`, plus clean-status hashes of fence source, harness, and guard files).
- `hash-record-authoritative.txt` — authoritative blob hashes for all 11 in-scope files and the four
  unmodified oracle/harness/guard files.
- `source-verification-notes.txt` — fence constants verified verbatim, harness pattern, interpreter,
  HEAD progression, credential policy, mirror note.

## HOLD statements

- **No live-traffic or endpoint qualification claims.** All evidence is fixture-level HTTP-test replay only;
  no live VPN operation, no deployment, no server provisioning occurred. ND-05 attestation remediation here
  does NOT certify the qualification method and does not constitute human acceptance.
- **Mirror obligation NOT triggered.** Tests only; `nexus/` historical mirror untouched; mirror equality
  unaffected.
- **No merge, no main-branch contact.** Feature-branch work only; the orchestrator remains sole
  committer/pusher and owns any commit/push of this slice.
- L33 and L36 owned files untouched; untracked other-lane artifacts (`deployment-bootstrap-native-*`)
  untouched.