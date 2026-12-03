# Round 22 — isolated Linux environment preflight blocked

Receipt NEXUS-DEV-20261203-22. Parent:
`ee37328e61081fcd68f2e27c0b5ca50d7de0ca46`. Documentation/evidence only.

## Request, recovery and actual result

Recover an available authorized isolated Linux/container target, then qualify
clean-state installation, protected browser access and persistent restart
recovery without live VPN. AGENTS, handoff, goal, deployment requirements and
round 21 checkpoint were recovered. Local/authenticated feature heads matched.
Do not restart the completed Windows process-crash work or call it Linux proof.

Pinned private directive and separate native index hashes were rechecked:
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`
and `e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Private sources remain outside public Git; current/complete native authority
remains unresolved. This is single-agent read-only preflight and scoped test
replay, not independent-agent review or native certification.

Read-only evidence (`evidence/round22/environment-preflight.json`):

- Docker executable not found on the current PATH; no Docker environment override.
- Podman **6.1.1** is available. `podman machine list --format json` exits 0:
  **one configured WSL machine, zero running, zero starting**.
- Podman connection enumeration exits 0; two configured loopback connections.
  None was contacted as a running application/engine.
- WSL running enumeration reports no running distributions (its recorded Windows
  exit is 4294967295); installed-distribution enumeration exits 0 with three
  installed distributions. They and the existing machine are not Nexus-specific.
- No authorized named Linux/SSH target was supplied. No remote host discovery,
  SSH connection, machine start/create, distro launch or infrastructure change.

The existing stopped machine/distributions may contain unrelated workloads.
Starting/reusing them is not evidence of clean isolation and may start workloads
or alter host state. Their names, SSH identity paths and ports remain private.
Do not publish raw local inventory or connection configuration as test evidence.

## Bounded decision and required user input

**BLOCKED_USER_ENVIRONMENT_AUTHORIZATION.** NO_CHANGE preserves the user's
environment but cannot execute Linux acceptance. Silently starting the unrelated
machine or creating infrastructure would infer additional authority. Replacing
the missing environment with another Windows mock would not meet the objective.

Required: explicit authorization to create/start a **dedicated Nexus-only
Podman/WSL qualification machine**, or an already-running authorized isolated
Linux target. Creation/start may require image downloads, disk/memory allocation
and OS prerequisites; qualify those before changing the host. Do not launch or
modify the existing unrelated workloads by inference.

After authorization, use only new isolated state and management-only packaging:
no TUN device, OpenVPN execution, privileged container, host control socket,
existing state mount or live routing. Inspect the container's actual networking
before promising Windows browser reachability: the current candidate uses Linux
host networking and loopback-only management; that is not automatic Windows host
browser exposure. Reuse one canonical application/configuration/identity/key.
Verify first access, absence of unauthenticated API access, persistent restart,
software/state custody and meaningful browser recovery separately.

## Actual replay and gate scope

Fresh supported Windows interpreter replay:

```text
python -P scripts/safe_pytest.py tests/test_management_bootstrap.py tests/test_management_packaging.py tests/test_service_packaging.py tests/test_service_packaging_review.py -o addopts= -q -ra --tb=short
50 passed, 1 skipped
Offline guard blocked events: []
```

The skip retains the POSIX/Windows permission distinction. This is existing
packaging/bootstrap regression, **not a Linux installation, browser-access or
persistent-container acceptance result**. No runtime source, tests, mirrors,
installer or UI was changed. No functional-development/convergence credit is
claimed for this blocker receipt.

G16 can pass for publication of this exact blocker/index only. Native G00/full
G17 and Linux/normal-install/live/full-accessibility/product gates remain HOLD;
the requested Linux journey is NOT_RUN. Preserve all existing round 21 acceptance
and its stated ceilings. No merge, deployment, release, VPN, settings change or
unrelated-work deletion. Stop pending the user-only environment decision.
