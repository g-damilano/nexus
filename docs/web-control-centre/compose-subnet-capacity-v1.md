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

## Versioned actual startup recipe and preflight

`evidence/compose-subnet-v1/replay.py` binds the exact frozen prior Python10756860
and helperdd76f585 sources through counted substitutions. It does not edit them
or override product functions. New source f287d88a2848b1ea112a8753182fa0d12a3bc1e0,
fresh output root, two updated raw-Git file pins, explicit producer subnet and
strict network-create argv/plan/actual-IPAM checks are the declared changes.
All19 HTTP/four private-read/persistence/auth/security/uncertain-stop oracles remain.
Helper loads only two known-hash pure subnet functions by AST, not the Compose
entry, and rechecks exact subnet plus original creation-plan selection before
fixture lifecycle. Core8bcd and manager/application untouched.

Binding inspection passed, effective Python SHA256
`61c3fb00b963b95f10fdbf2aea33234b07e537333cffccae8db1eb543fe038c3`,
effective helper `244142925e00e532a9f30546fd3ccebb684f9f8eb4ceb3226c1cb8a5444239d4`.
Wrapper SHA256 `9f7c0924c05878c422eaf4df594081de8299782c677cfa83d9a288cf373fc355`.

Actual fresh preparation **PASS/exit0**, raw sources4, real18841->18898 Prepare,
derived no-consent exit2 with subnet disclosure, canonical event-sink positive
preflight and two negative scope controls; parent spawns9/connect0/guard[],
no Docker resource operation. [Facts](evidence/compose-subnet-v1/preparation-results.json)
and [prepared source/input custody](evidence/compose-subnet-v1/prepared-input-custody.json).
Raw Git LF pins differ from reviewed working-tree CRLF hashes only as recorded
source materialization; no retained artifact normalization. Original blocked
attempt/root/volume remains unchanged. Independent recipe review and refreshed
allocation snapshot precede one resource release; gate CLOSED.

[Independent recipe review](evidence/compose-subnet-v1/independent-recipe-review.md)
**ACCEPT_SCOPED_SUBNET_RECIPE** at9147b84731178f2b2b435e43b94c8e3c562f8fbf.
[Fresh read-only recheck](evidence/compose-subnet-v1/allocation-recheck-public.json)
again finds no overlap among the same32 networks/30 allocations/27 routes/seven
address networks. Under the user's express capacity authorization, parent verified
the exact wrapper pin and recorded [one fresh attempt release](evidence/compose-subnet-v1/parent-resource-release.json).
No further human approval is needed for this reviewed scoped allocation.

```powershell
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B -P docs/web-control-centre/evidence/compose-subnet-v1/replay.py --run-reviewed-resource-gate-released
```

Actual host/image/security/storage/freshness checks still apply; source/preparation
acceptance is not runtime success. One new root and namespace, not a retry/resume
of the previous consumed address-pool attempt.

## Actual explicit-subnet derived startup PASS_SCOPED

One released command completed **exit0/PASS_SCOPED**:
[exact producer output](evidence/compose-subnet-v1/live-public-results.json),
SHA256 `962c36cfbd691b1fab444e4fc5fd84967db9bb59eb85553b73580257c81eb35e`.
Actual source-free derived Compose creation and new application port18898
publication verified. Explicit private subnet10.254.253.0/28/gateway10.254.253.1
is observed and rechecked by the source-bound native helper; IPv6 false.

**19 actual HTTP assertions**, four running-only private reads, two Starts/two
Stops (initial Compose Start plus fixture restart, restart/final Stops).
Canonical health200, protected unauthenticated401, fresh login200, three managed
static profile uploads, exact mixed2-of3 membership and account/service save,
managed-account decryption, old session/token401 after restart, distinct fresh
login/consumption and safe API/credential exclusion all pass. Six-file critical
bytes/key/profile/config/ciphertext and stable container/config/host/mount/
volume/network state remain exact across restart. Desired service only, not
applied/observed VPN routing; no probe/action/runtime API was invoked.

Final native exact-ID Stop confirmed nonrunning, final metadata stable.
Container/volume/bridge retained; final network attached-container count0.
Parent guard spawns35/connects19/blocked[]; native child Docker/health calls are
not those parent counters. Fixture lifecycle is not product ownership authority.
Canonical adapter auth/persistence flags remain false; qualifier establishes
separate assertions rather than rewriting product flags.

[Observed final metadata](evidence/compose-subnet-v1/observed-network-public.json)
was derived from already captured private network metadata, no additional Docker
call. IPRange/auxiliary/IPAM options absent; bridge options are **not empty**:
the observed booleans enable IPv4/disable IPv6. These observations are not full
IPAM attestation; source guard's documented narrow contract remains unchanged.
Full stable IPAM/options comparison across lifecycle is separate from that guard.

No daemon/pool/backend restart or configuration change, retained-resource deletion/
adoption, image/app build or VPN operation. Old consumed blocked attempt and its
owned volume are untouched; this is a fresh authorized explicit allocation, not
the old attempt relabeled PASS. Existing EF image is the93-member application,
not a new95-member native artifact or publisher/ordinary-handoff acceptance.
Independent final driver/evidence review and exact publication remain pending.

## Independent actual-evidence acceptance and increment disposition

[Final review](evidence/compose-subnet-v1/independent-live-evidence-review.md)
**ACCEPT_SCOPED_SUBNET_LIVE_EVIDENCE** at74082374aa954fc3bce8a210d8af6c2c87f1eab9,
raw review SHA256 `cc60c84edf34efa61511be7eb51f38fc8e35c1fbacb5cd8987ea26c8ea3b16cf`.
Exact public hashes/release/preparation/driver populations and all prior-review
bindings verified independently. This is **review of producer execution**, not a
second live replay, private-state/daemon inspection or independent network inventory.
Private metadata/payload/exit provenance remains producer-attributed as stated.

Closed bounded obligations: explicit reviewed per-network capacity option and
actual derived-port startup/auth/restart-preservation/final-stop seam. Source
Python32/native35/independent32 and live19/four-reader populations have different
scopes/overlap and are not summed as unique product cases. Old blocked attempts,
preflight defects and consumed authority remain exact historical records.

Default Docker pools are **not repaired or expanded globally**. This new scoped
allocation resolved the tested blocker without daemon restart, global changes,
resource deletion or old-network adoption. Future fresh allocations need their
own overlap/freshness review; do not reuse this historical snapshot as a lease.
Core/manager/packaged95 mirrors unchanged; EF image93 reused, no new app build.

G06/G08/G09/G10 gain named source/consumer/integration evidence only; G16 awaits
exact source/evidence owner+feature readback and README-only main discovery.
G12 actual active/wait/tokens/provider/compute cost UNKNOWN; no measured savings.
H01/full H02, normal installation/protected first access, publisher trust,
latest-artifact Docker integration, full accessibility/security/human/native
G00/full G17 and end-to-end authorized VPN service remain open. No complete
delivery, release, runtime main merge or live VPN acceptance claim.
