# Password-First Management Test Migration — Full-Suite Replay Receipt — 2026-12-13

Increment: completion of the test-side password-first management-test migration (bootstrap-token
login-flow removal; `manager.sessions` token-store seams → canonical admin-store seams) and its
definitive full-suite replay against the 7-name AMBIGUOUS-H12 floor at HEAD
`945d80bc0ffd80de34d186d5368508f900b0f433`. **Not committed** — no stage/commit/push/merge/deploy;
all changes remain uncommitted on `feature/web-control-centre-v01` (48 modified + 18 untracked at
recording time, the 18th being this receipt itself).

## Scope

This slice's completion files (edited this session; SHA-256 measured at replay time):

| File | Fix | SHA-256 |
|---|---|---|
| `tests/test_account_change_review.py` | inert-revocation seams (`admin.revoke`), 43-char CSRF values, wall-clock test | `37356026FE5AC854C62F3374667CAE42DF5D00E1CF2AB9DAB1E474D00DB6C88F` |
| `tests/test_provider_saved_account_reuse.py` | inert-revocation seams, no-save facts oracle excludes the test's own revoke rewrite of `admin-auth.json` | `2928255ACC4BDF453A7F6B2413401E511FE90A8782372D6AB79AD40920BA8A8A` |
| `tests/test_runtime_log_query.py` | inert-revocation seams, 43-char CSRF mutation value | `D92B70F4D2E08A1CABBC848EE06D9C956C18BC35C1F5C3C1700759E84930CDC8` |
| `tests/test_history_recovery.py` | stale baseline-import migration | `4F92BC11A4F01DC99339B0B95C8E646331363A9DF82014661635E73A80B87CD2` |
| `tests/test_management_conflict_workspace.py` | stale baseline-import migration | `D941425B0260AFA42AD4179A3DA11FCF04389660E4035B1771F5CCDE397D56DC` |

All five hashes measured twice (pre- and post-replay); the files did not change between the two
measurements.

Broader footprint at replay time (uncommitted worktree, prior work in the same campaign, preserved
and not re-claimed here): 35 modified `tests/*.py` files and 4 untracked test files including
`tests/test_password_first_setup.py` (19 tests, created 16:35 before both full-suite runs). The
parallel in-progress src first-time-password work (`src/nexus/management/bootstrap.py`,
`container_transport.py`, `server.py`, `static/app.js`, `static/index.html`) is present in the
worktree and is **not** claimed by this receipt (consistent with
`current-source-native-packaging-receipt-20261213.md`'s parallel-work note).

## Method (exact, replayed this session)

- Canonical harness: `scripts/safe_pytest.py`; packaged `<repo>/src/nexus` imports; offline audit
  guard active.
- Guard self-check: **PASS** (exit 0 — asyncio internal socketpair allowed; application
  bind/connect/DNS/process blocked before execution).
- Environment: `PYTHONIOENCODING=utf-8`; `PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`;
  fresh `LOGR_FACTS` from `scripts.management_replay_preformat_provision.provision_logr_facts()`.
- Plugins: `-p pytest_asyncio.plugin -p zt_real_loguru` (the real-loguru preload is required:
  `tests/__init__.py` installs a dummy loguru otherwise).
- Invocation quirk (measured): `safe_pytest.py` defaults to `["tests"]` **only when no arguments
  are passed at all** (line 172). Passing flags without a path collects from the isolated temp cwd
  (empty) → exit 5, "no tests ran". The canonical full-suite invocation must pass `tests`
  explicitly:
  `python -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests`

## Replay evidence

### Before (tests not yet migrated; 2026-12-13 17:06)

`C:\Users\giaco\AppData\Local\Temp\opencode\fullsuite-password-first-20261213.txt`
SHA-256 `C7901CEEE98F06F8283560A530E6A75F4475F298C72A3C3D5444C9CC85636065`

> 660 failed, 4061 passed, 8 skipped, 4 deselected, 8 warnings in 142.94s (0:02:22)
> Offline guard blocked events: []

### Intermediate (5 completion files, after the facts-oracle fix)

> 316 passed, 1 warning in 57.17s — exit 0; Offline guard blocked events: []

### After (full suite, current migrated tree)

`C:\Users\giaco\AppData\Local\Temp\opencode\fullsuite-password-first-after-20261213.txt`
SHA-256 `BD4CD53AFF0AEE24E7831950CBB450FB244E8E496DC13127B970E9EDD2B41EF8`

> 7 failed, 4715 passed, 8 skipped, 4 deselected, 8 warnings in 233.82s (0:03:53)
> Offline guard blocked events: []

Collected-population delta: before 4733 (660+4061+8+4) vs after 4734 (7+4715+8+4); the +1 comes
from test-side edits during the migration (parametrized population), not from suite restructuring.

## Floor comparison — zero new failures

The 7 failures are exactly the known AMBIGUOUS-H12 family (BLOCKER-REPORT-20261211.md H12;
CURRENT-STATUS.md L17 groups). Verified failure reasons are static-asset hash / projection drift
against sealed composition proofs — not auth-migration breakage:

1. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]` — `matches_projection('app.js', …)` is False (workspace `static/app.js` drift).
2. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]` — same drift family.
3. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]` — `sha256(data) != proof()["files"][name]` (line 45).
4. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]` — same.
5. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]` — same.
6. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]` — same.
7. `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed` — the handoff floor listed `test_all_67_composed_package_members_and_mirrors_are_authorized`; on this branch that slot evolved (committed state, `test_management_batch_composition.py:62`, no uncommitted diff for this test) into the 94-member closure check. Same AMBIGUOUS family; same pin-drift reason.

All 7 remain **HOLD** pending authorized sealed-evidence re-freeze; no in-place refresh and no
weakened oracle was performed (H12). None of the 7 relates to the password-first migration; every
management test exercising the migrated seams passes.

## Interpreter deviation (measured)

- Local: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`, Python 3.12.10;
  pytest 9.2.0; loguru 0.8.0; aiohttp 3.14.5.
- Campaign-pinned interpreter `J:\nexus-fullsuite-wt\...python.exe`: **missing** (`Test-Path`
  False; no `J:` drive). The local supported interpreter was used; deviation recorded, not
  silently absorbed.

## Observations (honest notes)

- `src/nexus/management/server.py` still retains the legacy in-memory `self.sessions` dict for the
  **unconfigured** state; configured mode delegates to `admin.session()` (lines 254–265). Removal /
  qualification of the legacy path belongs to the in-progress src first-time-password work, not to
  this test slice.
- `tests/test_public_status_observation.py` retains `manager.sessions` use as a non-interference
  sentinel for the public `/status` route (it performs no login); deliberately outside the
  login-migration scope and passing.
- `tests/test_inventory_report_http.py` uses `manager.inventory_review.sessions`
  (`ReviewSessionStore` orchestrator) — a different store, not the auth token store; untouched.
- The no-save oracle in `test_provider_saved_account_reuse.py::test_uncertainty_...[delivery]` now
  allows exactly `admin-auth.json` to change (the test's own revoke seam persists to the admin
  store); every other state file must match byte-for-byte. This is faithful: revocation is a
  legitimate auth-store write, not a saved account write.
- Temp capture paths are best-effort (temp lifetime); the exact summary lines, failure names, and
  hashes are inlined above so the receipt stands on its own.

## Not performed

No commit, stage, push, merge, deploy, or live operation. The 7 AMBIGUOUS tests stay known-HOLD.