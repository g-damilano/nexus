# SL-2 Update-Failure Preservation Contract — Lane L34 Receipt (2026-12-10)

Lane: BUILD lane L34, slice SL-2 "update-failure preservation contract for libraries".
Branch: `feature/web-control-centre-v01`. This lane is NOT the committer; nothing was
committed, pushed, stashed or checked out. The orchestrator is sole committer.

## HEAD custody

| Point | HEAD |
|---|---|
| Dispatch | `a494b45a095311da43a0ceb10cfe382619660db2` |
| Resume | `1702efa426ced44e7495190f6eae11c7081ba7d8` |
| Lane end (first readback) | `4067e09b52dda0f3928d5cf0aa8f5d5083d67e41` |
| Final readback at report | `d354dfe702038d3314fa091e6b62b55b7ae939e9` |

HEAD moved repeatedly during the lane due to concurrent-lane commits; all intervening work
preserved. This lane's files verified untouched and unmodified at final readback.
This lane's deliverables exist only in the working tree (untracked).

## Files created/modified

| File | Status | git hash-object |
|---|---|---|
| `tests/test_sl2_update_preservation_contract.py` | new (frozen oracle, 15 tests) | `7ae2ac29522ffb129b1aea64fc950da5c53d81a8` |
| `docs/web-control-centre/evidence/sl2-update-preservation-20261210/boundary-record.txt` | new | evidence |
| `docs/web-control-centre/evidence/sl2-update-preservation-20261210/hash-record.txt` | new | evidence |
| `docs/web-control-centre/evidence/sl2-update-preservation-20261210/replay-log.txt` | new | evidence |
| `docs/web-control-centre/evidence/sl2-update-preservation-20261210/source-verification-notes.txt` | new | evidence |
| `docs/web-control-centre/sl2-update-preservation-receipt-20261210.md` | new (this receipt) | evidence |
| `src/nexus/management/accounts.py` | **NOT modified** — zero source change | `b46ec1e46e313ed1a59f1578e3affa3bc03a2862` (== HEAD) |
| `nexus/management/accounts.py` (mirror) | **NOT touched** — mirror obligation not triggered | `b46ec1e46e313ed1a59f1578e3affa3bc03a2862` (byte-identical to src) |

**Zero source change outcome** (as anticipated, analogous to lane L28): the update-failure
preservation contract is already fully implemented by `AccountStore.save` over
`ConfigurationStore._transact`/_replace/rollback machinery. The new oracle freezes it.
Mirror equality preserved; no mirror write required.

## RED→GREEN facts (honest classification)

- **Run 1 (frozen oracle, first execution):** 1 failed, 14 passed, exit 1.
  Failure `test_cas_conflict_preserves_newer_winner_bytes` classified as **oracle defect**,
  not a source gap: the concurrent winner document legitimately contains both
  `Region:one` (initial save) and `Region:winner`; the oracle wrongly expected only
  `Region:winner`. The preservation assertions themselves (RevisionConflict raised,
  winner bytes preserved byte-for-byte) passed. Fix: corrected expected endpoint set to
  `{"Region:one", "Region:winner"}` plus explicit `"Region:loser" not in entries` — strictly
  stronger, not a weakening; no oracle assertion was removed or relaxed.
- **Run 2 (after oracle-defect fix, source still untouched):** 15 passed, exit 0 → **GREEN**.
- No source gap was found; `accounts.py` was therefore not edited (write boundary respected).

## Replay commands (exact, all via safe_pytest wrapper — never bare pytest at repo root)

Interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe`; guard line
**"Packaged imports: <repo>/src/nexus; offline guard active"** confirmed on every run;
offline guard blocked events `[]` on every run.

| Suite | Result | Exit |
|---|---|---|
| `tests/test_sl2_update_preservation_contract.py` (run 1) | 1 failed, 14 passed | 1 |
| `tests/test_sl2_update_preservation_contract.py` (run 2) | 15 passed | 0 |
| `tests/test_managed_credential_profiles.py` (unedited) | 48 passed | 0 |
| `tests/test_management_accounts.py` | 70 passed | 0 |
| `tests/test_management_accounts_review.py` | 19 passed | 0 |

Full command lines and per-run detail: `docs/web-control-centre/evidence/sl2-update-preservation-20261210/replay-log.txt`.

## Contract coverage (oracle, 15 tests)

Snapshot shape; legacy-state shape (`legacy_unmanaged`/`[]`); stale-revision CAS conflict
preserves bytes; concurrent-winner byte preservation with loser endpoints rejected;
atomic `os.replace` failure preserves bytes, leaves no temp leftovers, installs no rollback
token, leaks no secret into exception text, and is recoverable; malformed-input validation
errors preserve bytes; successful saves discard non-replayable rollback tokens
(`_rollbacks == {}`); defaults pinned (routing inactive, `live_verification: "not_run"`,
`durable_provider_accounts: False`, empty shipped catalogue). Full mechanics write-up:
`source-verification-notes.txt` in the evidence directory.

## Boundary and fixture statements

- Concurrent-lane dirty files observed and NOT touched (listed in `boundary-record.txt`).
- `tests/test_managed_credential_profiles.py` and all other existing tests: read-only, unedited.
- All fixture credentials synthetic (`synthetic-user`, `SYNTHETIC CA`, `*.invalid`); no credential
  literal or secret anywhere in this lane's output.
- No live update execution, no live VPN/network operations, no deployment; tmp_path fixtures only.
- The obligations map (§4) names `tests/test_managed_credential_profiles.py` in the SL-2 write
  boundary; lane instructions forbid editing it — resolved by using only the new scoped oracle.

## HOLD gates (unaffected)

H-1 (PIA redistribution), H-6 (private dataset/35 CRLs) and H-7 (download/update lifecycle)
remain HOLD. This lane's fixture evidence freezes the persistence contract only and is **not**
equivalent to, and does not advance, any HOLD gate. No method certification or human acceptance
by inference is claimed.

## Deviations disclosed

1. HEAD moved during the lane (concurrent commits); receipt pins dispatch/resume/end HEADs.
2. Run-1 oracle failure was an oracle defect fixed pre-closure; the frozen oracle's substantive
   preservation assertions were never weakened, and the fix strengthened one assertion.
3. Obligations-map write-boundary conflict (existing test file) resolved per lane instructions:
   new scoped test file only.