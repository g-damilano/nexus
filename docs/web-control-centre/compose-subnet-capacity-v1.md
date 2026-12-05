# DEP-NET — explicit isolated-subnet capacity recovery

Base a6266a62e31a77cdd13e67e3b3275351733d4aee. User explicitly authorized
reviewed subnet/address-pool resolution after the prior exhausted-pool HOLD.
Do not ask again for that authority. Protected no-VPN/main-runtime-merge limits
remain. Prefer one new network allocation over daemon restart/pool rewrite or
deleting retained resources.

## Read-only allocation review

Fresh G:/NexusQualification/network-capacity-review-v1: exact local desktop-linux
pipe, 32 Docker networks/30 IPv4 IPAM allocations; 27 host IPv4 routes and seven
address networks. Reviewed **10.254.253.0/28** overlaps none of those allocations,
specific host routes or address networks. Exclude only 0.0.0.0/0 as fallback,
not address allocation. Raw topology remains private; publish normalized checks.
No packet probe, route/interface change, Docker resource mutation or old-lab action.
This is snapshot evidence, not attestation about remote or future routes.

## Bounded implementation

Add opt-in `--network-subnet` to the existing bundle producer. Only canonical
RFC1918 IPv4 /28 network addresses; no host bits, IPv6, public/reserved networks,
ambiguous spellings, coercion or silent allocation. Bind the explicit selection
in candidate.json. Compose remains external-network binding, not a conflicting
second IPAM creator. Actual network creation remains the existing canonical
launch path through the Compose adapter, adding exactly `--subnet CIDR` to this
fresh network's creation. Validate observed bridge/default IPAM, sole exact
subnet, gateway, IPv6-disabled before container creation/start. Show subnet in
no-consent plan. Absent field keeps default command/plan behavior unchanged.

Core/manager and packaged application source remain untouched. No broad image
allowance, namespace adoption, ownership re-signing, automatic subnet choice,
global pool/configuration change, Docker restart or retained-network deletion.
Port derivation must preserve the subnet field. This is an explicit reviewed
local-candidate capacity option, not complete ordinary installation or trust.

## Qualification plan and baseline

Before production edits, supported Python -B -P safe_pytest.py
tests/test_management_compose_bundle.py, explicit loguru/cleanup plugins,
fresh G:/NexusQualification/compose-subnet-tests-v1: **13 passed in0.18s,
exit0/guard[]**, src/nexus imports. Existing fixture-scope deprecation retained.
Test new Python validation/no-write and native PowerShell validation/exact command/
IPAM binding controls; independent challenge before resource release.

Then one newly reviewed fresh-root derived startup attempt at18898 using the same
qualified EF93 image and pinned reader/HTTP/persistence oracles. Prior attempt
remains consumed; original retained volume/labs are not adopted or deleted.
Recheck allocation snapshots before release. No repeated image build, core
image/native40, application suite or prior port28 matrix unless materially affected.

Recover AGENTS/handoff/goal/current receipt and exact branch. Private v0.3/
original-method custody and full-native holds carry from method-authority-recovery.
Actual substitute: structured minimal-side-effect comparison, real validation,
independent review and one actual integration. Parent roles single-agent; independent
review separately attributed. Cost/G12 UNKNOWN; no measured-efficiency claim.
Normal installation/first access, publisher trust, full UX/security/accessibility,
human/native G00/full G17/live service and whole-product acceptance stay open.

## Qualified source increment

Producer affected Python **32 passed in0.24s/exit0/guard[]**. Native pure
validation/command/IPAM controls **35/35 PASS/exit0** with explicit fake external
Docker seam, no daemon calls. [Native facts](evidence/compose-subnet-v1/native-source-results.json).
[Normalized read-only allocation review](evidence/compose-subnet-v1/allocation-review-public.json).

[Independent source/native review](evidence/compose-subnet-independent-v1/REVIEW.md):
**ACCEPT_SCOPED_SUBNET_SOURCE**, 32 independently executed native cases, no Docker.
These overlap the producer family; do not sum to 67 unique cases. Reviewed source
copies/test/results imported exactly, core/manager/application unmodified.
Producer source32 and baseline13 counts are not independent reviewer executions.

Binding intentionally checks bridge/default-IPAM/one exact CIDR/exact gateway/
IPv6-false, not every IPRange/auxiliary/IPAM/bridge option. The independent
characterization that extra allocation settings are not rejected is retained,
not hidden or called full IPAM equivalence. Our creation argv requests none;
actual network metadata must be inspected under the separately reviewed live
recipe. Allocation snapshot is not a reservation; refresh before release.
Actual Docker startup/auth/persistence/cleanup and publication remain pending.
