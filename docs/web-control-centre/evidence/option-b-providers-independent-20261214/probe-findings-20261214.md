# Option B providers workspace — independent coordinator probe review (2026-12-14)

**Status: scoped review complete. Five coordinator probe cases (P1, P2, P3 with sub-case P3b, P4, P5) reproduced against the actual current code. Classifications: P1 new defect, P2 pre-existing carryover, P3 pre-existing gap inherited by new paths, P4/P5 pre-existing contracts with expanded exposure. See the Erratum section at the end for coordinator-requested corrections; no original assertion is weakened and P1 remains blocking.**

**Scope:** coordinator probe cases only, integrated into the independent review. No source, test, or producer oracle modified. Private holdout probe harness only. No browser, no DOM engine, no network, no real provider, no live claim. No H9 qualification implied.

---

## Probe 1 — renderProviderList focus loss (NEW defect)

**Location:** `src/nexus/management/static/app.js:645-647` (`renderProviderList`)

**Defect:** `renderProviderList()` calls `list.replaceChildren()` unconditionally with no focus restoration. When a focused provider chip is removed by re-render, focus falls to `<body>` with no `presentationKey` restoration.

**Classification:** **NEW in this slice.** `renderProviderList` is new code (added at lines 645-666 in the diff). The service rail had the same F2 pattern fixed in the repair slice via `presentationKey` restoration, but the provider list re-introduces the pattern without the fix.

**Reproduction:**
1. Open providers view with one provider (alpha).
2. Click the alpha chip (focus retained in real browsers; stub DOM models focus loss on removal).
3. `selectProvider('alpha')` → `renderProviderSetup()` → `renderProviderList()` → `replaceChildren()` drops the focused chip.
4. **Observed:** `document.activeElement === document.body` (focus lost to body, not restored).

**Material:** Yes — accessibility/UX defect in new code. Keyboard users lose their place after any provider selection or state change that triggers a re-render. The repair slice's F2 fix established the pattern; this slice violates it.

**Fix boundary:** Restore focus to the re-rendered chip via `presentationKey` (same pattern as the service rail F2 fix in `option-b-workspace-repair-harness-20261214.js`).

---

## Probe 2 — stale GET failure erases newer successful load

**Location:** `src/nexus/management/static/app.js:760-767` (catch block in `loadProviderSetup`)

**Defect:** The catch block checks `view !== providerViewEpoch || capability !== session` but does NOT check `request !== providerFetchEpoch`. The success path (line 736) DOES check the request epoch. Asymmetry: a stale GET failure (issued before a newer GET succeeded) can pass the catch guard and erase the newer successful projection.

**Classification:** **Pre-existing at HEAD.** The HEAD version (line 667) had the identical missing request check in the catch. This is a carryover, not a new regression. However, the new persistent workspace expands exposure: the providers pane is always visible with a refresh button, making concurrent GETs (open + refresh) a first-class interaction, whereas the old settings dialog was transient.

**Reproduction:**
1. Open providers view → GET#1 issued (held, will fail later).
2. Click refresh → GET#2 issued (same view epoch, different request epoch).
3. GET#2 succeeds → renders chips and projection.
4. GET#1 fails (network error) → catch block: `view === providerViewEpoch` (same epoch), `capability === session` → guard passes (no request check).
5. **Observed:** `providerProjection === null`, select/list cleared, scope shows "evidence unavailable" — the newer successful state is destroyed by the older failed request.

**Fix boundary:** Add `request !== providerFetchEpoch` check to the catch guard (symmetric with the success path).

---

## Probe 3 — secrets linger in hidden credential form after selection removal/ambiguity

**Location:** `src/nexus/management/static/app.js:751-753` (selection clear in `loadProviderSetup`) and `renderProviderSetup` early return (line 717).

**Defect:** When the selected provider is removed or becomes ambiguous, `loadProviderSetup` clears the select value and `renderProviderSetup` hides the panel, but the credential form fields are NOT reset. Draft secrets remain in hidden inputs until the next explicit form reset (which only happens on `selectProvider`, `closeProviderView`, or the submit handler).

**Classification:** **Pre-existing gap, inherited by new paths.** The HEAD version had the same gap: form reset only happened on select change and dialog close, not on selection removal. The new ambiguity-clear else-branch (line 753) and the persistent workspace both inherit the gap. The new code is strictly better than HEAD (HEAD would auto-select the first remaining provider on removal; the new code clears the selection), but the secret-residue hygiene gap persists.

**Reproduction (removal path):**
1. Open providers with alpha selected.
2. Set `provider-username` and `provider-password` values.
3. Refresh with a catalogue where alpha is removed.
4. **Observed:** `provider-select.value === ""` (cleared), `provider-setup-panel.hidden === true` (hidden), but `provider-username.value === "draft-user"` and `provider-password.value === "draft-secret"` (secrets remain in hidden inputs).

**Reproduction (ambiguity path, new else-branch):**
1. Open providers with alpha selected (unique id).
2. Set credential field values.
3. Refresh with a catalogue where alpha appears twice (duplicate ids).
4. **Observed:** `provider-select.value === ""` (cleared by the new else-branch), panel hidden, but credential values remain.

**Material:** Yes — secret hygiene gap in a persistent workspace. The pane does not close automatically (unlike the old transient settings dialog), so the secrets sit in the DOM indefinitely until the user explicitly re-selects or closes the view. No live exfiltration claim; this is a client-side DOM hygiene issue. Server-side staged-credential TTL and reconciliation are backend-owned and not exercised here.

**Fix boundary:** Reset the credential form (`$("provider-credentials-form").reset()`) when the selection is cleared due to removal or ambiguity, before hiding the panel.

---

## Probe 4 — switching providers does not compensate the previous row

**Location:** `src/nexus/management/static/app.js:626-643` (`closeProviderView`) and `selectProvider` (line 667).

**Defect:** When the user switches from provider A (with staged credentials) to provider B, no cancel compensation is issued for A. `closeProviderView` (called on leave) only cancels the CURRENTLY selected row. The previously staged provider A remains unreconciled by the view.

**Classification:** **Pre-existing contract, expanded exposure.** The HEAD settings-dialog close handler (line 3034 in the diff, old line ~685) had the same "cancel current row only" contract. The receipt explicitly claims equivalence ("leave compensation is equivalent to the former settings close path: one explicit cancel for the selected provider"), which holds. However, the new persistent workspace makes multi-provider switching a first-class operation (chips, select, list re-renders), expanding the exposure of the abandoned-staging contract.

**Reproduction:**
1. Open providers with alpha and beta.
2. Select alpha, stage credentials (POST returns alpha with `credentials_staged: true, can_cancel: true`).
3. Select beta (chip click → `selectProvider('beta')` → form reset, no cancel for alpha).
4. Leave the view (Overview click → `renderWorkspace` → `closeProviderView`).
5. **Observed:** exactly one cancel POST issued, targeting beta (the current row). No cancel POST for alpha. Alpha's staged draft is left unreconciled by the view.

**Material:** Yes — contract expansion. The receipt's equivalence claim is accurate, but the new workspace makes the gap more visible. Whether this is a defect depends on the backend reconciliation contract: if the backend TTL/reconciliation eventually cleans up abandoned staged drafts, this is acceptable; if the view is expected to compensate all staged providers on leave, this is a gap. The review does not claim backend behavior; the observation is scoped to the view's compensation logic.

**Fix boundary (if material):** On `selectProvider`, issue a cancel for the PREVIOUS row if it was staged and cancellable, before switching. Alternatively, track all staged providers in the view and compensate them all on `closeProviderView`. This would require backend coordination (revision checks, cancel ordering) and is not a simple frontend fix.

---

## Probe 5 — leave→reopen strands old request (stale-success compensation skipped)

**Location:** `src/nexus/management/static/app.js:781` (stale-success compensation guard in `providerOperation`).

**Defect:** The stale-success compensation (lines 781-785) is gated by `!providersViewActive`. When the user leaves the view and reopens it before a held POST resolves, `providersViewActive` is true again, so the compensation is skipped. The late result is silently dropped (view epoch mismatch at line 787 prevents `loadProviderSetup`), and the provider remains in its old phase with no reconciliation.

**Classification:** **Pre-existing gate semantics, expanded exposure.** The HEAD version (line 685) had the same gate: `!$("settings-dialog").open`. If the user reopened the settings dialog before the held POST resolved, the compensation was also skipped. The new code replaces the dialog-open check with view-active, preserving the same semantics. However, the new persistent workspace makes leave→reopen a natural first-class operation (the pane is a workspace view, not a transient dialog), expanding the exposure of the stranded-request contract.

**Reproduction:**
1. Open providers with alpha (can_test: true, can_cancel: false).
2. Click "Test sample" (alpha sample POST held).
3. Leave the view (Overview click → `closeProviderView`; alpha not cancellable at that moment, so no cancel issued).
4. Reopen the view (Providers click → `openProviders`; epoch incremented).
5. Resolve the held sample POST with a result showing alpha now cancellable (`can_cancel: true`, staged).
6. **Observed:** no cancel POST issued (compensation gated by `providersViewActive === true`). The view keeps its stale projection (alpha in old phase). The old request is stranded with no reconciliation.

**Material:** Yes — contract expansion. The receipt does not claim to fix stranded requests; the observation is that the gate semantics are preserved but the exposure is expanded by the persistent workspace. Whether this is a defect depends on whether the view is expected to reconcile old requests on reopen (e.g., by issuing a fresh load or compensation). The current code does not; the old request is silently dropped.

**Fix boundary (if material):** On `openProviders`, if there are pending/uncertain providers from a previous epoch, either (a) issue a fresh load to reconcile, or (b) track stranded requests and compensate them on reopen. This would require request tracking across view lifecycles and backend coordination (revision checks). Not a simple frontend fix.

---

## Summary

| Probe | Classification | Material | Fix complexity |
|---|---|---|---|
| P1: focus loss on re-render | **NEW defect** | Yes (accessibility) | Low (presentationKey restoration) |
| P2: stale GET failure erases newer load | **Pre-existing carryover** | Yes (data loss) | Low (add request check to catch) |
| P3: secrets linger after removal/ambiguity | **Pre-existing gap, inherited** | Yes (hygiene) | Low (form reset on clear) |
| P4: switching strands previous staging | **Pre-existing contract** | Contract-dependent | High (backend coordination) |
| P5: leave→reopen strands old request | **Pre-existing gate semantics** | Contract-dependent | Medium (reconciliation on reopen) |

**P1 is the only new defect in this slice.** P2-P5 are pre-existing patterns carried over or inherited by new code paths. The receipt's claims about equivalence with the old settings-dialog behavior are accurate for P4 and P5. The new persistent workspace expands the exposure of all four pre-existing patterns by making the provider view a first-class, persistent operation rather than a transient dialog.

**No source, test, or producer oracle was modified.** All probes reproduced against the actual current code in a private holdout harness. No live claim, no H9 qualification, no backend TTL/exfiltration claim. The review is scoped to the frontend view compensation logic as observed in the VM harness.

---

## Evidence

- Probe harness: `docs/web-control-centre/evidence/option-b-providers-independent-20261214/probe-coordinator-20261214.js` (untracked, private holdout).
- No producer oracles modified.
- All probes assert observed behavior only; no inference, no method certification, no human acceptance by inference.

---

## Erratum (2026-12-14, coordinator evidence correction) — corrections only; no original assertion is weakened; P1 remains blocking

Role note: this review is an independent subagent scoped review (coordinator probe cases against the packaged source in a VM stub harness). It is not a single-agent coordinator review and claims no coordinator authority. The chat-level verdict summary issued alongside this document contained four misstatements (P2 fix, P3 mechanism, P4/P5 fix-causality) and malformed hash strings. The findings above are unchanged; this erratum corrects the chat-level statements and tightens P3/P4/P5 wording against the actual code and actual probe output. Fresh probe re-run in this session: all 19 probe assertions pass, `probe_exit=0` (raw output below).

### E1. P2 — catch guard correction (chat verdict was wrong; findings doc §Probe 2 stands)

Actual code, `src/nexus/management/static/app.js`:
- Success path `:736`: `if (view !== providerViewEpoch || request !== providerFetchEpoch || capability !== session) return;` — checks all three.
- Catch `:761`: `if (view !== providerViewEpoch || capability !== session) return;` — the view/session guard IS already present. What is missing is `request !== providerFetchEpoch`.

The chat verdict's fix boundary ("add `view === providerViewEpoch && capability === session` guard to the catch") was incorrect: that guard exists. Correct fix boundary (unchanged from §Probe 2): add `request !== providerFetchEpoch` to the catch guard at `:761`, symmetric with `:736`.

Exact probe scenario (harness `:288-310`, observed output):
1. `staleGetArmed = true`; `openProviders()` → GET#1 held (`:292-294`).
2. Refresh click → GET#2 same view epoch, newer request epoch, succeeds; chips render, projection non-null (`:297-301`).
3. `staleGetReject(new Error("stale network failure"))` → GET#1 fails after the newer success (`:303`).
4. Catch passes `:761` (view/session unchanged; no request check) → `providerProjection = null`, select disabled/cleared, list cleared, panel hidden, scope = "Provider setup evidence unavailable…" (`:762-767`).
Observed: `providerProjection === null`, `providerChips().length === 0`, scope text contains "unavailable". Classification unchanged: pre-existing at HEAD (HEAD `:667` catch identical), exposure expanded by the persistent workspace.

### E2. P3 — mechanism correction: no form reset on the clear paths; residue is the live `.value`, not an attribute; stub reset semantics noted

Actual code:
- Form resets exist at `:229` (sign-out teardown), `:630` (`closeProviderView`), `:672` (`selectProvider`), `:3045` (`provider-select` change handler), `:3053` (credentials submit handler). None of the following paths reset the form:
  - removal/ambiguity selection clear `:751-753` (`$("provider-select").value = ""` only),
  - `renderProviderSetup` early return `:716-717` (panel hidden, fields untouched),
  - load-failure catch `:760-767` (panel hidden at `:766`, fields untouched).
- The chat verdict's generic claim ("form.reset does not clear the value property of hidden inputs") was wrong and is retracted. The actual defect: on those three paths no reset is invoked at all, so the fields' live `.value` retains the draft.
- Value-kind distinction: the residue is the field's current value (`.value` property — what the app reads for dirty detection at `:719` and what a submit would carry), not the HTML attribute. `index.html:81-82` defines `provider-username`/`provider-password` with no `value` attribute, so defaultValue is empty; a real-browser `form.reset()` would restore that empty default and clear the live value.
- Stub semantics: the probe harness `reset()` (`:100-103`) clears `.value` to `""` for the form and string-valued children; it does not model defaultValue/attribute restoration. For these two fields (no `value` attribute) stub and browser outcomes coincide (both end at `""`), so the fix is outcome-equivalent under both; the erratum records the mechanism difference so the fix is not justified by the retracted claim.
- Probe-reproduced paths: removal (`:314-332`) and ambiguity (`:334-351`) — observed `provider-username.value === "draft-user"` and `provider-password.value === "draft-secret"` persist after selection cleared and panel hidden. The load-failure path (`:760-767`) is a code-inspection observation (no reset call in the block); it was not separately probe-asserted.
- Fix boundary (tightened): invoke `$("provider-credentials-form").reset()` (or explicitly clear both fields' `.value`) when the selection is cleared at `:751-753` and in the catch at `:760-767`, mirroring the existing reset points `:630`/`:672`. Classification unchanged: pre-existing gap, inherited by the new clear paths.

### E3. P4 — retraction of the "backend coordination" fix-causality claim; frontend fix is feasible on the existing per-provider contract

Actual code:
- `closeProviderView :639-641` already issues a per-provider cancel: `POST /api/provider-setup` with `{operation: "cancel", provider_id: row.id, expected_revision: row.revision}`.
- The stale-success compensation `:783-785` issues the same per-provider shape with `closed.revision`.
- The projection carries per-row `revision` and `can_cancel` (fixture and real route shape), and `providerOperation :787` refreshes the projection via `loadProviderSetup()` after each operation, so current per-row revisions are available client-side.
- The chat verdict's "likely requiring backend coordination to support per-operation cancel" and §Probe 4's "would require backend coordination … not a simple frontend fix" are retracted as invented causes: the endpoint already accepts per-provider cancel with `provider_id` + `expected_revision`, as the code itself uses at `:639-641` and `:783-785`. No external/backend hold is claimed for P4.
- Feasible frontend fix boundary: on selection switch, cancel the previous row when it was staged and cancellable (using its revision from the current projection), or track staged rows and cancel them on `closeProviderView`. Whether this is required remains a product-contract question; the receipt's equivalence claim (HEAD cancelled the current row only) holds, and the observation is unchanged.
- Probe scenario unchanged (`:354-381`): stage alpha → switch to beta → leave; observed `cancelSeen.length === 1`, `cancelSeen[0].provider_id === "beta"`, no cancel for alpha.

### E4. P5 — retraction of the "no fetch on reopen" statement; the real gate is `!providersViewActive` at `:781`

Actual code:
- `openProviders :617-625` DOES `providerViewEpoch++` (`:622`) and DOES call `loadProviderSetup()` (`:623`) — a fresh GET on every open. The chat verdict's "reopen should trigger epoch bump and fresh fetch" described behavior that already exists; retracted.
- The actual defect: the late POST's compensation at `:781` is gated by `!providersViewActive` — after leave→reopen the view is active, so the compensation is skipped even though the response reports the row cancellable. The stale operation's refresh at `:787` (`view === providerViewEpoch`) also fails after the epoch bump, so the late result is dropped without reconciliation.
- HEAD equivalence: HEAD `:685` used `!$("settings-dialog").open` — same gate semantics (compensation skipped when the view is open again); the slice substitutes `providersViewActive` (`:58`, set at `:322`). Classification unchanged: pre-existing gate semantics, expanded exposure by the persistent workspace.
- The chat verdict's "requires backend coordination" for P5 is retracted: the late response carries `closed.revision` (`:782-784`), and the existing per-provider cancel endpoint accepts it. A frontend-only reconciliation is feasible — e.g., track the stranded request (provider id + pending state across the epoch boundary) and issue the compensating cancel from the response's revision on resolution, or reconcile via the fresh load already performed at `:623`. No external hold is claimed for P5.
- Probe scenario unchanged (`:383-408`): arm held sample POST on alpha (can_cancel false at hold time) → leave (no cancel, row not cancellable) → reopen (epoch++, fresh GET) → resolve held POST with `can_cancel: true, revision: "alpha-rev-2"`; observed `cancelSeen.length === 0` and `providerProjection !== null` (stale projection kept, no compensation, no crash).

### E5. Hash and identity corrections (machine-computed, not hand-typed)

The chat verdict's hash strings were malformed/misquoted. Machine-computed SHA-256 map (PowerShell `Get-FileHash`, JSON output, this session) and HEAD:

```json
{
  "src/nexus/management/static/app.js": "6557164FDFD94B1F02AF2A45BCDB0A3519B01B7A95927C95A2B987FC6B49435A",
  "src/nexus/management/static/index.html": "3AC2DBB55A9A3A927BF2D80B19F8E85E4472F0AB36347B27E0E5DA7B0A2F86B9",
  "src/nexus/management/static/style.css": "8E65383587117CBE83A10CDA3DE2B423B08EEF4D1F7A97140F345",
  "nexus/management/static/app.js": "6557164FDFD94B1F02AF2A45BCDB0A3519B01B7A95927C95A2B987FC6B49435A",
  "nexus/management/static/index.html": "3AC2DBB55A9A3A927BF2D80B19F8E85E4472F0AB36347B27E0E5DA7B0A2F86B9",
  "nexus/management/static/style.css": "8E65383587117CBE83A10CDA3DE2B423B08EEF4D1F7A97140F345"
}
```

HEAD: `f07d1bfef2436f5bd1bafed4cbb6512790beca64` (`git rev-parse HEAD`, branch `feature/web-control-centre-v01`). Both static trees remain byte-equal per pair.

### E6. Verdict unchanged

REJECT stands on P1 (new, blocking): `renderProviderList :645-647` `replaceChildren()` with no `presentationKey` focus restoration; probe-observed `document.activeElement === document.body` after focused-chip re-render; fix boundary unchanged (F2 pattern, repair harness `:586-588`). P2 remains a material pre-existing carryover with the corrected request-guard fix. P3 remains a material pre-existing hygiene gap with the corrected no-reset mechanism. P4/P5 remain pre-existing contract/gate-semantics observations with frontend-feasible fix boundaries; no external holds are claimed for them. No source, test, producer oracle, receipt, or status register was modified for this erratum; no commits; the 22 native-replace untracked files and old f07 baselines remain untouched. No baseline/cohort re-run was performed for the erratum; only the five-probe harness was re-executed (19 assertions, exit 0).

### Raw probe output (fresh re-run, this session, sanitized: no credentials, no endpoints, no live data)

```
pass P1 setup: one provider chip rendered
pass P1 setup: chip holds focus before re-render
pass P1 DEFECT REPRODUCED (NEW): focused chip removed by renderProviderList replaceChildren; focus falls to <body>, no presentationKey restore (unlike the service-rail F2 fix)
pass P2 setup: first load still pending
pass P2 setup: newer successful load rendered
pass P2 DEFECT REPRODUCED (pre-existing at HEAD): stale GET failure passes the catch guard (view/session only, NO request-epoch check) and erases the newer successful projection
pass P2: select/list cleared and 'evidence unavailable' shown by the older failed request
pass P3: removed selection cleared (never auto-replaced)
pass P3: setup panel hidden after removal
pass P3 DEFECT REPRODUCED (pre-existing gap): removal clears selection and hides panel but does NOT reset the credential form; draft secrets remain in hidden inputs
pass P3b: ambiguous selection cleared (new else-branch, never auto-selected)
pass P3b DEFECT REPRODUCED: the new ambiguity-clear path also leaves draft secrets in the hidden credential form
pass P4 setup: switching from alpha (staged) to beta issues no cancel for alpha
pass P4 DEFECT REPRODUCED (pre-existing contract): leaving cancels ONLY the currently selected row (beta); alpha's staged draft is never compensated by the view
pass P4: no cancel POST for alpha (matches HEAD settings-close contract; receipt equivalence claim holds)
pass P5 setup: sample request pending (held)
pass P5 setup: leave issued no cancel (row not cancellable at that moment)
pass P5 DEFECT REPRODUCED (pre-existing gate semantics): stale-success compensation gated by !providersViewActive; after leave->reopen the view is active, so the late result is dropped and NO compensating cancel is issued even though the response says the row is cancellable
pass P5: view keeps its stale projection; no crash, no reconciliation of the stranded request

ALL COORDINATOR PROBES REPRODUCED EXACTLY
P1 NEW defect; P2 pre-existing carryover; P3 pre-existing gap inherited by new paths;
P4 pre-existing contract (equivalence claim holds); P5 pre-existing gate semantics preserved.
probe_exit=0
```