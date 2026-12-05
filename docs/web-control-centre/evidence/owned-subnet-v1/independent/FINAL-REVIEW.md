# Independent final owned-subnet evidence review

**Verdict: ACCEPT_SCOPED_FRESH95_OWNERSHIP_EVIDENCE**

Date: 2026-12-05. Scope: static consistency/custody review of public source, accepted recipe, sanitized results and receipt. No runtime replay, Docker/HTTP/network request, or access to actual private manifests, events, ownership keys or application tokens. This is evidence acceptance within the stated scope, not an independent live observation or native-method certification.

## Custody verified

All four production files still match their previously accepted hashes and `live-pins.json`. Recipe is unchanged from the independently accepted version:

| Public artifact | SHA-256 |
|---|---|
| `live.ps1` | `9f48d6ce64db5147213631b0adf59f4d11a473c29b71519d42e0de692b4f728c` |
| `live-pins.json` | `0b1dee66c9ec6beb4980bf856d46ad1fc990a9f2f1fc7f47f6a3b363482e6d96` |
| `live-results.json` | `353f5f42280a47144b0c4b8b34c09a83c4c736e2343beed171932cd1cd15716d` |
| `event-check-results.json` | `630f8ad9b8049bc35822bd5d319d2659c31726730bed946ea83aa8bd496f9159` |
| `source-results.json` | `838efaf89c09a2eb441bf367706fb1885166da23238a567349b9965f8c0ef575` |

Artifact paths above are under `docs/web-control-centre/evidence/owned-subnet-v1/`.

Receipt `docs/web-control-centre/owned-subnet-v1.md` reviewed at SHA-256 `766b96ea320bea4ef297f276bbf330d52e6beee614044409642daea320bf52d25`.

Both public copies under `independent/` are byte-identical to this reviewer's original `REVIEW.md` and `RECIPE-REVIEW.md`; the initial HOLD and its repaired-recipe acceptance remain preserved.

## Reconciliation

- Public live result reports `PASS_SCOPED_FRESH95_OWNERSHIP`, complete phase, exact95 image and `10.254.253.48/28`, ownership issued, authenticated manifest/schema/provenance verified, actual network binding verified, health true, protected status401, final stopped true, one Start/one Stop and retained resources. These fields agree with the accepted recipe's success path and receipt.
- Preallocation counts agree: 35 Docker networks, 33 allocations, 26 nondefault IPv4 routes and 7 IPv4 addresses, with no overlap. Both recipe/result and receipt explicitly deny reservation semantics.
- Accepted recipe reuses actual canonical ownership signing/readback and source/host/storage checks; it observes network binding, performs the exact unauthenticated loopback GET without redirects/body retrieval, then requires canonical Stop to return stopped with one state call. A subsequent authenticated read and binding observation precede the final source rehash and PASS.
- Sanitized creation-event summary reports one volume/network/container create and one Start, with exact subnet consent/arguments and no exec/cp/run/prune/rm in those creation events. Its `container_stop: 0` is explicitly creation-log-only; it does not contradict the live result's canonical owned Stop. This reviewer did not inspect or independently parse private events.
- Token/desktop/login zeros are source-grounded scope/result declarations, not OS-wide instrumentation. The recipe does not load the first-access helper/creator, issue a capsule/shortcut, access an application token, log in, invoke the viewer or start a VPN service. Existing ownership HMAC-key use is distinct from application-token or first-access private-reader execution.
- Source-results and receipt agree on Python populations: baseline71/0.87s, initial candidate71/1.00s, corrected candidate71/0.79s, and separate baseline5 plus candidate5 ownership contracts/0.15s; guard arrays empty. These remain producer test evidence, not new independent replays.
- Published owned and Compose result populations are 41 and 35. Core result declares `outcome: PASS`, `cases: 70`; source-results separately reports the 44 legacy owned controls. The receipt preserves mocked-external-seam limits, the 23-case overlap within owned41, and independent41/35 as replays rather than additional unique cases.
- Initial misplaced-return source/failure evidence and the recipe's pre-execution findings remain retained. No claim that Python source-only tests caught that native failure, no oracle weakening, and no repeat live attempt is inferred.

No material inconsistency found. The reported one-time execution and exit0 are operator/producer execution evidence; the public JSON is not a cryptographically independent runtime trace. Current live state, private authority bytes and global absence of unrelated activity were deliberately not re-observed.

## Accepted outcome and remaining holds

Accepted evidence closes the bounded **fresh exact95 management ownership issuance/readback, explicit network binding, protected401 and canonical owned Stop** obligation, subject to the supplied execution provenance. It does not close first-access capsule issuance, protected browser handoff, desktop/viewer gates, application-token/login work, live VPN, ordinary installation, release trust, Linux-server deployment, comprehensive security/accessibility/human acceptance, native-method/G00 or integrated G17.

The consumed root `G:/NexusQualification/owned-subnet-v1/live` must not be rerun, adopted or cleaned up under this review. Retain resources and private evidence. No further runtime work is requested or authorized here.

Publication/readback remains pending: preserve accepted source/tests/public evidence and reviews on the authorized feature branch, then perform the authorized README-only main index update and exact remote readback. Publication must not include private authority, keys, tokens, raw events or host identifiers, and must not merge runtime changes into main. This reviewer performed no publication or source edits.
