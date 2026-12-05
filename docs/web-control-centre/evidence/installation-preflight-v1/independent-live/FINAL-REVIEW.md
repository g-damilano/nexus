# Independent final public driver/evidence review — DEP-CHECK

**Verdict: ACCEPT_SCOPED_INSTALLATION_PREFLIGHT_EVIDENCE**

Accepts consistency of the frozen public producer evidence with the independently
reviewed source/driver and the bounded qualification contract. This is **not
independent live execution**, a new resource release, full installation acceptance,
or publication verification.

## Exact checkpoint and ancestry

- Accepted source: `5a1f6af9e098864c21323ac9d77b080209634656`.
- One-attempt release: `1f504fb9f146417502ea17f93dadb7b5956bb46b`.
- Success freeze: `0507918f2002ef6eae25580eaa77e036f6b50ca5`.

Local Git verifies source → release → success as consecutive direct-parent
relationships. The release receipt contains the explicit one-attempt command,
and the allocation-refresh/input/recipe blobs already existed at that release.
No `scripts`, `src`, `nexus`, or `tests` delta from accepted source to success.
Packaged `src/nexus` and historical `nexus` trees are each unchanged since
base `8b8ad40c`; no new app/auth/schema/default/mirror change inferred.

## Frozen public evidence hashes

All hashes below are SHA-256 of raw Git blobs at the success freeze, not
line-ending-converted worktree reads.

| Evidence | SHA-256 |
|---|---|
| `replay.py` | `be9291d6e90f71ff233abf049a2ec3ec8413e164c150d2cbba14ad75e80369ca` |
| `prepared-inputs.json` | `113a098ad90d18ad01466de4df44ab102db49aa48fe47887dc58240e0bd8dd18` |
| `preparation-public.json` | `93fd4c879fd327bb97a718ab4711798fb14c34febda07b06c3f2743b03b099a7` |
| `allocation-refresh-public.json` | `c74a9b3611eeed8a3d55f8279a23eadfa36b4d203d9c6dfdf7aaf85c4185f1a0` |
| `live-public-results.json` | `c7eac535a3dcf32b39b82ee80b4740dfea0d3ea5be49209298a12de91adacbe7` |
| `cli-public-results.json` | `ec4a5204b41fc728282a7a4462062afe0642aa48d34a147e05d0cb573fe7e7ff` |
| `observed-runtime-public.json` | `33c9c200fdf3f75c1fc0e61de6bc94941cdce010149d8bda28977049b9581019` |

Exact Git blob IDs, byte counts, all field assertions, and parent references are
in `final-public-consistency.json`. Driver equals the prior reviewer snapshot
byte-for-byte. Effective Python/helper bindings remain those accepted in
`RECIPE-REVIEW.md` (`fd64f653…` / `a46509af…`); no driver edit or new replay.

Prepared record binds the exact source commit, four raw-Git script hashes, six
members in each original/derived tree, current95 image, exact95 wheel, and port
18898. Each raw source pin was independently compared with its local Git blob.
Image remains `sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14`;
wheel remains `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`.

## Field-for-field outcome consistency

- Three CLI records agree exactly with the ordered live summaries:
  conflict `BLOCKED/preflight_creation_conflict/1`;
  ready `PREREQUISITES_VERIFIED/snapshot_only_review_then_approve/0`;
  occupied `BLOCKED/prerequisite_port_failed/1`, explicit phase `port`.
- All three return strict false creation/resource/health flags. Ready also has
  strict false protected-first-access, a plan-only result, no nonce/ownership
  fields, and exact current image/instance/volume/network/target/18898/loopback URL/
  `.32/28` plan values. Its launch/health/persistence facts remain false.
- Recovery strings match the accepted fixed strings exactly: separate approval,
  snapshot reserves nothing/grants no authority/rerun checks, and preserve the
  occupied listener/use explicit port preparation. No raw daemon/error data is
  present in these public CLI records.
- Live status is `PASS_SCOPED_PREFLIGHT_AND_STARTUP`, phase complete. HTTP array
  contains exactly health200 and unauthenticated protected-configuration401,
  agreeing with the new driver's only two request calls.
- Fixture operations are exactly Observe then Stop; state-call count1,
  starts1/stops1, final-stopped true. Private-reader/token/login counts are zero.
  Driver contains no old private/auth/profile/account/service/routing workflow.
  Existing canonical launch/fixture guards support the exact-ID stop and retained
  resource claims; no product ownership authority is asserted.
- Live metadata/create/publication flags pass while adapter-auth and
  adapter-persistence flags remain false. Prior19 auth/persistence evidence is
  neither reproduced nor relabeled as this new two-request population.
- Parent guard is exactly spawns13/connects2/fixture-binds1/blocked[].
  Thirteen follows the reviewed path: three CLI children, exact-context,
  canonical-launch, fixture-Observe, three initial metadata children, fixture-Stop,
  three final metadata children. These counts do not enumerate native-child
  Docker commands, canonical health polling, or all OS writes/syscalls.
- Normalized metadata is consistent with current image, a 64-hex container ID,
  nonrunning state, UID/GID10001:10001, read-only root, `.32/28` bridge,
  gateway10.254.253.33 and IPv6false. It explicitly identifies itself as a
  producer derivative of captured metadata, not a new daemon observation.
- Public refresh records 34 networks/32 IPv4 allocations/27 routes/seven host
  address networks, no recorded overlap or mutation; correctly not a reservation.

## Evidence strength and limitations

Public fields are producer observations, not independently captured live output.
The imported CLI JSON is consistency-reviewed here; reviewer did not reopen its
private source stdout. Likewise normalized container ID/security/network metadata
was not re-derived from private captured metadata or queried from Docker.

Absent creation evidence per case, probe closure before launch, reexecuted
prerequisites, stopped stable identity and unchanged bundle bytes are enforced
by the pinned reviewed driver and its recorded success; they are not independent
before/after observations by this reviewer. Canonical nonmutation rests on
reviewed source, these oracles and fresh creation—not a global daemon trace.
The audit guard is not an OS/native-child sandbox.

The live JSON has no outer process `exit_code` field. Receipt-reported exit0 is
consistent with the pinned driver's final SystemExit success predicate; this
review did not independently observe an outer process return code.

## Review execution and handoff

**78 local public Git/JSON/source consistency assertions PASS, first attempt.**
Script: `final_public_review.py`; output: `final-public-consistency.json`.
Only local read-only Git subprocesses were used. No Docker/native-host check,
network/socket operation, private artifact/token/state input, actual qualification
replay, owner edit, desktop/browser action, or new agent. All reviewer writes
remain under `G:/NexusQualification/installation-preflight-independent-v1`.
Earlier source22/19/3 and recipe25 results and initial reviewer failures are
retained/reused, not rerun or combined into product-test credit.

No blocking public consistency defect found. This accepts the changed canonical
current-Compose prerequisite diagnosis/shared-launch evidence only. It is not
Nexus's first-ever prerequisite check, complete ordinary installation, protected
handoff, human acceptance or a live-service qualification.

Desktop/viewer holds, acquisition/publisher trust, native/full G00/G17, full
security/accessibility/human/live-service/Linux-server and install-to-browser-to-
service gates remain open. No settings/model/provider change was made.

**Publication remains pending:** parent must preserve this verdict/source pins,
commit the bounded receipt/evidence, verify exact feature-branch remote head and
all owner evidence/source blobs, and verify the separate main README-only index
change. This offline review made no network readback and does not certify G16.
No new lab/retry or live resource authority follows from this verdict.
