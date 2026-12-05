# DEP-REC-H — actual installed recovery CLI startup

Base `145778115ac5e207b8ec99d7f634066a5c2cb0b3`. Reuse repaired95-member
artifact302b52d1...; no rebuild, production change, old-lab operation or VPN.
Qualify installed bootstrap.main argument parsing/recreation/native locks and
unmodified aiohttp web.run_app real loopback startup. Not console-exe discovery,
ordinary installation, browser/GUI handoff or whole-product recovery acceptance.

## Frozen contract

One fresh G: source/destination and one child. Source is initialized/seeded by
canonical bootstrap and existing in-process API fixture helpers, then its native
lock is released before child startup. Source token was consumed by fixture login;
old-token replay is not a new proof about unconsumed source capabilities (covered
by the earlier installed component test). Source session was valid in its fixture.

Parent reserves one ephemeral127.0.0.1 port, closes that reservation, then supplies
that exact port to the child CLI. No fallback/retry on a bind race. Child calls
installed bootstrap.main with actual --recreate-from/--state-dir/--port arguments,
no web.run_app mock or application/endpoint override. Actual bind must originate
in pinned Python3.12 BaseEventLoop.create_server, exact numeric port, once.

Readiness observer forwards unchanged stdout into a private log and recognizes
only the exact normal CLI URL line. It observes the actual running loop and starts
one private stdin control thread. Parent's one fixed `stop` command schedules
aiohttp.GracefulExit on that loop; real web.run_app handles shutdown. No force kill,
OS-wide signal, test endpoint or modified production shutdown policy.

Exactly10 destination wire requests: health200, unauthenticated401, old source
session401, consumed old-token401, fresh login200, configuration/accounts/
inventory200, normal logout200, old new-session401. Numeric Host/Origin, no proxy,
redirect, cookies or automatic retry. Verify new capability differs/consumes,
matching identity/key/profile/ciphertext bytes, configuration JSON equal except
the intentional key path, changed revision digests, desired mixed two-of-three
membership, canonical account decryption, source bytes unchanged and target95
closure. Read fresh synthetic private token/state only as fixture owner; not
ordinary operator handoff.

Cleanup requires closed client/reservation, child exit0/fixed graceful stop,
actual loop closed/owned listener fileno−1/no pending tasks/control thread exited.
No successful claim from readiness text alone. On failure record atoms/unknowns,
attempt only fixed owned graceful shutdown, never force kill or repeat.

Raw-Git source helpers must be materialized before guard activation: accepted
environmentf3964892, Windows spawn matcher49ed3922 and current fixture1972f6ba.
Live phase has no Git/extra process. Scope guards allow only one reservation, one
known child command/environment, one production bind and ten own-port client
requests; Windows audit limitations remain, not an OS sandbox.

Preflight pure guard/observer controls and independent recipe review precede one
live attempt. Existing source37/independent8/installed2 remain closed. Independent
final evidence review, exact remote publication and README-only main index follow.
Keep native/full G00/G17, G12 unknown cost, ordinary/human/live-service gates open.

## Initial pre-run HOLD (no application execution)

Independent [recipe review](evidence/recovery-cli-http-v1/recipe-review-hold.md)
held recipe8b8b2975...: missing revision-digest assertions and incomplete
failure-path shutdown/liveness fact capture. Pure preflight13/5 passed but did not
close those obligations. Repair the evaluator only, retain all ten requests,
critical predicates and graceful-only stop. No live attempt occurred.

Recovered AGENTS/handoff/goal and compared current14577811 with old handoff82b429cf;
intervening source is preserved. Exact private directive30760 bytes and recovered
CALR_ROUTE/RVR_CALR originals were rehashed against the pinned recovery receipt;
no private source is published. Native/latest standalone-method authority remains
held. Actual substitute: bounded structured comparison, independent static
challenge, preflight and earliest-cause evaluator repair—not native certification.
Roles product/architecture/developer/process are parent single-agent; independent
review is separately attributed. Chosen frontier is actual CLI integration over
another build/component replay: it closes a missing installed seam with the
accepted artifact. Alternative ordinary installer work remains required but needs
its distinct wider host/handoff prerequisites; no claim of measured superiority.
No production delta, no repeated source37/independent8/installed2 cohorts.
Actual active/wait/provider/token/compute costs UNKNOWN; G12 remains held.

## Repaired recipe freeze

[Independent re-review](evidence/recovery-cli-http-v1/recipe-review-accepted.md)
**ACCEPT_SCOPED_RECIPE**, raw recipe SHA256
`1304e5bb4f4dc70a1eba2316a815567d04aef26f1cde1818a3155f2620ea988a`.
Final source/destination bytes now bind both API revision types to canonical
digests and explicitly require change. Cleanup records initial failure separately,
stop write/drain/closed stdin, bounded wait/exit/liveness, cleanup errors and child
public-facts availability on failure. No force termination or hidden replay.
Repaired preflight13 guard/5 observer/5 revision controls passed, no app/network;
18 repeated harness controls overlap the original population, not new product
cases. Five revision controls include four stale/unchanged rejection controls.
Single real startup/ten-request attempt remains NOT_RUN at this freeze.

Replay command (supported existing interpreter, no install/build):

```powershell
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B -P docs/web-control-centre/evidence/recovery-cli-http-v1/replay.py --run
```

Owned output root `G:/NexusQualification/recovery-cli-http-private-v1` must be
absent; script creates it exclusively. Read only `public-results.json` and
`child/public-facts.json` for publication. Raw logs, synthetic credentials, state
and tokens stay private and are retained, never copied into Git.

## First actual command: evaluator initialization HOLD

Frozen b568e5ee/recipe1304e5bb exited1 with no public stdout. Retained private
traceback identifies guard line109 during unittest.mock import, before fixture
seeding: unconditional `sys._getframe(1)` itself emits an audit event and recurses
before the event filter. Source/destination/child directories were never created;
zero child, listener or HTTP reached. Guard/public-result capture unavailable,
not guard[]. [Retained facts](evidence/recovery-cli-http-v1/attempt-v1-initialization-hold.json).
No Nexus defect or startup acceptance inferred. Private original root retained.

Correct the guard at its originating layer: filter unrelated events before frame
inspection, qualify the real installed audit hook (not only the pure predicate),
preserve every denied operation and all prior startup/state/cleanup oracles.
No authorization expansion, bypass, force termination or repeated unchanged attempt.
A fresh root and independent changed-recipe review are required before replay.

The actual-hook regression now passes: unrelated audit/frame/import traffic,
owned reservation bind/close, deliberate DNS/extra-bind rejection, actual Windows
event-loop creation/closure. [Hook atoms](evidence/recovery-cli-http-v1/hook-preflight-v3-results.json):
spawns0/binds1/connects0; the two expected blocked controls are retained explicitly,
not rewritten guard[]. No management app/child/HTTP. Filter runs before frame
inspection; restricted-event predicates and all ten-request oracles are unchanged.

Coordinator/process-engineer reassessment after the static pre-run hold and
initialization stop: pure predicates plus static review missed audit-hook
composition. Earliest cause is evaluator plumbing, not artifact/app behavior.
Select one actual-hook preflight rather than another build or broad source suite;
it directly reproduces and resolves the prerequisite without reopening closed
product tests. New owner output uses `recovery-cli-http-private-v2`, never adopts
or changes the first root. Independent changed-recipe review precedes execution.
No quantified savings, full process superiority or native-method claim.

[V3 independent static acceptance](evidence/recovery-cli-http-v1/recipe-review-v3-accepted.md)
freezes recipe SHA256
`19f90dd2de5d5635585d96624d9b14f81c9e493bf242bdfbebf7a13396d99a86`.
Earlier acceptance missed hook recursion; its limitation remains explicit.
One new command on fresh-v2 resources is authorized under the unchanged contract.
