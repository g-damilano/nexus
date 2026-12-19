# Workspace browser harness — previously unreached cases (2026-12-19)

Bounded slice: extend `scripts/management_workspace_browser.py` (open workspace
harness) with the previously unreached cases, run it end-to-end against freshly
staged repaired bytes, and record an honest receipt. No product file, fence,
server or oracle was modified; the existing 49 checks (E01–E04) are unchanged.

## Scope

- Modified: `scripts/management_workspace_browser.py` (+118 / −0 lines, purely
  additive: one observation wrapper, 13 new checks, one evidence field).
- New: this receipt.
- Not touched: `src/nexus/management/qualification_fence.py`,
  `src/nexus/management/server.py`, the ND-05 client-side attestation guard in
  the harness (lines ~170–171 of the pre-slice file), any existing check,
  result key or oracle. `tests/test_management_workspace.py` imports only
  `AUTH_PROOFS`, `auth_boundary_safe` and `unchanged_pair` from the harness;
  none were altered, so no pin breaks.

## Discovery findings

1. **The accounts flow exists as reachable UI.** Overview `#library-open` →
   library tasks → `#library-accounts` → `openLibrary(origin, false,
   "accounts")` (app.js line 4094) renders `#account-form` with per-endpoint
   checkboxes in `#account-endpoints` and submits `PUT /api/accounts`
   (app.js account-form submit handler, line 4184). `renderAccounts`/
   `updateAccountSave` gate saving on `accountEditable()` (projection state
   `managed`/`unconfigured` plus fresh inventory) and explicit endpoint
   selection. `/api/accounts` is **not** one of the four
   `qualification_fence.FENCED_OPERATIONS` pairs (POST/PUT `/api/services`,
   POST `/api/service-control/plan`, POST `/api/service-control/action`), so
   no attestation is expected on it; the new accounts checks are real-mutation
   coverage, not fence coverage.
2. **Subsequent disclosure states exist.** The library task switch
   (`openLibrary`/`renderLibraryTask`) re-opens `#profile-import` only for the
   import task and calls `clearLibrarySecrets()` on every transition; the
   static `details:has(#selection-help)` element has no app.js writer for its
   `open` state, so its expanded state persists across saves and editor
   close/reopen cycles. Both were exercised.
3. **Harness accommodation note (no oracle change).** The existing `library()`
   helper picks `#editor-library` by element *presence*, which is hidden on
   the overview; the new accounts block therefore activates `#library-open`
   directly (the overview entry). The first run of this slice failed on that
   helper misuse inside the new block only; it was a harness-side fix in the
   new code, not a product defect and not a change to any existing check.

## New checks (13; cohort 49 → 62)

Attestation E2E (ND-05, landed 407488eb):

- `E05_attestation_409_conflict_is_not_attestation_refusal` — the real CAS 409
  in the existing conflict flow passed the routing-scope fence (product-attested
  request reached the store) and surfaced no attestation error text.
- `E05_attestation_product_header_sent_exactly_once` — a purely additive
  observer installed *after* the main recorder sees the exact fetch options the
  shipped app.js produced **before** the has()-guarded harness accommodation
  can add anything: all 3 fenced calls this run issued (PUT /api/services save,
  POST /api/services create, PUT /api/services 409 conflict) each carried
  `X-Nexus-Routing-Scope-Attestation` exactly once from the product itself.
  The guarded injection remained a no-op throughout, as intended.
- `E05_attestation_no_fenced_403_refusal` — every fenced non-GET call recorded
  by the harness has a non-403 status, with at least one 200 (observed: 200,
  200, 409; the synthetic transport-rejected save never reached the network).
- `E05_attestation_no_error_surface_after_all_fenced_flows` — after all fenced
  flows, sign-out and re-auth, no `attestation`/`routing.scope` text anywhere
  in the workspace DOM and the workspace remains visible.

Accounts flow (E06):

- `E06_accounts_task_title_form_and_editable_fields` — accounts task opens with
  title "Manage endpoint accounts", visible form, `accountEditable()` true,
  fresh inventory, projection state `unconfigured`, fields enabled.
- `E06_account_save_disabled_without_explicit_endpoint` — Save stays disabled
  with zero explicit selection; scope line reads "(none)".
- `E06_account_selection_enables_save_with_exact_scope` — selecting exactly
  `west:beta` enables Save and the scope line names exactly that endpoint.
- `E06_account_save_one_exact_PUT_accounts` — one real `PUT /api/accounts`
  with status 200, no duplicate account mutation.
- `E06_account_save_clears_secrets_and_reports_desired_only` — username/password
  inputs cleared immediately, result note reports "Desired accounts saved…",
  no synthetic secret text anywhere in the DOM body.
- `E06_account_projection_reflects_one_configured_endpoint` — after the
  in-handler refresh, projection state is `managed` with exactly one configured
  account (`west:beta`) and the summary reads "1 endpoint accounts configured".

Subsequent disclosure states (E07):

- `E07_disclosure_state_survives_save_and_reopen` — the "Selection scope and
  eligibility" disclosure expanded by the frozen E04 320px counterexample is
  still open after a completed create save, editor close/reopen cycles and a
  completed simple edit.
- `E07_task_switch_to_import_clears_unsaved_account_secrets` — switching from
  the accounts task to the import task clears an unsaved account username,
  opens `#profile-import`, hides the account form, retitles the task.
- `E07_return_to_accounts_keeps_selection_and_closed_import_disclosure` —
  returning to accounts keeps the explicit endpoint selection, closes the
  import disclosure, and leaves the unsaved secret field empty.

## Harness run (exact)

Freshly staged candidate (see provenance below), owned headless Chrome on
numeric loopback, unchanged SafetyGuard:

```
$env:PYTHONPATH="H:\nexus-wcc-v01"
& C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P `
  scripts\management_workspace_browser.py `
  --installed C:\Users\giaco\AppData\Local\Temp\opencode\slice-c-staged `
  --browser "C:\Program Files\Google\Chrome\Application\chrome.exe"
```

Result: output directory
`C:\Users\giaco\AppData\Local\Temp\opencode\nexus-diagnostics-browser-cq1mu0z0`,
exit code **0**. `workspace.json`: **62 results, 0 failed** (existing 49 E01–E04
unchanged and passing; 13 new checks above passing). `qualify_cases` accepted
the cohort (no exception, exit 0). Attestation evidence recorded verbatim:

```
[{"path":"/api/services","method":"PUT","attestation_headers":1},
 {"path":"/api/services","method":"POST","attestation_headers":1},
 {"path":"/api/services","method":"PUT","attestation_headers":1}]
```

Collateral tests via the mandated wrapper
(`scripts/safe_pytest.py -o addopts= -q`): `tests/test_management_workspace.py`
plus `tests/test_management_composition.py` → **84 passed**, exit 0, offline
guard blocked events: [].

## Staged-candidate provenance

- Staged tree: `C:\Users\giaco\AppData\Local\Temp\opencode\slice-c-staged\nexus\`
  copied from `src/nexus` working tree on 2026-12-19; **202 files**.
- The prior candidate `e01e04-requal-staged` was stale (pre-Slice-A/B bytes)
  and was not used.
- Spot-check sha256 (staged == working tree, byte-identical):
  - `management/static/app.js`: `537CFA8A0EA424DA594825798C374674A8AA90E9898125782FB9F11BB0DCB8BA`
  - `management/static/style.css`: `4C2E119F96999405E1153903EC1F25731AA7BB486EACA4F5B61562F01B0769E8`
- Worktree files are CRLF (`core.autocrlf=true`); the landed git blobs are the
  LF-normalised forms: `HEAD:…/app.js` blob `c2aca83a…` is identical at
  407488eb and HEAD (attestation fix present in the run bytes);
  `HEAD:…/style.css` blob `302fa06e…` matches the landed CSS slice referenced
  by the concurrent CSS receipt. A concurrent HEAD move (CSS slice landing
  184c130d, docs f9a33874) occurred during this slice;
  `git diff HEAD -- scripts/management_workspace_browser.py` re-verified after
  the move: only this slice's +118/−0 additions, untouched by the CSS commit.

## Attestation E2E conclusion

The ND-05 product-side attestation header (407488eb) works end-to-end in a
real browser against the installed candidate bytes: the shipped app.js sends
`X-Nexus-Routing-Scope-Attestation: nexus.routing-scope/1` exactly once on
every fenced operation, real fenced mutations (service save PUT, service
create POST) succeed with 200, the genuine CAS conflict still returns 409
(fence passed, store rejected), and no `routing_scope_attestation_missing`/
`_ambiguous` 403 refusal or attestation error text was observed anywhere. The
fence itself was never weakened or bypassed; the harness's has()-guarded
client-side injection remained inert.

## Honest limitations

- **The producer's sealed T6/N216 cohort remains unreproducible.** Its custody
  document (`workspace-disclosure-guard-result-v1.md`, cited at
  `docs/web-control-centre/a02-independent-disclosure-hold-20261204.md:68`)
  does not exist in the repository. The 13 new cases extend the **open**
  harness defined from the current UI only; no claim of sealed-cohort replay,
  no inflation of the sealed cohort's status.
- Holds unchanged and untouched by this slice: genuine200, installed-app
  qualification, native-method G00/G17 authority, deployment/live operation,
  H12; the dialog custody gap recorded by the CSS slice stands.
- This run is synthetic-runtime evidence only (owned browser, loopback, no
  VPN, no human acceptance, no live service); confirm decisions at the native
  boundary remain synthetic test decisions.
- The accounts-flow coverage is limited to the reachable shipped UI
  (`PUT /api/accounts` direct save path). The preview/confirm/cancel review
  endpoints (`/api/accounts/preview|confirm|cancel`) and the
  `accountContext`/"Use only the reviewed endpoint" path were not reachable in
  this harness flow (no import target produced) and are not claimed.
