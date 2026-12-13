# Inventory consumer correction — independent retest, 2026-12-13

**Status label: WORKING-TREE VALIDATION ONLY — not committed replay, not product
acceptance; source-qualified scope only.** Base HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (verified pre and post). Candidate uncommitted. No
staging/commit/push/browser/live/network/real-credential action. Only two NEW
artifacts written by this review (this receipt +
`docs/web-control-centre/evidence/inventory-report-consumer-independent-correction-20261213/`); prior evidence, receipts, status and register files
preserved immutable — including my 2026-12-12 consumer-independent receipt and
its 3 recorded defect gaps (C1 ×2 shapes, C2), which remain on record.

**Verdict: SOURCE-QUALIFIED for the tested scope.** The frozen corrected candidate
reproduces green on every requested population and my sealed 6-case critical
repro (run UNCHANGED) now passes 6/6 — both C1 shapes and C2 close. One
coordinator-judgment observation recorded (cancellation at the final publication
boundary; §4). No installed/UI journey claim, no product acceptance, no H/Q gate
closure.

## 1. Custody (frozen values verified pre and post, exact)

| File | SHA256 | Match |
|---|---|---|
| `src/nexus/management/inventory_review.py` + mirror | `321E11D8067AD916560883B7F830B2F195A54C64D9959073A73DBAC4B4C12DCF` | coordinator frozen value; mirrors byte-equal |
| `src/nexus/management/server.py` + mirror | `A94F0AA904AC5F7F3F88FF3EE855A0EA6E5E8023E4C79CA0D821A12A3CDCC5FB` | coordinator frozen value; mirrors byte-equal |
| `tests/test_inventory_report_http.py` | `96E38039B0D6B100D09BB5E85B3649EE8CC169A0C19EA986870FE1F91FCC1241` | coordinator frozen value |
| core `inventory_report.py` + mirror | `ADD4C0D8…4B9B9` | UNCHANGED from prior core-independent receipt → **prior core qualification (140P+15) stands; core heldouts NOT repeated** per directive |
| `tests/test_inventory_report.py` | `414ACE03…7A014E5` | UNCHANGED |

Harness `scripts/safe_pytest.py` unmodified; qualified preload `zt_real_loguru.py`
SHA256 `C56915F7…279934` verified (unchanged). Interpreter CPython 3.12.10.

## 2. Repair seams reviewed in actual source (not producer claims)

- **C1 repair:** `server.py:867–877` — the final `authority()` after
  `capture()` publishes is wrapped: on `HTTPUnauthorized` the handler calls
  `manager.inventory_review.withdraw_if_exact(token, result["baseline_id"])`
  (own-exact rollback; a newer publication preserved per
  `inventory_review.py:328–341` identity check) then re-raises the 401
  unchanged. Withdrawal corrects stored state; never delivery proof.
- **Cancellation guard:** `authority()` raises `asyncio.CancelledError` via
  `caller.cancelling()` at `server.py:848–849` and `:911–912` (baseline and
  changes handlers).
- **C2 repair:** `inventory_review.py:295–315` `_recheck_bound` resolves the
  ACTUAL current slot+session via `require_session` (401 path on loss) and
  compares `current_slot is not slot or current_session is not session` →
  fixed 409 `inventory_baseline_conflict` carrying the current opaque id.
  `changes()` rebinds at :460 (after scan I/O), :467 (after config I/O) and
  :474 (final, before publication), plus the baseline-identity recheck at
  :475–478. No stale self-compare remains.
- Ratified contract items (`inventory_baseline_required` 409 at
  `inventory_review.py:444–446`, previous_status/counts/unknown) observed in
  source as specified; not re-litigated.

## 3. Replays (canonical harness; exact commands in evidence JSON)

| Phase | Population | Outcome | Native exit | Guard |
|---|---|---|---|---|
| Population pin `--collect-only -q` | 5 files | 42 + **34** + 1 + 86 + 12 = **175** | 0 | — |
| Focused regression (includes consumer 34; single run, not duplicated) | 175 | **175 pass** (dots 72+72+31, zero F/E) | **0** | `[]` |
| ACR qualified (`-p zt_real_loguru`, PYTHONPATH per qualified method) | `test_account_change_review.py` | **78 passed in 9.43s** | **0** | `[]` |
| Sealed 6-case repro, run UNCHANGED from 2026-12-12 | 6 tests, temp dir | **6 pass** (was 3 pass / 3 fail) | **0** | `[]` |
| Cancellation feasibility (new code under check; 1 targeted fixture) | 1 test | pass; observation recorded | **0** | `[]` |

Retained warnings unchanged (pytest-asyncio loop-scope deprecation; accounts
integration `NotAppKeyWarning`). Harness note emitted: "isolated tempdir
cleanup incomplete (PermissionError); exit code reflects the pytest result" —
known harness cleanup note, not a test failure; native exits above are the
pytest results.

## 4. Critical checks reached; recorded observation (coordinator judgment)

**All three prior defect gaps CLOSED** by the sealed unchanged repro:
- C1 shape 1 (CSRF rotated mid-flight): final 401 AND baseline withdrawn from
  the slot (previous state restored).
- C1 shape 2 (transport closing mid-flight): same — 401, no stored baseline.
- C2 (slot supersession with different baseline id, canonical live): fixed
  409 `inventory_baseline_conflict` with `current_baseline_id` =
  superseding id; no stale diff delivered.

**Observation O1 — cancellation at the final publication boundary:** the
`caller.cancelling()` guard raises `CancelledError` at server.py:848–849, but
the withdrawal block at :867–877 catches ONLY `HTTPUnauthorized`, so a request
cancelled during scan I/O leaves the published baseline STORED with no
delivered response (repro prints `baseline_stored=True`). CAS recovery is the
contract-designed path (retried create → 409 revealing current id; client never
received the id). Recorded as an observation for coordinator judgment, NOT
claimed as a defect — cancellation is not authority loss, and the re-raise at
:890–891 plus slot release in `finally` are correct. First-failure capture of
the authoring seam (direct task cancellation surfacing at the pytest-asyncio
runner) preserved verbatim in temp; the fixture was restructured to a child
task without changing the code under test.

**Impact truthfulness (qualified, unchanged):** mixed explicit/legacy payload →
per-entry `"unknown"`, `affected_services_total=0`; the known explicit pair is
a lower bound fully subsumed by unknown — `total=0` must never be read as "no
saved service references the endpoint". Producer's 5 new consumer tests are
inside the 34/175 population.

## 5. Scope limits

Installed/UI journey, historical integration and commit authority remain open.
Mirror retirement not qualified (mirrors byte-equal, preserved). Foreign lanes
(CURRENT-STATUS.md, account-change-review independent files, static-log lane
`static/app.js`/`index.html`/`test_runtime_log_ui_contract.py`, producer
`inventory-report-consumer-correction-20261213` evidence dir) observed and
preserved untouched. Historical producer red-phase exits remain recorded claims.