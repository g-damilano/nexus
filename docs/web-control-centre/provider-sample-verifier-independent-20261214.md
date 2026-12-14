# Provider Sample Verifier — Independent Review Receipt (2026-12-14)

## Verdict: REJECT (source-scoped)

The new `provider_sample_verifier` module fails independent review on four
confirmed production defects (custody and cleanup authority), plus three
contract-wiring gaps. This receipt closes the "independent review open"
obligation recorded in the producer's single-agent receipt
(`provider-sample-verifier-receipt-20261214.md`, line 58). It is **not** a
human acceptance, a method certification, or any qualification of real-host,
deployment, or live-VPN behavior.

## Review classification

- **Producer receipt (20261214):** single-agent self-review (producer's own
  run, marked as such).
- **This receipt:** independent-agent review — a separate evidence chain
  (fresh baseline replay, fresh probe harness, fresh hash pins), executed by
  an agent other than the producer of the reviewed code. Independent in the
  custody/evidence sense only; no multi-human acceptance is claimed or inferred.

## Scope and authority

- Reviewed: `src/nexus/management/provider_sample_verifier.py` (new, ~590
  lines), the `nexus/` mirror, `tests/test_provider_sample_verifier.py`
  (producer's 42-case oracle), and runner-contract §9 (D1–D3).
- Constraints honored: no source/test/producer-record edits; no commit; no
  real namespace, worker, OpenVPN, network, credentials, or live behavior.
  All probes run offline against fake/stub seams with the offline guard
  active (`blocked events: []` in both runs).
- HEAD verified `6677e856` (no intervening commits since the handoff
  checkpoint); the only tracked modified file is the contract document
  (producer's append-only §9, 12 insertions), untouched by this review.

## State pins (sha256, computed at review time)

| Artifact | Hash | Note |
|---|---|---|
| `src/nexus/management/provider_sample_verifier.py` | `d183154beb0bc78e1ae6b81af846f302a5fb999c948bf91a0c93bc00426b4532` | 27959 bytes |
| `nexus/management/provider_sample_verifier.py` (mirror) | identical to src | mirror equality verified (P8) |
| `tests/test_provider_sample_verifier.py` | `70cd11536ec1f9ac6f42ea58626ca0fb4ea1ae02e29f8273028c1d77c49e67dd` | producer's 42-case oracle, unmodified |
| contract §9 (`provider-sample-runner-contract-20261214.md`) | `5c7f46c0e83fe388bebaa88e7d0c5578d97a272956dbdb27b508b54000203b99` | 11605 bytes; matches producer pin; uncommitted append-only |

## Baseline replay

`python scripts\safe_pytest.py tests\test_provider_sample_verifier.py` →
**42 passed in 0.49s**, offline guard `blocked events: []`
(`baseline-42p-run.log`). The frozen 42-case oracle is preserved exactly;
the pre-existing unrelated failure in `tests/test_management_batch_composition.py`
(frozen static-asset hashes / `__pycache__`) was neither caused nor fixed by
this work and remains out of scope.

## Independent probes (8/8 completed, guard clean)

Harness: `evidence/provider-sample-verifier-independent-20261214/independent-probes.py`;
log: `independent-probes-run.log`. Fake executor injected via
`sys.modules`; `create_subprocess_exec`, `os.killpg`, clock, namespace/boot
identity, and lock seams all patched. No untested production behavior was
introduced; probes exercise the live module code paths.

| Probe | Observation | Verdict |
|---|---|---|
| P1 late-spawn custody | `discarded_while_pending=True child_process_object_completed_after_discard=True custody_retained=False defect=yes` | **DEFECT** |
| P2 child expired guard | `expired_rejected_by_boolean=False precedent_rejects_expired=True live_expired_connect_reached=True expired_disposition=raised:CONNECT_REACHED executor_shutdown_calls=2 defect=yes` | **DEFECT** |
| P3 cleanup budget | `cleanup_timeouts=[30.0] cleanup_timeout=15.0 execution_timeout=30.0 cleanup_phase_within_cleanup_budget=False defect=yes` | **DEFECT** |
| P4 stale-fd double-close | `held=True stale_lock_fd=77 close_attempts_on_fd77=2 retry_outcome=cleaned proof_recorded=False defect=yes` | **DEFECT** |
| P5 cleanup after cancel | `disposition=sample_cancelled custody_retained=True lock_fd_retained=77 success_never_returned=True` | fail-safe nuance (below) |
| P6 typed outcomes | `typed_rows_reachable=False all_non_success_fenced_as_cleanup_unconfirmed=True` | wiring gap |
| P7 snapshot scope / boot_id | `resolver_state_in_snapshot=False child_checks_boot_id=False handshake_carries_boot_id=False` | gap (D2 binding) |
| P8 hashes | src == mirror; tests pin matches | verified |

## Confirmed defects (REJECT basis)

1. **Late-spawn custody loss (P1; `_spawn` 301–314).** `spawned=True` is set
   only after `asyncio.shield(task)` resolves. Cancelling while the spawn is
   pending lands in `except CancelledError` with `spawned=False`, so
   `_discard` releases the lock and workspace while the child process object
   still completes — the child is orphaned with no custody. The precedent
   (`namespace_probe.py` 225–232) shields the spawn into tracked state and
   retains custody.
2. **Child guard accepts expired permits (P2; `_run.guard` 522–527).** The
   child guard checks type/finiteness, `_isolated`, and a *future* window
   bound (`_wall_clock() + _PERMIT_WINDOW < expiry`), but never
   `now < expiry`. An already-expired permit passes and reaches
   `executor.connect` (probe: `raised:CONNECT_REACHED`). The precedent worker
   guard (`namespace_worker.py` 218–222) requires `time.time() < expiry` and
   rejects. This breaks D2 permit-bound authority in the child.
3. **Cleanup phase exceeds its declared budget (P3; `_cleanup_proof`
   345–363).** The six `_snapshot` `_command` calls run under
   `execution_timeout` (30.0 s), not `cleanup_timeout` (15.0 s); the
   cleanup phase demonstrably exceeds its own declared budget
   (`cleanup_phase_within_cleanup_budget=False`).
4. **Stale lock-fd double-close (P4; 358 vs 389).** `_cleanup_proof`
   releases the lock (358) *before* `work.cleanup()` (360). An FS failure in
   `cleanup()` leaves a stale fd; `retry_cleanup` (389) closes it again —
   probe recorded two close attempts on fd 77, with EBADF swallowed by
   `_release_lock`'s `except OSError: pass` (185–188).

## Gaps and nuances (recorded, not separately reject-basis)

- **P5 (fail-safe nuance).** On cancellation, `_cleanup_proof`'s entry
  `_phase_guard` rejects the proof; only kill+hold runs and the snapshot
  equality proof is skipped. Contract D3 says cleanup is "attempted even
  after cancellation" — kill+hold is attempted, and success is never
  returned (fail-closed), but no cleanup *evidence* is produced on that
  path. Documented deviation, acceptable as fail-safe.
- **P6 (typed-outcome wiring).** Only `SampleResult(..., "success", True)`
  is reachable as a non-exception outcome; `provider_setup.verify` (294–318)
  maps every other exception to `cleanup_unconfirmed`. The typed
  `ProviderObservation`/`ProviderCleanupEvidence` rows of contract §3 are
  therefore unreachable in production wiring.
- **P7 (boot_id handshake; D2 binding).** `boot_id` is carried in
  `SamplePermit`/`SampleTarget` but is never sent to or checked by the child
  (`handshake_carries_boot_id=False child_checks_boot_id=False`). The child
  checks only the namespace inode via `_isolated`; a recycled netns inode
  after reboot would pass. Resolver state is absent from the snapshot, which
  matches D1 wording (DNS state is private per child via `state_path`).
- **Profile gating (source; 45–48).** `_PROFILE_DENY` is a manual
  first-token deny-list, not the strict `public_profile`/`ProfileInventory`
  gate used by the precedent worker (`namespace_worker.py` 229). The child
  verifies profile bytes by sha256 (532) but not inventory membership.
- **`_command` untracked spawn (source; 192–195).** Direct
  `await asyncio.create_subprocess_exec` with no task tracking; the precedent
  shields inspections into `_inspections` (`namespace_probe.py` 143–146,
  225–232). A cancel mid-`_command` orphanates the `ip` process.

## Unresolved / held items

- Real-host, deployment, live-VPN, and native-method authority items remain
  unqualified and separate from this source-scoped verdict.
- Remediation of the four defects is a new bounded slice requiring its own
  authority; this review makes no edits and no commit.

## Evidence

- `evidence/provider-sample-verifier-independent-20261214/independent-probes.py`
- `evidence/provider-sample-verifier-independent-20261214/independent-probes-run.log`
- `evidence/provider-sample-verifier-independent-20261214/baseline-42p-run.log`
