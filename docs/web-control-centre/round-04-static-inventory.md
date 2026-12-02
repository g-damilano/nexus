# Round 04 — conservative profile inventory

Receipt: NEXUS-DEV-20261202-04. Owner: Nexus feature branch. This independent
read-only component increment follows round 03; its exact parent is the Git
commit parent. No live operation, deployment, merge, credential access or
browser qualification.

Prior custody verified: round 03 commit
`c7ef2f7403f4618550dab9db5db4ac8bac0f7e0e`, parent
`92b27bd036ca0884162aaefc9658355335942209`; all 36 changed paths matched exact
GitHub blob bytes and SHA-256. Main index commit
`53f978b130e967c65bebc5455f4252c5bad6ff44` changed README only and matched exact
readback (README SHA-256
`bb906913f52df68bd21eefaf0ca7701738087e5459c771e362ffc73004febc73`).
This satisfies prior scoped persistence, not whole-product qualification.

## Target and fastest-route decision

Reassessed the complete browser-product goal. Endpoint selection needs reusable
inventory evidence, while lifecycle controls need shared tunnel ownership.
Static inventory can proceed independently without operating a VPN. Selected
the smallest conservative evidence service rather than a new live tester,
provider framework or UI-only inventory fixture. Preserve existing engine
behavior: this new service is opt-in and does not change runtime profile parsing.

Product source: endpoint selection v0.3 sections 2–3. Native authority limits and
hashes remain in [method recovery](method-authority-recovery.md). Actual
operation: bounded static inspection, conservative allowlisting, content
fingerprinting and synthetic adversarial tests, not native AKSA/DoE execution.
A separate developer subagent implemented this component; parent source review
does not constitute human acceptance or independent-model certification.

## Delivered contract

`ProfileInventory(registry)` reuses existing stable IDs and real region labels.
`snapshot(previous=())` preserves missing identities supplied by the caller.
`inspect(endpoint)` returns immutable evidence with profile and dependency
SHA-256, policy-sensitive evidence hash, time, fixed reason codes and status.
`is_current(record)` rereads content; matching modification times alone do not
establish freshness.

Status is `static_valid`, `blocked` or `missing`. Connectivity is always
`unverified`. Static validity means the accepted parser subset passed; it is
not cryptographic compatibility, authentication, tunnel, DNS or traffic proof.
The parser never runs OpenVPN, resolves hostnames, executes profile scripts,
reads account files, mutates profiles, or changes the registry.

Conservative parser policy:
- Bound profile/dependency reads and require regular files.
- Keep references inside the configured library; reject traversal, absolute
  dependency paths, symlinks and junctions encountered in the checked path.
- Block scripts, plugins, management, included configs and unsupported syntax.
- Treat credential directives as blocked prerequisites without opening secrets.
- Keep inline key/certificate payload opaque and never return or log it.
- Hash dependency contents; missing/changed profiles and dependencies invalidate
  prior static evidence.

Unsupported profiles remain visible as blocked rather than being deleted or
guessed safe. This reduces false acceptance at the cost of conservative false
rejection. Expand the supported subset only with explicit test evidence.

## Evidence, observations and limits

Developer replay: 86 new inventory tests and 15 existing resolver tests,
101 passed, packaged-source offline guard, zero blocked events.
Parent replay is recorded with the committed evidence; do not substitute this
developer result for whole-product regression.
The first parent PowerShell transcript also reported 101 passed and zero
blocked events, but stderr warning formatting made the wrapper exit 1. Replayed
through a subprocess capture that records the Python exit code directly;
see [parent inventory replay](evidence/round04-inventory.log). This corrects
evidence transport, not a product change or a convergence round.

Source and test paths:
- `src/nexus/utilities/profile_inventory.py`
- `nexus/utilities/profile_inventory.py` (identical mirror)
- `tests/test_profile_inventory.py`

Previous understanding: registry enumeration was not qualification.
New observation: safe static parsing can supply reusable bounded evidence
without any tunnel operation, but common credential-bearing or unsupported
profiles must remain blocked. Interpretation delta: “profile present” and
“usable VPN” are separate states. Downstream consequence: the guided selector
must show unverified/blocked reasons and must not auto-select these as live-ready.

No persistent cache, account revision model, environment/live-evidence store,
filesystem watcher, cancellation queue or engine/UI integration is claimed.
The component is not a sandbox against privileged concurrent filesystem
replacement. It does not prove host route safety. Future authorized live
qualification must validate the isolated execution boundary separately.

## Gates and next target

G06/G09 scoped to synthetic static-parser behavior; G00 remains partial authority
HOLD. Full G08/G13–G15 and installed/live G17 remain HOLD. G16 awaits exact remote
readback and default-branch index; remote custody is not live qualification.
No convergence round or subjective usability claim.

Next: connect this evidence service to one canonical guided-selection workflow.
Do not duplicate qualification logic in browser code. In parallel, qualify shared
tunnel ownership before live stop/reset controls. Reassess the next smallest
integrated target from actual failures, not from a fixed infrastructure plan.
