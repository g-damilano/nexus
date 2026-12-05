# Windows artifact-revision compatibility — integration receipt

## Scope and immutable inputs

Producer: `work/windows-update-rollback-v1` at
`aa25d74b56037834e982964bc029425a0d58676a`, based on
`b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3`.
[Contract](windows-update-rollback-contract-v1.md) and
[append-only producer receipt](windows-update-rollback-receipt-v1.md).
One shared A→B→A journey qualifies two hash-pinned installed artifact revisions.
Both declare package version `0.1.0`; no released-semver, installer, migration,
atomic update/rollback or backup-restore claim.

Producer facts: 28 HTTP assertions across three clean process lives; one canonical
seed, mixed two-of-three endpoint selection and two encrypted accounts. Critical
state/key/profile/ciphertext bytes and managed decryption survive both cuts.
Old sessions/tokens are rejected and fresh login works at each cut. Protected
six-file critical backup remains unchanged; no restore performed. All three
children exited zero, clients/listeners closed and native locks released.
These are producer observations, not an independent host replay.

## Failures and prerequisite evidence

The original raw-helper CRLF custody failure, metadata LF-only false rejection
and native-probe helper-namespace lookup failure remain in their original
commits/results. All stopped before any server/state/backup activity. Corrections
were limited to exact Git-byte materialization, standards-based exact-single-
version header parsing and the accepted helper namespace initialization.
No hash weakening, product changes, permission bypass or acceptance relaxation.

Distinct populations: role13 controls; metadata14 controls; native8 projection
controls plus actual nonsecret file/directory protection; artifact94-member
pair/entry5 closure; actual28 HTTP assertions. They are not summed as product
tests. Unchanged prior LOG/restart/source populations were carried, not repeated.
Full artifact identity remains checked inside each actual process.

## Authority and execution approach

Coordinator recovered AGENTS, handoff, goal, approach validation and the pinned
private directive (SHA256 `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`).
Exact recovered CALR_ROUTE/RVR_CALR original bytes also match the authority receipt;
private sources are not published. Latest/full native authority remains held.
Substitute is bounded structured source/evidence review with non-compensatory
gates and earliest-cause repair, not full native-method execution/certification.

Selected shared compatibility journey over duplicate forward/reverse labs:
one state and backup expose both cuts without duplicated setup. Two prerequisite
representation holds prompted coordinator review before costly execution.
Unproven native reader was then preflighted on nonsecret fixtures. Docker source
work proceeded independently; shared live-host work remained serialized.
No measured efficiency/dominance claim: active time, tokens, provider and compute
cost remain UNKNOWN; G12 comparative-cost evidence remains HOLD.

## Acceptance and publication

Independent driver/evidence review: **ACCEPT_SCOPED**, in
[review](evidence/windows-update-rollback-independent-v1/REVIEW.md).
Packet SHA256 `bfa74647f9372e507fd257b97214be435054b0dbac9fdd14e26bd4c25b9fa307`;
26 manifest inputs verified before extraction. Reviewer independently verified
source94/mirror94, tests173 and scripts67 unchanged, historical evidence
preservation and source-bound literal/AST/cut/backup/cleanup correspondence.
No independent triplet replay requested or claimed. Failure recovery/hangs and
restore remain unqualified; the successful journey is not a generic guarantee.
G16 requires
owner/feature exact remote readback and README-only default-branch discovery.
Whole-product G00/G17, ordinary installation/handoff, trust/acquisition,
fault recovery, platform support, security/accessibility/human/live acceptance
remain separate; no runtime main merge, release or VPN operation.

### Exact remote custody completed

Published feature/integration checkpoint
`091780cc075f9cc48449c7463ef98e4285e6ce51`, owner checkpoint `aa25d74b...`.
Readback verified 133 changed-path records and 96 unique exact Git blobs,
including retained failure history and independent review.
Default-branch `9e3d729d193864bfdf014122e2bacf773a125b58` changes README only;
exact README bytes and branch heads rechecked. This closes publication custody
for the declared increment, not execution/native/full-product G17.
