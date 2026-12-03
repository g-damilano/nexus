# Round 14 — least-authority probe integration boundary

Receipt NEXUS-DEV-20261203-14. Parent:
`84780f6b778dba3e081ef71961f145ece151a262`. Feature branch only.

## Recovery, authority and objective

Recovered AGENTS, handoff, goal, deployment requirements, round 13 source and
publication receipts. Authenticated remote feature head equals the parent above;
preserve all intervening work beyond the historical handoff resolver checkpoint.
Unrelated CI/probe/evidence files and tracked logs remain excluded and untouched.

Pinned private orchestration v0.3 was authenticated and matched SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
The separate native recovery index matched
`e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
No private source was published. Source locators and native/latest-owner limits
remain as in [method recovery](method-authority-recovery.md). Native G00 and
complete G17 remain HOLD; actual substitute is bounded architecture review,
functional offline tests and independent counterexample review, not native
method certification or fabricated convergence.

Fresh five-file baseline: **198 passed**, zero guard events. Exact checkpoint,
command and packaged import root: `evidence/round14/baseline.log`.

Human directive: develop the least-privilege probe integration boundary without
live operations or changing management-only defaults. Prior concrete driver
requires a privileged isolated Linux runner; running the whole web application
as root to call it is not an acceptable integration shortcut.

NO_CHANGE leaves management and root-only probe code in one embedding.
Generic command runners, sudo, Docker/host control sockets and request-supplied
namespace/path/credential authority create excessive privilege. Selected a
fixed-vocabulary, authenticated Unix probe boundary with a separately configured
helper. This is a design comparison, not measured platform/UX superiority.

## Contracts and protected constraints

R14-01: Unprivileged management uses `BrokerProbe` with the existing
`QualificationAcquirer` and process-local proof registry. The helper does not
mint qualification proofs, bind a second runtime or create another account/state
schema. It reads the canonical `AccountStore`/configuration/library supplied by
trusted embedding and uses the round 13 driver.

R14-02: Production transport requires Linux, a non-root management UID, an
absolute nonlinked socket below root-owned nonwritable ancestors, a root-owned
restricted socket and a kernel root peer identity before sending a frame.
The privileged handler requires root and kernel SO_PEERCRED equal to the one
configured non-root management UID. JSON cannot supply or override peer identity.
Socket mode may grant group connection access; exact UID policy still applies.

R14-03: Only versioned `open`, ordered `check` and `cleanup` requests are accepted.
Requests identify the exact saved service/endpoint/profile/account/environment
scope and a random ticket. No command, namespace, filesystem path, credentials,
isolation flag, authorization claim, runtime activation or account-write
operation exists. The helper resolves credentials itself, with explicit endpoint
membership and no prefix/wildcard fallback.
There is no general privileged host/container control socket in the web app;
this candidate channel has only the three scoped probe operations.

R14-04: Helper admission independently reconstructs current canonical desired
intent, configuration bytes, explicit live mode, managed account revision,
profile safety/fingerprint and configured environment. Its independent trusted
permission callback must return literal True. The concrete namespace driver's
separate target/kernel-bound permit remains required. Guard again around every
await so permission/input changes cannot publish a positive observation.

R14-05: Typed live, route-bound, literal-success observations must match the
helper's exact target/check and finite time. The client maps only authenticated
fixed-shape replies to local typed observations; the existing acquirer still
checks time, scope, freshness, exact membership and runtime-idle state before
proof publication. Neither HTTP nor static inventory can manufacture proof.

R14-06: Record recovery identity before opening resources. A cancelled connection
does not cancel the helper-owned operation or attest cleanup. Client-side
pending sends/responses block cleanup certification. A busy helper rejects
competing operations rather than queueing arbitrary new work. Failed/unknown
opens retain ownership until explicit typed verified cleanup; pre-admission
failures that never invoked a driver can settle without resource operations.

R14-07: Cleanup remains permitted after execution authorization revocation,
but only for that caller's ticket. Unknown tickets/helper restart are not
cleanup success. Completed tickets are idempotent cleanup receipts, never
fresh-open permissions. Receipts are bounded (default 256, maximum 1024); at
capacity deny new opens, do not silently evict recovery evidence. No automatic
idle-session cleanup or persistence/restart adoption is claimed.

R14-08: Frames, body vocabulary, time and memory are bounded independently of the
supervisor's reader limit. Duplicate keys and nonfinite JSON constants are
rejected. No remote/private exception text, credential or source path is returned.
No real socket, listener, root escalation, supervisor, installer or namespace is
started by construction/import. Bootstrap and HTTP routes remain unchanged.

## Implementation and test progression

New packaged modules: `management/probe_broker.py` (policy/session/client adapter)
and `management/probe_socket.py` (Linux peer/socket verification, framing and
supervisor-consumed connection handler), with equal historical root mirrors.
Parent tests reuse the existing canonical configuration/account/acquisition
fixture. No new VPN engine or infrastructure abstraction was introduced.

Initial parent test harness produced **69 passed, 7 failed** because fake Unix
writers assumed AF_UNIX existed on this Windows guard host. Added synthetic
socket constants inside executing tests only; no production platform check was
weakened. Corrected initial two-file replay: **76 passed**, zero guard events
(`parent-scoped.log`). A further in-memory duplex test runs the actual client
transport, framing, peer checks, handler, broker and canonical acquisition with
fake kernel identity/driver I/O and no real socket.

Independent review reproduced an implementation failure: permission revoked
during driver open produced a denied reply but left its retained session able
to return observations after permission was restored. Parent replay retained
**1 failed, 9 passed**, zero guard events (`review-before.log`).
Correction: separate cleanup custody from admitted observation authority.
The helper marks observation admission only after successful open and its
post-await guard; a failed open/check cannot regain it by restoring permission.
Cleanup remains allowed. The original failing assertion now passes unchanged.

Review also measured **65 outstanding mocked transport tasks** surviving caller
cancellation; bounded receipt memory did not bound request admission. Correction:
both client adapter and transport permit only one in-flight request. Review
then rejected 64 competing calls, retained exactly one owned pending task and
verified settlement/recovery. Corrected independent population: **11 passed**,
zero guard events. Parent's earlier seven-file replay passed **277** before the
last Unicode-identity case; final populations below supersede that scope.

Both original packaged files reconstruct exactly using
`source-before.reverse.patch` and `source-before-reconstruction.json`.
The original ten-case independent test file is separately reconstructable using
`review-before.reverse.patch` and metadata. Before/source/test hashes and the
actual failed output are retained, not substituted with a passing narrative.
Apply reverse diffs only in disposable copies with command-local LF settings
and `--unidiff-zero`. Do not revert the active feature branch to failed code.
Parent also applied the review reverse patch with Git in disposable storage;
the reconstructed original test SHA-256 matched exactly.

Invalid returned session handles remain ambiguous opens and require a typed,
verified driver abort; they cannot imply cleanup. Printable Unicode location
and endpoint identities survive the wire unchanged. Bodies are limited to
16 KiB and service membership lists to 128 IDs per request; oversized requests
are rejected, never truncated or widened. Larger-scale inventory support needs
separate qualification and an explicit bounded protocol revision if required.

## Final frozen validation

Executable frozen tree: `6257ac04fc2062d78cee6a298bcc2bfa9f63abc9`.
Wheel SHA-256:
`ae51389e3b959e8ad19ff9fc40e247110b223267c0c1f0186fde4e5427d08f33`.

| Population | Actual result | Evidence under `evidence/round14/` |
| --- | --- | --- |
| Fresh five-file baseline | 198 passed; zero guard events | `baseline.log` |
| First corrected parent boundary tests | 76 passed; zero guard events | `parent-scoped.log` |
| Intermediate seven-file integration | 277 passed; zero guard events | `parent-integration.log` |
| Independent original negative control | 1 failed, 9 passed; zero guard events | `review-before.log` |
| Full frozen guarded regression | **1458 passed, 1 retained Windows interface-binding failure, 5 skipped, 4 existing capability deselections**; zero guard events | `final-regression.log`, `final-population.json` |
| Installed twenty-one-file population | **782 passed**, zero guard events; both new modules observed beneath isolated installation | `final-installed.log`, `final-package.json` |

Selected full denominator: **1464**. **91 new offline cases** span the three
new files; none is claimed as actual root/non-root Unix or Linux execution.
The known Windows binding failure remains visible, not weakened or silently
skipped. Final source and installed replay each ran once for the exact executable
tree. Development/installed/full populations overlap; do not sum them or claim
duplicate convergence credit.

All **166** executable inputs match raw Git and frozen bytes. All **77** packaged
files also match wheel, installation and historical root mirror bytes exactly,
using command-local LF archive settings. The manifest pins node IDs/counts,
source blobs/SHA-256 and Python/dependency versions. All seven UI assets,
bootstrap and HTTP server blobs (**9 files**) are unchanged from the parent.
No browser replay was repeated and no new visual/UX acceptance is claimed.
Raw negative pytest output retains its padded `E` lines; source whitespace checks
exclude only evidence `.log` files instead of rewriting the observed failure.

Objective check: canonical acquisition now has a concrete unprivileged client /
privileged probe-helper integration seam with independent authorization and no
general command/credential/path capability. In-memory duplex testing traverses
actual framing, peer checks, handler, helper policy and canonical proof custody.
The reproduced denied-open authority error and pending-call bound are corrected.
This is scoped functional development, not an operational bootstrap or verified
Linux security/deployment claim.

G01–G05 have bounded requirement/architecture traceability above; scoped G06/G08
and G09 have the stated replay evidence, not a whole-suite-green claim. G10
preserves actual negative output and reconstructable source/test versions.
G11 records that resource custody and observation admission are distinct;
G12 reuses canonical capabilities rather than a generic privileged RPC layer.
G07/G14 have no new visual claim; G13/G15 and native G00/full G17 remain HOLD.
G16 awaits publication, exact remote readback and README-only index.

## Remaining qualification boundary

This is executable broker/transport code tested offline, NOT proof of actual
Linux privilege separation, socket activation, namespace safety or live probes.
Root-peer trust assumes a trusted installed helper and root-owned policy,
binaries and socket ancestors. Kernel credentials cannot defend against a
compromised root/helper. A cooperative UID lease is not a multi-tenant security
model; all processes with the configured management UID share its authority.

Trusted helper deployment must independently bind permission to approved scope,
environment and resource policy (including any shared/runtime lease). A client
claim is not that policy. The existing management acquirer still enforces idle
runtime and cross-service activation fencing; a fully qualified privileged
runtime/bootstrap authority is not delivered here.

Abandoned sessions deliberately remain held until explicit ticketed cleanup or
authorized operator recovery. Restart loses helper receipts and cannot attest
old cleanup. Least-privilege Linux service units, actual capability restrictions,
protected socket creation/activation, resource limits and coordinated recovery
must be qualified in a separately authorized isolated Linux environment.
Do not run the web app as root or attach the candidate automatically to remove
these holds. No live VPN, actual network probes, infrastructure startup,
deployment, release, repository-setting change or runtime merge is authorized.

## Reproduction and next gate

Use the supported local interpreter and the unchanged offline launcher:

```text
python -P scripts/safe_pytest.py tests/test_probe_broker.py tests/test_probe_socket.py tests/test_probe_broker_review.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
git -c core.autocrlf=false -c core.eol=lf archive --format=zip <frozen-tree>
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <raw-Git-frozen-source>
python -m pip install --no-deps --target <isolated-install-outside-checkout> <wheel>
```

For installed tests, load the frozen launcher with ROOT at frozen tests and SRC
at the isolated installed package. Use the exact files in `final-package.json`;
verify both new module paths point beneath the installation, not a root mirror.
No actual socket, privileged process, VPN credential or host configuration is
needed by these offline commands. Guards are defensive allowlists, not an OS
sandbox.

Trusted future embedding constructs the helper from its own fixed canonical
stores, namespace driver, environment, non-root management UID and independent
permission callback; a separate supervisor must protect/activate its socket.
Management constructs only `BrokerProbe(UnixProbeTransport(...))` for the
existing acquirer. No handler activation command or installer integration is
delivered or authorized here. Caller cancellation requires explicit cleanup
retry, never implicit reconnect-and-trust.

Coordinator/product/architecture/developer roles were performed sequentially by
the parent. An actual independent reviewer produced and replayed counterexamples
in its owned test file. No distinct designer/UX or human acceptance is invented.
Reuse of canonical stores, acquisition fixtures, worker driver, guard, wheel and
custody tools keeps this slice bounded; there is no generic RPC platform.

Next required: separately authorized isolated Linux replay of peer credentials,
socket permission/activation, privilege/capability restrictions, worker
isolation, cancellation/disconnect/restart recovery and approved live evidence.
Trusted operational bootstrap and normal installation/recovery follow only
after those gates. Verified availability/history, full accessibility/actual
browser zoom and complete native method authority remain independent holds.
