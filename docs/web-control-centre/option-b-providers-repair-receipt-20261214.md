# Option B providers slice — REJECTED slice repair receipt (2026-12-14)

**Status: repaired/offline-validated; NOT accepted; handed off for independent re-test.**
This is the bounded repair of the five reviewer findings (P1–P5, including sub-case P3b and
erratum corrections E1–E6) that caused the Option B providers slice to be REJECTED. No
commit/stage/push/merge, no live/network/Docker/deploy/browser execution, no
acceptance-register or CURRENT-STATUS edit, no native-replace files touched. Single-agent
work only; independent re-test is the next authority. This receipt supersedes the validation
claims of `option-b-providers-receipt-20261214.md` (the build receipt) where they conflict;
the build receipt itself is not rewritten.

## 1. Binding

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- All slice changes remain uncommitted and unstaged against that HEAD
  (`git diff --cached` empty — verified this increment).
- Reviewer basis:
  `docs/web-control-centre/evidence/option-b-providers-independent-20261214/probe-findings-20261214.md`
  (coordinator probes P1–P5 + erratum E1–E6). Its erratum retracting the chat-level
  "backend coordination" causes (E3/E4) and the malformed hash map (E5) is honoured: this
  receipt uses only freshly machine-computed hashes (section 5) and the tightened fix
  boundaries of E1–E4.
- Build-slice uncommitted work carried forward untouched: the workspace slice
  (app.js/index.html both trees), the workspace test pin update, the workspace harness
  (+3 assertions, 66 total), the 19 original providers structural contracts, the 60-assertion
  providers harness, the build receipt and its population capture. Untracked native-replace
  work (`scripts/management_native_replace_transaction.py`,
  `tests/test_management_native_replace_transaction.py`, `native-replace-*` docs/evidence)
  NOT touched (concurrent work).

## 2. The five repairs (src/nexus/management/static/app.js + byte-equal mirror)

- **P1 — focus loss on list re-render (NEW defect; probe 1).** `renderProviderList()`
  (app.js ~665–701) now captures keyboard focus before `replaceChildren()` when focus is
  inside the list (`list.contains(document.activeElement)`), tags every chip with a stable
  `dataset.providerKey`, and after rebuild restores the matching enabled chip by that key.
  Fallbacks: the enabled `provider-select`, else the visible `providers-title` heading —
  never `<body>`. Focus is never stolen from outside the list or a modal. Same F2 pattern as
  the workspace repair.
- **P2 — stale GET failure erased the newer successful load (pre-existing carryover; probe 2,
  erratum E1).** The `loadProviderSetup` catch (app.js ~833) now carries the full ownership
  fence `view !== providerViewEpoch || request !== providerFetchEpoch || capability !==
  session` — symmetric with the success path (~800). A superseded request can no longer wipe
  a newer projection; the reviewer's retracted "add view/session guard" framing was not used
  (that guard already existed).
- **P3 — credential secrets lingered in hidden inputs (pre-existing gap; probe 3/P3b, erratum
  E2).** New `clearProviderCredentialSecrets()` (app.js ~634–638) clears both fields by their
  actual `.value` (not attribute/default restoration — the retracted mechanism claim is not
  used) plus `form.reset()`. It is invoked on every selection-clear path: removed/ambiguous
  selection in the load success path (~822, before the panel hides) and the load-failure catch
  (~838). The erratum's three no-reset paths (selection clear, `renderProviderSetup` early
  return, catch) are covered: the early return only fires when a row exists (selection kept),
  and both clear paths now reset. Stub and browser outcomes coincide for these fields (no
  `value` attribute), per E2.
- **P4 — switching providers never compensated the previous row (pre-existing contract; probe
  4, erratum E3).** `selectProvider()` (app.js ~718–739) now issues exactly one CAS-guarded
  cancel for the previous row (`cancelProviderDraft(previous, session)`, exact `expected_revision`
  from that row's own evidence snapshot) on an explicit switch, before the form reset. Rows
  with an in-flight operation are excluded (`!providerPending.has(previous.id)`): the pending
  fence already blocks new work on them, and the operation's own authoritative result
  reconciles the row through the late/finally path — a mid-flight cancel would only add a CAS
  conflict, not cleanup. A CAS conflict leaves a visible per-provider unconfirmed hold
  ("Provider cancellation is unconfirmed…"), never a silent discard, never retried. No
  backend-coordination hold is claimed (E3): the existing per-provider cancel endpoint with
  `provider_id` + `expected_revision` is reused as-is.
- **P5 — leave→reopen stranded the old request (pre-existing gate semantics; probe 5, erratum
  E4).** The late-success compensation in `providerOperation()` (app.js ~861–884) is no longer
  gated by `!providersViewActive`; it is gated by operation ownership:
  `providerOperationOwner` (a Map of `{seq}` tokens, ~17–18) records the latest operation per
  provider, and a late result reconciles only while `providerOperationOwner.get(row.id) ===
  owner` AND `view !== providerViewEpoch && capability === session`. The compensating cancel
  uses `closed.revision` from the response's own snapshot (~871) — never a naive cancel that
  could drop credentials staged by a newer operation. The compensation catch is
  session-scoped (~878); the finally cleanup is ownership-scoped (~896–899) so a superseded
  operation never clears a newer one's pending state. Works whether the view is closed or
  reopened. `signedOut()` clears the owner map (~236). The reviewer's retracted "no fetch on
  reopen" claim was not used: `openProviders()` already bumps the epoch and issues a fresh GET.

No new backend authority was created; every cancel reuses the existing per-provider CAS
contract. No `innerHTML` anywhere in app.js (pinned, contract 19).

## 3. Repair harness and RED/GREEN evidence (fresh runs, this increment)

`docs/web-control-centre/option-b-providers-repair-harness-20261214.js` (untracked, new;
node + `vm` + stub DOM; no browser, no DOM engine, no network; synthetic fixtures only;
pattern of `option-b-workspace-repair-harness-20261214.js`). 53 assertions covering the five
finding gates (P1-a…P5-c) plus bounded state hygiene (owner-map lifecycle, sign-out teardown,
switch routing). Every gate asserts the POST-REPAIR invariant.

- **GREEN (current, post-repair): 53/53 passed, failures 0, exit 0.** Capture:
  `evidence/option-b-providers-repair-20261214/green-run.txt` (UTF-8, no BOM, 3,611 bytes).
- **RED (`--prefix`, pre-repair reconstruction): 33 passed / 20 FAIL, exit 1.** The 20
  failures span every finding gate: P1-a (1), P1-c (2), P1-d (2), P2-a (3), P3-a (1), P3-b
  (1), P3-c (1), P4-a (1), P4-b (4), P5-a (1), P5-b (1), P5-c (2). All setup and invariant
  gates pass in both modes, so the reconstruction isolates the five defects. Capture:
  `evidence/option-b-providers-repair-20261214/prefix-red-run.txt` (UTF-8, no BOM, 3,651
  bytes).
- **Provenance of `--prefix` (stated exactly):** the build-slice app.js bytes are NOT
  recoverable from git — HEAD `f07d1bfe` predates the whole slice and the only stash is based
  on older commit `b2a448e`. The harness therefore reverses the repair via 7 in-memory
  `PREFIX_EDITS` pairs (P3 success-clear, P2+P3 catch fence/clear, P1 focus capture, P1 focus
  restore, P4 companion state, P5 ownership fence, P4 switch compensation), taken from the
  reviewer's cited line references and observed behaviour (probe-findings E1–E4) and this
  session's edit history. It is a behavioural reconstruction, not a byte-faithful snapshot;
  declarations that became inert are retained so the reconstruction stays loadable; the
  harness exits 2 loudly if any post-repair fragment is not found (it found all 7 in the RED
  run — verified). EOL-normalised (source CRLF vs harness LF) via `toSourceEol`; three
  comment-wrap mismatches found and fixed during RED runs before capture. The on-disk source
  is never rewritten by `--prefix`.
- Evidence captures are UTF-8 plain text written by a temporary node script (removed after
  capture); PowerShell `Tee-Object`/`Out-File` default to UTF-16 and were not used.

## 4. Replayed populations (fresh, not carried results)

Invocation: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe` (3.12.10),
`-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`, packaged imports,
offline guard active. Node harnesses via direct `node` runs.

- **Old harnesses, unmodified, fresh replay:** providers harness **60/60, exit 0**;
  workspace harness **66/66, exit 0**; workspace repair harness **30/30, exit 0**
  (`MODE: current (post-repair)`). None edited in this increment.
- **Structural contracts, standalone:** `tests/test_management_option_b_providers.py`
  (26 contracts: 19 build-slice + **7 new repair contracts** 20–26) plus
  `tests/test_management_option_b_workspace.py` (21): **47 passed, guard `[]`, exit 0**
  (≥40 requirement met). The 7 new contracts: P1 focus restore by stable provider key; P2
  catch request-epoch fence; P3 secrets cleared by actual value; P4 switch reconciles the
  previous row once with CAS; P4 select-change routes valid switches through `selectProvider`;
  P5 late reconciliation ownership- and revision-fenced; state/sign-out cover the new owner
  tracking. Capture: `evidence/option-b-providers-repair-20261214/structural-contracts-run.txt`.
- **Full 17-file population** (15 tracked static-consuming baseline files +
  `test_management_option_b_workspace.py` + `test_management_option_b_providers.py`, same
  definition as the build receipt): **10 failed / 323 passed, guard `[]`, exit 1.** The 10
  failures are exactly the known H12 sealed-pin baseline set recorded at this HEAD
  (`a02_projection[app.js]`, `[index.html]`, `[style.css]`; `batch_composition`
  `parent-app.js`, `parent-index.html`, `parent-style.css`, `batch-app.js`,
  `batch-index.html`, `batch-style.css`, and the 94-member closure test) — recorded, not
  resolved. +7 passes vs the build slice's 316 are exactly the 7 new repair contracts; no
  oracle was re-frozen or weakened. Capture:
  `evidence/option-b-providers-repair-20261214/population-run.txt`.

## 5. Post-repair mirror hashes (freshly machine-computed this increment — not the erratum's stale map)

| Asset | src/nexus/management/static | nexus/management/static |
|---|---|---|
| app.js | `31ECD5CA736E6CFB42A371C8ADA49E0E170893462F0FC15828EB063610049BFA` (203,334 B) | same |
| index.html | `3AC2DBB55A9A3A927BF2D80B19F8E85E4472F0AB36347B27E0E5DA7B0A2F86B9` (37,044 B; unchanged by this repair) | same |
| style.css | `8E65383587117CBE902B6283A10CDA3DE2B423B08EEF4D17E8FA56697140F345` (3,420 B; unchanged) | same |

Repair harness: `option-b-providers-repair-harness-20261214.js` —
`F23D84C7948DC885830502439AEC2210AEBA7D6376814F7B94320DC7A71E1B9D` (37,031 B).

The erratum E5 hash map (`6557164F…` for app.js) is stale — it described the pre-repair
build-slice bytes — and is deliberately not reused here. Both static trees are byte-equal per
pair (verified by hash and by mirror-equality contracts).

## 6. Limitations (stated exactly)

- H9 in-browser qualification is absolute: no browser, no DOM engine, no rendered run, no
  network, no Docker, no live execution. Keyboard/focus behaviour (P1) and all DOM-hygiene
  claims (P3–P5) are validated offline against a stub DOM, not a real browser.
- The `--prefix` RED mode is a behavioural reconstruction, not the original build-slice
  bytes (unrecoverable from git; see section 3). RED evidence proves the gates fail without
  the repair fragments; it does not reproduce the exact pre-repair file.
- Backend staged-credential TTL and server-side reconciliation were not exercised; all
  provider snapshots are synthetic fixtures in the harness/test files only. No fiction of
  verified provider state; no real-verification or provider-onboarding claim.
- Simulation-scope labelling is asserted in code contracts and harness text, not visually
  qualified.
- H12 sealed-pin HOLD remains: the 10 RED population nodes are recorded, not resolved.
- Single-agent review only; no independent-agent review claimed, no method certification, no
  human acceptance by inference. Independent re-test is the next authority.
- No acceptance-register or status edit at repair stage; deployment/live and native-method
  holds remain separate and untouched. No commit, stage, push or merge was performed.

## 7. Evidence index

- `evidence/option-b-providers-repair-20261214/green-run.txt` — 53/53, exit 0.
- `evidence/option-b-providers-repair-20261214/prefix-red-run.txt` — 33P/20F, exit 1.
- `evidence/option-b-providers-repair-20261214/structural-contracts-run.txt` — 47 passed, guard `[]`.
- `evidence/option-b-providers-repair-20261214/population-run.txt` — 10F/323P, guard `[]`.
- `option-b-providers-repair-harness-20261214.js` — the RED/GREEN repair harness (untracked).
- `tests/test_management_option_b_providers.py` — 26 contracts incl. the 7 repair contracts (untracked).
- `evidence/option-b-providers-independent-20261214/probe-findings-20261214.md` — reviewer basis (P1–P5, E1–E6).

All new docs/evidence are untracked and unstaged per the no-commit constraint.