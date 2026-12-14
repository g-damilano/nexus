# Provider SampleContext verifier — source-only receipt — 2026-12-14

- Repository: H:\nexus-wcc-v01, branch `feature/web-control-centre-v01`, HEAD `6677e856fa47b7919d4c24f19bbc1d78e847ac8a` (matches the handoff checkpoint; no intervening commits).
- Slice: SOURCE/OFFLINE implementation of the provider SampleContext verifier only. No commit, staging, push, merge, deploy, netns creation, OpenVPN execution, network access or real-credential use. Nothing in this receipt qualifies installed Linux behavior; the real driver path remains UNQUALIFIED pending an explicitly authorized isolated-platform replay.
- Contract: `docs/web-control-centre/provider-sample-runner-contract-20261214.md` — sections 1–8 preserved verbatim (including section 7 historical text); settled D1–D3 appended as new section 9.

## Deliverables

All new files are untracked; the only modified tracked file is the contract document (append-only).

| File | SHA-256 | Bytes |
|---|---|---|
| `src/nexus/management/provider_sample_verifier.py` | `d183154beb0bc78e1ae6b81af846f302a5fb999c948bf91a0c93bc00426b4532` | 27959 |
| `nexus/management/provider_sample_verifier.py` (mirror, byte-identical to src) | `d183154beb0bc78e1ae6b81af846f302a5fb999c948bf91a0c93bc00426b4532` | 27959 |
| `tests/test_provider_sample_verifier.py` | `70cd11536ec1f9ac6f42ea58626ca0fb4ea1ae02e29f8273028c1d77c49e67dd` | 15779 |
| `docs/web-control-centre/provider-sample-runner-contract-20261214.md` (section 9 appended) | `5c7f46c0e83fe388bebaa88e7d0c5578d97a272956dbdb27b508b54000203b99` | 11605 |
| `docs/web-control-centre/evidence/provider-sample-verifier-v1/red.log` | `032c618c987d974ea434f2e9f7d25f6594b630aa69142b145f4f6fc3f208c753` | 2021 |
| `docs/web-control-centre/evidence/provider-sample-verifier-v1/green.log` | `7064a6dbbbff1ca2336c3036e293862ccde53c64b8dac2758bc688a7af6ad596` | 1265 |

Hashes computed at receipt time with `hashlib.sha256` over raw file bytes (Python 3.12.10, Windows).

## Test-first evidence (genuine RED, then GREEN)

Environment: plain system Python 3.12.10 (`C:\Users\giaco\AppData\Local\Programs\Python\Python312`); no `.venv` exists in this repository. pytest 9.2.0, pytest-asyncio 1.5.0. `asyncio_mode = "strict"`. Mandated offline runner: `scripts/safe_pytest.py` (blocks subprocess/socket; enforces packaged `src/nexus` imports).

### RED

Command: `python scripts\safe_pytest.py tests\test_provider_sample_verifier.py` with both module copies (`src/…` and mirror `nexus/…`) temporarily renamed to `*.redbak` so the package genuinely lacks the module.

Observed (verbatim in `evidence/provider-sample-verifier-v1/red.log`):

- `ImportError: cannot import name 'provider_sample_verifier' from 'nexus.management' (H:\nexus-wcc-v01\src\nexus\management\__init__.py)` — packaged SRC path confirmed.
- Collection error, `1 error in 0.13s`, process exit code **2**.
- Guard line: `Offline guard blocked events: []`.

### GREEN

Command: `python scripts\safe_pytest.py tests\test_provider_sample_verifier.py` with both module copies restored.

Observed (verbatim in `evidence/provider-sample-verifier-v1/green.log`):

- `42 passed in 0.44s`, process exit code **0**.
- Guard line: `Offline guard blocked events: []` (no subprocess, socket or network event attempted).
- `Packaged imports: <repo>/src/nexus` confirmed by the runner.

### Test population (15 test functions → 42 collected cases via parametrization)

Construction guards: dedicated `nexus-probe-[a-…-]{1,32}` namespace name (6 cases), typed `ProbeDestination` + callable permit provider, finite bounded `execution_timeout`/`cleanup_timeout` (0 < x ≤ 120, finite, not bool/str — 16 cases).

Pre-spawn rejections (never spawn, trivial cleanup): missing/foreign/expired permit variants; cancelled or unauthorized context; unsafe profile (`script-security 2` + `up` directive); credential shape (CR/LF/NUL injection); occupied namespace blocks on empty-PID precondition.

Behavioral: success requires all four checks (authentication, tunnel, dns, traffic) passed in order plus full cleanup proof (owned process-group termination via killpg of the owned pid only, namespace identity unchanged, boot_id unchanged, baseline snapshot equality, workspace removed; `_target is None`, quarantine empty); child protocol bounded and ordered (`open → authentication → tunnel → dns → traffic → close`); stale/foreign nonce replies never count as success; baseline drift retains custody with `_target` set; boot/identity swap blocks the cleanup proof; quarantine `retry_cleanup()` reconciles custody but always returns `proof_recorded=False`.

Credentials appear only in the stdin JSON payload — asserted absent from argv/kwargs and from the spawn record; spawn env keys are exactly `{PATH, LANG, TMPDIR}` with TMPDIR inside the supervisor-owned workspace.

## Review status (single-agent vs independent-agent)

- The implementation and oracle were reviewed by this single agent in-slice (defects found and fixed: `_quarantine` name collision, retry dict access, `signal.SIGKILL` absent on Windows, lock/snapshot ordering, mirror creation). This is a SINGLE-AGENT review, not an independent-agent review. No independent reviewer has been engaged; that remains open. *(Superseded 2026-12-14: an independent review was subsequently performed and returned REJECT; see the correction pass below.)*

## Pre-existing failures observed (not caused, not fixed by this slice)

- `tests/test_management_batch_composition.py` fails at this branch head for reasons independent of this slice: frozen static-asset proofs (`app.js`/`index.html`/`style.css` merged-hash mismatch) and `__pycache__` contamination of the rglob package set. It was run before and after this slice's file additions with the same failure classes; it is recorded here for honesty, not remediated (out of scope: no UI/defaults edits authorized).

## Truthful split — what remains real-host-held

Offline (this slice) proves only synthetic-seam logic: target/permit binding, protocol ordering, custody retention, cleanup-proof gating, quarantine reconciliation. Necessarily held for a real Linux host with explicit authorization: actual POSIX 0700/0600 enforcement, `flock` exclusivity on the netns inode, real `ip netns` inspection semantics, real openvpn subprocess behavior and auth-file handling, actual route/DNS/tun effects and teardown, `killpg` process-group semantics, and platform isolation qualification. The module refuses non-Linux/non-root execution paths (`linux_privileged_probe_required`), so no false qualification is possible from this environment.

## Work-state

- Nothing committed, staged or pushed (task brief overrides the AGENTS.md commit cadence for this slice).
- Unrelated untracked files in the tree (native-replace evidence dirs/receipts, `scripts/management_native_replace_transaction.py`, `tests/test_management_native_replace_transaction.py`, option-b probe-debug.js) were left untouched.

## Correction pass — 2026-12-14 (independent REJECT remediation)

### Context

The independent review `provider-sample-verifier-independent-20261214.md` (probes pinned `facb9f4152dcc235f9f991d6ab4d7a05a9445534735cc30c36f6eb79a79c6ab9`, unchanged by this pass) returned REJECT against module `d183154b…`: defects P1 (late-spawn custody discarded), P2 (child guard accepted expired permits; no boot_id binding), P3 (cleanup phase spent execution_timeout per command; entry guard blocked cleanup after expiry/cancel), P4 (lock released before workspace cleanup; stale-fd double-close), plus observations P5–P7 and mirror/hash pinning P8. The pre-fix defect evidence is retained verbatim in `evidence/provider-sample-verifier-independent-20261214/independent-probes-run.log` (P1–P4 `defect=yes`).

### What changed (one consolidated pass; details in contract §10)

- P1: `_spawn(session, work_dir)` stores the creation task on both `verifier._spawn_task` and `session.spawn_task`; all exception handlers retain custody (quarantine/workspace/`_target`) while the creation task exists; `retry_cleanup()` resolves a pending spawn (`_resolve_spawn`, bounded shielded wait) and kills the late child; `_command` follows the `namespace_probe._inspections` tracked-task precedent.
- P2: module-level `_child_guard(request, isolated, now, boot_id) -> bool` rejects `now >= expires_at`, expiry beyond `now + 300`, non-isolation and any boot_id mismatch (missing/malformed = mismatch); parent hands its observed `boot_id` in the handshake; child checks the guard at entry, before connect and around every check against its own observed boot identity.
- P3: execution exchanges bounded by TOTAL remaining monotonic time (`deadline - clock()`); cleanup has an independent TOTAL budget via `_phase_budget` consumed by `_snapshot` (zero-arg); `_cleanup_proof` no longer carries the execution-phase guard, so cleanup proceeds after expiry/cancel; incomplete proof ⇒ quarantine, never success.
- P4: workspace removed BEFORE lock release; workspace `OSError` holds lock + fd reference; `lock_fd` cleared after release; exactly one close across retries; idempotent.
- Profile gate: child path applies authoritative `public_profile()` (`nexus.providers.public_data`, inline-CA requirement, fixed ValueError reasons) before executor construction; parent `_PROFILE_DENY` first fence unchanged.
- P6: no invented typed-outcome wiring; `unsupported_profile` remains the only unsupported outcome in `provider_setup.OUTCOMES`; profile rejection keeps exception behavior (conservative fence).
- P7: handshake carries `boot_id` between `nonce` and `expires_at`; child source checks `boot_id`; resolver state remains outside the equality gate per D1 wording.

### Oracle

Test population grew 15 functions/42 cases → 24 functions/51 cases (9 correction cases, no parametrization added). One legitimate fixture correction: the P4 case now uses the synthetic fd-77 lock seam matching the frozen probe's ledger (the original case's `None` lock could not exercise the double-close path). No oracle assertion was weakened; the pre-existing expectation that profile rejection raises `ProviderSampleVerifierError` is preserved.

### Correction RED (honest record)

Run in-session against the pre-fix module (`d183154b…`) with the expanded 51-case oracle: `43 passed, 8 failed`, exit code **1**, guard `blocked events: []`. Failures: P1×2, P2×2, P3×3, P4×1 (the ninth new case, cancel-after-spawn kill-and-hold, is a regression guard that passed before and after). No log file was retained for this intermediate run; the retained pre-fix defect evidence is the reviewer's `independent-probes-run.log` cited above.

### GREEN after the pass

Command: `python scripts\safe_pytest.py tests\test_provider_sample_verifier.py` (Python 3.12.10, pytest 9.2.0, pytest-asyncio 1.5.0, `asyncio_mode=strict`).

Observed (verbatim in `evidence/provider-sample-verifier-v1/green-correction.log`):

- `51 passed in 0.47s`, process exit code **0**; `Packaged imports: <repo>/src/nexus`; guard `Offline guard blocked events: []`.

Frozen probes re-run unmodified (`evidence/provider-sample-verifier-v1/probes-correction-run.log`): `8/8 probes completed; harness_failures=[]`, guard empty, P1–P4 `defect=no`, P8 `mirror_equal=True`. P5's observation flipped as anticipated by the P3 correction (`success_never_returned=False`: the probe's artificial cancelled-then-prove path now completes the proof; its `note=` line is frozen static text). Real cancellation still holds without success via `CancelledError`/`_phase_guard`.

### New state pins (sha256, raw bytes, computed at correction time)

| File | SHA-256 | Bytes |
|---|---|---|
| `src/nexus/management/provider_sample_verifier.py` | `3a5864ad91626a8fbd69bd8ff8a53fc1d3a93b8e15a100c7dbd20c0119167643` | 33943 |
| `nexus/management/provider_sample_verifier.py` (mirror, byte-identical) | `3a5864ad91626a8fbd69bd8ff8a53fc1d3a93b8e15a100c7dbd20c0119167643` | 33943 |
| `tests/test_provider_sample_verifier.py` | `281c3b397e69f9e86341e10c4e10eb650d53bd405f2e15946f8c321978a62a76` | 29620 |
| `docs/web-control-centre/provider-sample-runner-contract-20261214.md` (§10 appended) | `fed08e83f5884fa7d4d8f9234fe1de4db5c3bbe8b76a33c64907de09e1c16b02` | 16380 |
| `docs/web-control-centre/evidence/provider-sample-verifier-v1/green-correction.log` | `898698419939b8dc3164d2aa58f11e5ca203ef440056ccc9e4dc9b322a11b6fc` | 906 |
| `docs/web-control-centre/evidence/provider-sample-verifier-v1/probes-correction-run.log` | `8c53541793b9dc57b4a1232363b877d4cb34be0cdd3fe4a5e0a3e9e26717ae76` | 1953 |
| `docs/web-control-centre/evidence/provider-sample-verifier-independent-20261214/independent-probes.py` (frozen, unchanged) | `facb9f4152dcc235f9f991d6ab4d7a05a9445534735cc30c36f6eb79a79c6ab9` | 23929 |
| `docs/web-control-centre/provider-sample-verifier-independent-20261214.md` (frozen review) | `a57b787ab46c008ab5835b29d1488fdae2ca079f036e80f1c79b5b09c273afa0` | 8536 |

### Honest status and residual gaps (unchanged verdict)

- NOTREADY for the driver implementation packet; the real driver remains UNQUALIFIED pending an explicitly authorized isolated Linux replay. All real-host-held items in the section above remain held.
- An independent re-review of this correction pass is OPEN: the frozen probes were executed by the producer (unmodified hash), which is not an independent re-review.
- P5 residual window: a `cancelled` flag set between the final check guard and `_cleanup_proof` still permits a completed proof to return success; cancellation as `CancelledError` and via `_phase_guard` both hold without success. Recorded, not remediated (no defect determination exists in the frozen probe).
- P6 residual gap: typed matrix rows (`unsupported_profile`/`credentials_rejected` with `cleanup_confirmed=True`) remain unreachable from this verifier because `ProviderSetup.verify` fences any exception to `cleanup_unconfirmed`; reaching them would require a coordinator decision on outcome mapping, not producer invention.
- P7 residual gap: resolver state is not part of the snapshot equality gate (matches D1 wording); recorded as an observation.
- HEAD remains `6677e856fa47b7919d4c24f19bbc1d78e847ac8a`; nothing committed, staged or pushed in this pass.

## Correction pass 2 — 2026-12-14 (P3 budget TOTAL semantics, P5 post-cleanup authority recheck)

### Context and scope

The independent retest (`provider-sample-verifier-independent-retest-20261214.md`, probes pinned `facb9f41…`, unchanged) confirmed P1–P4 `defect=no` but raised two admitted defects against module `3a5864ad…`: **P3** — `_snapshot` passed the full `self._phase_budget` interval to every command (cumulative elapsed could reach 7× the declared cleanup total; frozen retest counterexample E1 measured `elapsed_multiple_of_total=7.0`), `_command`/`_spawn` awaited shielded tasks unbounded, `_exchange` bounded only `readline` while `drain` (line 345) was unbounded (counterexample E2), and `retry_cleanup` re-opened a fresh full budget; **P5** — a `cancelled`/`authorized`-revoked/permit-expired condition arising during or after `_cleanup_proof` still allowed `SampleResult(success)` because no authority recheck ran between the completed proof and the grant. This pass is scoped to the module, its byte-identical mirror, the new oracle tests, and this receipt append only; no driver/metadata/UI/catalogue/server changes, no contract edit, no commit.

### What changed in the module

- **P3 — absolute monotonic phase deadlines.** `_phase_remaining()` computes `deadline - clock()` per call against one latched absolute `_phase_deadline` (execution phase latched in `__call__`; cleanup phase latched independently in `_cleanup_proof` and `retry_cleanup`). `_snapshot` refuses (`sample_phase_timeout`) before any command whose recomputed remaining is `<= 0`; commands 2+ receive strictly decreasing TOTAL remaining, never the interval re-copied. `_command` and `_spawn` bound the caller wait with `wait_for(shield(task), remaining)` — on timeout/cancel the shielded task is NOT abandoned: it stays in `_inspections`/`session.spawn_task` and its own finally still terminates the late child (P1 custody preserved). `_exchange` wraps write + `drain` + `readline` in one `wait_for(whole(), timeout)` so drain can no longer outlive the phase. `_cleanup_proof` runs under its own single cleanup deadline (termination + inspection + FS proof); it refuses to grant while any owned inspection task is unresolved. `retry_cleanup` latches ONE cleanup deadline covering resolve + terminate + snapshot; expiry mid-attempt leaves the session held with references retained and never opens a second full budget within the attempt; a later EXPLICIT retry may latch a new deadline but never yields a proof. The zero-arg `_snapshot` seam uses the instance phase deadline (single in-flight guard per the task brief).
- **P5 — synchronous post-proof recheck.** After `_cleanup_proof` returns True, `_authority_intact(context, permit)` checks `cancelled`, `authorized() is True`, and the finite wall-clock permit window (`now < expires_at <= now + 300`) with NO await between the recheck and the `SampleResult` grant; revocation raises the fixed `sample_result_revoked`. Cleanup itself remains auth-free and cancel-free (D3): the recheck only decides whether a COMPLETED proof may be granted, and an expired execution deadline never gates cleanup. A `cleanup_complete` flag short-circuits all three `__call__` exception handlers after a completed proof — no re-kill, no phantom quarantine, no second lock close on an already-released fd.

### Oracle — genuine RED, then GREEN

- Pre-change state: module/mirror `3a5864ad…` (33943 bytes), tests `16f23bc8…` (61 cases: 51 preserved + 10 new P3/P5).
- **RED (original capture):** `evidence/provider-sample-verifier-v1/red-second-safety-pass.log` — `8 failed, 53 passed in 0.68s`, exit code **1**, guard `blocked events: []`. Failing: P3 decreasing-remaining, P3 phase-exhaustion, P3 cleanup-one-deadline, P3 retry-one-deadline, P3 unresolved-inspection; P5 cancelled-flag, P5 authority-revoked, P5 permit-expiry. The 51 preserved cases passed.
- **Honest amendment (2 of the 10 new tests revised during the implementation pass):** (a) `test_p3_phase_exhaustion_refuses_before_another_command` originally advanced the fake clock inside `_command` only after the first command *returned*; because `_snapshot` computes each command's budget before calling `_command`, the second command was legitimately admitted before exhaustion — the seam was changed to exhaust the phase while the FIRST command runs, so the next admission must refuse. (b) `test_p3_retry_cleanup_uses_one_deadline_and_never_proofs` originally installed `_record_commands` (real zero-arg `_snapshot` over canned `_command`) only AFTER the failing run, so the baseline came from the fixture's synthetic snapshot (`[]`) while the retry snapshot came from the real one (six `[]` entries) — a guaranteed mismatch unrelated to the defect; the seam is now installed BEFORE the run, and the decreasing-remaining assertions target the retry's actual slice `timeouts[7:14]` (the stale trailing `timeouts[:7]` block, written for the old seam order, was removed). Both revisions keep the same defect predicates and fail against the pre-change module.
- **RED re-verification (revised tests vs pre-change module):** `evidence/provider-sample-verifier-v1/red-second-safety-pass-revised-tests.log` — the same 8 FAILED test names, guard `blocked events: []`. Capture artifact recorded honestly: this log's final `X failed, Y passed` summary line was not captured (console interleaving); counts are derivable (61 total − 8 FAILED = 53 passed), and the FAILED list is complete and identical to the original RED capture. The pre-change module existed on disk only as the mirror at that point (both module copies are untracked, so no git copy exists); it was temporarily placed on the src path for this run and the new implementation restored afterward (mirror then synced).
- **GREEN:** `python scripts\safe_pytest.py tests\test_provider_sample_verifier.py` (Python 3.12.10, pytest 9.2.0, pytest-asyncio 1.5.0, `asyncio_mode=strict`) — `evidence/provider-sample-verifier-v1/green-second-safety-pass.log`: `61 passed in 0.56s`, exit code **0**, `Packaged imports: <repo>/src/nexus`, guard `Offline guard blocked events: []`. All 51 preserved cases pass unchanged; no assertion was weakened (the two revised tests assert strictly the same defect predicates, now against the correct seam order).

### Frozen probes re-run (hash unchanged)

`independent-probes.py` (`facb9f41…`, 23929 bytes) executed unmodified: `evidence/provider-sample-verifier-v1/probes-second-safety-pass-run.log` — `8/8 probes completed; harness_failures=[]`, guard `blocked events: []`.

- P1–P4: `defect=no` (unchanged from the correction pass; P4 `close_attempts_on_fd77=1`, `retry_outcome=cleaned`, `proof_recorded=False`).
- P5: flipped as the fix requires — `disposition=sample_result_revoked`, `success_never_returned=True`, `custody_retained=False`, `lock_fd_retained=None`, `process_object_exited=True`. The probe's `note=` text is frozen static wording from the pre-fix run ("entry _phase_guard rejects … only kill+hold runs") and no longer describes the mechanism; the observation fields are the evidence. Recorded as a probe-text limitation, not a module defect.
- P3: the probe's static clock (1000.0) cannot discriminate decreasing TOTAL budgets, so it still records `cleanup_timeouts=[15.0]` with `cleanup_phase_timeout_within_budget=True`, `defect=no`. TOTAL semantics are proven by the new fake-clock oracle tests (`_FakeClock` + `_advance`), not by this probe — recorded so the static probe is not over-read.
- P6: unchanged observation (`typed_rows_reachable=False`); P7: unchanged (resolver state outside the equality gate per D1). Both remain documented observations; no resolver claim, no typed-matrix wiring was added in this pass.
- P8: `src=b4708877… mirror=b4708877… mirror_equal=True`.

### P3 erratum counterexamples re-verified (E1/E2)

The independent retest's frozen counterexamples (`p3-erratum-counterexample.py`, unmodified) were re-run against the fixed module: `evidence/provider-sample-verifier-v1/p3-erratum-counterexample-post-fix.log` (sha256 `277fd00be2d2b365340d47fa1b6e02d5f6386b9db7b8cb9629a1fdb2a9e42b9c`, 390 bytes), guard `blocked events: []`.

- **E1 (same-budget 7× violation) no longer reproduces.** The harness now raises the typed `ProviderSampleVerifierError('sample_phase_timeout')` from `_snapshot` itself: after the first command consumes its budget, the recomputed TOTAL remaining is `<= 0` and the next command is refused BEFORE admission — the scenario fail-closes by refusal instead of running 7 commands past the declared total. The harness records this as a case failure (exit 1) only because it expected an OBSERVATION line, not a typed rejection; the defect predicate (elapsed > declared total with commands admitted) is no longer reachable.
- **E2 (unbounded drain): the counterexample's indicator measured the wrong quantity.** It waits 0.05 s on the outside while the exchange's own declared budget is 15.0 s, so "inner still pending on drain" is expected even when drain IS bounded. A decisive re-check (`evidence/provider-sample-verifier-v1/e2-decisive-drain-check.py`, sha256 `72772cfbfcac91aea481a78c35cc8f8aeba7a0f6c24aebe7fa3f4b7b9ddcdc76`, 2622 bytes; log sha256 `993ac10a6e4dee45849bbfd09778e1c90304f9e9192eabdfd37c2c997533ef46`, 220 bytes) passes a 0.05 s timeout directly to `_exchange` with a never-completing drain: `elapsed=0.062 s` → `drain_bounded_by_exchange_timeout=True` (TimeoutError within the declared budget). Under the pre-fix code the same call hangs indefinitely (drain awaited outside any bound). E2 is fixed.

### State pins (sha256, raw bytes, computed at append time)

| File | SHA-256 | Bytes |
|---|---|---|
| `src/nexus/management/provider_sample_verifier.py` | `b470887779e1de9b5bfcab9b906ef69028c3a0de6efbe5de6de39859babfb936` | 39880 |
| `nexus/management/provider_sample_verifier.py` (mirror, byte-identical) | `b470887779e1de9b5bfcab9b906ef69028c3a0de6efbe5de6de39859babfb936` | 39880 |
| `tests/test_provider_sample_verifier.py` (61 cases) | `4bef3a316d70ed95c6befa1e15dbf399f387991e1cb04a0834e0d551d4ce30b5` | 42174 |
| `evidence/provider-sample-verifier-v1/red-second-safety-pass.log` (original RED) | `a4c2c67fbdd7b9d34018f0380d6df1fbad8fd6206aa5fb193f844ed3` | 13125 |
| `evidence/provider-sample-verifier-v1/red-second-safety-pass-revised-tests.log` (RED re-verification) | `9c23b103b55cd65b41a3a7e6bf8ac7902033f1a9d5d00dd034c2b4653d2f0e84` | 13948 |
| `evidence/provider-sample-verifier-v1/green-second-safety-pass.log` | `78A7E7533746B2E12BA537C8CA622CAA5A4F7EE7ECE0898ED344BF3CEB284CA0` | 1265 |
| `evidence/provider-sample-verifier-v1/probes-second-safety-pass-run.log` | `7AA12ED8EC4DCC48DE9A530B05713D90213A519FB004B4151488BDF6DDACFFC7` | 1962 |
| `evidence/provider-sample-verifier-independent-20261214/independent-probes.py` (frozen, unchanged) | `facb9f4152dcc235f9f991d6ab4d7a05a9445534735cc30c36f6eb79a79c6ab9` | 23929 |

(Hex digests shown lower-case; `Get-FileHash` prints upper-case — comparison is case-insensitive. The contract §10 pins remain those of the correction pass — the contract was not edited in this pass.)

### Honest status, limits and residual gaps

- **Verdict: NOTREADY** for the driver implementation packet, unchanged. The critical P3/P5 remediation is proven within this slice (RED→GREEN with genuine captures + frozen-probe re-run), but the probes were executed by the producer; an **independent re-review remains OPEN** and is the gate for flipping any verdict.
- P3 limit (honest): the cleanup deadline is enforced at await boundaries, not preemptively — blocking filesystem latency inside `session.work.cleanup()` is not interruptible by the deadline; the proof still refuses to grant on any post-await elapsed check, but a single blocking FS call can exceed the declared cleanup total in wall-clock terms. Recorded, not remediated (no preemption primitive is available in this scope).
- P3 limit: `_resolve_spawn`/`_terminate_owned` waits are bounded by remaining, but a creation task that outlives the cleanup budget stays referenced by the session and is only resolved by a later EXPLICIT `retry_cleanup` (which may latch a new cleanup deadline; it never yields a proof).
- P5 limit: the recheck covers `cancelled`, `authorized()` and the finite permit window at grant time; a revocation landing between the recheck and the caller's receipt of `SampleResult` is outside any check (no await exists there, so the window is synchronous-only).
- P6/P7: unchanged documented observations (typed matrix rows unreachable from this verifier; resolver state outside the equality gate). No new claims.
- Real-host-held items (POSIX modes, `flock` exclusivity, real `ip netns`/openvpn/killpg semantics) remain held; the module still refuses non-Linux privileged execution. Nothing in this pass qualifies installed Linux behavior.
- Work state: nothing committed, staged or pushed; branch `feature/web-control-centre-v01` at HEAD `6677e856`; the only tracked modification remains contract §10 (from the correction pass, untouched here). The temporary module swap used for the RED re-verification was restored and hash-verified (`b4708877…` on both copies; P8 `mirror_equal=True`).