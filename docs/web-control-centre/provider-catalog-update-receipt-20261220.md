# Provider catalog update receipt (slice 8, 2026-12-20)

## Scope

Bounded slice: a catalog increment-update evaluation seam. A new module
compares a candidate catalog directory against the bundled catalog and
returns a structured, nonsecret report. Evaluation only: it never applies,
never writes and never fetches anything. No server wiring, no UI wiring, no
network in this slice; tests are mocked (tmp_path fixtures) only.

Files created (exact paths):

- src/nexus/providers/catalog_update.py (new)
- nexus/providers/catalog_update.py (new, byte-identical mirror, SHA-256
  verified below)
- tests/test_provider_catalog_update.py (new, 28 tests)
- docs/web-control-centre/provider-catalog-update-receipt-20261220.md
  (this file, pure LF)
- docs/web-control-centre/CURRENT-STATUS.md (one appended entry, count 139,
  pure CRLF discipline)

Untouched, as required: src/nexus/providers/catalog.py and catalog.json (both
trees), http_transport.py, server.py (both trees), all static files, all
other test files. No push, no merge.

## Settled design decisions (followed exactly)

- Public API: evaluate_catalog_update(candidate_root) -> CatalogUpdateReport.
  The current catalog is always the bundled one, read via
  catalog(Path(__file__).resolve().parent); catalog.json is a sibling of
  catalog_update.py in both trees. catalog and CatalogError are imported from
  .catalog; catalog.py is not modified.
- CatalogUpdateReport is a frozen dataclass with exactly the fixed fields:
  accepted (bool), current_version (str), candidate_version (str | None, None
  when unreadable/invalid), added (sorted service ids in candidate not in
  current), removed (sorted ids in current not in candidate), changed
  (tuple[ChangedService, ...], frozen: service_id + sorted dotted field paths
  such as "name", "ovpn.source", "notes"), distribution_changes
  (tuple[DistributionChange, ...], frozen: service_id, old, new; for services
  whose ovpn.distribution value changed; a subset of changed) and
  refusal_reason (str | None; None when accepted).
- Refusal reasons are the fixed enum ONLY: "candidate_unreadable" (candidate
  path missing/not a dir/no catalog.json), "candidate_invalid" (catalog()
  raises CatalogError; the message is never echoed), "version_not_newer"
  (candidate catalog_version not strictly greater than current).
- Validation order: a pre-existence check on candidate_root/catalog.json
  (OSError/FileNotFoundError-safe) classifies file-level failures as
  candidate_unreadable; then catalog(candidate_root) is called and any
  CatalogError is classified candidate_invalid; then the version gate.
- Version compare: "YYYY.MM.DD.N" parsed as a tuple of 4 ints; the candidate
  must be strictly greater (numeric, so .9 < .10).
- Diff: built by service id from the two validated catalogs. For each common
  id the full entry dict is compared field by field; the ovpn sub-dict is
  compared per key as dotted "ovpn.<key>" paths; changed field paths are
  sorted per service.
- No content echo: the report may contain only ids, dotted field names,
  version strings and distribution enum values. Never names/website/notes/
  URLs/candidate file content; CatalogError messages are never included.
- No application: the module docstring states the report is informational;
  applying an update is a custody act (reviewed commit), not a runtime
  operation. There are no writes anywhere in the module.

## Test population and counts (exact, replayed via scripts/safe_pytest.py)

Invocation: $env:PYTHONPATH="H:\nexus-wcc-v01";
C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P
scripts\safe_pytest.py -q -o addopts= <file>

- tests/test_provider_catalog_update.py: 28 passed in 0.13s (new).
  Offline guard blocked events: [].
- tests/test_provider_catalog.py: 36 passed in 1.15s (unchanged).
- tests/test_provider_transport_wiring.py: 39 passed in 5.22s (unchanged).
- tests/test_provider_custom_injection.py: 60 passed in 4.65s (unchanged).
- tests/test_management_a02_projection.py: 3 failed, 11 passed in 0.09s -
  exactly the pre-existing failing set:
  - test_only_reviewed_workspace_delta_is_projected[app.js]
  - test_only_reviewed_workspace_delta_is_projected[index.html]
  - test_only_reviewed_workspace_delta_is_projected[style.css]
  Pre-existing H12 projection-hash reds; this slice touches no projected
  file, so the identical failing set proves projection neutrality.
- Offline guard blocked events: [] in every run.

New-test breakdown (28 collected): version gate (bundled-vs-itself refused
version_not_newer; newer+identical accepted with empty diffs; older refused;
same-version refused; numeric .9/.10 boundary parametrized; direct
_version_tuple semantics for the strict-greater .9/.10 and 2-vs-10 numeric
compare); diffs (add service; remove service; change name; change ovpn.source;
change notes; change website+credential_type+ovpn.availability with sorted
multi-field paths; change ovpn.distribution with exact DistributionChange;
distribution-changes-subset-of-changed; combined multi-service change with all
lists correct); refusals (schema=2 -> candidate_invalid; bad version grammar
-> candidate_invalid; missing candidate dir -> candidate_unreadable; dir
without catalog.json -> candidate_unreadable; non-directory root ->
candidate_unreadable; refusal_reason within the fixed enum parametrized over
all three reasons); custody (no-echo serialization check with a synthetic
marker in candidate website/notes/name plus exact field-vocabulary pin; all
three report dataclasses frozen (FrozenInstanceError on assignment); catalog
reader imports cleanly and still returns the shipped 7 services at
2026.12.20.1 - no git-blob comparison; mirror SHA-256 equality).

Honest process disclosure: the first run of the new file was 1 failed / 27
passed - the failure was a bug in the test's own field-vocabulary allow-set
(top-level dotted paths are plain names like "name", not id-like tokens); the
test was corrected and the committed state is the 28-passed run above. No
production module code changed after the first run.

## Mirror SHA-256 evidence (worktree bytes, both sides equal)

- src/nexus/providers/catalog_update.py == nexus/providers/catalog_update.py:
  E384A28E3E06EF6003AE852298378AFD1A9EB1BEFDDDB7BB3D096442408086B6

Mirror copy made with Copy-Item (byte-exact, no re-serialization). catalog.py
(722BED41AA957340AA667260B9145F41968A38B01E0821931BDE589CD46E45B6) and
catalog.json (661E79C8DC6A313EC10A215E99B07FA725A84EEF3CCB757461C243AE2B37FB67)
were verified equal across both trees before and after the slice and are
unmodified in the worktree.

## CURRENT-STATUS append evidence

- Pre-append: size 486,837 bytes, SHA-256
  D4042DE7E0CD3CB5414299971CEC6EC877B4A3E1F17DACEFC044ADF0DC6E5B2A, final
  bytes 64-2E-0D-0A (the file already ended with CRLF; pure CRLF verified -
  no bare LF byte anywhere).
- Append method: [IO.File]::AppendAllText with New-Object
  System.Text.UTF8Encoding($false) (no BOM), CRLF line endings inside the
  entry. The existing trailing CRLF is the entry separator (no blank line
  between entries, slice-5/6/7 precedent); heading uses the ASCII-hyphen
  dated convention " - " and the spaced "(count 139)" format. The entry is
  pure ASCII.
- Post-append: size 490,585 bytes (486,837 + 3,748 appended bytes), SHA-256
  6E4EF1D4EF4DB2A6834F958FFF6140F19F3B27F2A3BBADBD7480995D9C9F85AF. The
  first 486,837 bytes were compared byte-by-byte against a pre-append
  snapshot and are IDENTICAL. CR count == LF count (5,464 == 5,464): the
  file remains pure CRLF. Last two bytes 0D 0A.
- Heading counts: all-H2 ("^## ") 200 -> 201; dated "^## 2026-" subset
  195 -> 196. The count-138 entry is intact and the entry boundary carries
  no blank line.
- Self-reference note: the appended entry states the pre-append size/SHA and
  the post-append size; the post-append SHA-256 cannot be embedded inside the
  entry itself (it depends on the full file content including that string),
  so it is recorded here, per the slice-6/7 precedent.

## Metric disambiguation note

dated-heading convention counts all H2 lines (^## ); the ^## 2026- subset
differs because 2 trailing-date-form and 3 undated H2 headings exist;
slice-7 receipt's 199->200 used the all-H2 metric and is accurate.

## Pre-existing disclosures (not this slice, not fixed)

- tests/test_management_a02_projection.py carries 3 known pre-existing H12
  projection-hash reds (app.js/index.html/style.css); re-run after the slice
  with the IDENTICAL failing set (3 failed / 11 passed); projection.json and
  the baseline test files were not edited.
- The 7 tests/test_management_batch_composition.py reds remain unfixed; NOT
  run in this slice, per instruction; unchanged by it.
- The modified nexus_debug.log / nexus_info.log and the untracked evidence
  directories present in git status before this slice were not touched,
  staged or committed; stash@{0} untouched.

## Honest limitations and deferred items

- Source/evaluator controls only: no browser, render, keyboard, 200%,
  contrast or human acceptance is claimed or implied; installed-app replay
  remains pending (consistent with the slice-3/6 precedent).
- The evaluation seam is a library function only: no server route, no UI
  control and no caller consumes it in this slice; wiring it (if ever
  authorized) is a separate bounded slice.
- The report compares catalog METADATA only; it is not an OpenVPN/compatibility
  or runtime verification of any kind.
- No credentials appear in this receipt, the new module or the tests; all
  fixtures are synthetic (.invalid domains) and no live server was contacted.

## Commits

Two exact-path commits on feature/web-control-centre-v01 (source+tests+mirror;
receipt+CURRENT-STATUS entry). Hashes in git log. Not pushed, not merged.
