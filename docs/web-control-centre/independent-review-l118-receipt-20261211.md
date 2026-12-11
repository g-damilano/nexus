# Independent review — ND-04 no-login-contract receipt, landing `3f4c643b` (lane L118, VALIDATE)

Receipt: NEXUS-INDEPENDENT-REVIEW-L118-20261211-01
Date: 2026-12-11. Branch `feature/web-control-centre-v01`. Orchestrator is sole
committer; this lane committed and pushed nothing. Read-only file/git audit only:
no test runs, no docker, no network, no live-container contact.

## Pins and review target

- HEAD pinned at review start: **`96961442437ac36ffc73e023b51622e560a3a3ec`**
  (2026-12-11 14:42:36 +0100, "docs(L115): review of L75 topology-oracle receipt").
  The branch advanced during the review to **`fd08cfd4b00d46a4cb173a1bea129dc6a5ee9f82`**
  from concurrent orchestrator landings (L113/L114/L115/L116/L119 review receipts +
  status fold `47dc4558`, which lists this ND-04 dispatch); this lane committed
  nothing. All byte-identity checks were re-verified against `fd08cfd4`: receipt +
  evidence dir remain empty-diff from landing, and the module remains untouched.
  Final observed HEAD at boundary confirmation: **`26bf149d9531b254001e1762575c952cec25fe64`**
  (orchestrator status fold, CURRENT-STATUS.md only, +48; L64 artifacts and module
  re-verified empty-diff at that commit too).
- Review target: landing commit **`3f4c643b81313735b494f647c27db13ede875c9f`**
  (L64 BUILD, 2026-12-11 07:26:04 +0100) — receipt
  `docs/web-control-centre/nd04-no-login-contract-l64-receipt-20261211.md` +
  evidence dir `docs/web-control-centre/evidence/nd04-no-login-contract-l64-20261211/`
  (7 files, enumerated below). Ancestry verified: `3f4c643b` is an ancestor of HEAD.
- Post-landing lineage (preserved, not drifted): `cd02c16df08e238c8cac2e71365d20a8b77c8982`
  (L74, 09:09:44) appended 3 oracle-pinning tests to
  `tests/test_management_no_login_posture.py` (42→45; section 8 "L70 oracle pin")
  addressing L70's finding on the non-dict `observed` branch; the module is
  byte-unmodified (empty `git log 3f4c643b..HEAD -- scripts/management_no_login_posture.py`,
  corroborated by L74's own `module-unmodified-l74.txt` evidence).
- Prior independent review recovered: **L70 (VALIDATE) already reviewed this exact
  landing** (`independent-review-l70-receipt-20261211.md`, SOUND on all 5 questions,
  incl. a 42-passed replay and two mutation probes). The dispatch framing "has NOT
  been independently reviewed yet" is therefore a dispatch-state observation, not a
  repo fact; L118 is a second independent verification pass, recorded here without
  contradicting L70's receipt.

## Per-question verdicts

| # | Question | Verdict |
|---|---|---|
| 1 | Claim backing | **SOUND** (4 advisories, none substantive) |
| 2 | Source verification at HEAD | **SOUND** (additive L74 extension recorded; no weakening drift) |
| 3 | No-closure framing | **SOUND** (no register change, no gate closure, no acceptance by inference) |
| 4 | Hygiene + custody | **SOUND** (credential scan CLEAN; byte-identity landing→HEAD exact) |

Details with commands and line citations: `evidence/independent-review-l118-20261211/findings-l118.md`;
pins/hash record: `evidence/.../pins-l118.txt`; scan record: `evidence/.../credential-scan-l118.txt`.

## Q1 — Claim backing (SOUND)

Every substantive claim in the L64 receipt was traced (full table in
`findings-l118.md`): HEAD pins and the unmodified-resolver claim between pins;
spec basis (DEPLOYMENT-SPECIFICATION.md lines 69-71, 108, 111, 118 quoted
verbatim; CURRENT-STATUS.md lines 21-22; L59 reconciliation §1 ND-04 row line 19,
§2 first row line 32, §3 item 3 line 44 — "ranked #3 runnable" confirmed;
deployment-profiles-v1.md line 74 `target_access` declaration-only rule); the
10-file delivery scope (`git show --stat 3f4c643b`: exactly 10 files, 2013
insertions, 0 deletions — no protected file touched); the module contract
(description matches code at HEAD, byte-identical to landing); the 42-test
population and 14/3/8/6/4/4/3 section split (re-counted from the landing blob:
exact match); the three test runs (evidence outputs show 42/30/77 passed with
guard lines `Packaged imports: <repo>/src/nexus; offline guard active` and
`Offline guard blocked events: []`, and the retained pytest-asyncio deprecation
warning in all three — as claimed); the ND-01 60-baseline→77-after population
(corroborated by deployment-profiles-v1.md line 86 "baseline60 PASS … after77
PASS"); the 30-test local-journey regression (file unchanged since landing, 30
defs at HEAD); the mirror-parity decision and recorded SHA-256 values (module
hash exact at HEAD; test hash exact against the landing blob); the read-only
resolver consumption (identical import line in lifecycle:18, bootstrap:16,
module:39; resolver vocabulary pairs/target_access/local_no_login/CONTRACT_ONLY/
BLOCKED verified in preflight lines 35/40/47/56); and the credential-scan claim
(this lane's scan: CLEAN — see Q4).

Advisories (do not weaken the verdict):

- **A-1**: The disclosed "first run silently collected 41 of 42" event has no
  preserved first-run artifact; the mechanism (duplicate function name shadowing)
  is standard Python/pytest behavior and the post-rename state is fully visible
  in the landing blob (`test_declared_non_loopback_binding_denied` at line 134 in
  the precondition section; `test_non_loopback_binding_denied` at line 257 in the
  negative section), but the event itself is honest-record only.
- **A-2**: "exit 0" is not explicitly recorded in the three captured outputs
  (only the "N passed" summaries; the ND-01 capture's echoed command shows a
  truncated `TEXITCODE` fragment). Exit 0 is the standard signal for a clean
  "all passed" summary, and L70's independent replay recorded exit 0 explicitly
  for the new suite — consistent, minor evidence-record gap.
- **A-3**: The "Preflight alone: 49 passed; package alone: 28 passed" split has
  no separate artifact in the evidence dir; the arithmetic (49+28=77) holds and
  the combined 77-passed run is evidenced, but the split is unverifiable from
  cited evidence.
- **A-4**: "identical canary set to the landed ND-04 fixture suite" is exact for
  the nine `CANARY_*` marker tokens (set-equality verified case-sensitively), but
  the older local-journey suite additionally carries one lowercase marker
  (`canary_never_echoed`) absent from the new suite. The receipt's parenthetical
  describes the `CANARY_*`/`@example.invalid` family, so the claim stands with a
  precision footnote.

No unsupported substantive claim found.

## Q2 — Source verification (SOUND)

Read-only spot-check of `scripts/management_no_login_posture.py` at HEAD
(372 lines, byte-identical to the landing blob — empty `git log`/`git diff` for
the path since `3f4c643b`; SHA-256 `385135D4…FDDF8B5D7` matches the value recorded
in `mirror-parity-check.txt` exactly):

- Contract id `nexus.no-login-posture/1` (line 42); four public functions exactly
  as described (`evaluate_preconditions` 228, `evaluate_access_attempt` 277,
  `project_disclosure_binding` 308, `project_no_login_transition` 351).
- Nine readiness/realization/authority flags hardcoded False (lines 92-102,
  emitted via `_base_result` line 132); `live_posture_changed: False` and
  `transition_authorized: False` in every result (lines 129-130);
  `host_qualification: PENDING_AUTHORIZATION` (104); `PENDING_GATES`
  G06/G07/G09/G13/G14 (107); five remaining obligations always listed (110-116).
- Denial-only negative evaluator: `OUTCOMES` (66-67) contains no
  `gate_not_required`; `evaluate_access_attempt` returns only BLOCKED codes or
  `NOT_NEGATIVE_CASE` (287-305) — never grants gate authority.
- Fixed-vocabulary echoing: `_pair_fields` returns None for unsupported inputs
  (136-141); bounded `CODES` (71-89); first denial in fixed CHECKS order
  (211-225). Server pairs → `PROTECTED_PATH_GATE_REQUIRED` derived from the
  resolver's own output (249-258), never re-decided locally.
- The disclosed post-first-run module fix is visible: expert-without-explicit-
  request falls back to `simple_default` (339-345), aligned with the frozen
  `nexus.local-journey/1` semantics as claimed.
- Drift recording (not fixing): the only post-landing change to this seam is the
  additive L74 test extension (42→45, module untouched). `tests/test_management_
  local_journey.py` and the frozen resolver are unchanged since landing. No
  source drift weakens the receipt's claims; all were accurate at landing and
  remain consistent at HEAD.

## Q3 — No-closure framing (SOUND)

The receipt claims no register change, no gate closure and no acceptance by
inference:

- Explicit non-claims (receipt lines 86-98): no auth switch; no H4 closure;
  G06/G07/G09/G13/G14 remain PENDING_AUTHORIZATION; no Simple/Expert task-flow
  qualification (line 118 flow comparison deferred); register untouched;
  single-agent lane, no independent-review claim; no credential literals.
- The code enforces the framing: every projection carries PENDING_AUTHORIZATION,
  all-False flags, `transition_authorized: False`, `live_posture_changed: False`
  and the open-obligations list (verified Q2).
- Landing commit scope proves no register/CURRENT-STATUS/server/index.html edit
  (10-file list, all additions); `UX-ACCEPTANCE-REGISTER-v1.json` is additionally
  unchanged from `3f4c643b` to HEAD (empty `git log` for the path since landing).
- The receipt's "Next frontier" section correctly assigns the real transition to
  qualified runs — no closure by inference anywhere in the receipt or evidence.

## Q4 — Hygiene + custody (SOUND)

- **Credential scan — CLEAN.** Pattern scan (password/secret/token/api-key/
  credential/PRIVATE KEY/Authorization/bearer) over the receipt and all 7 evidence
  files: 14 hit-lines, all classified prose (spec paraphrases: "password entry",
  "bootstrap-token retrieval"; module-docstring prose "credential-bearing URLs";
  the receipt's own "No credential literals" line) or disclosed fixture canaries
  (`CANARY_*` markers on `@example.invalid`) in `test.diff.txt` — known
  false-positive classes, not credential literals; nothing echoed as a credential.
  Test-output files: 0 hits. Corroborates L70's independent CLEAN scan. Record:
  `evidence/.../credential-scan-l118.txt`.
- **Byte-identity landing→HEAD — exact.** `git diff --stat 3f4c643b..HEAD --`
  (receipt path + evidence dir) is empty; `git log 3f4c643b..HEAD --` (same paths)
  is empty. All 7 cited evidence files exist and are the landed ones:
  design-notes.md, mirror-parity-check.txt, module.diff.txt, test.diff.txt,
  test-no-login-posture.txt, test-regression-nd01-profiles.txt,
  test-regression-nd04-local-journey.txt.
- **Custody chain.** Evidence diff index hashes match the landing blobs exactly
  (`module.diff.txt` index `00000000..bb2d0747` ↔ blob `bb2d0747f542…`;
  `test.diff.txt` index `00000000..01cb0ce1` ↔ blob `01cb0ce1b09d…`). Recorded
  SHA-256 values in `mirror-parity-check.txt` verify exactly: module at HEAD
  (`385135D4…`), test at the landing blob (`6C6E063F…`, blob extracted
  binary-safe). Full SHA-256/blob record of all 8 reviewed artifacts:
  `evidence/.../pins-l118.txt`.
- **Encoding note**: the three test-output evidence files are UTF-16 LE with BOM
  (PowerShell redirection capture; git treats them as binary). Content is verbatim
  pytest output as claimed; recorded for future custody tooling.
- **Boundary confirmation**: this lane wrote exactly two paths —
  `docs/web-control-centre/independent-review-l118-receipt-20261211.md` and
  `docs/web-control-centre/evidence/independent-review-l118-20261211/`. No source,
  test or other doc edited; no CURRENT-STATUS/ledger/register edit; no other
  lane's artifacts created or touched (the pre-existing untracked L113/L114
  evidence dirs and receipts were observed via `git status` only, never written);
  no commits/pushes; no docker; no network; no test runs; no worktrees. One
  transient blob-extraction file was created under the approved temp dir
  (`C:\Users\giaco\AppData\Local\Temp\opencode`) for hash verification and
  removed; the repository was never written outside the two boundary paths.

## Non-claims (explicit)

- Single-reviewer independent audit at the pinned HEAD; not a full-suite replay
  (no tests were run by this lane — review is file/git-only per dispatch).
- No register change; no H4/Q-closure; no gate advancement (G06/G07/G09/G13/G14
  remain open); no acceptance by inference.
- No live/deployment/native-method authority exercised or implied; the
  nexus-preview container (port 8765) was not contacted.
- Findings are advisory to the orchestrator at these pins; they do not certify
  future commits on the branch.
- L70's prior review of the same landing is recorded as recovered context; this
  receipt neither supersedes nor re-opens it.