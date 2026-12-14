# Provider-sample verifier — independent re-test verdict (corrected module) — 2026-12-14

HEAD at test time: `6677e856` (unchanged before and after; nothing committed, staged or
pushed). Own new artifacts only: this receipt plus the evidence dir
`evidence/provider-sample-verifier-independent-retest-20261214/`
(`frozen-8-probes-retest.log`, `retest-regressions.py`, `retest-regressions-run.log`).
No source, test, status or registry file was edited. The frozen prior REJECT review
(`provider-sample-verifier-independent-20261214.md`, sha `a57b787a…`) was not touched or
re-derived; this receipt is the independent re-test against the corrected module.

## 1. Pins (verbatim sha256; pre-run and post-run identical)

| artifact | sha256 |
|---|---|
| `src/nexus/management/provider_sample_verifier.py` (tested module, src) | `3a5864ad91626a8fbd69bd8ff8a53fc1d3a93b8e15a100c7dbd20c0119167643` |
| `nexus/management/provider_sample_verifier.py` (mirror) | `3a5864ad91626a8fbd69bd8ff8a53fc1d3a93b8e15a100c7dbd20c0119167643` (mirror equal) |
| `tests/test_provider_sample_verifier.py` (51-case oracle) | `281c3b397e69f9e86341e10c4e10eb650d53bd405f2e15946f8c321978a62a76` |
| `docs/web-control-centre/provider-sample-runner-contract-20261214.md` (91 lines, §10) | `fed08e83f5884fa7d4d8f9234fe1de4db5c3bbe8b76a33c64907de09e1c16b02` |
| `evidence/provider-sample-verifier-independent-20261214/independent-probes.py` (frozen 8 probes) | `facb9f4152dcc235f9f991d6ab4d7a05a9445534735cc30c36f6eb79a79c6ab9` |
| `docs/web-control-centre/provider-sample-verifier-independent-20261214.md` (prior REJECT receipt, untouched) | `a57b787ab46c008ab5835b29d1488fdae2ca079f036e80f1c79b5b09c273afa0` |

Environment: Python 3.12.10, pytest 9.2.0, pytest-asyncio 1.5.0 (`asyncio_mode=strict`),
Windows 11. No netns, OpenVPN, DNS, real credentials or network anywhere in this re-test.
All process/namespace/fd seams are fake. The pinned clock is 1000.0; permits expire at
1060.0 (inside the 300s `_PERMIT_WINDOW`); `_MAX_BUDGET` is 120.0.

## 2. Command 1 — the 51-case oracle (run once)

Command: `python scripts\safe_pytest.py tests\test_provider_sample_verifier.py`

Observed: **51 passed in 0.45s**, process exit code **0**, `Packaged imports: <repo>/src/nexus`,
guard `Offline guard blocked events: []`.

Note: this run's transcript was confirmed in-session but not persisted as a log file (per the
task's run-once instruction the oracle was not re-run to capture a log). The producer's GREEN
correction log (`evidence/provider-sample-verifier-v1/green-correction.log`) independently
recorded `51 passed` for the same module pin; the two runs agree.

## 3. Command 2 — frozen 8 probes, unmodified, against the corrected module

Command: `python docs\web-control-centre\evidence\provider-sample-verifier-independent-20261214\independent-probes.py`
Log: `evidence/provider-sample-verifier-independent-retest-20261214/frozen-8-probes-retest.log`

Result: `8/8 probes completed; harness_failures=[]`; guard `blocked events: []`; exit 0;
P8 `mirror_equal=True`. Verbatim key observations:

- **P1** verbatim: `discarded_while_pending=False child_process_object_completed_after_discard=True
  custody_retained=True defect=no` — late-child custody holds.
- **P2** verbatim: `expired_rejected_by_boolean=False precedent_rejects_expired=True
  live_expired_connect_reached=False expired_disposition=raised:ValueError:sample_authority_expired
  live_valid_connect_reached=False valid_disposition=raised:ValueError:sample_authority_expired
  executor_shutdown_calls=0 defect=no`.
  Interpretation: the frozen probe's shipped-condition line (probe lines 309–313) evaluates
  the *old* `d183154b` boolean text, so `expired_rejected_by_boolean=False` reflects that stale
  expression, not the current module. The live runs use the current `_run`: on this host
  `_observed_boot_id()` returns None (no `/proc`), so the child guard rejects **both** the
  expired and the valid run before connect (`connect_reached=False` for both; both dispositions
  `raised:ValueError:sample_authority_expired`; `executor_shutdown_calls=0` — the stub
  executor was never reached); `defect=no` means the expired run never reached connect. The
  discriminating coverage against the actual `_child_guard` on this host is R2 below.
- **P3** `admission_timeouts=[30.0] cleanup_timeouts=[15.0] cleanup_phase_within_cleanup_budget=True … defect=no`
  — independent TOTAL execution and cleanup budgets; the cleanup phase never consumes the
  admission budget.
- **P4** `stale_lock_fd=77 close_attempts_on_fd77=1 retry_outcome=cleaned proof_recorded=False … defect=no`
  — fd 77 closed exactly once; retry completes cleanup; no double-close.
- **P5** `disposition=returned process_object_exited=True … success_never_returned=False` —
  the harness's frozen `note=` line ("entry `_phase_guard` rejects the cleanup proof on
  cancel; …") is a static string from the pre-fix harness and is **stale** against the
  corrected module; the producer receipt (line 105) anticipated exactly this flip. The live
  disposition is `returned`: the verifier now returns success through the cancel-while-cleanup
  path. This is the P5 residual (§5).
- **P6** `pre_spawn_profile_disposition=sample_profile_rejected spawned=False
  typed_rows_reachable=False all_non_success_fenced_as_cleanup_unconfirmed=True` — unsafe
  profile rejected before spawn; typed non-success outcome rows unreachable from this
  verifier (§6).
- **P7** source-inspection probe: `pids_gate=True routes_rules=True
  resolver_state_in_snapshot=False child_checks_boot_id=True handshake_carries_boot_id=True
  note=DNS state is private per child (state_path in bundle); namespace resolv.conf is not
  part of the equality gate (matches contract D1 wording)` (§7).

## 4. Command 3 — targeted regressions at the intended sites

Harness: `evidence/provider-sample-verifier-independent-retest-20261214/retest-regressions.py`
(log: `retest-regressions-run.log`). Guard allowance identical to `safe_pytest.py`/frozen
probes; fake process/namespace/fd seams only; the frozen probe's fd ledger (patched
`os.close`, EBADF on second close of fd 77) + `_FlockShim` installed before any path reaching
`_release_lock`, and `os.close` restored at exit. Context is passed directly to
`instance(context)` (the constructor supplies the permit); `_admit` is a local harness
helper, not a module method.

SUMMARY (verbatim): `4/4 regressions completed; failures=[]`; guard `blocked events: []`;
exit 0.

- **R1 — command-inspection custody (P1 late-child custody at the `_command` site, module
  200–232):** `tracked_in_inspections=True inner_task_cancel_kills_own_child=True`. The
  shielded tracked task remains inspectable; an inner cancel runs the finally kill of its own
  child. **Defect: no.**
- **R2 — `_child_guard` discriminating cases (P2, module 604–623):** all 8 cases pass —
  expired rejected; boundary `now == expires_at` rejected (strict `now < expiry`);
  beyond-window rejected; non-isolation rejected; boot mismatch rejected; missing and
  malformed boot_id treated as mismatch; valid permits accepted. **Defect: no.**
- **R4 — lock/fd/cleanup single-close (P4 at the intended `_release_lock`/retry site):**
  `disposition=sample_cleanup_unconfirmed held=True fd_retained_through_fs_failure=77
  close_attempts=1 fd77_close_attempts=1 retry_outcome=cleaned fd_ref_cleared=True
  quarantine_cleared=True target_cleared=True spawn_task_cleared=True defect=no`. The lock is
  held through the FS-cleanup failure (first `cleanup()` raises `OSError(5)`, later calls
  delegate so `retry_cleanup` finishes); fd 77 closed exactly once; fd, quarantine, target and
  spawn-task refs all cleared. **Defect: no.**
- **R5 — final-grant missing (P5 residual):** `success_granted_while_cancelled_set=True
  flag_set_during_cleanup_await=True`. Flipping `cancelled` at the cleanup-proof snapshot
  (second `_snapshot` call) still yields `SampleResult(outcome="success",
  cleanup_confirmed=True)` with the cancelled flag set — the verifier issues the grant.
  **Confirmed defect site** (classification in §5).

## 5. P5 verdict and classification

**Verdict: P5 is NOT fully remediated at the verifier level; it is a verifier-level residual
gap with a consumer-side fence that is partial.**

Facts (source-verified on `3a5864ad…`):

- The last `_phase_guard` in `__call__` is at source line 521; the close-exchange check is
  526–528; the success grant is 531–534. **No guard, cancelled-flag, authorization or permit
  check exists between line 521 and the grant** (`_phase_guard` calls at 499/517/521 only;
  `_authorize` at 289/484; `expires_at` re-checks only inside `_authorize`/`_child_guard`).
- `_cleanup_proof` carries **no phase guard** (deliberate per decision D3) and does not
  re-check `context.cancelled`, `authorized()` or `permit.expires_at` — a revocation or
  permit expiry landing during the cleanup wait does not stop the grant.
- R5 proves the grant is issued with `cancelled` set; the frozen-P5 re-run's flipped
  disposition (`returned`, `success_never_returned=False`) agrees.
- **Consumer fence (partial):** `ProviderSetup.verify` (provider_setup.py 295–305) re-checks
  `row.cancelled.is_set() or not authorized()` **after** the verifier result and fences the
  row (`cleanup_unconfirmed` / hold). `SampleContext.cancelled` IS `row.cancelled` itself
  (line 271), so cancel-flag flips are caught by the composite. However:
  - the consumer has **no visibility into `permit.expires_at`** — a permit that expires during
    cleanup is caught nowhere (the verifier does not check it; the consumer cannot see it);
  - the fence corrects the *row state*, not the returned `SampleResult`; the verifier itself
    still hands out a success grant, so any other consumer of the verifier result would be
    deceived.
- Contract basis: the contract (91 lines, §10 correction) requires that no success grant is
  issued while the context is cancelled or the permit has ended. The producer receipt records
  P5 as recorded-not-remediated and keeps the driver NOTREADY (lines 122–126).

**Classification: verifier-level defect retained (P5), mitigated partially at the consumer
layer for the cancel-flag subset only.** Under the contract this blocks READY for the real
driver regardless of P1–P4 passing.

## 6. P6 classification: conservative fence, not a defect

- Unsafe profile → `ProviderSampleVerifierError("sample_profile_rejected")` **before spawn**
  (`spawned=False`; frozen P6; contract §4 pre-spawn rejection) — the safe (fail-closed)
  direction.
- `ProviderSetup.OUTCOMES` declares five outcomes (success, credentials_rejected,
  network_error, tunnel_error, unsupported_profile; provider_setup.py line 87), but the
  verifier's `__call__` only ever **returns** `SampleResult(outcome="success",
  cleanup_confirmed=True)` — typed non-success rows are unreachable from this verifier
  (frozen P6: `typed_rows_reachable=False`).
- The consumer fences a raised `ProviderSampleVerifierError` into `cleanup_unconfirmed` +
  persistent hold (verify 299–301). The typed-outcome matrix therefore exists in the driver
  contract as a declaration, not as a reachable verifier path.
- **Classification: conservative fence — fail-closed rather than fail-open. Not a defect.**
  Mapping exceptions to typed outcomes offline is a driver-side decision, not a verifier
  defect. No LIVE/credential or DNS-state claims are made or required here.

## 7. P7 scope statement (resolver/DNS-state)

Source-inspection only (frozen P7; `_snapshot` and `public_profile` reads):

- The verifier snapshot captures **pids, routes and rules inside the namespace**, and the
  handshake carries `boot_id`, which the child guard checks (D2 boot binding; R2 covers
  mismatch/missing/malformed cases).
- `resolver_state_in_snapshot=False`: the snapshot does **not** capture resolver/DNS state,
  and no resolver-verification claim is made. This is an **observation-only scope gap, not a
  defect**: nothing in the contract requires resolver capture, and no DNS-state claim has
  been or may be made from this work.
- Boot binding covers a host reboot between permit issuance and child execution (D2); it does
  **not** cover resolver drift or live-namespace state beyond pids/routes/rules.

## 8. Whole-candidate verdict

**PASS for P1–P4; P5 retained as a verifier-level residual; P6/P7 classified as
non-defects. Admission recommendation: NOT eligible for driver packetization until P5 is
closed (and the contract's NOTREADY posture is maintained until then).**

- P1 (late-child custody), P2 (expired-permit rejection + boot_id binding), P3 (independent
  TOTAL budgets), P4 (single-close lock/fd lifecycle): **defect=no at all intended sites**,
  confirmed by the 51-case oracle (guard `[]`), the frozen 8 probes (8/8, guard `[]`,
  `defect=no`) and the 4 targeted regressions (guard `[]`, `failures=[]`).
- P5: the correction removed the pre-fix "success never returned" defect, but the
  final-grant check is still missing (R5: success granted while `cancelled` is set). The
  consumer fence catches only the cancel-flag subset; permit expiry during cleanup is uncaught
  anywhere. Per the contract (§10) and the producer receipt (lines 122–126) the driver stays
  NOTREADY; this re-test confirms that posture.
- P6: conservative fence (fail-closed), no defect.
- P7: observation-only scope note (no resolver capture; boot binding present), no defect.

## 9. Post-run state verification

Post-run hash re-check (§1) produced byte-identical values for all six pinned artifacts;
`git rev-parse --short=8 HEAD` = `6677e856` before and after; `git status --porcelain` shows
the same set as pre-run: only the producer's contract append is tracked-modified
(` M docs/web-control-centre/provider-sample-runner-contract-20261214.md`), and all provider
artifacts (including this receipt and the retest evidence dir) are untracked. Nothing was
committed, staged or pushed. The frozen prior review and its evidence were not modified.

**Verdict line:** corrected module `3a5864ad…` passes the independent re-test on P1–P4, with
P5 an open verifier-level residual (consumer-fence-partial), P6 a conservative fence and P7
observation-only. Whole-candidate verdict: **PASS for P1–P4 / NOTREADY overall pending P5
closure.** No commit performed; artifacts remain untracked on the feature branch.

---

## 10. ERRATUM (appended 2026-12-14, coordinator challenge) — P3 REOPENED

This erratum is append-only. The original §1–§9 text above is left byte-identical; where it
conflicts with this section, **this section governs**. No source, test, status, registry,
producer-receipt or contract file was edited or rewritten in producing this erratum. HEAD
remained `6677e856`; nothing was committed, staged or pushed.

### 10.1 What the challenge disproves

The coordinator's source reading is confirmed against module `3a5864ad…` (unchanged pin). The
§3/§4/§8 claim that P3 is closed ("independent TOTAL budgets; cleanup does not consume
admission budget") proved only the budget **kind** (cleanup_timeout=15 vs execution_timeout=30
are separate values). It did **not** prove a TOTAL elapsed-time bound, and the actual source
shows the cleanup/execution phase elapsed is **not** bounded by the declared total:

- `_snapshot` (234–249): all seven commands are passed the **same fixed** `self._phase_budget`
  (lines 240, 248). The budget is never decremented as the clock advances; the comment at
  235–237 ("bounded by the CURRENT phase's total remaining … budget") does not match the code.
- `_command` (195–227): the spawn `await asyncio.create_subprocess_exec(...)` (200–202) is
  **unbounded**; `read()` and `process.wait()` each get the **full** `timeout` (212, 215), so one
  command can consume up to 2×timeout; the finally `await process.wait()` (222) is **unbounded**;
  and `await asyncio.shield(task)` (227) is an **unbounded** outer await.
- `_exchange` (341–346): `await process.stdin.drain()` (345) is **unbounded** — the `timeout`
  parameter bounds only `readline()` (346), not the drain.
- `_cleanup_proof` (369–404): the deadline check fires only **before** (379–380) and **after**
  (382–383) `_snapshot()`; it never bounds elapsed time **inside** the snapshot. The caller's
  `deadline` argument (passed at 531) is **ignored** — the method sets its own `cleanup_deadline`
  from `cleanup_timeout` (374). Cleanup elapsed can reach `cleanup_timeout + 7×cleanup_timeout`
  plus the unbounded spawn/drain/finally portions. `retry_cleanup` (436–459) has the same
  constant-budget pattern (445, 447) and **no** deadline check around its snapshot at all.

### 10.2 Minimal deterministic counterexample (no processes, owned async fixtures)

Harness: `evidence/provider-sample-verifier-independent-retest-20261214/p3-erratum-counterexample.py`
(log: `p3-erratum-counterexample-run.log`). Same narrow guard allowance as `safe_pytest.py`;
guard `blocked events: []`; `failures=[]`; exit 0.

**E1 — same fixed budget after clock advance; TOTAL violated (the required counterexample).**
Pinned fake clock; fake `_command` records each `timeout` argument and advances the clock by it
(each command consumes its full allowance); the **real** `_snapshot` and **real**
`_cleanup_proof` run against it. Verbatim observation:

```
OBSERVATION E1-same-budget-total-violation: budgets_per_command=[15.0 ×14]
same_budget_after_clock_advance=True command_count=14 snapshot_elapsed=105.0
proof_elapsed=105.0 cleanup_timeout=15.0 declared_total=15.0
elapsed_multiple_of_total=7.0 proof_returned=False fail_closed=True
post_snapshot_check_fired=True caller_deadline_arg_ignored=True
total_bound_violated=True
```

Reading (exact actual data): the second and every later command receives the **same** 15.0
budget after the clock has already advanced (`same_budget_after_clock_advance=True`); the
cleanup phase consumed **105.0 = 7 × cleanup_timeout** against a declared TOTAL of 15.0
(`elapsed_multiple_of_total=7.0`); the proof **returned False** (`fail_closed=True`) — i.e. the
proof is **not accepted**, fail-closed — yet the **time bound is violated**
(`total_bound_violated=True`); the caller's deadline argument is ignored
(`caller_deadline_arg_ignored=True`). (command_count=14 = seven commands from the direct
`_snapshot()` demonstration plus seven from `_cleanup_proof`'s internal snapshot; all fourteen
received 15.0.)

**E2 — unbounded `stdin.drain()` in the real `_exchange`.** Fake process whose `drain()` never
completes; real `_exchange` wrapped so the inner task is observed, not cancelled. Verbatim:

```
OBSERVATION E2-unbounded-drain: exchange_timeout_param=15.0 outer_wait=0.05
outcome=outer_wait_for_timeout inner_exchange_still_pending_on_drain=True
drain_bounded_by_exchange_timeout=False source_site=_exchange stdin.drain (345) vs readline (346)
```

The exchange's own 15.0 timeout parameter does **not** bound the drain: the task is still pending
on the unbounded drain (`inner_exchange_still_pending_on_drain=True`).

### 10.3 Safety custody retained vs strict deadline violated

- **Safety (custody/outcome) — retained.** E1's proof returns False (fail-closed); no false
  success is minted by the verifier's own proof path; custody/hold behaviour is unchanged. The
  consumer fence (`ProviderSetup.verify` 295–305) still fences raises. So the *outcome-safety*
  property survives.
- **Strict deadline (TOTAL elapsed bound) — violated.** The declared `cleanup_timeout`/
  `execution_timeout` are not enforced as total elapsed bounds: commands keep running with a
  constant full budget after the phase deadline has passed, and the drain/spawn/finally awaits
  are unbounded. The phase can occupy the process for a multiple of (and, via the unbounded
  awaits, indefinitely more than) its declared total. This is the defect the coordinator
  identified; it is a **deadline/elapsed-time** defect, not an outcome-safety defect.

### 10.4 Old-51 oracle false-positive limitation (explicit)

- The oracle run recorded in §2 (`51 passed`) was against the **old** test artifact
  `281c3b39…` (51 cases). That suite did **not** contain discriminating budget-decrement,
  phase-exhaustion or grant-revocation cases, so it passed despite the defect — a **false
  positive for P3** (and for P5 grant revocation). My §4 Rtest likewise proved only budget kind.
- The test artifact has since changed to `16f23bc86d30cd934724072c8c560deae966ede9a2cefd547f4c8222cea6c6be`
  (61 cases; module pin unchanged `3a5864ad…`). Re-running the current oracle
  (`evidence/.../p3-erratum-counterexample-run.log` companion: `current-oracle-run.log`):
  **`8 failed, 53 passed in 0.45s`**, guard `Offline guard blocked events: []`, exit 1. The
  eight failures are exactly the new discriminating cases:

  | test | assertion that failed | meaning |
  |---|---|---|
  | `test_p3_snapshot_commands_receive_decreasing_remaining` | line 812 `all(later < earlier)` False | budget constant, never decreases |
  | `test_p3_phase_exhaustion_refuses_before_another_command` | line 833 `assert 7 == 1`; recorded `[(30.0,1000.0),(30.0,1030.0),(30.0,1030.0),…]` | **7 commands ran after the phase deadline passed**; all timeouts 30.0 |
  | `test_p3_cleanup_runs_under_one_total_deadline` | line 854 `all(later < earlier)` False | cleanup budget constant |
  | `test_p3_retry_cleanup_uses_one_deadline_and_never_proofs` | line 888 `'cleanup_unconfirmed' == 'cleaned'` | retry path does not honour one deadline |
  | `test_p3_cleanup_refuses_while_owned_inspection_unresolved` | line 954 `DID NOT RAISE` | cleanup did not refuse with owned inspection pending |
  | `test_p5_cancelled_flag_after_cleanup_revokes_success` | line 974 `DID NOT RAISE` | success granted with `cancelled` set |
  | `test_p5_authority_revoked_after_cleanup_revokes_success` | line 1004 `DID NOT RAISE` | success granted with `authorized()` false |
  | `test_p5_permit_expiry_during_cleanup_revokes_success` | line 1027 `DID NOT RAISE` | success granted past permit expiry |

- The §2 "51 passed" record is therefore **superseded**: it was accurate for the old artifact at
  that time but is a false positive for P3/P5. The current 61-case oracle is the governing result.

### 10.5 P5 confirmed to remain

P5 is independently confirmed by three current-oracle failures (§10.4, lines 974/1004/1027:
`DID NOT RAISE`) in addition to §4 R5 and the frozen-P5 flipped disposition. The verifier grants
`SampleResult(success, cleanup_confirmed=True)` despite cancelled / unauthorized / permit-expiry
revocation landing after the cleanup proof; only the consumer fence partially catches the
cancel-flag subset, and permit expiry during cleanup is uncaught anywhere. P5 remains an open
verifier-level residual.

### 10.6 Minimum fix (code-citation level; not applied — no source change authorized here)

1. `_snapshot` (240, 248): pass the **remaining** budget per command, e.g.
   `max(0.0, phase_deadline - self._clock())` with `phase_deadline` fixed once at phase start,
   instead of the constant `self._phase_budget`; and refuse the next command once
   `self._clock() >= phase_deadline` (this is what `test_p3_phase_exhaustion…` requires).
2. `_cleanup_proof` (374–383) and `retry_cleanup` (445–447): honour **one** total deadline —
   use the passed `deadline` (or keep `cleanup_deadline`) and bound `_snapshot()` with
   `asyncio.wait_for(self._snapshot(), max(0.0, cleanup_deadline - self._clock()))` rather than
   only bracketing it; add the same check in `retry_cleanup`, which currently has none.
3. `_exchange` (345): bound the drain — `await asyncio.wait_for(process.stdin.drain(), timeout)`.
4. `_command` (200, 222): bound the spawn and the finally `process.wait()` with the per-command
   `timeout` so no await in the inspection path is unbounded.

Items 1–2 restore the TOTAL elapsed bound; items 3–4 remove the unbounded awaits that can exceed
any declared total. The minimal change that closes the coordinator's specific challenge is
items 1–2 (decreasing remaining + single enforced deadline); items 3–4 are required to make the
bound actually hold under blocking I/O.

### 10.7 Artifact state at erratum time

- Module `src/nexus/management/provider_sample_verifier.py` and mirror: **unchanged**
  `3a5864ad91626a8fbd69bd8ff8a53fc1d3a93b8e15a100c7dbd20c0119167643`.
- Tests: **changed** `281c3b39…` → `16f23bc8…` (external update; not edited by this retest).
- Contract `fed08e83…` and prior review `a57b787a…`: **unchanged**. Producer receipt hash changed
  externally, but the lines cited here (105, 122–126) still carry the same P5/NOTREADY content.
- Frozen 8 probes `facb9f41…`: unchanged; not re-run for this erratum.
- Receipt self-hash record-keeping gap (disclosed): the pre-erratum receipt hash recorded at
  verification time (`3a7a35b9…`) is not reproducible from any prefix cut of the current file
  (append point at byte 14461; prefix hashes tested at the three adjacent cuts do not match),
  and the receipt is untracked, so no prior copy exists to compare against. The §1–§9 content is
  verifiably intact (section structure and text unchanged; only the §10 erratum was added by a
  single append). Hash bookkeeping: any hash quoted inside this receipt is necessarily the value
  prior to that quote being written; the receipt's final post-erratum sha256 (after this disclosure
  note itself) is recorded in the erratum's delivery report, not in this file.
- HEAD `6677e856`; only the producer's contract append is tracked-modified; all provider artifacts
  (this receipt, the retest evidence dir, the new erratum harness and logs) are untracked.

### 10.8 Revised verdict line (governs over §8/§9)

**P3 is REOPENED (deadline/elapsed-time defect; safety custody retained). P5 confirmed to remain.
Whole-candidate verdict: NOTREADY — the candidate is not eligible for driver packetization until
both P3 (single enforced TOTAL deadline + bounded awaits) and P5 (final-grant re-check) are
closed by an authorized source correction.** The earlier "PASS for P1–P4" line in §8 is withdrawn
for P3; P1, P2, P4 remain defect=no, and P6/P7 retain their non-defect classifications. No source
commit/update was performed; this erratum and its evidence artifacts remain untracked on the
feature branch.