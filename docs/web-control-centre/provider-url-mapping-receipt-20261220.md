# Provider per-provider artifact URL mapping — slice 4 receipt (2026-12-20)

Branch: `feature/web-control-centre-v01` (HEAD `39506c7dcb5aa4b9d34108bf798031a9e0269643` at slice start).
This slice: committed on the feature branch in two exact-path commits (source+tests+mirror; receipt+status entry). Not pushed.

## Scope

Bounded follow-on to slice 3 (which landed this seam with a disclosed single
placeholder artifact URL): replace the placeholder with honest per-provider
transport mapping in the provider consent seam. One `HttpProviderTransport`
per allowed provider, each bound to its OWN catalog `ovpn.source` URL. No
fetch authority is created or exercised; no UI change; no catalog.json
change; the slice-2 transport interface (`http_transport.py`) is unchanged.

## What landed

### `src/nexus/management/server.py` (+ mirror `nexus/management/server.py`)

- `Management` init: the singular `provider_transport` attribute (slice 3)
  is replaced by `provider_transports`, an empty dict; `provider_transport_consent`
  is unchanged (still `None` at start). Both remain in-memory, per-process,
  never persisted; a process restart returns them to their empty initial state.
- `POST /api/provider-transport/consent` handler: after the existing strict
  validation loop (unknown ids → `unknown_provider`; empty/unusable source →
  `provider_source_unavailable`; malformed body → `invalid_consent_fields`;
  missing catalog → fixed 503), the handler now builds
  `manager.provider_transports = {pid: HttpProviderTransport(consent=...,
  catalog_root=PROVIDER_CATALOG_ROOT, sample_url=src, release_url=src) for pid
  in ids}` — one transport per allowed provider, each pointing at its own
  catalog source URL (already validated non-usable-free by the loop above).
  The full dict is constructed before assignment, and `provider_transport_consent`
  is assigned only after the transports, so a construction failure could not
  leave a half-updated record (construction is guaranteed to succeed for ids
  that pass the validation loop: the server-side usable-source gate mirrors
  the transport's exact-host/URL contract, and the allowlist derives from the
  same catalog). The slice-3 placeholder comment block is replaced by an
  honest disclosure comment: the catalog source URLs are official
  page/directory pointers from the bundled catalog, NOT verified direct
  artifact endpoints; per-provider mapping removes the single-placeholder
  stand-in; fetch remains disabled (`fetch_enabled` stays `False`); the
  session factory is never called; nothing is persisted.
- `GET /api/provider-transport`: unchanged — verified it never read the
  singular attribute (it reads only `provider_transport_consent`), so the
  rename required no status-handler change.
- POST/GET response shapes: UNCHANGED. No response contains a URL or the
  word "source" (the existing pin at the success test is intact and passing).
- The handler-region purity scan (no password/credential/cookie/
  authorization/secret words in the region from `provider_transport` through
  `inventory`) is intact; the new comment and docstring wording avoids all
  forbidden words ("nonsecret" remains the only allowed exception).

### `tests/test_provider_transport_wiring.py` (39 tests now, was 38)

- Four singular pins updated to the dict shape — updated, not weakened:
  - initial/rejection/no-catalog pins (3 sites): `manager.provider_transport
    is None` → `manager.provider_transports == {}` (empty-dict oracle).
  - success pin: single-transport type check → exact key set equals the six
    allowed ids AND every value is `HttpProviderTransport` (stronger than the
    old single-object pin).
- New test `test_consent_maps_each_provider_to_its_own_catalog_source_url`:
  after consent for six providers, each transport's `_sample_url` and
  `_release_url` (accessed directly) equal its OWN provider's catalog
  `ovpn.source` read from `catalog.json`; the six URLs are pairwise distinct
  (no shared placeholder); `_fetch` is patched-and-assert-uncalled (no fetch
  authority created or exercised).
- Process-local test extended: a second consent replaces the WHOLE dict (old
  provider key gone, only the new allowed provider remains), and a fresh app
  starts with an empty dict plus `None` consent.
- All slice-3 purity/pinning/frozen-block/mirror-equality tests remain intact
  and passing (including the three frozen app.js block hashes and the
  src↔mirror byte-equality pins for server.py, app.js, index.html).

### Untouched (verified)

`static/app.js`, `static/index.html`, `catalog.json`, `catalog.py`,
`http_transport.py` and every other file are unchanged (commit A touches
exactly three paths). The slice-2 transport interface is byte-identical.

## Test evidence (all runs via `scripts/safe_pytest.py`, offline guard active)

Invocation: `$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= <files>`

| Run | Population | Result | Offline guard |
|---|---|---|---|
| Slice wiring tests | `tests/test_provider_transport_wiring.py` | **39 passed** (38 slice-3 + 1 new mapping test; 4 pins updated to dict shape) | 0 blocked events |
| Provider seam pair | `tests/test_provider_http_transport.py` + `tests/test_provider_catalog.py` | **56 passed** (20 + 36) | 0 blocked events |
| Batch composition | `tests/test_management_batch_composition.py` | **7 failed / 35 passed** — exactly the known pre-existing reds (`test_exact_both_parent_projections` ×6, `test_all_94_composed_package_members_and_mirrors_are_closed`), no NEW failure | 0 blocked events |
| Adjacent custody/HTTP set | management_composition, provider_catalog, provider_http_transport, management_service_control_http, v10_service_workspace, sl5b_effects_classification, management_focus_clearance | **193 passed** | 0 blocked events |

Adjacent-set shorthand expands to tests/test_management_composition.py,
tests/test_provider_catalog.py, tests/test_provider_http_transport.py,
tests/test_management_service_control_http.py,
tests/test_management_v10_service_workspace.py,
tests/test_sl5b_effects_classification.py,
tests/test_management_focus_clearance.py. The 7 batch-composition reds are
the same ids recorded as pre-existing since the 2026-12-19 attestation
receipt; they pin static-asset bytes and the composed-package inventory,
none of which this slice touches.

## Mirror custody (SHA-256, src ↔ root mirror, byte-identical)

| File | SHA-256 (both sides) |
|---|---|
| `management/server.py` | `80DA6D789AB5CF0472D7D4DA20BC0641F9A425CF596F1EB72FEEEE8ED91E8E17` |

Pre-slice baseline (for the record): server.py `39A24C57B48FDDB532EF26142624F2CEE7267880545A761DFA70A64F84EE6842`
(post-slice-3, as recorded in the slice-3 receipt).

Frozen app.js blocks: `static/app.js` is untouched by this slice; the three
brace-matched block pins (`servicePresentations`
`53ec8eb44ebb43f3bd9fae2296549d758461a363d14cfa3770f194e469343c75`,
`controlBlocker`
`08b6ebbc99439e832a45af39e4356dc280ece1848af7d83a7c184b182ec7bf89`,
`requestControl`
`55a61586ed932d00e87580adc4819dcdb5f3245d0bef4566e330b83d1b0dde6a`) were
re-verified unchanged in the wiring-test run above.

## License stance

Unchanged from slice 3: no redistribution occurs in this slice — the bundled
catalog stays metadata-only, no provider files are downloaded or bundled, and
the consent record explicitly does not clear any provider's terms. Real
retrieval, when separately authorised, remains subject to each provider's own
distribution terms and robots/ToS considerations, and to the transport's
existing bounded caps (`PROFILE_LIMIT` 131072, `ARCHIVE_LIMIT` 33554432).

## Honest disclosure

- **All tests are mocked/offline.** No real HTTP path was exercised: the
  aiohttp session factory is never called, `_fetch` is never run, and the
  offline audit guard reported zero blocked events in every run above. The
  per-provider mapping is proven at the request/middleware/state level only.
- **The per-provider URLs are page pointers, not verified artifact
  endpoints.** Each transport's `sample_url`/`release_url` is its provider's
  catalog `ovpn.source` — an official page/directory URL from the bundled
  catalog. This slice removes slice 3's single-placeholder stand-in and binds
  each transport to its own provider's source, but it does NOT verify that
  these URLs serve artifacts, and it creates no fetch authority:
  `fetch_enabled` stays `False` and the mapping is inert until a fetch is
  separately authorised.
- The consent record and the transport dict remain **memory-only**: they
  survive no restart, are not persisted to disk, and a fresh process starts
  with `None` consent and an empty dict (now test-pinned).
- Response shapes are unchanged: no URL and no "source" word appears in any
  POST/GET response (pin intact).
- **Pre-existing, not this slice:** the 7 `test_management_batch_composition.py`
  reds above (recorded since 2026-12-19) and the `service_control.py`
  src↔mirror divergence recorded in the slice-3 receipt both remain; neither
  was fixed, absorbed or weakened here.
- No push, no live-server contact; `stash@{0}`, `nexus_debug.log`,
  `nexus_info.log` and other-lane untracked files untouched.

## Follow-ons

1. Real-fetch authority: separate authorization required before any
   `sample_chunks`/`release_chunks` execution; consent as recorded here is
   necessary-but-not-sufficient intent, not fetch authority.
2. Direct-artifact-URL verification: a future slice to verify whether the
   catalog source URLs actually serve artifacts (and/or locate true artifact
   endpoints per provider) with strict validation.
3. Rendered visual/accessibility qualification of the consent sub-panel
   (carried from slice 3).
4. Optional: persistence of consent across restarts would need a separate
   custody decision (currently deliberately memory-only).
