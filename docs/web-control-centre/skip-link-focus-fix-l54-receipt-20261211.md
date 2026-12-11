# L54 receipt — skip-link focus fix (`tabindex="-1"` on `#main`), 2026-12-11

Lane: L54 (BUILD). Bounded accessibility fix from the L48 rendered-browser-checks receipt (check 6 deviation: skip link sets the `#main` hash but focus does not move because the target lacked `tabindex="-1"`). No commit, no push (orchestrator is the sole committer).

## HEAD pin

- Lane-start `git rev-parse HEAD`: `aac83d2292f3507922516282080b00764cf5e37b`.
- HEAD advanced to `4fdb39ef37a6745eea1fe7300553ad5d4a524fc7` (orchestrator docs commit "docs(status+ledger): fold L53r aac83d22 + L47c 4fa73187 landings, clarify H11 dispatch L54/L55") between the lane-start pin and the first edit. Effective pre-edit pin: `4fdb39ef37a6745eea1fe7300553ad5d4a524fc7`, tracked tree clean (only untracked other-lane evidence directories present). Recorded in `evidence/skip-link-focus-fix-l54-20261211/before-state.txt`.

## Exact change

1. `src/nexus/management/static/index.html` line 24: `<main id="main" class="nx-shell nx-stack">` → `<main id="main" class="nx-shell nx-stack" tabindex="-1">`. Single attribute; no other markup, styling or behavior touched. The skip link (`<a class="nx-skip" href="#main">`, line 12) is unchanged.
2. `nexus/management/static/index.html`: identical single-line change (mirror parity, see below).
3. `tests/test_management_visual_contract.py`: extended the existing bounded test `test_static_form_and_navigation_accessibility_structure_not_browser_claim` with three assertions (skip anchor is exactly one `a.nx-skip` with `href="#main"`; `#main` is a `main` element carrying `tabindex="-1"`). No new test function; the test remains a static-markup contract, not a browser/accessibility qualification.

Before/after diff: `evidence/skip-link-focus-fix-l54-20261211/diff-l54.patch` (UTF-8, verified). Pre-edit hashes and excerpts: `before-state.txt`.

## Mirror-parity verification

`evidence/skip-link-focus-fix-l54-20261211/mirror-parity-l54.txt`:

- Verbatim line from `mirror-parity-l54.txt`: `mirror parity: src sha256=BDF8F015B7F3B44E0B6397869A940B4EAF3316DC8397501EDECD2F48EE90EE7E nexus sha256=BDF8F015B7F3B44E0B6397869A940B4EAF3316DC8397501EDECD2F48EE90EE7E equal=True byteLengthEqual=True lengths=29976/29976`.
- src and nexus files: SHA-256 equal, byte lengths equal (both 29976 bytes).
- Git blob identity: both files transition `index 3d53a3a0..45dbe511` in the same diff — the two blobs are byte-identical after the edit.
- Test-level parity checks (below) also pass: `test_changed_workspace_mirrors_are_byte_equal` and `test_source_root_endpoint_assets_equal`.

## Test runs (integrator harness only — `scripts/safe_pytest.py`, never bare root pytest)

Command form used throughout:
`$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <nodeid>`

1. Changed test file — `tests/test_management_visual_contract.py`: **15 passed in 0.12s**, exit code 0. Guard lines verbatim: `Packaged imports: <repo>/src/nexus; offline guard active` and `Offline guard blocked events: []`. Output: `test-visual-contract-l54.txt`.
2. Adjacent mirror-parity coverage (nodeids): `tests/test_management_a02_projection.py::test_changed_workspace_mirrors_are_byte_equal[app.js|index.html|style.css]` and `tests/test_management_endpoint_workspace.py::test_source_root_endpoint_assets_equal[app.js|index.html|style.css]`: **6 passed in 0.39s**, exit code 0, same guard lines. Output: `test-mirror-parity-nodeids-l54.txt`.
3. Adjacent pinned-hash suites re-run after edit — `tests/test_management_batch_composition.py tests/test_management_a02_projection.py`: **7 failed, 49 passed in 0.18s**, guard lines as above. Output: `test-pinned-hash-suites-after-l54.txt`.

### Pre-existing failures preserved (baseline, NOT caused by this lane)

A baseline run of the same three files (`test_management_visual_contract.py`, `test_management_batch_composition.py`, `test_management_a02_projection.py`) BEFORE any L54 edit produced `7 failed, 64 passed in 0.40s` with the identical failure set:

- `test_exact_both_parent_projections[parent-app.js]`, `[parent-index.html]`, `[batch-app.js]`, `[batch-index.html]` — current static assets (LF-normalized sha256 `2a68f72e…` for index.html, `07264d24…` for app.js) do not match the pinned `ui-i-composition-v1` `merged_sha256` values.
- `test_all_94_composed_package_members_and_mirrors_are_closed` — inventory drift: files added by other lanes (e.g. `src/nexus/providers/*`, `src/nexus/management/state_recreation.py`, `__pycache__`) are not in the pinned 94-member evidence chain.
- `test_only_reviewed_workspace_delta_is_projected[app.js]`, `[index.html]` — same stale-pin drift via the A02 projection oracle.

After the L54 edit the failure set is unchanged (same 7 nodeids; 49 + 15 = 64 passed reconciles with baseline). These failures predate this lane, stem from source-custody evidence pins lagging later landed workspace changes, and repairing them would require regenerating pinned evidence JSON files that are outside this lane's write boundary. They are recorded here as-is for the orchestrator; no oracle was weakened or bypassed.

## Non-claims (explicit)

- **Register untouched**: `UX-ACCEPTANCE-REGISTER-v1.json` NOT modified; Q02 disposition stays exactly as recorded (the L48 check-6 deviation note remains; closure/re-judgement is orchestrator/register territory). CURRENT-STATUS.md and ledger files untouched.
- **No browser re-verification**: this lane proves the static markup carries `tabindex="-1"`; it does NOT claim the running preview's focus behavior changed. The Docker preview was not touched (no container/image/volume operations, no rebuild); its bytes remain pinned.
- `favicon.ico` → 401 finding from L48 check 9 is NOT in scope and was left untouched.
- No credential value was written to any artifact (scan below); no private source, logs or conversation evidence included.
- No commit, no push, no merge; orchestrator commits.

## Credential scan

Regex scan (`Bearer …`, `(password|passwd|secret|api[_-]?key|credential)\s*[:=]\s*"<literal>"`) over all changed files and every evidence artifact: **no credential-like literals found**.

## Paths written (boundary)

- `src/nexus/management/static/index.html` (1 attribute added)
- `nexus/management/static/index.html` (identical mirror change)
- `tests/test_management_visual_contract.py` (3 assertions added to one existing test)
- `docs/web-control-centre/skip-link-focus-fix-l54-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/skip-link-focus-fix-l54-20261211/`: `before-state.txt`, `diff-l54.patch`, `mirror-parity-l54.txt`, `test-visual-contract-l54.txt`, `test-mirror-parity-nodeids-l54.txt`, `test-pinned-hash-suites-after-l54.txt`
