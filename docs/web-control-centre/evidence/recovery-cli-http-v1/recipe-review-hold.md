# Independent pre-run recipe review — DEP-REC-H v1

Verdict: **HOLD**

This is independent static recipe review, **not independent live replay**.
No Nexus import, test execution, native operation, server, HTTP, private artifact,
private state or private log inspection was performed. No owner files were
modified. The only review output is this fresh external public-safe packet.

## Frozen inputs

- Owner checkout: `G:/NexusQualification/integrate-ux-docker-v1`.
- Observed HEAD: `145778115ac5e207b8ec99d7f634066a5c2cb0b3`, matching the request.
- Both review targets were untracked at inspection.
- Recipe: `docs/web-control-centre/evidence/recovery-cli-http-v1/replay.py`.
- Recipe SHA-256 (actual file bytes):
  `8b8b297541bf498dd95a064f2163360acd81e389357fcf8943ebecb8f144c041`.
- Contract: `docs/web-control-centre/recovery-cli-http-v1.md`.
- Contract SHA-256 (actual file bytes):
  `8d5e39aaad995c6b96438d89cb2ccf9d3f198fdf337fcb204bdffbd11fc19fa6`.
- Public custody identifies repaired candidate
  `518760cbba42de9afb60b826919973ebc48231a1`, package95, wheel
  `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`.
  Installed/private equality was not independently inspected.

## Required bounded corrections before the live attempt

### H1 — promised changed revision-digest oracle is absent

Evidence: contract lines 33–35 promises changed revision digests. Recipe lines
388–410 checks service values, account membership and key-path-only JSON equality,
but never checks `configuration["revision"]`, `accounts["configuration_revision"]`
or `accounts["account_revision"]`. The source account snapshot at lines 327–331
also precedes the service write, so its configuration revision cannot serve as
the final source configuration baseline.

Consequence: the recipe can report PASS_SCOPED even if the destination API returns
stale/wrong revision identifiers while its persisted data and displayed members
are correct. This is an untested explicit frozen obligation, not a production
defect established by this review.

Small correction: derive final source configuration SHA-256 from
`before["configuration.json"]`, destination SHA-256 from its original unmodified
file bytes, and each account digest using the canonical sorted compact
credentials-section serialization. Assert destination API revisions equal their
expected destination digests and differ from the corresponding final source
digests. Preserve the ten destination wire requests; no extra HTTP is necessary.
See public `accounts.py` lines 114–124,139–147 for digest semantics.

### H2 — failure-path owned shutdown facts are lost or never observed

Evidence: recipe lines 415–434 assigns `fixed_stop_sent` only after nested cleanup.
If `drain()` or `wait_for(process.wait(), 20)` raises, that assignment is skipped.
`child_exit` is likewise absent on timeout. Child facts are read only on the
successful path at lines 435–437. The outer handler records only exception class
at lines 444–445; e.g. a shutdown timeout can replace the initiating HTTP/readiness
failure and leave no explicit child-liveness/shutdown-unknown record. Stdin is
never explicitly closed. The stop reader is installed only after readiness
(lines 237–247), so sending the fixed command before readiness does not establish
that a stalled startup can consume it.

Consequence: failed attempts do not reliably meet the contract's lines 39–42
requirement to record cleanup atoms/unknowns. A surviving owned process/listener
can remain unqualified without an explicit retained ownership/liveness outcome.
This does not imply a false success on the existing happy path.

Small correction: initialize shutdown/exit/liveness atoms before the try, record
the original journey failure separately from cleanup errors, update stop-write
and stop-drain atoms immediately, close the owned stdin transport in cleanup,
and persist observed returncode plus explicit UNKNOWN/live-at-last-observation
when bounded graceful waiting fails. Preserve available child public facts on
failure, or explicitly mark them unavailable. Keep only the fixed owned graceful
stop; no force-kill, broad signal, bind retry or second live attempt. Do not infer
termination from a timeout or from sending stop.

## Checks with no concrete pre-run defect found

- Child calls installed `bootstrap.main` with actual recreation/state/port
  arguments (line 253). Public bootstrap lines 249–267 performs real recreation,
  native lock/prepare/create and unmodified `web.run_app`. No startup monkeypatch
  is present. The observer forwards original text and observes the running loop.
- The fixture's request-read patch is parent-only in-process seeding, not a
  replacement for child startup or destination HTTP.
- Ten explicit destination requests are present. Client settings disable proxy
  inheritance, cookies, redirects and connection retry. Connection audit counts
  are not themselves HTTP-request counts; the explicit request sequence supplies
  the latter. Windows audit guards remain process-local, not an OS sandbox.
- The Windows Popen predicate is loaded from the pinned prior helper. The wrapper
  further restricts it to one parent spawn; exact list2cmdline and environment
  identity matching are consistent with that public helper.
- `/api/accounts` is a valid canonical *decryption-success* assertion: public
  server lines 469–470 calls AccountStore.snapshot; accounts lines 139–153
  decrypts nonempty managed entries before returning configured metadata.
  Consequently `canonical_account_decryption=True` is not based merely on
  ciphertext equality. It does not independently assert exact returned plaintext
  equals the synthetic strings; no credential plaintext should be published.
- Successful shutdown checks cover bootstrap exit0, fixed stop, control-thread
  exit, loop closure, listener closure and no pending tasks. H2 concerns the
  failure paths, not removal of these success gates.

## Scope, frontier and limits

Selected action: bounded static pre-run review; alternative live replay rejected
because it is outside this review's explicit authority. Existing preflight13/5
and prior source/installed populations were not rerun or independently certified.
No new product or live acceptance obligation is closed.

Repair recipe/oracles and failure capture only, then re-review the changed recipe
hash before the owner performs the separately authorized single fresh attempt.
No production change or broad redesign is requested. Preserve all existing
test populations, native/full G00/G17, ordinary installation, human acceptance,
live-service and publication holds. Private methodology recovery was intentionally
not attempted under this public-source-only remit; no native-method certification
is claimed. Actual active time/provider cost is unavailable; G12 remains UNKNOWN.
