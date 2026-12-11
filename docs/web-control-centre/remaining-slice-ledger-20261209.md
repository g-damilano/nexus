# Remaining-slice ledger (L24, EXPLORE — read-only lane)

Date: 2026-12-09/10. Basis: HEAD `e0eaa814` (post-fold of L11 landing `b6b18a92`,
L23 replay outcome, five-lane lineup). Sources read: CURRENT-STATUS.md (full),
DEVELOPMENT-UNITS.md, DEPLOYMENT-SPECIFICATION.md §0/§0.8/§0.9, OPENCODE-HANDOFF.md,
OPENCODE-GOAL.txt, APPROACH-VALIDATION-20261204.md, provider-libraries-v1.md,
provider-setup-state-v1.md, UX-ACCEPTANCE-REGISTER-v1.json (dispositions),
ux-l03-requalification-20261209.md. This lane wrote only this file. Nothing
committed, pushed, merged, deployed. Single-agent lane; no independent-agent
review claimed. In-flight lane artifacts (L23b evidence dir
`evidence/integration-replay-post-l22-20261209/`, L19, L26, L27) are untouched.

Classification: **DONE** = landed with commit/readback recorded in
CURRENT-STATUS.md; **HOLD-BLOCKED** = named authority/prerequisite blocker;
**RUNNABLE-NOW** = bounded, source/fixture/test-scoped work with no unresolved
authority dependency, executable on this workspace under existing guardrails
(orchestrator-only commit; safe_pytest harness; no live/deploy actions).
In-flight lanes are noted where they own a boundary but are not counted as
runnable slices for this lane to start.

---

## 1. DONE (landed at or before HEAD e0eaa814)

| # | Item | Landing / evidence |
|---|------|--------------------|
| 1 | ND-01 profile + authority resolver (contract `deployment_profile_contract()`) | Landed; suite 60→77 tests |
| 2 | ND-02 topology/interoperability preflight seam (fixture-only, 46 tests) | Landed; integrator `57633c21`, remote readback verified |
| 3 | ND-03 lifecycle contract seam (`nexus.deployment-lifecycle/1`, fail-closed, 50 fixture tests) | Landed; 160 combined exit 0, integrator-replayed |
| 4 | ND-04 local-journey fixture seam (`nexus.local-journey/1`, sanitize fix landed) | `9f92b14b`; integrator replay 63 passed exit 0 |
| 5 | ND-07 role-boundary fixture seam (Admin/User projection, 31 tests) | `b0d96aa4`; replay exit 0, guard empty |
| 6 | ND-08 login-free sanitized status projection seam (fixture-only) | Landed (L8); main-index citation `08b20041` |
| 7 | ND-10 bounded log-access seam (grant-gated, redacted, fixture-only) | `4f45a28d`; 45 oracle tests exit 0 |
| 8 | `scripts/start_docker.sh` credential-key remediation (runtime resolution, fail-fast) | `63a5b67e`; 7 oracle tests; negative control demonstrated |
| 9 | Docker image CMD gap (`docker/Dockerfile.debian` pytest→nexus-management) | `2d8fcadc` (L20); RED→GREEN, 10 passed |
| 10 | Container source-literal pin refresh (L17 Group 4 PIN-REFRESH-SAFE item) | `87c2f2e0` (L21); 10 passed |
| 11 | `safe_pytest.py` harness remediation (exit-code fidelity; relative nodeid resolution) | `b91d0acf` (L22); confirmed end-to-end by L23 replay |
| 12 | Full-suite baseline equality + mirror equality campaigns | `da7eb3b8` (L16), `50bc1c4e` (L18); 102/102 mirror-equal, 0 mismatches |
| 13 | L17 pin-drift disposition (1 refresh-safe ruled + executed, 7 booked AMBIGUOUS) | `fe119ae2` |
| 14 | Skill-application disposition (9 APPLY / 1 PROSPECTIVE / 6 NOT-APPLICABLE) | `fca0ff9b` (L25) |
| 15 | Provider Settings state machine contract + fixtures (311 tests, 55-case catalogue replay, 17 headless synthetic DOM checks) | Base `69b1cec1`; safety fixes published; packaged catalogue empty pending permission |
| 16 | NATIVE-SERVER + DIRECT-SERVER bounded delivery (producer checks pass; consumer HOLD retained) | Landed with explicit consumer HOLD (`direct-server-command-v1.md`) |
| 17 | L03 requalification receipt + register execution_history refresh (HOLD disposition with refreshed pins) | `b6b18a92` (L11); orchestrator-integrated, not a lane slot |

## 2. HOLD-BLOCKED (named blocker; not runnable)

| # | Item | Blocker |
|---|------|---------|
| H1 | Native method authority: standalone CALR, AKSA, DoE, INCREMENTAL (G00/G17) | Private v0.3 authority recovery partial; no native execution/certification |
| H2 | ND-02 real-host topology inspection (G06/G08/G09) | PENDING AUTHORIZATION; fixture-only evidence stands |
| H3 | ND-03 real-host lifecycle qualification (fresh/existing/conflict/failed install, idempotent retry, reboot) | PENDING AUTHORIZATION; no live host mutation authority |
| H4 | ND-04 real-host/browser qualification (G06/G07/G09/G13/G14) | PENDING AUTHORIZATION; host gates held post-`9f92b14b` |
| H5 | ND-05 real traffic/DNS/negative-exposure qualification (G06/G08/G09/G10/G13) | PENDING AUTHORIZATION; fixture-only evidence stands. Fence **wiring** is in flight (L19), not a hold |
| H6 | ND-06 native-server qualification (actual authorised native Linux server, remote browser, reboot) | PENDING AUTHORIZATION; prior native evidence carried only where valid |
| H7 | ND-08 live/installed status qualification (logged-out access, faults, configured reachability) | PENDING AUTHORIZATION; fixture-only seam landed |
| H8 | ND-09 complete qualification (reviewer unit, G00–G17 scoped) | Deferred 2026-12-09 with explicit gates; dependencies DEP-U/R/D, E2E, UI/F acceptance, real-host gates unresolved; no fixture-only seam proposed |
| H9 | UI chain UI-F → UI-Q → UI-I → UI-X | Owner-artifact/browser STOP; authority-gated; design-system v1.0 remains authoritative; PROSPECTIVE taste-skill gate not activated (`node` absent) |
| H10 | Register NOT_RUN: H01, H02, Q01–Q03 | Independent/parent qualification pending |
| H11 | Register HOLD: D01–D04 (incl. D02 full closure — HTTP wiring, real log-source qualification). Axis note (L53r, 2026-12-11): this HOLD is the per-case `currentness_record` `disposition: hold` axis (register lines 49–52); on the register *status* field axis D01/D03/D04 read PASS_SCOPED — the two axes are not in numeric divergence (34/2/5 tally unaffected) | Orchestrator is sole register editor; D02 seam landed but full closure held |
| H12 | L17 Groups 1–3 pin drift (7 AMBIGUOUS tests: A02 projection ×2, batch composition ×4, 94-file inventory ×1) | Requires versioned sealed-evidence re-freeze authorization (a02-integration-v2, ui-i-composition-v2, inventory-extension-v3); never refreshed in place, never weakened |
| H13 | `nexus_config.json` credential literal ×2; key rotation; git-history scrubbing (`b3c1a385`, `f2708bde`) | Separate authority (rotation/scrub) — booked at L14 landing |
| H14 | Image-level `docker build/run` qualification; bash execution of `run-runtime.sh` | Out of authority (DEP-IMG95-style host unit); structural parsing only stands |
| H15 | Provider: PIA rights/redistribution basis, 35CRL compatibility, application-wheel build, real verifier | Held separately per provider docs; packaged catalogue empty pending permission |
| H16 | Provider gates G00 native authority, G12 comparative cost, G13 installed end-to-end, G15 product sufficiency, integrated G17; G16 pending exact feature readback and main-branch action | Authority-gated per provider-setup-state-v1.md |
| H17 | U01–U08 installed-app/browser L03 cases | NOT_REPLAYABLE_AT_HEAD without an authorized running target |

### 2a. Owner scope revision (2026-12-10) — re-scope under owner-authorized local testing

Owner directive supersedes the standing "no deployment / no live operations"
exclusions for the owner's own explicit requests on this machine. The running
owner-authorized Docker preview (`nexus-preview`, `127.0.0.1:8765`, no
credentials in image, no VPN ports) is a qualified local test target. Under
this revision:

| Item | Revised disposition |
|------|---------------------|
| H4 | Partially runnable: real-browser qualification against the local Docker preview is owner-authorized. Native/direct-server host qualification remains gated. |
| H10 | Partially runnable: register cases H01/H02 (clean-host container install, lifecycle failures) are owner-authorized on this host via Docker; Q01 installed regression runnable against the preview; Q02 rendered-browser checks runnable; Q03 remains human-owner review. |
| H14 | Runnable: image-level `docker build/run` qualification and in-container `run-runtime.sh` execution are owner-authorized on this host. Build/run has been performed as preview bring-up (HTTP 200); formal qualification record pending. Not yet an H14 closure claim. |
| H17 | Runnable: an authorized running target now exists (preview on `127.0.0.1:8765`); U01–U08 replay is no longer NOT_REPLAYABLE_AT_HEAD. |
| H11 | Partially runnable: D02's real log-source seam may be probed against the preview's login-free sanitized status; register closure remains orchestrator-written. |

Not re-scoped (unchanged authority gates): H1 (private Kairos native method
authority), H2/H3/H5/H6 (real remote-server topology/lifecycle/traffic/native
server), H8/H9 (dependent ND-09 and owner-artifact browser chain), H12
(sealed-evidence versioned re-freeze), H13 (credential rotation/history
scrub), H15/H16 (provider permission and provider gates). The preview itself
is not an H14 qualification claim, and no HOLD gate may be closed by
inference from local preview evidence alone.

## 3. RUNNABLE-NOW (bounded slices, priority order)

Priority rationale: author directive puts provider-settings obligations first;
the deployment bootstrap path is a protected requirement to develop early
(AGENTS.md), so its fixture/source-scoped slices follow immediately.

### R1 — Provider Settings: setup gating / Settings integration (top priority)
- **Slice:** Wire the qualified state machine (contract at `69b1cec1`) into the
  actual Settings surface as fixture-verified source integration: state
  transitions, gating of Continue on proof currency, unchanged-pending
  behavior, four-case entry flow. Selected frontier per
  provider-setup-state-v1.md ("independent of held PIA redistribution").
- **Write boundary (suggested):** `src/nexus/` provider-setup integration
  module(s) + mirror copies (mirror equality obligation attaches),
  `tests/test_provider_settings_integration.py` (new oracle), evidence dir
  under `docs/web-control-centre/evidence/`.
- **Verification:** New oracle tests + existing provider_setup suite replay via
  `scripts/safe_pytest.py` (offline guard `[]`); sibling replay of the 311-test
  population to prove no regression; orchestrator independent replay.
- **Dependencies:** None open; consumes landed contract only. Do not touch
  held wheel build, real verifier, or PIA catalogue.

### R2 — Provider setup scoped-obligation batch (pure/oracle scope)
- **Slice:** Implement the six newly scoped obligations from
  provider-setup-state-v1.md as source + frozen oracles: default-unavailable
  admission; distinct typed sample failures; proof freshness/forgery
  resistance; owner/provider isolation; cancellation/late-response fencing;
  uncertain-cleanup/completion holds.
- **Write boundary:** Provider setup source module(s) + mirror copies,
  one new oracle test file (or per-obligation files), evidence dir.
- **Verification:** Per-obligation oracle tests with negative controls
  (fail against pre-fix source), sibling replay of existing provider
  populations, guard clean.
- **Dependencies:** Independent of R1 (may run in parallel with disjoint
  files); R1's Settings integration consumes these semantics, so land R2
  obligations before or alongside R1 wiring.

### R3 — Actual protected HTTP integration (scoped, local test scope)
- **Slice:** Provider setup state machine over the existing request harness /
  protected HTTP path in test scope only (no deployment, no live routing):
  request fencing, pending-request state, late-response handling against a
  local test server.
- **Write boundary:** Provider setup source + new integration test module +
  mirror copies, evidence dir.
- **Verification:** Local harness tests exit 0; guard clean (no external
  egress); existing state-machine suite replayed unchanged.
- **Dependencies:** After R2 fencing semantics land (cancellation/late-response
  fences are prerequisites for honest HTTP integration).

### R4 — Deployment bootstrap: native package/systemd source extension (pure tests)
- **Slice:** Extend the landed DIRECT-SERVER producer surface with pure,
  fixture-tested source for the bootstrap journey's remaining testable pieces
  (e.g., systemd unit/state generation, uninstall/rollback transaction logic,
  access-handoff projection) — source only; consumer HOLD (actual install)
  stays. Wait for L27's obligations map before scoping exact file list, but
  the slice class is runnable now.
- **Write boundary:** `scripts/` or `src/nexus/` deployment modules (mirror
  copies if under `src/nexus`), `tests/test_deployment_bootstrap_*.py`,
  receipt under `docs/web-control-centre/`.
- **Verification:** Pure oracle tests via safe_pytest; sibling replay of the
  49-test preflight / 46-topology / 50-lifecycle seams to prove no contract
  drift; guard clean.
- **Dependencies:** ND-01/ND-02/ND-03 landed (done); consumes frozen
  `deployment_profile_contract()`; must not duplicate resolver or touch L19's
  fence files.

### R5 — L23b-diagnosis-driven test remediation (conditional)
- **Slice:** Once L23b's VALIDATE diagnosis lands: if `test_docker_source_gaps`
  / `test_independent_preformat` are findings, remediate the earliest cause
  with oracle-first fix; if environment artifacts, record disposition and
  close. Bounded to those two tests plus their cause files.
- **Write boundary:** Owned by L23b (VALIDATE) for diagnosis; any remediation
  BUILD lane gets a fresh disjoint boundary assigned at dispatch.
- **Verification:** Targeted test replay + full-suite replay to confirm the
  9-failure set shrinks to the known 7 pin-drift failures with zero new
  failures (L16 baseline-equality method).
- **Dependencies:** L23b lane report. Not started by this lane.

### Dependency order (RUNNABLE-NOW): R2 ∥ R4 → R1 → R3; R5 on L23b report.
Suggested lane pairing keeps write boundaries disjoint (provider files vs
deployment files), orchestrator sole committer, integrator replay per landing.

---

## 4. Counts

- **DONE:** 17
- **HOLD-BLOCKED:** 17
- **RUNNABLE-NOW:** 5 (R1–R5; R5 conditional on L23b diagnosis)

## 5. Top-5 RUNNABLE-NOW slices, priority order

1. **R2** — Provider setup scoped-obligation batch (six oracle-first obligations).
2. **R1** — Provider Settings setup gating / Settings integration (author
   directive top priority; consumes R2 semantics).
3. **R4** — Deployment bootstrap native package/systemd pure-source extension
   (protected requirement; scoped after L27 map).
4. **R3** — Actual protected HTTP integration, scoped local test path.
5. **R5** — L23b-diagnosis-driven remediation of the 2 out-of-set test failures.

## 6. Lane constraints retained

- Read-only on source, tests, registers, sealed evidence; this file is the only
  write of this lane.
- No commit/push/merge/deploy/live-VPN action; orchestrator is sole committer.
- No independent-agent review claim (single agent).
- `docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json` read
  only; orchestrator is sole editor.
- Fixture-only evidence stands wherever recorded; live/deployment qualifications
  remain held; ND-09 fixture-only seam not proposed (deferred 2026-12-09).
- APPROACH-VALIDATION-20261204 procedure applies at each executed slice
  (frontier actions, preflight, atoms, earliest cause, real cost, receipts).
