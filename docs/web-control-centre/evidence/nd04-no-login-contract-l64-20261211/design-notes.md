# ND-04 no-login-mode contract slice — design notes (lane L64, BUILD)

Date: 2026-12-11. Branch `feature/web-control-centre-v01`.
HEAD pin at lane start (original dispatch): `838163b8acb202c1c3b419b25ae88315a0ee015c`.
HEAD re-pin after concurrent-lane landings and session restart (this continuation):
`147923668f9ca32c94112780d7dec3f6349b0c1b`. The frozen resolver
(`scripts/management_deployment_preflight.py`) and the ND-04 fixture seam
(`scripts/management_local_journey.py`) were verified unmodified in the working
tree at the re-pin; both reads used for design remain valid.

## Spec basis (DEPLOYMENT-SPECIFICATION.md)

- Lines 69-71 (§0 local journey): the qualified single-owner loopback mode opens
  the default web interface without routine account selection, password entry or
  bootstrap-token retrieval; host ownership + loopback/origin/CSRF protection are
  the access boundary; unauthorized LAN/remote and cross-origin requests
  (including malicious websites accessing localhost) must be denied; no
  login-free remote admin; Simple/Expert changes disclosure only, never OS
  privilege or destructive-operation permission ("An Expert toggle alone grants
  neither system privileges nor permission for destructive operations").
- Line 108 (ND-01 gate): "no unintended login removal" — flipping auth is a
  protected change requiring explicit qualification, never by inference.
- Line 111 (ND-04 row): trusted-profile loopback page with no routine account
  gate, Simple/Expert guarded interactions, stable local launch/startup;
  negative remote/origin tests; unchanged protected server path.
- CURRENT-STATUS.md lines 21-22: "Target local no-login is not a current auth
  switch; launch/migration/auth change/readiness/verified routing remain denied."
- L59 reconciliation §2 first row + §3 item 3: this slice is the ranked-runnable
  GAP-WORK advance — design/test only, live switch gated.

## Vocabulary established from existing seams (read-only consumption)

- Frozen ND-01 resolver `deployment_profile_contract(profile, invocation)`:
  pairs `("LOCAL-DOCKER","local")`, `("DIRECT-SERVER","direct")`,
  `("DIRECT-SERVER","ssh")`; local target_access
  `qualified_single_owner_loopback` with `local_no_login` in required_gates;
  all authority flags False; `CONTRACT_ONLY` / `BLOCKED` outcomes. Consumed
  READ-ONLY via `from scripts.management_deployment_preflight import
  deployment_profile_contract` — the exact pattern used by
  `management_deployment_lifecycle.py` and `management_bootstrap_journey.py`.
  The resolver was NOT edited; realizing the slice required no resolver change.
- ND-04 fixture seam `nexus.local-journey/1` (`management_local_journey.py`):
  trusted-local pair, gate/disclosure/startup projections, fixed-vocabulary
  echoing (arbitrary caller strings -> None), hostile-canary sanitization,
  all-False flags, PENDING_AUTHORIZATION. This slice aligns with and does not
  duplicate that seam: it projects the PROTECTED TRANSITION contract, not the
  live gate decision.

## New module: `scripts/management_no_login_posture.py`

Contract id `nexus.no-login-posture/1`. Pure evaluator; no host inspection, no
process/socket/file/state/env access; deterministic; inputs never mutated;
caller values never echoed (fixed vocabulary only).

Functions:

1. `evaluate_preconditions(profile, invocation, declared)` — precondition
   matrix over a fixture declaration (NOT a host observation):
   - unsupported pair -> BLOCKED `unsupported_profile_or_invocation` (profile/
     invocation echoed only as known tokens, else None);
   - frozen resolver must resolve CONTRACT_ONLY with
     `target_access == "qualified_single_owner_loopback"` and `local_no_login`
     in required_gates; otherwise PROTECTED_PATH_GATE_REQUIRED (server pairs:
     the protected account gate always stays — spec line 69/111);
   - declared fields: `binding` (class in {loopback_only, non_loopback,
     unknown} + strict-bool `verified`), `single_owner` (strict True),
     `origin_protection` (host/origin/csrf all strict True),
     `trusted_profile_declaration` (vocabulary `trusted_single_owner_loopback`).
     Missing/non-bool/ambiguous -> BLOCKED `invalid_declaration`; denied items
     carry fixed codes (`binding_not_loopback_only`,
     `loopback_binding_not_verified`, `single_owner_not_declared`,
     `origin_protection_not_declared`, `trusted_profile_declaration_mismatch`);
     first denial in fixed CHECKS order determines the code (deterministic).
   - full satisfaction -> `PRECONDITIONS_PROJECTED` — a fixture projection
     only; readiness/realization/transition/auth-change flags all remain False.
2. `evaluate_access_attempt(observed)` — negative remote/origin evaluator
   (denial-only; never grants gate authority, never emits gate_not_required):
   cross-origin -> `cross_origin_denied`; non-loopback/unknown binding ->
   `non_loopback_binding_denied`; remote, unknown or ambiguous loopback
   claims -> `remote_origin_denied`; malformed input -> `invalid_input`;
   qualified loopback same-origin attempt -> `NOT_NEGATIVE_CASE` (deferred to
   the existing gate-decision seam).
3. `project_disclosure_binding(observed)` — Simple/Expert binding expectations:
   simple default; expert only on explicit request (`expert_disclosure_eligible`);
   `privileges_granted` hardcoded False in every projection (spec line 71);
   expert-without-explicit-request falls back to simple_default (aligned with
   `nexus.local-journey/1`); unknown/missing modes fail closed to simple.
4. `project_no_login_transition(profile, invocation, declared)` — combined
   projection: preconditions + fixed negative matrix (all four NEGATIVE_CASES
   `denied_by_contract`) + disclosure binding, with invariants
   `live_posture_changed: False`, `transition_authorized: False`,
   `remaining_obligations` always listing the five open obligations
   (explicit qualification authorization, actual browser/task flow, negative
   remote/origin exposure, host reboot/stable launch, unchanged protected
   server path).

Every result carries: contract id, `host_qualification: PENDING_AUTHORIZATION`,
`pending_gates: (G06, G07, G09, G13, G14)`, and nine all-False flags
(no_login_ready, realized, transition_authorized,
authentication_change_authorized, browser_flow_qualified,
live_loopback_qualified, host_reboot_qualified, deployment_authorized,
live_change_authorized).

## Oracle: `tests/test_management_no_login_posture.py` (42 tests)

Written oracle-first in the established fixture pattern (frozen docstring,
hostile canaries, `_assert_no_canaries`, determinism/non-mutation, vocabulary
bounds). Areas: precondition matrix (14), protected server path (3), negative
remote/origin cases (8), Simple/Expert binding (6), combined transition (4),
adversarial sanitization (4), vocabulary/authority/determinism (3).

Two post-first-run corrections, both recorded honestly:
1. One oracle-vs-module mismatch (expert-without-explicit-request posture) was
   fixed IN THE MODULE (not the oracle) to match the frozen
   `nexus.local-journey/1` fallback semantics.
2. A duplicate test-function name (`test_non_loopback_binding_denied` defined
   in both the precondition and negative sections) caused the first run to
   silently collect 41 of 42 defined tests; the precondition-section copy was
   renamed `test_declared_non_loopback_binding_denied` (no assertion change).
   Final run: 42 passed, exit 0. The oracle content itself was unchanged after
   the first execution apart from the rename.

## Location and mirror decision

Module placed under `scripts/` — the campaign's seam pattern for pure
fixture-only contract modules (`management_deployment_preflight.py`,
`management_local_journey.py`, `management_deployment_lifecycle.py`,
`management_bootstrap_journey.py`, `management_topology_preflight.py`): none
has a `nexus/` mirror, because `nexus/` mirrors `src/nexus` packages only
(verified: no `nexus/scripts` directory; no `*no_login*` files anywhere under
`nexus/` or `src/nexus/`). No `src/nexus` files were added, so no mirror
counterpart obligation arises. See mirror-parity-check.txt in this evidence dir.

## STOP-rule compliance

- No live auth posture change: no route, session-gate, server.py or index.html
  edit (server.py/index.html/status_projection/lifecycle-contract/
  topology-preflight untouched this cycle).
- Frozen resolver consumed read-only; no resolver edit was needed — the STOP
  rule was never triggered.
- All readiness/realization flags false; fail-closed everywhere; no inference
  of acceptance.