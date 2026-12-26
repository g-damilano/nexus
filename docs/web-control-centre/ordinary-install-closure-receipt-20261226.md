# Ordinary-install journey gap (b) recorded-closure receipt (2026-12-26)

Declaration-only slice: journey gap (b) `ordinary_install_procedure_composition`
recorded CLOSED under product-owner approval rec-0015, with an explicit
route-scope declaration. Evidence document for the CURRENT-STATUS count-154
entry. No acceptance claim: this is implementation evidence, not product-owner
or architect acceptance (rec-0015 `acceptance_check` remains PENDING).

## 1. Base and custody

- Repository HEAD at slice start and at commit time: `5fe6d55e74b4adabe97bb5b8a13395bfb6bdbc56`
  on branch `feature/web-control-centre-v01` (local HEAD == remote feature-branch
  `ls-remote` readback, re-verified immediately before staging).
- Pre-existing dirty state: 28 unrelated entries (modified logs
  `nexus_debug.log` / `nexus_info.log` plus untracked evidence files), fingerprinted
  at preflight and verified byte-untouched before/after this slice.
- This receipt is precommit evidence for the authorized seven-file feature
  commit (this receipt, the CURRENT-STATUS count-154 entry, the two scripts, the
  two updated test files and the one new test file), feature branch only, exact
  paths only. No merge to main, no live activity, no Docker engine contact, no
  exchange edits.
- H13 honored: no credentials, no private source, no personal paths, no raw
  conversation evidence, no owner verbatim quotes. Exchange records are cited by
  decision ID and neutral summary only.

## 2. Authority (recorded, private exchange)

- Shared exchange file resolved at revision 12 (read privately; not reproduced).
- rec-0015 (decision, approved): close journey gap (b) now on the direct/native
  server route as landed; requires an explicit route-scope declaration; the local
  Docker route composition is excluded from this closure and recorded as a new gap.
- rec-0016 (gap, open): local Docker route composition (`local_docker` route of
  gap (b) remains open as rec-0016).
- rec-0014 (acceptance, accepted): gap (d) closure accepted; named gap (b) as
  the next per-gap frontier with the route-coverage residual.
- The private Adaptive Role-Gated directive was verified by hash only at preflight
  (no private content published). Native method authority remains unavailable:
  G00 hold stands and was not bypassed.

## 3. Scope (exactly these files)

Production declarations (data-only flips):
- `scripts/management_bootstrap_journey.py` — MISSING_PIECES row (b):
  `closed: True`, `closure_authority: "rec-0015"`,
  `route_scope: {"direct_native_server": "composed", "local_docker":
  {"status": "open", "gap": "rec-0016"}}`. Stale docstring/comment text updated.
  `evaluate_journey` code unchanged (diff contains no hunk inside it); rows
  (a)/(c)/(d) untouched.
- `scripts/management_ordinary_install.py` — `JOURNEY_GAP_B` mirror carries the
  identical recorded state (plus its existing `journey_module` key); placeholder
  `closure_authority` replaced by `"rec-0015"`; stale docstrings updated.
  `procedure_projection` body unchanged: all FLAGS (including `gap_b_closed`)
  and the top-level `gap_closed` remain hardcoded False; `AUTHORITY` stays
  `PENDING_AUTHORIZATION`.

Test updates (obsolete pins only, no weakened checks):
- `tests/test_management_ordinary_install.py` — 3 pins updated + 1 test renamed
  (`test_journey_gap_b_is_open_fixed_data` ->
  `test_journey_gap_b_is_recorded_closed_fixed_data`) with a strengthened
  exact-dict pin including route_scope.
- `tests/test_management_bootstrap_journey.py` — obsolete pins updated only:
  `CLOSED_GAP_B_AUTHORITY = "rec-0015"` added; closed-row set now
  `["(b)", "(c)", "(d)"]`; serialized `"closed": true` count 2 -> 3; authority
  whitelist extended to the three recorded approvals; row (a) remains the only
  open row.
- New oracle-first test: `tests/test_management_gap_b_closure.py` (13 tests,
  mirrors the rec-0011 gap-(d) closure oracle precedent): exact row (b) pin,
  route-scope pin, enumeration states, both-projection mirror, all journey and
  install flags False, `PENDING_AUTHORIZATION`, unauthorized
  `missing_piece_closed` -> BLOCKED `gap_closure_unauthorized` at every stage
  with a forged-authority canary never echoed.

Documentation only (this receipt + CURRENT-STATUS count-154 entry). Nothing
else: no runtime, no docs index elsewhere, no exchange, no deployment.

## 4. Method holds (unchanged)

- `evaluate_journey` remains fail-closed: any fixture closure claim at any
  stage -> BLOCKED `gap_closure_unauthorized`; forged closure-authority canaries
  are never echoed.
- G00 native-method hold: unchanged; native method authority unavailable, not
  bypassed. G17 hold: unchanged. L20 bash-execution hold: unchanged.
- No Docker composition work (rec-0016 remains open); no live VPN/server
  activity; no main-branch merge.

## 5. Test evidence (Python 3.12.10, repository root, offline guard active)

Command form for every run (PowerShell, from the repository root):

```
$env:PYTHONPATH="<repo-root>"; & "<supported Python 3.12 interpreter>" -B -P scripts\safe_pytest.py -o addopts= -q <test-file>
```

Every run printed `Packaged imports: <repo>/src/nexus; offline guard active`
and `Offline guard blocked events: []`.

| Run | Scope | Result | pytest time | Exit |
|---|---|---|---|---|
| Baseline (pre-edit) | `test_management_ordinary_install.py` + `test_management_bootstrap_journey.py` combined | 64 passed | ~0.2 s | 0 |
| RED (oracle first, pre-flip) | `test_management_gap_b_closure.py` | 12 failed, 1 passed (the passing test is a both-states invariant) | 0.13 s | 1 |
| GREEN | `test_management_gap_b_closure.py` | 13 passed | 0.10 s | 0 |
| GREEN | `test_management_ordinary_install.py` | 16 passed | 0.08 s | 0 |
| GREEN | `test_management_bootstrap_journey.py` | 48 passed | 0.15 s | 0 |

Combined green population inside scope: 77 passed (13 + 16 + 48), all exits 0,
guard clean on every run.

## 6. Stale-pin failures outside this slice's edit population (7 total; frozen, not edited)

Two frozen test files outside the allowed population carry obsolete pins on the
pre-rec-0015 open-(b) state. They were run (read-only, guard active) and now
fail exactly on those stale pins. They remain byte-identical to HEAD; disposition
requires separate authorization (count-153 frozen-oracle precedent).

`tests/test_management_gap_d_closure.py` — replayed separately: **6 failed,
4 passed, exit 1**, guard `[]`, pytest time 0.10 s. Exact failing nodes:
- `::test_fixed_enumeration_preserves_all_recorded_states` (pins closed == [(c),(d)], authority subset {rec-0008, rec-0011})
- `::test_journey_projection_mirrors_the_recorded_gap_states[LOCAL-DOCKER-local]` (pins serialized `"closed": true` count == 2)
- `::test_unauthorized_closure_claim_is_blocked_at_every_stage[install]`
- `::test_unauthorized_closure_claim_is_blocked_at_every_stage[first_access]`
- `::test_unauthorized_closure_claim_is_blocked_at_every_stage[browser]`
- `::test_unauthorized_closure_claim_is_blocked_at_every_stage[service]`

Parametrization verification: the mirror test in this file is parametrized with
exactly ONE case (`("LOCAL-DOCKER", "local")`), unlike the new gap-(b) suite
which carries three profile cases; the stage-claim test is parametrized over the
four STAGES. 1 + 1 + 4 = 6, matching the recorded failure count.

`tests/test_management_first_access_handoff.py` — replayed separately:
**1 failed, 17 passed, exit 1**, guard `[]`, pytest time 0.09 s. Exact failing
node: `::test_journey_module_other_rows_remain_open` (pins row (b) open, exactly
two closed rows, authorities subset {rec-0008, rec-0011}).

Read-only pin search found no other affected pins:
`scripts/management_first_access_handoff.py` mirrors only row (c);
`scripts/local_docker_bootstrap.py` and `tests/test_local_docker_bootstrap.py`
reference gap (b) in prose only; no other test pins
`separate_orchestrator_decision` or the row (b) state.

NO full-green claim and NO acceptance claim: 7 stale-pin failures remain
recorded above; journey completion stays unclaimed (row (a) open; rec-0016
Docker-route residual open; rec-0015 acceptance pending).

## 7. Byte evidence (working tree at receipt time; all files pure LF, raw == normalized)

| File | Normalized bytes | SHA-256 | Working git blob |
|---|---|---|---|
| `scripts/management_bootstrap_journey.py` | 7,573 | `f0c1d33fbb183355127738e64d9434f18dee7d1046d8b799f239c154091534ab` | `9c0c96be611d83cb95ac5f2d887418998dfe9ca9` |
| `scripts/management_ordinary_install.py` | 13,942 | `942f9d609c0f05a47c50820e1cce155f86ef1db51b1ae48cd0ac5ca62650c5f6` | `d2d3b9862b3a70fb09b59940c430cc19c223bcb8` |
| `tests/test_management_bootstrap_journey.py` | 14,946 | `ae0caab16f522b3f00e6f1f16b240fac0d30e2a651d77195132d0513e932fb54` | `be09a4c9a61c6d25e04b50297b023dcf91f4961b` |
| `tests/test_management_ordinary_install.py` | 11,268 | `c4b5e544b490b61c5e4d4b00d6f514fdab658e6d856a1d5e69582b577de1217c` | `f6a43cd0277ac6a41307a3d088585de83deb6158` |
| `tests/test_management_gap_b_closure.py` (new) | 9,826 | `0cdc21028d923d3bbe828d70f91cd921080099a7d3398c1760c169f6004d8fee` | `984e992792a731881f6250b0c70fa20025b21263` |

## 8. Follow-up (2026-12-26): landed commit, two authorized pin extensions, docstring correction, final replay

Custody at follow-up time:

- This receipt was written as precommit evidence in an interrupted slice before
  the seven-file commit landed. The commit subsequently landed on the feature
  branch as `2226b1e18dfe1c558daf1220fb6dc2b8c6850a95` ("count-154: record
  journey gap (b) closure under rec-0015 (declaration-data only)"), observed
  during follow-up preflight; remote `ls-remote` readback matched local HEAD
  exactly, and `git show --stat` confirmed the commit contains exactly the
  seven §3 files (this receipt, the CURRENT-STATUS count-154 entry, the two
  scripts, the two updated test files and the new test file).
- Pre-existing dirty state re-fingerprinted before and after the follow-up
  edits: 28 entries / 220 files, manifest SHA-256
  `c9cd5a0a61d2f6219f7e48d29ae071c6a6f6a48bff5c74b3bf247793658a293b` -
  identical, byte-untouched. Working tree during follow-up: those 28 entries
  plus only the follow-up edits recorded below.
- Shared exchange re-verified READ-ONLY at revision 12 (`exchange_revision:
  12`); no exchange writes. Pinned directive re-verified by SHA-256 only
  (`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`,
  matches the handoff pin); native method authority remains unavailable -
  G00/G17 and L20 holds unchanged, not bypassed.

Retained §6 red failures, then two authorized pin extensions:

- §6 baselines replayed exactly before editing (Python 3.12.10 via
  `py -3.12`, repository root, `scripts/safe_pytest.py`, guard active):
  `tests/test_management_gap_d_closure.py` 6 failed / 4 passed exit 1 (0.14 s)
  and `tests/test_management_first_access_handoff.py` 1 failed / 17 passed
  exit 1 (0.13 s); guard `[]` on both runs; failing nodes identical to §6.
- Two authorized pin extensions (oracle extensions, not weakenings; all
  fail-closed assertions preserved - BLOCKED `gap_closure_unauthorized` at
  every stage, forged canary never echoed, all flags False,
  `PENDING_AUTHORIZATION`):
  - `tests/test_management_gap_d_closure.py`: obsolete row (b) pins now
    require the recorded closed state (`closed: True`,
    `closure_authority: "rec-0015"`, exact route scope
    `{"direct_native_server": "composed", "local_docker": {"status": "open",
    "gap": "rec-0016"}}`); closed-row set `["(b)", "(c)", "(d)"]`; serialized
    `"closed": true` count 3; authority whitelist {rec-0008, rec-0011,
    rec-0015}; stale docstring/comments updated. Test names and all gap-(d)
    checks unchanged.
  - `tests/test_management_first_access_handoff.py`:
    `test_journey_module_other_rows_remain_open` (name retained) extended to
    the post-rec-0015 recorded state - row (a) the only open row with no
    closure authority; exactly three closed rows; row (b) pinned closed under
    rec-0015 with the exact route scope above; authority whitelist extended
    to the three recorded approvals; stale header/inline comments updated.
- Pre-extension originals of both files remain byte-identical in git at
  `5fe6d55e74b4adabe97bb5b8a13395bfb6bdbc56` (neither file was touched by
  landed commit `2226b1e1`; pre-extension blobs
  `479180678e608b453d2aa348619eaad615db69a6` and
  `35bb4c46ce4693d38022e7f1a21cfc93155f5bcb` respectively).
- Docstring correction (comment-only; pins and checks unchanged):
  `tests/test_management_ordinary_install.py` oracle-area 7 previously still
  described row (b) as open fixed data; it now describes the recorded
  rec-0015 closed fixed data with the recorded route scope. Read-only pin
  search found no other affected pins in any suite.

Final individual replay (8 runs; Python 3.12.10 via `py -3.12`, repository
root, `python -B -P scripts/safe_pytest.py -o addopts= -q <file>`; every run
printed `Packaged imports: <repo>/src/nexus; offline guard active` and
`Offline guard blocked events: []`):

| Run | Scope | Result | pytest time | Exit | Guard |
|---|---|---|---|---|---|
| 1 | `tests/test_management_gap_d_closure.py` | 10 passed | 0.09 s | 0 | `[]` |
| 2 | `tests/test_management_first_access_handoff.py` | 18 passed | 0.12 s | 0 | `[]` |
| 3 | `tests/test_management_ordinary_install.py` | 16 passed | 0.11 s | 0 | `[]` |
| 4 | `tests/test_management_bootstrap_journey.py` | 48 passed | 0.15 s | 0 | `[]` |
| 5 | `tests/test_management_gap_b_closure.py` | 13 passed | 0.09 s | 0 | `[]` |
| 6 | `tests/test_local_docker_bootstrap.py` | 27 passed | 0.10 s | 0 | `[]` |
| 7 | `tests/test_deployment_bootstrap_legacy_path_separation.py` | 23 passed | 0.07 s | 0 | `[]` |
| 8 | `tests/test_direct_server_bootstrap.py` | 31 passed | 0.11 s | 0 | `[]` |

186 passed across the eight individual runs; all exits 0; guard clean on
every run. The two adjacent suites (runs 7-8) were previously only run
combined (54 passed); they are recorded here individually for exact counts.

Byte evidence (working tree at follow-up time; all files pure LF, raw ==
normalized; the four files not edited in the follow-up carry the identical
§7 identities):

| File | Normalized bytes | SHA-256 | Working git blob |
|---|---|---|---|
| `scripts/management_bootstrap_journey.py` | 7,573 | `f0c1d33fbb183355127738e64d9434f18dee7d1046d8b799f239c154091534ab` | `9c0c96be611d83cb95ac5f2d887418998dfe9ca9` |
| `scripts/management_ordinary_install.py` | 13,942 | `942f9d609c0f05a47c50820e1cce155f86ef1db51b1ae48cd0ac5ca62650c5f6` | `d2d3b9862b3a70fb09b59940c430cc19c223bcb8` |
| `tests/test_management_bootstrap_journey.py` | 14,946 | `ae0caab16f522b3f00e6f1f16b240fac0d30e2a651d77195132d0513e932fb54` | `be09a4c9a61c6d25e04b50297b023dcf91f4961b` |
| `tests/test_management_ordinary_install.py` (docstring correction) | 11,387 | `69022565ce7f5d97dc5d40fa87e4270eb1a8ff947a0717b3d3f78dd1099d2337` | `5e6969117fc07d2e309c64daf3b3a2b6c30f2d98` |
| `tests/test_management_gap_b_closure.py` | 9,826 | `0cdc21028d923d3bbe828d70f91cd921080099a7d3398c1760c169f6004d8fee` | `984e992792a731881f6250b0c70fa20025b21263` |
| `tests/test_management_gap_d_closure.py` (pin extension) | 8,874 | `3ccf4ef4ea84f831ea9ced74141b947a910abce71b2df82d4c87c5f7e07b96ab` | `256dbec88879b448de23bdeeac6b6fe7a93f6ae4` |
| `tests/test_management_first_access_handoff.py` (pin extension) | 16,876 | `d55b4300580e18f37ae4f92eca7b0c7e4c2300cc6e7b003184da4e15d8634794` | `d514016c339e7e2ef5f6108d933061215e0a12d8` |

Holds and no-acceptance: rec-0015 acceptance remains PENDING; rec-0016
(local Docker route composition) remains open; row (a) remains open - journey
completion stays unclaimed. This precommit evidence covers only the two
extended suites, ordinary-install test docstring, receipt and status entry.
No main, runtime or deployment changes.