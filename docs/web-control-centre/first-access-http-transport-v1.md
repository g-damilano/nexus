# Actual HTTP health transport — narrow fixture qualification

2026-12-03. Owner base
`882ea6191f46c8b3c5323db7362f5285b45f0257`; production source remains exact d3.
**PASS_SCOPED:12/12 new actual HTTP fixture cases.** No production gap was
established by this cohort; no production fix, transport/auth policy or timeout
change was made. No Docker, token, login, browser, clipboard or old/parent lab
operation. All earlier cohorts/private actual-IO artifacts remain unchanged.

## Frozen-before-execution boundary

[`Exact source/prerequisite/case facts`](evidence/first-access-http-transport-v1/qualification.json).
Unexecuted tests were frozen before listener creation:
`G:/NexusQualification/first-access-http-private-v1/raw-http-source-v1`.
Selected10-file Git/raw-LF snapshot with both archive settings plus two test
overlays; not a full application tree. Parsed tests, compiled fixture, and real
Windows PowerShell5.1 interactive-STA/native prerequisites passed **without
opening a listener or making HTTP requests**, then the frozen harness ran once.
All native compile/temp/cache/results stay in the fresh G: child root.

This actual test is a separate explicitly authorized native PowerShell run, not
an offline-pytest guard bypass. No guard, global network permission, global proxy,
environment policy, service, firewall or infrastructure change was made.
The only server is an in-process TcpListener bound **exclusively to numeric
127.0.0.1:OS-unused-port**, excluding all protected lab ports. It was disposed.
No wildcard, DNS/remote service, application/Docker endpoint or new broker.

Helper SHA-256 remains
`1d86c49ea85bf3bd246cf4b0cf8fca30ba8d367fa9737c33e2549cd76abd8a2f`;
native remains
`190320706dd13fcb90d493a694ddf292f188ce7d3a57cc040651553b7982146e`.
The actual installed production worker health body hash is
`160cc6095479595af18a8e64d3669ec308cc59901394af18019b9b250f96a20d`.

## What actually executed

Use the exact factory/worker/GetBoot/health control flow in real MTA runspaces.
Test-local authority returns only the already-owned fixture URL and fixed
synthetic identity; observation supplies an exact synthetic running boot tuple.
An explicit Docker sentinel forbids accidental Docker calls. No new arbitrary
URL parameter or security relaxation was added to production.

Five real-call observing expressions replace only request creation,
GetResponse, stream Read, Abort and response Dispose. All call the actual .NET
primitive; original Proxy=null, redirect=false, timeouts, buffer cap, loop,
schema test, catch/finally and worker cancellation/presentation rules execute.
Original health body is captured/hashed before observation. Read hooks record
entry only, not response bytes; body content never enters recorded output.
Actual request/stream/socket closure is observed, not asserted from a mock.

The proxy control seeds **only that test request's** Proxy with the same owned
numeric server. Production sets it null before Send: direct request form,
zero absolute-URI proxy requests. No system/default proxy is changed.
Redirect Location points only to the fixture's own `/redirect-target`; zero
target requests proves redirect refusal without an external destination.

## New actual cohort

| Case | Result / actual observation |
|---|---|
| Valid health | Three actual health checks, verified URL; no browser invocation/private read |
| HTTP503 | Fixed unavailable, Abort, peer closure |
|302 redirect | Fixed unavailable, zero target requests |
| Oversize >2048 | Fixed unavailable, no body export |
| Malformed body/canary | Fixed unavailable, no canary in worker streams |
| Request-local proxy poisoning | Three seeds, three Proxy=null/direct sends, zero proxy requests |
| Header stall | Fixed unavailable after nominal header timeout;2.103s total |
| Body read stall | Fixed unavailable;0.264s total, response disposed |
| Cancel while awaiting headers | Actual request/server header wait proved; worker pending at cancellation;100ms own cancel delivered125ms; close/join1885ms |
| Cancel while blocked on second body Read | Server partial body + actual Read-entry proved; worker pending;10ms own cancel delivered28ms; close/join108ms |
| Header phase with500ms operation lease | Fixed cancelled; header call returns at its nominal bound;2.125s total |
| Body trickle with500ms operation lease | Bytes every40ms avoid the100ms per-read timeout; fixed cancelled at next check;0.625s total |

Total **16 actual HTTP requests,16 Abort calls,16 peer closures**, zero private
reads, proxy requests or redirect-target requests. Real response Dispose
observed for12 acquired responses. HTTP503 and three header-wait failures do
not assign a successful response to the production response variable, so their
explicit response-Dispose count is0; Abort/peer closure is proved there.
Do **not** infer that every exception-carried managed WebResponse was explicitly
disposed or that arbitrary managed-resource/OS nonreturn behavior was traced.

Header cancellation is responsive at the UI but **does not instantly interrupt
the synchronous GetResponse call**: source notices cancellation after that
call's nominal2000ms timeout. The observed1885ms join is inside the existing
3000ms custody budget; no hard500ms abort promise is made. The500ms test leases
use the existing factory duration input and do not change production's60s UI
timer,2000ms response/deadline,100ms body timeout or2049-byte buffer.

Both UI cancel cases use only owned Form/control timers, prove the awaited
HTTP phase **before** scheduling cancellation, and prove worker still pending
at delivery. No credit from cancelling merely during worker startup or after
completion. Controls end empty/remasked/disposed; worker cleanup confirmed,
no private result or late payload. All invalid/timeout/cancel cases fail before
the forbidden private-read seam. Positive controls use Browser verification
without opening a browser. No code/token is generated.

The once-run frozen cohort had no setup/product failure and no retry. The test
would retain its first failure/HOLD and stop rather than alter an oracle,
increase a timeout or modify source. No old12pipe/15/10/25/7GUI/worker9/native114/
full625/1194/full-suite replay, no existing lab inspection or state calls.
No other owner's changing Stage06 source/review was inspected.

## Evidence limits

Private source/prerequisite/results/log locators:
`G:/NexusQualification/first-access-http-private-v1`
(`http-source-manifest-private.json`, `prerequisites.json`, `http12-v1/result.json`).
Allowlisted public evidence contains codes/counts/timings/source hashes only,
not raw requests/responses/server logs. Owned response canaries are synthetic,
never credentials. This proves the named numeric-loopback/.NET current-host
transport behavior, not real Nexus identity, Docker/daemon faults, actual auth,
arbitrary OS stalls, remote exposure or universal cleanup timing.
Independent replay/human/browser/DPI/ordinary installation/native-method/
full-product/live/release acceptance remain separate. No push; parent owns
integration/index/publication/readback.

## Small normal-setup frontier proposal — not implementation

NO_CHANGE keeps the creator's expert CLI prerequisite, so it cannot close
ordinary setup. The smallest candidate is a user-launched graphical **Create
new local instance** action delivered in one origin-verified native bundle,
using existing WinForms/canonical assets and the same creator/core/schema.
Show qualified host/storage/image and exposure, generate fresh identity/
volume names, allow only consequential data/port choices, require explicit
creation consent and hand off to the same private first-access dialog. No new
broker/framework, implicit Docker/infrastructure start, defaults change or
alternate token/session path. Initially restrict this candidate to the qualified
G:-backed Windows/Docker target, not arbitrary storage/platforms. Do not install
it in a user's menu/desktop yet.

Prerequisites: signed/origin-authenticated immutable distribution (local MAC
does not authenticate a downloaded publisher), all helper/worker/assets bound,
qualified desktop/WSH/prerequisite failures, cancellation/partial-resource
custody, fresh-state/no-adoption and installed-entry end-to-end evidence.
Current033 remains pinned. Only after the parent's Stage06 final-image freeze,
a separately qualified **single-pin replacement** may bind an already-local
proven image (the parent-reported161f candidate only if frozen/qualified there)
to frozen package/assets; no generic allowlist/upgrader/build/
pull/release or old-authority migration.43-character entry, actual shipping/
installation and human acceptance remain unresolved even with that dialog.
