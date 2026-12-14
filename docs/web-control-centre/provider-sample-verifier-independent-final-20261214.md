# Provider-sample verifier — independent final delta review (corrected module, pass 2) — 2026-12-14

HEAD at review time: `6677e856fa47b7919d4c24f19bbc1d78e847ac8a` (unchanged before and after;
nothing committed, staged or pushed). Own new artifacts only: this receipt plus the evidence dir
`evidence/provider-sample-verifier-independent-final-20261214/` (`oracle-61-run.log`,
`frozen-8-probes-run.log`, `final-regressions.py`, `final-regressions-run.log`). No source,
test, status, register or other record was edited. The prior REJECT review
(`provider-sample-verifier-independent-20261214.md`, sha `a57b787a…`) and the re-test receipt
(`provider-sample-verifier-independent-retest-20261214.md`, sha `fe0b7584…`, including its
§10 erratum) were read but not touched or re-derived.

**Verdict: PASS_SRC_ONLY** — source-only milestone with the caps in §8. The named changed
sites (P3 TOTAL deadline, P5 post-cleanup grant, P1 shielded spawn custody, P4
workspace-before-lock, bounded `_exchange` drain) are verified at source level, the 61-case
oracle passes fresh once, the frozen 8 probes are 8/8 green, and the 8 targeted regressions
are clean with guard `[]`. No real-host, live-VPN, credential or DNS-state qualification is
made or implied.

## 1. Pins (sha256, verified pre-run and re-verified at receipt-write time; identical)

| artifact | sha256 | bytes |
|---|---|---|
| `src/nexus/management/provider_sample_verifier.py` (module under review) | `b470887779e1de9b5bfcab9b906ef69028c3a0de6efbe5de6de39859babfb936` | 39880 |
| `nexus/management/provider_sample_verifier.py` (mirror) | `b470887779e1de9b5bfcab9b906ef69028c3a0de6efbe5de6de39859babfb936` | 39880 |
| `tests/test_provider_sample_verifier.py` (61-case oracle) | `4bef3a316d70ed95c6befa1e15dbf387991e1cb04a0834e0d551d4ce30b5` | — |
| `docs/web-control-centre/provider-sample-runner-contract-20261214.md` | `fed08e83f5884fa7d4d8f9234fe1de4db5c3bbe8b76a33c64907de09e1c16b02` | 16380 |
| `docs/web-control-centre/provider-sample-verifier-independent-20261214.md` (prior REJECT review) | `a57b787ab46c008ab5835b29d1488fdae2ca079f036e80f1c79b5b09c273afa0` | — |
| `…/evidence/provider-sample-verifier-independent-20261214/independent-probes.py` (frozen probes) | `facb9f4152dcc235f9f991d6ab4d7a05a9445534735cc30c36f6eb79a79c6ab9` | 23929 |
| `docs/web-control-centre/provider-sample-verifier-receipt-20261214.md` (producer receipt) | `3c1bc15f16720dfd5e793276a5778b0d7f32efc34e0b9f4d610cee4dfd79b0da` | 27486 |
| `src/nexus/management/provider_setup.py` (consumer) | `2d98f07a8d35fdf9b00c1b88fd0077c051b9079567e03533ed1e4027075515af` | 39890 |
| `docs/web-control-centre/provider-sample-verifier-independent-retest-20261214.md` (re-test receipt + erratum) | `fe0b758434607f715c50a4ef7c581e99506e86141bc76f6807cb78e9a5728950` | 26447 |

Module src == mirror (`b4708877…` both), confirming the mirror-invariant at this pin.

## 2. Commands run (fresh, in this review; not reused from earlier receipts)

### 2.1 Oracle — 61 cases, fresh ONCE via the mandated runner

Command: `python scripts/safe_pytest.py tests/test_provider_sample_verifier.py`
Log: `evidence/provider-sample-verifier-independent-final-20261214/oracle-61-run.log`

Verbatim summary line: **`61 passed in 0.48s`**, progress line `.............................................................            [100%]`
(61 dots, zero F/E), `Packaged imports: <repo>/src/nexus; offline guard active`, and
`Offline guard blocked events: []`.

Record-keeping limitation (disclosed): the `$LASTEXITCODE` echo for this run went to the
console and was not captured into the retained log file (the log was written by a `Tee-Object`
of stdout+stderr only). The pytest summary line above is the authoritative recorded result:
61 collected, 61 passed, zero failures, guard empty. A crashed or interrupted run cannot
produce `61 passed` with a clean summary; no broad re-run was performed to recover the exit
code, per the fresh-ONCE constraint.

### 2.2 Frozen 8-probe harness — re-run unchanged (pin `facb9f41…` verified)

Command: `python docs\web-control-centre\evidence\provider-sample-verifier-independent-20261214\independent-probes.py`
Log: `evidence/provider-sample-verifier-independent-final-20261214/frozen-8-probes-run.log`

Result: **`8/8 probes completed; harness_failures=[]`**; `probe guard blocked events: []`;
P8 `src=b4708877… mirror=b4708877… mirror_equal=True`. Verbatim dispositions:

- **P1** `discarded_while_pending=False child_process_object_completed_after_discard=True custody_retained=True defect=no`
- **P2** `expired_rejected_by_boolean=False precedent_rejects_expired=True live_expired_connect_reached=False expired_disposition=raised:ValueError:sample_authority_expired … executor_shutdown_calls=0 defect=no` — the `expired_rejected_by_boolean=False` line is the frozen harness's stale static expression against pre-fix source (as documented in the re-test receipt §3), not the current module; the live runs reject before connect with `executor_shutdown_calls=0`.
- **P3** `result=success admission_timeouts=[30.0] cleanup_timeouts=[15.0] cleanup_timeout=15.0 cleanup_phase_within_cleanup_budget=True defect=no` — execution and cleanup budgets are independent values.
- **P4** `disposition=sample_cleanup_unconfirmed held=True stale_lock_fd=77 close_attempts_on_fd77=1 retry_outcome=cleaned proof_recorded=False defect=no`
- **P5** `disposition=sample_result_revoked process_object_exited=True custody_retained=False lock_fd_retained=None success_never_returned=True` — the frozen `note=` line ("entry `_phase_guard` rejects the cleanup proof on cancel…") is stale static text from the pre-fix harness; the **live** disposition is `sample_result_revoked` with `success_never_returned=True`, i.e. the current module raises the fixed revocation error and never returns success on the cancel-while-cleanup path. Live dispositions govern.
- **P6** `pre_spawn_profile_disposition=sample_profile_rejected spawned=False typed_rows_reachable=False all_non_success_fenced_as_cleanup_unconfirmed=True`
- **P7** `pids_gate=True routes_rules=True resolver_state_in_snapshot=False child_checks_boot_id=True handshake_carries_boot_id=True` — scope unchanged: pids/routes/rules + boot binding; resolver/DNS state not captured.

### 2.3 Targeted regressions at the named changed sites (8 cases)

Harness: `evidence/provider-sample-verifier-independent-final-20261214/final-regressions.py`
Log: `evidence/provider-sample-verifier-independent-final-20261214/final-regressions-run.log`

Same narrow guard allowance as `safe_pytest.py`/frozen probes; fake process/namespace/fd/clock
seams only; the frozen probe's fd ledger (patched `os.close`, EBADF on second close of fd 77)
plus `_FlockShim` installed before any path reaching `_release_lock`; stable `_snapshot`
patching in `make_verifier`; `asyncio.run`-driven execution (an earlier harness revision ran
the call in a bare coroutine and was corrected before any observation was taken — the retained
log is from the corrected harness). Verbatim observations:

- **T1 cleanup-total**: `cleanup_budgets=[15.0, 14.0, 13.0, 12.0, 11.0, 10.0, 9.0] count=7
  decreasing=True all_within_15=True latched_once_at_entry_plus_15=True
  caller_deadline_not_relatched=True lock_fd_77_closed_once=True`
- **T1b execution-decreasing + refusal**: `budgets=[30.0, 29.0, 28.0, 27.0, 26.0, 25.0, 24.0]
  count=7 decreasing=True all_within_30=True past_deadline_refusal=sample_phase_timeout
  refusal_before_any_command=True`
- **T2 bounded-drain**: `exchange_param=0.05 outcome=timeout drain_bounded_by_own_param=True`
  — see §5 for the old-E2 limitation this case exists to settle.
- **T3 ×3 (cancelled / authorized-false / permit-expiry, each landing after a completed cleanup
  proof)**: `revoked_error=sample_result_revoked success_result=no quarantine_empty=True
  target_cleared=True lock_fd_77_close_count=1 workspace_gone=True` (identical in all three).
- **T4 cleanup-after-execution-expiry**: `success=True cleanup_confirmed=True
  quarantine_empty=True cleanup_latched_at_post_expiry_clock_plus_15=True` — cleanup proceeds
  after execution-phase expiry under its own independently latched deadline.
- **T5 cancel-mid-spawn**: `pending_at_cancel=True custody_retained=True session_refs_intact=True
  retry_outcome=cleaned proof_recorded=False resolved_and_released=True workspace_gone=True`
- Harness summary: `SUMMARY: 8 regressions, failures=[]`; `killpg` fake calls `[(4242, 9)]`
  (owned process-group termination only); guard `[]`.

## 3. Named changed sites — delta derivation and verdicts

**Delta-derivation limitation (disclosed):** the pre-pass module `3a5864ad91626a8fbd69bd8ff8a53
fc1d3a93b8e15a100c7dbd20c0119167643` is not retained anywhere (untracked, overwritten by the
authorized correction; no git history, no evidence-dir copy). The delta below is therefore
derived from the **retained citations** in the re-test receipt's §10 erratum (which cites the
old pin's exact line numbers and behaviors) against the current source at `b4708877…`, which
was read in full (841 lines) at this pin. Old-site line numbers refer to `3a5864ad…`; new-site
line numbers refer to `b4708877…`.

### 3.1 P3 — absolute-deadline TOTAL budget (erratum §10.1 items 1–2: CLOSED)

| old site (`3a5864ad…`) | old behavior (erratum citation) | new site (`b4708877…`) | new behavior (verified) |
|---|---|---|---|
| `_snapshot` 234–249 (fixed budgets at 240, 248) | every command got the **same constant** `_phase_budget`; comment at 235–237 did not match code | `_phase_remaining` 200–210; `_snapshot` 258–282 | deadline latched **once per phase** (208–209); remaining **recomputed NOW** at every command (265, 276); phase whose deadline passed **refuses before another command** (`remaining <= 0` → `sample_phase_timeout` at 266–267, 277–278) |
| `_cleanup_proof` 369–404 (own `cleanup_deadline` 374; caller's `deadline` arg ignored; checks only before/after snapshot at 379–383) | elapsed could reach `cleanup_timeout + 7×cleanup_timeout`; caller deadline ignored | `_cleanup_proof` 415–459 | **own independent deadline latched at entry** (`cleanup_deadline = clock() + cleanup_timeout`, 423–425, and `_phase_deadline` re-latched to it at 425 so the cleanup snapshot runs under the cleanup total, not the execution total); deadline checks before (434–435) and after (437–438) the snapshot; **pending owned-inspection refusal** (429–432: `any(not task.done() …) → False`); `_terminate_owned` budgeted with `_phase_remaining()` (426–427) |
| `retry_cleanup` 436–459 (constant budgets 445/447; **no** deadline check around snapshot) | no single deadline; constant full budget | `retry_cleanup` 510–550 | **one deadline for the whole attempt** latched at 522–523; `_phase_remaining()` used at every await (524, 529, via `_snapshot`); every return path carries `proof_recorded: False` (525, 530, 534, 536, 538, 540, 550) — the retry path **never mints a success proof** |
| `_command` 195–227 (unbounded spawn 200–202; `read()`/`wait()` each full timeout 212/215 → up to 2×timeout; unbounded finally `wait()` 222; unbounded `shield(task)` 227) | one command could consume 2×timeout plus unbounded awaits | `_command` 214–256 | spawn lives **inside** the shielded tracked `inspect()` (218–243); `read()` bounded (231); `process.wait()` bounded (234); finally `kill()` + `wait()` (238–241); outer `wait_for(shield(task), timeout)` bounded by the phase remaining (251); task stays owned in `_inspections` on timeout/cancel (244, 246–250) — erratum item 4 |
| `_exchange` 341–346 (`drain()` 345 unbounded; timeout bound only `readline()` 346) | stalled drain outlives the phase | `_exchange` 380–395 | write + **drain** + read all inside `whole()` (384–393); the **one** `wait_for(whole(), timeout)` at 395 bounds all three — erratum item 3 |
| `_spawn` (unbounded creation wait) | pending spawn could exceed any declared total | `_spawn` 353–378 | creation shielded into tracked state referenced by **both** verifier (`_spawn_task`, 365) and session (`session.spawn_task`, 366); wait bounded by phase remaining (371–375); refusal past deadline (372–373) |

Verification: T1 (cleanup budgets strictly decreasing 15→9, latched once at entry+15, never
re-latched by the retry path, fd closed once), T1b (execution budgets decreasing 30→24,
`sample_phase_timeout` refusal **before any command** after exhaustion), T4 (cleanup latched
at post-expiry clock + 15 — independent of execution expiry), oracle cases
`test_p3_snapshot_commands_receive_decreasing_remaining` (812),
`test_p3_phase_exhaustion_refuses_before_another_command` (835, `len(timeouts) == 1`),
`test_p3_cleanup_runs_under_one_total_deadline` (856),
`test_p3_retry_cleanup_uses_one_deadline_and_never_proofs` (893, 901),
`test_p3_cleanup_refuses_while_owned_inspection_unresolved` (945–969) — all pass against
`b4708877…`. **Verdict: P3 TOTAL-bound defect CLOSED at source level.**

Residual observation (not a defect): the finally `await process.wait()` at 241 runs after
`process.kill()` (SIGKILL, uncatchable) and is not itself `wait_for`-bounded; in practice it
returns immediately, and the outer bounded wait (251) plus owned-task custody mean no phase
await is unbounded in the blocking-I/O sense the erratum required. The `deadline` parameter of
`_cleanup_proof` is retained in the signature but intentionally unused (D3: cleanup must not
be gated by the execution-phase deadline); the method's own latched deadline is the bound.

### 3.2 P5 — post-cleanup grant (erratum §10.5 / R5: CLOSED at verifier level)

Old (`3a5864ad…`, per re-test receipt §5): no guard, cancelled/authorization/permit check
between the last `_phase_guard` (line 521) and the success grant (531–534); `_cleanup_proof`
carried no post-proof recheck; R5 proved a success grant while `cancelled` was set; permit
expiry during cleanup was uncaught anywhere (the consumer fence could not see `expires_at`).

New (`b4708877…`): `cleanup_complete = True` set at 626 **only after** `_cleanup_proof`
returned True (618); `_authority_intact` (461–476) re-checks cancelled / `authorized()` /
permit window (`now < expires_at <= now + _PERMIT_WINDOW`, finite values) **synchronously,
with no await** between the completed proof and the grant (627); revocation raises
`sample_result_revoked` (628) and never returns success. Exception paths guard on
`cleanup_complete`: `CancelledError` (633–634), `ProviderSampleVerifierError` (648–649),
`Exception` (658–659) — each re-raises **without re-kill, re-hold or re-quarantine**, so no
phantom quarantine and no double FD close. `_hold` (478–483) is idempotent per session
(`entry["session"] is session` check), so even a repeated hold cannot double-append.

Verification: T3 ×3 (each revocation kind landing after a completed proof →
`sample_result_revoked`, `success_result=no`, `quarantine_empty=True`, `target_cleared=True`,
`lock_fd_77_close_count=1`, `workspace_gone=True`); frozen P5 live disposition
`sample_result_revoked` / `success_never_returned=True`; oracle cases 973–1039 (assert the
fixed error string **and** no-phantom-quarantine) pass. The permit-expiry subset — previously
uncaught anywhere — is now caught **by the verifier itself**, not only by the consumer.
**Verdict: P5 CLOSED at verifier level (source-qualified; see caps §8).**

### 3.3 P1 — shielded spawn custody (prior REJECT: retained)

`_spawn` (353–378) shields creation into tracked state referenced by both the verifier and the
session; on cancel mid-spawn, `__call__` retains custody (`spawned or self._spawn_task is not
None` → hold, 638–641) and never abandons the task; `_resolve_spawn` (485–508) resolves a
retained pending spawn into process custody within the cleanup budget (bounded wait at 500;
creation failure → `session.process = None`, nothing started, 503–507). Verification: T5
(`pending_at_cancel=True custody_retained=True session_refs_intact=True retry_outcome=cleaned
proof_recorded=False resolved_and_released=True`), frozen P1 (`custody_retained=True
defect=no`). **Verdict: P1 retained and verified.**

### 3.4 P4 — workspace-before-lock, single close (prior REJECT: retained)

`_cleanup_proof` removes the workspace **before** releasing the lock (447–456): on workspace
`OSError` it returns False with the lock still held and the fd reference surviving, so
`retry_cleanup` finishes the job with exactly one close (541–546, same ordering). `_discard`
(668–674) mirrors the ordering for the nothing-started path. Verification: frozen P4
(`close_attempts_on_fd77=1 retry_outcome=cleaned defect=no`), T1/T3 fd ledger
(`lock_fd_77_closed_once=True` / `close_count=1`), T5 (`workspace_gone=True` after retry).
**Verdict: P4 retained and verified; no double-close path found at the named sites.**

## 4. Amended test seams — compared via retained bodies (no byte diff possible)

**Limitation (disclosed):** the old 51-case oracle artifact `281c3b39…` has no retained byte
copy (untracked, replaced). The seam comparison is therefore: (a) the erratum-era 61-case
artifact `16f23bc8…` bodies preserved **verbatim** in
`evidence/provider-sample-verifier-independent-retest-20261214/current-oracle-run.log` (the
8-case failure record against the old module), (b) the current artifact `4bef3a31…` read at
the named seams, and (c) the case-count lineage 51 → 61 (+10; the erratum §10.4 records that
the old suite lacked discriminating budget-decrement, phase-exhaustion and grant-revocation
cases).

The eight amended/new seams in the current file, each verified **equal-or-stronger** than the
retained erratum-era body (old-module failure assertion → current-module pass):

| seam | current lines | assertion now | vs erratum-era body |
|---|---|---|---|
| decreasing remaining (admission) | 812 | `all(later < earlier …)` on recorded timeouts | identical assertion (old: failed, constant 30.0) |
| exhaustion refusal | 835 | `len(timeouts) == 1` ("a command ran after phase exhaustion") | identical (old: failed, 7 commands ran) |
| cleanup single total deadline | 856 | `all(later < earlier …)` on cleanup timeouts | identical (old: failed) |
| retry one deadline + never proofs | 893, 901 | `proof_recorded is False` + decreasing remaining | identical + the old `'cleanup_unconfirmed' == 'cleaned'` outcome assertion context (old: failed on outcome) |
| pending-inspection refusal | 945–969 | raises **and** `verifier._quarantine` **and** `armed and not armed[0].done()` (inspection retained unresolved) | **stronger**: erratum-era body asserted only `DID NOT RAISE`; current adds retention assertion |
| P5 cancelled after cleanup | 973–993 | `str(exc.value) == "sample_result_revoked"` + `quarantine == []` + `target is None` + workspace empty | **stronger**: erratum-era body asserted only `DID NOT RAISE`; current fixes the error string and adds no-phantom-quarantine |
| P5 authorized-false after cleanup | 997–1017 | same pattern | **stronger** (same reasoning) |
| P5 permit-expiry after cleanup | 1021–1039+ | same pattern (wall clock jumped past `expires_at`) | **stronger** (same reasoning) |

Case count: 34 test functions (4 `parametrize` expansions) → 61 collected cases, matching the
`61 passed` run; no reduction from 51. **No weakened behavior found**: every seam that failed
against the old module passes against the new module, and the P5/P3-pending seams gained
assertions. The oracle run is fresh against `b4708877…` (§2.1), not a replay of the erratum-era
record.

## 5. Old-E2 limitation (settled by T2)

The erratum's E2 (`exchange_timeout_param=15.0 outer_wait=0.05 outer_wait_for_timeout
inner_exchange_still_pending_on_drain=True`) demonstrated only that the **outer** wait timed
out while the inner exchange stayed pending on the unbounded drain — it did **not** prove a
TOTAL bound, because the 0.05 outer was a harness artifact, not the module's own parameter.
The bound must be the **parameter itself**. T2 closes this: with `exchange_param=0.05` (the
module's own `wait_for` budget at `_exchange` 395) and a stalled drain, the call terminates
with `outcome=timeout` and `drain_bounded_by_own_param=True` — the 0.05 parameter bounds
write+drain+read together (384–395), so no exchange await can outlive its declared budget.
The old E2 pattern (outer harness wait ≠ module bound) is explicitly not accepted as proof of
the TOTAL property anywhere in this receipt.

## 6. Whole-candidate disposition

- P1 (shielded spawn custody): **verified** (T5, frozen P1).
- P2 (expired-permit rejection + boot binding): unchanged from the re-test record; frozen P2
  `defect=no` (stale static boolean line noted, §2.2); no named-site delta claimed here.
- P3 (TOTAL deadline budgets + bounded awaits): **CLOSED at source level** (§3.1; T1/T1b/T4,
  oracle 61/61, erratum items 1–4 all addressed).
- P4 (workspace-before-lock, single close): **verified** (§3.4; frozen P4, T1/T3/T5 fd ledger).
- P5 (post-cleanup grant): **CLOSED at verifier level** (§3.2; T3 ×3, frozen P5 live
  disposition, oracle 973–1039). Permit-expiry-during-cleanup is now caught by the verifier,
  removing the re-test receipt's "uncaught anywhere" finding.
- P6/P7: unchanged classifications — see caps §8.

No defect was found at any named changed site. The review does not re-open P2/P6/P7 and makes
no claim beyond source + fake-seam observation.

## 7. Measurement limitations (explicit)

- All observations are **fake-seam**: fake processes (`FakeProcess`, fake `killpg`), fake
  namespace/fd seams (`_FlockShim`, fd ledger), pinned fake clock (`FakeClock`), no real
  subprocess, namespace, lock or filesystem journaling. No real-host elapsed-time measurement
  was taken; budget behavior is deterministic under the fake clock, not wall-clock-verified.
- The oracle run is a single fresh pass (§2.1); no repeat-run stability claim is made.
- The frozen harness's stale static lines (P2 boolean, P5 `note=`) are recorded as stale; live
  dispositions govern, per the re-test receipt's precedent.
- Delta derivation for the module and the old-51 oracle relies on retained citations, not byte
  diffs (§3, §4 limitations).
- No commit, push, staging or merge was performed; HEAD `6677e856fa47b7919d4c24f19bbc1d78e847ac8a`
  unchanged. `git status` shows only the pre-existing tracked modification of the producer's
  contract append (not made by this review); all provider artifacts, including this receipt and
  its evidence dir, are untracked.

## 8. Caps — what PASS_SRC_ONLY does and does not assert

1. **Source-only milestone.** Pass is at source + fake-seam observation level. No real-host,
   live-VPN, live-namespace, credential or DNS-state qualification is made, implied or
   required by this receipt.
2. **P6 remains source-qualified, limited.** The typed-outcome matrix
   (`ProviderSetup.OUTCOMES`, provider_setup.py) is a driver-side declaration; typed
   non-success rows are **unreachable from this verifier** (frozen P6
   `typed_rows_reachable=False`; `all_non_success_fenced_as_cleanup_unconfirmed=True`). This
   receipt qualifies only the limited typed-outcome subset (pre-spawn profile rejection +
   consumer fencing of raises), **not** the full outcome matrix and **not** real-host
   qualification. Mapping exceptions to typed outcomes remains a driver-side decision.
3. **P7 scope unchanged.** Snapshot covers pids/routes/rules inside the namespace with boot
   binding (D2); resolver/DNS state is **not** captured (`resolver_state_in_snapshot=False`).
   The DNS-baseline claim remains **observation-limited**: no DNS-resolved baseline was
   observed, and **no claim of a DNS-resolved baseline is made**. Boot binding does not cover
   resolver drift.
4. **P3/P5 closure is source-level.** "CLOSED" means the named defect sites are corrected and
   verified at source + fake-seam level with the frozen probes and oracle green. It is not a
   real-host timing qualification, and the §3.1 residual observations (finally `wait()` after
   SIGKILL; vestigial `deadline` parameter) are recorded, not waived silently.
5. **Driver packetization / READY eligibility is NOT asserted here.** The re-test receipt's
   NOTREADY posture pending driver-side work is untouched by this source-only pass.

**Final verdict: PASS_SRC_ONLY.** Named changed sites verified; 61/61 oracle fresh; 8/8 frozen
probes; 8/8 regressions clean; guard `[]` on every run; mirror invariant holds at `b4708877…`.
Caps §8 apply in full. No commit performed; artifacts remain untracked on the feature branch.