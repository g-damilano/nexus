# Stage 05 / UX04 conflict-recovery requalification receipt — 2026-12-19

## Scope

Requalify the Stage 05 conflict-recovery harness (`scripts/management_conflict_workspace_browser.py`, 32 cases) against an installed candidate built from HEAD `3254dc3cca58f0d79ffc1b6f67b6ee1a5e0af43d` of `feature/web-control-centre-v01`. Zero product-source change. Register cases R01–R07 receive an `execution_history` append recording this requalification; entry statuses, oracles and evidence keys are unchanged.

## Method

- Candidate: `src/nexus` copied to `C:\Users\giaco\AppData\Local\Temp\opencode\stage05-requal-20261219\candidate\nexus` (202 files; manifest sha256 `d97815c968433a3c77bf2fb4ebb5b0af9ad2134f8b9d76f6e69c9aec201fd553`). The candidate was NOT rebuilt between passes; `src/nexus` verified clean before and after.
- Harness: its own in-process aiohttp server from the candidate's `nexus.management.server`, owned headless Chrome via CDP, numeric-loopback only, under SafetyGuard. No Docker, no VPN, no live network.
- Population: all 32 `--case` values, one invocation per case, each writing `conflict-task.json` before the `qualify_cases` gate.

## First pass — 26/32 passed, 6 failed (disclosed, evidence retained)

Evidence: `docs/web-control-centre/evidence/ux-remediation/stage05-requal-20261219/` (parent JSONs, untouched by the final pass).

- Fixture gap (one bounded correction used): HEAD's `prepare_state` (password-first switch) never issues `state/bootstrap-token`, but the harness `login()` (`scripts/management_control_browser.py:216`) still reads it — all 32 cases died at startup with `FileNotFoundError`. `ConflictFixture` lacks the accommodation `WorkspaceFixture` documents for exactly this switch (`scripts/management_workspace_browser.py:54-65`). Applied at runtime via a temp-only `sitecustomize.py` shim (synthetic admin password via `AdminAuthentication.set_password(create_only=True)` mirrored to the inert token path). No repo file edited; candidate remained the sole nexus import source.
- Driver bug (no correction budget): evidence collection globbed `%TEMP%` instead of the harness's `%LOCALAPPDATA%\Temp\opencode` output path; that run's results were discarded and all cases replayed.
- Genuine gate failures (6): `incarnation`, `incarnation-high` — `fresh_CAS_original_incarnation_HTTP409_distinct_no_write`; `observed-restore`, `invalid-restore` — `observed_external_then_restored_digest_HTTP_identity_rejection`; `replace-mismatch`, `replace-unreadable` — `restored_bytes_fresh_CAS_old_proof_rejected_no_write`. All other result keys in each failed case were True.

## Diagnosis of the 6 failures

Earliest cause: these cases drive deliberately forged raw `fetch('/api/services', PUT)` calls. The ND-05 routing-scope fence (`src/nexus/management/qualification_fence.py`, enforced at `src/nexus/management/server.py:929`, 403) rejected those calls before the server identity logic the checks actually target (each check expects 409 `service_identity_changed`). The app's own client sends `X-Nexus-Routing-Scope-Attestation: nexus.routing-scope/1` (`src/nexus/management/static/app.js:330`); the harness's forged calls never did. This is not a HEAD product regression.

## Harness accommodation (the only repo edit)

`scripts/management_conflict_workspace_browser.py`: +3 header lines +3 comment lines (6 insertions, 0 deletions), adding `'X-Nexus-Routing-Scope-Attestation':'nexus.routing-scope/1'` to the three forged raw fetch calls only. Precedent: the E01/E04 slice (CURRENT-STATUS.md, 2026-12-19) — ND-05 attestation header for fenced ops only; the fence itself untouched and fully enforced; the UI path is proven separately by the app's own client. No check expressions, result keys or other files changed.

## Final pass — 32/32 passed

Evidence: `docs/web-control-centre/evidence/ux-remediation/stage05-requal-20261219/final/` (32 case JSONs + `summary.json`, sha256 `B4F7D3C43C140F24D1F68BFA33692DC31FBFAE54EC1130767BE2957A71338E81`). Every case exit 0, gate passed, `failed_keys: []`. The six formerly fence-blocked cases now pass through the fence into the server identity logic they target. Smoke case `observed-restore` verified before the full run.

Case→register mapping: R01←port,helpers; R02←members,members-latest; R03←unrelated; R04←deleted,reused,port-collision,create-collision,missing,second-race,accepted-base,replace-mismatch,replace-unreadable,replace-unchanged-io; R05←uncertain,uncertain-different,uncertain-unknown,uncertain-5xx; R06←confirmed,latest-failure,latest-inconsistent; R07←auth,cleanup. Supplementary protocol coverage (not tied to a register case): incarnation, incarnation-high, external-identity, rollback-identity, missing-proof, foreign-proof, observed-restore, invalid-restore — all passed.

## Limitations

- Installed-candidate build outside the repo, in-process server and owned headless Chrome; NOT the Docker preview (owner-authorized preview was not responding) and NOT a container-image qualification.
- The sitecustomize shim is a fixture-side accommodation of a harness/HEAD drift in the bootstrap-token path; the product's password-first auth was not changed or bypassed for real users.
- No human acceptance, no accessibility/native qualification, no live VPN/network behavior.

## Declaration

PASS_SCOPED requalification of the R01–R07 scoped harness population at HEAD `3254dc3c`. Register entries remain PASS_SCOPED; each receives one appended `execution_history` record. Holds unchanged and separate: Docker preview probes (H4/H10/D02), ND-06 live gates, H12 pre-existing full-population reds, L03/D02 HOLDs, H01/H02/Q01–Q03 NOT_RUN, native-method authority G00/G17, genuine200%, installed-app/container qualification. No hold closure by inference. No push, no merge, no deploy, no live change.
