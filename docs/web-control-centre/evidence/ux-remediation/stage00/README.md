# Stage 00 — installed UX baseline (in progress)

Owner: UX implementation line, `work/ux-remediation-v1`, starting at
`1becb49c2b5b1259266e09a5772b172968476526`. No production file changed.
Coordinator owns exact raw-Git frozen full regression, authority readback,
integration, commit and publication. This line has made no Git staging/commit.

## Actual execution

- Python 3.12.10; isolated environment
  `G:/NexusQualification/ux-runtime/venv`. Runtime/test dependencies match the
  existing supported environment; added build-only setuptools 84.2.1 / wheel
  0.48.0. All new state, profiles, cache and browser data stay under
  `G:/NexusQualification/ux-runtime`. No operator state or VPN is used.
- `safe_pytest.py --check-guard`: PASS. Application bind/connect/DNS/process
  blocked; asyncio internal socketpair permitted. Not an OS sandbox.
- Before-change five-file targeted population: **170 passed**,
  zero guard events, 15.17 seconds. Exact command: isolated Python `-P
  scripts/safe_pytest.py tests/test_management_visual_contract.py
  tests/test_management_server.py tests/test_management_service_control_http.py
  tests/test_service_diagnostics.py tests/test_service_diagnostics_review.py
  -o addopts= -q -ra --tb=short`. See `targeted-before.log`.
- `management_control_browser.py --installed <baseline>/installed --browser
  "C:/Program Files/Google/Chrome/Application/chrome.exe"`: all existing named
  scenarios passed; `control-before.json`. Includes actual server plan/action,
  cancellation/focus, uncertain outcomes, expiry and retained cleanup despite
  corrupt/unavailable desired configuration. Adapter/qualification synthetic.
- `management_diagnostics_browser.py` with same installed/browser arguments:
  all existing named scenarios passed; `diagnostics-before.json`. Actual
  observer/HTTP/UI; request execution/admission synthetic.
- `management_ux_projection_browser.py` with same arguments:
  four negative counterexample assertions **false**, three preservation
  assertions true; `counterexamples-before/counterexamples.json`. This is
  retained negative evidence, NOT passing stage 01 acceptance. Nine rendered
  states at 360×800, 768×1024, 1440×900 (18 PNGs), DOM/layout/focus, fixture
  configuration and runtime mutation records are retained. Zero runtime
  mutations; original selected ID and dirty port retained.

## Custody and limits

`custody-working-bytes.json` verifies all **91** source/root-mirror/wheel/installed
file pairs exactly, four canonical design assets exactly, all dependency
versions, and developer-wheel SHA-256
`5c9b11f72aeb6489677a463d19c3b9245487a6efe4b30029acc020f790455631`.
These are actual working-checkout bytes (Windows CRLF where present), **not**
the old raw-LF frozen wheel. Coordinator detected newline-only archive drift
and is replaying an exact raw-Git LF baseline; do not adopt the first full-suite
result as raw-byte qualification. No historical result is substituted for replay.
Initial build with the F: environment failed (setuptools absent); isolated
environment resolved that without global installation. Initial new browser
counterexample harness failed before scenarios because CDP evaluation used
top-level `await`; corrected to an async IIFE, then executed successfully.

Only allowlisted reports, screenshots and layout derivatives belong here.
Private ephemeral state, keys, tokens, profiles and raw logs remain outside Git.
No ordinary host installer, real 200% zoom, complete accessibility, human trial,
Linux installation, release, VPN operation or service readiness is qualified.

## Finding dispositions, preserved independently

| Finding | Stage-00 disposition / evidence |
| --- | --- |
| UX01 | REPRODUCED: visible revision/admission ledger in actual screenshots; reused-port counterexample falsely attaches prior service success. |
| UX02 | OBSERVED source and actual inventory-outage editor render: inline editor competes with overview; focused/resumable workflow not changed. |
| UX03 | REPRODUCED: failed inventory refresh leaves old selection and Save enabled; full groups remain expanded in actual editor. Later grouping/selected-hidden cases HOLD. |
| UX04 | OBSERVED source: stale-draft blocker still says Cancel/reopen and close discards draft. Two-client reconciliation replay HOLD for stage 05. |
| UX05 | REPRODUCED actual DOM: Stop/Reconnect blocker only in title, no accessible description. Existing valid retained Stop tests pass. |
| UX06 | OBSERVED source and actual full editor screenshots: library/account forms remain on Control. Contextual roundtrip/batch acceptance HOLD. |
| UX07 | REPRODUCED by existing actual installed diagnostic replay: sample/incident lists, fresh/stale/unknown semantics. Concise diagnostic composition not implemented. |
| UX08 | OBSERVED source: explicit unavailable logs; no fake log stream. Full logging remains HOLD. |
| UX09 | OBSERVED installed login uses private token-file flow. Ordinary installation/reissue/platform journey HOLD; Docker line independently owned. |
| UX10 | OBSERVED source; current archive review/recovery UI unchanged. Fresh 15-case archive replay pending; prior report not adopted as current pass. |
| UX11 | OBSERVED source: proposed stable ID and saved-config-only port suggestion. No display-name schema or OS port-availability claim added. |

## Role and authority boundary

Recovered and read exact private v0.3 directive, SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`,
sections 1–14.4 only. Coordinator's separate authority line owns remote
verification and native-original recovery. Native G00/full G17 remain HOLD.
Actual substitute: bounded structured-English dependency/contract review,
NO_CHANGE comparison and executable counterexamples; no certified native-method
execution claimed. Product/UX/architecture/reviewer perspectives here are
sequential single-agent work, not independent UX review.

B00 remains HOLD pending coordinator's exact-LF full baseline. B01 is scoped
reproduction, not all UX closure. S01–S07 remain open until repaired and tested.
No stage 02–09 implementation started. G16 publication belongs to coordinator.

## Follow-up — exact baseline and dependency handoff

The preceding paragraph records the initial state, not the final disposition.
Coordinator subsequently completed exact raw-LF replay: 201 input hashes match,
1866 passed, sole known Windows failure, 5 skipped, 4 deselected, zero guard
events. Recovery source publication:
`de5caeda6cdd8ac5e2f408fc2777d31929b96748`.
`custody-raw-lf.json` independently verifies this line's 91 raw-LF
source/mirror/wheel/installed pairs. `raw-projection-before`,
`raw-action-before` and `raw-empty-before` retain actual installed paired
counterexamples; `task-trace-before.json` retains actual scripted trace.

B00/B01 now have PASS_SCOPED execution records for the stated recovered and
classified scope; native authority and product/platform/human acceptance remain
separate holds. Stage 01's candidate and case-level results are recorded in
[the scoped receipt](../stage01/README.md), pending independent review and
coordinator source publication. This does not close later critical workflows.
