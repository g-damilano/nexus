# Provider HTTP transport receipt — 2026-12-20

Bounded slice on `feature/web-control-centre-v01` (base HEAD `a23366a3`).
Source: `src/nexus/providers/http_transport.py`. Mirror:
`nexus/providers/http_transport.py`. Tests:
`tests/test_provider_http_transport.py`. No commit was made by this slice;
the orchestrator commits source/tests/receipt together.

## Scope

- Created `src/nexus/providers/http_transport.py` plus its byte-identical
  historical mirror `nexus/providers/http_transport.py`.
- Created `tests/test_provider_http_transport.py` (20 tests, fully mocked).
- No changes to `server.py`, UI, routes, `catalog.json`, `acquisition.py`,
  `catalog.py`, any other test, or any git state. No live server contact, no
  real network calls (offline guard blocked zero events during the run).

## What the module does

- `HttpProviderTransport` conforms to the `AcquisitionTransport` Protocol
  (`acquisition.py:99-103`): `sample_chunks`/`release_chunks` are keyword-only
  callables returning aclose-able async generators of `bytes` chunks of
  length 1..65536, compatible with the `_stream` consumer
  (`acquisition.py:254-288`).
- Consent gate: construction requires an explicit frozen
  `OperatorConsentV1(operator_confirmed=True, allowed_provider_ids=<non-empty
  tuple>)`; missing/unconfirmed/empty/malformed consent refuses with fixed
  `AcquisitionError("authority_changed")`. No environment-variable path, no
  implicit enablement, no default wiring.
- Domain allowlist derived at construction from the bundled catalog via the
  strict reader `nexus.providers.catalog.catalog(root)`: https-only sources,
  host present, no userinfo, no non-default port, no IP literals; only the
  lowercased hostname is allowed. Artifact URLs (`sample_url`/`release_url`)
  are caller-supplied, validated at construction and re-validated at fetch
  time by EXACT host match (no subdomain-suffix matching, no wildcards).
- Redirects are never followed (`allow_redirects=False`, max_redirects=0
  semantics); any 3xx response is treated as `transport_failed` — the
  simplest safe choice, avoiding per-hop re-check complexity.
- Size caps enforced during streaming: sample total <= `PROFILE_LIMIT`
  (128 KiB), release/archive total <= `ARCHIVE_LIMIT` (32 MiB); exceeding a
  cap aborts with `AcquisitionError("archive_limit")` after at most cap+CHUNK
  bytes are read. Non-bytes or oversized chunks refuse with
  `transport_failed`.
- Cancellation: the shared `cancelled` event is checked before the request and
  between chunks; cancellation raises `AcquisitionError("cancelled")`,
  matching the local-transport lifecycle. Per-call state is local to the
  generator, so concurrent reuse with mismatched attempt identities cannot
  corrupt state; `attempt_id` is validated per call and kept in per-call
  custody only.
- Errors use only existing REASONS (`transport_failed`, `archive_limit`,
  `authority_changed`, `cancelled`) with fixed nonsecret text; URLs,
  credentials and response bodies never appear in error text.
- HTTP client: `aiohttp` via an injectable `session_factory` (default real
  `aiohttp.ClientSession`, imported lazily). Tests inject a fake session; no
  real sockets in tests, ever.

## What the module does NOT do

- No default wiring, no automatic fetch, no enablement path, no UI or route
  changes, no server integration. Actual fetches from provider servers
  require separate authority and are NOT part of this slice.
- No PIA .ovpn bytes are referenced or shipped. The catalog distribution
  fields stay as shipped.

## License stance

No redistribution is cleared for any listed provider
(`not_cleared_for_redistribution` / `account_scoped_not_redistributable`
remain as-is). This module is a runtime-fetch seam only: bytes flow only
under explicit operator consent to provider servers already named in the
bundled catalog, for the caller's own use. Nothing here asserts distribution
rights, relicensing, or offline capability; real-fetch authority is separate.

## Test population and results

Command (from `H:\nexus-wcc-v01`):

```
$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= tests\test_provider_http_transport.py tests\test_provider_catalog.py tests\test_provider_local_transport.py tests\test_provider_inactive_acquisition.py
```

Result: **157 passed, 0 failed, 1 warning** (pre-existing zipfile duplicate
name warning from `test_provider_inactive_acquisition.py`, unrelated).
Offline guard blocked events: `[]` (no socket/process activity attempted).
New-test population: 20 tests in `tests/test_provider_http_transport.py`
(consent gate, allowlist exact-match/subdomain-lookalike/userinfo/port/
IP-literal/https-only, catalog source violation, redirects/3xx, fetch-time
host re-check, PROFILE_LIMIT/ARCHIVE_LIMIT caps, chunk contract, error-text
purity, cancellation before/mid-stream, protocol conformance, concurrent
per-call state, fake-only I/O, mirror equality).

## Mirror SHA-256 equality

Both copies of `http_transport.py` are byte-identical:

- `src/nexus/providers/http_transport.py`:
  `AA1E478EEE69D004E20BD90A67023FB1A9F3D8C7087CF0D0B0E3306BA1BF19FF`
- `nexus/providers/http_transport.py`:
  `AA1E478EEE69D004E20BD90A67023FB1A9F3D8C7087CF0D0B0E3306BA1BF19FF`

Also enforced by `test_http_transport_mirror_is_byte_identical`. No other
mirror files were touched.

## Follow-ons (not in this slice)

1. Server wiring slice: construct the transport only from an explicit,
   consented management action; bind envelope identity, attempt custody and
   guard/remaining lifecycle end-to-end.
2. Custom injection slice: artifact-URL derivation from catalog sources and
   per-provider consent mapping, with its own qualification.
3. Real-fetch authority: separate authorization for any live provider-server
   fetch, including network policy, rate limiting and operational receipts.
