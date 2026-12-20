# Service-control mirror reconciliation — slice 5 receipt (2026-12-20)

Branch: `feature/web-control-centre-v01` (HEAD `8d74cf5afab76490af178030fa4e6e44001e167c` at slice start).
This slice: committed on the feature branch in two exact-path commits (mirror byte-copy; receipt + status entry). Not pushed.

## Scope

Bounded reconciliation closing the src↔mirror divergence in
`service_control.py` disclosed in the slice-3 and slice-4 receipts (and in
`CURRENT-STATUS.md` counts 134–135): byte-copy
`src/nexus/management/service_control.py` → `nexus/management/service_control.py`.
No behavioral change, no test change, no live-server contact. The mirror is
strictly behind src with zero unique content; src is authoritative per
AGENTS.md ("the packaged source is src/nexus; nexus/ is a historical root
mirror"), per packaging (`pyproject` `package-dir = src`) and per the
supported test path (`scripts/safe_pytest.py` puts `src` first on
`sys.path`).

## What landed

### `nexus/management/service_control.py` (the only file change)

- Byte-copy of the src file over the mirror via `Copy-Item` — byte-exact;
  no text re-serialization, no EOL normalization (the repo has EOL-repro
  history; worktree files are CRLF under `core.autocrlf=true` + `text=auto`,
  repo blobs are LF, and the copy preserves the worktree bytes exactly).
- Direction evidence (mirror strictly behind, zero unique content):
  - `git log --oneline cff45d81..HEAD -- nexus/management/service_control.py`
    → EMPTY: no mirror-side commit was missed since the last shared state.
  - `git log --oneline -5 -- src/nexus/management/service_control.py`:
    `ceca603f` (SL-7), `8d8e2d11` (SL-6), `cff45d81`, `c9dfbc0c`.
    `git log --oneline -5 -- nexus/management/service_control.py`:
    `cff45d81`, `c9dfbc0c` — the mirror stopped at round 12.
  - HEAD blobs: src `f76dd97317025ce78d577873edb9b67ffb24f0e4` (carries the
    SL-6/SL-7 additions, +95 net lines) vs mirror
    `f270ffe88a9b07cacf078ab4e1bec4fec2143553` (round-12 state).
  - Full read of both files found ZERO mirror-unique content: every mirror
    line is present in src; src is a strict superset.
- Post-copy state: worktree SHA-256 identical on both sides; the staged
  mirror blob normalizes (LF) to the same blob as src
  (`f76dd97317025ce78d577873edb9b67ffb24f0e4`), so src and mirror are now
  equal at both the worktree (bytes) and repo (blob) levels.

### Untouched (verified)

No other file changed. `git status --porcelain` shows exactly
`M nexus/management/service_control.py` added to the pre-existing noise
(tracked-modified `nexus_debug.log` / `nexus_info.log` + other-lane
untracked files). `stash@{0}` untouched.

## Precondition git records (run before any edit)

1. `git log --oneline cff45d81..HEAD -- nexus/management/service_control.py`
   → empty output (premise "mirror strictly behind" confirmed).
2. Per-path logs as listed above (src: `ceca603f`, `8d8e2d11`, `cff45d81`,
   `c9dfbc0c`; mirror: `cff45d81`, `c9dfbc0c`).
3. Historical blob pin `f270ffe88a9b07cacf078ab4e1bec4fec2143553` resolved
   via `git log --all --oneline --find-object=…` and
   `git log --all --raw --find-object=…`:
   - Created at `cff45d81` (round 12, 2026-12-03) in BOTH paths
     (`98a77259 → f270ffe8` for `src/nexus/management/service_control.py`
     and for `nexus/management/service_control.py`).
   - Also present as frozen evidence copies added later at
     `docs/web-control-centre/evidence/ec-pr1-v1/frozen/src/nexus/management/service_control.py`
     and
     `docs/web-control-centre/evidence/a01-b-v1/frozen/src/nexus/management/service_control.py`
     (added by `98931f3c` / `f182380e`); these frozen copies are NOT touched.
   - `8d8e2d11` (SL-6, 2026-12-18) moved ONLY the src path
     (`f270ffe8 → 6750799e`); the mirror stayed at `f270ffe8`; SL-7
     (`ceca603f`) moved src again to `f76dd973`.
4. Pre-copy SHA-256 (`Get-FileHash`) — both sides present, differ, src newer:
   see custody table below. Sanity line counts: src 501, mirror 406.

## Pre/post SHA-256 custody

| Side | Pre-copy SHA-256 | Post-copy SHA-256 |
|---|---|---|
| `src/nexus/management/service_control.py` | `6C9F3FCB6BE930A35AC1C586EC172E022223395B897BCEB3DEB8706215311ECD` (501 lines, 24913 bytes CRLF worktree) | unchanged: `6C9F3FCB6BE930A35AC1C586EC172E022223395B897BCEB3DEB8706215311ECD` |
| `nexus/management/service_control.py` | `59C5D53597A6C2AC52DF98E43F409DDEF30C6EC1DA8EAC4ECA42622CA095281D` (406 lines, 19688 bytes CRLF worktree) | `6C9F3FCB6BE930A35AC1C586EC172E022223395B897BCEB3DEB8706215311ECD` (= pre-copy src hash) |

## Test evidence (all runs via `scripts/safe_pytest.py`, offline guard active)

Invocation: `$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= <files>`

| Run | Population | Result | Offline guard |
|---|---|---|---|
| A) Service-control population | `tests/test_managed_service_control.py`, `tests/test_managed_service_control_integration.py`, `tests/test_service_control_impact_preview.py`, `tests/test_management_service_control_http.py`, `tests/test_sl6_gap_followup.py`, `tests/test_service_diagnostics.py` | **176 passed** (1 warning: pre-existing `NotAppKeyWarning` from `server.py:1005`, unrelated) | 0 blocked events (`[]`) |
| B) Topology installed-command | `tests/test_topology_installed_command.py` | **16 passed** (its mirror-equality test covers topology files only; untouched) | 0 blocked events (`[]`) |
| C) Batch composition | `tests/test_management_batch_composition.py` | **7 failed / 35 passed** — exactly the known pre-existing reds (`test_exact_both_parent_projections` ×6: parent-app.js, parent-index.html, parent-style.css, batch-app.js, batch-index.html, batch-style.css; `test_all_94_composed_package_members_and_mirrors_are_closed` ×1); no count change, no new failure id | 0 blocked events (`[]`) |

The 7 batch-composition reds pin static-asset bytes and the composed-package
inventory; none involves `service_control.py`. They remain disclosed, not
fixed, not absorbed.

## Disposition of historical pins

- **`fd213e6f…`** (`fd213e6f1a50ef25667ff23eb6b5a9e66c5d05729ba2184841a2f2110fb490a0`):
  pinned in `docs/web-control-centre/evidence/a01-container-v1/installed-package-proof.json`
  (and `installed-package-proof-after.json`) against
  `src/nexus/management/service_control.py`, and in
  `docs/web-control-centre/evidence/a02-installed-v1/package-manifest.json`
  against `nexus/management/service_control.py`. Verified: the SHA-256 of
  blob `f270ffe8` (git-extracted) is exactly `FD213E6F…`, i.e. `fd213e6f`
  is the file hash of the round-12 content both paths shared at `cff45d81`.
  These are FROZEN historical receipts describing the installed-package
  state at a01/a02; they are not updated and must not be read as current.
  The new mirror hash is disclosed here (`6C9F3F…`, equal to src) rather
  than claiming the old pin.
- **`f270ffe8…`** (blob, cited at
  `docs/web-control-centre/account-change-review-contract-20261211.md:27`
  under "Packaged path under `src/nexus/`", tree unstated): the git check
  resolved it to BOTH paths at `cff45d81` (and to the two frozen evidence
  copies above). At contract time (2026-12-11) the pin was accurate for the
  src path — both paths still held that blob until SL-6 moved src on
  2026-12-18. The pin is now HISTORICAL for the src path (src HEAD blob is
  `f76dd973`); it was the mirror's HEAD blob until this slice reconciled
  the mirror to src. The contract document itself is untouched.

## Honest disclosure

- **No behavioral change.** The mirror copy is dead code for all supported
  import paths: the packaged source is `src/nexus` (`pyproject`
  `package-dir = src`), `scripts/safe_pytest.py` puts `src` first on
  `sys.path`, and the installed package builds from `src`. The slice only
  removes a disclosed divergence; it changes no runtime behavior.
- **A bare `python -m pytest` from the repo root would import the mirror**
  (root `nexus/` is importable there) — an unsupported path per the repo
  conventions. After this slice the mirror is byte-equal to src, so even
  that unsupported path now resolves to identical content; mirror
  retirement is the real fix and is a separate qualification (see
  follow-ons), out of scope here.
- The 7 `test_management_batch_composition.py` reds remain exactly as
  disclosed since the 2026-12-19 attestation; not fixed here.
- `stash@{0}`, `nexus_debug.log`, `nexus_info.log` and other-lane untracked
  files untouched. No push, no merge, no live-server contact.

## Follow-ons

1. Mirror retirement of `nexus/` (root mirror) — separate qualification
   per AGENTS.md ("preserve mirror equality until retirement is separately
   qualified"); this slice restores equality but does not qualify retirement.
2. Live-server unaffected: installed packages build from `src`, which this
   slice does not touch; no deployment action implied or taken.
3. The 7 batch-composition reds remain for their own bounded slice.