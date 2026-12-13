# Account change review — independent exact-commit replay (2026-12-12)

**Verdict: DONE.** Independent replay of the frozen ACR workflow at the exact
committed candidate reproduced the producer's green result with zero mismatches,
zero oracle mutations and clean custody. This is a bounded replay record, not
acceptance: no held gate is promoted, no whole-integration claim is made, and
native-method/installed/UI/live authority remains separate and unclaimed.

- Commit: `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` ("feat(management): add
  reviewed account credential changes"), parent `fa80de9c6c07455510522e7990ae2e69f05b8439`,
  branch `feature/web-control-centre-v01`. HEAD verified before any test action.
- Binding: original ACR contract + clarification `a0ab3725295ec01c29db82f2c58e9dac59c84742`
  (D1 scope-drift consumption order resolved); frozen ACR-I01–12 oracles from
  `account-change-review-validation-20261211.md`. Prior precommit reviews are
  explicitly not acceptance and were not treated as such here.

## 1. Commit enumeration (Git authority)

`git diff --name-only fa80de9c..e4a4843e` enumerates **exactly 24 files**:
1 receipt + 18 evidence documents + 4 mirror sources (`src/nexus/management/`
and `nexus/management/` accounts.py/server.py) + 1 new test file
(`tests/test_account_change_review.py`). Every changed file falls inside the
producer-owned path set recorded in `candidate-identity-acr09.json`
(`owned_uncommitted_paths`). The suspected 25th file does not exist in Git;
Git enumeration matches the producer's stated 24 and is treated as authority.
No unowned or unexpected file entered the commit.

## 2. Manifest custody verification (pre-run and post-run)

The reviewed 19-row manifest
`docs/web-control-centre/evidence/account-change-review-20261211/hashes-acr09-corrected-before.json`
(own SHA256 `29CF5B596336EECDB3DB9AD9EF0C5E8A0EEADB10FC8F8D4804CB0EFD3F33CC49`)
was verified row-by-row before replay and again after replay, checking each
row's working-tree SHA256 **and** its committed blob (`git ls-tree HEAD` for
repo paths; `git hash-object` for the external plugin path):

- **Pre-run mismatches: 0. Post-run mismatches: 0.**
- Core identities confirmed: accounts both mirrors
  `70C09247431087F327645DCD0FFE7FF9CB705FDD9A084EBB2009AF1BD1FBDA26` / blob
  `3be46aab…`; server both mirrors unchanged `D8188CC9…` / blob `5e986a07…`;
  ACR test `59C6D36339DBCA27D0BDCFB38FB157BC916F5100671CD9483E543E0971CB6E51` /
  blob `bc028b7c…`. Mirror equality holds byte-for-byte at commit level.
- Qualified preload `H:\nexus-fullsuite-wt\zt_real_loguru.py` SHA256
  `C56915F7E8765FE99F28C3DAFCC5607464F39E7070696E6806AED7C45A279934` verified.
- Canonical harness `scripts/safe_pytest.py` (blob `dbce382a…`) unchanged, as
  is `scripts/egress_diagnostic_test_cleanup.py`.

## 3. Invocation recovery and population

The exact invocation was recovered from the committed
`safe-execution-summary.json` (`command_prefix`, `environment`, `qualified_preload`)
and the baseline population definition (`baseline_population`): interpreter
`J:\GitHub\nexus\.venv\Scripts\python.exe` (Python 3.12.10), `-B -P
scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin
-p zt_real_loguru -p scripts.egress_diagnostic_test_cleanup`, with
`PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`, `PYTHONIOENCODING=utf-8`,
TEMP/TMP pointed at the approved OpenCode temp directory. Nothing was invented;
no invocation drift was introduced.

Population recomposition via collect-only with the exact prefix:

| Component | Collected |
| --- | --- |
| 4 affected files full (accounts 97, accounts_review 19, accounts_http 44, accounts_integration 1) + 2 pinned node ids (`test_provider_setup.py::test_changed_inputs_expire_sample_proof`, `test_management_server.py::test_mutations_need_origin_and_csrf_and_no_query_tokens`) | **166** (matches producer baseline exactly) |
| `tests/test_account_change_review.py` full | **78** |
| Total | **244** |

The commit modified none of the six baseline test entries, so the producer's
166-case affected population is identical at `e4a4843e`; no population drift.

## 4. Replay result

**244 passed, 1 warning, 11.32s, native exit 0, offline guard blocked events [].**
First failed result: **none** — zero failures, zero errors, zero skips beyond
the frozen population, and no oracle was weakened, reordered or waived. The
single warning is the retained aiohttp `NotAppKeyWarning` in the existing
integration case, matching the producer's retained warnings. The producer's
244-passed claim for this candidate is now independently reproduced at the
exact commit; the historical 242/243 counts remain unverified producer history.

Raw capture retained in the approved temp directory only:
`account-change-review-independent-replay-e4a4843e.txt` (4094 bytes, SHA256
`2B1682831E3ABEB8E895ED69DDAA2D3C83A3B25BBF8C6BE44AA574EDF86B5706`). Full
enumeration of the 78 ACR node ids retained alongside it
(`indep-acr-nodeids.txt`, SHA256 `807E767124AD2984A78990636C787752D1E3E6F9B17724A4304ACD73834D95B2`).

## 5. ACR08 and ACR09 defect coverage

Both discriminating regressions are inside the frozen 78-case population and
were selected and passed in this replay:

- **ACR08 (wall expiry across final config read):**
  `test_final_config_read_wall_expiry_prevents_save_and_consumes_plan` — passes.
  Source ordering confirmed at the committed candidate: final config read →
  `_review_fresh` → final wall `authorized()` → post-auth `_review_fresh`
  recheck → save boundary (`src/nexus/management/accounts.py` confirm_change).
  The red-phase observation (503 / one save / changed bytes, versus required
  401 / zero saves / unchanged / consumed) is producer history recorded in
  `safe-execution-summary-acr08.json`; it was not re-executed here because a
  red reproduction requires mutating the candidate, which this lane forbids.
- **ACR09 (review age crossing the 60s monotonic bound during authorization's
  synchronous `load()` I/O):**
  `test_admin_load_crossing_review_age_during_final_authorization_prevents_save` —
  passes. The post-auth `_review_fresh` recheck before the save boundary is the
  committed correction. Red-phase observation (200 / one save / changed bytes,
  versus required 409 `account_review_expired` / zero saves / unchanged /
  consumed) is producer history in `safe-execution-summary-acr09.json`.

Both defects are therefore covered by the committed discriminating tests within
the exact-commit replay; coverage is behavioral (green at the corrected
candidate), not a fresh red reproduction. The ACR08 reordering of final
wall-auth relative to final config read remains a producer sequencing
refinement to be recorded in the contract trail; it is not re-adjudicated here.

## 6. Frozen-oracle coverage (ACR-I01–I12)

All 78 ACR cases executed and passed, so every frozen oracle is exercised by
passing tests. The oracle→test mapping below is **reviewer inference** from the
frozen oracle text plus the enumerated node ids (the validation doc froze
oracles but did not enumerate test names); the full mapping is recorded in
`evidence/account-change-review-independent-20261212/replay-summary.json`:

- **I01 consumed route:** actual preview→confirm canonical save, one-use/replay (`test_actual_review_exact_impact_confirm_canonical_save_and_bindings`, `test_double_confirmation_cancel_and_owned_logout`).
- **I02 impact truth:** exact intersections, zero-match, no inference (`test_actual_review_exact_impact_confirm_canonical_save_and_bindings`, `test_zero_saved_matches_unbound_selection_and_same_plaintext_reencrypt`, `test_privacy_no_runtime_effects_mirrors_and_unbound_selection`).
- **I03 slot admission:** supersede/failed-predecessor/foreign-busy/wrong-token (`test_same_owner_replace_failed_preview_foreign_busy_and_wrong_token`, `test_preview_strict_no_secret_admission_preserves_existing_plan[0-9]`).
- **I04 consume first:** take before ack/secret validation, shape failure non-consumption, duplicate-confirm ceiling; D1 scope row frozen per `a0ab3725` (`test_matching_confirmation_takes_before_ack_and_secret_validation[0-7]`, `test_confirm_shape_failure_does_not_consume[0-5]`, `test_double_confirmation_cancel_and_owned_logout`, `test_taken_plan_scope_or_original_revision_drift_cannot_replay`).
- **I05 exact60:** 59.999/60/-1/nan/inf/None/True clock cases, invalid creation ticks, expiry during costly validation, plus the ACR09 age-during-I/O regression.
- **I06 original CAS/scope:** seven drift dimensions + stable owned-scope diagnosis (`test_taken_plan_scope_or_original_revision_drift_cannot_replay[*]`, `test_stable_owned_scope_read_diagnosis[False/True]`).
- **I07 full static evidence:** selected missing/blocked/hash, unselected add/remove/hash, alias, timestamp-only (`test_complete_static_inventory_is_bound_and_timestamps_excluded[*]`).
- **I08 authorization timing:** authority rechecks across await/costly validation, pre-publication delivery cleanup, plus the ACR08 wall-expiry regression.
- **I09 encryption/bindings:** canonical key decryption, binding metadata exactness, same-plaintext reencryption (`test_actual_review_exact_impact_confirm_canonical_save_and_bindings`, `test_zero_saved_matches_unbound_selection_and_same_plaintext_reencrypt`, `test_privacy_no_runtime_effects_mirrors_and_unbound_selection`).
- **I10 uncertainty:** invoked-save failure classes with consumed token and no retry (`test_invoked_save_uncertainty_consumes_no_retry_and_records_actual_commit[before_save_work/replace/readback/after_save/serialize/auth/cancel]`).
- **I11 privacy/admission/cancel:** strict secret-field rejection, shape failures, JSON/media/security ordering, cancel without config/profile reads and no undo.
- **I12 compatibility/no effects:** unchanged existing GET/PUT/save/load semantics (the 166-case baseline population passing), mirror equality, poisoned-dependency no-effects.

No oracle reached a state other than pass; none was skipped or weakened.

## 7. Post-run state and lane hygiene

- Post-run manifest re-verification: 0 mismatches (Section 2).
- `git status` shows no modification to any committed file, no staging, no
  commit, no push, no merge, no hook change by this lane. The only additions
  are this lane's two owned files: this report and
  `docs/web-control-centre/evidence/account-change-review-independent-20261212/`.
- The untracked inventory-report draft and the separate-lane untracked
  inventory-report source/test/evidence files present in the working tree
  during this session were left untouched; they are outside the frozen
  population and the harness, and the offline guard recorded no events.
- Documentation index/status/register were intentionally not updated: this
  lane's write boundary is the two owned files above.

## 8. Limitations

1. Oracle→test mapping is reviewer inference, not a producer-frozen table.
2. Red-phase reproductions were not re-executed (would require mutating the
   candidate); coverage is via the committed discriminating tests.
3. Producer historical counts (242/243) remain unverified; only 244 was reproduced.
4. Single-reviewer replay; not multi-agent independent review.
5. Collect-only runs emit a known isolated-tempdir cleanup PermissionError
   note (also present in producer captures); run exit codes are unaffected.
6. This replay is not acceptance: no held-gate promotion, no whole-integration
   green claim, no native-method/installed/UI/live authority claimed.

## Evidence

- `docs/web-control-centre/evidence/account-change-review-independent-20261212/replay-summary.json`
- `docs/web-control-centre/evidence/account-change-review-independent-20261212/README.md`
- Raw capture and node-id enumeration retained in the approved OpenCode temp
  directory (hashes recorded above); not copied into the repository.