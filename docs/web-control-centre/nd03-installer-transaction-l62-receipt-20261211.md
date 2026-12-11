# ND-03 install-transaction producer slice — lane L62 receipt (2026-12-11)

Lane: L62 (BUILD). Sole committer: orchestrator — this lane made NO commits or
pushes. All changes below are staged in the worktree for the orchestrator.

## Scope and mandate

Per `nd-compliance-reconciliation-l59-20261211.md` Sec.3 item 2, the smallest
ND-03 gap after the landed lifecycle contract is **idempotent/resumable
install-transaction logic consuming the frozen `deployment_profile_contract()`
without redefining it**. This slice implements exactly that: a new additive
producer seam plus fixture tests. No host execution, no systemd adapters, no
live behavior, no docker operations (a concurrent lane owns docker).

## Deliverables

1. `scripts/management_deployment_transaction.py` (new) — additive contract
   `nexus.deployment-transaction/1`:
   - `install_transaction_contract(profile, invocation)` — resolves through the
     single canonical chain transaction → `lifecycle_contract` →
     `deployment_profile_contract` (consumed, never duplicated); declares the
     8 ordered install steps mapped to DEPLOYMENT-SPECIFICATION.md line 23, the
     4-entry matrix, and the retry/resume semantics.
   - `classify_install(observed, profile, invocation)` — the ND-03
     fresh/existing/conflict/failed matrix, classified strictly through the
     frozen `evaluate_lifecycle` phases. Key subtlety: the frozen evaluator's
     `failure_not_recorded` conflict means only "not a failed entry" and must
     not mask fresh/existing classification; `failed_installation_claims_ready`
     is the genuine failed-entry conflict.
   - `open_transaction(...)` — conflict entries never open a ledger; a recorded
     failure opens as retryable `failed`; identity is pattern-bounded and
     caller-owned.
   - `record_step(...)` / `retry_step(...)` — effects recorded at most once;
     retrying a recorded-OK step replays the identical outcome/code with
     `replayed: True` and zero ledger/effect change (a conflicting caller
     re-evaluation cannot corrupt the record); completed ledgers never revive.
   - `resume_transaction(ledger, identity)` — exact-identity match (spec line
     29, "not by blind rerun"); resumes at the first step not recorded OK (k,
     never zero); completed ledgers return an idempotent completion outcome.
   - All seven lifecycle FLAGS hardcoded False in every result; caller
     identities/evaluation content never echoed; evaluation codes pattern-
     bounded to snake_case identifiers so secret material cannot ride a code.
2. `tests/test_management_deployment_transaction.py` (new) — 71 fixture tests
   covering contract declaration, the matrix, opening gating, record/retry
   idempotence (no duplicate effects), resume-at-k and exact-identity resume,
   malformed-ledger fail-closed across all three operations, no-echo, and
   all-False flags, parametrized over the three frozen profile/invocation pairs.

Evidence: `docs/web-control-centre/evidence/nd03-installer-transaction-l62-20261211/`
(test-results.txt with verbatim guard lines, design-notes.md, mirror-parity.txt,
pins.txt).

## Frozen custody

- `scripts/management_deployment_lifecycle.py` blob `035a567c3bdd7f58f1bb8966cceee68bbb24ea07`
  — unchanged, byte-identical to the pin in deployment-lifecycle-v1.md.
- `tests/test_management_deployment_lifecycle.py` blob
  `09224f00454c1436901765995310525852ceb295` — unchanged.
- New module blobs (untracked; for orchestrator commit):
  `scripts/management_deployment_transaction.py` → `6c8fea8b5419b219569727adc58010c29a2c619b`;
  `tests/test_management_deployment_transaction.py` →
  `b78e9c1de5caa19db5ffb5c6979543596adb4cff`.

## Test results (exact harness, verbatim)

Command form: `J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py
-q -o addopts= -p pytest_asyncio.plugin <nodeid>` (never bare pytest).

| Population | Result | Guard lines |
|---|---|---|
| New `tests/test_management_deployment_transaction.py` | **71 passed**, exit 0 | `Packaged imports: <repo>/src/nexus; offline guard active` / `Offline guard blocked events: []` |
| Baseline `tests/test_management_deployment_lifecycle.py` re-run | **50 passed**, exit 0 (unchanged from landed baseline) | same, verbatim |
| Adjacent `test_management_deployment_native_transaction.py` + `test_management_deployment_preflight.py` | **93 passed**, exit 0 | same, verbatim |
| Adjacent `test_management_topology_preflight.py` + `test_management_bootstrap_journey.py` | **87 passed**, exit 0 | same, verbatim |

**Delta attribution:** the lifecycle baseline is exactly 50 passed before and
after — zero existing tests changed, broken or removed; the delta is purely the
added 71-test population. Full verbatim outputs captured in
`evidence/nd03-installer-transaction-l62-20261211/test-results.txt`.

## Mirror parity

`scripts/` is deliberately outside both `src/nexus` (packaged) and `nexus/`
(mirror) — per `tests/test_log_access_seam.py` line 458 — and this lane changed
no `src/nexus` or `nexus/` file, so mirror parity is N/A for the change itself.
A whole-tree SHA-256 scan of all 97 `src/nexus`↔`nexus/` pairs recorded
**pairs=97 diffs=0** at capture (evidence/mirror-parity.txt).

## Credential scan

Regex scan of both new files for credential-literal patterns: zero matches.
No credential material appears anywhere in this slice; test fixtures use
non-secret placeholder strings only.

## Boundary confirmation

- Untouched: `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, ledger
  files, other lanes' receipts/evidence, `src/nexus/management/server.py`,
  `index.html`, ND-08 status-projection modules/tests (L61-owned), docker.
- Concurrent-lane worktree changes (L61 status route, topology preflight,
  server.py pairs) observed in `git status` and left untouched; HEAD moved by
  orchestrator doc commits only during the lane (f0f52fa7 → 2514237e), touching
  no file this lane depends on.
- The ND-06 native consumer HOLD (cause UNKNOWN) stands untouched; nothing in
  this slice qualifies a real host or consumer.

## Non-claims

- No H2/H3 closure claim. No installer one-script artifact claim (the
  bootstrap-path packaging work is ND-07's; this is contract/producer level).
- No ND-03 closure: the matrix classification and transaction semantics are
  fixture-qualified only; host-level qualification remains outstanding.
- The UX acceptance register is untouched; no acceptance is inferred.

## Status

Complete for the bounded slice. Orchestrator to commit and verify remote
readback. Blockers: none within lane scope.
