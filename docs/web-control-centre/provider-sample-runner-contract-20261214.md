# Provider-sample verifier source contract — 2026-12-14 (correction 1)

HEAD: 0ca1637c. Own new file only; no source/tests/status edits; independent local_transport worktree untouched.
Verdict: NOTREADY for the driver implementation packet. Pure outcome adapter may be built offline; the real driver is UNQUALIFIED. Three coordinator decisions are listed in section 7.

## 1. Scope cap

- Public service qualification authority is unchanged. QualificationAcquirer._validate (qualification.py 110–168) requires a real ServiceIntent, saved membership and inspectable idle runtime; a provider sample cannot satisfy it and MUST NOT fabricate a ServiceIntent or claim service-qualification scope.
- No parallel VPN engine, no provider catalogue, no durable UI enable, no scope change, no live driver, no credentials, no network in this slice.
- This contract defines boundaries only. No fake helper may be delivered as a working verifier.

## 2. Actual interfaces (verified reads at HEAD)

- SampleContext (provider_setup.py 31–41): provider_id, library_version, configuration_revision, attempt_id, username, password, profile (bytes), cancelled (Event), authorized (callable). It has NO deadline, NO environment revision, NO driver, NO timeout budget.
- ProviderSetup.verify (277–321): `result = await self.verifier(context)` with NO timeout on the manual path. Only _verify_acquisition (634) wraps with wait_for, and that path is synthetic-only. Any finite budget/clock must be owned by the verifier's own constructor — an interface that does not yet exist (decision D3).
- Result gate (296–301): acceptance requires type(result) is SampleResult, attempt_id HMAC match, outcome in OUTCOMES, and cleanup_confirmed is True. A verifier that cannot confirm cleanup must NOT return cleanup_confirmed=True; returning False or raising lands on _cleanup_hold + "cleanup_unconfirmed" — the conservative fence. Unknown is not failure and not credential rejection.
- Executor custody (connection_executor.py 2373–2448, 2657–2688): _spawn_openvpn uses tempfile.mkdtemp (0700 by mkdtemp) and auth.txt chmod 0600; _cleanup_connection deletes auth file and work-dir children only. That is filesystem cleanup; it confirms nothing about route/DNS/tun teardown.
- ProbeTarget/ProbeObservation/ProbeCleanup (qualification.py 38–61) are bound to ServiceIntent and cannot be reused for provider samples; the provider target is defined below.

## 3. Verifier boundary and injected driver

- Per-attempt input remains SampleContext exactly as defined. No new fields, no arbitrary caller callbacks, no URLs.
- The trusted driver is constructor-injected into the verifier at construction time, never supplied through SampleContext. Driver construction is per-attempt and bound to the target identity below.
- ProviderSampleTarget (proposed frozen dataclass, provider-specific, NOT tied to ServiceIntent): provider_id, library_version, configuration_revision, attempt_id, profile_sha256 (of context.profile), sample_endpoint_id, driver_environment_identity. Environment identity CANNOT come from context (absent); it must come from the trusted driver constructor or be UNKNOWN (decision D2). No arbitrary proof tokens or computed "proof hashes".
- Minimal driver/session interface (shape; not settled — see D1): async open(target, credentials) -> session; session.check(check_name) -> typed ProviderObservation(target, check, outcome); session.close() -> typed ProviderCleanupEvidence(target, resources[], confirmed). Every observation and cleanup record must bind target identity exactly (same instance/fields), mirroring the ProbeObservation/ProbeCleanup identity discipline.
- Check vocabulary and outcome mapping:
  - authentication: PASSED only with typed server-accepted evidence; FAILED (credentials_rejected) ONLY on a definitive typed server rejection. Timeouts, DNS failures, tunnel failures are inconclusive, never credential rejection.
  - tunnel/dns/traffic: each requires a typed observation bound to target; any inconclusive result maps to conservative unknown → cleanup_unconfirmed fence, not a named failure outcome.
  - success requires ALL checks passed on the isolated path AND exact cleanup evidence for every affected resource.

## 4. Phase/outcome/cleanup matrix

| Phase reached | Evidence available | cleanup_confirmed | Disposition |
|---|---|---|---|
| Profile rejected pre-spawn | none allocated | True (trivially) | unsupported_profile |
| Definitive auth rejection, process exited, FS cleaned | process-level only | True for process/FS; route/DNS/tun UNKNOWN | credentials_rejected ONLY if typed rejection evidence exists; otherwise cleanup_unconfirmed fence |
| Tunnel opened, checks inconclusive | process-level only | False | fence; unknown, not network_error claim without typed evidence |
| All checks passed, no cleanup evidence | process-level only | False | fence; cleanup_unconfirmed |
| All checks passed + typed route/DNS/tun teardown evidence | complete | True | success |
| Cancelled or authorization ended mid-attempt | request cleanup, retain custody | — | cleanup MUST still be requested and awaited; authorized()=False MUST NOT gate cleanup execution; custody retained until confirmed or task quarantined; never abandon |

Process exit + tempfile deletion NEVER means route/DNS/tun cleanup confirmed. Conservative unknown is the default whenever evidence is incomplete.

## 5. Secret custody

- Temporary credentials follow existing engine conventions: mkdtemp work dir (0700), auth.txt 0600, no symlinks, no scripts, no remote-config. Credentials reach the driver only via the auth file path.
- FS deletion confirms only file custody, never routing cleanup. Custody of the attempt (process, dir, any allocated interface) is retained until typed cleanup or quarantine, including after cancellation or authorization end.

## 6. Offline acceptance (truthful split)

Offline-testable with synthetic filesystem, fake process and fake OS-observer interfaces: verifier/outcome-adapter logic, target-binding identity checks, outcome mapping (incl. no false credential rejection), cancellation-retains-custody behavior, cleanup matrix dispositions, synthetic tempfile creation/deletion and permission-bit requests, TTL/budget behavior of the verifier's own clock. The source BUILDimplementation is testable offline WITHOUT being live-qualified.
Necessarily real-host-held: actual POSIX 0700/0600 enforcement, actual openvpn subprocess behavior, actual interface/route/DNS effects, driver resource cleanup, and platform isolation qualification. A pure outcome adapter is not the delivered verifier; the real driver completion path is separate and unqualified.

## 7. Coordinator decisions (blocking; do not launch code)

- D1 — Isolation mechanism: which mechanism carries the OpenVPN sample off existing service tunnels and host global routing (Linux netns; dedicated dev-node with pull-filter ignore redirect-gateway; container), and what qualifies it? Until settled, the first driver stays UNQUALIFIED; no test fixture may be promised as root-netns qualification.
- D2 — Environment identity source: from the verifier's trusted driver constructor, the driver itself, or a ProviderSetup extension? Context has no environment revision, and QualificationAcquirer requires one; supply source must be decided before target binding is final.
- D3 — Time budget ownership: manual verify() has no timeout. Does the verifier constructor own a finite budget/clock (its own deadline enforcement), or does ProviderSetup gain an explicit optional deadline? Do not invent existing behavior.

## 8. Write boundary (only once D1–D3 are settled)

Single module src/nexus/management/provider_sample_verifier.py + mirror nexus/management/provider_sample_verifier.py + tests/test_provider_sample_verifier.py. Pure outcome adapter may be implemented and offline-tested now within that module; no edits to qualification.py, connection_executor.py, provider_setup.py or service_control.py; no run commands, credentials, network or commits.

## 9. Coordinator decisions settled and implemented — 2026-12-14 (implementation slice)

Sections 7–8 above remain the historical record. The three blocking decisions were settled by the coordinator and are implemented in `src/nexus/management/provider_sample_verifier.py` (mirror `nexus/management/provider_sample_verifier.py`, byte-identical):

- D1 (settled): isolation is a DEDICATED, PRE-PROVISIONED Linux netns named `nexus-probe-[a-z0-9-]{1,32}`. The verifier never adds or deletes a namespace and never mutates host routes. Exclusivity is an `flock(LOCK_EX|LOCK_NB)` on the netns inode itself, re-verified against the observed (st_dev, st_ino) after acquisition. Admission requires an empty-PID namespace (`ip netns pids`), and a baseline/post snapshot equality gate over link, address, IPv4/IPv6 route tables (all) and IPv4/IPv6 rules. No test fixture is promised as root-netns qualification; installed Linux execution remains unqualified until an explicitly authorized isolated-platform replay.
- D2 (settled): environment identity comes from OBSERVED host state, bound through a trusted constructor-injected permit provider (`permit_provider(context-target) -> SamplePermit`). The target digest binds provider_id, library_version, configuration_revision, attempt_id, profile_sha256, the observed netns inode identity and the observed `/proc/sys/kernel/random/boot_id`. The permit must be object-identical to the target it was handed, authorized, and fresh (`now < expires_at <= now + 300`). The private child entrypoint verifies its own netns identity and that its parent is OUTSIDE it before any executor construction; no ServiceIntent is fabricated and no proof tokens are invented.
- D3 (settled): the verifier constructor owns BOTH a finite execution budget and a finite cleanup budget (each `0 < value <= 120`, finite, monotonic-deadline enforced per phase; REQUIRED — construction fails without them). ProviderSetup.verify's missing timeout is not invented: deadlines live entirely in the verifier. Incomplete cleanup never mints success: the session (child process custody, lock fd, workspace) is retained in quarantine, cleanup is attempted even after cancellation or authorization expiry, and `retry_cleanup()` reconciles custody but returns `proof_recorded=False` always.

Implementation mapping to section 3: the "trusted driver" is the private child entrypoint inside the same module (`python -I -m nexus.management.provider_sample_verifier` under `ip netns exec`), constructed per-attempt with a fresh ConnectionExecutor + CredentialsStore and an explicit private `state_path`; credentials travel only through the stdin protocol payload, never argv, logs or errors. The check vocabulary and outcome matrix of sections 3–4 are preserved: success requires all four checks passed on the isolated path AND full cleanup proof (owned process-group termination, namespace identity + boot_id unchanged, baseline snapshot equality, workspace removed); anything else lands on the `_cleanup_hold`/"cleanup_unconfirmed" conservative fence via `ProviderSampleVerifierError`.

Offline verification for this slice: `python scripts/safe_pytest.py tests/test_provider_sample_verifier.py` — see receipt `provider-sample-verifier-receipt-20261214.md` and `evidence/provider-sample-verifier-v1/` for exact RED/GREEN logs, hashes and the truthful real-host-held list (POSIX permission enforcement, real openvpn subprocess behavior, actual route/DNS/tun effects, netns flock behavior on Linux, platform isolation qualification).

## 10. Independent-review correction pass — 2026-12-14 (producer correction; verdict unchanged)

An independent review (`provider-sample-verifier-independent-20261214.md`, frozen probes `evidence/provider-sample-verifier-independent-20261214/independent-probes.py`, sha256 `facb9f4152dcc235f9f991d6ab4d7a05a9445534735cc30c36f6eb79a79c6ab9`, unchanged by this pass) returned REJECT with defects P1–P4 against the module pinned `d183154b…`. One consolidated correction pass was applied to `src/nexus/management/provider_sample_verifier.py` (mirror re-synced byte-identical) and the oracle grew 42 → 51 cases (9 correction cases; the P4 case uses the same synthetic fd-77 lock seam as the frozen probe — a legitimate fixture correction, not an oracle weakening):

- P1 (late-spawn custody): `_spawn(session, work_dir)` stores the creation task on BOTH `verifier._spawn_task` and `session.spawn_task`; every exception handler retains custody (quarantine, workspace, `_target`) while the creation task exists instead of discarding; `retry_cleanup()` resolves a still-pending spawn via `_resolve_spawn()` (bounded wait on the shielded task), obtains the late child and kills it; `_command` inspections now follow the `namespace_probe._inspections` tracked-task precedent so a cancel mid-spawn cannot orphan an `ip` process.
- P2 (child authority guard): module-level `_child_guard(request, isolated, now, boot_id) -> bool` rejects `now >= expires_at`, expiry beyond `now + 300`, non-isolated children and any boot_id mismatch (a missing/malformed `boot_id` in the handshake is a mismatch). The parent passes its observed `boot_id` in the handshake payload; the child checks the guard at entry, before connect, and around every check, comparing against its own observed boot identity. The old child guard condition (`now + window < expiry` accepted) is gone.
- P3 (budgets): each execution exchange is bounded by the TOTAL remaining monotonic time (`deadline - clock()`), not a fresh per-call timeout. Cleanup has an independent TOTAL budget: `_cleanup_proof`/`retry_cleanup` set `_phase_budget = cleanup_timeout` and `_snapshot` consumes it with a zero-arg call. The cleanup proof no longer carries the execution-phase guard, so cleanup proceeds after execution expiry, cancellation or permit expiry; an incomplete proof never yields success (quarantine, `cleanup_unconfirmed` fence).
- P4 (lock/fd ordering): the workspace is removed BEFORE the lock is released; a workspace `OSError` holds the lock and keeps the fd reference so `retry_cleanup()` finishes the job with exactly one close; `lock_fd` is cleared after release so a stale fd is never double-closed. Retries are idempotent.
- Profile gate: the child path now applies the authoritative `public_profile()` gate from `nexus.providers.public_data` (fixed ValueError reasons; requires an inline valid `<ca>` block) before executor construction/connect. The parent-side `_PROFILE_DENY` first fence is unchanged (still accepts bare `client`, rejects `up`/`script-security`).
- P5 (observation-only, no defect field): with the entry guard removed from `_cleanup_proof` by the P3 correction, the probe's artificial cancelled-then-prove path now completes the proof and returns success (`success_never_returned=False`); the probe's `note=` line is frozen static text. Real cancellation still arrives as `CancelledError` (hold, no success) or via `_phase_guard` (hold, no success). The residual window — cancelled flag set between the final check guard and the cleanup proof — is recorded in the receipt as an honest residual gap.
- P6 (no invented wiring): `unsupported_profile` remains the only unsupported outcome in `provider_setup.OUTCOMES`; profile rejection keeps its exception behavior (the conservative fence maps it to `cleanup_unconfirmed`). The typed-matrix reachability gap is documented, not papered over.
- P7 (source observations): the handshake carries `boot_id` between `nonce` and `expires_at`; the child source checks `boot_id`; resolver state remains outside the snapshot equality gate (matches D1 wording).

Verification after the pass (logs in `evidence/provider-sample-verifier-v1/`): oracle `51 passed`, exit 0, `Offline guard blocked events: []` (`green-correction.log`); frozen probes 8/8 completed, harness_failures=[], guard empty, P1–P4 `defect=no` (`probes-correction-run.log`); mirror equality verified by probe P8.

Verdict unchanged: NOTREADY for the driver implementation packet; the real driver remains UNQUALIFIED pending an explicitly authorized isolated Linux replay. An independent re-review of this correction pass is still open (producer-run frozen probes are not an independent re-review). Section 7 D1–D3 historical record and the real-host-held list are unchanged.

## 11. P6 closure — typed rejection path and pre-allocation classification — 2026-12-14

The §10 P6 gap ("typed-matrix reachability gap documented, not papered over") is closed at source level in this slice, tests-first with a genuine RED against the unpatched source (`evidence/provider-sample-outcomes-receipt-20261214/`; receipt `provider-sample-outcomes-receipt-20261214.md`). HEAD at slice start and end: `87f0f977`; no commit made.

- Typed executor rejection: `connection_executor.py` gains `OpenVPNAuthenticationRejected(RuntimeError)` and a bounded COMPLETE-`AUTH_FAILED` token regex (`_AUTH_FAILED_TOKEN`). Only a complete token classifies at the definitive branch in `_consume_vpn_stream`; embedded fragments (`XAUTH_FAILEDY`, `MYAUTH_FAILED_TOKEN`) and the loose `AUTH … FAILED` branch keep the legacy generic `RuntimeError`. No caller edits.
- Child translation: `_run` catches only the typed exception around `executor.connect`, emits the exact `{"nonce", "state": "auth_rejected"}` frame and returns; the existing `finally` still shuts down the engine and removes the bundle. All other exceptions keep the generic `{"state": "rejected"}` path. No raw-text parsing in the parent.
- Parent negative: only the EXACT current-nonce `auth_rejected` frame is accepted; it runs the SAME independent cleanup proof plus the synchronous final authority/cancel/permit recheck (`_authority_intact`) before `SampleResult(attempt_id, "credentials_rejected", True)`. Failed cleanup retains custody (no negative result); completed cleanup never re-quarantines or double-closes; absolute deadlines unchanged. Stale-nonce / wrong-state / extra-field frames stay `sample_worker_rejected` → conservative fence.
- Pre-allocation classification: `public_profile(context.profile)` is evaluated BEFORE namespace observation, lock, workspace and spawn; inadmissible profiles return `SampleResult(attempt_id, "unsupported_profile", True)` with zero allocations. Malformed contexts and authorization denials keep their existing rejection behavior — never relabeled as unsupported. `provider_setup.py` is unchanged (`OUTCOMES` already lists both outcomes).
- Fixture correction (disclosed, not a weakening): the baseline `b"client\n"` profile was never a valid SUCCESS fixture because the child's authoritative `public_profile` gate requires an inline parseable `<ca>` block (`inline_ca_required`); it is replaced by a generated throwaway self-signed ECDSA-256 CA PEM plus only admissible directives. All 61 baseline verifier assertions and 33 baseline executor assertions still pass unchanged.
- Results: baseline 94 passed / 2 deselected; RED 13 failed (exactly the new typed/outcome cases) / 99 passed; GREEN 144 passed (71 verifier + 41 executor + 32 provider_setup), native exit 0, offline guard blocked nothing. Mirrors byte-identical (`git hash-object` verified per pair).
- Caps unchanged: source-only/offline; still no default verifier/server wiring, no live driver qualification, real-host-held items and the P5 residual remain open; one combined independent review of this slice is open.

## 12. Correction pass — profile-admissibility boundary, P5 supersession, hash erratum — 2026-12-14

Append-only correction to §11 per coordinator disposition; §11's historical text is preserved unmodified.

- Boundary correction (supersedes §11 bullet 4's narrow "inadmissible profiles" reading): §11 line 100 classified only `public_profile` ValueError. The controlled requirement is that with a VALID context and authorization, EVERY profile-ADMISSIBILITY failure — empty bytes, oversize (>128 KiB), NUL, private-key marker, invalid UTF-8, denied directives (`_PROFILE_DENY` incl. script/up), and the authoritative `public_profile` gate — returns `SampleResult(attempt_id, "unsupported_profile", True)` BEFORE any namespace observation, lock, workspace or spawn. Context validation (`_check_context`) is now separate: structure, identity fields, credential format, profile TYPE (bytes), cancelled event/flag and authorization — all fixed exceptions, checked BEFORE profile classification, never relabeled. Auth denial and cancellation with an inadmissible profile stay auth/cancel denials. A prior retained quarantine still blocks all new requests upfront (unchanged). `unsupported_profile` means a REJECTED profile — never a verified credential or a valid profile. The child's `public_profile` safety gate is unchanged; the correction prevents an unnecessary GLOBAL ProviderSetup cleanup hold when nothing was allocated. No H12 changes; no new typed outcomes; `provider_setup.py` unchanged.
- Test boundary: the two §11-era legacy expectations that treated denied-directive and non-`public_profile`-admissible profiles as `sample_profile_rejected` exceptions legitimately change to typed `unsupported_profile` results under this controlled requirement; no-allocation assertions preserved and strengthened; malformed-context fixed-exception coverage added separately. Genuine RED against the un-refactored source captured (`red-correction.log`, 9 failed / 78 passed), then GREEN on the changed cohort (`green-correction.log`, 160 passed / 2 deselected, guard empty). The §11 "GREEN 144 passed" count is superseded by this actual 160-case binding; all typed AUTH_FAILED/generic/nonce/cleanup/revocation cases remain in the passed set.
- P5 supersession (stale §11 cap, historical record not rewritten): independent review **b470** closed P1–P5 via source final review; the new typed auth branches were verified under the SAME authority guard (child `_child_guard`, parent `_phase_guard`/`_authority_intact`, cleanup-proof discipline). This is NOT a claim of READY, of live qualification, or of all five network outcomes being exercised.
- Hash erratum F1: the §11-era receipt's red.log/green.log hashes were transcription-corrupted; authoritative machine-derived values are in the receipt's erratum section and final hash table (no re-run; captures on disk unchanged).

Caps after this pass: source-only/offline; still no default verifier/server wiring, no live driver qualification, real-host-held items remain; one combined independent delta retest before commit remains open. No commit, stage, status change, stash, live or network action in this pass.
