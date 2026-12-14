# Provider sample outcomes — independent DELTA retest (P6 correction) — 2026-12-14

Review ID: NEXUS-P6C-INDEP-20261214-01. Reviewer: independent OpenCode session (single-agent review; not an independent-agent review). Scope: bounded delta review of the P6 profile-admissibility correction pass at HEAD `87f0f97769d2551aff87e93f15573d3f88ea94e0` (uncommitted working-tree diff), superseding the profile-exception expectations of the prior review `provider-sample-outcomes-independent-20261214.md` (which remains as a historical characterization record; its Finding F1 is now closed by the producer's erratum, verified below).

## 1. Verdict

**PASS_SCOPED_SOURCE_ONLY** — no required repair. The correction pass closes the named profile bug at source-admission level: with a well-formed authorized context, EVERY profile-admissibility failure classifies `SampleResult(attempt_id, "unsupported_profile", True)` resource-free, with no quarantine and no `ProviderSetup` cleanup hold; malformed CONTEXT/credential/auth denials keep their fixed exceptions, checked before classification, never relabeled.

This asserts **only** source-level offline correctness. It asserts **no** overall READY, no live/deployment authority, no H9/H12 or real-host closure, no default wiring of `credentials_rejected`/`unsupported_profile`, and no claim that all five outcomes (incl. `network_error`/`tunnel_error`) are exercised or qualified. The verifier remains default-unwired.

## 2. Subject, hashes, mirrors

- HEAD `87f0f977` unchanged; `git status` shows exactly the documented 7 modified files (contract, executor pair, verifier pair, two test files). Stash@{0} (Parked22, `b2f44a8e`) untouched; untracked native-replace files (`scripts/management_native_replace_transaction.py`, `tests/test_management_native_replace_transaction.py`, evidence/docs dirs) untouched. No commit, stage, stash, status/register edit, network, browser or Docker in this review.
- All 10 rows of the receipt's authoritative hash table (lines 101–112) machine-verified against disk, all full 64-hex:
  - executor pair `6b58cb951a3319cd8f1175ce5db3c329da0484002ba0ea3686870076ed50f1e4` (117019 B) — **unchanged** from the previously reviewed typed-branch state;
  - verifier pair `742a3dae693789372c132d0e765d2099aa36b1116e16f6af6a8c505c1d4f8bba` (43155 B) — corrected source;
  - `tests/test_connection_executor.py` `9a0751d5…` (62652 B, unchanged this pass); `tests/test_provider_sample_verifier.py` `46ab74dc…` (60532 B);
  - `red.log` `1716bb1ed9fb98a811667ead57d710466abb69fd6befd61ee545ce32e1312ad0` (53226 B); `green.log` `b1d0339f08f5ce35493a39082595328b53cd328eef34fc61a0a1adc5253b926f` (2310 B); `red-correction.log` `7ae6953b…` (59370 B); `green-correction.log` `1a270be1…` (2472 B).
- Mirror discipline: `git hash-object` — executor blob `3c879983cdd2b989100f4e8fa40ee8c3c31303d6` (both copies), verifier blob `5cb10ffca9cb0f6de10381002028804d47a9da95` (both copies) — the 4 source files are pair-identical. No static mirror pair appears modified in `git status` (only the two P6 module pairs under `nexus/`), so the 7 static mirror pairs are unchanged.

### Prior Finding F1 — CLOSED

The receipt's Erratum F1 (lines 66–71) is append-only, preserves the corrupted historical lines verbatim, and its two authoritative values match the files on disk exactly (independently recomputed above). The prior review's required producer-side repair has been applied correctly. The P5 source-claim erratum (lines 73–75) likewise matches the prior review's correction: P1–P5 closed at the `b4708877` candidate under independent PASS_SRC_ONLY (CURRENT-STATUS line 5026), the new typed auth branches ride the same authority guard, and neither erratum claims READY, live qualification or all five network outcomes.

## 3. Source boundary — actual read

- `__call__` order (lines 578–591): prior-target/quarantine gate FIRST (`sample_cleanup_required` — a retained quarantine blocks new requests even for unsupported profiles), then `_check_context`, then `_profile_admissible` → `return SampleResult(context.attempt_id, "unsupported_profile", True)` BEFORE `_namespace_identity()`, boot identity, lock, workspace or spawn.
- `_check_context` (288–312): type(context) is SampleContext; identity fields (non-empty, ≤4096, no ord<33); password shape (non-empty, ≤4096, no CR/LF/NUL); profile TYPE is bytes; `cancelled` is an `asyncio.Event`; cancelled-not-set; `authorized()` is exactly `True`. Fixed exceptions: `sample_context_rejected`, `sample_credentials_rejected`, `sample_profile_rejected` (type only), `sample_cancelled`, `sample_not_authorized`. Cancel/auth checks precede any profile classification.
- `_profile_admissible` (314–343): empty, >128 KiB, NUL, `PRIVATE KEY` marker, invalid UTF-8, denied directives (`_PROFILE_DENY` incl. script/up, comment lines skipped), then the authoritative `public_profile` gate (ValueError → False). Admissibility only — never context or authorization.
- Child (786–847): `public_profile(raw)` safety gate unchanged (810); `try/with chdir(frozen.parent): await executor.connect(endpoint)` now wrapped by `except OpenVPNAuthenticationRejected:` emitting the exact `{"nonce", "state": "auth_rejected"}` frame and returning; the enclosing `finally` still shuts the engine down and deletes the bundle. No raw OpenVPN output or credential bytes in the frame.
- Parent negative branch (625–680, unchanged text): accepts only `set(reply) == {"nonce","state"}` with current nonce and `auth_rejected`; `_cleanup_proof` failure → `_hold("sample_cleanup_unconfirmed")` + raise (custody retained); synchronous `_authority_intact` recheck → `sample_result_revoked` (no result); then `credentials_rejected`. No check/close commands after the negative. Stale/wrong frames → `sample_worker_rejected` → conservative `sample_inconclusive` fence.
- `provider_setup.py` unchanged (not in `git status`; receipt line 84/§12 confirm). The correction removes the unnecessary global cleanup hold for pre-allocation classifications without touching the fence logic.
- Diff accounting: verifier −14 lines are all accounted for — relocated checks (still present in `_check_context`, read above), the old narrow `public_profile`-only gate replaced by the typed result, the child import line extended, and the child `chdir`/`connect` pair re-emitted inside the new try. Executor −2 lines are the old bare `if "AUTH_FAILED" in upper` substring branch replaced by the bounded-token typed branch (adjudicated in the prior review; executor hash unchanged since). Test-verifier −4 lines: the disclosed `profile=b"client\n"` fixture correction, the `pytest.raises` + call pair in the changed unsafe-profile test, and the trailing-newline assert re-emission. No new `skip`/`skipif`/`xfail` anywhere in the test diff (grep-verified).
- Fixture (tests 33–62): throwaway self-signed ECDSA P-256 CA generated in memory; only `cert.public_bytes(Encoding.PEM)` is embedded in the profile — the private key is never written or persisted. ✓

## 4. Changed expectations — verified, not weakened

- `test_unsafe_profile_is_rejected_before_spawn_with_trivial_cleanup` (314–329): the denied-directive profile now returns the typed result; the test asserts `SampleResult`, `outcome == "unsupported_profile"`, `cleanup_confirmed is True`, no spawn, no inspections, empty workspace, no quarantine, no target — REJECTION semantics retained with a STRONGER assertion set (result shape + cleanup flag) than the old raises-only check.
- `test_p6_unsupported_profile_never_masks_context_or_auth_rejection` (1258–1271): password-CRLF and non-bytes-profile still raise `ProviderSampleVerifierError`; the denied-script profile maps to `unsupported_profile` + `cleanup_confirmed is True` + no spawn. Boundary preserved in both directions.
- New correction tests (1351–1464): 6 parametrized admissibility cases with the full zero-allocation set (incl. `_phase_deadline is None`); auth-denial-before-classification (`sample_not_authorized` with an inadmissible profile); cancelled-before-classification (`sample_cancelled`); 6 malformed-context fixed-exception cases + non-`SampleContext`; real-`ProviderSetup` denied-script case reaching phase `unsupported_profile` with NO `_cleanup_hold`, no spawn, cannot complete. `test_p6_typed_outcomes_reach_real_provider_setup_without_fence` (1275–1337) covers both phases (unsupported + credentials_rejected) without fence, both blocked from completing.
- Typed AUTH_FAILED/generic-RTE/nonce/cleanup/revocation cases are untouched (executor hash identical; test-executor hash identical) and all remain in the passed set (§5).

## 5. Declared cohort — executed exactly once

Command (system Python 3.12.10, harness per receipt):

```
python scripts/safe_pytest.py tests/test_provider_sample_verifier.py tests/test_connection_executor.py tests/test_provider_setup.py -q
```

- Collection (`--collect-only -q`, separate, exit 0, guard `[]`): verifier **87** + executor **41** + provider_setup **32** = **160**. The 2 canonical `test_spawn_openvpn_*` deselections are unchanged (harness `NETWORK_TESTS` untouched; executor collects 43, 41 execute) — not new skips.
- Result: **160 progress dots (72 + 72 + 16), `[45%]`/`[90%]`/`[100%]`, zero F/E/s/x/X characters, native exit code 0 observed at run time, guard `Offline guard blocked events: []`**. Log sha256 `ba454d3b6476003e1307626d1dfa3a35f08f8543f85d8c0a92dca9dec9dcc7d8` (4516 B).
- Capture caveat (honest record): the final `160 passed, 2 deselected` stdout line is absent — PowerShell wrapped pytest-asyncio's stderr deprecation warning into a `NativeCommandError` record and the redirect lost the last stdout line (same artifact as the prior review; the record is visible in the log). Exit 0 + 160 collected dots with zero failure/skip characters is decisive.
- Log redirection: `safe_pytest.py` strips all `NEXUS_*` env vars and chdirs into an isolated tempdir before importing nexus, so loguru file sinks land in the isolated temp — tracked `nexus_debug.log`/`nexus_info.log` verified byte-identical before and after the run (sha256 `993c6a7a…`/`04a1ee62…` unchanged; `git status` clean for both). No restore was needed and no user data was touched.
- Producer evidence (not rerun): `green-correction.log` shows `160 passed, 2 deselected, 5 warnings`, guard `[]` — matching this independent run exactly. `red-correction.log` shows `9 failed, 78 passed` (= the 87-item verifier file against the un-refactored source), exit 1, guard `[]`; the 9 FAILED lines are exactly the 6 parametrized admissibility cases + the 2 disclosed changed expectations + the denied-script cleanup-hold case; auth/cancel/malformed precedence cases passed at RED (absent from the FAILED list), matching the receipt's claim.
- No full-suite rerun, no uncanonical loguru collection probe (the 8 pre-existing `loguru._datetime` collection errors stand as recorded harness/environment artifacts, unrelated modules).

## 6. Independent delta probes — 32/32 PASS

`p6c-delta-probes.py` (sha256 `b5aff840a9eaf38f9f86e060f80bd7c7dfc7ce1c7d7aa8d87378a2f1d1203fcc`, 21953 B); run log `p6c-probes-run.log` (sha256 `0198ce2b1f9baf25541d098420fadebe91fbc5a3bd9cec47b2a7e17de4e781bf`, 2660 B): **32/32 passed, exit 0, guard `[]`**. Synthetic seams only (fake process, in-memory ECDSA CA, owned temps); `NEXUS_LOG_DIR` pointed at an owned temp before nexus import — tracked logs verified unchanged after the run.

| Group | Coverage | Result |
|---|---|---|
| D1 (10) | Full admissibility matrix — empty, NUL, invalid UTF-8, private-key marker, `script-security`, `up`, oversize, and three `public_profile` gate failures (no inline CA, unreviewed directive, invalid CA block) — each → `SampleResult(unsupported_profile, True)`, attempt_id match, zero allocation (no snapshot call, no spawn, no workspace children, no quarantine, no target, no phase deadline) | 10/10 |
| D2 (11) | Malformed CONTEXT keeps fixed exceptions with zero allocation: non-bytes profile → `sample_profile_rejected`; empty provider_id, control char, oversize revision, non-Event cancelled, non-SampleContext → `sample_context_rejected`; empty/CRLF password → `sample_credentials_rejected`; cancelled-set → `sample_cancelled`; unauthorized / authorized-not-True → `sample_not_authorized` | 11/11 |
| D3 (3) | Auth denial + inadmissible profile → `sample_not_authorized` (not unsupported); cancelled + inadmissible → `sample_cancelled`; pre-set quarantine → `sample_cleanup_required` even for an empty profile | 3/3 |
| D4 (4) | REAL `ProviderSetup`: denied-script profile → phase `unsupported_profile`, `hold=False`, no spawn, complete blocked; typed auth frame → phase `credentials_rejected`, `hold=False`, no quarantine/target, complete blocked | 4/4 |
| D5 (4) | Typed negative paths re-verified on the corrected verifier: exact frame → `credentials_rejected` with cleanup-before-result and only the "open" command; cleanup failure → hold, no result; revocation after completed cleanup → `sample_result_revoked`, no phantom quarantine; foreign nonce → `sample_worker_rejected` + `sample_inconclusive` fence | 4/4 |

Executor token classification (old E1, 10 probes) was NOT rerun: `connection_executor.py` is byte-identical (`6b58cb95…`) to the state those probes passed against, so they remain valid by unchanged-source coverage; the cohort's typed/generic cases cover the same surface inside the 160.

**Supersession record:** the prior review's M1 profile-exception expectations (denylist/NUL/UTF-8/empty/oversize/private-key → `sample_profile_rejected`) and S1c/S1d (denylisted profile → verifier raise + `ProviderSetup` cleanup hold) conflated profile ADMISSIBILITY with CONTEXT rejection under the narrow §11 reading. They are retained as characterization of the pre-correction state only, NOT as green oracles; this delta's D1/D2 replace them with the corrected expected semantics (admissibility → typed unsupported result; context shape → fixed exception). The profile gate itself was not weakened: `_profile_admissible` still rejects every previously-rejected input, and the child's `public_profile` gate is unchanged.

## 7. Coordinator's concern — settled

With a well-formed authorized context, EVERY admissibility failure (empty bytes, size, UTF-8, NUL, key marker, denylist, `public_profile`) returns `SampleResult(…, "unsupported_profile", True)` with zero allocations, no quarantine, and NO `ProviderSetup` cleanup hold (D1 + D4a, and repo tests 1351–1374/1435–1464). Malformed CONTEXT — non-bytes profile, invalid credentials, bad IDs, non-Event cancelled, missing/denied authorization, cancelled — keeps its fixed exception, checked before classification (D2/D3, tests 1377–1431). A prior retained quarantine blocks new requests upfront even for unsupported profiles (D3c, gate at line 579). `unsupported_profile` means a REJECTED profile — never a verified credential or a valid profile; success is never implied.

## 8. Caps and holds (unchanged)

- Source-only/offline: no real OpenVPN process, netns, root, credentials, network, browser, Docker or installed-host action anywhere in this review.
- No default verifier/server wiring; `credentials_rejected`/`unsupported_profile` unreachable in any default path.
- `network_error`/`tunnel_error` remain conservative/unchanged — no claim of all-five-outcome qualification. P5 supersession is source-scope only: not READY, not live.
- Real-host-held items (permission enforcement, actual openvpn subprocess behavior, route/DNS/tun effects, netns flock, platform isolation) remain held; H9/H12 separately held; no H12 refreeze; no full-suite/loguru rerun.
- Stash Parked22 and untracked native-replace files untouched; no commit/push/status/register change.

## 9. Evidence (new directory only)

`docs/web-control-centre/evidence/provider-sample-outcomes-independent-retest-20261214/`:

| File | SHA-256 | Bytes |
|---|---|---|
| `cohort-160-run.log` | `ba454d3b6476003e1307626d1dfa3a35f08f8543f85d8c0a92dca9dec9dcc7d8` | 4516 |
| `p6c-delta-probes.py` | `b5aff840a9eaf38f9f86e060f80bd7c7dfc7ce1c7d7aa8d87378a2f1d1203fcc` | 21953 |
| `p6c-probes-run.log` | `0198ce2b1f9baf25541d098420fadebe91fbc5a3bd9cec47b2a7e17de4e781bf` | 2660 |

Plus this review document. No existing record, source, test, status, register or stash was modified.

**Verdict: PASS_SCOPED_SOURCE_ONLY** — the P6 profile-admissibility correction is correct at source level; prior F1 is closed by a verified erratum; the named profile bug is closed; no READY/live promotion; holds unchanged.