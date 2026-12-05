# Independent final driver/evidence review — DEP-REC-H

Verdict: **ACCEPT_SCOPED_INSTALLED_STARTUP_EVIDENCE**

The frozen driver and committed public producer facts support the bounded actual
installed recovery CLI/loopback-startup qualification. No critical concrete
evidence blocker was found. This is **independent review of producer execution**,
not an independent live replay, private-artifact inspection or whole-product
acceptance.

## Immutable binding and independently checked custody

- Evidence HEAD: `8aac2a915e8e7a327b4997a68c06a0a191b0f816`.
- Execution freeze: `f85b5b0bf08651dca95688d3bb46021000971899`.
- Recipe actual-byte SHA-256:
  `19f90dd2de5d5635585d96624d9b14f81c9e493bf242bdfbebf7a13396d99a86`.
  It matches the v3 independent static acceptance; Git diff confirms no recipe
  change between execution freeze and evidence HEAD.
- Parent public facts SHA-256:
  `5e3c9497a1ee864065a16d5d7619cad8dc8ec0409c47d0310250a126d3190c56`.
- Standalone child facts SHA-256:
  `b8d989cff8b31fa74aabab06d98d1c783d4f706163ea2a103d6a1f1eba204a42`.
- File hashes were independently computed. Raw `git hash-object --no-filters`
  matches the committed `ls-tree` blob for all five files in the accompanying
  manifest. The standalone child object equals the parent's embedded child.
- Complete Git name-status comparison from original base
  `145778115ac5e207b8ec99d7f634066a5c2cb0b3` to evidence HEAD contains only twelve
  documentation/evidence additions. No tracked production source, tests, package
  definition or historical mirror changed in this increment.

## Driver-to-facts correspondence

| Obligation | Reviewed driver and matching producer evidence |
|---|---|
| Real installed path | Exact target/import and dependency checks; child invokes `bootstrap.main` with recreation/state/port arguments, without startup patching. Public canonical bootstrap uses native locks, preparation and real `web.run_app`. |
| Stopped source/fresh destination | Parent seeds canonical source under its lock, snapshots final bytes, exits lock before child; fresh create-only output namespace. Source lock release and reservation-before-spawn facts are true. |
| Actual loopback journey | Ten explicit literal-loopback aiohttp calls; numeric Host/Origin, no inherited proxy, cookies, redirect or automatic retry. Exact ordered statuses below match committed facts. Fixture seeding is in-process and counted separately. |
| Authentication | Unauthenticated, old source session and consumed source token rejected; fresh distinct token login succeeds and removes capability files; new session/CSRF differ; logout succeeds and session replay fails. This is not a new unused-source-token proof. |
| Data and revisions | Exact identity/key/three-profile bytes and ciphertext preserved; complete configuration document equals source after only intentional key-path normalization. API configuration and account digests bind destination bytes/canonical section and differ from final source. |
| Canonical decryption | Nonempty managed account response requires canonical AccountStore.snapshot decryption in unchanged server/accounts source. This asserts decryption success, not HTTP plaintext export or a new exact-plaintext comparison. |
| Desired/runtime boundary | Mixed `North:alpha`/`South:beta` membership, desired revision1, no recorded applied revision, runtime_applied false, three inventory endpoints and live_verification not_run are checked. No VPN/service operation is qualified. |
| Graceful owned shutdown | Parent stop-write/drain/stdin-closing, client/reservation closure, child exit0/exited, no cleanup errors and no original failure. Child bootstrap0, ready/fixed-stop observed, control thread exited, loop/listener closed and no pending tasks. Source bytes rechecked after shutdown. |
| Artifact closure | Producer compares exact95 target/custody and pinned wheel before execution and again after completion. Reported source518760cb and wheel302b52d1 match public installed-v2 custody. No rebuild or install is in the driver. |

Ordered destination HTTP statuses:
`health200`, `unauthenticated401`, `old_source_session401`,
`consumed_source_token401`, `fresh_login200`, `configuration200`, `accounts200`,
`inventory200`, `logout200`, `old_new_session401`.
These are ten assertions in one integration journey, not ten new unit tests.

Parent facts report PASS_SCOPED/complete; its frozen return logic maps that to
exit0, consistent with the producer's documented command outcome. Child facts
report PASS_SCOPED/bootstrap0 and match the parent embedding.

## Guard interpretation and evidence limits

Parent counters are spawns1/binds1/connects0/blocked[]; child counters are
spawns0/binds1/connects0/blocked[]. Windows Proactor connections are not fully
represented by socket.connect audits. Zero counted connects does **not** mean
zero network traffic or prove OS-wide egress isolation. The ten returned HTTP
responses and literal-loopback driver establish the scoped wire journey.
These guards are process-local restrictions, not an OS sandbox.

Private wheel/target bytes, source/destination state, credentials, logs, execution
stdout provenance and OS resources were not independently inspected. Their
preservation/closure is accepted as producer-executed assertion evidence bound to
the reviewed driver, not recast as independent direct observation. Public hashes
establish committed-byte identity, not independent private-to-public copy custody.
No raw HTTP bodies, live port value or private bytes are required or published.

## Retained failures and documentation correspondence

Public documentation presents the initial static HOLD, H1/H2 repair, actual first
command initialization failure, hook repair/preflight, v3 acceptance and fresh-v2
result in chronological sections. The historical private-v1 command/root section
is not the fresh-v2 result; subsequent text explicitly identifies the fresh-v2
namespace. Scope qualifications and Windows audit caveat agree with this review.

Git comparison from `c63b521f` to evidence HEAD shows the original initialization
HOLD and initial static HOLD/ACCEPT records unchanged. The initial actual attempt
remains exit1 before child/listener/HTTP, with guard output unavailable rather
than guard[]. Prior static acceptance missed the recursive audit-hook bug; no
startup/product acceptance is retroactively attributed to that attempt.

## Disposition and remaining gates

This review closes only the independent final driver/evidence-review obligation
for the bounded installed `--recreate-from` CLI startup journey. It adds no live
test population and does not rerun source37/independent8/installed2.

Remote publication/readback and README-only default-branch indexing remain owner
actions, not verified here. Console executable discovery, normal installation,
protected ordinary-operator/browser handoff, Docker recovery, atomic/fault
recovery, full UX/accessibility/security, human acceptance and live service remain
separate. Native/full G00/G17 and G12 actual-cost evidence remain held/unknown.
No native-method certification, full delivery or measured-efficiency claim.

Only public source/Git and public JSON parsing/hashing were used. No Nexus import,
test execution, native operation, HTTP/server, private read, owner edit, push,
subagent or second live replay occurred. Review outputs are confined to this
external packet; prior review files remain intact.
