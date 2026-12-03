# Round 13 — concrete Linux namespace probe candidate

Receipt NEXUS-DEV-20261203-13. Parent:
`2c7964ddb571f8c1352b948e2a9119fd00e6b147`. Feature branch only.

## Recovery and scope

Recovered AGENTS, handoff, goal, deployment specification, component index and
round 12 source/publication receipts. The historical handoff's resolver baseline
is superseded; round 12 work is preserved. Authenticated remote feature head
matched the parent above. Unrelated CI/probe/evidence files and tracked logs
remain untouched and excluded from this increment.

The exact private orchestration v0.3 source was recovered again from the pinned
Kairos commit/path and matched SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
The separate native recovery index was authenticated at its immutable checkpoint,
SHA-256 `e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Its native/latest-owner limitations remain as in
[method recovery](method-authority-recovery.md). No private source was published.
G00 native authority and complete G17 remain HOLD. Actual substitute: bounded
architecture/implementation review, offline discriminating tests and an
independent reviewer session, not certification of named native procedures.

Fresh baseline: **115 passed**, zero guard events. Exact three-file command and
Python import root are in `evidence/round13/baseline.log`.

Human request: implement the missing concrete isolated probe adapter, preserve
the product, prove offline integration, and make no live VPN operations. This
does not authorize creating a namespace, launching OpenVPN, provisioning a host,
contacting a test service, enabling a driver in bootstrap or declaring Linux
supported. All process/network/namespace operations in tests are replaced.

## Requirement and decision ledger

R13-01: Keep one configuration/account/proof/control authority. Use the existing
`QualificationAcquirer`, typed observations/cleanup and canonical
`ConnectionExecutor`; no alternate VPN engine or persistent credential database.

R13-02: The concrete driver is opt-in trusted Python only. Require Linux root
inside a separately authorized qualification environment, an already provisioned
dedicated `nexus-probe-*` namespace, a root-owned nonwritable regular namespace
handle, non-host kernel identity, exclusive cooperative lease and initially
empty namespace. A fresh exact-target `NamespacePermit` must literally authorize
that kernel identity for at most 300 seconds. No HTTP assertions, sudo, shell,
namespace creation/deletion or platform startup are added.

R13-03: Enter the namespace before any engine construction or connection.
The worker verifies its own kernel identity and that its parent is outside this
network namespace. Preserve exact endpoint/profile/dependency bytes in a private,
read-only copied bundle, revalidate it and pass that bundle to the canonical
executor. Later source changes cannot make OpenVPN consume new unapproved bytes.
Each check also reinspects original source and the orchestrator rechecks all
account/configuration/environment/authorization bindings.

R13-04: Authentication requires the canonical successful ready future, live
OpenVPN process and real non-loopback UP point-to-point IPv4 interface evidence.
Tunnel uses the same evidence. DNS uses a numeric explicitly approved resolver,
TCP DNS, exact transaction/question/direct-A owner/address, complete packet
bounds and interface binding. Traffic uses a separately pinned numeric IPv4
address, validated HTTPS hostname/path/port and the system validating TLS
context. Both require a kernel route to the exact tunnel device and successful
SO_BINDTODEVICE. No ambient DNS, proxy, redirects, public default endpoints or
unbound/default-route retries. Non-2xx HTTPS fails.

R13-05: Credentials cross only private stdin, not arguments/environment/logs.
The driver strips ambient environment; all worker log/auth/profile/DNS-cache
files are under the driver's private temporary directory. Worker protocol is
bounded, nonce/check/order bound and accepts literal booleans only.

R13-06: Retain late worker-spawn and read-only-inspection tasks across caller
cancellation. Cleanup is allowed after permission expiry, but cannot certify
success while operations remain pending, a namespace is replaced, occupants
remain or links/addresses/IPv4+IPv6 routes/policy rules differ from baseline.
After process termination and restoration, remove only owned temporary state
and release the lease. Never delete a namespace or kill unknown occupants.
The existing global activation fence remains authoritative; cleanup never
creates proof.

NO_CHANGE has no concrete driver. Reusing host diagnostics risks a default-route
fallback and does not isolate OpenVPN. Provisioning a new network would exceed
current authority and add a platform installer before its prerequisites are
qualified. Selected the narrower existing-namespace worker, reusing the engine.
This is an architectural comparison, not measured UX or platform superiority.

The worker permits pushed default routes **only inside its verified namespace**,
using the existing engine parameter. The main runtime's host-safe defaults and
legacy behavior do not change. Ordinary imported profiles still require the
round 12 safety policy. No UI/installer assets change in this increment.

## Independent counterexamples and corrective development

The independent reviewer produced four real failing offline cases. Parent
replayed **4 failed**, zero guard events
(`counterexamples-before.log`, candidate SHA-256 in `counterexample-source.json`):

1. Inspection/use race: a mutable profile could be replaced with script-bearing
   bytes before engine consumption. Correction: bounded hash-checked private
   profile/dependency bundle, revalidated under the same policy, executed from
   its own directory.
2. Cleanup omitted IPv6 routes. Correction: snapshot links, addresses, both route
   families/all tables and both policy-rule families.
3. Renewed shorter permission was checked but discarded. Correction: pass the
   renewed permit to the worker; recheck authority/namespace after each response.
4. DNS accepted a first matching answer despite a truncated remaining section.
   Correction: validate every declared section and exact final packet length
   before returning the accumulated positive match.

These are actual development failures, not inferred attacks on this machine.
The profile-race fixture needs real inventory/hash metadata after introducing
the snapshot contract; preserve its deterministic mutation and original intent,
not obsolete stub assumptions. The other three original assertions stay intact.

Earlier parent test-harness errors: the first fixture import omitted the `tests`
package, causing collection failure; then a synthetic process stub was reused
with a dead return code on endpoint two (**1 failed, 66 passed**). Fixed the
test harness to import the existing package and model a new process per spawn.
No production code was weakened to accommodate either failure.

Corrected parent integration replay: **198 passed**, zero guard events
(`reviewed-scoped.log`). Independent review's corrected seven-case population
passed, including pre-copy profile/dependency mutation and cancelled connect.
The original three non-profile assertions passed unchanged. Parent's earlier
183-case scoped replay is retained separately, not counted as extra acceptance.

Pre-fix source reconstruction: `candidate-before.reverse.patch` is a zero-context
reverse diff from the corrected candidate to both original packaged files. Both
reconstructed SHA-256 values matched the saved pre-fix source hashes. Patch
SHA-256:
`3fc462e986a5c20b99f4c7088fc98a0aae3cee927665ac3019784ef48d3de5a4`.
Apply only in a disposable source copy with command-local LF settings and
`git apply --unidiff-zero`; never revert the active branch to the failed code.

Worker-local bundle removal is not unconditional: if canonical shutdown itself
raises or is cancelled, the parent-owned temporary directory remains the recovery
boundary. Parent cleanup cannot certify success until namespace occupants and
network state are verified. This is a retained cleanup hold, not an assumption
that Python finally or a child exit proves all resources were released.

The original independent four-case test file is separately recoverable using
`review-before.reverse.patch` and pinned `review-source.json`. It was reconstructed
and reverse-restored byte-for-byte in disposable storage. This preserves the
original failure assertions as well as the corrected, stronger seven-case file.

## Final frozen and installed results

Executable frozen tree: `a82879f78c20c59b427286754f0c659364fc3f5f`.
Wheel SHA-256:
`ca3cd0cb17be98d11c8c88a4ba7a8b8462d4f4aa06962392c2508ac6e060587c`.

| Population | Actual result | Evidence under `evidence/round13/` |
| --- | --- | --- |
| Fresh three-file baseline | 115 passed; zero guard events | `baseline.log` |
| Corrected five-file integration | 198 passed; zero guard events | `reviewed-scoped.log` |
| Full frozen guarded regression | **1367 passed, 1 retained Windows interface-binding failure, 5 skipped, 4 existing capability deselections**; zero guard events | `final-regression.log`, `final-population.json` |
| Installed eighteen-file population | **691 passed**; zero guard events; both new modules imported beneath the isolated installation | `final-installed.log`, `final-package.json` |

Full selected denominator: **1373**. There are **83 new offline cases** across
the two new files, not 83 successful real Linux probes. The existing Windows
failure was neither repaired through a weakened binding policy nor silently
skipped. No whole-suite-green or live-service claim is made.

All **161** executable manifest inputs matched raw Git and frozen bytes. All
**75** packaged files matched raw Git, frozen source, wheel, installation and root
mirror bytes exactly. The manifest contains exact node IDs/counts, source blobs,
SHA-256 values, Python/dependency versions and the explicit installed population.
All **7** UI asset blobs are unchanged from round 12. Browser screenshots were
not repeated and prior browser results are not awarded new acceptance credit.
Each full source/installed regression ran once for the final executable tree;
overlapping baseline, scoped and full counts must not be summed.
Raw pytest negative output retains its `E`-line padding; these three whitespace
warnings are evidence formatting, not source defects. Source/diff checks exclude
only evidence `.log` files rather than rewriting observed failure output.

Objective verification: the prior abstract probe seam now has a concrete
namespace process transport and worker using the real canonical engine and
kernel/device-bound checks. Synthetic integration proves that the transport's
typed results can pass the existing acquisition/canonical configuration/account
boundaries, and that denied permission cannot mint proof. The four reproduced
implementation defects are corrected. Actual kernel, OpenVPN, isolation,
privilege separation, service and deployment acceptance remain **NOT_RUN/HOLD**.

G01–G05 have bounded requirement/architecture traceability above. Scoped G06/G08
and regression G09 are supported by the stated populations, not an all-green
suite. G10 retains failures and source reconstruction; G11 propagates mutable
profile and multi-family cleanup findings; G12 reuses the existing engine,
launcher, account fixture and installed replay. G07/G14 have no new visual
claim. G13/G15 and full G17 remain HOLD. G16 awaits publication and exact readback.

## Replay instructions

Use the supported local interpreter, fresh private directories and the unchanged
offline launcher. The tests contain only synthetic accounts/addresses and replace
all namespace/process/socket operations.

```text
python -P scripts/safe_pytest.py tests/test_namespace_probe.py tests/test_namespace_probe_review.py tests/test_qualification_acquisition.py tests/test_qualification_review.py tests/test_credential_qualification_integration.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
git -c core.autocrlf=false -c core.eol=lf archive --format=zip <frozen-tree>
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <raw-Git-frozen-source>
python -m pip install --no-deps --target <private-install-outside-checkout> <wheel>
```

For installed pytest, load the unchanged frozen `safe_pytest.py`, set its `SRC`
to the private installed package and retain ROOT at frozen tests. Use the exact
population in `final-package.json`; verify observed module paths are beneath the
installation, not a root mirror. Pin raw Git blobs and wheel bytes before replay.
Do not invoke `namespace_worker` directly, enable an adapter, or run a real Linux
probe as part of these offline reproduction commands.

Future trusted integration (not default/bootstrap code) can supply a
`LinuxNamespaceProbe` and exact-target `NamespacePermit` provider to the existing
`QualificationAcquirer`. Its outer operation budget must cover namespace launch
and canonical connection initialization (normally up to 45 seconds). The default
10-second acquisition budget is unchanged and may conservatively time out.
Proof freshness and permit expiry remain bounded independently; do not extend
either to turn stale work into a success. HTTP cannot supply permission.

## Qualification ceiling and next frontier

This adds executable concrete Linux code, not evidence that Linux isolation or
the driver works on an actual kernel. `scope="live"` identifies the production
adapter contract, not the scope of these fake test observations. Default
bootstrap remains management-only and does not import/enable this driver.

Prerequisites for a later authorized platform test: isolated Linux/root test
runner with installed Nexus/Python/OpenVPN/iproute2/TUN; separately provisioned
static dedicated namespace connectivity and no shared occupants; explicit VPN
account and approved DNS/TLS destinations; permit provider bound to target,
account/environment and current kernel identity. Do not run the web application
as root merely to enable this candidate. Privilege separation and supported
installation integration remain open.

This first driver deliberately supports IPv4 and direct-A DNS only, not CNAME
chains, IPv6 probe traffic or arbitrary DNS selection. Restored network state
must match exactly; dynamic lifetimes/routing churn can conservatively keep
cleanup held. Advisory leases do not defend against a hostile privileged actor
or noncooperating namespace users. Network namespaces are not a filesystem or
root-security sandbox. These are explicit qualification constraints, not
unreported successful platform coverage.

Next required work: authorized isolated Linux negative/positive replay, platform
cleanup and least-privilege validation, then trusted bootstrap integration.
Supported installation/recovery, verified availability/history, full
accessibility/actual zoom and whole-product acceptance remain separate holds.
