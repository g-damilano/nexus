# Provider sample outcomes — typed rejection path receipt — 2026-12-14

- Repository: H:\nexus-wcc-v01, branch `feature/web-control-centre-v01`, HEAD `87f0f97769d2551aff87e93f15573d3f88ea94e0` (unchanged; no commit, staging, push or status change in this slice).
- Slice: closes the P6 source gap recorded in `provider-sample-runner-contract-20261214.md` §10 — the typed `credentials_rejected` outcome path and the pre-allocation `unsupported_profile` classification. Tests-first genuine RED against the unpatched source, then implementation, then GREEN.
- No default verifier/server wiring, no scope/UI/catalogue/live changes, no stage/commit/status/register/push/browser/Docker/SSH. Parked22 stash and untracked native-replace files untouched. One combined independent review remains open (not performed in this slice).

## Deliverables (working-tree diff only)

| File | SHA-256 | Bytes |
|---|---|---|
| `src/nexus/executors/connection_executor.py` | `6b58cb951a3319cd8f1175ce5db3c329da0484002ba0ea3686870076ed50f1e4` | 117019 |
| `nexus/executors/connection_executor.py` (mirror, byte-identical) | `6b58cb951a3319cd8f1175ce5db3c329da0484002ba0ea3686870076ed50f1e4` | 117019 |
| `src/nexus/management/provider_sample_verifier.py` | `4749983476f292b2e4de107f7e58962716c925d952882c2050108b4b39b0bd05` | 41994 |
| `nexus/management/provider_sample_verifier.py` (mirror, byte-identical) | `4749983476f292b2e4de107f7e58962716c925d952882c2050108b4b39b0bd05` | 41994 |
| `tests/test_connection_executor.py` (additive) | `9a0751d5f2230a6c33711e1314345d9c53747f76580d4266c7550145e394d8e9` | 62652 |
| `tests/test_provider_sample_verifier.py` (additive + fixture correction) | `0251a4e4094da3721acbdb1386e6c8c73bdaa4019537fc8ddbaa495cb1497542` | 53744 |
| `docs/web-control-centre/provider-sample-runner-contract-20261214.md` (append-only §11) | see git diff | — |

Mirror equality verified by `git hash-object`: both executor copies `3c879983cdd2b989100f4e8fa40ee8c3c31303d6`, both verifier copies `7721479626d87ff06db70170545172469f707138` — identical blob hashes within each pair.

## What changed (minimal diff)

1. `connection_executor.py`:
   - New `_AUTH_FAILED_TOKEN` regex: a COMPLETE `AUTH_FAILED` token bounded by non-token characters (`(?<![A-Za-z0-9_-])AUTH_FAILED(?![A-Za-z0-9_-])`).
   - New `OpenVPNAuthenticationRejected(RuntimeError)` exception.
   - `_consume_vpn_stream`: the definitive `AUTH_FAILED` branch now raises the typed exception; the loose `AUTH … FAILED` branch is untouched and stays generic `RuntimeError`. No caller edits; embedded fragments (`XAUTH_FAILEDY`, `MYAUTH_FAILED_TOKEN`) never classify as definitive.
2. `provider_sample_verifier.py`:
   - Child (`_run`): catches ONLY `OpenVPNAuthenticationRejected` around `executor.connect`, emits the exact `{"nonce": …, "state": "auth_rejected"}` frame and returns; the existing `finally` still shuts down the engine and removes the bundle. All other exceptions keep the generic `{"state": "rejected"}` path in `main()`.
   - Parent (`__call__`): accepts ONLY the exact current-nonce `auth_rejected` frame; runs the SAME independent cleanup proof + synchronous final authority/cancel/permit recheck (`_authority_intact`), then returns `SampleResult(attempt_id, "credentials_rejected", True)`. Failed cleanup retains custody (no negative result); completed cleanup never re-quarantines or double-closes; absolute deadlines preserved. Stale-nonce, wrong-state and extra-field frames stay `sample_worker_rejected` → conservative fence.
   - Parent pre-allocation: `public_profile(context.profile)` is classified BEFORE namespace observation, lock, workspace and spawn; inadmissible profiles return `SampleResult(attempt_id, "unsupported_profile", True)` with zero allocations. Malformed contexts and authorization denials keep their existing rejection behavior — never relabeled.
   - No `provider_setup.py` changes: `OUTCOMES` already contains both outcomes; `verify`'s result gate accepts them without the cleanup fence.
3. Tests: 8 additive executor cases (typed export, three definitive tokens typed, three embedded/loose stay generic, completed sequence not a failure) and 10 verifier cases (frame→`credentials_rejected` with cleanup-before-result ordering, revocation after cleanup → `sample_result_revoked` with no phantom quarantine, three non-conforming frames stay inconclusive, three unsupported profiles with zero allocation, context/auth rejections never masked, real `ProviderSetup` end-to-end reachability of both outcomes).
4. Fixture correction (disclosed, not an oracle weakening): the baseline `b"client\n"` profile could never have been a SUCCESS fixture because the child's authoritative `public_profile` gate requires an inline parseable `<ca>` block (`inline_ca_required`). It is replaced with a generated throwaway self-signed ECDSA-256 CA PEM inside `<ca>…</ca>` plus only admissible directives. Baseline behavioral assertions are unchanged and all still pass.

## Test evidence

Environment: system Python 3.12.10 (`C:\Users\giaco\AppData\Local\Programs\Python\Python312`); offline runner `scripts/safe_pytest.py` (subprocess/socket blocked; packaged `src/nexus` imports enforced). Logs and hashes in `docs/web-control-centre/evidence/provider-sample-outcomes-receipt-20261214/`:

### Baseline (before any edit)

- `baseline-verifier.txt`: `61 passed`, exit 0, guard `[]`.
- `baseline-executor.txt`: `33 passed, 2 deselected` (the two `test_spawn_openvpn_*` network tests), exit 0, guard `[]`.
- `baseline-combined.txt`: `94 passed, 2 deselected, 5 warnings`, exit 0, guard `[]`.

### RED (tests added, source unpatched — genuine)

Command: `python scripts/safe_pytest.py tests/test_connection_executor.py tests/test_provider_sample_verifier.py`.

`red.log` (sha256 `1716bb1ed9fb98a811667ead57d710466abb69fd6bebd61ee545ce32e1312ad0`): **13 failed, 99 passed, 2 deselected**, exit 1, guard `[]`. Failures are exactly the new typed-classification and outcome-path cases (typed exception does not exist; no `auth_rejected` acceptance; no pre-allocation `unsupported_profile`; real-ProviderSetup reachability). The pre-existing behavioral cases (non-conforming frames → fence, context/auth rejections) passed at RED and after — they are preserved invariants, not regressions.

### GREEN (implementation applied)

- Affected populations: `python scripts/safe_pytest.py tests/test_provider_sample_verifier.py tests/test_connection_executor.py tests/test_provider_setup.py` → `green.log` (sha256 `b1d0339f08f5ce35493a39082595328eef34fc61a0a1adc5253b926f`): **144 passed** (71 verifier + 41 executor incl. 2 deselected guard exclusions + 32 provider_setup), native exit 0, guard `Offline guard blocked events: []`.
- Adjacent regression: full-suite collection attempt logged in `full-suite-collection-errors.log` — 8 PRE-EXISTING collection errors, all `ModuleNotFoundError: No module named 'loguru._datetime'; 'loguru' is not a package` (broken local loguru install, unrelated to this slice; those files do not import either changed module). No new collection errors.
- Per-file collection after implementation: verifier 71 collected; executor 41/43 collected (2 network tests deselected by the guard, as at baseline).

## Caps and remaining gaps (truthful)

- Source-only, offline: no real OpenVPN process, netns, network, credentials or installed Linux execution in this slice. Real-host-held items from the prior receipt remain held: POSIX permission enforcement, actual openvpn subprocess behavior, actual route/DNS/tun effects, netns flock behavior, platform isolation qualification.
- `credentials_rejected`/`unsupported_profile` remain unreachable in any DEFAULT wiring: the verifier still has no default construction or server wiring (unchanged boundary; no invented wiring).
- The P5 residual (cancelled flag set between final guard and cleanup proof completing success) is unchanged and still open.
- The loose `AUTH … FAILED` branch intentionally keeps generic `RuntimeError` per the settled directive; only the complete token classifies.
- One combined independent review of this slice is still open.
- No commit was made or authorized in this slice; the deliverable is the working-tree diff plus this receipt.

## Erratum F1 — authoritative log hashes (machine-validated, append-only)

The two evidence-log hashes recorded above were transcription-corrupted. Prior lines are preserved as-written; the authoritative values below were computed with `hashlib.sha256` over the raw file bytes at erratum time and machine-validated as full 64-hex (no re-run of the tests — the captures on disk are unchanged):

- `evidence/provider-sample-outcomes-receipt-20261214/red.log` (53226 bytes): authoritative sha256 `1716bb1ed9fb98a811667ead57d710466abb69fd6befd61ee545ce32e1312ad0`. The line above recorded `1716bb1ed9fb98a811667ead57d710466abb69fd6bebd61ee545ce32e1312ad0` — WRONG (one transcribed character).
- `evidence/provider-sample-outcomes-receipt-20261214/green.log` (2310 bytes): authoritative sha256 `b1d0339f08f5ce35493a39082595328b53cd328eef34fc61a0a1adc5253b926f`. The line above recorded a 56-character fragment `b1d0339f08f5ce35493a39082595328eef34fc61a0a1adc5253b926f` — WRONG (truncated/merged).

## Source-claim erratum — P5 status (append-only, no historical rewrite)

The statement above that "the P5 residual … remains open" is superseded for the current source: independent review **b470** closed P1–P5 with a source final review, and the new typed auth branches were verified under the SAME authority guard (child `_child_guard`, parent `_phase_guard`/`_authority_intact`, cleanup-proof discipline). This is NOT a claim of READY, of live qualification, or of all five network outcomes being exercised — those caps stand.

## Correction slice — profile-admissibility boundary (coordinator disposition)

Requirement: with a VALID context and authorization, ALL profile-admissibility cases classify `unsupported_profile` (cleanup_confirmed True) BEFORE any namespace observation, lock, workspace or spawn; malformed CONTEXT/credential/auth denials keep their fixed exceptions and are never relabeled. The prior retained quarantine still blocks all new requests upfront (unchanged line-555 gate).

Change (single owned module, mirrors re-synced):

- `_check_context` now validates ONLY context structure, identity fields, credential format, profile TYPE (bytes), cancelled event/flag and authorization — all fixed exceptions, in that order (auth/cancel BEFORE any profile classification).
- New `_profile_admissible(profile) -> bool` owns the admissibility gates: empty, oversize (>128 KiB), NUL, private-key marker, invalid UTF-8, denied directives (`_PROFILE_DENY` incl. script/up) and the authoritative `public_profile` gate. Any failure → `SampleResult(attempt_id, "unsupported_profile", True)` with zero allocations. The child's own `public_profile` safety gate is unchanged; an unsupported result never means a verified credential or a valid profile.
- Rationale: nothing is allocated on these paths, so a global ProviderSetup cleanup hold would be unnecessary and would mislabel public-data inadmissibility as inconclusive.

Tests (disclosed controlled changes, no oracle weakening, no H12 changes):

- NEW: 6 parametrized admissibility-gate cases (empty bytes, NUL, invalid UTF-8, private-key marker, harmless script directive `script-security 2` + `up /bin/sh`, oversize) each asserting `unsupported_profile` + full zero-allocation set; auth-denial-before-classification (`authorized()=False` + inadmissible profile → `sample_not_authorized`); cancelled-before-classification (`sample_cancelled`); 6 malformed-context fixed-exception cases (empty provider_id, control char in library_version, oversize configuration_revision, empty/CRLF password, non-bytes profile) + non-`SampleContext`; real-ProviderSetup case: denied script directive reaches the `unsupported_profile` phase with NO `_cleanup_hold`, no spawn, no quarantine, cannot complete.
- CHANGED (legitimate, per the controlled requirement): `test_unsafe_profile_is_rejected_before_spawn_with_trivial_cleanup` — the denied-directive profile now returns the typed `unsupported_profile` result instead of raising; no-allocation assertions preserved and strengthened. `test_p6_unsupported_profile_never_masks_context_or_auth_rejection` — same boundary correction; password/non-bytes exceptions retained.
- Fixture explanation unchanged: synthetic inline-CA profile generated at test time (throwaway self-signed ECDSA-256 CA); `provider_setup_fixtures` synthetic library raw profile remains CA-less and now classifies unsupported by design.

Evidence for this correction pass (`evidence/provider-sample-outcomes-receipt-20261214/`):

- `red-correction.log`: NEW tests vs the un-refactored source — `9 failed, 78 passed`, native exit 1, guard `[]`. Failures are exactly the admissibility-classification cases and the two disclosed changed expectations; the auth/cancelled/malformed-context precedence cases passed at RED (invariants preserved).
- `green-correction.log`: changed cohort `tests/test_provider_sample_verifier.py tests/test_connection_executor.py tests/test_provider_setup.py` — `160 passed, 2 deselected`, native exit 0, guard `Offline guard blocked events: []`. (71+16=87 verifier, 41 executor, 32 provider_setup.) The earlier 144-case count claim is superseded by this actual 160-case binding; the typed AUTH_FAILED/generic/nonce/cleanup/revocation cases are all still in the passed set.
- No full-suite/loguru collection probe was run in this pass (prior 8 pre-existing collection errors stand as recorded).

Current authoritative hashes — single machine-derived table (SHA-256 over raw bytes, all validated as full 64-hex by `hash_audit.py`; this table supersedes every hash typed in this section, and the Deliverables table at the top of this receipt is the historical pre-correction record, preserved unmodified):

| File | Bytes | SHA-256 |
|---|---|---|
| `src/nexus/executors/connection_executor.py` | 117019 | `6b58cb951a3319cd8f1175ce5db3c329da0484002ba0ea3686870076ed50f1e4` |
| `nexus/executors/connection_executor.py` (mirror, identical) | 117019 | `6b58cb951a3319cd8f1175ce5db3c329da0484002ba0ea3686870076ed50f1e4` |
| `src/nexus/management/provider_sample_verifier.py` | 43155 | `742a3dae693789372c132d0e765d2099aa36b1116e16f6af6a8c505c1d4f8bba` |
| `nexus/management/provider_sample_verifier.py` (mirror, identical) | 43155 | `742a3dae693789372c132d0e765d2099aa36b1116e16f6af6a8c505c1d4f8bba` |
| `tests/test_connection_executor.py` (unchanged this correction) | 62652 | `9a0751d5f2230a6c33711e1314345d9c53747f76580d4266c7550145e394d8e9` |
| `tests/test_provider_sample_verifier.py` (changed this correction) | 60532 | `46ab74dc0935f426ba7d43ef1b000809e728c233e4cdf3eaef0344a51c02c042` |
| `evidence/.../red.log` | 53226 | `1716bb1ed9fb98a811667ead57d710466abb69fd6befd61ee545ce32e1312ad0` |
| `evidence/.../green.log` | 2310 | `b1d0339f08f5ce35493a39082595328b53cd328eef34fc61a0a1adc5253b926f` |
| `evidence/.../red-correction.log` | 59370 | `7ae6953b7b93a2bd162612780f2624bf1e8c152c1417fdd2900694483e2aae71` |
| `evidence/.../green-correction.log` | 2472 | `1a270be1952da88d6a9ef542c80782a2d61d952fbc4dee28d01302424a7e3adc` |

Note: the pre-correction verifier SHA-256 (`4749983476f292b2e4de107f7e58962716c925d952882c2050108b4b39b0bd05`, 41994 bytes) and pre-correction test SHA-256 (`0251a4e4094da3721acbdb1386e6c8c73bdaa4019537fc8ddbaa495cb1497542`, 53744 bytes) recorded in the Deliverables table are correct for that earlier state and superseded by this table only; nothing on disk was rewritten to match.