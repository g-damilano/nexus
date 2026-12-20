# Provider catalog update evaluation UI receipt (slice 10) - 2026-12-20

## Scope and authority

Slice 10 of the provider-catalog workstream on `feature/web-control-centre-v01`:
browser UI wiring for the existing slice-9 route `POST /api/provider-catalog-update`.
No new server code, no new CSS, no provider code, no other test touched.
Allowed-file set only:

- `src/nexus/management/static/index.html` and byte-identical mirror
  `nexus/management/static/index.html`
- `src/nexus/management/static/app.js` and byte-identical mirror
  `nexus/management/static/app.js`
- new `tests/test_provider_catalog_update_ui.py`
- `tests/test_management_v10_providers.py` - button-count pin only (see below)
- this receipt and one `docs/web-control-centre/CURRENT-STATUS.md` append

Frozen app.js segments remained byte-identical (SHA-256, brace-matched bodies):
`servicePresentations` `53ec8eb44ebb43f3bd9fae2296549d758461a363d14cfa3770f194e469343c75`,
`controlBlocker` `08b6ebbc99439e832a45af39e4356dc280ece1848af7d83a7c184b182ec7bf89`,
`requestControl` `55a61586ed932d00e87580adc4819dcdb5f3245d0bef4566e330b83d1b0dde6a`.
`style.css` (both trees) and `server.py` (both trees) untouched this slice:
style.css SHA-256 `4c2e119f96999405e1153903ec1f25731aa7bb486eaca4f5b61562f01b0769e8`
(git blob `302fa06ea4fd7b1b36cab91ecc93c983c93db873`, equal to HEAD in both trees),
server.py SHA-256 `a3f62cec881fd513b0fdf34eb8e6ef4f7250d580d58eaaafd24b48f0274a9968`
(mirror-equal, unmodified in git status).

## What landed

### Markup (`index.html`, both trees)

New nested section `<section id="provider-catalog-update" class="nx-stack"
aria-labelledby="provider-catalog-update-title">` directly after
`#provider-custom-injection`'s close, inside `#provider-catalog` (line 141,
between the custom-injection close and the catalog close). Children, in order:

- `h4#provider-catalog-update-title` "Catalog update evaluation"
- `p.nx-note` evaluation-only disclosure: applying a catalog update is a
  reviewed custody act (a reviewed commit), never a runtime operation; the
  file is read into this browser's memory only, sent once to this
  installation, never uploaded to the provider, never written to disk by
  this build, never retained afterwards
- `div.nx-field` > label + `input#provider-catalog-update-file`
  (`class="nx-input" type="file" accept=".json,application/json" disabled`)
- `div.nx-row` > `button#provider-catalog-update-submit`
  (`class="nx-btn" type="button" disabled`) "Evaluate candidate"
- `p#provider-catalog-update-result` (`class="nx-note" role="status"
  aria-live="polite" hidden`)

Existing design-system classes only (`nx-stack`, `nx-field`, `nx-input`,
`nx-row`, `nx-btn`, `nx-note`); zero style.css change. Both controls start
fully disabled. New markup region is pure ASCII.

### Wiring (`app.js`, both trees)

- State: `let providerCatalogUpdatePending = false;` next to the slice-7
  state variables, with a custody comment.
- Sign-out reset (mirroring the slice-7 block): clears the pending flag,
  file value/disabled, submit disabled, result textContent/hidden - all
  three new ids, in the existing reset ordering.
- `initProviderCatalogUpdate(services)` wired into the `openProviders()`
  catalog-load chain after `initProviderCustomInjection(services)`: resets
  the sub-panel and enables the file control only when the installed catalog
  is present (`Array.isArray(services) && services.length > 0`) and a
  session exists. A broken catalog still answers the route with the fixed
  503 `provider_catalog_unavailable`, rendered as fixed text.
- `evaluateProviderCatalogUpdate()`: gated on `busy || !session ||
  initialisationMode || providerCatalogUpdatePending`; reads the chosen file
  with `file.arrayBuffer()`; converts to base64 in 32 KiB chunks
  (`String.fromCharCode(...bytes.subarray(offset, offset + 32768))` then
  `btoa`) - never one spread over the whole file; POSTs exactly once through
  the shared CSRF `api()` helper with the exact one-field body
  `{candidate: btoa(binary)}`. A session capability fence
  (`const capability = session; ... if (capability !== session) return;`)
  guards read, encode and response. 401 rides the existing session fence
  (the `api()` helper signs out; the handler returns without echoing). Any
  other failure renders fixed text from the fixed reason map - server error
  text is never echoed.
- Fixed reason map covers all five slice-9 400 reasons
  (`content_encoding_not_supported`, `candidate_too_large`,
  `invalid_request_body`, `invalid_base64`,
  `invalid_catalog_update_fields`) plus the fixed 503
  `provider_catalog_unavailable`, with an honest unknown-reason fallback.
- Response shape-checked against the exact eight-field report before
  rendering (`accepted`, `current_version`, `candidate_version`, `added`,
  `removed`, `changed`, `distribution_changes`, `refusal_reason`); a
  malformed report renders the fixed text "Catalog update evidence is
  unavailable." A second fixed map covers the report-level refusal enum
  (`candidate_unreadable`, `candidate_invalid`, `version_not_newer`) with an
  honest fallback.
- `renderProviderCatalogUpdateReport()` renders the fixed report fields only
  via `result.replaceChildren()` + `document.createTextNode(...)` (and
  `createElement("br")` separators) - text nodes only, no HTML parse of
  server text. Candidate file content, name and size are never rendered;
  the word `innerHTML` appears nowhere in app.js (whole-file ban pinned by
  the v10 providers census).
- Listeners: file `change` -> `providerCatalogUpdateState` (submit gating
  mirrors custom injection: busy/pending/session/initialisation/file-selected);
  submit `click` -> `evaluateProviderCatalogUpdate`. Registered exactly once.
- `node --check` on app.js: OK. Pure CRLF preserved (CR==LF==5023).

### Test pin disposition (`tests/test_management_v10_providers.py`)

`test_providers_pane_topology_is_unchanged` providers-pane button count
`len(buttons) == 9` -> `== 10`: slice 10 adds exactly one non-submit button,
`#provider-catalog-update-submit`, inside the catalog's evaluation
sub-panel. Reviewed-topology custody update, precedent slice 7's 8->9; the
form/submit/list counts and every other pin are untouched. No other pin
changed: the POST-site census covers `/api/provider-setup` only, and the
v10 token-leak test only forbids `nx-v10-*` classes (none added).

## Test evidence (exact, this run)

Invocation: `$env:PYTHONPATH="H:\nexus-wcc-v01";
C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P
scripts\safe_pytest.py -q -o addopts= <file>`; offline guard active, zero
blocked events in every run.

- `tests/test_provider_catalog_update_ui.py` (new): **20 passed** in 0.38s
- `tests/test_management_v10_providers.py`: **34 passed** in 0.12s
- `tests/test_provider_custom_injection.py`: **60 passed** in 4.64s
- `tests/test_provider_catalog_update_route.py`: **28 passed** in 5.45s
- `tests/test_provider_transport_wiring.py`: **39 passed** in 6.38s
- `tests/test_provider_catalog.py`: **36 passed** in 1.21s
- `tests/test_provider_catalog_update.py`: **28 passed** in 0.17s
- `tests/test_management_a02_projection.py`: **3 failed, 11 passed** -
  exactly the pre-existing H12 set
  `test_only_reviewed_workspace_delta_is_projected[app.js]`,
  `[index.html]`, `[style.css]`; identical failing set before and after
  this slice, proving projection neutrality (the pinned A02 projection
  proof predates slices 3-10; closure is a separate qualification, not
  this slice's scope).

Batch runs cross-checking the same totals: v10 providers + custom injection
+ catalog update route = 122 passed; transport wiring + provider catalog +
catalog update = 103 passed.

The new UI test file is static-file shape only: markup placement/attributes,
app.js wiring contracts, sign-out reset custody, mirror byte equality,
frozen-segment custody, style.css/server.py untouched pins and bundled
catalog integrity (`catalog()` -> 7 services, version `2026.12.20.1`, ids
pia/protonvpn/nordvpn/ivpn/windscribe/airvpn/mullvad).

## Custody evidence

Mirror SHA-256 (post-commit, both trees byte-identical):

- `index.html`: `BFD04A86FD9438DF37606E86AE5EFD5FCAF57C9A0A8AF6FFA6232D1FBF7A3580`
- `app.js`: `4373363C6573C7C55FD548AA71014CA2A00FC1C790B3708DFDA22C2FE9C629E6`

Commit 1: `52afdfcd9fda08eb49908b579ef589f26c625c28` - "Slice 10: catalog
update evaluation UI wiring"; exactly six files staged by exact path
(index.html x2, app.js x2, new UI test, v10 pin edit); 644 insertions,
3 deletions. No `-u`/`-A`/`-a` staging; stash, `nexus_debug.log`,
`nexus_info.log` and all pre-existing untracked files untouched.

## CURRENT-STATUS byte evidence (pre-append, re-verified before append)

- pre size: 494,941 bytes
- pre SHA-256: `D0338D73C61060821EFE1007BDD1FDE581EDB9E792935D24A71197C5B9485710`
- CR count == LF count == 5,470 (pure CRLF); last two bytes `0D 0A`
- heading counts pre: all-H2 (`^## `) 202; dated H2 (`^## 2026-`) 197

Append method: `[IO.File]::AppendAllText` with
`New-Object System.Text.UTF8Encoding($false)` (UTF-8 no BOM); the existing
trailing CRLF is the separator (no blank line added); CRLF inside the entry.
Appended: 4,123 bytes (4,121 entry + 2-byte CRLF terminator). Post-append
verification, all measured: post size 499,064 = 494,941 + 4,123; first
494,941 bytes byte-identical to the pre-append state (checked byte-by-byte
at append time); CR count == LF count == 5,476 (pure CRLF); last two bytes
`0D 0A`; post SHA-256
`8805FFAD85318C0BC46C967A41325187A4CEF5254C1D3B69CB0BD4E58839ABE4`;
heading counts all-H2 202 -> 203, dated `^## 2026-` subset 197 -> 198.
(The committed blob is the LF-normalized form of the CRLF working file -
489,471 bytes = 494,941 - 5,470 CRs - the repo's existing line-ending
normalization, unchanged by this slice.)

Heading-metric note: "count 141" continues the existing convention count of
all-H2 (`^## `) entries; the `^## 2026-` dated subset differs from the
all-H2 count by pre-existing undated/non-date H2 headings and is not the
counting convention.

## Pre-existing disclosure (unchanged, not this slice's)

- `tests/test_management_a02_projection.py`: exactly 3 red
  (`[app.js]`, `[index.html]`, `[style.css]`) / 11 green - pre-existing H12
  baseline, identical before and after this slice.
- Working-tree noise left untouched: modified `nexus_debug.log`,
  `nexus_info.log`; numerous pre-existing untracked evidence dirs/files
  (native-replace, v10-*, state-backup, ui-browser-header-repair,
  `scripts/management_native_replace_transaction.py`,
  `tests/test_management_native_replace_transaction.py`, etc.);
  `stash@{0}` off-limits.

## Not claimed / pending

No browser, render, keyboard, 200% zoom or human acceptance is claimed or
implied by this slice; installed-app replay of the evaluation sub-panel
remains pending. No live server contact, no network, no subprocess in any
test of this slice. Evaluation only: applying a catalog update remains a
reviewed custody act (a reviewed commit); this slice adds no apply path.