# Local Docker preview — H10 H01/H02 container install/lifecycle variants — 2026-12-20

- Lane: owner-authorized local Docker preview lane (remaining-slice-ledger-20261209.md line 78). Preview is not an H14/H17/H10 closure claim; no HOLD gate may be closed from local preview evidence alone.
- Executed at repo HEAD `f9c35a35042c456e0dd4099fac427cffc8aea00f` (count-125). Variants ran 2026-12-20 02:25:59–02:26:24Z; evidence written through 02:41Z.
- Evidence dir: `H:\NexusQualification\local-docker-preview\preview-h10-container-variants-20261220\` (19 files, all read and verified by the orchestrator).
- Worker scope: V1–V8 variants + Q01 frozen regression + Q01 canonical-plugin supplement. Q02 browser checks are coordinator-side in their own evidence dir (`preview-h10-q02-browser-20261220`, 8 files). Q03 excluded (human-owner paired review). The worker made no closure claims and touched no register, source, or git state.

## Preflight

PROCEED at HEAD `f9c35a35`. Image `nexus-management:development` digest `sha256:96c9be8c5621…` verified against the pre-recorded value. Untouchables present and recorded. Ports 18770/18771 reserved for variant use. Volume `nexus-state` never mounted by any variant container.

## Results

- V1 PASS — clean install + first-run admission (H01 install leg; also covers H02-V4 fresh-setup gate): fresh container + fresh volume → `GET /api/auth` = `{"mode":"setup","remember_days":0}`; after `POST /api/admin/initialise` → `{"mode":"password","remember_days":30}`. Initialise response csrf/session REDACTED in evidence.
- V2 PASS — auth hardening: forged session → 401 "Local login required."; forged csrf → 403 "Reload the page before saving."; reused pre-restart session+csrf on `/api/services` → 400 `{"error":"Selected endpoints are missing or blocked. Refresh inventory before saving."}`; revoked-session replay → 401; protected snapshot byte-identical across the leg.
- V3 RECORDED with expectation mismatch — post-restart original session → 200, expected 401. Persistent 8h device sessions are documented behavior: banner at `src/nexus/management/bootstrap.py:377` ("Sessions survive management restarts") and `SESSION_SECONDS` in `admin_auth.py`. Observed fact recorded as-is; no oracle change; disposition is product-design (persistent device sessions), not a product failure.
- V5 PASS — read-only state mount → container ExitCode=1 fail-safe; no silent run, no partial state.
- V6 PASS — occupied port 18771 → docker refuses publish, exit 125; Created container `fff4fa4e640f` removed (`docker rm -f` exit=0); volume `nexus-h10-vol-v6` removed; port-holder job stopped; no partial state left.
- V7 PASS with 401-vs-409 interpretation addendum — existing state → second container requires login; `POST /api/admin/initialise` replay → 401. Addendum: the fresh-setup gate (`manager.admin is None` AND state not configured AND loopback-only) refuses unauthenticated callers pre-handler, which is stricter than a 409 and avoids leaking configured-state existence; login with the existing password succeeded, proving state intact.
- V8 PASS (honest simulation label) — `docker stop` mid-lifecycle then `docker start` → ready=True; post-restart `/api/auth` mode=password (state preserved); login with original password → 200; `admin-auth.json` grew 351→507 bytes, honestly noted as session-record growth, not config drift. No real upgrade transaction exists in the preview flow; labeled an honest stop/start simulation, not an upgrade acceptance.

## Q01 — installed regression

- Frozen command (`scripts\safe_pytest.py` full `tests` population as specified in the stage plan): 0 tests executed, 8 collection errors, exit 2 — probe-confirmed deterministic. Root cause is the known-pre-existing F2 loguru-shadow condition. Discrepancy recorded honestly: the stage doc says 6 modules, observed 8 — the 2 extra are downstream importers of the same shadowed module; same root cause and classification.
- Canonical-plugin supplement (plugin `zt_real_loguru` SHA-256 `c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934`, matching the CURRENT-STATUS line-1912 pin): 11 failed / 5471 passed / 9 skipped / 4 deselected, exit 1; offline guard clean ("Packaged imports: <repo>/src/nexus; offline guard active").
- 10 of the 11 failures = documented stale content-pin family (node IDs match cited receipts exactly; pin caveat recorded, no refreeze authorized).
- 1 NEW at HEAD — F11: `tests/test_management_container_review.py::test_review_default_keeps_loopback_application_without_gateway` failed with `AttributeError: 'object' object has no attribute 'identity_path'` at `src/nexus/management/bootstrap.py:364`. Root cause fully confirmed (two mock mismatches): `prepare_state` mocked as bare `object()` while bootstrap now reads `state.identity_path`/`state.key_path`, and the `create_app` mock lacked the `control_factory` keyword that bootstrap passes. Orchestrator adjudication: NEW-at-HEAD test/source mismatch caused by the already-landed Slice A control-factory wiring — not a product regression, not an H10-slice effect. Disposition: bounded test-only maintenance fix (two mock lines; assertions byte-identical — not an oracle weakening), landed separately as commits `0b64ebbd` (test) + `cd68b63d` (docs count-126) after this evidence capture.
- Egress node `test_probe_egress_identity_binds_interface`: PASS at HEAD via targeted re-run ("1 passed in 0.26s", exit 0) — resolves the stale "known-unrelated failure" doc line, consistent with the L16 supersession record.

## Postflight

- docker-diff clean: containers 134/134 IDENTICAL, volumes 84/84 IDENTICAL, `nexus-management:development` digest identical, zero `nexus-h10-*` resources remain, all four protected containers intact (`nexus-preview-h17` 7415b7229f63 Up/healthy; old `nexus-preview` fc777e240479 stopped-but-preserved; `nexus-audit-password-first-20261213` 75989ba86672; `nexus-audit-945d80bc-manual` 80319c6d07d5); volume `nexus-state` untouched.
- Two extra `nexus-management` tags (`l60-v2`, `preview-stale-c5796335857b`) proven pre-existing via `CreatedAt` (l60-v2 CreatedAt 2026-12-11); preserved.
- Secret scans clean: per-variant exact-value scans 0 hits; final pattern scan over all 19 evidence files: 0 unclassified 43+ char tokens.

## Scope statement

Evidence-level PASS only — NOT an H10/H01/H02 closure; acceptance register untouched by this lane; Q02 unauthenticated leg complete in its own evidence dir (all checks PASS) with the logged-in leg pending a dedicated fresh container; Q03 human-owner paired review unclaimed; no HOLD gate closed; no disposition authored by this lane (orchestrator authors all dispositions). Lands as two exact-path commits on top of `cd68b63d` (this receipt; then the CURRENT-STATUS count-127 entry). Local commits only; no push, no merge, no release publication.