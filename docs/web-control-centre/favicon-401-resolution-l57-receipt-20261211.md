# L57 receipt — favicon.ico → 401 resolution (explicit icon link), 2026-12-11

Lane: L57 (BUILD). Bounded fix for the `favicon.ico` → 401 finding from the L48
rendered-browser-checks receipt (check 9; corroborated by L45 receipt §3.4 line 51).
No commit, no push — the orchestrator is the sole committer.

## HEAD pins

- Lane-start pin (task brief): `3922ed754993b39695fe896718d60801af8dd759`.
- Effective pre-edit pin: `43cee469035b50e7d518f069857eca09f87ce5cd`. The
  orchestrator landed docs-only commits during the lane before the edit
  (`6b605c9b` status/case-log, `e17721d8` L55 receipt, `43cee469` L59 receipt —
  10 files, all under `docs/web-control-centre/`).
- Post-edit orchestrator commits, also docs-only (`f0f52fa7` L51r, `61a952f9`
  status, `4ff95bae` L58 full-suite receipt — 17 files, all under
  `docs/web-control-centre/`). HEAD at lane close:
  `4ff95bae1bcf765eb5fedd6dd3a7ad6a33d51433`.
- Verified: no intervening commit touched `src/nexus`, `nexus/` or `tests/`;
  this lane's working-tree diff is unaffected by any of them. Intervening work
  preserved; other lanes' untracked evidence dirs untouched.

## Root cause (observation, file:line refs)

1. `src/nexus/management/server.py:42–49` — `ASSETS` = {app.js, style.css,
   tokens.css, components.css, nexus-mark.svg, icons.svg}.
2. `src/nexus/management/server.py:292–295` — the session gate's public set is
   `{"/", "/health", "/api/login", "/api/auth"}` plus `ASSETS` names.
3. `src/nexus/management/server.py:296–298` — a non-public path with no session
   returns `HTTPUnauthorized` (401).
4. `/favicon.ico` is in neither set → 401. The page's `<head>` (pre-fix, lines
   3–10 of `index.html`) had charset/viewport/title and two stylesheet links but
   **no `<link rel="icon">`**, so browsers implicitly request `/favicon.ico` →
   the console error L48 check 9 recorded. The 401 is the gate behaving
   correctly; the defect is that the page provokes a request for a path that is
   deliberately not public.

Full investigation with gate-ordering analysis (why 401, not the fetch-site 403):
`evidence/favicon-401-resolution-l57-20261211/investigation.md`.

## Chosen fix — option (a): explicit icon link to an existing public asset

One line added to `<head>` of BOTH `src/nexus/management/static/index.html` and
`nexus/management/static/index.html`, immediately after the `<title>` line:

```html
  <link rel="icon" href="/nexus-mark.svg">
```

Rationale over alternatives (detail in `investigation.md`):

- (a) chosen: `/nexus-mark.svg` is ALREADY a public `ASSETS` member served with
  `image/svg+xml` (`server.py:372–379`), already fetched by the page as the brand
  mark, and covered by the existing CSP `img-src 'self'` (`server.py:360`). Zero
  server-route change → strict endpoint membership preserved; no new public
  surface; no packaging-inventory change.
- (b) rejected: a bundled `favicon.ico` asset would add a NEW public path plus an
  `ASSETS` entry — widening the unauthenticated surface and disturbing the
  pinned package-inventory chain (`test_all_94_composed_package_members_and_mirrors_are_closed`).
- Gate-widening rejected: allowing `/favicon.ico` in the public set would
  authenticate-nothing on a path that serves nothing today — strictly worse.
- No-change receipt: not needed; (a) is minimal and feasible.

## Before / after

| Item | Before (pre-edit) | After (post-edit) |
|---|---|---|
| src `index.html` sha256 | `BDF8F015B7F3B44E0B6397869A940B4EAF3316DC8397501EDECD2F48EE90EE7E` (29976 bytes) | `b344d225c013a2eb0492ab50d3b8b624647539a73312dadc4cb84102acfc24c8` (30020 bytes) |
| mirror sha256 | identical to src | identical to src (`b344d225…`) |
| normalized (LF) sha256 | `879dfd5b…` | `7048c23491bf02d493e0834d02e132370ebdc6621302ef743c95109ca4cf0208` |
| git blob transition | `45dbe511` | `18811bb9` (same blob for BOTH files) |
| icon link | none | exactly one, CRLF-terminated, in `<head>` |

Mirror parity verified two ways: `evidence/…/mirror-parity-l57.txt` (script
`verify-mirror-parity-l57.py`, exit 0 — sha256 equality, byte equality, length
equality, fully-CRLF with no stray LF, icon line present exactly once in each
file) and `tests/test_management_a02_projection.py::test_changed_workspace_mirrors_are_byte_equal`
plus `tests/test_management_endpoint_workspace.py::test_source_root_endpoint_assets_equal`
(6 nodeids, all passed — see `test-mirror-parity-nodeids-l57.txt`). Diff:
`evidence/…/diff-l57.patch` (single-line addition in each file; both transition
from the same blob to the same blob).

## Test results (exact harness, verbatim guard lines)

Harness (every run): `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <nodeids>`.

1. **Baseline pre-edit** (`test-baseline-preedit-l57.txt`, transcribed verbatim
   from the lane's shell background output; provenance labeled in the file):
   - `tests/test_management_visual_contract.py`: **15 passed**, exit 0.
   - `tests/test_management_batch_composition.py` + `tests/test_management_a02_projection.py`:
     **7 failed, 49 passed**, exit 1 — the documented pre-existing stale-pin set.
2. **After edit — `tests/test_management_visual_contract.py` full file**
   (`test-visual-contract-l57.txt`): **16 passed** (15 baseline + 1 new), exit 0.
   New test: `test_explicit_icon_link_targets_existing_public_static_asset` —
   exactly one `rel="icon"` link, href `/nexus-mark.svg`, file exists under
   `STATIC`, name is an `ASSETS` public allowlist member. Static markup contract
   only — explicitly NOT a browser claim.
3. **After edit — mirror-parity nodeids** (`test-mirror-parity-nodeids-l57.txt`):
   **6 passed**, exit 0.
4. **After edit — pinned-hash suites re-run** (`test-pinned-hash-suites-after-l57.txt`):
   **7 failed, 49 passed**, exit 1 — the SAME 7 nodeids as the pre-edit baseline,
   byte-identical failure set. This lane's edit introduced zero new failures.
   Independent corroboration: the L58 full-suite receipt (commit `4ff95bae`)
   records the same 7-failure floor at `3922ed75` machine-generated.

Guard lines on EVERY run read (verbatim):

```
Packaged imports: <repo>/src/nexus; offline guard active
Offline guard blocked events: []
```

(`<repo>` is the harness's own literal format — `scripts/safe_pytest.py:171` —
not a redaction of the working-tree path; see `investigation.md` addendum.)

The 7 pre-existing failures are stale byte-pins: the ui-i/a02 evidence records
were pinned at `f6bf7577` while `index.html`/`app.js` legitimately drifted
through later commits, plus post-94 inventory drift. Refreshing them requires
regenerating pinned evidence JSON owned by other lanes — outside this lane's
write boundary; disposition stays with the orchestrator (documented pre-existing
in `fullsuite-replay-post-l43-receipt-20261210.md:70–76`,
`installed-regression-q01-l55-receipt-20261211.md:89–95`,
`CURRENT-STATUS.md:885–888`).

## Boundary compliance

Changed files (verified by `git status --short` / `git diff --stat`):

- `src/nexus/management/static/index.html` (+1 line)
- `nexus/management/static/index.html` (+1 line, byte-identical mirror)
- `tests/test_management_visual_contract.py` (+1 bounded test)
- `docs/web-control-centre/favicon-401-resolution-l57-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/favicon-401-resolution-l57-20261211/` (9 files)

NOT touched: `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, ledger files,
any other lane's receipts/evidence (including the `ui-i-composition-v1` and
`a02-integration-v1` projection JSONs and their pinned test files). No Docker
operations; no commits; no pushes.

## Credential scan

Scanned all files this lane wrote (receipt + 9 evidence files) for
password/secret/token/credential/API-key/bearer/authorization/private-key
patterns: **zero hits**. The only pattern match was `tokens.css` (a stylesheet
filename) — false positive. No credential literals were created, read or written.

## Non-claims

- **No register change**: `UX-ACCEPTANCE-REGISTER-v1.json` untouched; the Q02 /
  L48 check-9 disposition remains the orchestrator's decision. This receipt only
  supplies the BUILD-lane resolution for the finding.
- **No browser re-verification**: the Docker preview (`nexus-preview`,
  127.0.0.1:8765) serves an older pinned image; the fix is not visible there and
  re-verification against it is impossible without an authorized image rebuild
  (out of scope, forbidden here). The fix is qualified only at the static-markup
  and harness level.
- **Safari caveat**: Chrome/Edge/Firefox render SVG favicons (the L45/L48 test
  browsers are Chrome); Safari does not and may still implicitly request
  `/favicon.ico` → the 401 can persist there. Not qualified by this lane.
- The 401 behavior for genuinely non-public paths is unchanged — only the
  provoked implicit favicon request is eliminated for browsers honoring the
  explicit link.
- The pre-existing stale-pin failures remain open; this lane neither fixed nor
  caused them.