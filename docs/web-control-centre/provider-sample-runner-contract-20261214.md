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
