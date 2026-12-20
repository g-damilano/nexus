# LOCAL-DOCKER preview H17 — boundary-17 residual-variants replay receipt (2026-12-20)

Bounded slice: residual-variant replay of the sealed boundary-17 fact
population (docs/web-control-centre/evidence/bulk-ui-ir2-boundary-v1/,
frozen byte-unchanged) against the current-HEAD preview UI, completing the
U02 boundary-17 open delta recorded in the count-125 H17 U01–U08 receipt.
Owner-authorized local Docker preview lane (ledger lines 77–80). Records
evidence-level PASS only; NOT an H17 closure; no L03 disposition change
(dispositions are authored by the orchestrator, not inferred from this
replay); closes no HOLD gate. Per the frozen REVIEW.md caveat: the 17
subordinate facts are not 17 task families, and this is one completed run.

## Scope and constraints

- Replay target: `http://127.0.0.1:8765/` — container `nexus-preview-h17`
  (7415b7229f63, NOT removed/recreated; same container id throughout; the
  two stop/start cycles were explicit admin-recovery restarts of the SAME
  container), image `nexus-management:development` =
  `sha256:96c9be8c5621…`, volume `nexus-state-h17-fresh` (never replaced,
  never mounted elsewhere). The rollback volume `nexus-state` was never
  mounted or written.
- Hardening unchanged from the count-125 slice (field-identical):
  `--user 10001:10001 --read-only --cap-drop ALL
  --security-opt no-new-privileges:true
  --tmpfs /tmp:rw,noexec,nosuid,size=32m -p 127.0.0.1:8765:8766
  --restart=no --network bridge`, cmd `--container-gateway
  --container-first-setup`.
- Auth admission: documented CLI recovery path
  (`docker stop` → `docker run --rm -i --network none --user 10001:10001`
  with the volume mounted read-write → `-m nexus.management.admin_auth
  --stdin` → `docker start` → poll `/health`). Passwords generated
  host-side in host memory only, piped via stdin, never argv/disk/logs
  (H13). One transient console echo is disclosed below.
- Served-asset hashes are the CURRENT build's (index.html `ae167a0d…`,
  app.js `537cfa8a…`, components.css `f60bc7f8…`, style.css `4c2e119f…`,
  tokens.css `773e50bd…`, nexus-mark.svg `00cb3151…`, icons.svg
  `72ccca08…`); the stale L03-era pin (app.js `7c7aaf6b…`) was NOT reused
  or compared.
- Observation layer: browser network-capture + main-world fetch-patch
  (genuine observation), not a raw socket tap; recorded honestly per
  directive. File injection via DataTransfer into `#batch-files` (not the
  OS picker — same caveat as the count-125 u01–u08 replay); server-side
  persisted bytes are the authoritative proof.
- No repo source/test/register changes in this lane.

## Results — 16 REPLAYED_PASS / 1 NOT_RUN / 0 FAIL

Per-fact dispositions in `boundary17-residual-results.json` (the 17 exact
frozen fact keys, same order as the original):

1. observer_before_tasks_actual_configuration_health — REPLAYED_PASS.
   Five authenticated GETs (/api/status, /api/inventory, /api/configuration
   200/152B sha 8584f53f…, /api/service-control, /api/accounts) + public
   /status + /health all 200 before any task; body sha256 recorded.
2. actual32_review_enabled — REPLAYED_PASS. 32 synthetic secret-free .ovpn
   files through the real `#batch-files` input; review notice, blocker, 32
   region inputs + 32 managed checkboxes rendered.
3. review32_geometry_320 — REPLAYED_PASS. 320px: scrollWidth==clientWidth
   ==320, no overflow, all 32 region inputs visible; 1440px: clientWidth
   1425, no overflow. Screenshots b17-320-review.png (58176B),
   b17-1440-review.png (63417B).
4. pending_duplicate_native_click_blocked — REPLAYED_PASS. First native
   click → busy/disabled pending (inflight=1, total=1, held=true,
   POST=0); second native click refused; programmatic MouseEvent dispatch
   blocked by the app guard; release → single POST.
5. still_one_pending_read_zero_POST — REPLAYED_PASS. Exactly one pending
   read, zero POSTs during the hold (fetch-patch count=0; network capture
   showed no POST entries until release).
6. actual32_one_exact_ordered_POST_and_bytes — REPLAYED_PASS. Attempt 2:
   exactly one POST to /api/profiles/batch; 32 result rows in file order
   (synthetic-32b:b17-01..b17-32), all accepted; server readback 32 files
   (16×91B + 16×106B, 0600 nexus:nexus); bulk hash check checked=48
   mismatches=0. Attempt 1's 16/16 split recorded as a driver fixture
   error with correct product enforcement.
7. exact_per_item_and_aggregate_budget_real_acceptance — REPLAYED_PASS.
   Attempt 7: two deterministic profiles each EXACTLY 1,048,576 B (per-item
   cap) = 2,097,152 B aggregate (2 MiB cap exactly), constructed in-page,
   DataTransfer-injected, region synthetic-32e; one native submit → one
   POST → 200; 2 rows accepted; server readback exactly 2 files, each
   1,048,576 B, sha256 76bd61e2… (mismatches=0). Inclusive-exact budget
   gates re-confirmed in the post-run addendum cycle.
8. actual_server_400_prewrite_feedback_zero_publication — REPLAYED_PASS.
   Attempt 4 genuine wire record: corrupted content_base64 → HTTP 400
   `{outcome:rejected, reasons:[invalid_base64], results:[],
   live_verification:not_run, runtime_applied:false}` (127B); handler and
   browser status matched; UI ledger rejected_prewrite; zero publication
   (synthetic-32c never created). Phase A probe A (malformed JSON) also
   400, status/reasons matched.
9. one_definite_nonwrite_review_no_hidden_POST — REPLAYED_PASS. Fetch-patch
   count 4→4 across the explicit remaining-files review click; second
   cycle count-only replacement 0→0; review re-rendered with only
   explicitly selected files; zero POSTs in both measured cycles.
10. explicit_nonwrite_only_exact_body_accepted_bytes — REPLAYED_PASS.
    Definite nonwrite → explicit review (zero POSTs) → explicit location
    correction synthetic-32→synthetic-32d → attempt 6 accepted
    (`synthetic-32d:b17-02` + managed-account action); readback exactly 1
    file, 106 B, sha256 59925f2f…, 0600. Attempt 5 (managed flag omitted,
    driver error) safely blocked credential_prerequisite_unverified with
    zero publication; recorded honestly.
11. actual_server_413_prewrite_feedback_zero_publication — REPLAYED_PASS.
    Probes C (3,200,082B body > 3MiB → batch_too_large), C2 (encoded item
    3,066,668 > 1,398,104 → profile_too_large), D (encoded total 2,800,008
    > 2,796,328 → batch_too_large), E (1,100,000B item →
    profile_too_large): all status_match/reasons_match true,
    runtime_applied=false, zero publication.
12. actual_server_415_prewrite_feedback_zero_publication — REPLAYED_PASS.
    Probe B (Content-Type text/plain) → HTTP 415, reasons
    [invalid_request_body], status/reasons matched; zero publication.
13. boundary_tasks_exact_original_draft — NOT_RUN (honest). The frozen
    byte-unchanged driver stack (G:\NexusQualification\biui-ir2j\
    remaining_launch_overlay.py --case boundaries) and its exact draft
    fixtures are sealed on another machine and were not available; the
    original draft tasks cannot be re-executed byte-for-byte. Per
    directive this is recorded NOT_RUN rather than approximated. The stale
    pinned driver stack was NOT reused.
14. identity_key_original_profiles_preserved — REPLAYED_PASS. synthetic-a/
    u02a.ovpn (91B sha b069a7cf…) and synthetic-b/u02b.ovpn (106B sha
    59925f2f…) present, 0600 nexus, unchanged before/after all attempts
    and re-verified post-addendum.
15. configuration_bytes_exact — REPLAYED_PASS. Served /api/configuration
    (152B sha 8584f53f…) identical pre/post; on-disk configuration.json
    (49B sha c60b272b…, 0600 nexus) unchanged; no configuration mutation.
16. no_runtime_service_actions — REPLAYED_PASS. All captured batch
    responses runtime_applied=false / live_verification=not_run; no
    service-control mutations, no VPN start; docker top shows a single
    management process (uid 10001) throughout; the two container restarts
    were admin-recovery cycles, and recovery output stated "No VPN
    started".
17. served7_prepost_exact — REPLAYED_PASS. All 7 served assets HTTP 200
    with identical bytes+sha256 pre and post (CURRENT-build hashes above);
    final postflight re-capture ALL_EQUAL_PRE=true.

## Disclosed deviations (honest record)

- (a) Transient password echo: during handoff diagnosis in the earlier
  slice, a bodyText dump echoed the in-memory transient recovery password
  (48 chars, `s2UR3` prefix) into ONE tool result. That password was
  superseded by the driver2 recovery cycle and is not repeated anywhere;
  it was never written to a file. The secret-pattern scan treats the 4-char
  prefix marker as an intentional disclosure reference, not a secret.
- (b) Redundant second recovery cycle: after B-ui-facts.json was written,
  the driver misread the slice state and re-ran fact 7's flow. A SECOND
  admin-recovery cycle restarted the same container id (PID 37198 →
  37800); a second tab logged in (in-process-only password, never written
  or echoed) and resubmitted two NEW deterministic 1-MiB profiles (different
  padding, sha256 592912e2…) onto the SAME filenames/region synthetic-32e.
  The server returned 200 with 2 rows `duplicate_existing`
  (canonical conflict/profile_exists) — existing attempt-7 targets were
  NOT overwritten. Verification: synthetic-32e still holds exactly the
  original attempt-7 files (each 1,048,576 B, sha256 76bd61e2…, mtime
  08:46Z unchanged); b17 file total remains 51; identity files, probe
  emptiness, configuration.json and served7 all re-verified unchanged. No
  fact disposition changed; the cycle additionally observed safe
  no-overwrite conflict behaviour (not one of the 17 facts). Second tab
  closed.
- (c) Observation layer is browser network-capture + main-world fetch-patch
  (genuine), not a raw socket tap.
- (d) DataTransfer injection, not OS-picker evidence — same caveat as the
  count-125 replay; server-side persisted bytes are authoritative.
- (e) Attempt-1 fixture error (16/16 split) and attempt-5 managed-flag
  omission were driver-side errors; the product enforced the credential
  prerequisite correctly in both cases.
- (f) B-ui-facts.json was corrected from "49 imported files / no restart"
  to 51 files with the post-run restart disclosed in the addendum.

## Postflight

- `nexus-preview-h17` NOT removed/recreated (same id; RestartCount 0 in
  Docker's crash sense — the two restarts were explicit stop/start
  recovery cycles); single management process uid 10001 throughout.
- Volume `nexus-state-h17-fresh` intact, never mounted elsewhere, never
  removed; 51 b17 synthetic profiles retained in place (synthetic-32: 16,
  synthetic-32b: 32, synthetic-32d: 1, synthetic-32e: 2) as honest
  secret-free residue.
- Old `nexus-preview` (fc777e240479) stopped-but-preserved;
  `nexus-preview-stale-20261220` stopped; volume `nexus-state` never
  mounted; audit containers `nexus-audit-password-first-20261213` and
  `nexus-audit-945d80bc-manual` untouched (Up 6 days, same IDs); no
  `docker rm` / `docker volume rm` performed. portfolio-control-tower /
  nextcloud-nextcloud-1 not present on this Docker host; never contacted.
- HTTP postflight: /health 200, /status 200 (public sanitized), /api/status
  401 without session (expected auth-gated behaviour).
- Secret-pattern scan of the evidence directory: CLEAN (7 files scanned;
  scanner flags alphanumeric runs ≥32 chars that are not pure-hex digests
  plus known leaked-prefix patterns; the only `s2UR3` occurrence is the
  intentional 4-char disclosure marker).
- Browser tab closed; sessionStorage session destroyed with tab close.

## Execution and landing notes

- Replay window 2026-12-20 ~08:20Z–09:05Z (main run) plus a post-run
  addendum cycle ~09:50Z–10:05Z (deviation (b)).
- Replay executed at repo HEAD `1a9f06be` (count-128); this lane is
  docs-only, so no source changed between replay HEAD and landing HEAD.
- Evidence directory: `H:\NexusQualification\local-docker-preview\
  preview-h17-residual-variants-20261220\` (8 files: 00-preflight.txt,
  01-auth-recovery.txt, A-server-facts.json, B-ui-facts.json,
  boundary17-residual-results.json, 99-postflight.txt, b17-320-review.png,
  b17-1440-review.png), orchestrator-read-back and verified.
- Lands as two exact-path commits on top of `1a9f06be` (this receipt; then
  the CURRENT-STATUS count-129 entry). Local commits only; no push, no
  merge, no release publication.