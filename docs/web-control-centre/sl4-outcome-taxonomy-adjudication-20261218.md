# SL-4 adjudication — outcome taxonomy surface: REFUTED as an open slice (2026-12-18)

Bounded adjudication of SL-4 (obligations map :236–239, "closes part of O-DEP-8").
Docs-only increment; no code, test, or server change. Read-only discovery was
performed by a scoped explorer packet; the load-bearing wiring claims below were
independently re-verified by coordinator direct reads at HEAD f54e05f3.

## Gate verdict: SERVED-BLOCKED

In every shipped SERVED (non-durable) configuration, none of the five sample-outcome
values and none of the distinct library fixed-reason outcomes can appear in an API
response. Implementing "present the distinct outcomes in the UI" now would be dead
code — the same refuted pattern as the earlier saved_credentials UI exposure.

### Evidence (file:line at HEAD f54e05f3)

- The outcome taxonomy exists backend-side: `src/nexus/management/provider_setup.py:87`
  (`OUTCOMES = {"success", "credentials_rejected", "network_error", "tunnel_error",
  "unsupported_profile"}`); outcomes surface as the draft `phase` (`provider_setup.py:309`).
- The only production `ProviderSetup` construction is `src/nexus/management/server.py:840–842`
  with constructor defaults: `verifier=None`, `scope="unavailable"`, `durable=False`.
  The `provider_setup_factory` parameter (`server.py:804`) is only ever passed by tests
  (e.g. `tests/test_provider_setup_http_integration.py:71`); no production entry point
  (`bootstrap.py:363–365`, `container_transport.py:112–114`) injects one.
- A real verifier is structurally impossible in SERVED: the constructor rejects any
  verifier unless `scope == "synthetic"` (`provider_setup.py:91–95`), consistent with
  the H-2 hold.
- Without a verifier, `stage()` raises `sample_verifier_unavailable` 503
  (`provider_setup.py:232–233`); `stage_saved()` likewise and additionally requires
  synthetic scope and durable mode (`provider_setup.py:393–397`); `verify()` always
  rejects (`provider_setup.py:283–285`); the snapshot phase is always `"unavailable"`
  in SERVED (`provider_setup.py:189`), and `can_stage`/`can_test`/`can_complete` are
  permanently false (`provider_setup.py:195–201`).
- Library fixed reasons are collapsed by the HTTP contract: `server.py:958–960` maps
  every `ProviderLibraryError` to one generic 503 body
  (`{"error": "Provider library unavailable.", "reason": "provider_library_unavailable"}`).
  Distinct reasons never reach a response body — pinned by
  `tests/test_provider_library_read.py:116–152`. The one route that could raise a
  distinct reason (`GET /api/provider-library`, `server.py:1888`) is never called by
  `app.js`.
- The distinct UI rendering SL-4 describes ALREADY EXISTS and is frozen:
  `PROVIDER_PHASE_LABELS` (`app.js:1223–1242`) carries all 18 phase entries including
  the five outcome phases with distinct, non-implicating copy
  (`app.js:1227–1231`) and the SERVED-reachable `"unavailable": "No qualified sample
  verifier is available."` (`app.js:1241`), rendered via `providerPhaseText`
  (`app.js:1243–1249`) into `#provider-phase` (`index.html:103`). Frozen pins:
  `tests/test_provider_setup.py:438` (label count == 18),
  `tests/test_management_option_b_providers.py:278–290` (all 18 keys + simulation-ceiling
  copy), `docs/web-control-centre/option-b-providers-harness-20261214.js:760, 789`.

## Decisions

1. **SL-4 reclassified**: from open slice to "already satisfied within served scope,
   verified by existing pins". O-DEP-8's remaining gap (live network/tunnel/
   unsupported-profile distinction) is attributed to the H-2 hold (requires separate
   live-verifier authority); SL-4's own boundary says "No live verifier", so it cannot
   close that gap. O-DEP-8 status remains PARTIAL; no obligation reclassification.
2. **Un-collapsing distinct library fixed reasons is NOT dispatched**: it requires a
   `server.py:958–960` error-contract change, outside SL-4's declared write boundary,
   and alters the pinned fixed-reason-only error contract (a security-relevant property).
   Recorded as a candidate slice requiring its own authorization and receipt.
3. **Synthetic-scope copy stays**: `app.js:1267–1268, 1298–1299` render only under
   `scope == "synthetic"`, which no shipped SERVED configuration produces. This is
   intentionally harness-only (the verifier is structurally synthetic-only, consistent
   with H-2). Removal would break the 18-label/scope pins and mirror equality; not a
   candidate for removal.

## Not claimed

- No O-DEP-8 closure. No live verification of any kind. No server change. No new UI.
- This adjudication does not qualify, accept, or certify anything beyond the record
  above; full O-DEP-8 closure requires the H-2 hold to lift and/or an authorized
  server-contract slice.
