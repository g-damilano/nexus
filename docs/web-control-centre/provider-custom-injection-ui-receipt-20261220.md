# Provider custom injection UI receipt (slice 7, 2026-12-20)

## Scope

Bounded slice: wire the slice-6 custom-injection seam into the UI. A "Custom
profile pre-qualification" control in the VPN services section reads a local
.ovpn file as base64 in memory (FileReader, data-URL prefix stripped), POSTs
{provider_id, profile} exactly once to the existing
POST /api/provider-custom-injection route, and renders the fixed 8-field
qualification result as honest fixed text. Memory-only: no storage keys, no
persistence, no profile-byte echo, no fetch/transport authority, no server.py
change, no style.css change (existing design-system classes only).

Files created/modified (exact paths):

- src/nexus/management/static/index.html (modified: one new section
  #provider-custom-injection inside #provider-catalog, after
  #provider-transport-consent)
- nexus/management/static/index.html (byte-identical copy, SHA-256 verified)
- src/nexus/management/static/app.js (modified: sub-panel state, sign-out
  reset, init chain, reason map, init/hint/submit functions, three listeners)
- nexus/management/static/app.js (byte-identical copy, SHA-256 verified)
- tests/test_provider_custom_injection_ui.py (new, 17 tests)
- tests/test_management_v10_providers.py (modified: authorized two-line pin
  update, disclosed below)
- docs/web-control-centre/provider-custom-injection-ui-receipt-20261220.md
  (this file, pure LF)
- docs/web-control-centre/CURRENT-STATUS.md (one appended entry, count 138,
  pure CRLF discipline)

Untouched, as required: src/nexus/management/server.py and its mirror,
style.css (both trees), tests/test_management_batch_composition.py, the three
frozen app.js segments (servicePresentations, controlBlocker,
requestControl), nexus/management/service_control.py, catalog.json,
tests/test_management_a02_projection.py and the four other baseline projection
files, projection.json. No push, no merge.

## Design decisions

### Settled markup (existing classes only)

<section id="provider-custom-injection" class="nx-stack"
aria-labelledby="provider-custom-injection-title"> inside #provider-catalog,
immediately after the transport-consent sub-panel: h4 heading "Custom profile
pre-qualification", a muted help paragraph (memory-only, never uploaded to the
provider, installs nothing), a service select (#provider-custom-injection-
service, aria-label "VPN service", initially disabled), a credential-type hint
paragraph (#provider-custom-injection-credential, class nx-muted), a single
.ovpn file input (#provider-custom-injection-file, accept=".ovpn", no
multiple, initially disabled), one non-submit button
(#provider-custom-injection-submit, class nx-btn, type="button", initially
disabled, label "Pre-qualify profile") and a role="status" aria-live="polite"
result paragraph (hidden). No new class tokens ship; the new test pins that
every class in the section belongs to the existing set {nx-stack, nx-muted,
nx-field, nx-input, nx-row, nx-btn, nx-note}. No style.css edit.

### app.js wiring (recordProviderTransportConsent pattern)

- State: providerCustomInjectionServices + providerCustomInjectionPending
  beside the transport-seam state; session-bound, no dedicated fetch epoch
  (the select is populated synchronously from the catalog load result, so
  there is no second read to fence).
- Init chain: openProviders now runs
  loadProviderCatalog().then((services) => { loadProviderTransportConsent
  (services); initProviderCustomInjection(services); }); — the consent read
  keeps its position and semantics; a null services result keeps the sub-panel
  disabled with the truthful catalog-unavailable state ("VPN service catalog
  unavailable — pre-qualification unavailable. Nothing was retried.").
- Select population reuses catalog identities only (option.value = row.id,
  option.textContent = row.name); the credential hint reuses the existing
  providerCatalogCredentialLabels map via providerCatalogLabel — no copied
  label map.
- Submit guards: busy || !session || initialisationMode ||
  providerCustomInjectionPending, plus a selected service and a chosen file.
  Client-side pre-check file.size > 131072 runs BEFORE the FileReader read and
  before any request, with the fixed message "File is larger than the 128
  KiB limit; it was not checked." — the oversized file is never read and never
  sent.
- FileReader.readAsDataURL with the /^data:[^;]*;base64,/ prefix stripped; a
  session fence (capability !== session) after the read and after the POST;
  the 401 early return mirrors the consent pattern (the session fence signs
  out, nothing to report).
- Response validation requires the exact 8-field projection with exact types
  (provider_id/catalog_version/sha256 strings, static_valid/
  credential_type_match booleans, credential_requirement/credential_type
  strings, reason null-or-string); anything else throws into the honest
  fallback.
- Render: valid+match -> fixed "Pre-qualified: ..." text; valid+mismatch
  (reason credential_type_mismatch) -> fixed "passed the static check, but ..."
  text; invalid -> the fixed reason map via hasOwnProperty with the fallback
  "The profile was not pre-qualified." Server error text is never echoed; the
  reason map covers all 26 packet-listed fixed reasons plus
  provider_catalog_unavailable (the route's fixed 503 reason) = 27 entries.
  Result is only ever written via textContent (no innerHTML anywhere in
  app.js, also pinned by the v10 census).
- Sign-out reset: the existing signedOut() block clears services/pending,
  empties and disables the select, clears the hint, clears and disables the
  file input, disables the button and clears/hides the result — placed
  immediately after the transport-record reset, before the provider-select
  reset (order pinned by a new test).
- Three listeners (file change, service change, submit click) registered once
  each, after the consent listener registration and before renderProviderList;
  the frozen segments are untouched (the new test asserts each frozen function
  still appears exactly once and inside none of the new block; the byte pins
  in tests/test_management_composition.py remain the authoritative custody).

### Authorized pin update in tests/test_management_v10_providers.py

Coordinator decision 2026-12-20 (option a) authorized exactly two changes to
that protected file, after read-only verification of both the pin and the
nesting:

- Before: assert len(buttons) == 8, f"static pane button count drifted:
  {len(buttons)}"
- After: assert len(buttons) == 9, f"static pane button count drifted:
  {len(buttons)}"
- Plus ONE appended comment line to the pin's comment block documenting the
  slice-7 addition (matching the slice-3 precedent comment, which recorded
  slice 3's 7->8 button addition: "# Slice 7 (custom-injection UI) adds
  exactly one non-submit button, #provider-custom-injection-submit, inside
  the catalog's custom pre-qualification sub-panel; the form/submit/list
  counts stay untouched.").

The pin is a reviewed-topology drift record, not a security oracle; the
update preserves its drift-detection function and is not oracle-weakening.
The new button is type="button", so the form pin (1 form), the submit pin
(1 submit, #provider-stage) and the pane-order pin are untouched and pass
unchanged; the whole file stays at 34 passed. No mirror exists for tests/
(mirror parity covers src/nexus packages only); none was created.

## Baseline comparison (projection neutrality)

Invocation: $env:PYTHONPATH="H:\nexus-wcc-v01";
C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P
scripts\safe_pytest.py -q -o addopts= <paths>

Five baseline populations (recorded BEFORE any edit, at HEAD 3efc4418 with a
pristine worktree; re-run AFTER the slice-7 edits):

| Population | Baseline (pre-edit) | After (post-edit) |
| --- | --- | --- |
| tests/test_management_a02_projection.py | 3 failed, 11 passed | 3 failed, 11 passed |
| tests/test_management_ux_projection.py | 10 passed | 10 passed |
| tests/test_management_focus_clearance.py | 9 passed | 9 passed |
| tests/test_management_option_b_workspace.py | 21 passed | 21 passed |
| tests/test_management_packaging.py | 3 passed | 3 passed |
| Total | 3 failed, 54 passed | 3 failed, 54 passed |

The failing set is IDENTICAL before and after — the same three pre-existing
H12 projection-hash reds, same test ids:

- test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]
- test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]
- test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[style.css]

These three are binary projection.json hash mismatches that were already red
at baseline for all three assets and stay red regardless of the slice-7 delta
(projection.json and the baseline test files were NOT edited). No test that
passed at baseline fails after the edits: slice 7 is projection-neutral per
the coordinator's regression rule. tests/test_management_status_projection.py
(31 passed, read separately for completeness) is also green after the edits.

## Test population and counts (exact, replayed via scripts/safe_pytest.py)

- tests/test_provider_custom_injection_ui.py: 17 passed (new).
- tests/test_management_v10_providers.py: 34 passed (unchanged count, with
  the authorized == 9 pin; includes the button/form/submit/pane-order census,
  the innerHTML census, the POST-site census and the mirror-parity test).
- tests/test_provider_transport_wiring.py: 39 passed (unchanged).
- tests/test_provider_catalog.py: 36 passed (unchanged).
- tests/test_provider_custom_injection.py: 60 passed (unchanged).
- tests/test_sl5_expert_disclosure.py: 6 passed (unchanged).
- tests/test_sl5b_effects_classification.py: 6 passed (unchanged).
- tests/test_management_batch_retention.py: 4 passed (unchanged).
- tests/test_management_batch_import_ui.py: 11 passed (unchanged).
- Offline guard: blocked events [] in every run.

New-test breakdown (17): section placement inside #provider-catalog after the
consent sub-panel; settled markup contract (section attrs, h4, select
aria-label+disabled, file input accept+.ovpn+disabled, button type+disabled,
result role/aria-live/hidden, credential hint class); existing-classes-only
scan; init chain string; catalog-identity-only select population + truthful
unavailable state; credential-hint map reuse (no copied label map); FileReader
base64 + prefix strip + memory-only custody (no storage/fetch/XHR/innerHTML in
the block); 128 KiB pre-check ordering before read and POST; single POST site
with the exact two-field body and no other provider route call sites; submit
guards + 401 early return + session fences; reason-map coverage of all 27
fixed reasons + hasOwnProperty + honest fallback; exact 8-field response type
validation; honest fixed render branches (textContent only); sign-out reset
order/custody; mirror byte equality; frozen-segment boundary; non-ASCII
discipline of the new region (pure-ASCII HTML section; only the em dash
already used by the consent copy).

## Mirror SHA-256 evidence (worktree bytes, both sides equal)

- src/nexus/management/static/index.html == nexus/management/static/index.html:
  5AE142BB0407A0A02D35148CC531BD475BA320EC682530DC8D94B9C0FC68D248
- src/nexus/management/static/app.js == nexus/management/static/app.js:
  55584A6BF23F5B7CFD5788A1ECFA14934A5BCCD04AB12BAD9F8D09FF9394DB84

Both copies made with Copy-Item (byte-exact, no re-serialization). New test
file SHA-256: 50484970CA6216AD8EE3401B90889BD35F8394262524527489E09DBA5518B11C.
Modified v10 test file SHA-256 (post-edit):
E07AF22437BD21EA7D2A7B223A10C865121760118F992F2C813AFDC0BD9CED40.

## CURRENT-STATUS append evidence

- Pre-append: size 483,097 bytes, SHA-256
  D435941D75D520FEBDFBB6C8DA40090AEF2AD1488A9C349FC064A04A7C80526E, final
  bytes 64-2E-0D-0A (the file already ended with CRLF; pure CRLF verified —
  no bare LF byte anywhere).
- Append method: [IO.File]::AppendAllText with New-Object
  System.Text.UTF8Encoding($false) (no BOM), CRLF line endings inside the
  entry. The existing trailing CRLF is the entry separator (no blank line
  between entries, slice-5/6 precedent); heading uses the ASCII-hyphen dated
  convention " - " and the spaced "(count 138)" format.
- Post-append verification: the first 483,097 bytes were compared
  byte-by-byte against the pre-append content and are identical; the
  appended region is 3,740 bytes. Post-append: size 486,837 bytes, SHA-256
  D4042DE7E0CD3CB5414299971CEC6EC877B4A3E1F17DACEFC044ADF0DC6E5B2A. The
  file remains pure CRLF (no bare LF byte); heading count 199 -> 200; the
  count-137 entry is intact and the entry boundary carries no blank line
  (the pre-existing trailing CRLF is the separator).

## Pre-existing disclosures (not this slice, not fixed)

- tests/test_management_batch_composition.py carries 7 known pre-existing
  reds; NOT run in this slice per instruction; unchanged by it.
- The three test_management_a02_projection.py reds are pre-existing H12
  projection-hash mismatches (baseline 3 failed / 54 passed across the five
  populations; identical failing set after the slice — see the comparison
  table above). projection.json and the baseline test files were not edited.
- The modified nexus_debug.log / nexus_info.log and the untracked evidence
  directories present in git status before this slice were not touched,
  staged or committed; stash@{0} untouched.

## Honest limitations and deferred items

- Source/evaluator controls only: no browser, render, keyboard, 200%,
  contrast or human acceptance is claimed or implied; installed-app replay
  remains pending (consistent with the slice-3/6 precedent).
- static_valid remains the slice-6 bounded static subset verdict — not
  OpenVPN/crypto compatibility, credential availability, tunnel establishment
  or traffic verification. The UI renders it as such.
- The file is read into browser memory only for this request; nothing is
  persisted by the UI, and no fetch/transport authority is added. Dependency
  files referenced by _FILES directives are still not resolved (slice-6
  limitation, unchanged).
- No credentials appear in this receipt, the new markup, the new JS, the tests
  or the responses; all fixtures are synthetic and no live server was
  contacted.

## Commits

Two exact-path commits on feature/web-control-centre-v01 (source+tests+mirror;
receipt+CURRENT-STATUS entry). Hashes in git log. Not pushed, not merged.
