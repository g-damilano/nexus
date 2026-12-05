# Independent static review: explicit-subnet startup recipe

**Verdict: ACCEPT_SCOPED_SUBNET_RECIPE**

Reviewed freeze: `9147b84731178f2b2b435e43b94c8e3c562f8fbf`.
Product-source checkpoint: `f287d88a2848b1ea112a8753182fa0d12a3bc1e0`.
Date: 2026-12-05. Independent reviewer, separate from implementation/preparation.
This is static recipe acceptance only: **no resource release or operation authority**.

## Verified public source custody

SHA-256 directly read from public files:

| Input | SHA-256 |
|---|---|
| New `compose-subnet-v1/replay.py` | `9f7c0924c05878c422eaf4df594081de8299782c677cfa83d9a288cf373fc355` |
| Frozen prior `compose-port-startup-v1/replay.py` | `10756860e76065be2507f61c2d551632da3a2fc2365600497eb529792b7d8f9c` |
| Frozen prior `fixture_lifecycle.ps1` | `dd76f585b3f5f1be334174759e747a7920ae1f3d70d0172f9ea214f97c4b37a2` |
| Public `preparation-results.json` | `93fd4c879fd327bb97a718ab4711798fb14c34febda07b06c3f2743b03b099a7` |
| Public `prepared-input-custody.json` | `0c3a845bd705917072675e4607f8b060d74b669dd033375ef1fb1602d35ce59e` |

All paths above are under `docs/web-control-centre/evidence/`.
Read-only Git resolves the full freeze/source identities. Diff from source checkpoint
to recipe freeze contains only the public wrapper, two public preparation records
and documentation append: no product/core/manager/application modification.

Independent LF-normalized public source hashes:

- Compose adapter: `f5e48b19c8e473cf2a019028dd56fa86565b594893d1eec4ae0fd5879331e8c6`
- Producer: `02105c7d93d84b39dfe4ecbda83647f9e9b6f2cd949c8f8992761464b15eb3f5`
- Canonical core: `8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023`
- Reused HTTP/reader source: `3e98f771670f619f12e8b3aa459ae5007b7d689a48582230d345be70e7e9faf1`

These match the raw-Git/reuse pins. LF normalization here is a public source
comparison, not modification of retained artifacts. Prior source review remains
applicable to the same adapter/producer content.

## Adaptation review

The wrapper checks both frozen old-source hashes before reconstruction.
`replace_once` requires exactly one occurrence, then replaces only once; the sole
two-occurrence helper-read replacement separately asserts count two. Source review
of all substitutions found no oracle deletion, generic function interception or
unbounded arbitrary replacement:

1. Helper's one fixed allowed root moves to
   `G:\NexusQualification\compose-port-startup-subnet-private-v1`.
   Python OUTPUT moves to the same root; BASE and two changed product pins update.
   Old roots are neither adopted nor rewritten.
2. Explicit producer keyword selects exactly `10.254.253.0/28`. Derived no-consent
   plan must report that subnet in addition to the unchanged image/port/URL checks.
3. Exact resource-create argv oracle adds only `--subnet`, selected CIDR for
   network, and nothing for volume. Original labels, nonce, final fresh name and
   one-create sequence are retained. This is stricter opt-in argv binding, not
   acceptance of arbitrary extra flags.
4. Helper verifies the derived adapter's exact SHA-256 before AST extraction.
   It requires a parse without errors and exactly one definition for each of only
   `Get-NexusComposeSubnet` and `Assert-NexusComposeSubnetBinding`.
   Neither adapter entrypoint nor its Docker/object/plan overrides is loaded.
   Canonical core remains separately hash-pinned and unchanged.
5. The canonical helper event sink is still initialized before preflight/Docker.
   Added pure guards run before positive Preflight returns; no new preflight
   daemon operation appears. Existing fixed-root/operation/core guards remain.
6. Original creation consent provenance must additionally name the exact subnet.
   Observed network is passed through the pure binding guard before any helper
   state transition, after fresh launch provenance and exact-context checks.
   Container/image/nonce/volume/network-ID/mount checks remain intact.
7. Public subnet-success label is added only at the final existing success update,
   after all required populations, identity, restart, persistence and final-stop
   oracles. It is not an earlier replacement success path.

The reported effective Python hash
`61c3fb00b963b95f10fdbf2aea33234b07e537333cffccae8db1eb543fe038c3`
and helper hash
`244142925e00e532a9f30546fd3ccebb684f9f8eb4ceb3226c1cb8a5444239d4`
are producer-attributed reconstruction/preparation facts. This reviewer did not
execute the reconstruction, binding-inspection mode, compile or native helper.
Static counted-substitution control flow and underlying exact sources were reviewed;
no independent dynamic binding-inspection result is claimed.

## Inherited security and failure policies

- The fixed nonroot reader is still selected from the exact pinned reused source.
  It runs only after fresh running observation, uses UID/GID10001, fixed seven
  paths, no-follow ancestor/file opens, bounded regular singly linked owned files,
  and before/after metadata checks. Auth verifier content is not read: only bounded
  metadata existence. No root/shell/stopped exec or generalized path parameter.
- Reader stdout remains on the parent memory-only secret branch, not stdout/stderr
  artifact logs or canonical native event logs. No token is passed as Docker argv;
  the fixed reader code is argv, not its secret result.
- The inherited 19 proof HTTP calls, four private reads, authentication rotation/
  consumption, mixed two-of-three desired membership, configuration/account
  decryption assertions, persistent-byte equality, response-secret exclusions and
  fixture Stop/Start/finalStop populations are unchanged.
- Stable identity comparison still includes full network IPAM and Options plus
  bridge/security/volume/container binding properties across restart. Initial
  subnet guard does not attest absence of IPRange/auxiliary/options; equality
  across restart is not proof those were initially absent. Prior limitation remains.
- Preparation and load preserve bundle/helper/recipe custody and exclusive
  one-attempt lock. Explicit run mode remains required; it is not self-authorizing.
  New root does not confer authority over old retained resources.
- Nonzero/uncertain initial launch leaves state uncertain/ID unset and suppresses
  parent cleanup. Uncertain child, observation or state transition does not trigger
  blind stop/retry. Safe HTTP-stage failure allows only reobserved exact-fixture
  guarded stop. Normal final disposition is stopped retained resources, not removal.
- Inherited native Docker-client timeout/termination remains distinct from known
  daemon completion. Parent audit hook is not OS-level child containment. No claim
  is made that parent counters measure child Docker calls or native health probes.

## Public preparation / historical outcome boundary

Public records report preparation-only PASS, four raw sources, real port derivation,
no-consent exit2, event-sink preflight, two cold denials, nine parent spawns,
connect0/blocked[], Docker0 and resource gate CLOSED. Source is consistent with
that scope. Private prepared files, actual subprocess results and no-consent plan
payload were not independently opened or replayed.

Prior normalized pool-exhaustion HOLD and independent blocked-evidence review were
read. Old attempt remains consumed, its volume retained; startup/auth/persistence
suffix was NOT_RUN. Nothing in the new wrapper erases that history or recycles its
attempt authority. The allocation facts are parent-attributed snapshots, not an
independent reservation or remote/future-route attestation.

## Decision and parent handoff

No concrete static blocker was found for this bounded adaptation. Before any actual
attempt, parent must verify fresh read-only allocation evidence, exact recipe/helper/
source/input pins and distinct fresh-resource scope, then record explicit release
for **one** attempt. Already-authorized reviewed subnet resolution does not require
another human consent request merely because this static review finished.
No automatic fallback, pool/backend change, restart, deletion, adoption or live VPN.
Any changed source/pin/substitution or uncertain outcome reopens affected review.

Only public source/receipt reads, read-only Git metadata and public hashing were
performed. Only this report was written in the reviewer's existing owned directory.
No new native tests, recipe execution, Docker, network, private artifact reads,
owner edits, publication, subagents or resource authorization occurred.
Private/native-method authority, G00/full G17, ordinary first access/installation,
full security/accessibility/human/live-service and whole-product gates remain open.
Preparation assertions are not independent execution credit. Active time/cost
UNKNOWN; no measured efficiency or native-method certification claimed.
