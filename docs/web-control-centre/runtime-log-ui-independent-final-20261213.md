# LOG-Q runtime-log UI — final delta review (2026-12-13): BLOCKED DEFECT

Outcome: **BLOCKED DEFECT (source-qualified scope-stop).** The coordinator's
line-level finding is confirmed against the actual candidate and reproduced
with a real input event. Per the stop-order, the broad replans (sealed 31,
focused 10, 44-test static suite) were **not** re-run against this candidate;
their eligible denominators are N/A here and are not claimed. Candidate
remains frozen; this report is the release gate for BUILD's minimal
generation-guard correction.

- HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (unchanged; no commits).
- Candidate: `app.js` SHA-256 `637D4D1D129BCE1A65501DDF4C4805119C1C48757AEAB4DE2D1F489A9019CF96`
  / blob `8cf6ebe925e00d6f8d1f3cdee28e646e06bb8f39`; `index.html` SHA-256
  `34F6C226FD1902F890DE3AFF350636BF6CEF3A519F6E51DDAF5134B877F1CE32`. Both
  mirrors byte-equal; **pre == post** (candidate untouched by this lane).

## 1. Confirmed defect — export downloads the outdated response despite a real
input event during the in-flight export (C2 residual)

Source facts (src mirror; identical blob under nexus/):

- `app.js:1440` awaits the export POST (`{...runtimeLogFresh.body, export:true}`).
- `app.js:1441–1444` comment **redefines the fixed decision without
  authorization**: "A control edit during the export only cancels relevance of
  the DISPLAYED state — the actual response to the request the operator
  explicitly sent is still delivered as the file."
- `app.js:1445` guard checks **only** `!session || runtimeLogRequestOwner !== owner`
  — **no generation check** before delivery.
- `app.js:1456` `downloadJson(exportResult, …)` **executes before** the
  generation test at `:1457`. The else-branch `:1463–1467` only *labels* the
  delivery as controls-changed; it does not prevent it.
- `app.js:1348–1354` the input listener increments `runtimeLogGeneration` and
  clears `runtimeLogFresh` **even while a request is pending** (by design, per
  its own comment `:1342–1347`), and its status text `:1353` promises
  "nothing stale is displayed, enabled or carried into new evidence" — the
  `:1456` delivery contradicts that promise within the same candidate.

Deterministic probe (real input event — the app's own registered `input`
listener invoked on the control, not a programmatic value-only change):

1. Query succeeds (response A, retrieved 3); export clicked; export POST deferred.
2. **Real input event** Limit 64→32 during the in-flight export: P1 PASS proves
   the precondition — generation bumped 1→2 by the listener, fresh cleared,
   export disabled, and the export request body carries `limit=64` while the
   controls show 32.
3. Export POST resolves with the actual response B (retrieved 5, marker
   EXPORT_B). **P2 DEFECT: `downloads=1`, downloaded file = EXPORT_B** — the
   response to the old-controls query is delivered although the operator has
   changed the controls. Exit 1 on both mirrors, identical output.
4. P3: the status wording does disclose "the query controls changed … the
   displayed evidence is stale", but per the standing decision a stale-labelled
   file is **not accepted** as equivalent to no delivery; the prohibition is on
   the download itself.

This violates the prior fixed decision (explicit **no outdated download**): an
input event during pending invalidates the query's relevance, so the in-flight
export response must not be downloaded once generation has diverged. The
generation test exists at `:1457` but sits **after** the download at `:1456` —
the minimal correction is a generation (and stale-relevance) check **before**
`downloadJson`, with the `:1441–1444` redefining comment removed or rewritten
to match the fixed decision. No fixture was weakened; the probe asserts the
download directly (count + parsed content), not freshness state alone — so the
old F3's "guards freshness only" concern does not apply to this evidence.

## 2. What was verified and what was deliberately not run

- Verified: exact pre/post hashes, mirror equality (all four static files),
  HEAD unchanged, source lines `:1440/:1445/:1456/:1457/:1348–1354` read
  directly from the frozen candidate, probe exit codes (1/1), probe hash
  `A548B2406B0F3B5FAB6B33094FFBF4D0AFC684E3DEE6640E7060F404D3485717`,
  zero real network calls, zero harness errors (late failure: none).
- Not run (stop-order): sealed 31-check replay, focused 10-check harness,
  44-test static suite, frozen-hash composition population. No re-qualification
  of D1–D4 or C1 on this candidate is claimed — those verdicts belong to the
  earlier pinned candidates and are superseded pending BUILD's correction.
- Environment: Node v24.22.3, normal permissions, no guard bypass; no pytest
  this round so no offline-guard events to record.

## 3. Holds and status

- **Source remains frozen** until BUILD's minimal generation-guard correction
  lands; then re-freeze, re-seal and this probe (extended to the query-pending
  window as well) should be replayed as the release check.
- Calendar quality Q1 remains **deferred**; no reopen.
- Installed-app replay, D02, H9 viewer STOP, accessibility, H12: **OPEN/UNCHANGED**.
  Source-only verdict; no browser/render/viewer/live action performed.
- No stage/commit/push; original reviewer artifacts, source, tests and
  CURRENT-STATUS untouched; writes limited to this report and
  `evidence/runtime-log-ui-independent-final-20261213/` (`probe.js`,
  `probe-output-src.txt`, `probe-output-mirror.txt`, `source-hashes.txt`,
  `commands-and-exits.txt`).