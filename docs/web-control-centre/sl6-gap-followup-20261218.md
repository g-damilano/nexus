# SL-6 gap follow-up receipt — 2026-12-18 (test-only slice)

Branch `feature/web-control-centre-v01`, HEAD `70793e5c` at slice start. No commit,
no push, no fetch, no stash interaction. Production and existing-test files are
read-only in this slice; exactly two files were created:

- `tests/test_sl6_gap_followup.py` (new verification tests)
- `docs/web-control-centre/sl6-gap-followup-20261218.md` (this receipt)

## Scope

Close the first two recorded gaps from the SL-6 landing
(`docs/web-control-centre/CURRENT-STATUS.md`, SL-6 entry "Recorded gaps", :5182):

- **Gap 1** — `action_impact_preview` not proven at the HTTP wire end-to-end
  (server.py passes `manager.control.snapshot()` verbatim through
  `GET /api/service-control`, but no test asserted the field crosses serialization).
- **Gap 2** — the `_intent` exception branch (`explicit_membership_required` →
  start preview null, `src/nexus/management/service_control.py:103-104` and the
  per-action swallow at :285-286) not directly tested.

These are verification tests against already-landed behavior; all passed on
first run with no production mutation.

## What each test proves

### Gap 2 (manager level, synthetic rig adapted from `tests/test_service_control_impact_preview.py:39-101` / `tests/test_managed_control_review.py`; no cross-file fixture imports)

1. `test_intent_membership_branch_raises_recorded_control_error` —
   rewrites the rig's saved configuration so service `a` carries an explicit
   empty `endpoint_ids` list (a saved, inactive selection the store serves and
   validates, per `ServiceConfig` semantics). Asserts:
   - the store serves the row with `endpoint_ids == []`;
   - `ManagedServiceControl._intent(desired, "a")` raises
     `ControlError` with `status == 409` and `reason == "explicit_membership_required"`
     (the recorded branch, directly);
   - control: an intact-membership row (`b`) in the same document yields a
     `ServiceIntent` with the exact endpoint tuple.
2. `test_membership_branch_nulls_start_preview_with_computed_siblings` —
   retains a resource for `a` through the sanctioned manager path (`act()` start),
   then rewrites the saved membership to empty and calls `snapshot()`. Asserts:
   - `snapshot()` returns normally (never raises from preview computation);
   - row `a`: `action_impact_preview["start"] is None` (the exception branch
     fired and was swallowed per-action), while `stop` and `reconnect` previews
     are computed independently from the retained resource (non-null, each with
     exactly the five preview keys) — proving the null is the membership branch,
     not a blanket null;
   - control: row `b` (intact membership) has a non-null start preview in the
     same snapshot;
   - all pre-existing row keys remain intact (exact `ROW_KEYS` set).

### Gap 1 (HTTP wire, harness adapted from `tests/test_management_service_control_http.py`: password-first state, `CONTROL = "/api/service-control"`, `create_app` + `app.freeze()` + `app._handle(request)` with real bytes through aiohttp `Request.read/json`, session/CSRF/attestation headers, `control_factory` capture seam)

3. `test_action_impact_preview_crosses_the_real_http_wire` — builds a real
   `ManagedServiceControl` (synthetic bound adapter, two services `a`/`b`
   sharing `east:alpha`, synthetic profile under the canonical state profiles
   path) over the canonical store via the `control_factory` seam, serves it
   through the real `create_app` request handler, and asserts through actual
   JSON responses:
   - `GET /api/service-control` without a session → 401 (auth replicated as in
     the existing file's snapshot test); after login → 200 with
     `Cache-Control: no-store`;
   - unmanaged wire snapshot: every service row carries
     `action_impact_preview`; start non-null, stop/reconnect null (no retained
     resource yet);
   - both services are started through the real `POST /api/service-control/action`
     endpoint (`outcome == "completed"`), so the managed wire snapshot carries
     retained resources and shared-fact content;
   - every wire row: `ROW_KEYS` (service_id, desired, applied, retained_intent,
     applied_scope, runtime_applied, operation_pending, cleanup_required,
     observed) all present, and the wire row key set equals the same manager's
     `snapshot()` row key set exactly;
   - every non-null preview on the wire: exact key-set equality with
     `{shared_endpoint_services, routing_dependents, untracked_shared_use,
     requires_acknowledgement, impact_complete}` after the JSON round-trip —
     the meaningfulness pin: a field that failed to serialize fails here;
   - field-by-field parity: each wire preview equals the same manager instance's
     `snapshot()` preview for every action (parity, not hardcoded);
   - no `impact_token`, `allowed` or `blocker` key anywhere inside any preview
     (recursive key scan of the wire JSON structure);
   - non-trivial facts crossed the wire, not only empty containers: row `a`'s
     stop preview carries `shared_endpoint_services == ["b"]`,
     `routing_dependents == ["b"]`, `requires_acknowledgement is True`,
     `impact_complete is True`;
   - the raw response text contains the serialized `"action_impact_preview"` key.

## Commands and results (exact)

Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
(all runs from repo root `H:\nexus-wcc-v01`).

1. Guard self-check:
   `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py --check-guard`
   → exit 0; output:
   `Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution`
2. New file, standalone:
   `...python.exe -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_sl6_gap_followup.py`
   → **3 passed**, 1 warning (pre-existing `NotAppKeyWarning` from
   `server.py:943`, also emitted by the existing HTTP population; production is
   read-only in this slice, not addressed); `Offline guard blocked events: []`.
3. Unchanged re-run (exact commanded form):
   `...python.exe -B -P scripts/safe_pytest.py -q -rs tests/test_service_control_impact_preview.py tests/test_management_service_control_http.py`
   → exit 0, all 104 collected tests passed (no failures/errors reported);
   `Offline guard blocked events: []`. Note: the configured `addopts = "-q"`
   plus CLI `-q` double-quiets pytest and suppresses the final count line, so
   exact counts were recorded via per-file runs of the same command with
   `-o addopts=` (deviation noted below):
   - `... -o addopts= -q -rs tests/test_service_control_impact_preview.py`
     → **8 passed** (unchanged), guard events `[]`;
   - `... -o addopts= -q -rs tests/test_management_service_control_http.py`
     → **96 passed**, 1 warning (the same pre-existing `NotAppKeyWarning`),
     guard events `[]`.

Guard events: `Offline guard blocked events: []` on every run; no network,
subprocess or DNS events occurred.

## NOT-CLAIMED

- Recorded gap (3) — real-browser rendering of the per-action classification
  paragraph (`nx-muted` class contract + vm-DOM only) — remains unverified.
- Recorded gap (4) — live adapter `routing_dependents`/`reconnect_blocked`
  queries — remain unverified (synthetic runtimes only; the wire test's
  dependent facts come from the synthetic adapter over a synthetic runtime).
- No UX-acceptance-register row closure; no human acceptance; no
  installed-app/live/browser-visual qualification.
- No production code changed. `git status --porcelain` evidence: the only new
  entries attributable to this slice are `tests/test_sl6_gap_followup.py` and
  this receipt; `src/**`, `nexus/**`, other `tests/**` and `scripts/**` are
  untouched. The pre-existing dirty log files (`nexus_debug.log`,
  `nexus_info.log`) and the pre-existing untracked evidence/docs/scripts/test
  entries from earlier slices were present before this slice started and were
  left as-is (logs intentionally left dirty per directive).
- No commit, no push, no deployment, no live change.

## Deviations

- The commanded unchanged re-run form (`-q -rs` without `-o addopts=`) suppresses
  pytest's final count line because the project `addopts = "-q"` merges with the
  CLI `-q`. The command was executed exactly as commanded (exit 0, zero
  failures); per-file `-o addopts=` runs were added solely to record exact
  counts (8 and 96). No other deviation.
