# Exact-owned management lifecycle — bounded integration

Increment `NEXUS-DEPLOY-OWNED-INTEGRATED-20261203`.
Source owner `f91c82f15993af06d08983e2d1e94ee53a537216` integrated unchanged
as `e1b78f05`; actual qualification owner
`fa00724cb81ea055ccc1dc876acd5e3b444b9799` integrated unchanged as
`ffbe8fe4ee85f656aad8bfb803c4383f76332be3`, after qualified stage04.
No application/backend/auth/schema/routing/image-byte change.

Read the [source/authority candidate](management-owned-candidate-v1.md),
[actual same-ID journey](management-owned-qualification-v1.md) and
[independent review](evidence/management-owned-integration-v1/independent-review.json).
Historical NOT_RUN/HOLD and the original LAUNCH-IR-01 defect remain preserved.

## Functional increment and scope

The two-file Windows PowerShell5.1 bundle now supports fresh Launch followed
by Status/Stop/Start of that exact adapter-created container. No Python/check-out
import, adoption/recreation/update/reset/deletion or new storage in owned
operations. Existing core stopped-binding checks are reused with a strict
expected-running parameter; default remains false. Strict cleanup proof remains.

Successful fresh launch creates allowlisted readonly ownership metadata, MAC
and a fresh owner-only key. Metadata binds original successful consent/launch
evidence, current host/user, exact source hashes, nonce, container64-hex ID,
named-volume creation/mount identity, network ID, image and loopback publication.
It is not edited plaintext/digest-only adoption authority. Every owned state
call requires live matching identity/security/liveness immediately beforehand;
Stop/Start also require explicit management-access disruption consent.
Already-running/stopped operations make no duplicate state calls.

Unknown/uncertain responses remain UNKNOWN without retries or cleanup; malformed/
replaced authority is refused. Stopped Status never probes a potentially reused
listener. Health, authentication and persistence are separate observations.
The adapter never reads/transports app tokens, calls login or replays a session.
Existing private-file first-access fallback remains incomplete ordinary setup.
The signing key is separate from the application encryption key.

This protects against accidental/foreign authority and metadata alteration,
not a malicious same-user Docker administrator. File ancestry/handle checks
do not prove all concurrent parent-path race resistance. Source updates
intentionally invalidate prior authority rather than silently migrate/adopt it.
These limits are not waived by a successful test.

## Actual executions — distinguish owner, reviewer and coordinator

| Role/scope | Actual result |
|---|---|
| Owner repaired core native mocks |70/70 |
| Owner owned-lifecycle native mocks |44/44 |
| Owner Python contracts |10 passed |
| Owner actual fresh launch → same-ID idle Stop/Start |PASS_SCOPED; protected HTTP and retained config/profile/key/identity |
| Owner actual invalid-authority controls |10 refusals, zero state calls |
| Independent frozen native mocks |70/70 core +44/44 owned; no new material finding |
| Independent file API |NOT_RUN under its all-external-seams-mocked boundary |
| Coordinator new integrated Python contracts |5 passed,0.05s; zero guard events |
| Coordinator native file/ACL/handle/MAC/hardlink fixtures |PASS_SCOPED on actual G: NTFS; no Docker/network/browser |

Owner actual operations use one new synthetic management-only instance on
loopback18790: one volume, one bridge, one stopped-container creation, two Start
and two Stop state calls in total. Same container ID and signed ownership
artifacts persist. Synthetic desired profile/service imported/saved only through
canonical HTTP; `runtime_applied=false`. Idle restart preserves config/profile/
encryption-key/instance bytes, rejects the old session401 and allows a new
private-file first access. Final container is stopped; volume/bridge remain.
Earlier labs/previews were untouched. No pull/build or live VPN.

The image is still immutable0337463..., source975/stage02 UI—not current stage04
imagecf18270.... Do not describe these independent scopes as a latest-image
ordinary installer journey. Adapter output conservatively keeps auth/persistence
false; the receipt qualifies one observed idle restart only, not arbitrary
future states/crashes or every operation.

Independent source recovery used exact f91/fa Git bytes; native test seams
replace Docker/storage/registry/compiler/socket/health/browser/sleep before
workflow calls. Reviewer did not run the real file API, because that test
compiles a native reader and creates real file/ACL/hardlink fixtures.
No reviewer real Docker/resource/port operation occurred.

Coordinator separately reviewed that35-line test, recovered **2277 raw-LF Git
blob identities and92 package/root pairs**, verified package sources unchanged
froma80bb1a9, and ran only the five new Python contracts plus the actual native
file test in a fresh non-reparse G: subtree. Child-only temp/module cache stayed
G:. No execution-policy/global configuration/elevation or existing-file change.
The actual native assertions verify owner-only readonly ACL, native-handle exact
readback, changed-message MAC rejection, denied write and real NTFS hardlink
rejection. New readonly/hardlink fixtures and all data are retained.

Exact command/result/source manifest/private logs:
`G:/NexusQualification/owned-integration-f60524085475`.
Public [coordinator proof](evidence/management-owned-integration-v1/coordinator-proof.json)
contains booleans/source hashes, not key bytes, SID/machine identity or protected
app fingerprints. This is coordinator real-file replay, **not** a retroactive
independent-reviewer file PASS or another Docker test.
No unchanged full suite, old lifecycle lab or114 native mocks were repeated
by the coordinator. Five new Python cases must enter the next integrated full
population; stage04's2402-pass source result is not relabelled as this new tree.

## Source identities and replay

- Manager SHA-256:
  `86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691`.
- Core SHA-256:
  `ef35a62cdb173eba1ebff82072914b8f6b7f9faaf43c8e3e076894fa630716a8`.

Inspect native sources/tests before execution. Recover raw Git with both
`core.autocrlf=false` and `core.eol=lf`. Use supported Python safe launcher on
`tests/test_management_owned_candidate_contract.py`. Native file replay:
Windows System32 PowerShell, `-NoProfile -NonInteractive -File
tests/management_owned_file_api.ps1 -Manager scripts/Manage-NexusManagementCandidate.ps1
-Root NEW_PRIVATE_G_CHILD`, child-only G: temp/module cache. The test creates
only its new G: fixtures; do not substitute operator data.
Actual Docker replay needs explicit fresh creation/operation consent and all
original image/context/storage/ownership safeguards; no infrastructure start
or storage switch to satisfy a missing prerequisite.

## Gates and next frontier

G06/G08/G09/G10 pass only in the named mock/file/actual-idle scopes.
G16 requires both owner commits/feature exact remote readback and README-only
main index. Native/full G00/G17, ordinary installation/first access, latest-image,
real daemon faults/timeouts, actual browser display, other hosts, update/migrate/
recreate/uninstall/adoption, human/live/release and whole-product G13/G15 remain
held. Protected token transport or broader lifecycle needs a separate bounded
reviewed proposal; no such authority is inferred.
Stage05 conflict/uncertain-save work continues independently.
