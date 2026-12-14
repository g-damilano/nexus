# Option B providers test maintenance — stale Set-pin update record (2026-12-14)

**Status: test-maintenance applied and replayed green; handed back for coordinator's actual diff
review before checkpoint.** This is the bounded maintenance authorized by the coordinator after the
independent marker review PASS (`option-b-providers-final-independent-marker-retest-20261214.md`,
verdict PASS source-only conditional; §8 packet). This is NOT broad permission and NOT an oracle
weakening: only the 4 stale implementation-shape pins were replaced with the exact owner-scoped
expectations verified in that review. No behavior gate was deleted or relaxed.

## 1. Binding

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- All changes uncommitted and unstaged (`git diff --cached` empty). No stage/commit/status-register
  edit, no browser, no network, no Docker, no SSH, no stash, no native files touched.
- Source unchanged: `src/nexus/management/static/app.js` SHA-256 `523C59553CF7BD1AD51061522C26F0DA
  60C8516310C5E470F51F07AB85E31C36` (206,163 B) — the exact re-test pin; mirror byte-equal.
  `index.html` both trees `3AC2DBB5…` unchanged. No JS/index/mirror/old-harness/old-record edits.
- Frozen canonical H12 oracles untouched; sealed-pin 10-node RED set held (not fixed, no re-freeze).

## 2. The exact edit (one untracked file, four assertions)

Target: `tests/test_management_option_b_providers.py` — the only untracked provider test (§8 custody
finding: untracked `??`, NEW slice test, not a canonical frozen oracle). Pre-edit SHA-256
`FEA52734B8363FA8D6C98C33EB7F5AD4B357A51D6B4CA254A2841536DCBF5D20` (24,461 B, LF); snapshot retained
in the evidence capture command line. Exact diff:
`evidence/option-b-providers-test-maintenance-20261214/test-file-exact-diff.txt` (exit 1 = diff
present, expected). The four replacements match the §8 packet item-for-item:

| Pin | Test | Before (stale Set shape) | After (verified Map owner semantics) |
|---|---|---|---|
| 205–206 | `test_provider_operation_guards_pending_uncertain_and_closed_view` | `providerOperationAbandoned.has(row.id)` late-branch pin | `providerOperationAbandoned.get(row.id) === owner` (source 901–902 exact) |
| 422 | `test_residual_r2_pending_switch_marks_abandonment_and_reconciles_once` | `new Set();` declaration | `const providerOperationAbandoned = new Map();` |
| 427 | same | `providerOperationAbandoned.add(previous.id);` | `providerOperationAbandoned.set(previous.id, providerOperationOwner.get(previous.id));` (source 758 — marks with exact owner token) |
| 431 | same | `providerOperationAbandoned.has(row.id)` | `providerOperationAbandoned.get(row.id) === owner` (source 901/940) |

Accompanying (non-assertion) change: the comment line above pin 1 was corrected to describe the
owner-scoped mark ("the owner-scoped mark is consumed once by that result, and only while this
operation still owns the row"). Flagged here explicitly for the coordinator's diff review; no other
text touched.

Surviving pins unchanged, exactly as §8 directs: line 432 `providerOperationAbandoned.delete(row.id);`
(issue-time supersession + finally clear, source 884/903/941), line 434 `.clear();` (sign-out,
source 247), plus the Map-shaped pins in `test_repair_state_and_sign_out_cover_the_new_owner_tracking`.
Behavior gates (mutually-exclusive marking, pending fence, ownership/session fences, single-consume,
visible hold) all retained; implementation expectations replaced, behavior not deleted.

## 3. Replayed batteries (fresh exits, guard lines in every capture)

| Run | Result | Guard |
|---|---|---|
| Structural contracts (providers + workspace) | **50 passed, exit 0** — the prior 48P/2F now 50P | blocked events `[]` |
| Visual contract | **16 passed, exit 0** | blocked events `[]` |
| Marker-owner 40-gate harness (unmodified) | **40/40 passed, exit 0** | — |
| NEW independent Event H oracle (unmodified, actual harness, default live-src) | **16/16 passed, exit 0** — preserves fresh-staging behavior (old-failed-after-newer-owner never clears newer state, never cancels fresh staging; visible hold only) | — |
| Backend provider decision + library (`test_provider_settings_integration.py` + `test_provider_library.py`, tracked, unmodified) | **68 passed, exit 0** — fresh bounded count verification (not previously re-counted post-Map) | blocked events `[]` |

Convention honored: `python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`,
node direct (no browser/network/DOM engines beyond existing harness stubs). No full-suite/baseline/
full-cohort rerun (not necessary; only test shape was touched). The repair `--prefix` exit 2 stale
diagnostic was left untouched and is recorded as exit 2, NOT green. The frozen 60-assertion harness
stays at its 58/60 cumulative delta — retained, not waived, harness unedited. H12 ten-fail set held.

## 4. Custody (all hashes in `evidence/option-b-providers-test-maintenance-20261214/custody-hashes.txt`)

- Test file post-edit SHA-256 recorded; only the 4 pins + one comment differ from the pre-edit snapshot.
- Source/index both trees unchanged at the §-pin hashes above; both harnesses byte-identical to their
  producer custody values.
- Evidence dir: `docs/web-control-centre/evidence/option-b-providers-test-maintenance-20261214/`
  (7 captures, UTF-8 no BOM, CRLF, Command/Exit/Population|Mode/Captured headers).

## 5. Holds and limitations (unchanged)

- H9 in-browser qualification absolute; H12 sealed-pin hold absolute.
- Deployment/live, native-method authority untouched. No acceptance by inference; coordinator's actual
  diff review before checkpoint is the next authority.