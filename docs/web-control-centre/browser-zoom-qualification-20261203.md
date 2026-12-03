# Real browser zoom — bounded validation capacity

This increment resolves a repeated validation gap, not a cosmetic redesign or
UX stage closure. The mandatory plan requires actual browser 200% zoom;
half-width/device-scale and CSS-zoom proxies do not satisfy that obligation.
The existing application, visual identity, state and authentication are unchanged.

## Runnable capacity and actual result

[`scripts/management_browser_zoom.py`](../../scripts/management_browser_zoom.py)
creates two fresh owned Chromium profiles. Chromium's default-partition zoom
preference is `partition.default_zoom_level = {"x": log(factor)/log(1.2)}`.
The default partition key is `x` plus the hex encoding of the empty relative path.
This behavior was checked against Chromium's
`chrome/browser/ui/zoom/chrome_zoom_level_prefs.cc` public source and then tested,
not accepted from documentation alone.

Final reviewed helper SHA-256:
`e2cae7f9b67fa60714c8465df95ee4f9af33295fc66eba733e9b8e2d80ffa373`.
The final actual execution used exactly those unchanged bytes and the installed
raw-Git Docker image
`sha256:c717a4caa281974c6363e74dd7578c957e9b128b1ac00ad1e0b911664cf4b5c1`,
qualified from `d93fd7dd56b82c2c13d4f9f493ecc65d4aeec707`.

| Measured fact | 100% | 200% |
| --- | --- | --- |
| Physical outer window | 1440 × 900 | 1440 × 900 |
| CSS viewport | 1424 × 805 | 712 × 402 |
| Device pixel ratio | 1 | 2 |
| Visual viewport scale | 1 | 1 |
| Computed root/body CSS zoom | 1 / 1 | 1 / 1 |

**PASS_SCOPED:** four actual authenticated Control/Status viewport captures;
no CSS/device/pinch emulation commands; zero blocked application requests or
Python guard events. Both profiles independently pass the negative page-network
control: exactly one intercepted forbidden-origin navigation and
`net::ERR_BLOCKED_BY_CLIENT`. The oracle checks the actual recorded method trace
**before** accepting the run.

The returned installed app.js SHA-256 is
`927f954a6b3067129050835c7da75f79aee5ae146f41ef97d4db4d18028c02ce`,
matching the raw-Git application baseline. The page uses synthetic saved desired
state, not a live VPN, active listener or invented health fixture.

Evidence:
[final report](evidence/browser-zoom/final-report.json),
[execution identity](evidence/browser-zoom/final-execution-identity.json),
[source inputs](evidence/browser-zoom/source-inputs.json),
[200% Control](evidence/browser-zoom/200-percent-control.png),
[200% Status](evidence/browser-zoom/200-percent-status.png).
Exact consumed helper bytes are distinguished from Windows CRLF checkout variants;
the new zoom source itself is LF and matches the reviewed/executed hash.

## Failures retained and originating layers

- **Ignored preference:** a scalar `default_zoom_level` was ignored by Chromium:
  both requested factors measured DPR 1 and the same viewport. The
  [negative measurement](evidence/browser-zoom/ignored-scalar-preference-before.json)
  is retained. The oracle rejects this, rather than calling a requested setting
  an observed zoom result.
- **Wrong negative-control layer:** cross-origin page `fetch` was blocked first
  by the unchanged application CSP `connect-src 'self'`. It therefore could not
  prove the CDP interceptor ran. The
  [failed source](evidence/browser-zoom/guard-negative-before.py.txt) and
  [failed run](evidence/browser-zoom/guard-negative-before.json) remain.
  A [diagnostic trace](evidence/browser-zoom/csp-versus-cdp-diagnostic.json)
  separately observed fetch rejection without the forbidden-origin interception,
  then an intercepted top-level navigation with the exact blocked-client error.
  The corrected test exercises the intended layer; neither CSP nor the required
  block count was weakened.
- **Independent review:** four unchanged executable counterexamples exposed
  Boolean visual-scale acceptance, missing kill/bounded-wait fallback after owned
  browser termination timeout, and passing an empty method trace to the oracle
  before final report assembly. The
  [pre-fix source](evidence/browser-zoom/review-before.py.txt) and original failures
  remain. All three mechanisms were corrected. The independent reviewer replayed
  **43/43 offline cases**, zero blocked events, without changing its assertions:
  [review and appended correction results](evidence/ux-remediation/zoom-independent-review.json).
  Its process/browser operations are strict mocks, not independent real-browser
  execution. The coordinator then replayed the exact final source on the actual
  installed application.
- **Earlier CDP/readiness limits:** an initial intercepted navigation timed out;
  a later bounded diagnostic completed. No application defect is inferred from
  that first timeout. A short fixed-count raw-container readiness window also
  elapsed before browser launch. Later explicit internal/host probes observed
  HTTP 200; final execution began from that observed ready state without another
  restart. Startup timing and complete installer recovery remain unqualified.

## Reproduction and protected boundaries

Use the supported interpreter and installed Chromium, a separately owned
management-only instance, its private one-use token file, and a new stage under
the child environment's `LOCALAPPDATA/Temp/opencode`. Keep state/browser profiles
and temporary data on the authorized G: drive in this Windows qualification.

```text
python -P scripts/safe_pytest.py tests/test_management_browser_zoom.py tests/test_management_browser_zoom_review.py tests/test_management_browser_smoke.py -o addopts= -q -ra --tb=short -p no:cacheprovider

python -P scripts/management_browser_zoom.py --url http://127.0.0.1:18766 --token-file PRIVATE_TOKEN_FILE --browser CHROMIUM --stage NEW_APPROVED_STAGE
```

Set `PYTHONPATH` to the reviewed repository root for the standalone developer
runner's `scripts` imports. The real app remains installed separately; it is not
served from this tool's checkout. No runtime dependency or frontend framework is
added. The existing strict Python audit and Fetch page-request allowlists remain;
they are defensive guards, not an OS sandbox.

Only new profiles are created. Existing browser profiles cannot be overwritten.
The token is never put in a URL, screenshot, output or public report. One actual
login issues the session reused in memory for the same instance/operator across
the two owned profiles; capabilities are not exported. Browser processes are
terminated through their exact owned Popen handles with bounded escalation.
There is no save, runtime action, live probe or active VPN request.

**Not qualified:** Q02 as a whole, 320–1920px task coverage, complete keyboard/
screen-reader/contrast behavior, editor and recovery workflows at zoom, ordinary
first-access UI, human usability, OS process-tree cleanup, live routing or full
native methodology. All UX plan stage dependencies and critical cases remain.
G16 requires publication/readback; this tool and four screenshots alone cannot
close any product stage or override G00/full G17 holds.
