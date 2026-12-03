# Round 08 — shared ownership and controller lifecycle

Receipt: NEXUS-DEV-20261203-08. Owner: `feature/web-control-centre-v01`.
Recovered head: `62d0d6ab8dfdf6752d80a4a77ff4869dd55d435c`.
Scope: engine/controller development with synthetic processes and requests only.
No management lifecycle endpoint or button is enabled by this increment.

## Recovery, authority and target

Read AGENTS, handoff, goal and current publication receipts. Fetch matched the
feature head; preserved the uncommitted executor/queue/controller/listener work.
Authenticated private blob recovery again matched the pinned orchestration
attachment byte-for-byte and SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
No private source was copied into Nexus. Native authority remains partial under
`method-authority-recovery.md`; bounded engineering review/counterexamples are
explicit substitutes, not certified native execution or convergence.

Selected this dependency before exposing runtime controls: one service stop
must not destroy another service's shared endpoint, and stop must settle queued,
blocked and in-flight requests. NO_CHANGE retains unowned service dispatch and
unqualified teardown. A second engine/control plane was rejected. Reuse the
existing executor, queues and controllers; preserve absent-service legacy
routing and ownerless call signatures.

Frozen replay of the preserved candidate before integration: **67 passed**,
zero guard events. `evidence/round08/preserved-baseline.log` records the source
base, exact overlay hashes, three-file population and command. Earlier chat
results were not adopted as replay evidence.

## Integrated contracts

- Executor-issued opaque `OwnerToken` is explicit authority, never a field read
  from request metadata. Owner records distinguish service ID and configuration
  generation; claims and active request pins are separate.
- `ConnectionController(service_id=..., config_revision=...)` registers a scoped
  generation. `warm_endpoint()` and request dispatch use its same token.
  Existing controllers without a service ID keep ownerless executor calls.
- Service shutdown closes queue admission, settles/drains workers, then closes
  its owner. Cancellation/timeout/failed teardown cannot drop the controller's
  cleanup token prematurely. Restart completes old cleanup before registering a
  fresh token. Old capabilities remain fenced.
- Scoped recovery releases only this owner's endpoint claim. Other claims/pins
  retain the physical tunnel. Status reports retained versus released and does
  not promise physical reconnect when shared use prevents one. A sole owner can
  release and reconnect on next use; no fictitious single-endpoint redundancy.
- Runtime shares one explicit connection controller across direct and
  redistributed ingress targeting the same service. Cached generations are
  checked against executor, revision and exact membership. Standalone embedders
  sharing an executor must also share the service-controller cache; conflicting
  open generations fail closed rather than silently rebinding.
- Explicit runtime warmup uses that canonical controller/capability, not a legacy
  claim. Legacy regional warmup remains ownerless. Runtime stop deduplicates
  shared controllers and refuses to release the executor after listener failure.
- Queue epochs prevent blocked producers entering a reopened generation.
  Pending stop/generation fences prevent restart overtaking stop. Owned teardown
  survives repeated caller cancellation; cleanup failure takes precedence.
- Runtime start/stop are serialized. Failed/cancelled startup rolls back partial
  listeners and ownership even before `_started` is true. Failed rollback retains
  references and blocks another start until explicit stop retry succeeds.
  `_started` is set only after metrics startup succeeds.

## Review, counterexamples and corrections

Separate agents reviewed executor ownership and queue/controller lifecycle.
Parent integrated controller/runtime ownership and authored integration tests.
Independent review is distinguished from parent execution throughout.

Executor review reproduced **two failing counterexamples**: global shutdown
waited for entire caller lifetimes after admitted work ended; failed termination
discarded the owner's only cleanup responsibility. Added operation-idle waiting
and pending-release responsibility separate from retaining claims. Counterexample
coverage expanded to five cases; component replay: **32 passed**, zero guard
events. Cleanup cancellation and shared retention remain covered.

Queue review replayed the original **40 tests**, then found missing stop/restart
generation fencing and cancellation gaps. Added ten cases and repaired teardown.
Its first integration replay was **49 passed, 1 failed** because parent's new
owner lock delayed admission closure during held startup. Moved ownership cleanup
into inherited BaseController's owned `_shutdown_impl`, preserving immediate
closure and bounded settlement. Public shutdown/restart retain shared fences.

Runtime review found startup cancellation could leak listeners/claims while
`stop()` returned early. Added rollback and retry coverage. Follow-up found
premature `_started` assignment could mask failed metrics startup/rollback.
Moved readiness assignment and added an explicit incomplete-cleanup fence.
Reviewer confirmed final flag ordering by inspection, not independent full replay.

Parent scoped replays progressed from **138 passed** to **143 passed**, zero
guard events, as integration coverage expanded. An initial frozen full replay
retained **674 passed, 2 failed, 5 skipped, 4 deselected**. One failure is the
known Windows interface-binding expectation; the other was a defective new test
oracle requiring two simultaneously executing requests despite the existing
single-worker controller. Corrected the oracle to test concurrent ingress
admission, shared authority and completion without changing worker defaults.
`integrated-regression.log` and `integrated-population.json` retain that source.
The corrected controller/queue replay passed **69 tests**, zero guard events.

## Frozen execution and source custody

Final frozen-source and installed-wheel results are recorded in
`evidence/round08/final-regression.log`, `final-population.json`,
`installed-lifecycle.log` and `package.json`. The population manifest records
source Git blobs, selected node IDs, Python and dependency versions. The exact
wheel source is frozen before receipts/evidence additions, with no CI overlay.

Replay:

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m pip wheel --no-deps --wheel-dir <private-stage>/artifacts <frozen-source>
python -m pip install --no-deps --target <private-installed> <candidate-wheel>
```

For the installed replay, load the unchanged `scripts/safe_pytest.py` using
`importlib.util.spec_from_file_location`, keep `ROOT` at the frozen source/test
directory, set its `SRC` to the isolated installed package directory, set
`sys.argv` to the nine explicit test files listed in `package.json`, then invoke
`main()`. Every installed `nexus/` file was compared to wheel bytes first.
The same audit guard and package-origin assertion apply; this is not a network
sandbox or proof of live VPN behavior.

That candidate completed **676 passed, 1 retained Windows failure, 5 skipped,
4 deselected**, zero guard events, with **682** selected test IDs. The installed
wheel passed the nine-file lifecycle population: **147 passed**, zero guard
events. These results preceded the additional final-unpin repair below and are
retained under their original artifact names, not promoted to later source.

### Final-unpin cleanup counterexamples

Parent review found a further cleanup-responsibility gap: releasing a claim
while its request was pinned could return retained; after the final unpin,
failed termination had no remaining claim/pin for later close to discover.
The executor agent reproduced **four failing cases** (request completion and
cancelled connect, sequential/concurrent close), zero guard events.

`_finish_operation()` now records pending cleanup before unpinning/signalling
idle. Cleanup errors preserve that responsibility without retaining a physical
claim. The endpoint lock serializes concurrent close. Executor component replay:
**36 passed** including all nine added counterexamples, zero guard events.

Also isolated `NEXUS_DNS_STATE` in the offline launcher so default synthetic
executor construction cannot read the operator's shared temporary DNS cache.
This is test isolation, not an engine default or live state change.

The publication-source replay, exact population and installed package are kept
separately as `publication-regression.log`, `publication-population.json`,
`publication-installed.log` and `publication-package.json` in `evidence/round08/`.
Installed replay records the observed import root; the launcher's older generic
display label alone is not the import-origin proof. Executable source blobs
must match that publication manifest before commit.

Publication replay completed: **680 passed, 1 retained Windows interface-binding
failure, 5 skipped, 4 reviewed capability deselections**, zero guard events;
exact selected population **686**. Installed-wheel replay: **151 passed**, zero
guard events, observed import root `installed/nexus/__init__.py`, installed bytes
matching the wheel. The executable source tree is
`8b77375e2e1623669f6cf726a674b4de813568c2`. No new engine failure is hidden by
the baseline platform hold, and overlapping populations are not summed.
The queue reviewer independently inspected the final-unpin repair and controller
ordering, finding no remaining material flaw in that scope. This final review
was static, not another independent execution of the parent replay.

G06/G08/G09 are scoped to declared synthetic lifecycle execution, not live
availability. G00 native authority, complete G13/G14/G15/G17, Linux/interface
qualification and normal installation/recovery remain HOLD. G16 awaits exact
source/receipt GitHub readback and a README-only main index update.

## Preserved limits and frontier

Selected-service CONNECT remains fail-closed. Legacy CONNECT transport/writer
cleanup and live tunnel teardown are not qualified by queue completion.
Ownerless legacy-only disconnect keeps its previous destructive semantics;
explicit owner claims/pins are protected in mixed mode. Global runtime shutdown
intentionally affects all owners and is not a per-service stop operation.

No UI/runtime-control API, account setup, live verification, real provisioning,
release or runtime merge into main is claimed. Unrelated CI/probe files and
superseded local evidence remain preserved; Docker is unavailable and repository
Actions remain disabled. No existing Podman machine or live VPN was changed.

Next: use this bounded lifecycle contract to develop one canonical managed
service start/stop path with explicit desired/applied/observed state and
qualification guards. Account/credential setup, physical reconnect impact,
deployment/backup/migration/update/rollback and complete accessibility remain
protected required work. Do not promote fake process success to live readiness.
