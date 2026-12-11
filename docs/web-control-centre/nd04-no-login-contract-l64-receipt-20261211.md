# ND-04 no-login-mode protected-transition contract slice — receipt (lane L64, BUILD)

Receipt: NEXUS-ND04-NO-LOGIN-CONTRACT-L64-20261211-01
Date: 2026-12-11. Branch `feature/web-control-centre-v01`. Orchestrator is sole
committer; this lane committed nothing.

## HEAD pins

- Original dispatch expectation: `838163b8acb202c1c3b419b25ae88315a0ee015c` —
  verified at original lane start (`git rev-parse HEAD`).
- Session restarted after concurrent-lane landings (L61/L62/L63); re-pinned at
  continuation start: **`147923668f9ca32c94112780d7dec3f6349b0c1b`**.
  The frozen resolver `scripts/management_deployment_preflight.py` and the ND-04
  fixture seam `scripts/management_local_journey.py` were verified unmodified
  between the two pins (working tree clean for both paths); the read-only
  consumption basis is unchanged.

## Scope and spec basis

Ranked #3 runnable in `nd-compliance-reconciliation-l59-20261211.md` §3 item 3
(§1 ND-04 row, §2 first row): define and oracle-test the PROTECTED transition
into loopback no-login inside the existing profile vocabulary, WITHOUT changing
live auth. Spec basis: DEPLOYMENT-SPECIFICATION.md lines 69-71 (qualified
single-owner loopback mode without routine account gate; loopback/origin/CSRF
boundary; denied LAN/remote/cross-origin incl. malicious websites; no
login-free remote admin; Expert toggle grants no privileges), line 108 (ND-01
gate: no unintended login removal — auth flip is a protected change, never by
inference), line 111 (ND-04: negative remote/origin tests, unchanged protected
server path). CURRENT-STATUS.md lines 21-22: "Target local no-login is not a
current auth switch". ND-01 basis: `deployment-profiles-v1.md` (resolver
denials stand; installer code must not consume `target_access` as a runtime
auth switch).

## Delivered files (write boundary — exactly these)

| Path | Role |
|---|---|
| `scripts/management_no_login_posture.py` | New pure contract module, `nexus.no-login-posture/1`; precondition matrix, denial-only negative evaluator, Simple/Expert binding, combined transition projection; fail-closed; all nine readiness/realization/authority flags hardcoded False; `live_posture_changed: False` and `transition_authorized: False` in every result; fixed-vocabulary echoing only |
| `tests/test_management_no_login_posture.py` | Oracle-first fixture suite, 42 tests: precondition matrix 14, protected server path 3, negative remote/origin 8, Simple/Expert binding 6, combined transition 4, adversarial sanitization 4, vocabulary/authority/determinism 3 |
| `docs/web-control-centre/nd04-no-login-contract-l64-receipt-20261211.md` | This receipt |
| `docs/web-control-centre/evidence/nd04-no-login-contract-l64-20261211/` | design-notes.md, mirror-parity-check.txt, module.diff.txt, test.diff.txt, three verbatim test outputs |

Location decision: `scripts/` per the campaign seam pattern (ND-01 resolver,
ND-03 lifecycle, ND-04 local journey, bootstrap journey — none mirrored).
`nexus/` mirrors `src/nexus` packages only; no `nexus/scripts` exists; no
`src/nexus` files added, so no mirror counterpart obligation. See
`evidence/.../mirror-parity-check.txt` (SHA-256 recorded, re-verified).

## Read-only resolver consumption / STOP rule

`deployment_profile_contract` is imported and consumed exactly as
`management_deployment_lifecycle.py` and `management_bootstrap_journey.py` do.
The resolver was NOT edited; no STOP-rule trigger occurred. Untouched per
concurrent-lane constraints: `src/nexus/management/server.py`,
`nexus/management/server.py`, `index.html`, status_projection modules,
lifecycle-contract, topology-preflight modules, UX-ACCEPTANCE-REGISTER-v1.json,
CURRENT-STATUS.md, ledger files, other lanes' receipts/evidence. No docker.
Live auth posture untouched: no route change, no session-gate change.

## Test results (exact harness, verbatim guard lines)

Harness (PowerShell, repo root; never bare pytest):
`$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <nodeid>`

1. New suite `tests/test_management_no_login_posture.py`: **42 passed**, exit 0.
   Guard lines: `Packaged imports: <repo>/src/nexus; offline guard active` /
   `Offline guard blocked events: []`. Output: `evidence/.../test-no-login-posture.txt`.
   Post-first-run corrections, recorded honestly: (a) one oracle-vs-module
   mismatch (expert-without-explicit-request posture) fixed in the MODULE to
   match the frozen `nexus.local-journey/1` simple-default fallback semantics,
   oracle unchanged; (b) a duplicate test-function name (`test_non_loopback_
   binding_denied` in both precondition and negative sections) made the first
   run silently collect 41 of 42 defined tests — the precondition copy was
   renamed `test_declared_non_loopback_binding_denied` with no assertion
   change; final collection 42/42 passed.
2. Regression ND-04 fixture suite `tests/test_management_local_journey.py`:
   **30 passed**, exit 0, guard list empty — matches the landed 30-test receipt.
3. Regression ND-01 profile suite `tests/test_management_deployment_preflight.py
   tests/test_linux_server_package.py`: **77 passed**, exit 0, guard list
   empty — matches the ND-01 receipt's 60-baseline→77-after population.
   (Preflight alone: 49 passed; package alone: 28 passed.)

All three runs carried the retained pytest-asyncio fixture-scope deprecation
warning (known, unchanged).

## Non-claims (explicit)

- NO auth switch: live posture untouched; this seam projects the protected
  transition contract only. `no_login_ready`, `realized`,
  `transition_authorized`, `authentication_change_authorized` are hardcoded
  False; the transition remains gated on explicit qualification (spec line 108).
- NO H4 closure; no host-reboot, live-loopback, browser or task-flow
  qualification (G06/G07/G09/G13/G14 remain PENDING_AUTHORIZATION).
- NO Simple/Expert task-flow qualification claimed — line 118 flow comparison
  (actual task flows, not static screenshots) is deferred to qualified runs;
  this slice projects binding expectations only.
- UX-ACCEPTANCE-REGISTER-v1.json untouched; no register upgrade implied.
- Single-agent lane; no independent-agent review claimed.
- No credential literals: fixture canaries only (`CANARY_CREDENTIAL_...
  @example.invalid` and peers, identical canary set to the landed ND-04
  fixture suite); scan of both delivered files found prose references and
  canaries only.

## Next frontier

Qualified runs own the actual transition: authorized browser flow under the
trusted loopback posture, negative remote/origin exposure tests, host reboot
and stable-launch observation, and unchanged protected server path (H4/G06/
G07/G09/G13/G14). The ND-01 resolver must not be flipped to a runtime auth
switch by any consumer; installer/adapter code continues to treat
`target_access` as declaration only.