# LOCAL-DOCKER preview H17 — L03 U01–U08 batch-import critical-case replay receipt (2026-12-20)

Bounded slice: fresh-container fresh-volume replay of the sealed L45c
batch-import critical-case substance (U01–U08) against the current-HEAD
preview UI. Owner-authorized per the 2026-12-10 scope revision
(remaining-slice-ledger-20261209.md line 80): U01–U08 replay against the
authorized running preview target is owner-authorized on this host.
Records evidence-level PASS only; NOT an H17 closure; no L03 disposition
change (dispositions are authored by the orchestrator, not inferred from
this replay); closes no HOLD gate.

## Scope and constraints

- Replay target: `http://127.0.0.1:8765/` — container `nexus-preview-h17`
  (7415b7229f63), image `nexus-management:development` =
  `sha256:96c9be8c5621…` (rebuilt from HEAD `29f0a5b8` in the count-122
  slice), fresh volume `nexus-state-h17-fresh`, field-identical hardening
  (`--user 10001:10001 --read-only --cap-drop ALL
  --security-opt no-new-privileges:true
  --tmpfs /tmp:rw,noexec,nosuid,size=32m -p 127.0.0.1:8765:8766
  --restart=no --network bridge`), cmd `--container-gateway
  --container-first-setup`.
- Topology decision (settled before execution): fresh container + fresh
  volume so the existing `nexus-state` volume is never mounted or written
  and remains the rollback copy. Durable preview-volume re-init was
  authorized for first-access-token purposes only; this slice used a
  separate fresh volume instead, leaving `nexus-state` untouched.
- First-run admission: `POST /api/admin/initialise` (no bootstrap token at
  HEAD; server.py:1099-1149 fresh-setup gate). The initialise request
  committed but the response was lost; password was recovered via the
  supported CLI recovery path. The password value was never recorded in
  any evidence file, command string or log (H13).
- Reference substance mirrored:
  `docs/web-control-centre/evidence/installed-browser-replay-full-l45c-20261211/`
  (u01–u08-results.json shapes, verbatim strings, dispositions, deviation
  catalog). The UI has evolved since the L45c dispatch-pin era; per-case
  deltas are recorded in the results files rather than silently absorbed.
- Browser: real Chromium via browse tools, single tab 1092379079 (closed
  after cases completed). Session/CSRF/password held in-memory only
  (sessionStorage key `nexus.management.session`), never written to disk
  or evidence (H13). Secret-pattern scan of the evidence directory: clean.
- No repo source/test/register changes in this lane; no git
  add/commit/push performed by the lane.

## Results — all 8 cases PASS at evidence level

- U01 PASS — empty-inventory variant. The error-inventory variant was
  NOT_RUN and remains an open delta.
- U02 PASS — probes A–I executed; probe-C corrected during the run; the
  boundary-17 remainder was NOT_RUN and remains an open delta.
- U03 PASS.
- U04 PASS — one accidental real-write on Attempt 3 is disclosed honestly
  in the results file.
- U05 PASS.
- U06 PASS.
- U07 PASS — the secret-sink condition is carried, not closed.
- U08 PASS — skip-link focus PASS; the 3922ed75 tabindex delta is closed
  against L45c. Four PNG screenshots present (31175 / 28571 / 81998 /
  78786 bytes, sizes recorded in u08-results.json).

## Disclosed deltas and caveats

- File injection used DataTransfer, not the OS file picker (L45c-consistent
  caveat; recorded per case).
- Synthetic profiles are 91/106-byte secret-free variants; L45c used a
  79-byte fixture. Hashes recorded as a delta, not a silent substitution.
- U04 V1–V3 are controlled application-delivery simulations, not real wire
  loss; labeled as such in the results file.
- UI-evolution deltas vs the L45c dispatch-pin era recorded per case:
  Quick-switch nav/object rail, "Review inventory changes" button,
  appended history sentence, definite-nonwrite retry checkbox.
- Focus-race observations in U08 labeled honestly.
- Empty probe dirs (`probe-exact1`, `probe-exact2-0`, `probe-exact2-1`)
  left in the fresh volume as honest side-effects of unsupported-content
  probes; all synthetic secret-free content.

## Postflight

- `nexus-preview-h17` Up/healthy at slice end; old `nexus-preview`
  (fc777e240479) stopped-but-preserved (never restarted or removed).
- Volume `nexus-state` never mounted or written by any container in this
  lane — rollback copy intact. `nexus-state-h17-fresh` mounted only by
  `nexus-preview-h17`.
- Audit containers `nexus-audit-password-first-20261213` and
  `nexus-audit-945d80bc-manual` untouched (both Up 6 days, same IDs).
- No `docker rm` or `docker volume rm` performed.
- HTTP surface: GET /status 200 (sanitized public status), GET /health 200,
  GET /api/auth `{"mode":"password"}` (first-run setup consumed; expected
  post-initialise state).
- Browser tab closed; sessionStorage session token destroyed with tab
  close; no password, session token or CSRF value written to any evidence
  file, command string or log.

## Concurrent-lane reconciliation and one correction

The H17 preflight (captured 2026-12-20T01:54Z) ran DURING the concurrent
H14 runtime-leg build window (02:49:50–02:56:01 +01:00 = 01:49:50–
01:56:01Z), so `nexus-runtime:development` was not yet tagged at capture
time — the preflight's "no nexus-runtime image tagged locally" was
accurate when captured. The H14 postflight confirms the tag exists after
its slice (`sha256:ebd90549716b…`). The container swap (old preview
stopped 02:55:04 +01:00, `nexus-preview-h17` created 4s later) also fell
inside the H14 build window; both lanes' postflights cross-attribute the
concurrent host activity honestly and consistently (H14 attributed the
preview stop and h17 creation to the concurrent H17 lane; H17 documented
the stop as its own decision).

One descriptive correction: the H17 preflight line 15 attributes
`nexus-head-rebuild-20261220:4e24555c` / `nexus-head-replay-4e24555c-20261220`
to "the H14 leg". That image/container belongs to the earlier HEAD-rebuild
lane (count-122); its container exited ~00:54 +01:00, before the H14 build
window began. The substantive preflight conclusion ("nothing from the H14
leg is running or holding the preview") still holds — the H14 postflight
confirms zero containers from `ancestor=nexus-runtime:development`. The
preflight file is preserved verbatim; this receipt carries the correction.

## Replay HEAD and lane timeline

- The replay executed at repo HEAD `e0683898` (count-123). Current HEAD
  `ce054a1e` is docs-only above it (H14 receipt `c0f49c7a` + count-124
  entry `ce054a1e`); no source changed between the replay HEAD and the
  landing HEAD.
- Lands as two exact-path commits on top of `ce054a1e` (this receipt; then
  the CURRENT-STATUS count-125 entry). Local commits only; no push, no
  merge, no release publication.

## Scope statement

- Evidence-level PASS only: NOT an H17 closure claim; no L03 disposition
  change (U01–U08 are batch-import UI L03 critical cases; H17 remains open
  pending orchestrator disposition); U01 error-inventory and U02
  boundary-17 remain NOT_RUN variants; the U07 secret-sink is carried, not
  closed.
- No HOLD gate closed; no acceptance register entry qualified.
- Q03 (human-owner paired review) remains excluded from delegation and
  unclaimed.