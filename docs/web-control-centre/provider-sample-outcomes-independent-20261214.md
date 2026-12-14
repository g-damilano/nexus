# Provider sample outcomes — independent combined review — 2026-12-14

Review ID: NEXUS-P6-INDEP-20261214-01. Reviewer: independent OpenCode session (single-agent review; not an independent-agent review). Scope: bounded combined review of the P6 provider-sample-outcomes source increment only.

## 1. Verdict

**PASS_SCOPED_SOURCE_ONLY** — with one **required producer-side minimal repair** to the receipt's evidence-hash lines (Finding F1, §6). No source repair is required; the source increment itself passes every check below.

This verdict asserts **only**: the working-tree source increment at HEAD `87f0f97769d2551aff87e93f15573d3f88ea94e0` is correct, bounded, and test-verified at source level offline. It asserts **no** overall READY, no live/deployment authority, no H9/H12 or real-host closure, and no promotion of `credentials_rejected`/`unsupported_profile` to any default wiring (the verifier remains default-unwired, as the receipt states).

The receipt's custody authority for `red.log`/`green.log` is conditional on F1 being repaired by the producer (this review may not edit the receipt — an old record under review).

## 2. Subject and custody verification

Subject: uncommitted working-tree diff on HEAD `87f0f977` — 7 modified files (executor pair, verifier pair, two test files, contract §11 append) plus the receipt and producer evidence directory. Verified read-only:

- All four artifact SHA-256s equal the receipt table exactly:
  - executor pair `6b58cb951a3319cd8f1175ce5db3c329da0484002ba0ea3686870076ed50f1e4` (117019 B, src and mirror);
  - verifier pair `4749983476f292b2e4de107f7e58962716c925d952882c2050108b4b39b0bd05` (41994 B, src and mirror);
  - `tests/test_connection_executor.py` `9a0751d5f2230a6c33711e1314345d9c53747f76580d4266c7550145e394d8e9`;
  - `tests/test_provider_sample_verifier.py` `0251a4e4094da3721acbdb1386e6c8c73bdaa4019537fc8ddbaa495cb1497542`.
- Mirror pairs byte-identical by `git hash-object`: executor `3c879983cdd2b989100f4e8fa40ee8c3c31303d6` (both copies), verifier `7721479626d87ff06db70170545172469f707138` (both copies) — equal to the receipt's claim.
- The 7 static mirror pairs are unchanged by this slice: `git status` shows exactly the 2 new pairs modified plus the two test files, the contract, and (during review) two runtime log files — no static-mirror pair appears modified. This is consistent with the static-mirror context of `provider-local-transport-independent-retest-20261214.md` (retested at HEAD `0ca1637c`; nothing since touched them in this slice).
- `stash@{0}` (Parked22, "WIP on feature/web-control-centre-v01: b2f44a8e") untouched; untracked native-replace files untouched; no commit, staging, stash operation, status/register edit, network, browser, Docker or SSH in this review.
- Review-time side effect, disclosed and reverted: running the declared cohort and probes dirtied tracked `nexus_debug.log`/`nexus_info.log` (loguru sinks of the ConnectionExecutor logger outside pytest). Confirmed the dirt was purely appended loguru lines from this review's runs, then restored both files to HEAD. `git status --porcelain` at review end shows exactly the 7 documented modified files again.

## 3. Declared cohort — executed exactly once

Command (system Python 3.12.10, `C:\Users\giaco\AppData\Local\Programs\Python\Python312`, per the receipt):

```
python scripts/safe_pytest.py tests/test_provider_sample_verifier.py tests/test_connection_executor.py tests/test_provider_setup.py -q
```

- Collection (separate `--collect-only`, exit 0): verifier 71 + executor 41 + provider_setup 32 = **144**, guard `[]` — matches the declared population. The executor file holds 43 items; the two `test_spawn_openvpn_*` network tests are deselected by `safe_pytest.py` (same as baseline), so 41 execute. Total executed population = 144 passed + 2 deselected = 146 collected, consistent with the receipt's green.log line.
- Result: **144 progress dots (72 + 72, `[50%]` and `[100%]`), zero F/E/s characters, native exit code 0** (observed at run time as `LASTEXITCODE=0`), `Offline guard blocked events: []`. pytest exit 0 with 144 collected dots means all passed.
- Capture caveat (honest record): the final `144 passed in …` summary line is absent from `cohort-144-run.log` because PowerShell wrapped pytest's stderr into `NativeCommandError` records and the redirect lost the last stdout line; the log is UTF-16. The dot count, `[100%]`, exit code 0 and guard `[]` are definitive. Log sha256 `95d42fef57b3e5d63e592adf705af5d53acbe0ce4aa6ac07df4e5a79adb455c6`.
- The cohort was run **once**; no rerun. The loguru-8 full-suite collection errors were **not** re-executed (see §6): they are a harness/environment artifact, not a regression signal.

## 4. Typed terminal contract — source review and independent probes

Source read (exact hunks):

- Executor: `_AUTH_FAILED_TOKEN = re.compile(r"(?<![A-Za-z0-9_-])AUTH_FAILED(?![A-Za-z0-9_-])")`; in `_consume_vpn_stream`, `if _AUTH_FAILED_TOKEN.search(upper): raise OpenVPNAuthenticationRejected("OpenVPN authentication failed")`. `OpenVPNAuthenticationRejected(RuntimeError)`; the legacy loose branch `if "AUTH" in upper and "FAILED" in upper: raise RuntimeError(text or …)` is untouched. No caller edits.
- Child: `except OpenVPNAuthenticationRejected: emit({"nonce": nonce, "state": "auth_rejected"}); return` around the `connect` call; the enclosing `finally` still runs `executor.shutdown()` and `bundle.cleanup()`. No raw OpenVPN output or credential bytes in the frame.
- Parent: accepts a negative ONLY when `set(reply) == {"nonce", "state"}`, `reply["nonce"] == session.nonce`, `reply["state"] == "auth_rejected"`; then the SAME `_cleanup_proof` (failure → `_hold(session, "sample_cleanup_unconfirmed")` + raise, custody retained), `cleanup_complete = True`, synchronous `_authority_intact` recheck (failure → `sample_result_revoked`, no result), then `SampleResult(attempt_id, "credentials_rejected", True)`. No check/close commands are sent after the negative. Stale-nonce/wrong-state/extra-field frames fall through to `sample_worker_rejected` → conservative fence.
- Pre-allocation: `public_profile(context.profile)` is evaluated after `_check_context` and BEFORE `_namespace_identity()`, lock, workspace and spawn; `except ValueError: return SampleResult(context.attempt_id, "unsupported_profile", True)`.

Independent probes (`p6-independent-probes.py`, sha256 `5cf0ae6024004d5a9b0e1ba63a8c761b5dc808f1938d03d3d08d71f6d9c80cb0`; run log `p6-probes-run.log`, sha256 `d1ca5f35a4e43f21597f8e7e780c3f94a0604fc9c9ee5e47de70f407f3309cb4`; **35/35 passed, exit 0, guard `[]`**). Synthetic fixtures only (in-memory ECDSA CA, fake OS process seams, owned temp); no namespace/OpenVPN/worker/root/credentials/network. Two harness attempts preceded the clean run and are preserved: attempt 1 (root-mirror import shadowing, log overwritten by attempt 2's redirect — disclosed, content not retained) and attempt 2 (`p6-probes-run-attempt2.log`, sha256 `799f90c747344a96b6cd9b6fb4d157f6592d055bfdb8381c20eb9dfffd9e7c62`: 22 pass, one probe-harness bug in S1b — missing typed permit provider and stale process state — plus S1c inheriting S1b's hold; both were probe defects, not source defects, and were fixed in the probe, never in the source).

Results by group:

| Group | Coverage | Result |
|---|---|---|
| E1 (10) | `AUTH_FAILED` bare/with-timestamp/with-colon → typed `OpenVPNAuthenticationRejected` (exact legacy message); `XAUTH_FAILEDY`, `MYAUTH_FAILED_TOKEN`, `AUTH_FAILEDX`, `xAUTH_FAILED`, `AUTH_FAILED-2`, loose `AUTH … FAILED` → generic `RuntimeError` (not the typed class); loose branch keeps the legacy line-text message | all pass |
| P1 (3) | well-formed context + gate-inadmissible profile (no inline `<ca>`, unreviewed directive, invalid CA block) → `SampleResult(unsupported_profile, cleanup_confirmed=True)`, **zero allocation** (no snapshot call, no spawn, no workspace children, no quarantine, no target, no phase deadline) | all pass |
| M1 (12) | invalid UTF-8, NUL, `PRIVATE KEY` material, denylist (`script-security`, `up`), non-bytes, empty, >128KB, credential CRLF, cancelled context, unauthorized, `authorized` not `True` → existing `ProviderSampleVerifierError` fence reasons, zero allocation, never relabeled | all pass |
| A1 (1) | exact current-nonce `auth_rejected` frame → `credentials_rejected`, cleanup proof ran and passed BEFORE the result, only the open command was sent (no later check/close), process terminated, workspace empty, no quarantine, no target | pass |
| A2 (1) | failed cleanup proof in the negative branch → `sample_cleanup_unconfirmed`, custody held (quarantine entry), no result | pass |
| A3 (1) | revocation landing after completed cleanup → `sample_result_revoked`, **no phantom quarantine**, no result, workspace empty | pass |
| A4 (1) | foreign-nonce frame → `sample_worker_rejected` + `sample_inconclusive` quarantine (conservative fence) | pass |
| S1 (6) | REAL `ProviderSetup.verify`: (a) inadmissible profile → phase `unsupported_profile`, **no cleanup fence**, complete blocked; (b) valid profile + typed child frame → phase `credentials_rejected`, **no cleanup fence**, no custody, complete blocked; (c) denylisted profile → verifier raises pre-allocation, setup engages conservative `cleanup_hold` (preserved pre-P6 behavior); (d) hold blocks restaging (`sample_cleanup_or_test_pending`) | all pass |

## 5. Coordinator's concern — settled

The coordinator asked whether ALL unsupported cases yield resource-free `unsupported_profile` results. **Settled: yes for well-formed contexts, with the malformed fence correctly preserved.**

- Well-formed context + profile the authoritative `public_profile` gate cannot admit → `SampleResult(attempt_id, "unsupported_profile", True)` with zero allocations (P1), and through the real `ProviderSetup.verify` → phase `unsupported_profile` with **no** `_cleanup_hold` (S1a). `provider_setup.py`'s `OUTCOMES` gate accepts the result without a fence because the verifier returns a valid `SampleResult`, not an exception.
- Malformed context / credential shape / denylisted or private-material profiles → `_check_context` raises BEFORE the gate (`sample_profile_rejected`, `sample_credentials_rejected`, `sample_cancelled`, `sample_not_authorized`), zero allocation, never relabeled (M1). Through `ProviderSetup.verify` these exceptions engage the conservative `cleanup_hold` (S1c) — that is the pre-existing, intentional fence behavior, not a P6 regression.
- The distinction is exactly the contract's: `provider_setup.verify` sets a phase only for a valid in-`OUTCOMES` result; any verifier exception sets `_cleanup_hold`. The P6 gate sits after all rejection fences, so no well-formed unsupported case can trigger the fence, and no malformed case can slip through as unsupported.

## 6. Producer evidence inspection (no rerun of the full suite)

- `baseline-combined.txt` (sha256 `3d3ef1c9c174019fbd6a6f3c54b3a8814883e50358b7ac4c35b05b031b615269`): `94 passed, 2 deselected, 5 warnings` — matches the receipt (61 verifier + 33 executor at baseline).
- `red.log` — receipt-claimed sha256 `1716bb1ed9fb98a811667ead57d710466abb69fd6bebd61ee545ce32e1312ad0`; **actual file sha256 `1716bb1ed9fb98a811667ead57d710466abb69fd6befd61ee545ce32e1312ad0`** — one-character mismatch (`…69fd6be**b**d61e…` claimed vs `…69fd6be**f**d61e…` actual). Content matches every claim: `13 failed, 99 passed, 2 deselected` (= 112 executed = 71 verifier + 41 executor, the two-file RED population), exit 1, guard `[]`.
- `green.log` — receipt-claimed sha256 `b1d0339f08f5ce35493a39082595328eef34fc61a0a1adc5253b926f` — that string is **56 hex characters, not a valid SHA-256**, and does not match the file; **actual file sha256 `b1d0339f08f5ce35493a39082595328b53cd328eef34fc61a0a1adc5253b926f`** (64 hex). Content matches every claim: `144 passed, 2 deselected, 5 warnings`, native exit 0, guard `[]` — and my independent single cohort run (§3) reproduces exactly 144 passed.
- `full-suite-collection-errors.log` (sha256 `dd696559599f866777620e57fbe6bab592c3ce5c38f666d889920da954a0ae16`): 8 collection errors, all `ModuleNotFoundError: No module named 'loguru._datetime'; 'loguru' is not a package` in `test_runtime_log_*`/related files — a broken local loguru install, in modules unrelated to this slice. **Label: harness/environment artifact, NOT a new global regression.** The receipt already characterizes it as such; this review confirms the characterization and did not rerun the full suite.

### Finding F1 (required minimal repair — producer-side)

The receipt's evidence-hash lines for `red.log` and `green.log` are wrong (one-character transcription error; one invalid 56-char string). The evidence files themselves are internally consistent and match all claimed counts/guard lines, and the four source/test artifact hashes are correct — so this is a custody-documentation defect, not a behavioral one. **Minimal repair:** the producer re-issues the receipt with the two corrected sha256 lines (`red.log` → `1716bb1ed9fb98a811667ead57d710466abb69fd6befd61ee545ce32e1312ad0`; `green.log` → `b1d0339f08f5ce35493a39082595328b53cd328eef34fc61a0a1adc5253b926f`) and re-verifies readback. This review could not perform the repair (receipt is an old record; edits prohibited in this scope). Until repaired, the receipt's log-hash claims should be treated as superseded by the actual hashes recorded here.

## 7. Baseline predicate preservation, fixture, and oracle integrity

- Test diffs: executor `+96/-0` (purely additive, 8 new cases); verifier `+262/-2`. The two verifier deletions are (a) the disclosed `profile=b"client\n"` → `profile=VALID_PROFILE` fixture correction and (b) the final `assert list(verifier.work_directory.iterdir()) == []` line re-emitted because the file previously lacked a trailing newline. No assertion was removed or weakened; the original 61 verifier and 33 executor behavior predicates are byte-preserved and all pass in the cohort run.
- Fixture: `_synthetic_inline_ca_profile()` generates a throwaway self-signed ECDSA P-256 CA in memory; **only `cert.public_bytes(Encoding.PEM)` is persisted into the profile — the private key is never written or embedded**. The correction was necessary because the child's `public_profile` gate (`inline_ca_required`) already required a parseable inline `<ca>`; `b"client\n"` could never satisfy it. No real provider data, credentials or secrets in the fixture.
- No new skips: the only added marks are `@pytest.mark.asyncio` and `@pytest.mark.parametrize` on new cases; no `skip`/`skipif`/`xfail` additions anywhere in the diff.
- Contract §11 append matches the implementation as reviewed (typed classification, child frame, parent ordering, pre-allocation gate, preserved fences, caps).

## 8. P5 scope statement — corrected (receipt line 61 is stale)

The receipt states: "The P5 residual (cancelled flag set between final guard and cleanup proof completing success) is unchanged and still open." **That is stale.** Per `CURRENT-STATUS.md` (line 5026), the independent final review at HEAD `6677e856` (verifier module pair sha256 `b4708877…`, PASS_SRC_ONLY) recorded **P1–P5 named defects CLOSED at source level with named proof**. The new P6 `auth_rejected` branch applies the **same guard**: the synchronous `_authority_intact` recheck after the completed cleanup proof — independently re-verified here by probe A3 (revocation after completed cleanup → `sample_result_revoked`, no result, no phantom quarantine) and A2 (cleanup failure → hold, no negative result). Corrected statement: **the P5 residual is closed (b4708877 candidate) and the new auth branch is covered by the same guard**; this review's PASS does not promote overall READY or any live authority.

## 9. Caps and holds (unchanged, truthful)

- Source-only/offline: no real OpenVPN process, netns, root, credentials, network, installed-Linux execution in this slice or this review.
- `credentials_rejected` and `unsupported_profile` remain **default-unwired** (no verifier construction or server wiring); no ready-button or operator-facing claim.
- Of the five `OUTCOMES` (`success`, `credentials_rejected`, `network_error`, `tunnel_error`, `unsupported_profile`), this slice qualifies the two new negative paths and preserves `success`; **`network_error`/`tunnel_error` remain conservative/unchanged — no claim that all five outcomes are newly qualified or reachable**.
- Real-host-held items (POSIX permission enforcement, actual openvpn subprocess behavior, route/DNS/tun effects, netns flock, platform isolation) remain held; H9/H12 and live deployment remain separately held; no H12 refreeze.
- Parked22 stash and native-replace untracked files untouched; no commit/push/status/register change in this review.

## 10. Evidence produced by this review (all new files; no existing record modified)

`docs/web-control-centre/evidence/provider-sample-outcomes-independent-20261214/`:

| File | SHA-256 | Bytes |
|---|---|---|
| `collection-counts.log` | `9e100534fa053d1baede3d42aba577667570588d4753ff825db414f7e2aa8512` | 2562 |
| `cohort-144-run.log` | `95d42fef57b3e5d63e592adf705af5d53acbe0ce4aa6ac07df4e5a79adb455c6` | 4334 |
| `p6-independent-probes.py` | `5cf0ae6024004d5a9b0e1ba63a8c761b5dc808f1938d03d3d08d71f6d9c80cb0` | 24264 |
| `p6-probes-run-attempt2.log` | `799f90c747344a96b6cd9b6fb4d157f6592d055bfdb8381c20eb9dfffd9e7c62` | 21426 |
| `p6-probes-run.log` | `d1ca5f35a4e43f21597f8e7e780c3f94a0604fc9c9ee5e47de70f407f3309cb4` | 18352 |

Plus this review document: `docs/web-control-centre/provider-sample-outcomes-independent-20261214.md`.

**Verdict: PASS_SCOPED_SOURCE_ONLY** — source increment correct and bounded; Finding F1 requires the producer to correct the two receipt evidence-hash lines (minimal repair, receipt-only); P5 statement corrected as §8; no READY/live promotion; holds unchanged.