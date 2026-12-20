# Provider HTTP transport wiring — slice 3 receipt (2026-12-20)

Branch: `feature/web-control-centre-v01` (HEAD `fe3bf2235725ad213d553e10fb8ca1ec00f4bdf3` at slice start).
This slice: committed on the feature branch in two exact-path commits (source+tests+mirror; receipt+status entry). Not pushed.

## Scope

Bounded server-wiring slice for the provider HTTP transport seam (slice 2
delivered `nexus/providers/http_transport.py`). Two authenticated endpoints,
an informational consent sub-panel in the VPN services section, offline-mocked
tests and byte-identical root-mirror copies. No fetch authority is created or
exercised anywhere in this slice.

## What landed

### `src/nexus/management/server.py` (+ mirror `nexus/management/server.py`)

- `ConsentError(ValueError)` with a closed set of fixed nonsecret reasons;
  mapped in the `protect` middleware to `400 {"error": "Provider transport
  consent rejected.", "reason": <fixed>}`, placed immediately after the
  `CatalogError → 503` clause and before the generic 400 clause (both are
  ValueError subclasses, so ordering is load-bearing).
- `_consent_source_usable(source)`: defensive second gate mirroring the
  transport's narrower URL contract (https, hostname present, no userinfo,
  default port only, no IP literal).
- `Management` gains in-memory per-process state:
  `provider_transport_consent` and `provider_transport` (both start `None`;
  nothing is persisted; a process restart returns both to `None`).
- `GET /api/provider-transport` (session-auth): read-only status —
  `{wired: true, fetch_enabled: false, consent: {operator_confirmed,
  allowed_provider_ids} | null, allowed_hosts: [...] | [], caps:
  {profile_limit: 131072, archive_limit: 33554432}}`. Caps are imported from
  `nexus.providers.acquisition`, not hardcoded. Without a consent record the
  handler never touches the catalog; with one, it loads the strict catalog
  (fixed 503 via `protect` when missing) and reports the sorted
  catalog-derived host allowlist. No network, no transport construction.
- `POST /api/provider-transport/consent` (session + CSRF): strict body
  validation (`operator_confirmed` must be exactly `true`;
  `allowed_provider_ids` a non-empty list of ≤64 unique non-empty strings; no
  extra fields). Unknown ids → fixed `unknown_provider`; catalog ids whose
  `ovpn.source` is empty or fails the usable-source gate (e.g. retired
  mullvad) → fixed `provider_source_unavailable`; malformed input → fixed
  `invalid_consent_fields`; missing catalog → fixed 503. On success the
  handler constructs `HttpProviderTransport` (real aiohttp session factory;
  the factory is only ever called lazily inside `_fetch`, never here) and
  stores consent + transport in memory, returning the sanitized
  `{ok, allowed_provider_ids, allowed_hosts, caps}`. No URL, credential or
  caller text appears in any response.
- Both routes registered next to `/api/provider-catalog`; neither added to the
  public (no-auth) route set.

### Placeholder artifact URLs (disclosed)

The bundled catalog exposes source directory/page URLs, not artifact file
endpoints. `HttpProviderTransport.__init__` requires `sample_url`/`release_url`
validated against the catalog-derived host allowlist, so the first allowed
provider's catalog `ovpn.source` stands in for both. This passes the exact-host
gate by construction and is inert until a fetch is authorised. Per-provider
URL mapping is a follow-on slice (below).

### `src/nexus/management/static/index.html` (+ mirror)

Consent sub-panel inside `<section id="provider-catalog">` ("VPN services"):
heading, informational note (records intent only; downloads nothing; enables
no retrieval in this build; memory-only, not saved to disk), live status line
(`role="status"`), checkbox group (`role="group"`), help note about retired
providers, and a plain `type="button"` "Record consent" button starting
`disabled`. No links, no fetch buttons, no `.ovpn` references, no form.

### `src/nexus/management/static/app.js` (+ mirror)

- Dedicated fetch epoch (`providerTransportFetchEpoch`), pending flag and
  catalog-row cache for the consent sub-panel; the success and catch paths of
  `loadProviderTransportConsent` share the epoch/view/session ownership fence
  already used by `loadProviderCatalog` (which now returns its services so the
  consent rows can reuse catalog identities).
- One checkbox per catalog service (all 7, including retired mullvad, whose
  server-side refusal is explained by the help note); status line reflects the
  recorded consent (names) or the empty state; fixed-reason map renders server
  refusals without echoing anything; single POST guarded by the pending flag;
  401 handled by the existing session fence (sign-out) with no extra report.
- Sign-out reset block clears the consent panel state and button.
- Frozen blocks untouched and re-verified byte-identical (hashes below).

### `tests/test_provider_transport_wiring.py` (new, 38 tests)

Fully mocked, offline: the no-socket `Requests` harness (real bytes through
aiohttp `read`/`json` and the real middleware; synthetic password only) plus a
`Management` capture patch. Coverage: route registration and method
enforcement (405); GET auth (401 anonymous/forged); POST auth + CSRF
(401/403); 16 fixed-reason consent rejections recording nothing and never
reaching `_fetch`; success constructs + stores + returns sanitized state with
`_fetch` patched-and-assert-uncalled and no URL/credential echo; consent is
process-local and replaced by a newer record; missing-catalog fixed 503 on
both routes; informational-only markup contract; fenced single-POST JS
contract; sign-out reset; src↔mirror byte equality; frozen-block custody pins;
purity (no live address, no key material, no credential-like literals in new/
changed files and in the added app.js regions); handler-region credential
scan. The test file itself assembles its forbidden literals so it cannot trip
its own scan.

### `tests/test_management_v10_providers.py` (one pin updated)

`test_providers_pane_topology_is_unchanged`: button count pin 7 → 8 with an
honest annotation (slice 3 adds exactly one non-submit button,
`#provider-transport-record`, in the informational consent sub-panel). The
form/submit/list counts and the exact-count oracle are unchanged — the pin is
updated, not weakened.

## Test evidence (all runs via `scripts/safe_pytest.py`, offline guard active)

Invocation: `$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= <files>`

| Run | Population | Result | Offline guard |
|---|---|---|---|
| New slice tests | `tests/test_provider_transport_wiring.py` | **38 passed** | 0 blocked events |
| Regression set (8 files) | option_b_providers, v10_providers, provider_library_read, management_lan_http, password_first_setup, management_status_route, management_visual_contract, inventory_review_ui_contract | **153 passed** | 0 blocked events |
| Adjacent custody/HTTP set | management_composition, provider_catalog, provider_http_transport, management_service_control_http, v10_service_workspace, sl5b_effects_classification, management_focus_clearance | **193 passed** | 0 blocked events |

Regression-set table entries are shorthand; full paths: tests/test_management_option_b_providers.py, tests/test_management_v10_providers.py, tests/test_provider_library_read.py, tests/test_management_lan_http.py, tests/test_password_first_setup.py, tests/test_management_status_route.py, tests/test_management_visual_contract.py, tests/test_inventory_review_ui_contract.py (adjacent set likewise prefixed tests/test_...).

The regression run initially failed only on the button-count pin above
(152 passed + 1 pin failure); after the annotated pin update: 153 passed.

## Mirror custody (SHA-256, src ↔ root mirror, byte-identical)

| File | SHA-256 (both sides) |
|---|---|
| `management/server.py` | `39A24C57B48FDDB532EF26142624F2CEE7267880545A761DFA70A64F84EE6842` |
| `management/static/app.js` | `7AD6E6CC971D46435AB2B2039B7FEEAAC7F6F20DC56D7C371AB579A3E78DBDA6` |
| `management/static/index.html` | `99158794CF7A867D18A71D0E2D8AFB4925AD05C5A51F06F479F28B60E5AE4BD4` |

Pre-slice baseline (for the record): server.py `77652AF0…002D`, app.js
`2800B0CB…23AE`, index.html `7C815CF9…23FD7`.

Frozen app.js blocks (brace-matched bodies, pinned from the `function`
keyword): `servicePresentations` 4436 bytes
`53ec8eb44ebb43f3bd9fae2296549d758461a363d14cfa3770f194e469343c75`;
`controlBlocker` 1159 bytes
`08b6ebbc99439e832a45af39e4356dc280ece1848af7d83a7c184b182ec7bf89`;
`requestControl` 2428 bytes
`55a61586ed932d00e87580adc4819dcdb5f3245d0bef4566e330b83d1b0dde6a`.
All three re-verified unchanged after the slice edits.

## License stance

No redistribution occurs in this slice: the bundled catalog stays
metadata-only, no provider files are downloaded or bundled, and the consent
record explicitly does not clear any provider's terms. Real retrieval, when
separately authorised, remains subject to each provider's own distribution
terms and robots/ToS considerations, and to the transport's existing bounded
caps (`PROFILE_LIMIT` 131072, `ARCHIVE_LIMIT` 33554432).

## Honest disclosure

- **All tests are mocked/offline.** No real HTTP path was exercised: the
  aiohttp session factory is never called, `_fetch` is never run, and the
  offline audit guard reported zero blocked events in every run above. The
  wired endpoints are proven at the request/middleware/state level only.
- The consent record is **informational**: it records operator intent in
  memory for the current process only. It enables no retrieval in this build,
  survives no restart, and is not persisted to disk.
- The transport's `sample_url`/`release_url` are **placeholders** (first
  allowed provider's catalog source URL), disclosed above; per-provider URL
  mapping is not yet implemented.
- Visual/accessibility qualification of the new sub-panel (rendered replay,
  keyboard, zoom, contrast, responsive) is **not** part of this slice; the
  static contracts and existing visual-contract population pass.
- No push, no live-server contact, no stash or log files touched. (At slice authoring the tree was uncommitted; the slice landed in the two exact-path commits recorded in the header.)
- **Pre-existing, not this slice:** src/nexus/management/service_control.py and nexus/management/service_control.py diverge at HEAD (src last touched ceca603f, mirror cff45d81; 21 insertions/116 deletions; both sides clean at HEAD). Mirror-equality violation predates this slice; recorded for a separate bounded slice, not fixed here.

## Follow-ons

1. Per-provider artifact URL mapping slice (replace placeholder URLs with
   catalog-provided artifact endpoints per provider, with strict validation).
2. Real-fetch authority: separate authorization required before any
   `sample_chunks`/`release_chunks` execution; consent as recorded here is
   necessary-but-not-sufficient intent, not fetch authority.
3. Rendered visual/accessibility qualification of the consent sub-panel.
4. Optional: persistence of consent across restarts would need a separate
   custody decision (currently deliberately memory-only).