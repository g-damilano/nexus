# L57 investigation — favicon.ico → 401 (L48 check 9), 2026-12-11

Lane: L57 (BUILD). Scope: resolve the `favicon.ico` → 401 console finding from the
L48 rendered-browser-checks receipt (check 9) with a minimal, boundary-safe change.

## Pins

- Lane-start `git rev-parse HEAD`: `3922ed754993b39695fe896718d60801af8dd759`
  (the expected value; matches the task brief).
- The orchestrator committed docs-only work during the lane: `6b605c9b`
  (status/case-log), `e17721d8` (L55 Q01 receipt), `43cee469` (L59 ND-compliance
  receipt). `git diff --stat` across all three: 10 files, all under
  `docs/web-control-centre/` — NO `src/nexus`, `nexus/` or `tests/` changes.
- Effective pre-edit pin: `43cee469035b50e7d518f069857eca09f87ce5cd`; tracked
  tree otherwise clean except the orchestrator's in-progress `CURRENT-STATUS.md`
  modification (untouched by this lane) and other lanes' untracked evidence dirs
  (untouched). Recorded in `before-state.txt`.

## Root cause (observation, with file:line refs)

1. `src/nexus/management/server.py:42–49` — `ASSETS` is exactly
   `{app.js, style.css, tokens.css, components.css, nexus-mark.svg, icons.svg}`.
2. `src/nexus/management/server.py:292–295` — the session gate's public-path list:
   `request.path in {"/", "/health", "/api/login", "/api/auth"}` OR
   `request.path.removeprefix("/") in ASSETS`. `/favicon.ico` is in neither.
3. `src/nexus/management/server.py:296–298` — `session = manager.session(request)`;
   `if not public and session is None: raise web.HTTPUnauthorized(...)`.
   On the pre-login first-access screen (no session), `/favicon.ico` → **401**.
4. `src/nexus/management/static/index.html` (pre-fix, `<head>` lines 3–10) carries
   charset/viewport/title and two stylesheet links and **no `<link rel="icon">`**
   (grep for `rel="icon"|favicon|\.ico` across `src/nexus/management/`: zero hits).
   With no explicit icon, the browser implicitly requests `/favicon.ico` → the 401
   console error L48 check 9 recorded.
5. Gate ordering (why it is 401, not 403): the fetch-site check
   (`server.py:290–291`) admits `Sec-Fetch-Site: same-origin`, so the implicit
   favicon request passes that gate and then fails the session gate — exactly as
   observed: L45 receipt §3.4 line 51 ("favicon same-origin → 401") and L45 line 78;
   L48 evidence `checks.md` line 81 ("favicon not in the server's public-path list").

The 401 itself is the gate behaving correctly for a non-public path; the defect is
that the page provokes an implicit request for a path that is intentionally not
public. The minimal fix therefore removes the provoked request, not the gate.

## Chosen fix — option (a): explicit icon link to an existing public asset

Added one line to `<head>` of `src/nexus/management/static/index.html` (and the
identical mirror change in `nexus/management/static/index.html`):

```html
  <link rel="icon" href="/nexus-mark.svg">
```

Rationale:

- `/nexus-mark.svg` is ALREADY public: member of `ASSETS` (`server.py:47`), served
  by the `asset()` handler (`server.py:372–379`) with `image/svg+xml`, and already
  fetched by the page itself as the brand mark (old line 14). It passes the session
  gate with or without a session, so the icon loads on the first-access screen.
- CSP needs no change: `img-src 'self'` (`server.py:360`) governs favicon fetches
  and the target is same-origin.
- Zero server-route change → strict endpoint membership (protected requirement)
  is preserved: no new public path, no new asset, no packaging-surface change.
- Design-system alignment: the favicon is the existing Nexus brand mark, the same
  asset the header already renders (design-system README: reuse the nexus mark).

Why not the alternatives:

- (b) Serve a bundled `favicon.ico` publicly: would require a NEW static file plus
  an `ASSETS` entry — a new public route/asset. That expands the public surface
  (protected requirement "strict endpoint membership"), touches the packaging
  allowlist derivation (`tests/test_management_packaging.py:14` builds the public
  set from `ASSETS`) and the pinned package-inventory evidence chain
  (`test_all_94_composed_package_members_and_mirrors_are_closed`). Rejected: (a)
  achieves the goal with zero surface change.
- Allowing `/favicon.ico` in the gate's public set (`server.py:292–294`): widens
  the unauthenticated surface to a path that serves nothing today; strictly worse
  than (a) and equally unnecessary. Rejected.
- No-change receipt: not needed — (a) is feasible and minimal.

## Known pre-existing stale-pin failures (NOT caused by this lane)

`tests/test_management_batch_composition.py` + `tests/test_management_a02_projection.py`
were run at the lane-start state BEFORE any edit: **7 failed, 49 passed**, the exact
documented stale-pin set (ui-i/a02 evidence records pinned at `f6bf7577`, while
`index.html`/`app.js` legitimately drifted through later commits `d1f6719f`,
`185cb96c`, `d7825bd4`, `3922ed75` and this lane's edit):

- `test_exact_both_parent_projections[parent-app.js]`, `[parent-index.html]`,
  `[batch-app.js]`, `[batch-index.html]` — current normalized digests do not equal
  the pinned `ui-i-composition-v1` `merged_sha256` values.
- `test_all_94_composed_package_members_and_mirrors_are_closed` — inventory drift
  (later lanes added `src/nexus/providers/*`, `state_recreation.py`, etc.).
- `test_only_reviewed_workspace_delta_is_projected[app.js]`, `[index.html]` — same
  stale A02 projection oracle.

These are recorded as pre-existing in `fullsuite-replay-post-l43-receipt-20261210.md`
(lines 70–76), `installed-regression-q01-l55-receipt-20261211.md` (lines 89–95) and
`CURRENT-STATUS.md` (lines 885–888, "pre-existing stale pins … finding, not
regression"). Refreshing them would require regenerating pinned evidence JSON owned
by other lanes — outside this lane's write boundary. This lane's edit adds no new
failure: the after-edit re-run of both files shows the SAME 7 nodeids failing.

## Addendum — post-edit orchestrator commits and L58 corroboration

After this lane's edits were applied, the orchestrator landed three more
docs-only commits: `f0f52fa7` (L51r lifecycle receipt), `61a952f9` (status),
`4ff95bae` (L58 full-suite replay receipt). HEAD at lane close:
`4ff95bae1bcf765eb5fedd6dd3a7ad6a33d51433`. `git diff --stat` across all of
them: 17 files, all under `docs/web-control-centre/` — no `src/nexus`, `nexus/`
or `tests/` changes; this lane's working-tree diff is unaffected (verified:
exactly the three expected tracked modifications remain).

Independent corroboration of the pre-existing failure classification: the L58
receipt (`fullsuite-replay-post-l54-l58-receipt-20261211.md`, commit `4ff95bae`)
records a FULL-suite replay at exactly this lane's start pin `3922ed75` with a
7-failure floor, matching byte-for-byte the 7 stale-pin nodeids observed in this
lane's pre-edit baseline. The classification "pre-existing, not lane-caused" is
therefore supported by a machine-generated full-suite record, not only by the
earlier docs.

Guard-line format note: `Packaged imports: <repo>/src/nexus; offline guard active`
is the harness's own literal output format (`scripts/safe_pytest.py:171`), not a
redaction of the working-tree path; `Offline guard blocked events: []` likewise
(`scripts/safe_pytest.py:178` with `blocked=[]`). All lane runs read these lines
verbatim.

## Honest non-claims

- SVG favicons are supported by Chrome/Edge/Firefox (the L45/L48 test browsers are
  Chrome); Safari does not render SVG favicons and may still implicitly request
  `/favicon.ico` (→ 401 remains there). Not qualified in this lane.
- No browser re-verification was performed: the Docker preview's bytes are pinned
  to an older image; a rebuild is out of scope (and forbidden here). The fix is
  proven only at the static-markup and harness level.
- The 401 behavior for genuinely non-public paths is unchanged; only the implicit
  favicon request is eliminated for browsers that honor the explicit icon link.