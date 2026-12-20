# Provider catalog slice 1 receipt: bundled metadata-only service ledger (2026-12-20)

## What shipped

Bounded slice 1 of the VPN provider catalog: a bundled, metadata-only service
ledger with a strict reader, an authenticated read route and an informational
UI section in the providers workspace. No `.ovpn` bytes, no network fetching,
no license bypass, no credentials, no live-server interaction.

- `src/nexus/providers/catalog.json` — the ledger itself: 7 services
  (pia, protonvpn, nordvpn, ivpn, windscribe, airvpn, mullvad), schema 1,
  `catalog_version` `2026.12.20.1`. UTF-8 no BOM, LF line endings, 4,036 bytes,
  SHA-256 `661e79c8dc6a313ec10a215e99b07fa725a84eef3ccbb757461c243ae2b37fb67`.
- `src/nexus/providers/catalog.py` — read-only reader mirroring
  `library.py` discipline (6253 bytes, SHA-256
  `722bed41aa957340aa667260b9145f41968a38b01e0821931bde589cd46e45b6`):
  hardened bounded read (regular file, no symlink/junction, 64 KiB cap,
  samestat re-checks), strict JSON parse (duplicate keys rejected, BOM
  rejected, non-UTF-8 rejected, NaN/Infinity constants rejected), unique
  grammar-valid service ids (`[a-z][a-z0-9-]{0,39}`, max 64), version grammar
  `[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[1-9][0-9]*`, enum-validated
  availability/source_kind/distribution/credential_type, https-only website and
  source (empty source accepted only when availability is `retired`). Public
  surface: `catalog(root) -> {"services", "catalog_version"}`; every rejection
  is a fixed nonsecret `CatalogError(ValueError)`. No logging, no secrets, no
  network.
- `src/nexus/management/server.py` — `PROVIDER_CATALOG_ROOT` module constant
  (bundled `src/nexus/providers`), `provider_catalog` handler next to
  `provider_library`, `GET /api/provider-catalog` registered beside the other
  provider routes. The route is authenticated by default (not in the public
  route set). `CatalogError` is caught in the protect middleware ahead of the
  generic `ValueError` clause (it subclasses it) and maps to the fixed
  `503 {"error": "Provider catalog unavailable.", "reason": "provider_catalog_unavailable"}`.
- `src/nexus/management/static/index.html` — informational "VPN services"
  section (`#provider-catalog`, `#provider-catalog-title`,
  `#provider-catalog-status`, `#provider-catalog-list`) inside
  `section#providers`. No buttons, no forms, no actions.
- `src/nexus/management/static/app.js` — `loadProviderCatalog()` +
  `renderProviderCatalog()` + label maps; one authenticated GET when the
  providers view opens (`openProviders()`), epoch/session fences on a
  dedicated `providerCatalogFetchEpoch` (never cancels or is cancelled by the
  provider-setup projection read), sign-out clearing in `signedOut()`. Rows
  render name, credential type, OpenVPN availability label, official source as
  a link only for a non-empty https URL, and notes. No action buttons; frozen
  blocks (`servicePresentations`, `controlBlocker`, `requestControl`) and all
  existing provider library/setup behavior untouched; no `innerHTML`.
- `nexus/providers/catalog.json`, `nexus/providers/catalog.py` — byte-identical
  root-mirror copies (SHA-256 verified equal to the packaged pair).
- Mirror parity beyond the slice's own files: `nexus/management/server.py`,
  `nexus/management/static/app.js` and `nexus/management/static/index.html`
  were byte-identical to their `src/` counterparts before this slice and the
  repository's mirror-parity tests (option-b, v10 providers, status route,
  visual contract, inventory review UI) require equality, so the edited files
  were mirrored byte-identically as well. This extends the packet's staging
  list with those three mirror paths; AGENTS.md mandates mirror equality until
  retirement is separately qualified.
- `tests/test_provider_catalog.py` — 36 tests (below).

## Schema summary

Top level: exactly `{"schema": 1, "catalog_version": "...", "services": [...]}`.
Each service: exactly `{"id", "name", "website", "credential_type", "ovpn",
"notes"}`. Each `ovpn`: exactly `{"availability", "source_kind", "source",
"distribution"}`. Enums: availability ∈ {official_download,
official_generator, account_portal, account_generator, retired}; source_kind ∈
{official_zip, official_generator, account_generator, none}; distribution ∈
{not_cleared_for_redistribution, account_scoped_not_redistributable,
not_applicable}; credential_type ∈ {username_password, service_credentials,
account_id, account_number}. Limits: file ≤ 64 KiB, ≤ 64 services, id ≤ 40
chars grammar-valid, name ≤ 120, notes ≤ 1024, URLs ≤ 512 https-only.

## Test population and exact results

Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`,
invocation `$env:PYTHONPATH="H:\nexus-wcc-v01"; python -B -P scripts\safe_pytest.py -q -o addopts= <paths>`
(packaged `src/nexus` imports, offline guard active, guard blocked events: []).

1. `tests\test_provider_catalog.py` — **36 passed, 0 failed**. Coverage:
   reader accepts the shipped ledger (7 ids in order, exact key sets); rejects
   schema ≠ 1, duplicate ids, bad id grammar (7 parametrized), missing required
   fields (6 parametrized), bad version grammar (6 parametrized), oversize
   (> 64 KiB), non-UTF-8, BOM, duplicate JSON keys, empty source on
   non-retired availability, non-https URL, missing file; route 401 anonymous
   and forged session, 200 authenticated with the exact shipped services and
   version, fixed 503 mapping when the catalog root is patched away,
   no-store/nosniff headers, byte-stable repeat reads, no side effects (config
   bytes and catalog bytes unchanged, control never called); purity checks on
   the shipped bytes (no key material, no certificate/client blocks, no
   `password=`/`secret` markers, closed key sets); mirror byte-equality.
2. Regression set — `tests\test_management_option_b_providers.py`,
   `tests\test_management_v10_providers.py`, `tests\test_provider_library_read.py`,
   `tests\test_management_lan_http.py`, `tests\test_password_first_setup.py`,
   `tests\test_management_status_route.py`, `tests\test_management_visual_contract.py`,
   `tests\test_inventory_review_ui_contract.py` — **153 passed, 0 failed**,
   identical to the pre-slice baseline recorded for this session. The two
   packet-specified baseline files alone (`test_management_lan_http.py` +
   `test_password_first_setup.py`) re-run at **44 passed, 0 failed**.
3. Extended mirror-parity set — `tests\test_management_v10_endpoint_editor.py`,
   `tests\test_management_v10_control_collection.py`,
   `tests\test_runtime_log_ui_contract.py`, plus the new catalog and library
   read files — **98 passed, 0 failed**.
4. Pre-existing, unchanged: `tests\test_management_batch_composition.py`
   reports **7 failed, 35 passed** both immediately before this slice (HEAD
   `729eb3d4`, clean of slice edits) and after — identical failure ids
   (frozen parent-projection checks for app.js/index.html/style.css in both
   projections, and the 94-member mirror closure tripped by untracked
   `__pycache__` drift). This slice is neutral to that file; the failures are
   recorded here, not silently absorbed.

Static-asset checks during the slice: `app.js`/`index.html` pure CRLF after
edit; providers pane keeps exactly 7 buttons / 1 form / 1 submit button
(v10 topology pin); pinned fence-guard counts unchanged (2); provider-setup
POST sites unchanged (3); `node --check` passes on the edited `app.js`.

## License stance

Metadata only. The ledger records official-source pointers (https URLs to each
provider's own OpenVPN config download/generator pages) and honest distribution
status per provider. It carries no configuration files, no credentials and no
redistribution claims. Any future acquisition or redistribution remains gated
on each provider's individual terms (`not_cleared_for_redistribution`,
`account_scoped_not_redistributable`, `not_applicable` are ledger facts, not
permissions). No license was bypassed; nothing was fetched over the network.

## Follow-ons (not in this slice)

- HTTP acquisition transport: a qualified, operator-consent-gated downloader for
  provider-published configs, with per-provider term checks and hash custody.
- Catalog-aware custom injection: letting the providers workspace offer
  catalog-recognized services in the custom-config path without weakening the
  frozen engine behavior.
- Remote catalog fetch: versioned catalog updates over the network with the
  same strict reader applied to fetched bytes; never automatic, never silent.

## Authority boundaries

No push, no merge, no deployment, no live-server (192.168.1.16) interaction, no
Docker/firewall/credential changes. `stash@{0}`, `nexus_debug.log`,
`nexus_info.log` and all other-lane untracked files untouched. Exact-path
staging only; two commits on `feature/web-control-centre-v01`.