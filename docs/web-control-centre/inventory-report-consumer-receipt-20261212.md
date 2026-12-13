# Inventory report consumer receipt — HTTP handlers + review session store (2026-12-12)

## Batch identity

- Repository: `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01`
- Base HEAD: `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (verified via `git rev-parse HEAD`)
- Governing contract: `docs/web-control-centre/inventory-change-report-contract-20261212.md` (v3.1)
- State: all changes uncommitted; no commit/staging/push/merge performed (not authorized)

## Scope (exactly as authorized)

| File | Status | SHA256 (post-remediation) |
|---|---|---|
| `src/nexus/management/inventory_review.py` | EDITED — D1–D3 remediation (authority callback, canonical expiry, rollback, impact truthfulness) | `26F0AAA1B6F7911DE7B698B572F0FA312875C3BA076E354E490C365CE2F614D0` |
| `nexus/management/inventory_review.py` | EDITED — root mirror (byte-identical, hash-verified) | same hash |
| `src/nexus/management/server.py` | EDITED — +145/−0 lines vs base (handlers, routes, purge hooks, canonical authority) | `BFAEF56EDE6B89F2C68085BEA9B6110CA89C6CD01CAB4763883377CE5AAD4546` |
| `nexus/management/server.py` | EDITED — root mirror (byte-identical, hash-verified) | same hash |
| `tests/test_inventory_report_http.py` | EDITED — 29 consumer HTTP tests (21 + 8 remediation tests) | `CE826C514070B543600B24B09442F24D7D4FEF47B18543D506AFEAEFED8CC5C2` |

Pre-remediation hashes (superseded, recorded for custody): inventory_review.py
`C9FE58AFA02741A30365412B110C5D6589FA87BFADDFF9F4FB0121EEF8757708`, server.py
`84AF3B8776E83E365BC469BA1A41B89EA7FC98580F037AF20218CADC47E84461`,
test_inventory_report_http.py
`0E23FF98CE1F8C01AA786387EC83ABE71B3270B117274AF36013CF58F553E84E`.

Untouched (verified via `git status` and diff review): reviewed `inventory_report.py` core,
`tests/test_inventory_report.py`, `configuration.py`, `accounts.py`, `service_control.py`,
registry, all prior receipts/evidence, contract document, `scripts/safe_pytest.py` harness,
`CURRENT-STATUS.md`, and all foreign untracked work (account-change-review files).

Foreign intervening work preserved: `git status` shows exactly the batch files above plus the
pre-existing modified/untracked entries from earlier batches; nothing was reverted or absorbed.

## What was implemented

1. **`POST /api/inventory/baseline`** — body strictly `{"expected_baseline_id": null}` or
   `{"expected_baseline_id": "<id>"}`; CAS checked **before** scan and **under lock** at
   publication. Eight digest-keyed review slots; invalid slots purged at every
   session-invalidating site; live owners never evicted; capacity exhaustion → 409
   `inventory_baseline_slots_full` (contract §5). Restart with no baseline → 409; invalid
   session → 401. Same-session conflicts disclose the current opaque baseline ID only.
2. **`POST /api/inventory/changes`** — body strictly `{"baseline_id": "<id>"}`; immutable
   comparison against the captured baseline. Response per contract §6 allowlist: top-level
   `contract`, `baseline_id`, `captured_at`, `scan_complete`, `scan_reasons`, `consistency`,
   `changes` (per-entry `affected_services`, `counts`, `impact_truncated`,
   `detail_truncated`); no top-level impact block, no `evicted_count`.
3. **`GET /api/inventory`** — byte-shape unchanged (verified by `test_old_get_shape_unchanged`).
4. **Review session store** (`ReviewSessionStore`) — digest-keyed only, no raw token retention;
   API: `ensure`, `resolve`, `revoke`, `revoke_others`, `purge`, `purge_all`, `capacity`,
   `slot_of`, `release`, static `digest_of`. Purge hooks wired at bootstrap login,
   `initialise_admin`, logout (`revoke`), revoke-others (`revoke_others`) — all preserving the
   existing ACR/provider hooks.
5. **Saved impact** — explicit `endpoint_ids` on committed service rows only; a legacy row
   (`endpoint_ids` None, including port-only listeners), an absent config store, or a raising
   snapshot yields an explicit per-entry `"unknown"` state (§7) — never silently skipped into an
   empty exact result; no region inference; 64-row emission cap with truthful truncation (true
   total counted across all (service, endpoint) pairs); 64 KiB cap measured against the ACTUAL
   encoded response (aiohttp default `json.dumps` separators + UTF-8) with a bounded counts-only
   fallback; per-change `affected_services` lists; runtime impact never presented
   (`recorded_applied_revision` stays a saved claim, not proof).
6. **Clock recheck** after every await and after expensive scan/config I/O; the canonical login
   expiry is the only session clock; no unbounded registry construction.
7. **Body parsing** — `_json(request, strict_constants=True)` rejects duplicate keys, non-dict
   bodies, and JSON constants; handlers map `web.HTTPBadRequest`/`HTTPUnsupportedMediaType` to
   fixed 400 `ControlError`.
8. **Reason codes** — contract-defined (`inventory_baseline_conflict`,
   `inventory_baseline_slots_full`, `inventory_scan_incomplete`, policy-changed) plus one
   consumer-layer addition `inventory_baseline_required` (pending contract-owner ratification).
   The unjustified consumer codes `inventory_review_session_expired` and `inventory_session_invalid`
   are REMOVED (session loss is the canonical 401), and `inventory_baseline_missing` is replaced
   by `inventory_baseline_required`. Session authority loss is never a consumer reason code and
   never 409 baseline state.

## Test-first record

- Red phase established before implementation: initial run of the new HTTP suite failed at
  login for all tests (fixture-level 400), proving the suite exercises real middleware paths.
- Fixture diagnosis (not oracle weakening): the mocked request transport lacked
  `get_extra_info=Mock(return_value=None)`, making `request.remote` a Mock and producing 400;
  fixed the fixture to match the qualified pattern used by `tests/test_account_change_review.py`.
- Oracle assertions unchanged after diagnosis; two test-side errors were corrected (an incorrect
  unchanged-endpoint listing assertion; a missing `port_map` population), plus a synthetic
  one-time bootstrap-token re-issue helper so re-login tests exercise real expiry/purge paths.
- One real module defect found and fixed by the tests: `_saved_impact` deduplicated
  (service, endpoint) pairs incorrectly and early-broke, undercounting the true impact total.
  Fixed to count every pair and cap only the emitted list (truthful truncation).

## Integrator defect remediation (D1–D4, 2026-12-12)

The integrator actual-source review of the inventory consumer batch reported four defects.
All fixes are in owned consumer files only (`inventory_review.py`, `server.py`, their mirrors,
this test file, receipt + evidence); core `inventory_report.py`, `configuration.py`,
`admin_auth.py`, the contract document and the harness are untouched.

**Red phase (before source edits).** 8 new/rewritten tests failed against the pre-fix source:
13 failed / 16 passed, exit 1, guard blocked events `[]`. Exact red observations (line numbers
refer to the test file at red time):

- `:704` / `:730` — mid-flight canonical loss did not purge the review slot
  (`_Slot(...) is None` failed): no digest-keyed authority recheck existed.
- `:759` — expiry during the config read returned 200 instead of canonical 401.
- `:801` — concurrent baseline replace during `report_changes` delivered a diff (200) instead
  of the fixed 409 conflict.
- `:841` — legacy config row silently skipped into an exact result
  (`['svc-east']` instead of `'unknown'`).
- `:899` — unreadable config produced an empty exact result (`[]` instead of `'unknown'`).
- `:922` — `KeyError: 'previous_status'` (per-row baseline status absent).
- Plus the pre-rewritten tests still expecting the removed reason codes
  (`inventory_baseline_missing` → now `inventory_baseline_required`) and the old 5-arg
  `_response_payload` signature.

**D1 — session authority expiry/clock (fixed).**
`InventoryReviewOrchestrator` now takes a digest-keyed `authority` callback
(`Callable[[str], float | None]`); `server.py` supplies `session_expiry_by_digest`, which reads
the canonical store (in-memory `manager.sessions`, or the persisted admin store via the public
`load()["sessions"]` when admin is configured) and returns None for revoked/expired/unknown —
including external admin revokes — with no raw-token retention. `ensure_slot` inherits the ACTUAL
canonical login expiry (`expires_at=fresh[0]` from `manager.session`) and refuses an
already-expired expiry with `SessionAuthorityLost` creating NO slot. Every recheck
(`require_session` at entry, after the scan, under the publication lock, after config I/O, and
before response publication) consults the authority; loss lazily purges the slot (digest-only)
and surfaces as the canonical 401 `web.HTTPUnauthorized(text="Local login required.")` — never a
consumer reason code, never 409 baseline state. Rollback: `_Slot.published` records
`(published_id, previous_baseline, previous_id)`; `withdraw_if_exact` restores the previous state
only while the slot still holds exactly that publication, so a final serialize failure rolls back
ONLY the just-published baseline and preserves a newer one (handler wraps `web.json_response` in
`try/except (TypeError, ValueError)`).

**D2 — baseline identity recheck before delivery (fixed).** `changes()` captures the baseline
reference, then after the expensive scan/config rechecks `session.baseline is baseline` and
`session.baseline_id == baseline.baseline_id` before delivery; a concurrent replace (including
deterministic hook mutation) is a fixed 409 `inventory_baseline_conflict` disclosing only the
current opaque id, with no diff delivered.

**D3 — saved-impact truthfulness (fixed).** `_saved_impact` returns
`(affected, total, truncated, unknown)`: config store absent OR `snapshot()` raising OR ANY
legacy row (`endpoint_ids is None`, incl. port-only `service_id: None`) ⇒ every changed
endpoint's `affected_services` is the explicit string `"unknown"` (contract §7 vocabulary) —
never silently skipped into an empty/exact result, no region inference. Exact sorted service-id
lists only when the config is readable with no legacy rows and explicit membership; exact empty
list only then. `affected_services_total` counts every exact (service, endpoint) pair; 64-row cap
and 64 KiB cap are checked against the ACTUAL encoded response (default `json.dumps` + UTF-8),
fallback bounded and counts-only. Per-changed-class counts (`changed_profile`,
`changed_status`, `changed_dependencies`, `changed_reasons`) are always present inside the
existing `counts` key (zero-filled), and every change row carries `previous_status` via baseline
row lookup (`added` → None; `missing`/changed → baseline row status) without any core edit.
No top-level keys were added, so the exact top-level key-set assertion stays valid.

**D4 — receipt SDM path correction (fixed).** The SDM reference path below is corrected to
`D:\GitHub\software-development-governance` (verified: exists, HEAD
`ffc3449fd9eeb0977f52d96a7ebde8524d9babad`, VERSION `0.24.0`). The previously cited
`D:\software-development-mcp` does NOT exist on this machine and is not claimed verified.

## Test populations, commands, exits (all via `scripts/safe_pytest.py`, unmodified)

Interpreter: CPython 3.12 (`C:\Users\giaco\AppData\Local\Programs\Python\Python312`),
pytest 9.2.0, pytest-asyncio 1.5.0. Offline guard active on every run; blocked events `[]`.

| Population | Command | Collected | Result | Exit |
|---|---|---|---|---|
| Consumer HTTP (post-fix) | `python -B -P scripts/safe_pytest.py -q tests/test_inventory_report_http.py` | 29 | all pass | 0 |
| Affected baseline (post-fix) | `python -B -P scripts/safe_pytest.py -q tests/test_inventory_report.py tests/test_profile_inventory.py tests/test_vpn_utils.py tests/test_management_accounts_integration.py tests/test_inventory_report_http.py` | 170 (42+86+12+1+29) | all pass | 0 |
| ACR (qualified) | `python -B -P scripts/safe_pytest.py -q --tb=short tests/test_account_change_review.py -p zt_real_loguru` (PYTHONPATH includes repo root for the qualified preload) | 78 | all pass | 0 |

The pre-remediation populations (21 consumer / 162 baseline) are retained in the prior evidence
files' history; the corrected populations above are the current exact result with the
D1–D4 fixes in place. Old `GET /api/inventory` byte-shape compatibility is re-verified inside
the 29-test consumer suite (`test_old_get_shape_unchanged`), and the ACR qualified replay
(78/78) covers the purge-hook interactions with the new authority wiring.

Retained failure record (not a batch defect): `tests/test_account_change_review.py` and
`tests/test_runtime_log_api.py` fail **collection** (`ModuleNotFoundError: loguru._datetime;
'loguru' is not a package`) under a plain run, because `tests/__init__.py` installs a dummy
loguru spec-less module. This is pre-existing and environment-level, documented in the prior
independent ACR replay receipt (`account-change-review-independent-replay-20261212.md`), which
qualifies the real-loguru preload `-p zt_real_loguru` (from `H:\nexus-fullsuite-wt`). The ACR
population was run once with that qualified method above and passes fully (78/78, exit 0) with
this batch's server.py edits in place. The plain-run failure was preserved, not silenced.

Evidence directory: `docs/web-control-centre/evidence/inventory-report-consumer-20261212/`
- `custody-hashes.txt` — post-remediation SHA256 table + pre-remediation hashes + untouched-file verification
- `remediation-red-run.txt` — exact red-phase observations (D1–D4 tests vs pre-fix source)
- `consumer-http-run.txt` — 29-test consumer suite run output (exit 0)
- `consumer-baseline-run.txt` — 170-test affected baseline run output (exit 0)
- `consumer-collect-counts.txt` — per-file collected counts (42/29/1/86/12 = 170)
- `acr-qualified-run.txt` — ACR qualified preload run (exit 0)
- `acr-qualified-collect.txt` — ACR collected count (78)

## Provenance and limits

- **SDM guidance provenance (reference-only):** local source
  `D:\GitHub\software-development-governance` guidance at HEAD
  `ffc3449fd9eeb0977f52d96a7ebde8524d9babad`, VERSION `0.24.0` (verified: path exists, both
  values re-checked). Used as reference-only bounded scope: independent adversarial validation
  posture, preserve failures, no self-asserted acceptance. **No SDM adoption/activation
  occurred** — Nexus has no SDM installed; no ledger, framework, configuration, permission or
  authority changes were made from this source. All existing source/authority exclusions
  continue. **D4 correction:** the earlier citation `D:\software-development-mcp` was wrong —
  that path does not exist on this machine and is NOT claimed verified; the corrected path above
  is the only SDM source claimed.
- Single-agent development and validation only; no independent reviewer has examined this batch.
  No acceptance is self-asserted here.
- Mirror equality preserved (`src/nexus` ↔ `nexus/`); mirror retirement remains a separate
  future obligation.
- No live deployment, provisioning, VPN operation or release activity in this batch; all tests
  are synthetic in-process fixtures against mocked requests (no listening sockets).
- The ACR population coverage of the logout/revoke-others hooks is via the accounts-integration
  test and the qualified ACR run; a dedicated adversarial review of those hook interactions
  remains open.

## Remaining gaps / open obligations

1. Independent adversarial review of this consumer batch (not performed; single-agent only).
2. Consumer-layer additions are not contract-defined and remain pending contract-owner
   ratification before this batch is treated as contract-complete: reason code
   `inventory_baseline_required`; per-changed-class counts inside `counts`; per-row
   `previous_status`; and the per-entry `affected_services: "unknown"` string vocabulary
   (contract §7 uses `affected: "unknown"`, but the consumer emits the per-entry string).
   The unjustified codes `inventory_review_session_expired` / `inventory_session_invalid` and
   the old `inventory_baseline_missing` are removed/superseded — no consumer reason code for
   session loss remains.
3. Root mirror retirement still pending (separate authorization).
4. No commit made — feature-branch commit of this batch awaits explicit authorization.

---

# Correction v2 — independent-review C1/C2 repair (2026-12-13)

**Status: producer working-tree correction — NOT acceptance. The independent
reviewer will retest the corrected candidate; producer "done" is not acceptance.**

## 1. Trigger and sealed reviewer evidence (immutable)

The independent reviewer (`docs/web-control-centre/inventory-report-consumer-independent-20261212.md`)
found three defect gaps (C1, C2) with a held-out repro that the frozen suites do not pin:
170P + ACR 78P does NOT qualify the defects — the heldouts were 3P3F. The original
reviewer evidence is sealed and untouched by this batch:

- `evidence/inventory-report-consumer-independent-20261212/holdout-repro.py`
  SHA256 `130C0CDECDA6461952E70D2A2685FD1955B86F1B0394895E9A91FEDA4AE9A69B`
- `evidence/inventory-report-consumer-independent-20261212/results.json`
  SHA256 `779DDE0D6A09CDD344B77C19804A2AC0A32B08332CFAD797AA2D43F5C967784C`

**C1** — server final authority after capture yields 401 on CSRF rotation / transport
close, but the baseline stays stored (withdraw only fired on serialization failure).
**C2** — `changes()` rechecks discarded the returned session; the final comparison used
the stale session object, so a mid-flight slot purge + re-ensure under the same live
canonical session delivered a stale diff (200) instead of the fixed conflict.

## 2. Red phase — reproduced before any edit

- Verbatim reproduction of the sealed reviewer repro against the pre-correction tree:
  exactly the reviewer's 3 fails (C1×2 + C2 supersession), exit 1, guard `[]`. Captured
  read-only (file copied to temp; reviewer artifacts untouched).
- Regression lock appended to `tests/test_inventory_report_http.py` (5 tests, 29 → 34):
  red phase = exactly the 3 discriminating fails (C1×2 + C2 supersession), exit 1, guard
  `[]` (`evidence/inventory-report-consumer-correction-20261213/regression-red-run.txt`).
  The two constraint tests (`test_c1_final_authority_failure_preserves_newer_replacement`,
  `test_c2_purge_without_reensure_is_canonical_401`) are green before AND after the fix —
  they lock invariants (no over-rollback; 401-vs-409 boundary), not discriminating gaps.

## 3. Repair (owned consumer files only; frozen core untouched)

**C1 — `src/nexus/management/server.py`** (+10 lines vs the prior working tree; file now
+155/−0 vs base HEAD): the capture handler's final `authority()` is wrapped — on
`web.HTTPUnauthorized` (CSRF rotation / transport close after publication) the handler
calls `manager.inventory_review.withdraw_if_exact(token, result["baseline_id"])` and
re-raises the ORIGINAL exception object. Withdrawal uses exact token + publication
identity only (`slot.session.baseline_id == published_id and published_id == requested
id`); a newer replacement is preserved, a purged slot is a no-op. Original exception and
cancellation semantics unchanged (`except asyncio.CancelledError: raise` untouched). The
401 is the handler's own response; withdrawal is state correction, NOT proof of network
delivery — no delivery claim is made anywhere.

**C2 — `src/nexus/management/inventory_review.py`**: new `_recheck_bound(token, slot,
session)` — resolves the ACTUAL canonical sequence: `require_session` (authority loss →
`SessionAuthorityLost` → canonical 401), then verifies the resolved slot AND session are
the bound originals. A purge/re-ensure/replacement under a canonically LIVE session raises
fixed 409 `inventory_baseline_conflict` carrying the current opaque id; 401 is reserved
for auth loss. `changes()` binds `slot` + `session` at entry (defensive binding anchor:
slot present and slot.session is the resolved session), rechecks via `_recheck_bound`
after scan I/O and after config I/O, and performs the final authority + baseline-identity
recheck against the resolved live session before delivery. The stale-object-vs-itself
comparison is gone; a concurrent in-place replace is still a fixed conflict with no diff
(existing D2 test unchanged and green).

No contracts, frozen older evidence, reviewer tests or core files were modified. No
harness changes (blob `dbce382ad769fb62eca143facdd841704f7a0452` verified unchanged).

## 4. Green phase (actual runs; exit taken from `$LASTEXITCODE`, guard `[]` everywhere)

| Population | Command | Result | Exit |
|---|---|---|---|
| Consumer suite | `python -B -P scripts/safe_pytest.py -q tests/test_inventory_report_http.py` | 34/34 | 0 |
| Affected baseline | same harness, 5-file population (42+34+1+86+12) | 175/175 | 0 |
| ACR qualified | `-p zt_real_loguru`, PYTHONPATH `H:\nexus-wcc-v01;H:\nexus-fullsuite-wt` | 78/78 | 0 |
| Reviewer held-out repro (verbatim) | sealed `holdout-repro.py` copied read-only to temp | 6/6 (was 3P3F) | 0 |

The safe harness prints no "N passed" summary line (documented harness behaviour); counts
are taken from collected-count runs and dot tallies, and exit codes from `$LASTEXITCODE`.
ACR run notes the pre-existing isolated-tempdir cleanup PermissionError; exit code
reflects the pytest result.

## 5. Post-correction custody

`evidence/inventory-report-consumer-correction-20261213/custody-hashes.txt`:
`inventory_review.py` `321E11D8067AD916560883B7F830B2F195A54C64D9959073A73DBAC4B4C12DCF`,
`server.py` `A94F0AA904AC5F7F3F88FF3EE855A0EA6E5E8023E4C79CA0D821A12A3CDCC5FB`,
tests `96E38039B0D6B100D09BB5E85B3649EE8CC169A0C19EA986870FE1F91FCC1241`.
Mirrors byte-identical (hash-verified). Frozen core `inventory_report.py`
`ADD4C0D85753FDDCF7FD66CD124DE1C720852D5909AEBA942657433374F4B9B9` untouched.
Superseded prior hashes retained in the evidence file for custody.

## 6. Notes carried forward (per directive, not fixed in this batch)

- Mixed explicit/legacy saved impact: a legacy row forces per-entry `"unknown"` for ALL
  changed endpoints; the known explicit counts are then a lower bound subsumed by
  unknown (`affected_services_total` must not be read as "no affected pairs"). The
  directive scopes this out of the batch unless a concrete wrong claim exists — none was
  found; the v1 receipt's D3 description remains accurate.
- Producer "done" is not acceptance; acceptance rests on the independent reviewer's
  retest of the corrected candidate.

## 7. Unresolved gaps after correction

1. Independent reviewer retest of the corrected candidate (C1/C2) — pending.
2. Contract-owner ratification of the consumer additions (v1 gap 2) — pending.
3. Root mirror retirement — pending separate authorization.
4. Feature-branch commit — awaits explicit authorization; HEAD remains
   `e4a4843e93d16652d09dbe288951b9ab9ddf3e05`; nothing staged/committed/pushed.