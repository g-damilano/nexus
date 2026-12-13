# Inventory consumer D1–D4 — independent validation, 2026-12-12

**Status label: WORKING-TREE VALIDATION ONLY — NOT committed replay, NOT product
acceptance.** Base HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (verified pre
and post). Candidate is uncommitted. No staging/commit/push/merge/browser/live/
network/real-credential action. Only two NEW artifacts written by this review
(this receipt + `docs/web-control-centre/evidence/inventory-report-consumer-
independent-20261212/`); all repo source, tests, evidence, status and register
files preserved.

**Outcome: 3 defect gaps found (C1–C3 below) with exact runnable repros. The
focused populations reproduce green (170P, ACR 78P), but the held-out critical
cases expose gaps the frozen suites do not pin. Per instruction, affected cases
were stopped — no fixture weakening, no final green claimed.**

## 1. Custody and integrity (pre and post, exact)

All SHA256 match the producer consumer receipt post-remediation table exactly:

| File | SHA256 | Role |
|---|---|---|
| `src/nexus/management/inventory_review.py` + mirror | `26F0AAA1…2F614D0` (byte-equal) | consumer orchestrator |
| `src/nexus/management/server.py` + mirror | `BFAEF56E…AAD4546` (byte-equal) | handlers/wiring |
| `tests/test_inventory_report_http.py` | `CE826C51…EED8CC5C2` | 29 consumer tests |
| `src/nexus/management/inventory_report.py` + mirror | `ADD4C0D8…4B9B9` | reviewed core (UNCHANGED) |
| `tests/test_inventory_report.py` | `414ACE03…87A014E5` | core tests (UNCHANGED) |

Core hashes unchanged from my earlier core-independent receipt → the prior
**core qualification (140P + 15 held-out) remains valid**; unchanged heldouts
were NOT repeated. The 42 core tests were re-run inside the 170 population.

Harness `scripts/safe_pytest.py` blob `dbce382ad769fb62eca143facdd841704f7a0452`
unchanged. Qualified preload `H:\nexus-fullsuite-wt\zt_real_loguru.py` SHA256
`C56915F7E8765FE99F28C3DAFCC5607464F39E7070696E6806AED7C45A279934` verified.
Guard preflight exit 0 (earlier this session; harness unchanged since).

Post-run `git status`: HEAD unchanged; foreign lanes preserved untouched —
`CURRENT-STATUS.md` (modified), account-change-review independent files, and
the foreign static-log work (`nexus/management/static/app.js` + `index.html`
modified in both mirrors, `tests/test_runtime_log_ui_contract.py` untracked)
appeared mid-review from another lane and were NOT touched by this review.

## 2. Replay (canonical harness, supported interpreter CPython 3.12.10)

| Phase | Command shape | Population | Outcome | Exit | Guard |
|---|---|---|---|---|---|
| Population pin | `--collect-only -q` | 5 files | 42 + 29 + 1 + 86 + 12 = **170** | 0 | — |
| Focused regression | `-q`, 5 files | **170** | **170 pass** (progress dots 72+72+26, zero F/E) | **0** | `[]` |
| ACR qualified | `-q --tb=short -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru -p scripts.egress_diagnostic_test_cleanup`, `PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`, `PYTHONIOENCODING=utf-8` | `tests/test_account_change_review.py` | **78 passed in 9.56s** | **0** | `[]` |

Packaged imports `<repo>/src/nexus` confirmed in every run. Retained warnings:
pre-existing pytest-asyncio loop-scope deprecation and the accounts-integration
`NotAppKeyWarning` (unchanged, pre-existing). Raw captures in approved temp:
`inv-cons-collect.txt`, `inv-cons-regression.txt`, `inv-cons-acr.txt`,
`inv-cons-holdout-run.txt` (first-failure captures preserved verbatim).

## 3. Held-out critical cases (temp dir only; repo tests untouched)

6 tests tied to the integrator's questions / defect seams. **3 pass, 3 fail —
the 3 failures are defect gaps (C1–C3), reproduced exactly.** Runnable repro
retained sanitized at
`evidence/inventory-report-consumer-independent-20261212/holdout-repro.py`.

**Passing (qualified):**
- `withdraw_if_exact` rolls back ONLY the exact recorded publication and
  preserves a newer one — the final-serialize callback genuinely rolls back
  only the captured plan (integrator Q4 second half).
- Mixed explicit/legacy impact payload → per-entry `"unknown"`, `total=0`,
  `impact_truncated=False`; never an empty-exact `[]` fabrication. Note for
  coordinator judgment: the known explicit pair (svc-east → east:alpha) is a
  LOWER BOUND fully subsumed by unknown; ratified per-entry-unknown covers the
  state, but `affected_services_total=0` must never be read as "no saved
  service references the endpoint". Truth preserved, no invented negatives.
- Digest-only live callback: external revoke (digest removed from canonical
  store) → `session_expiry_by_digest` None → `SessionAuthorityLost`, slot
  lazily purged; no raw-token retention.

## 4. Defects reported to coordinator (stopped, not fixed)

### C1 — D1 gap: final-authority failure AFTER publication leaves a stored baseline (2 shapes)

**Shape 1 (CSRF rotated mid-flight):** canonical expiry stays live, so the
orchestrator's digest-keyed recheck (expiry only, `session_expiry_by_digest`,
server.py:268) passes and `capture()` publishes (inventory_review.py:377–380).
The handler's `authority()` at server.py:867 then compares the request CSRF
against the rotated stored CSRF (server.py:853–855) → correct 401 — but
`withdraw_if_exact` never runs (it is wired ONLY to serialize failure inside
capture, inventory_review.py:388–390, and server.py:868–875). Result: **401
returned, baseline stored in the live slot** (repro shows `published=(id, None,
None)` and `session.baseline` set).

**Shape 2 (transport observed closing mid-flight):** identical seam via
`transport.is_closing()` at server.py:854 → 401 with the baseline still stored.

**Oracle (per ratified D1):** on final-authority failure, NO baseline may be
stored; slot purged or baseline None. **Observed: 401 correct, baseline stored.**
**Locators:** `src/nexus/management/server.py:865–867` (authority() after
capture is outside any rollback path), `:853–855`; `src/nexus/management/
inventory_review.py:377–390` (publish + serialize-only withdraw).
**Note:** cancellation at the post-publish boundary is NOT reachable without
adversarial shapes — there is no await point between `capture()` return and
`authority()` at :867, and `asyncio.Lock` release is synchronous; recorded as
analysis, not a fourth defect. The `changes` handler (server.py:920) has the
same `authority()` shape but publishes nothing, so no D1 publication violation
there; the stored pre-existing baseline surviving a 401 is not a publication.

### C2 — D2 gap: `changes()` compares the ORIGINAL session object; slot supersession is invisible

`changes()` resolves `session` once (inventory_review.py:408) and re-resolves
via `require_session` at :425/:432/:436 but DISCARDS each result; the final
identity recheck (:439–440) reads the STALE object. Supersession seam (not
adversarial): a concurrent session's revoke-others hook (server.py:723) purges
the slot, and a concurrent same-token request re-ensures it (server.py:917)
while the canonical session stays live → a NEW `ReviewSession` carrying a
DIFFERENT baseline id. Repro (producer-accepted hook pattern on
`report_changes`): **200 with the stale diff delivered** although the canonical
slot holds `superseding-baseline-id`. **Oracle (per D2):** fixed 409 conflict
with the current id, never a diff. **Locators:** `src/nexus/management/
inventory_review.py:408, 425, 432, 436, 439–440`.
Same-currentid seam analysis: if the superseding session carries the SAME
baseline id and content, object identity is the only detector and the stale
reference defeats it — but the observable store state is then identical, so no
contract-visible violation; recorded, not claimed as a third defect.

## 5. Compatibility checks (qualified via the frozen suites, not re-run)

- Privacy/schema: fixed-key response sets, no paths/contents/caller echoes —
  producer tests pass within the 170 (`test_changes_conflict_reveals_current_id_only`,
  `test_changes_added_missing_unchanged_and_no_auto_advance`, cap tests).
- Old `GET /api/inventory` byte-shape unchanged: `test_old_inventory_get_shape_unchanged` passes in 170.
- ACR/provider logout hooks: `test_logout_preserves_acr_provider_semantics` passes in 170; full ACR 78P qualified run above (purge-hook wiring at server.py:611/675/705/723 unchanged shape).
- Canonical expiry vs independent TTL: slot `expires_at` is the canonical login expiry (`ensure_slot(..., expires_at=fresh[0])`, server.py:864); TTL is fallback-only — producer expiry tests pass; my digest-callback test independently confirms.
- 64 KiB actual-encoding cap and 64-row truthful impact: producer cap tests pass in 170; measurement against `json.dumps` default separators confirmed by reading `_response_payload` (inventory_review.py:555–564).

## 6. Remaining gaps (not defects; scoped out)

- Installed/UI journey, historical integration and commit authority remain
  open; this is working-tree validation only.
- The 170 population does not include the held-out critical cases; C1–C3 need
  producer remediation before the consumer can be qualified.
- Historical producer red-phase exits remain producer-recorded claims; not
  reproduced, not invented.
- Foreign static-log lane work observed mid-review was preserved untouched and
  is not part of this validation.

## 7. Verdict

Focused populations reproduce green exactly (170P exit 0, ACR 78P qualified
exit 0, guard `[]` both). Held-out critical cases expose **3 defect gaps (C1
×2 shapes, C2)** with exact runnable repros and source locators, returned to
the coordinator. Affected cases stopped; no fixture weakened; no final green
claimed for the consumer beyond the frozen populations.