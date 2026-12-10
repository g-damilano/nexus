# Provider-Settings obligations map — L26 (EXPLORE), single agent

Date: 2026-12-09. Lane: L26 (EXPLORE), single agent. This receipt maps every
obligation the web control centre (WCC) carries for provider/vendor settings
against what exists in code today. It is read-only reconnaissance: nothing here
is implemented, committed, pushed, merged, deployed, or run against live VPN.

Scope boundary respected:
- Only this file was written. All source, tests, registers and sealed evidence
  were read-only.
- No credential literal is reproduced. The known `nexus_config.json` credential
  exposure is held for separate authorization; no secret value is copied here.
- No independent-agent review is claimed. This is a single-agent map.

Primary sources read (minimum set satisfied):
- `docs/web-control-centre/CURRENT-STATUS.md`
- `docs/web-control-centre/DEVELOPMENT-UNITS.md` (ND-01–ND-09)
- `docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json`
- `docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md`
- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md`
- `docs/web-control-centre/provider-libraries-v1.md`
- `docs/web-control-centre/provider-setup-state-v1.md`
- `src/nexus/management/{server.py,provider_setup.py,accounts.py}`
- `src/nexus/providers/library.py`
- `src/nexus/management/static/{index.html,app.js}`
- `tests/{test_provider_setup.py,test_provider_library.py,test_provider_library_read.py,test_managed_credential_profiles.py,test_credential_qualification_integration.py,test_management_credential_onboarding_http.py}`

Gap classes: `NONE` (obligation satisfied in scoped code+tests today),
`PARTIAL` (mechanism present, not complete/qualified), `MISSING` (no code path),
`HOLD` (authority-blocked; not closable by fixtures or local work).

---

## 1. Obligation inventory (with document + line citations)

### A. Deployment-specification provider obligations (DEPLOYMENT-SPECIFICATION.md §0.4, lines 50–67)
- **O-DEP-1** Settings manages multiple provider-specific accounts and libraries; multiple providers coexist with separate credentials and status. (lines 50–51, 61–62)
- **O-DEP-2** Start with PIA and the existing PIA-server profile source. (line 51)
- **O-DEP-3** Maintain curated, versioned provider connection collections as software data libraries; standard OpenVPN format; one shared importer rather than bespoke provider engines. (lines 52–54)
- **O-DEP-4** Selecting a provider and entering its service login once triggers: acquisition of the minimal sample profile → a real login test on one sample connection → only after success, full provider setup/library acquisition. (lines 55–57)
- **O-DEP-5** Keep credentials encrypted/private to the installation; never in the repository or release. (lines 57–58)
- **O-DEP-6** Track and keep configured provider libraries current; provider changes may require a new independent data-library version. (lines 59–60)
- **O-DEP-7** On failed updates, preserve the last good version, other providers, existing credentials and exact service endpoint selections; no silent widening, deletion or disruptive reconnect. (lines 60–62)
- **O-DEP-8** Distinguish credential rejection from network, tunnel, unsupported-profile and uncertain outcomes. (lines 62–64)
- **O-DEP-9** The sample test does not qualify all endpoints; preserve explicit operational permission, isolation and protected live-routing boundaries. (lines 64–65)
- **O-DEP-10** These requirements do not imply completed setup/update behavior or a published release. (lines 66–67)

### B. Guided configuration / first-run (DEPLOYMENT-SPECIFICATION.md §0.1–0.2)
- **O-GUIDE-1** Local route: routing inactive until configured and authorised; guide profile/account/service selection and connection activation in the same interface; verify actual data path. (lines 23, 15)
- **O-GUIDE-2** No routine manual Compose/JSON/Python editing or separate wizard after supported installation. (line 29)
- **O-GUIDE-3** Credentials and preferences survive restart, recreate and supported update/rollback. (line 31)
- **O-GUIDE-4** Simple/Expert views disclose potentially disruptive functionality progressively; boundary derived from actual effects. (lines 15, 71)
- **O-GUIDE-5** Local no-login strictly scoped to trusted single-owner loopback; protected first access for all other scopes and legacy deployments. (lines 19, 69)

### C. Provider library obligations (provider-libraries-v1.md)
- **O-LIB-1** Curated versioned library: library version `2026.12.06.1`, 2803 public profiles across 209 locations, all profiles compatibility-unqualified. (lines 100–127 region)
- **O-LIB-2** Read-only, source-custody catalogue (pinned source repo/commit/archive_sha256; symlink/junction rejection). (library.py contract)
- **O-LIB-3** Shipped packaged catalogue is explicitly empty (no held provider data shipped); public test proves no held provider files ship. (lines 155–158)
- **O-LIB-4** Provider-level persistent account binding, Settings-driven library download, update scheduling/recovery and actual connection replay remain active obligations. (lines 134–136)
- **O-LIB-5** Independent HOLD on PIA redistribution basis. (lines 138–146)
- **O-LIB-6** Application-wheel build/consumption HOLD. (lines 110–113)
- **O-LIB-7** Private dataset qualification remains a separate held obligation; 35 legacy CRLs fail ASN.1 parsing and are not removed or silently repaired. (lines 168–170)

### D. Provider setup-state obligations (provider-setup-state-v1.md)
- **O-STATE-1** Provider-specific Settings/API state machine with phases, opaque attempt_id consent/cleanup, cancel fences, draft/proof expiry (DRAFT_SECONDS=600, PROOF_SECONDS=300).
- **O-STATE-2** Synthetic-only admission: default verifier unavailable; only synthetic trusted-Python adapters admitted; completion is synthetic handoff (`setup_simulated`, `durable_provider_accounts: False`, `runtime_applied: False`).
- **O-STATE-3** Selected frontier = setup gating / Settings integration, independent of held PIA redistribution. (lines 148–151)
- **O-STATE-4** Downloader / persistent-account integration deferred until the setup-gating/Settings prerequisite is qualified. (lines 148–151)
- **O-STATE-5** Cancellation/late-response fencing; uncertain-cleanup/completion holds; actual protected HTTP integration; actual source-candidate completion/cancellation/focus checks qualify under explicit synthetic scope only. (lines 158–163)
- **O-STATE-6** Installed artifact, full accessibility/200% zoom/human acceptance, native methods, real verifier, durable provider binding, downloader/update lifecycle, PIA rights/35 CRLs/compatibility and application-wheel holds stay separate. (lines 160–163)
- **O-STATE-7** Gates: G00 native authority, G12 comparative cost, G13 installed end-to-end delivery, G15 product sufficiency, integrated G17 remain HOLD; G16 pending exact feature readback and main README-only discovery at receipt creation. (lines 165–171)

### E. UX / credential onboarding obligations (UX-ACCEPTANCE-REGISTER-v1.json, UX-IMPLEMENTATION-PLAN-v1.md)
- **O-UX-1** Stage-06 exits L01–L03 depend on accounts/credential onboarding; invariants INV01–INV10 (credential invariants INV02/INV08). (UX-IMPLEMENTATION-PLAN-v1.md)
- **O-UX-2** C02 (stage 02): no full unrelated account form by default; real library/account functionality reachable. (register line 448; PASS_SCOPED)
- **O-UX-3** R03: revision-save preserves credential envelopes; no raw write. (register line 712; PASS_SCOPED)
- **O-UX-4** Credential CAS / no-widening / clear-secret obligations (no save against absent/stale revision; safe authorized draft handling; no credential/preview replay). (register lines 784, 822, 827)
- **O-UX-5** L03 HOLD: batch-import critical acceptance requalification against current HEAD UI bytes; browser/installed requalification requires separate authorization. (register line 845)

### F. Protected requirements carried from AGENTS.md
- **O-PROT-1** Reusable guided configuration for first run and all later changes.
- **O-PROT-2** Qualify inventory from existing VPN files; selection by location and individual endpoint including arbitrary mixed subsets.
- **O-PROT-3** Strict endpoint membership across runtime and failover; preserve legacy engine behavior and configuration.
- **O-PROT-4** No normal CLI/JSON editing after supported installation.
- **O-PROT-5** Never reuse a fixed credential-encryption key.

---

## 2. Current-state mapping per obligation

Format: `src/nexus file:symbol` · UI · `test file::nodeid` · gap.

### O-DEP-1 — multiple providers, separate credentials/status
- Code: `src/nexus/management/accounts.py:AccountStore` (multi-endpoint, per-provider encrypted rows, `expected_revision` CAS); `src/nexus/management/provider_setup.py:ProviderSetup` (per-provider phase state); `src/nexus/management/server.py` routes `accounts` (681), `save_accounts` (684), `provider_setup` (528).
- UI: `static/index.html:221–245` provider-select/refresh, provider-setup-panel, credentials form; `static/app.js` provider projection (7–11, 178–393), `loadProviderSetup` (398) → `GET /api/provider-setup` (401), POST (442), cancel (445); `saveAccounts` PUT `/api/accounts` (2282).
- Tests: `tests/test_provider_setup.py` (16 nodeids, lines 51–332, incl. no-persistent-credentials, distinct sample failures, proof expiry, owner/provider isolation, forged-proof HTTP, logout-during-sample 401); `tests/test_credential_qualification_integration.py::test_onboarding_acquisition_cleanup_and_input_invalidation` (line 59).
- Gap: **PARTIAL** — multiple providers coexist at the account/setup layer, but durable provider-level binding is deferred (O-LIB-4) and the packaged catalogue is empty, so the multi-provider *library* selection is not fully populated.

### O-DEP-2 — start with PIA and existing PIA-server source
- Code: none shipped; `src/nexus/providers/library.py` catalogue read path exists but ships empty.
- Tests: `tests/test_provider_library.py::test_shipped_catalogue_is_explicitly_empty` (93); `tests/test_provider_library_read.py::test_shipped_catalogue_is_empty_and_field_set_is_exact` (70); `tests/test_provider_library.py::test_publication_hold_contains_no_copied_provider_data` (209).
- Gap: **HOLD** — PIA redistribution basis independently held (O-LIB-5); not closable locally.

### O-DEP-3 — curated versioned collections, OpenVPN, one shared importer
- Code: `src/nexus/providers/library.py:ProviderLibrary` (read-only versioned catalogue; pinned source repo/commit/archive_sha256; symlink/junction rejection; `compatibility == "qualification_required"`; `live_verification == "not_run"`). Shared importer is the generic OpenVPN import path (not a bespoke provider engine).
- UI: library/account task surface in `static/app.js` (`libraryTask`, `account-form`, lines 266–283, 2266–2305).
- Tests: `tests/test_provider_library.py` (22 nodeids, lines 65–307: generic collection exact bytes/version/provenance, detached metadata, malformed/untrusted rows, private/executable rejection, archive path escape, CRL-as-data, reserved Windows names, hash-bound schema, exporter revalidation, linked-parent refusal, oversized index); `tests/test_provider_library_read.py` (8 nodeids, lines 55–180: local-session required, empty shipped catalogue, populated-row contract, fixed 503 mappings, no side effects, nosniff).
- Gap: **PARTIAL** — catalogue mechanism and shared importer exist and are read-only/safe; curated dataset exists operator-local (version `2026.12.06.1`) but is not shipped and every profile is compatibility-unqualified.

### O-DEP-4 — login-once → sample profile → real login test → full setup only after success
- Code: `src/nexus/management/provider_setup.py:ProviderSetup` phases (draft → sample → proof → complete) with opaque attempt_id consent/cleanup and cancel fences; synthetic adapter admission.
- UI: credentials form + stage/test/complete/cancel buttons (`static/index.html:221–245`); `static/app.js:providerOperation` (432), cancel-on-close (2152–2153).
- Tests: `tests/test_provider_setup.py` (distinct sample failures, proof expiry, forged-proof HTTP); `tests/test_credential_qualification_integration.py::test_onboarding_acquisition_cleanup_and_input_invalidation` (line 59, pins managed credential_mode/requirement, synthetic credentials to open/spawn); `tests/test_management_credential_onboarding_http.py` (8 nodeids, lines 27–171: old hold opt-in, exact-string mode, security precedence).
- Gap: **PARTIAL** — the sequencing state machine exists and is tested, but the "real login test" is synthetic only (`setup_simulated`, no real verifier); full provider setup/library acquisition after success is deferred.

### O-DEP-5 — credentials encrypted/private to installation, never in repo/release
- Code: `src/nexus/management/accounts.py:AccountStore` (instance-key encrypted persistence via `accounts._key()`; `load_credentials` only for trusted Python, never HTTP); `provider_setup.py:encrypt_secret` drafts.
- UI: help text "Accounts are encrypted with this installation's key… old usernames and passwords are never displayed" (`static/index.html:114`); `app.js` clears username/password immediately on submit including on errors (2275–2277).
- Tests: `tests/test_provider_setup.py::…no-persistent-credentials`; `tests/test_managed_credential_profiles.py` (10 nodeids, lines 38–223: default hold/opt-in syntax, nonauth legacy hash preserved, external credential file not read, import preserves raw bytes/no clobber, rollback, evidence abort).
- Gap: **NONE (scoped)** — encryption and non-HTTP credential loading are implemented and tested; the *repository/release* non-exposure is a separate custody hold (O-LIB-5/O-LIB-7), not a code gap.

### O-DEP-6 — keep libraries current; new independent data-library version on change
- Code: `src/nexus/providers/library.py` carries a library version and pinned archive_sha256; no scheduler.
- Tests: `tests/test_provider_library.py::test_data_release_candidate_is_exact_and_independent_of_application_wheel` (176).
- Gap: **PARTIAL/MISSING** — versioning exists as data; update scheduling/recovery and Settings-driven download are active unfinished obligations (O-LIB-4, O-STATE-4).

### O-DEP-7 — failed updates preserve last good version/other providers/credentials/endpoints; no silent widening
- Code: `accounts.py:save()` requires `expected_revision` CAS and refuses edit on `legacy_unmanaged` without explicit migration; discards rollback tokens. No update-failure preservation path for libraries yet.
- Tests: `tests/test_managed_credential_profiles.py::test_failed_replacement_rolls_back_stage_and_original` (171); `tests/test_provider_library.py::test_existing_collection_never_overwritten` (148).
- Gap: **PARTIAL** — account CAS and collection no-overwrite are protected; library-update failure preservation is not implemented (depends on O-DEP-6/O-LIB-4).

### O-DEP-8 — distinguish credential rejection from network/tunnel/unsupported-profile/uncertain
- Code: `provider_setup.py` distinct sample-failure outcomes; `library.py` fixed-reason CRL rejection.
- Tests: `tests/test_provider_setup.py` (distinct sample failures); `tests/test_provider_library.py::test_invalid_revocation_list_reports_only_a_fixed_reason` (230), `test_hash_bound_malformed_schema_has_only_fixed_errors` (265).
- Gap: **PARTIAL** — outcome taxonomy exists for synthetic sample failures and fixed-reason library rejection; live network/tunnel/unsupported-profile distinction is not exercised (no live verifier).

### O-DEP-9 — sample test does not qualify all endpoints; preserve permission/isolation/live-routing boundaries
- Code: `provider_setup.py` `durable_provider_accounts: False`, `runtime_applied: False`; `library.py` `live_verification: "not_run"`; `server.py:account_metadata` projects `live_verification: "not_run"` (667–678).
- Tests: `tests/test_provider_setup.py` (owner/provider isolation, logout-during-sample 401); `tests/test_provider_library_read.py::test_read_seam_has_no_side_effects` (157).
- Gap: **NONE (scoped)** — boundaries are explicitly encoded as "not_run"/false; qualification of all endpoints is correctly withheld.

### O-DEP-10 — requirements do not imply completed setup/update or a published release
- Code/state: no release artifact; wheel build HOLD.
- Tests: `tests/test_provider_library.py::test_bad_library_never_produces_a_release_archive` (192); `test_publication_hold_contains_no_copied_provider_data` (209).
- Gap: **NONE** — correctly not implied; release/publication remains held.

### O-GUIDE-1 — routing inactive until configured/authorised; guide selection+activation in same interface; verify data path
- Code: management server starts with routing inactive; `server.py` configuration/accounts routes.
- UI: control/library workspace in `app.js` (`openWorkspace` 1489, `refresh` 1427).
- Tests: management HTTP onboarding tests (above).
- Gap: **PARTIAL** — interface-guided selection exists; "verify actual data path" requires live routing (authority-blocked).

### O-GUIDE-2 — no routine manual Compose/JSON/Python editing after installation
- Code: web control plane is the canonical path; `bootstrap.py` expert recovery is an explicit expert path (line 272).
- Gap: **PARTIAL** — supported path exists; installer bootstrap journey is the ND-01–09 deployment unit, separately gated.

### O-GUIDE-3 — credentials/preferences survive restart/recreate/update/rollback
- Code: `accounts.py` instance-key persistence to state dir; `bootstrap.py` expert offline recovery copies stopped canonical critical state (272).
- Tests: `tests/test_managed_credential_profiles.py` (import/rollback cases).
- Gap: **PARTIAL** — persistence implemented; survival across supported update/rollback is qualified only in scoped tests, not installed end-to-end (G13 HOLD).

### O-GUIDE-4 — Simple/Expert progressive disclosure, boundary from actual effects
- Code/UI: design-system mode hierarchy; `app.js` controlView/libraryTask gating; no Simple/Expert toggle found in `src/nexus` beyond expert-recovery help and validation strings (grep: `structured_error.py:39`, `policies.py:9`, `app.js:2123–2124`, `bootstrap.py:272`).
- Gap: **MISSING/PARTIAL** — the Simple/Expert presentation split is specified but not implemented as a distinct governed surface in code today.

### O-GUIDE-5 — local no-login scoped to trusted loopback; protected first access elsewhere
- Code: management server access boundary; `server.py` identity protocol (657–665).
- Tests: `tests/test_provider_library_read.py::test_provider_library_requires_local_session` (55); onboarding HTTP security-precedence tests.
- Gap: **PARTIAL** — scoped session/local requirements tested; qualified loopback no-login milestone is a deployment-unit obligation, separately gated.

### O-LIB-1..7 — library obligations
- See mapping in O-DEP-2/3/6 above and §5 HOLD list. Library version/custody: **PARTIAL** (mechanism+local dataset, unqualified). Shipped-empty: **NONE** (correctly empty). Persistent binding/download/update/replay: **MISSING/HOLD**. Redistribution basis: **HOLD**. Wheel: **HOLD**. Private dataset/35 CRLs: **HOLD**.

### O-STATE-1..7 — setup-state obligations
- O-STATE-1 state machine: **NONE (scoped)** — implemented and tested (`provider_setup.py`, `test_provider_setup.py` 16 nodeids).
- O-STATE-2 synthetic-only admission: **NONE (scoped)** — correctly synthetic; real verifier absent by design.
- O-STATE-3 setup gating/Settings integration frontier: **PARTIAL** — the selected frontier; Settings integration is the next bounded work.
- O-STATE-4 downloader/persistent-account integration: **MISSING/HOLD** — deferred until O-STATE-3 qualified.
- O-STATE-5 fencing/HTTP integration/source-candidate checks: **PARTIAL** — synthetic-scope qualified; installed/protected-HTTP real integration separate.
- O-STATE-6 installed/a11y/native/verifier/binding/downloader/PIA/wheel holds: **HOLD**.
- O-STATE-7 gates G00/G12/G13/G15/G17 HOLD; G16 pending readback: **HOLD/pending**.

### O-UX-1..5 — UX/credential onboarding
- O-UX-1 stage-06 L01–L03 depend on accounts/credential onboarding: **PARTIAL** (onboarding code+tests exist; L03 requalification HOLD).
- O-UX-2 C02 no-default-account-form / reachable library/account: **NONE (scoped PASS_SCOPED)** (register 448–456).
- O-UX-3 R03 revision-save preserves envelopes / no raw write: **NONE (scoped PASS_SCOPED)** (register 712).
- O-UX-4 credential CAS/no-widening/clear-secret: **NONE (scoped)** (register 784, 822, 827; `accounts.py` CAS; `app.js` clears fields on submit).
- O-UX-5 L03 batch-import requalification: **HOLD** (register 845; browser/installed requalification requires separate authorization).

### O-PROT-1..5 — protected requirements
- O-PROT-1 reusable guided config first-run + later changes: **PARTIAL** (guided flow present; later-change reuse is the frontier).
- O-PROT-2 qualified inventory + mixed-subset selection: **PARTIAL** (inventory route `server.py:inventory` 581; selection by location/endpoint present; qualification from existing VPN files is a deployment/inventory obligation).
- O-PROT-3 strict endpoint membership + legacy preservation: **NONE (scoped)** (`accounts.py` CAS/migration guard; legacy engine preserved).
- O-PROT-4 no normal CLI/JSON after installation: **PARTIAL** (web plane canonical; expert paths retained).
- O-PROT-5 never reuse fixed credential-encryption key: **NONE (scoped)** (`accounts._key()` instance key; no fixed key in code).

---

## 3. Safety constraints per obligation

- **Credential persistence (O-DEP-5, O-UX-3/4, O-PROT-5):** credentials must remain encrypted with the installation's instance key, never written raw, never exposed over HTTP (`load_credentials` trusted-Python only), never displayed, and cleared from the DOM on every submit including errors. No fixed/reused encryption key. Any future slice must preserve `expected_revision` CAS and the `legacy_unmanaged` migration guard.
- **Legacy engine preservation (O-DEP-7, O-PROT-3):** no silent widening, deletion or disruptive reconnect; account edits refuse on `legacy_unmanaged` without explicit migration; rollback tokens are discarded (no replay). Library updates must preserve the last good version and other providers.
- **No silent default changes (O-DEP-6/7, O-STATE-2/6):** defaults (routing inactive, `live_verification: "not_run"`, `durable_provider_accounts: False`, empty shipped catalogue) must not be silently changed; qualification requires explicit evidence, not inference.
- **Read-only seam (O-LIB-2/3):** the catalogue read seam has no side effects and ships no held provider data; any download/update slice must not mutate the trusted manifest or extract archives.
- **Authority separation (all HOLD items):** live routing, PIA redistribution, installed end-to-end delivery, native methods and release publication require separate authorization and must not be conflated with scoped code/test progress.

---

## 4. Candidate bounded slices (write boundaries defined; NOT implemented)

These close PARTIAL/MISSING gaps that are independently closable on the feature
branch without touching held authorities. Each names a write boundary only.

- **SL-1 — Settings-driven library gating (closes O-STATE-3, advances O-DEP-1/3).**
  Wire the existing read-only `ProviderLibrary.catalogue()` projection into the
  Settings surface so provider selection reflects the (currently empty) shipped
  catalogue and the operator-local curated library, with explicit
  "compatibility-unqualified" status. Write boundary: `src/nexus/management/static/app.js`
  + `index.html` Settings projection, plus scoped tests under `tests/`. Read-only
  on `library.py` contract and on held dataset. No download, no mutation.

- **SL-2 — Update-failure preservation contract for libraries (closes part of O-DEP-6/7).**
  Define and test the "preserve last good version / other providers / credentials /
  exact endpoint selections; no silent widening" contract at the account/library
  boundary using the existing CAS and no-overwrite guards. Write boundary:
  `src/nexus/management/accounts.py` preservation logic + `tests/test_managed_credential_profiles.py`
  / new scoped test. No live update execution; fixtures only for the contract, not
  as equivalent evidence for held PIA/private-dataset items.

- **SL-3 — Setup gating / Settings integration for later changes (closes O-PROT-1, O-GUIDE-1 guidance).**
  Reuse the first-run guided flow for all later provider changes so no separate
  wizard/CLI/JSON path is introduced. Write boundary: `src/nexus/management/static/app.js`
  guided-flow reuse + `tests/test_provider_setup.py` scoped additions. Read-only on
  runtime engine defaults.

- **SL-4 — Outcome taxonomy surface (closes part of O-DEP-8).**
  Present the distinct sample-failure / fixed-reason library outcomes distinctly in
  the UI without implying endpoint-wide qualification. Write boundary:
  `static/app.js` + `index.html` outcome rendering + scoped tests. No live verifier.

- **SL-5 — Simple/Expert progressive-disclosure surface (closes O-GUIDE-4 gap).**
  Implement the governed Simple/Expert presentation split derived from actual
  effects, reusing design-system tokens. Write boundary: design-system-bound UI
  in `static/` + accessibility/responsiveness tests. Read-only on Admin/User
  authorization (orthogonal, not weakened).

Top candidate slices by leverage: **SL-1** (Settings gating is the named frontier
and unblocks the most downstream obligations), **SL-3** (reusable guided config is
a protected requirement), **SL-2** (update safety is a protected invariant).

---

## 5. Authority-blocked obligations — HOLD (no fixtures proposed as equivalent evidence)

The following are **HOLD**. Fixtures, synthetic tests or local work are NOT offered
as equivalent evidence; they require separate authorization.

- **H-1 PIA redistribution basis (O-DEP-2, O-LIB-5).** provider-libraries-v1.md
  lines 138–146: independent HOLD on the redistribution basis. Shipped catalogue
  correctly empty; no PIA data may be published or shipped.
- **H-2 Live VPN operations / real verifier / actual connection replay (O-DEP-4
  "real login test", O-DEP-9 endpoint-wide qualification, O-LIB-4 replay,
  O-GUIDE-1 verify data path).** `live_verification: "not_run"`; only synthetic
  trusted-Python adapters admitted. Requires separate live authority.
- **H-3 Credentials remediation (known `nexus_config.json` exposure).** Held for
  separate authorization; no secret value copied into this receipt or any fixture.
- **H-4 Installed end-to-end delivery / native methods / accessibility / 200% zoom /
  human acceptance (O-STATE-6, O-GUIDE-3 installed, G13).** provider-setup-state-v1.md
  lines 160–163; G13 HOLD.
- **H-5 Application-wheel build/consumption (O-LIB-6).** provider-libraries-v1.md
  lines 110–113 HOLD.
- **H-6 Private dataset qualification / 35 legacy CRLs (O-LIB-7).** lines 168–170:
  35 legacy CRLs fail ASN.1 parsing; not removed or silently repaired; private
  dataset qualification is a separate held obligation.
- **H-7 Downloader / persistent provider binding / update lifecycle (O-DEP-6,
  O-LIB-4, O-STATE-4).** Deferred until setup gating/Settings integration (SL-1/SL-3)
  is qualified; download/update scheduling remains an active held obligation.
- **H-8 L03 batch-import browser/installed requalification (O-UX-5).** register
  line 845: HOLD with refreshed pins; browser/installed requalification requires
  separate authorization.
- **H-9 Deployment/live/release gates (G00 native authority, G12 comparative cost,
  G15 product sufficiency, integrated G17; ND-01–09 deployment units).** G16 pending
  exact feature readback and main README-only discovery at receipt creation.

No deployment, live routing or release is implied or performed by this map.

---

## 6. Obligation counts by gap class

Counted over the 32 discrete obligations (O-DEP-1..10, O-GUIDE-1..5, O-STATE-1..7,
O-UX-1..5, O-PROT-1..5). O-LIB-1..7 are folded into the O-DEP/O-STATE mappings to
avoid double counting; their held items are grouped as clusters H-1..H-9 below.

- **NONE (scoped satisfied): 10** — O-DEP-5, O-DEP-9, O-DEP-10, O-STATE-1, O-STATE-2, O-UX-2, O-UX-3, O-UX-4, O-PROT-3, O-PROT-5.
- **PARTIAL: 16** — O-DEP-1, O-DEP-3, O-DEP-4, O-DEP-6, O-DEP-7, O-DEP-8, O-GUIDE-1, O-GUIDE-2, O-GUIDE-3, O-GUIDE-5, O-STATE-3, O-STATE-5, O-UX-1, O-PROT-1, O-PROT-2, O-PROT-4.
- **MISSING: 1** — O-GUIDE-4 (Simple/Expert governed presentation surface not implemented in code today). (O-DEP-6 also carries a MISSING update-scheduling component within its PARTIAL classification.)
- **HOLD (authority-blocked): 5 discrete** — O-DEP-2, O-STATE-4, O-STATE-6, O-STATE-7, O-UX-5.

Check: 10 + 16 + 1 + 5 = 32 discrete obligations.

The 5 discrete HOLD obligations group into **9 authority-blocked clusters H-1..H-9**
(§5), which also fold the O-LIB-4..7 holds (persistent binding, download, update
lifecycle, PIA redistribution, application wheel, private dataset/35 CRLs).

Summary: **10 NONE (scoped) · 16 PARTIAL · 1 MISSING · 5 HOLD discrete (9 HOLD clusters).**

Top candidate slices to close PARTIAL/MISSING: **SL-1 Settings-driven library gating**
(named frontier), **SL-3 reusable guided configuration for later changes**, and
**SL-2 library update-failure preservation contract**.

---

*End of L26 obligations map. Single agent; no independent-agent review claimed;
nothing implemented, committed, pushed, merged, deployed, or run live.*