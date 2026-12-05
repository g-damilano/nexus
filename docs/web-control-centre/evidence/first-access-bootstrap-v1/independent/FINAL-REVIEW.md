# Independent final bootstrap containment evidence review

Decision: **ACCEPT_SCOPED_BOOTSTRAP_CONTAINMENT_EVIDENCE**

Static evidence acceptance only. No tests or replay were rerun; no private stdout/stderr, runtime, keys, Docker, COM, network or desktop were accessed. Only this external review file was written.

## Custody and consistency

Offline read-only checks confirmed:

- Repository `entry-results.json` is byte-identical to `G:/NexusQualification/first-access-bootstrap-v1/entries-v2/public-results.json`; SHA-256 `4d300676239c27eb96b370d743af89a43eeba057c5fcfb1b09ff06da654e78f9`.
- Executable recipe bytes still match the independently approved repaired recipe SHA-256 `847066a66dcbcacf0509aa3489fd9c350c133e0ef704543e9b876882feb57d8e`.
- Creator and manager still match both reviewed source pins.
- Preserved initial recipe hash matches the normalized initial failure record.
- Repository copies of `REVIEW.md` and `RECIPE-REVIEW.md` exactly match this reviewer's originals.

The result matrix is exactly two baseline controlled-throwing-manager cases and eight candidate cases (missing manager, missing core, throwing manager, malformed core; check and approve each). All ten record exit 1 and absent requested paths. Both baseline rows record raw disclosure reproduced. Every candidate row records the fixed bootstrap code, empty stderr and absent canary. Aggregate counts are 2/8, parent PowerShell children 10, source bytes unchanged, status `PASS_SCOPED_BOOTSTRAP_FAILURE_CONTAINMENT`.

The approved recipe asserts exact candidate JSON keys, BLOCKED outcome, bootstrap phase, exit code 1 and four false flags before appending a successful case. Those individual fields are not separately copied into the public rows: their qualification rests on the unchanged recipe's assertions and completed result, not an independent raw-output inspection by this reviewer. Likewise full baseline canary/empty stdout are recipe assertions behind the normalized baseline rows. Producer reports repaired-run exit 0; no separate process-exit artifact was inspected here.

## Interpretation

Accept the bounded actual negative-entry qualification reported by this result at the reviewed source identities. The earlier one-child baseline observer failure remains explicit in the receipt and preserved artifacts, with zero candidate cases; it is not added to successful coverage. The two-binding fixture repair did not weaken candidate oracles.

The receipt correctly distinguishes source/native contract populations (reported baseline/candidate 25 each and native 23 with synthetic seams) from positive installed creation. Those populations were not rerun or independently revalidated here. Previously qualified capsule/image evidence is not a new successful creation replay at the changed creator hash.

The prior source review remains applicable: only bootstrap load placement and its immediate fixed-error catch changed; captured intent and subsequent successful-flow body remain intact. This does not independently prove every successful runtime behavior.

No fixture supplies a usable manager/core pair. The inspected failure paths do not reach Docker, authority/key creation, token, COM, desktop, browser or VPN operations. This is source-grounded bounded scope, not an OS-wide execution trace or sandbox. The receipt explicitly excludes arbitrary malicious dependency output/mutation, publisher authenticity and rollback guarantees.

No weakened oracle or whole-product acceptance claim was found. Desktop/viewer holds, publisher trust, native G00/G17, human, ordinary installation, installed positive replay, integrated security/accessibility/end-to-end and live-operation gates remain unchanged.

Exact feature publication and README-only main index readback remain the producing owner's responsibility and are not established by this decision. This reviewer performed no commits or publication. Active time, tokens and monetary cost were not measured; no efficiency or convergence claim.
