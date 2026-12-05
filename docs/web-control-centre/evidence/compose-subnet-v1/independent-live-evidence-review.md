# Independent final driver / public evidence review

**Verdict: ACCEPT_SCOPED_SUBNET_LIVE_EVIDENCE**

Reviewed success freeze: `74082374aa954fc3bce8a210d8af6c2c87f1eab9`.
Recorded release: `bb5d6f622dac9e8bdf58362ede818949c97ad583`.
Source: `f287d88a2848b1ea112a8753182fa0d12a3bc1e0`.
Accepted recipe freeze: `9147b84731178f2b2b435e43b94c8e3c562f8fbf`.
Date: 2026-12-05.

Acceptance covers consistency/custody of the producer's bounded success evidence
with the accepted driver. It is **not independent live observation**, exhaustive
security assurance, release publication or authority for another resource operation.

## Exact custody and prior-review applicability

Read-only Git resolves the complete identities above; worktree status is clean.
Diff from accepted recipe freeze to success freeze changes public documentation/
release/review/results only. Product scripts, wrapper and frozen old recipe/helper
are unchanged. Direct SHA-256 readback confirms:

| Public input | SHA-256 |
|---|---|
| Subnet wrapper | `9f7c0924c05878c422eaf4df594081de8299782c677cfa83d9a288cf373fc355` |
| Frozen old recipe | `10756860e76065be2507f61c2d551632da3a2fc2365600497eb529792b7d8f9c` |
| Frozen old helper | `dd76f585b3f5f1be334174759e747a7920ae1f3d70d0172f9ea214f97c4b37a2` |
| Live public results | `962c36cfbd691b1fab444e4fc5fd84967db9bb59eb85553b73580257c81eb35e` |
| Observed network public summary | `d87e4f4bbb145f2a7fcdec1cc6ef73dc1b73bdb799efba17f511f7805e1a71da` |
| Parent resource release | `95a34d68cd485e1f795cbfc99c5db53710992b2acefd9d16aef94cfccec3b782` |
| Allocation recheck | `24959ba24f0c673c2a2b5d1ace760e29899204d41df7e083456c34f141a4393e` |
| Prepared-input custody | `0c3a845bd705917072675e4607f8b060d74b669dd033375ef1fb1602d35ce59e` |
| Preparation results | `93fd4c879fd327bb97a718ab4711798fb14c34febda07b06c3f2743b03b099a7` |

Inputs are under `docs/web-control-centre/evidence/compose-subnet-v1/`, except
the two frozen sources under `compose-port-startup-v1/`.
Prepared custody/preparation hashes match this reviewer's earlier static review.
Exact wrapper/old-source equality preserves the earlier counted-substitution and
AST-only two-pure-function extraction review; there is no modified template or
new helper override to qualify.

Reported effective Python/helper hashes remain respectively
`61c3fb00b963b95f10fdbf2aea33234b07e537333cffccae8db1eb543fe038c3`
and `244142925e00e532a9f30546fd3ccebb684f9f8eb4ceb3226c1cb8a5444239d4`.
They agree across release and preparation records. Effective reconstruction was
not independently executed in either static review.

## Release, preparation and failure-history scope

The release record binds the accepted source/recipe/wrapper/effective hashes,
explicit `10.254.253.0/28`, port18898, one-attempt limit and existing express
user authority. Public allocation recheck reports the same32 networks/30 IPv4
allocations/27 routes/seven address networks, no overlap, default fallback exclusion
and zero mutations. This is producer-attributed snapshot evidence, not an
independent inventory or reservation. No renewed human approval is inferred needed.

Preparation records remain preparation-only: real derivation, no-consent exit2,
positive event-sink preflight, two cold denials and resource gate CLOSED. The later
explicit parent release is separate; preparation is not relabeled resource consent.
New root/namespace and exclusive attempt-lock policy remain as accepted.

Old pool-exhaustion HOLD, consumed attempt and retained-volume history remain
unchanged. No old failure is erased or relabeled PASS. Preservation of actual
private resources and absence of unrecorded operations are producer assertions,
not independently observed daemon facts.

## Driver / result correspondence

The final PASS update remains after the critical conjunctions, with exceptions
retaining HOLD unless the success path reaches completion.

- The 19 recorded HTTP entries match driver order and expected statuses:
  initial health200, unauthenticated401, login200, three profile201, inventory/
  account revision/save/service/configuration/account/inventory200; after restart,
  old-session401, old-token401, fresh-login200, configuration/accounts/inventory200.
  HTTP status alone does not prove payload semantics: the pinned reused methods
  separately require inventory/account/service population, exact mixed membership,
  desired revision1 and no applied runtime revision, plus safe API equality.
- Four private reads match initial token, post-save persistent snapshot, post-restart
  snapshot and final consumed-token snapshot. The unchanged running-only fixed
  nonroot seven-path reader and bounded metadata-only auth-verifier existence
  check remain. Secret pipe results are not persisted by the driver's secret
  stdout/stderr branch. No generalized shell/root/file-reader authority is added.
- Persistent equality covers six critical files (identity/key/config/three profiles)
  and ciphertext population/values. Account GET semantic checks require configured
  selected members through the existing decryption path. Distinct restart token,
  old session/token rejection, fresh token consumption and API secret exclusion
  remain required, not inferred from statuses alone.
- Fresh resource argv equality requires exactly the recorded image label/session
  nonce/name, with only network receiving `--subnet 10.254.253.0/28`.
  Actual Compose create oracle retains no-build/pull-never/no-recreate and derived
  file/project binding. Launch starts the exact ID; helper provenance requires the
  original creation consent plan's explicit subnet.
- Helper actual-network binding is required before its state operations. It retains
  source/parse/function-count guards, exact local context, ID/image/nonce/mount/
  network-ID ownership checks and canonical event-sink initialization.
- Fixture operations list has five Observe calls plus Stop/Start/Stop: eight helper
  invocations, exactly three fixture state calls. Initial launch Start plus helper
  Start gives two Starts; helper Stops give two Stops. Final Stop and subsequent
  false-running metadata snapshot precede final PASS.
- Parent spawn35 is consistent with two initial launch/context children, eight
  helper children, four reader children and seven three-object metadata snapshots
  (21 children). Parent connect19 matches the proof HTTP population. These are not
  child Docker/health counts, an OS sandbox, or independent proof that no other
  host activity occurred. Empty blocked[] is not a stronger containment claim.
- Stable projection still compares container configuration/security/mounts,
  persistent volume identity and network IPAM/options across lifecycle; lease
  lifecycle fields are intentionally excluded. Bundle byte equality remains.
  Adapter auth/persistence flags correctly stay false; qualification assertions
  do not manufacture product authority or rewrite adapter results.

No concrete contradiction was found between the exact public output, these source
oracles and the appended receipt. Exit0, actual private provenance/payload checks,
exact final ID/nonrunning state and resource retention are producer-reported
execution facts consistent with the driver, not independently replayed facts.

## Network summary and claim ceiling

The public final summary reports subnet10.254.253.0/28, gateway10.254.253.1,
IPv6false and no attached containers. It reports IPRange, auxiliary reservations
and IPAM options absent, but bridge options explicitly **not empty**:
`com.docker.network.enable_ipv4="true"` and
`com.docker.network.enable_ipv6="false"`.

This is attributed to parsing already recorded final metadata, not a fresh Docker
call. That derivation and raw metadata were not independently read. It is compatible
with the narrow subnet guard, whose intentional unchecked-field characterization
remains preserved. Full stable IPAM/options equality across restart is a separate
driver oracle, not proof of complete initial network safety or daemon attestation.

Only the existing EF93 image and bounded isolated management/auth/persistence/
restart journey are supported by this evidence. No newer95-member artifact,
publisher trust, normal protected first-access handoff, live VPN/routing, general
ownership/adoption or whole-product acceptance follows. API scope excludes VPN
actions/probes/runtime application; desired configuration is not applied service.
Source has no new image build/pull, restart/pool rewrite, deletion/prune or old-lab
operation. Actual absence of unlogged host/child operations is not independently
attested by this public review.

## Final handoff

No additional build/replay/lab is requested. Parent may serially integrate this
scoped review/frontier and perform its authorized exact feature-blob publication/
documentation-only default-branch index update; none was performed here.
No resource authority is renewed by this report.

This pass used only public reads, read-only Git metadata/diffs and public hashing.
Only `FINAL-REVIEW.md` was written in the reviewer's existing owned directory.
No native/helper/application execution, Docker/network/private reads, owner edits,
subagents or push occurred. Prior native execution belongs to the earlier separate
source review, not this final-review denominator.

Independent closure: public driver/evidence consistency and custody review only.
Native/full G00/G17, G12 actual comparative cost, installation/first-access/trust,
full security/accessibility/human/end-to-end/live-service gates remain open.
Active reviewer time/provider cost UNKNOWN; no efficiency or methodology
certification claim.
