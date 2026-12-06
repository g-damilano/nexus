# ND-01 — deployment profile, ownership, trust and routing contract

Base: `a836b29364ca67574a89ce45e4aa927334f19546`.
Authority: [deployment specification §0](DEPLOYMENT-SPECIFICATION.md#0-local-docker-and-direct-server-deployment-access-and-interoperability--author-refinement-2026-12-06),
including correction `3b30d6b542653d2b5d0322bc4cae949f700651fd`.
ND-01 scope is a reconciled product/architecture contract and executable pure
resolver, **not installed profile support**. No runtime/authentication change.

## Frozen unit contract and choice

Outcome: ND-02/03/06 share an explicit profile/transport contract rather than
infer local no-login from loopback, infer server Docker from existing containers,
or treat health as verified routing. Reuse
`scripts/management_deployment_preflight.py`; add no parallel engine, installer,
schema store, command runner or generic policy framework.

Inputs: exact `LOCAL-DOCKER` with `local`, or `DIRECT-SERVER` with `direct`/`ssh`.
Output: `nexus.deployment-profile/1`, `CONTRACT_ONLY`, packaging/state ownership,
current versus target access, explicit traffic scope and required qualification
gates. Invalid/ambiguous inputs are `BLOCKED`, with no echoed caller values or
selected adapter. No implicit/default profile. Direct and SSH differ only in
transport; both select the same target-side native transaction.

Preserve: current server password/sessions, legacy/bootstrap expert flows,
instance/key/config/profile custody, exact selected endpoints, shared tunnels,
Host/Origin/CSRF, all deployment/live/release holds and unrelated workloads.
Every result explicitly denies launch, migration, authentication change,
management readiness and verified routing. Returned declaration is not host
inspection, a permission token, a readiness proof or enforced runtime policy.

NO_CHANGE leaves packaging/access intent scattered across adapters. A common
Docker-only installer violates the direct-native-server correction; a new
runtime deployment-mode flag would prematurely change auth. Select the existing
pure preflight seam plus source-backed matrix: immediately reusable by ND-02,
without speculative lifecycle infrastructure or changing protected execution.

## Profile and authority matrix

| Boundary | LOCAL-DOCKER target | DIRECT-SERVER target | Current source / remaining gate |
|---|---|---|---|
| Packaging/invocation | Supported local Docker Engine/Desktop via one script | Native package/systemd, direct shell or authenticated SSH; Docker not required | Compose/development image and Debian first-install producer exist. Acquisition, common lifecycle and direct/SSH one-script experience still need ND-03/06 qualification. |
| Resource owner | Explicit installer-owned container/network/named volume; container UID/GID10001; never adopt an anonymous/foreign volume | Root owns package/unit/release; nonroot `nexus-management` owns persistent state; separate scoped privileged network adapter | Current Compose drops all capabilities, no host socket/TUN; native unit has empty network capabilities. Neither management adapter grants live routing privileges. |
| State root | Named volume at `/var/lib/nexus` | `/var/lib/nexus-management` | Same canonical application layout, different adapter mount roots. No automatic copy/migration or second account/key authority. |
| Access/trust | Qualified single-owner loopback interface, no routine login, Simple/Expert | Authenticated Admin/User with ingress-bound per-user policy; sanitized login-free status | Both current management paths remain protected bootstrap/password. Local no-login, roles/personalisation and anonymous status are NOT implemented by this contract. |
| Exposure | Loopback host publish; inner container relay is transport, not host-ownership proof | Default loopback; remote access explicitly secured; preserve the narrow previously authorised LAN HTTP exception | Binding loopback or claiming single-user is insufficient to disable login. Require actual owner, cross-origin/Host/CSRF and denied-remote qualification. No widening listener defaults. |
| Authority | Simple/Expert changes disclosure only, never OS privilege | Admin/User enforced at API and data-plane boundaries, never selected by view toggle or caller user ID | Existing Advanced is presentation, not RBAC. No local-owner attestation or server multi-user identity boundary inferred from it. |
| Traffic | Authorised selected device/application scope; broader host integration remains a required investigation | Authorised client ingress bound to policy; never unrelated server traffic by default | Existing canonical engine/service adapter enforces selected endpoint intent. It is not proof of OS-wide capture, remote-user ingress identity, UDP/IPv6 coverage or observed egress. |
| DNS/firewall/continuity | Detect Linux Engine versus Desktop VM boundary, published-port firewall behavior and selected-client resolver path | Detect native routes/resolver/firewall plus any existing Docker/VPN/proxy dependencies | ND-02 inventory and ND-05 actual compatibility required. Preserve Pi-hole, DNS, SSH, management, local network and unrelated workloads. No global-default-route/firewall repair. |
| Startup/lifecycle | Backend plus container automatic startup after actual supported host reboot | Unattended native systemd startup and usable access after actual server reboot | `restart: unless-stopped` and `enable --now` exist, but are not reboot, acquisition/update/rollback or data-path acceptance. |

## Reconciled source ownership — exact base Git blobs

All paths below are at the base commit above. These are source observations,
not newly replayed Docker/systemd/live results.

| Path / contract anchor | Git blob |
|---|---|
| `docker/compose.management.yaml` — loopback publish, UID10001, named state, capabilities, restart | `d57c42e9eb73334e3b20a408e01b04eca6338d3e` |
| `docker/management.Dockerfile` — management-only entry, no OpenVPN/TUN/host socket | `bc0596c6011f04c1bb79dbd3ffd5f6b6d2c2d5fd` |
| `scripts/package_linux_server.py` — retained95 verified wheel, native package, no Docker dependency | `984a07b8fd07f50b51f2f3516d96330c37f39200` |
| `scripts/server-install-v1/postinst` — native identity/venv/systemd enable/readiness | `d3948f4016f147c6d355da0bb23ea44d6e43adbb` |
| `src/nexus/management/service_assets/nexus-management.service` — service owner/state/least privilege | `8b98be9a05ebaa3a7c04fb9fb4e3f490d41d7f56` |
| `src/nexus/management/bootstrap.py` — canonical paths, private state, protected creation, explicit LAN option | `eb4d4f6095a17f8681b7b89568ddf01586741859` |
| `src/nexus/management/admin_auth.py` — password marker and persistent capabilities | `096a819d7d91970b23ee80fe2f981c559fa9e187` |
| `src/nexus/management/server.py` — authenticated UI/API and owner-only web initialisation | `544d2ea266330e78982d0a8b3c3b04236c919195` |
| `src/nexus/management/container_transport.py` — bounded relay, unchanged inner auth/origin | `2d783d9fad6a9f6c317a26c224dd52262fb9c3c6` |
| `src/nexus/management/integration.py` — trusted runtime/proof construction, not bootstrap auto-wiring | `7be0d926461291a46f7c09dc827cb87303715f62` |
| `src/nexus/management/runtime_adapter.py` — exact saved service/endpoint binding, dry/live/unverified distinction | `03e61f87116150016c548ca42c0406098cbdba12` |

The resolver's `shared_state` lists representative canonical identity, key,
configuration, profile and admin paths, **not an exhaustive backup/migration
allowlist**. History/archive/lock/probe state must follow their existing custody
contracts; never use this summary to delete or omit state. Installer code must
not consume `target_access` as a runtime auth switch.

The native producer still packages the retained95 wheel, whereas subsequent
installed candidate/source authentication revisions have separate custody.
Do not claim the browser-first source or current password mode is already in a
newly rebuilt `.deb` merely from the current checkout. Requalify a new payload
before any future update; preserve existing installed password state unchanged.

## Validation, method, roles and next step

Supported Python3.12.10; packaged `src/nexus` with offline audit guard.
Command: `J:/GitHub/nexus/.venv/Scripts/python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_deployment_preflight.py tests/test_linux_server_package.py`.
Fresh baseline60 PASS/19.69s; after77 PASS/19.56s; native process exit0 and
guard[] for both. Existing pytest-asyncio fixture-scope warning retained.
New17 cases cover three explicit selections, unsupported/ambiguous/private
inputs, direct/SSH identity and local target-versus-current authentication.
Existing mount and native package contracts remain unchanged.
See [exact result](evidence/deployment-profiles-v1/results.json).

Coordinator/product/architect/developer roles executed by the parent. Separate
static review accepts **ACCEPT_SCOPED_ND01_PROFILE_AUTHORITY_CONTRACT**:
[sanitized review](evidence/deployment-profiles-v1/review.md).
This is not independent execution or deployed profile acceptance.
Use the [pinned v0.3 and original CALR_ROUTE/RVR_CALR authority locators](method-authority-recovery.md)
with verified custody recovered in the preceding increment; limited structured alternatives
and non-compensatory review, not full native-method certification. Native
method/HORE compiler holds remain; no private method content published.

VALIDATE_EXECUTION_APPROACH: this is the author-required ND-01 dependency of
ND-02/03/06, not a new validation-only increment. Reuse current canonical code
and seam, replay its changed profile and directly adjacent package contracts
once after baseline, carry unchanged auth/browser/engine evidence. No Docker,
host probe, SSH, API, browser, VPN or source-mirror edits. Active/wait/provider/
token costs UNKNOWN; elapsed test time is not human effort or efficiency proof.

G01–G05: reconciled scoped contract only, subject to static review. G06/G09:
pure resolver/package regression only. G00 native-method and integrated G17,
G07/G13–G15 installed/human/full product, and G12 comparative economics remain
HOLD. G16 requires exact feature readback and README-only discovery.

Next: ND-02 extends the existing read-only preflight seam with bounded
topology/DNS/firewall evidence and explicit unknown/conflict outputs, selecting
checks from this contract without inferring permission/readiness. Compare
existing preflight before adding collectors; actual host inspection requires
appropriate authority. ND-08 status design can proceed after this contract;
server role work waits for the first functional-interface milestone. Provider
identity holds only its connector, not these independent units.
