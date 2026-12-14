# Option B providers repair — independent re-test (2026-12-14)

**Verdict: PASS_SCOPED.** All five defects (P1–P5) are fixed in the actual repaired
source; no regressions in the tested population. This is a single-agent independent
re-test, not method certification and not human acceptance by inference. Whole Option B
is not closed by this record.

- Role: independent re-test (new reviewer scope), no source/test/oracle/receipt edits,
  no commits, no staging, no browser/network/Docker/SSH/live execution, native-replace
  untracked files untouched.
- Authority: re-test of the repair claimed in
  `docs/web-control-centre/option-b-providers-repair-receipt-20261214.md`.
- Reviewer basis: `docs/web-control-centre/evidence/option-b-providers-independent-20261214/probe-findings-20261214.md`
  (original findings + erratum E1–E6).

## 1. Binding and custody

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- All slice changes remain uncommitted/unstaged; `git diff --cached` empty.
- Diff vs HEAD (tracked slice files): `app.js` 253+/49−, `index.html` 29+/26− per tree
  (`src/nexus/...` and `nexus/...` mirrors, byte-equal per pair).

Machine-computed SHA-256 (regex-validated 64-hex before output; `Get-FileHash`):

```json
{
  "src/nexus/management/static/app.js":  "31ecd5ca736e6cfb42a371c8ada49e0e170893462f0fc15828eb063610049bfa",
  "src/nexus/management/static/index.html": "3ac2dbb55a9a3a927bf2d80b19f8e85e4472f0ab36347b27e0e5da7b0a2f86b9",
  "src/nexus/management/static/style.css": "8e65383587117cbe902b6283a10cda3de2b423b08eef4d17e8fa56697140f345",
  "nexus/management/static/app.js":  "31ecd5ca736e6cfb42a371c8ada49e0e170893462f0fc15828eb063610049bfa",
  "nexus/management/static/index.html": "3ac2dbb55a9a3a927bf2d80b19f8e85e4472f0ab36347b27e0e5da7b0a2f86b9",
  "nexus/management/static/style.css": "8e65383587117cbe902b6283a10cda3de2b423b08eef4d17e8fa56697140f345"
}
```

`index.html` is unchanged from the pre-repair slice (same hash as the independent
review captured); `app.js` and `style.css` changed by the repair. Pre-fix hashes
(`6557164f…`, `8e653835…f345` for the pre-repair `app.js`/`style.css`) remain the
independent review's record and are not rewritten here.

## 2. Test battery (fresh runs, this session)

| Run | Result | Exit |
|---|---|---|
| `option-b-providers-repair-harness-20261214.js` (new, 53 gates) | 53/53 pass | 0 |
| `option-b-providers-harness-20261214.js` (old, 60) | pass | 0 |
| `option-b-workspace-harness-20261214.js` (old, 66) | pass | 0 |
| `option-b-workspace-repair-harness-20261214.js` (old, 30; F1/F2/F3 gates) | pass | 0 |
| Python structural: `test_management_option_b_workspace.py` + `test_management_option_b_providers.py` | 47 passed | 0 |
| 17-file population cohort | 10 failed / 323 passed | 1 |
| `--prefix` mutant run of the repair harness | 20 FAIL gates | 1 |
| Old independent defect-presence probes (5 scenarios, 19 assertions) | 9 defect assertions FAIL, 10 setup assertions pass | 1 |
| New regression harness (this record, 66 gates) | 66/66 pass | 0 |

Notes:

- **Cohort**: the 10 failures are exactly the known H12 baseline set —
  `test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected`
  (×3 params), `test_management_batch_composition.py::test_exact_both_parent_projections`
  (×6 params), `test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`.
  323 passes = the producer's 316 + 7 new provider structural tests (47 − 40). No full-suite
  or baseline re-run was performed; the H12 REDs are known and unchanged in character.
- **`--prefix` mutant**: the repair harness's in-memory pre-repair reconstruction makes 20
  repair gates fail (P1-a/c/d focus, P2-a projection, P3-a/b secret residue, P4/P5 cancel
  and ownership). Per the harness header, the pre-repair bytes are not recoverable from git;
  this is **mutant sensitivity evidence, not exact historical RED** — recorded as such, no
  stronger claim made.
- **Old probe inversion**: the previous independent probes asserted defect presence. Against
  the repaired source, all 9 defect-presence assertions fail (P1 focus-to-body, P2 projection
  erasure, P3/P3b secret residue, P4 switch-cancel absence, P5 dropped late compensation),
  while their setup assertions pass. This independently confirms the repair changed the
  behavior the old probes measured. Raw output: `evidence/option-b-providers-independent-retest-20261214/old-probe-defect-run.txt`.

## 3. Defect-by-defect verification (repaired source, `src/nexus/management/static/app.js`)

- **P1 (focus restore)** — `renderProviderList` `:665-701`: focus captured before rebuild
  (`:667-668`), restored by stable `providerKey` (`:694-700`), fallback to enabled select or
  panel heading, never `<body>`; no steal from outside the list or an open modal. Regression
  R1-a…R1-f (6 gates) pass: same-key restore on re-render, switch keeps focus, removed/ambiguous
  identity falls back to the select, outside-focus and modal-focus untouched.
- **P2 (stale-failure fence)** — `loadProviderSetup`: success guard `:800` and catch guard
  `:833` both check view epoch, request epoch, and session. Regression R2-a…R2-d pass:
  superseded failed GET ignored (request fence), old-session failure ignored, old-view-epoch
  failure ignored after leave→reopen, and same-view failure still degrades honestly
  (projection null, select disabled, secrets cleared, "evidence unavailable" shown).
- **P3 (secret residue)** — `clearProviderCredentialSecrets` `:634-638` clears
  `.value` directly plus form reset; invoked on selection change `:822` and in the catch path
  `:838`, before the panel hides (`:780-781`). Regression R3-a…R3-d pass: removed/ambiguous/
  invalid-evidence/failing-load paths all leave `username`/`password` empty before hide; no
  transfer to another provider's identity. (Value-kind distinction per erratum E2: residue
  would be the live `.value`, not the HTML attribute; `index.html` inputs carry no `value`
  attribute.)
- **P4 (switch compensation)** — `selectProvider` `:718-738` cancels the previous row once via
  `cancelProviderDraft` `:706-717` (CAS `provider_id` + `expected_revision` from that row's own
  snapshot; conflict/failure → per-provider `providerUncertain` hold + visible message, no
  retry); `closeProviderView` `:648-663` cancels the current row on leave. Regression R4-a…R4-c
  pass: alpha staged → switch to beta issues exactly one CAS cancel at alpha's actual revision;
  beta unaffected; conflict hold survives view close and is not promoted to success on a fresh
  load that still reports the hold; closing a known cancellable row issues exactly one attempt
  with no cancel storm/no auto-retry. (Per erratum E3: no backend-coordination claim — the
  per-provider cancel endpoint already exists and the fix is frontend-side.)
- **P5 (late-completion ownership)** — `providerOperation` `:844-902`: per-provider owner map
  with sequence numbers (`:849-853`), late compensation gated by owner identity + view/session
  (`:866-884`), owner-scoped `finally` cleanup (`:893-901`) so a superseded operation never
  clears a newer operation's pending/owner entry. Regression R5-a…R5-c pass: late completion
  after leave→reopen cancels at most once at the revision its own response returned; an older
  result's compensation is owner-fenced out when a newer operation owns the provider (exercised
  via the cancel-bypasses-pending path, `:846`); an older session's late failure neither holds
  nor cancels in the newer session; no stranded pending/owner entries. (Per erratum E4:
  `openProviders` does re-load with a fresh epoch; the real defect was the `!providersViewActive`
  gate, now replaced by the owner fence.)
- **External API / auth guard** — `api()` `:259-270` is unchanged (no diff hunk touches
  `sentSession`/`X-Nexus-Session`); session-bound 401 sign-out semantics preserved.

## 4. Adjacent invariants

- **F1/F2/F3 (workspace)**: covered by the old workspace repair harness (30 gates, exit 0) —
  no regression in the tested population.
- **Honest empty/unavailable**: R6 — empty catalogue renders no chips, disabled select, and
  scope text that makes no verified-login or persistent-setup claim (simulation wording only).
- **Dirty editor round-trip**: R7 — dirty draft → providers → library → back → resume preserves
  `service-id`/`port` values, dirty flag, and draft object (`captureDraftFields` at `:641`,
  library return path `:605-608`).

## 5. Residuals and holds (unchanged)

- H12: 10 RED population failures remain (known baseline; not introduced by this repair).
- Whole Option B acceptance, method certification, and human acceptance are not inferred here.
- Deployment/live holds remain separate; nothing in this record authorizes deploy or merge.

## 6. Evidence

- New regression harness: `docs/web-control-centre/evidence/option-b-providers-independent-retest-20261214/regression-retest-20261214.js`
  (node + vm + stub DOM, offline; deferred-async scheduling with controlled response order;
  focus-modeling `replaceChildren`/`removeChild` and `reset()`-clears-values semantics per the
  prior harness pattern; no producer oracles modified).
- Raw runs: `regression-run.txt` (66/66, exit 0), `old-probe-defect-run.txt` (9 defect FAILs),
  `prefix-mutant-run.txt` (20 FAIL gates), `cohort-run.txt` (10F/323P),
  `python-structural-run.txt` (47 passed).
- Producer files, receipts, harnesses, and baselines untouched; `git status` shows only the
  new re-test record and evidence directory added by this review.
