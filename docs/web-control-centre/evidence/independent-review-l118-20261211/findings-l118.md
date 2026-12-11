Findings — lane L118 (VALIDATE), independent soundness review of the ND-04
no-login-contract receipt (lane L64, BUILD; landing 3f4c643b).
Date 2026-12-11. HEAD pin 96961442437ac36ffc73e023b51622e560a3a3ec.
Read-only audit: no tests run, no docker, no network, no writes outside boundary.

== Positioning (recovered context, preserved) ==
- The dispatch framing says ND-04 "has NOT been independently reviewed yet". The
  repository shows otherwise: lane L70 (VALIDATE) independently reviewed this exact
  landing (`independent-review-l70-receipt-20261211.md`), verdict SOUND on all four
  questions plus a PASS test replay (42 passed, exit 0) and two mutation probes.
  L70's one minor unpinned item (non-dict `observed` branch of
  `project_disclosure_binding`, module lines 319-322) was addressed by lane L74 at
  `cd02c16d` (+3 oracle-pinning tests, module byte-unmodified).
- L118 is therefore a second independent verification pass of the same receipt;
  it neither supersedes nor re-opens L70's receipt. The L64 receipt's own
  disclaimer ("single-agent lane; no independent-agent review claimed") was accurate
  at landing time and is not contradicted by anything in it.

== Q1 — Claim-backing table ==
Verdict per claim: SUPPORTED (verified against cited evidence/repo) | ADVISORY
(consistent but not fully evidenced) | UNSUPPORTED (none found).

| # | Claim (receipt location) | Verification | Verdict |
|---|---|---|---|
| 1 | Original dispatch pin 838163b8 verified at lane start; re-pin 147923668 after concurrent landings; resolver + local-journey seam unmodified between pins (L9-16) | Both commits exist; `git diff --stat 838163b8..147923668 -- <both files>` EMPTY; re-pin is ancestor of landing | SUPPORTED |
| 2 | Spec basis: DEPLOYMENT-SPEC lines 69-71 (loopback no-routine-login mode, origin/CSRF boundary, malicious-website/LAN/remote denial, no login-free remote admin, Expert toggle grants no privileges), line 108 (ND-01 "no unintended login removal"), line 111 (ND-04 row), line 118 (actual task flows vs static screenshots); CURRENT-STATUS 21-22; deployment-profiles-v1 target_access declaration-only (L20-32) | All quotes verified verbatim at the cited lines (see pins-l118.txt "Spec/cross-reference verifications") | SUPPORTED |
| 3 | Scope ranked #3 runnable per L59 §3 item 3, §1 ND-04 row, §2 first row (L20-22) | L59 line 44 (item 3), line 19 (§1 ND-04 PARTIAL row), line 32 (§2 first row GAP-WORK "design/test slice runnable; live switch gated") | SUPPORTED |
| 4 | Delivered files exactly: module, test suite, receipt, evidence dir (7 files) (L34-41) | `git show --stat 3f4c643b`: exactly 10 files, 2013 insertions, 0 deletions; all 7 evidence files present at HEAD | SUPPORTED |
| 5 | Module: contract nexus.no-login-posture/1; precondition matrix; denial-only negatives; Simple/Expert binding; combined transition; fail-closed; nine flags hardcoded False; live_posture_changed/transition_authorized False in every result; fixed vocabulary (L38) | Code at HEAD (byte-identical to landing): CONTRACT line 42; four functions 228/277/308/351; FLAGS 92-102 emitted False via _base_result 132; invariants 129-130; bounded CODES 71-89; OUTCOMES 66-67 (no gate_not_required); _pair_fields None-for-unsupported 136-141 | SUPPORTED |
| 6 | Test suite 42 tests, split 14/3/8/6/4/4/3 (L39) | Landing blob: 42 `def test_`; per-section counts 14/3/8/6/4/4/3 re-derived from landed line ranges — exact match | SUPPORTED |
| 7 | Run 1: 42 passed, exit 0, guard lines, empty blocked events (L65-67) | test-no-login-posture.txt: guard line verbatim, 42 dots, "42 passed in 0.08s", "Offline guard blocked events: []" | SUPPORTED (exit-0 not explicit — A-2) |
| 8 | Post-first-run correction (a): expert-without-explicit-request fixed in MODULE to match nexus.local-journey/1 simple-default fallback; oracle unchanged (L68-71) | Module lines 339-345 implement the fallback with comment citing local-journey semantics; L70 independently verified alignment | SUPPORTED |
| 9 | Post-first-run correction (b): duplicate test name silently collected 41 of 42; precondition copy renamed test_declared_non_loopback_binding_denied, no assertion change; final 42/42 (L71-75) | Landing blob shows both names distinctly at lines 134 (precondition sec) / 257 (negative sec); mirror-parity records pre-rename vs post-rename hashes. The first-run event itself has no preserved artifact; mechanism (def shadowing) standard | SUPPORTED-post-state; event ADVISORY (A-1) |
| 10 | Run 2: local-journey regression 30 passed, exit 0, guard empty — matches landed 30-test receipt (L76-77) | test-regression-nd04-local-journey.txt: "30 passed in 0.05s", guard lines; suite file unchanged since landing, 30 defs at HEAD | SUPPORTED |
| 11 | Run 3: ND-01 suites 77 passed (49 preflight + 28 package), matches ND-01 receipt 60-baseline->77-after (L78-81) | test-regression-nd01-profiles.txt: "77 passed in 0.66s", guards; deployment-profiles-v1.md line 86 records baseline60/after77 | Combined run SUPPORTED; 49/28 split ADVISORY (A-3, no separate artifact; arithmetic 49+28=77 holds) |
| 12 | All three runs carried the pytest-asyncio fixture-scope deprecation warning (L83-84) | Warning block present in all three evidence outputs | SUPPORTED |
| 13 | Resolver consumed exactly as lifecycle/bootstrap do; resolver NOT edited; STOP not triggered; protected files untouched (L49-58) | Identical import lines (lifecycle:18, bootstrap:16, module:39); resolver absent from landing commit scope; landing commit touches only the 10 new files | SUPPORTED |
| 14 | Location/mirror decision: scripts/ per seam pattern; nexus/ mirrors src/nexus packages only; no mirror counterpart required (L43-47) | nexus/scripts absent; 0 *no_login* files under nexus/ and src/nexus/; no nexus/ counterparts for the four sibling seams; recorded SHA-256s verify exactly (module at HEAD; test at landing blob) | SUPPORTED |
| 15 | Non-claims: no auth switch, no H4 closure, gates G06/G07/G09/G13/G14 PENDING_AUTHORIZATION, no task-flow qualification, register untouched, single-agent (L86-98) | Module enforces all invariants (Q2/Q3 below); register unchanged landing->HEAD; landing scope contains no register/status/server files | SUPPORTED |
| 16 | No credential literals: canaries only, identical canary set to landed ND-04 fixture suite (L99-102) | Scan CLEAN (credential-scan-l118.txt); nine CANARY_* tokens identical across both suites (case-sensitive) | SUPPORTED; precision footnote A-4 (local-journey additionally carries one lowercase marker canary_never_echoed absent from the new suite; the receipt's parenthetical describes the CANARY_* family, which is exact) |
| 17 | Next frontier defers real transition to qualified runs (H4/G06/G07/G09/G13/G14); resolver must not be flipped (L104-111) | Consistent with module REMAINING_OBLIGATIONS (110-116) and deployment-profiles-v1 line 74 | SUPPORTED |

Advisories: A-1 (first-run 41/42 event not preserved), A-2 (exit-0 not explicitly
recorded in the three outputs), A-3 (49/28 split unevidenced), A-4 (canary-set
precision footnote). No UNSUPPORTED substantive claim.

== Q2 — Source verification at HEAD (read-only) ==
Verdict: SOUND. Module at HEAD is byte-identical to the landing blob (empty git log
for the path since 3f4c643b; SHA-256 385135D4...FDDF8B5D7 matches the value recorded
in mirror-parity-check.txt). Every contract element described in the receipt exists
in code as stated:
- functions: evaluate_preconditions (228), evaluate_access_attempt (277),
  project_disclosure_binding (308), project_no_login_transition (351);
- unsupported pair -> BLOCKED unsupported_profile_or_invocation (243-246);
- resolver gate: CONTRACT_ONLY + target_access qualified_single_owner_loopback +
  local_no_login in required_gates, else PROTECTED_PATH_GATE_REQUIRED (249-258) —
  server pairs never drop the protected account gate;
- declared-field checks with fixed denial codes and first-denial-in-CHECKS-order
  determinism (144-225);
- denial-only negatives: cross_origin_denied / non_loopback_binding_denied /
  remote_origin_denied / invalid_input, NOT_NEGATIVE_CASE for qualified same-origin
  (287-305); no grant path exists; gate_not_required is not in OUTCOMES (66-67);
- disclosure binding: simple default, expert only on explicit_request is True,
  privileges_granted hardcoded False on every path (308-348), expert-without-request
  falls back to simple_default (339-345);
- combined projection: preconditions + four NEGATIVE_CASES denied_by_contract +
  disclosure, invariants from _base_result (351-372).
Drift recording (not fixed): the only post-landing seam change is L74's additive
test section 8 (42->45; module untouched). local-journey suite and resolver
unchanged. No source edit was made by this lane.

== Q3 — No-closure framing ==
Verdict: SOUND. The receipt claims no register change, no gate closure (H4 included)
and no acceptance by inference:
- Explicit non-claims block (L86-98) matches the code's enforced invariants;
- H4/G06/G07/G09/G13/G14 remain PENDING_AUTHORIZATION in module vocabulary (104-107);
- UX-ACCEPTANCE-REGISTER-v1.json: absent from the landing commit scope AND unchanged
  landing->HEAD (empty git log for the path since 3f4c643b);
- no live auth/route/session-gate change anywhere in the commit scope;
- the receipt defers the real transition, browser/task-flow and reboot qualification
  to qualified runs (L104-111).
This lane likewise claims no closure: no register edit, no gate advancement, no
acceptance — findings are advisory to the orchestrator only.

== Q4 — Hygiene + custody ==
Verdict: SOUND. Details in pins-l118.txt and credential-scan-l118.txt:
- Credential scan CLEAN: 14 credential-shaped hits across receipt+evidence, all
  classified prose (spec paraphrases, module-docstring "credential-bearing URLs",
  the receipt's own "No credential literals" line) or disclosed CANARY_* fixture
  markers on @example.invalid (known false-positive classes; no credential literal
  echoed by this lane). Test-output files: 0 hits. Corroborates L70's independent
  CLEAN scan of the same artifacts.
- Byte-identity landing->HEAD: `git diff --stat` and `git log` for the receipt and
  evidence dir are both EMPTY — all 8 artifacts byte-identical since landing.
- Custody chain: evidence diff index hashes (bb2d0747 / 01cb0ce1) match the landing
  blob ids exactly; both SHA-256 values recorded in mirror-parity-check.txt verify
  exactly (module at HEAD; test against the landing blob, extracted binary-safe).
- Boundary: this lane wrote exactly the receipt + this evidence dir; no other path
  touched; no commits/pushes; no docker/network/test-runs/worktrees; the
  nexus-preview container (port 8765) was not contacted. Pre-existing untracked
  L113/L114 artifacts observed via git status only, not touched.

== Non-claims ==
- Single-reviewer audit at pinned HEAD; no full-suite replay (no tests run).
- No register change; no H4/Q-closure; no gate advancement.
- No live/deployment/native-method authority exercised or implied.
- Findings advisory to the orchestrator; they do not certify future branch commits.