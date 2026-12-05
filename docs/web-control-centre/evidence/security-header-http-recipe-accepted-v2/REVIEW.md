# SEC-H-HTTP cleanup re-review

**ACCEPT_SCOPED_RECIPE** at `1a2a7715ff372e7d4be9479014c4fe3fb9d2df48`.
Accepted driver SHA256:
`0a5a69c3b1d1a593303b22da69808547a49b7692e7f0073e16273b1c757becfd`.
This supersedes recipe acceptance eligibility only; the original HOLD and all
prior failed/UNKNOWN prefixes remain historical evidence.

## Findings resolved

- **CLEANUP-RAW:** nested finally always attempts explicit socket close after
  writer close/wait failure. `setblocking(False)` is now inside the protected
  try, so its failure also reaches socket cleanup.
- **CLEANUP-JOURNEY:** nested finally attempts runner cleanup despite client-close
  failure, and listener cleanup despite either earlier failure. Measurements use
  actual resource properties in finally, not unconditional success assignments.
  Listener closure by runner is observed before defensive close; explicit-close
  success cannot compensate for a false runner-closure fact.
- Cleanup exceptions are not suppressed. Failed cleanup prevents the normal
  post-journey success conjunction. All five cleanup facts remain mandatory.

`static-results.json` records compile success and an exact full-driver AST
comparison against a1fc3bc6 after removing ONLY the two reviewed finalbody blocks
and the moved `sock.setblocking(False)` expression. Everything else is equal:
guard32, exact request counts, status/body/protocol/header checks, token/session/
secret/state assertions, scope, paths, fixture, import custody and source pins.
Server raw SHA remains `cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f`.
The prior review's unchanged scope/protocol/state controls are carried, not rerun.

## Independent affected execution

Command from fresh reviewer G: directory:

`F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/integrate-ux-docker-v1/docs/web-control-centre/evidence/security-header-http-v1/cleanup-preflight.py`

**PASS_CLEANUP_PREFLIGHT, six controls, exit0** (`cleanup-results.json`).
The source-pinned preflight extracts the exact current cleanup AST bodies, not
reimplemented production cleanup, and executes them with fake resources:

| Controls | Observed |
|---|---|
| Raw normal / writer-close error / writer-wait error | Explicit fake socket closes in all three; failure exceptions propagate. |
| Journey normal / client-close error / runner-cleanup error | Both client/runner cleanup attempts occur in order; fake listener closes; error cases propagate and retain false cleanup facts. |

Preflight SHA256:
`a6d023d8b2b202f4c2924778b91430b7b85653acdade5bcd2e37326cd958481b`.
No Nexus imports or actual application network resources. Windows asyncio's
internal wakeup infrastructure is not application traffic or zero-OS-socket proof.
These fake branch controls do **not** prove native OS fault recovery or actual
live cleanup. No replay.py execution, HTTP/server, private target/state/key/log
inspection, package rebuild/install or additional source/installed cohorts.

## Bounded disposition

The two identified static blockers are closed for this exact recipe. Recommend
releasing the parent's **one fresh v3 attempt** with the accepted SHA above under
existing user authority, retaining all fresh-root, target94/wheel, guard,
actual32-request, state/secret and five-cleanup gates. Stop and preserve atoms on
any new critical failure; no blind retry or automatic oracle repair. Review
actual evidence separately afterward; this is not a live PASS.

Original first-run Host UNKNOWN, v2 Host400 and v2 Origin UNKNOWN are unchanged.
The earlier HOLD packet SHA
`bc709bb0cfb5fca7e8980e352889b9e2a511d2cb30ea1ff955c8a037741f7e9e`
remains valid historical evidence for invalidated driver0448.
Pinned private authority is carried, not independently re-recovered; native
G00/G17, G12 cost, ordinary handoff/browser/human/live/full-security holds remain
separate. Actual time/cost/throughput benefit UNKNOWN.

Only this reviewer's v2 directory was written. No owner/canonical/index/main/
push/global-config changes. Parent still owes actual journey output plus the
Git checkpoint and exact remote readback before final journey closure.
