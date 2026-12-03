# Fresh-state management launch adapter — Windows candidate v1

Date: 2026-12-03. Owner `work/deployment-mount-preflight-v1`.
Parent `91a764608f7241fdeceee7f8c0d13b26901a0f08`; no merge/rebase/reset.
Coordinator published that owner checkpoint and integrated it unchanged as
`4391bb0b`, with receipt at
[`e3736c9a:deployment-mount-integration-20261203.md`](https://github.com/g-damilano/nexus/blob/e3736c9a38183ac84c03787bcee8338e4b0d4b91/docs/web-control-centre/deployment-mount-integration-20261203.md).
Coordinator reports exact3-commit/20-path/11-blob readback and README-only main
`52f92d0acedfa901f00a151b693af942ceee2c4b`. This new increment is local-only
pending parent review/publication. No other worktree, index or main edit.

## Objective, authority and selected boundary

Recovered AGENTS, handoff/goal, deployment/design requirements, prior mount and
entry receipts and the new immutable integration receipt. Private pinned v0.3
SHA-256 remains
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`;
separate native-source limits remain in [method recovery](method-authority-recovery.md).
Actual method is bounded source-grounded development, counterexample testing and
one real fresh-instance control. No certified native method, independent repaired
artifact/UX review, human acceptance or convergence claim.

The preceding disconnected seam could detect errors but could not enforce them.
The author now authorized a real host adapter, **only** for fresh synthetic state,
with explicit consent and binding verification before start. Selected a single
standalone Windows PowerShell5.1 script over a Python/check-out-dependent runner
or broad installer framework. The existing application/schema/auth/image remains
canonical. Rejected adoption, update, migration, stop/recreate and deletion
features; none was invented just to claim persistence.

Source distribution:
[`scripts/Start-NexusManagementCandidate.ps1`](../../scripts/Start-NexusManagementCandidate.ps1).
Copying this one file suffices for the adapter; no host Python, source imports,
third-party PowerShell/Pester package or hand-written Docker argv is required.
It is an **installer candidate**, not a released normal installation path.
Current qualification is Windows64/PowerShell5.1, existing Docker Desktop Linux/
amd64 and verified G: storage. Docker/image acquisition, other storage hosts,
Linux-native/other OS installation and distribution remain held.

## Functional contract, consent and safe failure

Caller supplies the immutable qualified local image, deliberate new instance
name, explicit new named state, publication port and fresh private evidence
directory. Instance name derives deterministic container/network names;
uncertain/repeated invocation never silently selects another volume/identity.
Without `-ApproveCreation`, return `CONSENT_REQUIRED` plus intended plan, with
zero Docker calls/creation. The flag authorizes only those new resources and
loopback publication. A saved plan/event file is not resume/overwrite authority.

Narrow adapter contract:

1. Missing state or noncanonical target is rejected **before any Docker call**.
   Only named RW state at `/var/lib/nexus` is supported; custom paths are refused,
   not silently interpreted. This does not change the application's expert paths.
2. Before stateful creation: prove actual G: Desktop WSL/data location and no
   default-C data VHD, Windows64, sufficient G: space, local named-pipe context,
   Linux/amd64 server and exact supported local image. Refuse DOCKER_HOST
   overrides and existing evidence/resources. No infrastructure install/start,
   context/storage switch, pull or fallback image.
3. After explicit consent: create fresh session-labelled named volume and bridge,
   checking ownership; create **stopped** labelled container. No existing state
   is adopted or management started over prior-lab/operator state.
4. Inspect exact name/64-hex ID/image/session label, stopped state, entrypoint/
   command, UID10001, authoritative image environment/workdir, readonly root,
   cap-drop ALL/no added capabilities/no privilege escalation, no device/bind/
   socket, bounded tmpfs/PID/memory/CPU, exact loopback publication, sole named
   state mount type/name/target/RW and sole dedicated network. Any mismatch
   refuses before start. No automatic anonymous-state fallback.
5. Only then start the inspected ID. Poll that same owned running object and a
   bounded, nonredirecting, proxy-free canonical health request. A volume check
   is not readiness. Only actual health produces `MANAGEMENT_HEALTH_VERIFIED`;
   protected login is explicitly still required and persistence remains false.
6. Browser request, if enabled, occurs only after health with a token-free
   verified loopback URL. Browser failure preserves that URL and truthfully
   reports failed opening. Qualification used `-NoBrowser`: no real browser/
   profile/screenshot was opened.

Known current-engine resource-absence signatures are matched by kind and exact
name. Unknown/timeout/engine errors are **not** absence. On an uncertain create/
start response, inspect the exact attempted labelled resources; never retry
creation/start or invent new storage. Abort with partial-custody status. Stop
only an exactly owned running container, then verify the same nonrunning ID;
retain all data/resources. Unknown/foreign cleanup is expressly held.
These uncertain-operation cases were mocked, **not real daemon fault injection**;
no complete crash-recovery/rollback guarantee is claimed.

Repeated launch refuses existing names before probing the existing instance's
port, without stopping it or reading/adopting its data. Existing evidence also
blocks resume. Recovery codes explain refusal/uncertainty; no raw exception,
daemon log or untrusted private path is printed as operator guidance.

## Protected access and lifecycle ceilings

The adapter does **not** read/copy/print the token, call login, put credentials in
URLs/argv/logs, copy to clipboard or invent an authenticated handoff. It reports
the existing private container file `/var/lib/nexus/bootstrap-token` fallback.
Simplifying that protected retrieval for ordinary operators is **still held**:
this candidate is not proof of a complete low-effort authenticated installer.
The synthetic qualifier separately consumed the existing private-file token in
memory for canonical HTTP verification; no token/session/CSRF value was exported.

Contract is fresh launch only. Failure handling is not a general stop API.
The synthetic qualifier's final owned stop is not an adapter lifecycle feature.
No adapter adoption/recreate/restart/update/uninstall exists. Persistence is
explicitly **not verified** by the adapter or this fresh-only control. The normal
application's defaults, anonymous-volume behavior, credential/token policy,
CAS/auth/routing and all92 package/mirror bytes remain unchanged.

## Frozen source and actual comparison

Reused, without build/pull:
`sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f`.
UI/application lineage remains the qualified stage02/975e5398 image, not stage03.
Only the three new adapter/test files overlay parent91a in the frozen source.
Both raw-LF Git archive options were used: `core.autocrlf=false` and `core.eol=lf`.
All **2028 frozen files** have a private manifest; all92 packaged files and
historical mirrors matched. Final adapter SHA-256:
`e338c10648461acbc4a3f7fab33c09b8e8f85dc8e215fc98cb9fb41cea5de761`.
Raw index blobs, prior/final frozen hashes, versions, command templates/counts
and exact test outcomes are in
[qualification evidence](evidence/management-launch-candidate-v1/qualification.json).
All frozen source versions remain immutable privately. After the actual run,
only three additive foreign-container/volume/network mock cases were added;
adapter bytes remain exactly equal. No Docker replay was needed for that
test-only addition; final Python-source inputs are also unchanged.

| Same mount intent | NO_CHANGE evidence (previous image observation) | Actual adapter result |
|---|---|---|
| No explicit state | Protected management starts on injected anonymous state | BLOCKED, exit1, no Docker/resource/evidence creation |
| Wrong target | Selected named volume empty; app starts on separate anonymous state | BLOCKED, exit1, no Docker/resource/evidence creation |
| No explicit creation consent | Not an enforced raw-Docker contract | CONSENT_REQUIRED, exit2, no Docker/resource/evidence creation |
| Correct fresh named state | Prior generic correct-mount cases were not rerun | One actual start; exact named binding checked while stopped, then health and protected HTTP verified |
| Repeat same names | Raw recreate can select another anonymous identity | BLOCKED, exit1; original container/volume/identity/key/config/session unchanged |

These are functional observations, not human-effort/usability comparisons.
The old absent/wrong raw-Docker observations remain unchanged; no lost-data
defect or application-level anonymous-volume ban is inferred.

Successful adapter trace contains exactly **16 Docker invocations**:
context1, version1, image inspect1, container inspect5, volume inspect2, network
inspect2, volume create1, network create1, stopped-container create1, start1.
Private event order proves stopped binding verification precedes start and
actual health follows start. All create/start argv are allowlisted as templates
with explicitly declared synthetic-name/ID substitutions; exact raw commands
and a hash of the complete private event log are retained.
Early rejected calls have no evidence directory; source early-return boundaries,
mock command counts and exact resource readback establish zero stateful starts/
creation, not an independent OS-wide process trace.

One black-box success invoked the frozen `.ps1` directly through Windows
PowerShell from a cwd outside the checkout, without using source PYTHONPATH or Python
inside the adapter. Actual canonical API returned401 before private-file login,
then authenticated empty desired config. All92 installed files and all five
console registrations matched. UID10001, zero capabilities/no TUN/OpenVPN and
exact requested named mount were verified. Repeated invocation remained blocked,
while old session/config and private identity/key/config fingerprints matched.

## Tests, retained failures and economy

- Final raw-LF guarded Python: **46 passed**, 0.31s, zero guard events, no skips/
  deselections. Five new static/canonical-contract cases plus32 existing pure
  preflight and nine reviewed wrapper cases. No pytest subprocess/network
  permission was added; guard is not an OS sandbox.
- Final raw-LF native PowerShell: **54/54 mocked cases passed**, zero Docker,
  socket/browser or child-process execution within those cases. Synthetic event
  files stay below the explicit G: test root. This is a separate native test
  runner, not a pytest escape or independent real Docker test.
- Native counterexamples cover consent, absent/wrong declarations, storage/
  context/server/architecture/image/port rejection, unknown/inexact/timeout
  absence, binding/user/security/path/publication/device/socket/network
  mismatches, uncertain volume/network/container creation and start with no
  retries, health timeout, browser order/failure, repeated launch and existing
  evidence. Positive controls require a working fresh path, truthful browser
  handling and non-persistence claims; all38 original prototype cases remain.

Retained negative evidence: pre-freeze test-runner syntax error, then PS5.1
generic-list summary serialization error (no Docker executed); corrected only
runner parsing/`.ToArray()` while keeping assertions. Source review/read-only
CLI calibration then found different network absence text and repeat-port
ordering; both added strict counterexamples before any app launch.
Earlier raw47/51-case and final54-case freezes/reports are separate, not invented
convergence rounds.

The first outer qualification probe found **18772 occupied** and failed before
even invoking the adapter. That listener was neither inspected nor changed.
The lab explicitly selected and checked **18780**; the adapter never silently
changed a requested port. No failed real adapter creation or second app-start
attempt occurred. No old full regression, image rebuild, collision/read-only/
root matrix, existing preview or stage03 work was repeated.
The known full-suite Windows failure remains a separate historical hold, not
waived or relabelled by these scoped passes.

## Resource custody, replay and next frontier

Only **one new labelled container, one named volume and one dedicated bridge**;
zero anonymous volumes, image builds or pulls. The qualifier stopped only its
exact owned ID after verification; all three resources/data remain retained.
Port18780 is not a keep-running preview. Previous rounds/resources and the
occupied listener remain untouched. Docker/data/cache, evidence, C# compiler
temp, test events and all synthetic state stay G:; existing Python storage guard
and native OS-known-folder/registry storage proof both passed.
No global execution policy/config/dependency or infrastructure change.

Private raw source/test manifests, commands, rejected attempts, exact owned
resource labels/IDs, native/mock logs and protected fingerprints:
`G:/NexusQualification/launch-adapter-private-v1`. Public derivatives exclude
keys/tokens/config/session values, protected-state hashes and private host logs.
Package source hashes are not protected-state fingerprints.

Replay after source review: run the Python scope with the supported interpreter
and unchanged safe launcher; run
`tests/management_launch_candidate_offline.ps1 -Adapter FROZEN_SCRIPT -Root
NEW_PRIVATE_G_TEST_ROOT` in Windows PowerShell5.1 with child-only G: temp.
The native runner is mocked and writes only its G: test files. For the separately
authorized actual synthetic control, run the standalone script with explicit
qualified image, fresh `nexus-...` names, fresh G: evidence path, checked unused
loopback port and `-NoBrowser`; inspect its no-consent plan, then explicitly add
`-ApproveCreation`. Do not use existing operator/prior-lab state. No Python
checkout or handwritten Docker command is part of this adapter invocation.
Do not install/start infrastructure to satisfy a failed prerequisite.

**Gates:** PASS_SCOPED for this fresh launch and bounded tests, not ordinary
installer completion. G16 awaits parent review/push/exact remote/index readback.
G00 native authority, clean-host/ordinary install-to-service, secure simplified
token handoff, actual browser display, adapter lifecycle/persistence, other
platforms, live service/release, human acceptance and whole-product G13/G15/G17
remain held. No independent UX or full product acceptance claim.

Next: independent source/evidence review of this frozen adapter; then a separately
bounded decision on protected first-access handoff and fresh-instance lifecycle.
Do not add adoption/recreate/deletion merely to make this candidate look complete.
