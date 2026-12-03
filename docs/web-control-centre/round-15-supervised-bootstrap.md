# Round 15 — supervised helper bootstrap and crash custody

Receipt NEXUS-DEV-20261203-15. Parent:
`47d8c6eba3866625e16e4edda74197b877b2094b`. Feature branch only.

## Recovery, authority and choice

Recovered AGENTS, handoff, goal, deployment requirements, component frontier and
round 14 publication/source receipts. Authenticated remote feature head matched
the parent above, preserving all work beyond the historical handoff checkpoint.
Unrelated CI/probe/evidence files and tracked logs remain untouched and excluded.

Exact pinned private orchestration v0.3 source was authenticated and matched
SHA-256 `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Separate native recovery index matched
`e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
No private source was published. Native/latest-owner limits remain as in
[method recovery](method-authority-recovery.md); G00 and complete G17 remain HOLD.
Actual substitute: bounded architectural review, offline functional replay and
an independent counterexample reviewer, not native method certification.

Fresh four-file baseline: **101 passed, 1 retained platform skip**, zero guard
events. Exact checkpoint, command and packaged imports: `evidence/round15/baseline.log`.

Human request: implement supervisor/bootstrap integration, explicit permission
preflight and restart/cleanup recovery, preserving management-only defaults.
NO_CHANGE has no helper lifetime or durable crash-custody boundary. Automatically
starting a root service, creating a namespace/socket or forgetting a crashed
helper's unknown resources exceeds current authority or weakens cleanup safety.
Selected the smaller trusted inherited-socket bootstrap and durable custody
adapter, reusing the broker, namespace driver and OS-released instance lock.

This is a scoped architecture choice, not a measured deployment/UX optimum.
No UI or installer composition changed. Normal installation remains a separate
protected requirement; this expert embedding API is not its substitute.

## Requirement and interface ledger

R15-01: `ProbeSupervisor` binds one nonstarted canonical broker/concrete driver.
Default management bootstrap, HTTP server and UI do not import/activate it.
Construction does not create storage, listeners, namespaces or root processes.

R15-02: Preparation requires Linux root, an independently issued fresh exact-
supervisor `SupervisorPermit` bound to namespace identity, management UID and
environment. Read-only preflight checks required NET_ADMIN/NET_RAW/SYS_ADMIN
effective bits, TUN device identity and root-controlled installed executable/
helper paths. None is an OS-isolation attestation. The broker's independent
scope permission and driver's separate NamespacePermit are still required.
Permission is rechecked around awaited startup and execution operations.

R15-03: Protected helper storage is root-private, unlinked and below root-owned
nonwritable ancestors. Reuse `instance_lock` for its lifetime. The auxiliary
custody journal is not another configuration/account database: versioned
namespace/environment/UID binding, network baseline, generation, ticket/target
and clean/dirty state only. Never credentials, private profile bytes, keys or
qualification proof. Missing metadata beside generation files is a hold,
not a fresh-install reset.

R15-04: Persist dirty custody atomically and durably BEFORE driver invocation.
Place all namespace worker scratch/log/auth/profile state beneath the known
root-private generation directory. After typed driver cleanup, verify namespace
identity before AND after its awaited empty-PID/network snapshot, both route
families/rules, and empty private workspace before durable clean acknowledgement.
Journal write failure cannot silently enable admission.

R15-05: Preparation, shutdown, cleanup and recovery have explicit lifecycle and
record-generation fences. No ready result after concurrent shutdown; no unleased
workspace binding after preparation cancellation. Pending operations/adoption
remain owned across caller cancellation. Shutdown stops accepts, closes owned
connections, waits without assuming cancellation terminated work, performs
ticketed cleanup and releases the lease only after verified clean state.
Timeout/unknown cleanup retains the lease and durable hold.

R15-06: Dirty restart never resumes observations, adopts tunnels or clears proof
requirements. Restore only the old cleanup identity. A separate fresh permit
with literal recovery=True plus observed empty namespace, exact baseline and
empty known workspace may durably recover the last cleanup receipt.
Unknown occupants, private files, namespace replacement, mismatched/missing/
corrupt metadata, current live session and overlapping/stale recovery stay held.
Never kill unknown processes, delete private directories or infer cleanup from
helper death. Recovery returns `proof_recorded=False`.

R15-07: Adopt only a separately provisioned already-listening Unix stream socket
at the pinned protected root-owned path, after preflight. No bind, sudo,
systemctl, namespace provisioning or arbitrary privileged command is exposed.
Actual serving still uses the existing kernel-peer checked fixed-vocabulary
broker handler. Bound connection admission and cancelled/late socket adoption.
Socket creation/activation by a real supervisor requires separate qualification.

## Functional development and negative evidence

New packaged modules: `probe_supervisor.py` and `probe_custody.py`, with root
mirrors. Existing broker receives optional trusted custody/authorization hooks,
namespace driver an optional trusted private scratch parent, and socket code
shares protected-path validation. Defaults are unchanged.

An actual independent reviewer reproduced **5 failed, 1 passed**, zero guard
events; parent replay is retained in `review-before.log`:

1. Concurrent recovery could overwrite a newer operation with clean custody
   and manufacture its cleanup receipt.
2. Namespace replacement during awaited cleanup inspection still wrote clean.
3. Shutdown during preparation could be followed by a ready result.
4. Cancelled preparation left a driver scratch binding after releasing its lease.
5. Clean-journal persistence failure left authorization enabled (dirty admission
   still blocked a new begin).

Corrections: optimistic record-reference transition fences across awaits;
recovery must still own the restart hold; post-await kernel/workspace checks;
explicit preparing/stopping state; unstarted binding removal; journal failures
fault admission. The original six review tests pass **unchanged**. No new native
or platform acceptance follows from those synthetic counterexamples.

Exact original source hashes and unchanged review hash: `review-before-source.json`.
`source-before.reverse.patch` reconstructs the original candidate in disposable
storage, with byte equality verified in `source-before-reconstruction.json`.
Use command-local LF settings and `git apply --unidiff-zero`, never revert the
active branch to failed code.

Parent's first supervisor-only harness stalled because its fake socket name
used POSIX slashes but host Path was Windows. Only the owned test interpreters
were terminated; normalized the fake path and bounded its Event wait. No completed
population or guard summary was inferred (`parent-harness-interruption.json`).
Corrected parent/review scope: **36 passed**, zero guard events
(`reviewed-scoped.log`). Expanded supervisor/journal/broker/socket/namespace
scope: **209 passed**, zero guard events (`integrated-scoped.log`).

The integrated test runs inherited-socket adoption, actual supervisor handler,
RPC framing/peer checks, durable journal, canonical broker/accounts and
qualification acquisition through in-memory duplex streams with fake kernel
identity and namespace child I/O. It verifies two exact endpoints and durable
cleanup before proof publication. This is not actual Linux root/non-root IPC.

## Final frozen validation

Executable frozen tree: `eeb3e3e022ffb8ae42efd3fef8c3e7c82a1022d1`.
Wheel SHA-256:
`545e3b8c4b810f26e42f993582d1e00328afb0a819b6222b51cd12a2cc3cab6d`.

| Population | Actual result | Evidence under `evidence/round15/` |
| --- | --- | --- |
| Fresh four-file baseline | 101 passed, 1 retained platform skip; zero guard events | `baseline.log` |
| Independent original counterexamples | 5 failed, 1 passed; zero guard events | `review-before.log` |
| Original review plus parent supervisor cases | 36 passed; zero guard events | `reviewed-scoped.log` |
| Expanded six-file integration | 209 passed; zero guard events | `integrated-scoped.log` |
| Full frozen guarded regression | **1511 passed, 1 retained Windows interface-binding failure, 5 skipped, 4 existing capability deselections**; zero guard events | `final-regression.log`, `final-population.json` |
| Installed twenty-four-file population | **835 passed**, zero guard events; both new modules imported beneath isolated installation | `final-installed.log`, `final-package.json` |

Full selected denominator: **1517**. There are **53 new offline cases** across
the three new files, not 53 real Linux startup/recovery tests. The known Windows
failure remains visible and unchanged; no whole-suite-green claim. Final
source/installed populations ran once for the exact executable tree. Overlapping
development/full/installed counts must not be summed or awarded duplicate credit.

All **171** executable manifest inputs match raw Git/frozen bytes. All **79**
packaged files also match wheel, isolated installation and historical root mirror
bytes exactly under command-local LF archive settings. Exact node IDs/counts,
source blob/SHA-256 and Python/dependency versions are in the manifests.
All **9** UI/default-bootstrap/HTTP-server files are unchanged; browser renders
were not repeated and no new visual/UX acceptance is claimed.
Raw negative pytest output retains padded `E` lines; source whitespace checks
exclude only evidence `.log` files rather than altering observed failure output.

Objective verification: the previous broker now has an executable explicit
supervisor bootstrap, permission/prerequisite checks, inherited-socket adoption,
durable crash-custody transitions and bounded drain/recovery. Synthetic startup
through canonical acquisition verifies the integrated contracts and exact
endpoint scope; real private-file and instance-lock tests exercise local bytes.
Root/capability/kernel/Unix activation behavior is mocked. Actual Linux
privilege separation, crash/power-loss persistence, isolation, supported
installation and complete operational interface are **NOT_RUN/HOLD**.

## Recovery ceiling and ranked frontier

Current-process cleanup uses its retained driver/session. Restart recovery is a
separate explicit privileged operation and cannot bypass current live custody.
Only the last persisted cleanup ticket survives helper restart; older unknown
tickets remain unknown, not implicitly successful. No proofs survive restart
or are created by preparation/recovery/shutdown.

Private leftovers deliberately block recovery; authorized external cleanup and
independent evidence are needed. This code does not perform cgroup termination,
remove orphan secret files, create service accounts, install/enable systemd
units, allocate capabilities or provision namespaces/sockets. It assumes a
trusted root-controlled installation and supervisor-owned inherited socket.
Network namespaces and root permissions do not constitute a filesystem/security
sandbox or defense against hostile root.

The namespace baseline is exact and assumes a static dedicated environment;
dynamic address lifetimes/routes can conservatively retain holds. Root-private
metadata and POSIX directory fsync are not qualified by a Windows mock replay.
Normal-user supported installation/repair/rollback and operational management
bootstrap remain open, as do verified availability/history, full accessibility
and actual browser zoom. No human acceptance or complete interface is inferred.

Next required: separately authorized isolated Linux positive/negative replay of
capabilities, ownership, inherited socket activation, crash/kill/power-loss
durability, namespace/workspace restoration and approved live evidence. Qualify
least-privilege service packaging and the install-to-browser-to-service journey
only after those prerequisites. No live VPN/network probe, deployment, release,
infrastructure startup, repository-setting change or runtime merge is authorized.

## Reproduction and role/gate scope

Use fresh disposable synthetic storage and the existing supported interpreter:

```text
python -P scripts/safe_pytest.py tests/test_probe_supervisor.py tests/test_probe_custody.py tests/test_probe_supervisor_review.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
git -c core.autocrlf=false -c core.eol=lf archive --format=zip <frozen-tree>
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <raw-Git-frozen-source>
python -m pip install --no-deps --target <isolated-install-outside-checkout> <wheel>
```

Installed replay loads the unchanged frozen guard with ROOT at frozen tests,
SRC at isolated installation, and the explicit files in `final-package.json`.
Verify observed module paths and exact package/Git/wheel hashes. Guards are
defensive allowlists, not OS sandboxes. No actual supervisor/namespace/socket
activation or VPN account is needed for offline replay. Do not treat
`SupervisorPermit` examples/fixtures as approval to operate this host.

Future trusted integration uses `prepare()` for guarded helper-state preflight,
`serve()` only with a supervisor-provisioned inherited Unix listener, ticketed
broker cleanup and `shutdown()` for bounded drain. `recover()` is a separate
root-authorized restart operation, not an RPC field or a proof producer.
Default management CLI remains the original management-only entry point.

Parent coordinator/product/architect/developer roles were sequential. A real
independent reviewer produced the owned six-case file and re-ran its unchanged
assertions after correction. No independent UX/human/platform review is invented.
G01–G05 have scoped requirement/architecture traceability above; G06/G08/G09
depend on the exact test populations below, not whole-suite green. G10 retains
failures and reconstructable source, G11 separates crash custody from admission,
and G12 reuses existing engine/broker/guard/lock/custody tooling. G07/G14 have no
new visual claim. G13/G15, native G00 and complete G17 remain HOLD. G16 awaits
source publication, exact GitHub readback and README-only default-branch index.
