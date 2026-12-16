# Status browser negotiation fix receipt — 2026-12-16

Scope: representation-only bug fix for `GET/HEAD /status` Accept negotiation.
No projection, backend-health, auth, CSP, routing, stage, index or deployment
change. No live deployment. Coordinator review precedes any commit.

## Problem

A real browser (Chrome 158, verified by the coordinator's actual browser GET)
received the JSON representation at `/status` instead of the HTML reference.
Root cause: `_accept_prefers_html` in `src/nexus/management/server.py` rejected
ANY parameter other than `q` on EVERY media range, including the standard
`v=b3` parameter Chrome sends on the unrelated
`application/signed-exchange` range. The exact captured header:

```
text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7
```

(Note: the captured signed-exchange q is `0.7`, not `0.07`.)

## Fix (source only)

`src/nexus/management/server.py` (mirrored byte-exact to
`nexus/management/server.py`; CRLF preserved; blobs equal):

- Unrelated media ranges (anything except `text/html` and `application/json`)
  now accept RFC 9110 parameters in any order: `q` plus token-valued or
  properly quoted-string-valued parameters (`v=b3`, quoted `note="a;b"`,
  quoted-pair escapes). Quoted strings are quote-aware when splitting on `;`.
- `text/html` and `application/json` ranges keep rejecting every non-`q`
  parameter, so the frozen `text/html;charset=utf-8` → JSON case is unchanged.
- Fail-closed retained/extended: missing/oversized (>8192 chars) or >32-range
  headers, wildcards, control characters (C0 except HTAB, DEL) anywhere,
  unterminated quotes, invalid escapes, empty parameter/name/value, malformed
  or duplicate `q`, q outside `("0"|"1") ["." 0*3DIGIT]` or `[0,1]`, and
  contradictory duplicate media ranges all fall back to JSON. No parameter is
  silently ignored; unknown parameters are not globally allowed.
- Negotiation selects representation only: same projected payload, same
  `Vary: Accept`, same sanitization/auth posture for both representations.
  GET/HEAD routing unchanged (existing `add_get("/status", ...)`).

No new route, asset, module, config or default change. The HTML page itself is
still not visually qualified (separate held obligation).

## Tests

`tests/test_public_status_html.py`: additive only. All 64 existing cases and
the frozen `NEGOTIATION_CASES` oracle are untouched (no weakened assertions,
no xfail/skip). Added: exact captured Chrome header + normal Edge/Firefox
headers (GET → 200 `text/html`, doctype, `Vary`); 28 parameter-negotiation
cases (parameter order, case preservation of media types and parameter
names/values, irrelevant-range `q` grammar, html/json strictness, malformed
irrelevant parameters, quoted-string validity); HEAD with the Chrome header →
200 `text/html` with posture headers, no cookie, login-free.

`tests/test_public_status_projection.py` does NOT exist in this checkout
(verified before testing); it was not substituted. The HTML test file imports
helpers from `tests/test_management_status_route.py` (unchanged).

## Execution (canonical py3.12, offline guard, scoped)

Interpreter: Python 3.12.10 (`py -3.12`), aiohttp 3.14.5, pytest 9.2.0.
Command (repo root, UTF-8 native):

```
py -3.12 -B -P scripts/safe_pytest.py tests/test_public_status_html.py -q -o addopts=
```

| Stage | Nodes | Result | Native exit | Guard blocked events |
|---|---|---|---|---|
| Guard self-check `--check-guard` | — | pass | 0 | — |
| Baseline (pre-edit, shipped source) | 64 | 64 passed | 0 | `[]` |
| RED (new cases, pre-fix source) | 94 | 84 passed, 10 failed (exactly the new expects-HTML cases) | 1 | `[]` |
| GREEN (post-fix source) | 94 | 94 passed | 0 | `[]` |

Packaged imports verified `<repo>/src/nexus` by the harness; no full-suite or
plugin-env workarounds.

## Pins

- HEAD at work start/end: `44437e865f0b721535324abe444c6d44f0afbc9b` (docs-only
  worker commit; source checkpoint `decee4ac32bb4596bd26e1b6044e80218da3b03c`
  verified unchanged for `src/nexus` and `nexus` — no reset performed).
- `server.py` blob before: `a88da2914ff1bf0371e17fc658808e9c355ddfd5`
  (src and mirror identical).
- `server.py` blob after: `a13c5b93c9abca1fa22d6c47697b8196538509f5`
  (src and mirror identical; CRLF counts equal, 1939/1939).
- `tests/test_public_status_html.py` blob after: `8450d54c1888d39aad610b30d125748c89578cdd`.
- No Git commit made (unauthorized); dirty unrelated logs/untracked artifacts
  left untouched.

Review artifacts (TEMP): `server-function-diff.patch`,
`test-additions-diff.patch` under the local OpenCode temp directory.

## Remaining gaps (not claimed)

- No browser re-verification of the fix yet (coordinator's real Chrome GET/HEAD).
- HTML page not visually qualified against the design reference.
- Live deployment, native-method authority and integration gates remain held.
- No H12 hash freeze changes; receipt records working-tree blobs only.

## Staging refresh qualification (2026-12-16, forward-only)

- Campaign11 is the freshest independent full verification: 354 passed / 11 test files, native exit 0, guard blocked `[]`. Raw bytes: staged `stdout-campaign11.txt` (519 B, byte-identical to TEMP `campaign11_stdout.txt`) and `stderr-sanitized.txt` (pytest-asyncio warnings only). Native-exit/argv capture confirmed in TEMP (`run_campaign11.ps1`, `test_argv.json`, `pins_after.txt`) — not fabricated.
- The 141-trace file previously staged (`stdout-canonical-141-sanitized.txt`) was transformed (trailing-whitespace-stripped) against a STOP; it is UNSTAGED, stays on disk unqualified, and the historical 141 count is cited only. The endpoint editor test was wrongly staged by the prior worker (wrong-count substitution); it is not whitelisted and is not re-staged. Evidence directory name accepted prospectively only.
- Receipt content boundaries: signed-in fixture ONLY (fixture server, not prod); Chrome 158 header receipt; hover/focus/AA, 44px targets, desktop/mobile no-wrap verified on fixture; status-quoted comma is NOT a full RFC claim; scope-component rendering proven, not full signed-in. Populations stay separate: 64/94, 102/141, 213 (prior, separate), 354 (campaign11, freshest); the old 2249-file run is not the requested population.
- Holds unchanged: rendering/visual acceptance (H9), deployment/live, native-method authority; manifest is custody documentation only. `style.css` original 31033-byte byte-prefix sha256 `25dc0a8105d7d79dd8b11e406218e62e39d4699797a69aafedc98efd3dd2c4a0` pin unchanged per `source-pin-map.json`; all auth/projection payload unchanged.