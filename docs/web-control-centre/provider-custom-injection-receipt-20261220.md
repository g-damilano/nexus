# Provider custom injection receipt (slice 6, 2026-12-20)

## Scope

Bounded slice: catalog-aware custom injection pre-qualification. An
operator-supplied .ovpn is validated against a bundled catalog service entry
and statically pre-qualified as an injection candidate layered on catalog
defaults. Local code + mocked tests only: no network, no execution, no
persistence of file bytes or secrets, no live-server changes. UI wiring is
deferred to a follow-on slice (app.js, index.html untouched; their frozen
pins in tests/test_provider_transport_wiring.py still pass).

Files created/modified (exact paths):

- src/nexus/providers/custom_injection.py (new)
- nexus/providers/custom_injection.py (new, byte-identical copy)
- src/nexus/management/server.py (modified: import, module constant, one
  handler, one route registration)
- nexus/management/server.py (byte-copy of src, SHA-256 verified equal)
- tests/test_provider_custom_injection.py (new, 60 tests)
- docs/web-control-centre/provider-custom-injection-receipt-20261220.md (this file)
- docs/web-control-centre/CURRENT-STATUS.md (one appended entry, count 137)

## Design decisions

### Whitelist reuse (no fallback needed)

custom_injection.py imports the directive constants directly from
nexus.utilities.profile_inventory (_INLINE, _FILES, _FLAGS, _TOKENS,
_NUMBERS, _DANGEROUS, _TOKEN) as the single source of truth. No import cycle
exists (nexus.utilities imports nothing from nexus.providers; vpn_registry
imports no provider modules) - verified by the test run itself, since test
collection imports both packages. A test asserts object identity
(custom_injection._INLINE is profile_inventory._INLINE etc.), so a future
copy-paste drift would fail. PROFILE_LIMIT = 128 * 1024 is defined locally
(matches acquisition.PROFILE_LIMIT, asserted in a test; acquisition is never
imported by this module).

### Inline blocks and auth-user-pass

profile_inventory's _INLINE carries only the certificate-type names
{ca, cert, key, tls-auth, tls-crypt}; it does NOT carry auth-user-pass. This
module keeps that opaque treatment (inline content is never returned, echoed
or logged) and gives an inline <auth-user-pass> block its own fixed reason
inline_credential_unsupported: literal embedded credentials are never
accepted; credentials come at runtime via the existing inject_credentials
seam. Every other inline tag outside _INLINE stays unsupported_inline_syntax.
A bare auth-user-pass directive (no file argument) is accepted as managed-
account syntax and sets credential_requirement="managed_account". askpass is
refused (unsupported_arguments; this module has no allow_managed_auth seam).

### Divergences from profile_inventory._parse (disclosed)

- No profile directory exists for an operator-supplied blob, so _FILES
  directives (ca/cert/key/tls-auth/tls-crypt/crl-verify) are validated for
  argument shape only; dependency files are never opened or resolved in this
  slice. static_valid means the bounded subset passed, NOT OpenVPN/crypto
  compatibility or runtime reachability.
- askpass -> unsupported_arguments instead of credential_prerequisite_unverified.
- All other fixed reasons mirror profile_inventory's vocabulary
  (unsupported_encoding, unsupported_control_character,
  unsupported_directive_encoding, unsupported_escape_syntax,
  unsupported_quoting, unsafe_directive, unsupported_arguments,
  unsupported_device, unsupported_protocol, unsupported_remote,
  unsupported_dependency_syntax, duplicate_credential_directive,
  empty_inline_block, unsupported_inline_syntax, unterminated_inline_block,
  unsupported_directive, required_client_directive_missing,
  certificate_key_pair_incomplete) plus profile_too_large (size cap before
  any parsing) and inline_credential_unsupported.

### Credential-type match matrix (closed mapping)

username_password -> managed_account; service_credentials -> managed_account;
account_id -> none; account_number -> none. credential_type_match is
(parsed requirement == mapped value); a mismatch is still a 200 qualification
with fixed reason credential_type_mismatch (never an error). A retired-
availability service (mullvad/account_number) carries no extra rule; covered
by a dedicated test.

### Route: POST /api/provider-custom-injection

- Reuses the provider_transport_consent pattern: authenticated + same-origin
  + CSRF via the existing protect middleware; strict JSON body
  {"provider_id": str, "profile": base64-of-ovpn-bytes}; strict field set;
  strict base64 (validate=True); catalog lookup through the strict bundled
  reader (CatalogError -> fixed 503 provider_catalog_unavailable via
  protect; missing/changed catalog covered by a test).
- Refusals are fixed nonsecret ConsentError reasons mapped to 400 by protect:
  content_encoding_not_supported, invalid_request_body,
  invalid_custom_injection_fields, unknown_provider, invalid_base64,
  profile_too_large.
- Request bound: MAX_CUSTOM_INJECTION_REQUEST = 4 * ceil(128*1024/3) + 8*1024
  = 182,956 bytes, applied via request.clone(client_max_size=...) exactly
  like the upload-profile route (which uses MAX_PROFILE_REQUEST = 4*ceil(
  MAX_PROFILE_BYTES/3)+8 KiB); the decoded-content cap (128 KiB) is checked
  again after decode. Both overflow paths map to fixed 400 profile_too_large
  per the settled route spec (upload-profile uses 413 for the same
  condition; this slice's spec settled on 400 via the ConsentError style).
- 200 response is the exact fixed field set: provider_id, catalog_version,
  sha256, static_valid, credential_requirement, credential_type,
  credential_type_match, reason (null when fully valid). The response never
  echoes profile bytes, base64 or inline content (purity-tested); memory-only,
  nothing persisted, no transport, no fetch.
- Handler placement: deliberately defined before provider_transport so the
  slice-3 region purity scan
  (test_new_server_handler_region_never_references_credentials, which scans
  server.py from provider_transport to inventory) keeps its original
  unweakened contract for the consent handlers. The new route's no-echo
  contract is enforced by its own tests. Disclosed here because the first
  draft placed the handler inside that region and the scan correctly fired;
  the scan was NOT modified.

## Test population and counts (exact, replayed via scripts/safe_pytest.py)

Invocation (each population separately, plus one combined run):
$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= <path>

- tests/test_provider_custom_injection.py: 60 passed (new).
- tests/test_provider_catalog.py: 36 passed (regression, unchanged count).
- tests/test_provider_transport_wiring.py: 39 passed (regression, unchanged
  count; includes the region purity scan and the server.py mirror-byte-equality
  custody test, both green after the handler move).
- tests/test_topology_installed_command.py: 16 passed (regression, unchanged).
- Combined single invocation of the four files: 151 passed, offline guard
  blocked events: [] in every run.
- tests/test_management_batch_composition.py was NOT run, per slice
  instruction (known pre-existing 7 failed/35 passed reds; disclosed below,
  not fixed here).

New-test breakdown: module basics (limit equality + whitelist identity, valid
managed/plain qualification, oversized-before-parse, error type), 18
parametrized fixed-reason cases, inline-ca opacity, inline auth-user-pass
rejection, 8-case match matrix, retired-entry check, route 401 (anonymous +
forged session), 403 origin/CSRF (2 cases), 400 unknown_provider, 400 bad
base64/field shapes (7 cases), 400 invalid-field/oversized shapes (6 cases),
400 oversized raw body, 200 exact fixed field set, 200 mismatch with fixed
reason, 200 static-invalid with fixed reason, response purity, fixed 503
without catalog, no-side-effects (config bytes unchanged, no .ovpn written),
2 mirror-parity tests.

## Mirror SHA-256 evidence (worktree bytes, both sides equal)

- src/nexus/providers/custom_injection.py == nexus/providers/custom_injection.py:
  E48A79AA069DC7C516D375A1D5368BDF9DE5D6D8D897039F52CB391E3EDC9C78 (236 lines)
- src/nexus/management/server.py == nexus/management/server.py:
  0621578EC9D7D87AC72F704A1D8C946BFF750F4049E738FBF2F3A5B4BE33A73D (2174 lines)

Both copies made with Copy-Item (byte-exact, no re-serialization). The
server.py mirror hash covers the final post-move state (handler before
provider_transport); it supersedes the intermediate hash recorded during
development.

## CURRENT-STATUS append evidence

- Pre-append: size 479,633 bytes, SHA-256
  11538CB71248BEF9389A426B1F1CD8BD8A20C7A19E7A5DC3E2944BC25E097065, final
  bytes 64-2E-0D-0A (the file already ended with CRLF).
- Append method: [IO.File]::AppendAllText with New-Object
  System.Text.UTF8Encoding($false) (no BOM), CRLF line endings inside the
  entry. Because the file already ended with CRLF, that trailing CRLF is the
  entry separator; appending an additional \r\n would have created a blank
  line, violating the no-blank-line-between-entries rule and the slice-5
  precedent (commit 2def86c1 appended its entry directly at the same
  boundary). The entry uses the ASCII-hyphen dated-heading convention " - "
  and "(count 137)" spaced format.
- Post-append verification: the first 479,633 bytes were compared
  byte-by-byte against the pre-append content and are identical; the
  appended region is 3,464 bytes (3,457 LF-normalized entry text converted
  to CRLF plus its trailing CRLF). Post-append: size 483,097 bytes, SHA-256
  D435941D75D520FEBDFBB6C8DA40090AEF2AD1488A9C349FC064A04A7C80526E. The
  file remains pure CRLF (CR count 5,452 = LF count 5,452); heading count
  198 -> 199; the count-136 entry is intact.
- Blob note: core.autocrlf=true and CURRENT-STATUS.md is marked `text: auto`,
  so committed blobs are LF-normalized; prefix verification of a committed
  blob against the CRLF worktree requires LF->CRLF conversion (or comparing
  with --textconv). The worktree bytes are the authoritative evidence above.

## Pre-existing disclosures (not this slice, not fixed)

- tests/test_management_batch_composition.py carries 7 known pre-existing reds
  (test_exact_both_parent_projections x6 +
  test_all_94_composed_package_members_and_mirrors_are_closed; 35 passed).
  Not run in this slice per instruction; unchanged by it.
- __pycache__ directories (e.g. src/nexus/providers/__pycache__,
  nexus/providers/__pycache__) exist as untracked noise; the modified
  nexus_debug.log / nexus_info.log and the untracked evidence directories
  present in git status before this slice were not touched, staged or
  committed.
- The slice-3 receipt's service_control.py src/mirror divergence was closed
  by slice 5 (count 136) and remains closed; no new divergence was introduced
  (both server.py copies byte-equal, verified above and by the mirror-parity
  tests in this slice).

## Honest limitations and deferred items

- static_valid is a bounded static subset verdict, not OpenVPN/crypto
  compatibility, credential availability, tunnel establishment, DNS or
  traffic verification; nothing was executed, fetched or persisted in this
  slice.
- Dependency files referenced by _FILES directives are not resolved here
  (shape-only validation); injection-time resolution is follow-on work.
- UI wiring (Settings presentation of the qualification result), the actual
  injection execution path, and any fetch/transport authority are deferred to
  follow-on slices with separate authority.
- No credentials appear in this receipt, the new module, the route, the tests
  or the responses; all fixtures are synthetic.

## Commits

Two exact-path commits on feature/web-control-centre-v01 (source+tests+mirror;
receipt+CURRENT-STATUS entry). Hashes in git log. Not pushed.