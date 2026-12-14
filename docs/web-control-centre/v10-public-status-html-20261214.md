# V10 public /status HTML representation slice — receipt (2026-12-14)

Status: DONE (bounded backend slice). No commit, no push, no deploy, no live
operation. Feature branch `feature/web-control-centre-v01` at HEAD
`a82ea00f2e264341ce301c0b79d630c439b669b0` (unchanged; work remains in the
working tree per directive).

## Scope and authority

Content-negotiated HTML rendering on the existing public `/status` route,
parallel to the V10 shell worker that owns static assets. Allowed edits only:
`src/nexus/management/server.py` (+ byte-identical `nexus/management/server.py`
mirror), new `tests/test_public_status_html.py`, this receipt and its evidence
directory. Static assets, the projection module, pyproject, other tests, pins
and STATUS documents were NOT touched. Pre-existing dirty files
(`nexus_debug.log`, `nexus_info.log`, other workers' untracked native-replace /
state-backup / v10-interface artifacts) were left untouched.

## Changed files and hashes

| File | SHA-256 (Get-FileHash) | git blob (hash-object) |
|---|---|---|
| `src/nexus/management/server.py` | `9BFC4F12A39B40A79C05995BD0E9491530DA67986A74DB2F4A99E9F88E6C3DAF` | `795889ab33f98216415d64a4c21e3ecab1d630ce` |
| `nexus/management/server.py` (mirror) | identical to src | identical to src |
| `tests/test_public_status_html.py` (new) | `7CF65EC2ECA3D2B3C7366223D270BE8CA2F661D495F00588107BB21E217DF2EC` | untracked (not staged) |

- Pre-edit server.py git blob (both copies): `18d7844532dc678c7e6c5853dcfa7cae5d43d2d5`.
- Combined diff of both server.py copies (git diff | hash-object): `78e3542e32fa0899c115bb91565e362c6390ae06`.
- Diff shape: 3 hunks per file — imports (`timezone`, `html.escape`), the
  negotiation/renderer block after `ASSETS`, and the `status` handler body
  (~line 873). 313 insertions per file; 0 deletions outside the handler body.
  Route registration `app.router.add_get("/status", status)` unchanged
  (asserted by tests). Mirror parity asserted byte-for-byte by tests.

## Negotiation semantics (final, tested)

- Default JSON: absent/empty Accept, `*/*`, `application/json`, malformed or
  oversized headers (>8192 chars, `MAX_ACCEPT_CHARS`), >32 ranges
  (`MAX_ACCEPT_RANGES`), `application/xhtml+xml` alone (no XML output),
  `text/html;q=0`, any strictly-parsing failure (empty segment, missing/invalid/
  duplicate/out-of-range q, unknown parameters such as `;charset=`).
- HTML: `text/html` (case-insensitive, exact media-type match only — no
  substring selection) with positive q, not outweighed by an explicit
  `application/json` (listed JSON without q means q=1.0; an UNLISTED JSON is
  not explicit, so `text/html;q=0.5` alone selects HTML). Equal q → HTML.
- Both representations: `Vary: Accept`, existing no-store/CSP/nosniff/frame/
  referrer posture unchanged; no session lookup, no store/probe/config access;
  query params still 400; POST still 403/405; HEAD serves the negotiated
  content type via the existing GET route.
- JSON body bytes unchanged for every JSON-selecting Accept (frozen
  `EXPECTED_STATUS` oracle + byte-equality across Accept variants, tested).

## HTML rendering contract

Pure escaped server-side rendering (`render_public_status_html`, in server.py,
no new module) of exactly one `project_public_status` call per request. Zero
JS, zero inline CSS, zero inline event attributes; links only the existing
`/tokens.css`, `/components.css`, `/style.css`, `/nexus-mark.svg`. Native
`<details>/<summary>` disclosures; `role="status"` hero; skip link; landmarks.
Truthfulness rules enforced by tests: overall always unknown; management =
serving process only (never VPN health); DNS unknown/unconfigured; incidents
current unknown; previous `request_issue_observed` rendered as a passive
request issue explicitly NOT a confirmed outage with no cause/duration;
valid UTC minute-only timestamp formatting (int, 0..10^12, minute-aligned,
datetime-range guarded) with explicit "Observation time unavailable"
fallback. Forbidden preview/demo content (ps-demo, waveforms, fictional
services A/B/C, static dates, latencies, select controls) asserted absent.
Unexpected payload values pass through closed vocabularies or escaping; no
free text can be echoed (hostile-payload test).

## Public CSS class contract (for the V10 styling packet)

Classes emitted (extracted from a real render): `ps10` (body), `ps-skip`,
`ps-nav`, `ps-wrap`, `ps-brand`, `ps-mark`, `ps-brand-status`, `ps-admin`,
`ps-main`, `ps-intro`, `ps-snapshot`, `ps-hero`, `ps-hero-icon`,
`ps-hero-content`, `ps-overview`, `ps-count`, `ps-dot`, `ps-section`,
`ps-heading`, `ps-components`, `ps-component` (on `<details>`),
`ps-comp-name`, `ps-state`, `ps-chevron`, `ps-expanded`, `ps-disclaimer`,
`ps-history`, `ps-incident`, `ps-incident-head`, `ps-footer`, plus bare
semantic tone classes `ok`, `warn`, `bad`, `maintenance`, `unknown` applied
alongside `ps-state` / `ps-count` / `ps-hero` depending on projected state.
IDs: `ps10Main`, `ps10Components`, `ps10Incidents`. ARIA: `aria-live`,
`aria-labelledby`, `aria-hidden`, `role="status"`. Excluded preview classes
(not emitted): `ps-demo`, `ps-wave`, `ps-trace`, `ps-trace-caption`, and all
demo/fictional markup.

## Test evidence (docs/web-control-centre/evidence/v10-public-status-html-20261214/)

All runs: system Python 3.12.10, aiohttp 3.14.5, pytest 9.2.0, repo root,
`python -m pytest`, UTF-8 (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`),
in-process aiohttp mocked requests only.

| Run | File | Result |
|---|---|---|
| Baseline (pre-edit, 4 files) | `baseline-before.txt` | **107 passed, 1 warning in 5.75s** |
| New tests, run 1 | `new-tests-first-run.txt` | collection ERROR (test file missing `import pytest`) — raw failure preserved |
| New tests, run 2 | `new-tests-second-run.txt` | 4 failed, 44 passed — raw failures preserved |
| New tests, run 3 | `new-tests-third-run.txt` | 48 passed in 6.81s |
| Final (baseline 4 + new, post-edit) | `final-after.txt` + `final-after-exitcode.txt` | **155 passed, 1 warning in 10.90s**, native exit 0 |

Before/after population: baseline 107 tests (4 files) → final 155 tests
(5 files), net +48 new tests. No baseline test was removed or weakened.

Run-2 failure diagnoses (all fixed before run 3; server semantics changed once):
1. `_accept_prefers_html` treated an absent JSON as q=1.0, refusing
   `text/html;q=0.5` alone. Directive says HTML wins unless an EXPLICIT
   `application/json` outweighs; fixed to `json_q is None or html_q >= json_q`.
2. Three TEST-oracle mistakes (server behavior was correct): the diagnostics-
   failure test compared the fail-closed empty projection (`freshness:
   "unknown"`) against `EXPECTED_STATUS` (`"unavailable"`, which reflects the
   real diagnostics observation) — now compares against
   `empty_public_observation(unknown=True)`; the leak test's API-401 check ran
   with the logged-in session cookie (correctly 200) — now sends no cookie;
   the byte-identity test seeded an observation, so the payload legitimately
   differed from the frozen oracle — seed removed.

Evidence caveats (recorded, not silently repaired):
- `baseline-before.txt` was captured with PowerShell `*>` redirection (UTF-16
  at capture, later converted to UTF-8 byte-content preserving the raw text);
  its native exit code was NOT separately captured — the summary line
  "107 passed, 1 warning" is the recorded result. Shell stderr-wrapping lines
  around the pytest-asyncio deprecation warning are PowerShell artifacts, not
  pytest output.
- `new-tests-first-run.txt` / `new-tests-second-run.txt` likewise converted
  from UTF-16 to UTF-8 after capture; raw failure text preserved verbatim.
- `final-after.txt` was captured with byte-transparent `cmd` redirection and
  the native exit code recorded separately BEFORE any pipeline (`exit=0`).

## Limits and holds (unchanged)

- No DOM engine, browser render, network listener, live VPN, SSH or Docker:
  H9 holds; visual matching of the HTML against the preview remains a held
  qualification for the styling worker; no visual pins refrozen (H12).
- The HTML is a backend contract only: it links canonical assets but the
  ps10 styling itself is owned by the parallel shell worker; today the page
  renders unstyled except for the existing tokens/components CSS.
- JSON representation, route registration, middleware posture, session and
  configuration behavior unchanged; private configuration is never read by
  this slice.
- No commit/push performed; feature-branch working tree only.

---

# Repair addendum (2026-12-14, coordinator review of server.py 130–334)

One bounded repair within the existing allowed scope (server + mirror + new
HTML tests + receipt/evidence). No static assets touched (shell worker owns
them); no acceptance inference; no stage/commit.

## Findings confirmed before repair (read-only probe, recorded)

- Unhashable component name/state/evidence (dict/list) raised
  `TypeError: unhashable type: 'dict'` via `dict.get`/membership.
- An unknown string component name was echoed escaped — escaping treated as
  authorization to publish an arbitrary label.
- The q parser accepted `1e0`, `+1`, `.5`, `0.1234` via Python `float()`
  although the docstring claimed strict malformed → JSON (`1.001` was already
  refused by the range check, but by value, not grammar).
- Duplicate media ranges took first-occurrence silently; contradictory q
  pairs were not treated as malformed.
- Hero sentence "No component availability is currently classified as
  operational or down" contradicted the management operational row/count.

## Repairs applied (server.py, mirror byte-identical)

1. **Closed component allowlist**: only the four fixed names published by
   `project_public_status` (`management`, `routing_ingress`, `routing_egress`,
   `dns`) render. Unknown or non-string `component` entries are ignored
   WITHOUT echoing (no escaped label either). Deterministic duplicate rule:
   first valid occurrence wins, later duplicates of the same name are
   ignored, so overview counts never inflate. No component-publication
   expansion, no service catalogue, no state-health policy change.
2. **Fail-closed state/evidence mapping**: `type(...) is str` guards run
   before every dict lookup, so unhashable values can never raise; unknown or
   non-string state maps to the fixed "Unknown — no observation"/unknown tone
   and unknown/non-string evidence to the fixed unavailable statement.
   Invalid states are never counted.
3. **Hero wording**: now states specifically that VPN and routing
   availability is unknown and no passive request establishes routing health;
   management operational is explicitly the HTTP delivery fact of this
   serving process answering the request — "not a VPN or routing health
   claim". No health claim from passive requests anywhere.
4. **Bounded q-grammar parser** (still not a general HTTP negotiation
   library): media tokens must match the RFC token grammar (incl. `*`);
   q must match `("0"|"1") ["." 0*3DIGIT]` with value range [0,1] — so
   `1e0`, `+1`, `.5`, `0.1234`, `00.5`, `1.001` are malformed → JSON.
   Duplicate media ranges: identical q tolerated (deterministic),
   contradictory q is malformed → JSON. All prior limits retained: default
   JSON, caps (8192/32), Vary on both representations, auth gates unchanged.

## Oracle corrections recorded (prior test expectations that were wrong)

- `test_renderer_escapes_unexpected_payload_values` previously asserted
  `'&lt;script&gt;' in text` (escaped echo of an unknown component name).
  Under the settled contract the entry is ignored entirely, so the corrected
  `test_renderer_ignores_hostile_component_entries_without_echo` asserts the
  hostile string appears NEITHER raw NOR escaped, and no component row renders.
- `test_html_renders_the_seeded_public_projection_truthfully` previously
  asserted the hero phrase "does not measure VPN routing health"; corrected
  to the new qualified assertions ("VPN and routing availability is
  unknown", "not a VPN or routing health claim", "answered this HTTP
  request").
- Negotiation case `("text/html;q=0.999999, application/json;q=1", False)`
  keeps its result but now falls closed by grammar (>3 decimals), not just
  by outweighing.

## New/changed tests (tests/test_public_status_html.py)

- Negotiation matrix +12 cases: `q=1e0/+1/.5/0.1234/1.001/00.5`, duplicate
  identical-q (HTML), duplicate conflicting-q (JSON), three-way conflict
  (JSON), media tokens `text/`, `/html`, `text html` (JSON).
- New renderer negatives: non-string/unhashable component entries ignored
  without raising or counting; unknown/non-string state+evidence map to
  fixed statements without raising; duplicate coarse components produce one
  row and `1 operational` (never `2 operational`, later duplicate row absent).
- Minute guardrails extended to unhashable stamps.
- Normal JSON body unchanged assertions retained (frozen oracle +
  byte-equality across Accept variants); normal HTML management-operational
  qualifier asserted via the corrected hero assertions.

## Repair test evidence

- Command: `python -m pytest tests/test_public_status_html.py
  tests/test_management_status_route.py tests/test_public_status_observation.py`
  (ONLY these three files, once post-fix, per directive; Python 3.12.10,
  `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`, repo root, cmd byte-transparent
  redirect, native exit captured before pipeline).
- Result: **152 passed in 10.07s, native exit 0** —
  `evidence/v10-public-status-html-20261214/repair-run.txt` +
  `repair-run-exitcode.txt`.
- `tests/test_management_server.py` and `tests/test_management_packaging.py`
  were NOT re-run in this repair (directive scoped the run to three files);
  they were green in the prior full 155-test run and are unaffected by this
  delta (no route/asset/packaging change).

## Repair hashes and delta

| File | SHA-256 | git blob |
|---|---|---|
| `src/nexus/management/server.py` = `nexus/management/server.py` | `974A32DA530DE6E7B3AA2A67C67734BD358091A250D99DD730BE9220DECA798F` | `a88da2914ff1bf0371e17fc658808e9c355ddfd5` |
| `tests/test_public_status_html.py` | see working tree (untracked) | `353327c0d392adc1ac72873b4a496d42a4145519` |
| Combined server.py diff (both copies) | — | `bc2a7c8ab8f8c859ea44a55818066b02f1dbc9a0` |

Diff shape vs HEAD unchanged: three hunks (imports; helper block after
`ASSETS`; `status` handler body). 678 insertions / 4 deletions across both
server copies (prior slice was 622/4; delta +56 lines per copy).

## Public CSS class contract: UNCHANGED

No class was added, removed or renamed by the repair (hero text changed only;
`ps-hero unknown`, `ps-state`, `ps-count`, `ps-empty` and all others as
listed in the original receipt section). The styling packet contract stands.


---

## Integration staging checkpoint (2026-12-14, append-only)

Staging-only checkpoint for coordinator review at HEAD `a82ea00f2e264341ce301c0b79d630c439b669b0` (branch `feature/web-control-centre-v01`): the reviewed V10 shell + public-status foundation is folded into a 17-path explicit whitelist (this receipt, the public /status HTML receipt, the public-status style receipt, CURRENT-STATUS, the four test files, the workspace harness, and the static/server sources with byte-identical mirrors). No commit, no push, no merge, no tests rerun in this packet; no reset/checkout/clean/stash operations. `nexus_debug.log`, `nexus_info.log`, the native-replace / state-backup lane, stash@{0} and all other parked work remain untouched and unstaged.

This receipt's server-side HTML representation slice is staged at the measured `server.py` pin below; the independent review's guard-provenance fix (fresh 171-passed guarded campaign, native exit 0) is reflected by the campaign derivatives in the evidence directory. The review-time receipt blob recorded in `source-pins-review-time.txt` (`e33b617f…`) predates this append and is preserved as a historical record; the staged blob changes by this append only.

### Pins measured for staging (full SHA-256; src == mirror byte-identical; path-aware git blob)

| File | SHA-256 | git blob |
|---|---|---|
| `static/index.html (+ nexus mirror)` | `6ad2ed71cefa3adb554d104b1b9d756fb8e9259304ed571336f03adf8fb27695` | `5cd987022e163562f79ce12f2cd34c0cc87850d0` |
| `static/app.js (+ nexus mirror)` | `56112a8c2e2b7d0eb1afd23adb3751d4d62c1bcf59cea7034cca2e12750a343e` | `5c9f3ee5ac28f3eae1c6469019370bdad4db58f0` |
| `static/style.css (+ nexus mirror)` | `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` | `cd947a300954f727780dcf693899249b673806e7` |
| `management/server.py (+ nexus mirror)` | `974a32da530de6e7b3aa2a67c67734bd358091a250d99dd730be9220deca798f` | `a88da2914ff1bf0371e17fc658808e9c355ddfd5` |
| `tests/test_management_v10_navigation.py` | `f742e05b8651efaa54855dee92e6dae08b178432a9402512a470a73edd5fc2c7` | `093917c821b73e2f45c307deb2753bd7059c1980` |
| `tests/test_management_option_b_scope.py` | `7d30ee89de6cdcfcb5185c63b91c5f823f7bccca4e8cdf60f186964b1d95b41e` | `5725bff70a3cfc890933e0f80e43985e2e441bdb` |
| `tests/test_public_status_html.py` | `3e1ff284a9b6aea55d7a5f7c56f5033c602c6eacc711f9dfcca8ec74239098cf` | `353327c0d392adc1ac72873b4a496d42a4145519` |
| `tests/test_public_status_style.py` | `3762471e7bc2144bcb5e762542e95e48c7fe8f303efb129c7523c4fb6d49b252` | `a26790fbb5f262968aa5c7faf78e826d2d5d31fc` |
| `docs/web-control-centre/option-b-workspace-harness-20261214.js` | `c3370f70247e68d9d7717f775d3e86ab681b8cd338be5bd71728bf9b74f67499` | `adfc99bdc28d3da789e55fbecb809bf91210d973` |

Coordinator-chat shorts verified against measured values: app `56112a8c…`, index `6ad2ed71…`, server `974a32da…` all match. The chat style string was 57 characters (not a valid 64-hex pin); the measured full pin `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` (17616 B) is authoritative and equals the style receipt's recorded post-skip-link-repair pin.

### Evidence derivatives

`docs/web-control-centre/evidence/v10-interface-integration-20261214/` holds the final public derivative mapping (7 files: 6 sanitized derivatives of the independent-review machine captures + `provenance.json`, SHA-256 `e72bf47795645cb6dce183f66c57134cf765fb789f55b472851b50094d4c0b84`): campaign-nav-run.json (272 passed, native exit 0, guard []), campaign-nav-collect.json (per-file counts, exit 0), campaign-public-status-exit.txt (exit=0), campaign-public-status-run.txt (171 passed, guard []), source-pins-review-time.txt (review-time blobs), campaign-style-exit-gap-disclosure.txt (the 78-passed style run's exit was derived, not captured — empty original preserved locally, not copied). User paths are replaced with aliases (`<PYTHON312>`, `<REPO>`, `<TEMP>`); the raw captures remain local and are NOT part of the checkpoint.

Holds unchanged: H9 (no browser/DOM/render acceptance), H12 (no refreeze), durable-provider-asset 503 gap, Linux/native/live/GUI holds. Recorded full-suite state remains 11 failed / 4979 passed / 8 skipped / 4 deselected at `b5d39897` (LF4 repair) — NOT full green. Prior RED results preserved, none erased or retro-approved: the 3 review-1 visibility failures, the 2 review-2 library-focus failures, the style-scanner run-1 failure (1 failed, 73 passed), and the prototype-oracle mistakes. Outcome of this packet: STAGED_AWAITING_COORDINATOR.
