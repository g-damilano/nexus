# Slice 9 receipt: catalog update evaluation route (2026-12-20)

Branch: feature/web-control-centre-v01. Commits: c3fb577a (source + mirror +
tests; full hash c3fb577ab8983adfb5389748a61bc200f2faf149) and the follow-up
exact-path commit carrying this receipt plus the CURRENT-STATUS count-140
entry (see git log for its hash). Not pushed, not merged.

## Scope

Files created/edited (exact set, nothing else):

1. src/nexus/management/server.py (edited: `import tempfile`, the
   `evaluate_catalog_update` import, CATALOG_UPDATE_LIMIT /
   MAX_CATALOG_UPDATE_REQUEST constants, the `provider_catalog_update`
   handler after `provider_custom_injection`, and the
   `/api/provider-catalog-update` route registration).
2. nexus/management/server.py (byte-identical mirror copy).
3. tests/test_provider_catalog_update_route.py (new, 28 tests).
4. docs/web-control-centre/provider-catalog-update-route-receipt-20261220.md
   (this receipt, pure LF).
5. docs/web-control-centre/CURRENT-STATUS.md (one appended count-140 entry,
   pure CRLF discipline; see byte evidence below).

Untouched as required: src/nexus/providers/* (catalog.py, catalog_update.py,
catalog.json, http_transport.py, custom_injection.py are read-only imports),
all static files, every other test, tests/linux_server_package_replay.py.
No UI, no network, no fetch, no persistence beyond the ephemeral temp
directory; stash@{0}, nexus_debug.log, nexus_info.log and all untracked
pre-slice files were not touched.

## Settled design (implemented exactly)

- Constants near the slice-6 block: `CATALOG_UPDATE_LIMIT = 64 * 1024`
  (mirrors catalog.py's private `_MAX_BYTES`, defined locally like slice 6
  did with PROFILE_LIMIT) and
  `MAX_CATALOG_UPDATE_REQUEST = 4 * ((CATALOG_UPDATE_LIMIT + 2) // 3) +
  8 * 1024` = 95576.
- Handler `provider_catalog_update(request)` sits directly after
  `provider_custom_injection` and before `provider_transport` - outside the
  provider-transport consent region, so the slice-3 purity scan contract is
  untouched (verified: test_provider_transport_wiring region scan passes
  unweakened).
- Body is EXACTLY {"candidate": <base64 str>}; any other field set or wrong
  type -> ConsentError("invalid_catalog_update_fields"); non-identity
  Content-Encoding -> ConsentError("content_encoding_not_supported");
  oversize raw body (HTTPRequestEntityTooLarge via
  request.clone(client_max_size=MAX_CATALOG_UPDATE_REQUEST)) ->
  ConsentError("candidate_too_large"); invalid JSON/media type ->
  ConsentError("invalid_request_body"); bad base64 (validate=True) ->
  ConsentError("invalid_base64"); decoded length > CATALOG_UPDATE_LIMIT ->
  ConsentError("candidate_too_large").
- Evaluation: the decoded bytes are written to a fixed catalog.json name
  inside `tempfile.TemporaryDirectory()` (the only filesystem write in the
  route; removed when the request ends) and passed to
  `evaluate_catalog_update(tmp)` from the slice-8 seam. The bundled catalog
  read happens inside evaluate_catalog_update; CatalogError is not caught
  and propagates to the protect middleware's fixed 503 (same as
  provider_catalog). Evaluation only: applying an update remains a custody
  act (reviewed commit), never a runtime operation.
- Response fixed fields only (tuples converted to lists): accepted (bool),
  current_version (str), candidate_version (str|null), added (list[str]),
  removed (list[str]), changed (list[{service_id, fields}]),
  distribution_changes (list[{service_id, old, new}]), refusal_reason
  (str|null). Candidate names, websites, notes, URLs and raw file content
  are never echoed (tested with a distinctive marker).
- Route registration: `app.router.add_post("/api/provider-catalog-update",
  provider_catalog_update)` after the custom-injection registration.
- Both server.py trees end byte-identical (edit src, Copy-Item to the nexus/
  mirror, SHA-256 equality verified; asserted in the new test file).

## Test evidence (exact output lines)

Invocation for every run: `$env:PYTHONPATH="H:\nexus-wcc-v01";
C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P
scripts\safe_pytest.py -q -o addopts= <file>`.

- tests/test_provider_catalog_update_route.py: "28 passed in 5.03s"
  ("Offline guard blocked events: []").
- tests/test_provider_custom_injection.py: "60 passed in 4.59s".
- tests/test_provider_transport_wiring.py: "39 passed in 5.22s" (includes
  the region purity scan - not weakened).
- tests/test_provider_catalog.py: "36 passed in 1.18s".
- tests/test_provider_catalog_update.py: "28 passed in 0.14s".
- tests/test_management_a02_projection.py: "3 failed, 11 passed in 0.09s"
  with the failing names exactly
  test_only_reviewed_workspace_delta_is_projected[app.js],
  test_only_reviewed_workspace_delta_is_projected[index.html],
  test_only_reviewed_workspace_delta_is_projected[style.css] - the
  pre-existing H12 set; this slice touches no projected file, so the
  identical set proves neutrality.

Honest process disclosure: the first run of the new test file was
"1 failed, 27 passed" due to a test-side bug only (the no-echo assertion
compared bytes against a string: `content[:64] not in response.text`); it
was fixed to `content[:64].decode("ascii")` before the commit and the final
run is 28/28 as recorded above. No server.py change was involved.

## Mirror SHA-256 (both trees equal)

server.py: A3F62CEC881FD513B0FDF34EB8E6EF4F7250D580D58EAAAFD24B48F0274A9968
(src/nexus/management/server.py == nexus/management/server.py, verified by
Get-FileHash after Copy-Item and re-asserted by
tests/test_provider_catalog_update_route.py::test_server_mirror_is_byte_identical).

## CURRENT-STATUS byte evidence

- Pre-append: 490,585 bytes, SHA-256
  6E4EF1D4EF4DB2A6834F958FFF6140F19F3B27F2A3BBADBD7480995D9C9F85AF
  (matches the pre-slice pin exactly; CR count == LF count == 5464; last
  two bytes 0D 0A; all-H2 201; dated 196).
- Post-append: 494,941 bytes (= 490,585 + 4,356 appended bytes), SHA-256
  D0338D73C61060821EFE1007BDD1FDE581EDB9E792935D24A71197C5B9485710.
- Prefix check: the first 490,585 bytes of the post-append file are
  byte-identical to the pre-append file (prefix SHA-256 equals the pre SHA).
- CRLF purity: CR count == LF count == 5470; last two bytes 0D 0A. The
  appended entry uses CRLF line endings inside; the separator is the
  existing trailing CRLF (no blank line between entries), matching the
  slice-6/7/8 format (heading, one blank line, then the Action/Evidence/
  Pre-existing disclosure/Commits bullets).
- Heading counts: all-H2 "^## " 201 -> 202; dated "^## 2026-" subset
  196 -> 197.
- Process disclosure: the first append attempt embedded a post-size number
  computed from LF byte counts instead of CRLF byte counts (494935 instead
  of 494941). It was corrected in place before the commit (same 6-digit
  width, so the file size was unaffected); the final file carries
  "post-append size 494941", consistent with the verified measurements
  above. The entry cannot embed its own post-append SHA-256 (slice-6/7/8
  precedent); the post SHA is recorded here.

## Heading-metric note

The convention count is all-H2 lines ("^## "), currently 202 after this
slice. The dated subset "^## 2026-" (197) differs by 5: two H2 headings
carry the date in trailing form ("-- bounded source commit (2026-12-14)"
and "-- SOURCE-qualified dedicated-netns candidate (2026-12-14)") and three
are undated ("## Batch UI: integrated; component and combined caller scopes
qualified", "## Next executable frontier and holds", "## Evidence"). Both
counts move by exactly +1 per dated slice entry; no other heading changed.

## Pre-existing disclosures (not this slice)

- The three a02 projection-hash reds (test_only_reviewed_workspace_delta_is_projected
  for app.js/index.html/style.css) remain unfixed and unchanged (pre-existing
  H12, present at baseline before this slice); the identical failing set in
  this slice's run proves neutrality.
- The 7 batch_composition reds (7F) remain unfixed; that population was not
  run in this slice, per instruction.
- The modified nexus_debug.log/nexus_info.log and the untracked pre-slice
  files/directories present before the slice were not touched.
- stash@{0} untouched.

## Status

Evaluation only. No UI wiring, no network, no fetch authority, no
persistence beyond the ephemeral TemporaryDirectory; applying a candidate
update remains a custody act (reviewed commit) outside this route.
Installed-app replay remains pending (source/server-controls evidence only).