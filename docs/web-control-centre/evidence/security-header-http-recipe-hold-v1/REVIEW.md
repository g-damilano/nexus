# SEC-H-HTTP v3 independent recipe review

**HOLD_RECIPE — do not execute the third fresh journey yet.**

Reviewed checkpoint `a1fc3bc62abb962b9e7133aad6079158e1e5d84d`;
recipe `docs/web-control-centre/evidence/security-header-http-v1/replay.py`,
raw SHA256 `0448dc3e7b272a7b6265d95a89cf18db25a31f2158624a67b164317f95de0084`.

## Critical originating-layer finding: exception-safe cleanup

1. **CLEANUP-RAW, lines339–343:** `writer.close(); await
   asyncio.wait_for(writer.wait_closed(), 5)` precedes `sock.close()` in the same
   finally block. A close timeout/error skips the explicit socket close.
2. **CLEANUP-JOURNEY, lines451–462:** three sequential cleanup branches have no
   enclosing nested-finally protection. If `client.close()` raises, neither
   `runner.cleanup()` nor the exact listener close is attempted. If
   `runner.cleanup()` raises, listener close is skipped.

These are source-grounded exceptional control-flow witnesses, not observations
of a resource leak in prior runs. They undermine mandatory cleanup on a failed
attempt precisely when a new live qualifier is stopped. Prior five-true cleanup
results prove the earlier paths only, not these exception paths. Existing LOG-H
and restart helper recipes use nested-finally protection for the outer resources.
Process exit must not substitute for the required cleanup ownership evidence.

**Permitted fix scope for coordinator:** recipe-only nested-finally cleanup:
always attempt raw socket close despite writer-close failure, always attempt
runner cleanup and exact listener close despite earlier cleanup failure.
Preserve/rethrow the failure; retain all five cleanup checks, actual
listener-closed-by-runner observation before defensive close, fresh-root,
guard/state/status/secret/oracle assertions and original evidence. No production
repair, retry, rebuild or new authority is indicated. Re-pin and independently
review that narrow change before releasing one fresh attempt. Reviewer made no
repair and started no resources.

## Other inspected controls

- Full recipe parses/compiles without execution; helper hashes verified directly
  from pinned Git. Server remains exact SEC-H874a bytes. Public installed custody
  and prior independent94 map remain reusable; no private target inspection.
- Raw sender now covers all10 negative requests, avoiding both observed client
  normalization layers. Serializer requires exactly two selected security
  fields, exact Host cardinality, other protected fields <=1, fixed POST paths,
  ASCII and no CR/LF. Fixed caller bodies are bounded synthetic JSON.
- Raw read has a five-second operation deadline, bounded head/body,
  actual400/HTTP1.0-or1.1, one numeric Content-Length <=16KiB and no TE. Safe
  protocol/status/head-length atoms precede protocol assertions. Middleware
  exact-message/no-store/CSP checks apply to eight non-Host cases; Host parser
  rejection is separately classified. No retroactive Host/Origin acceptance.
- Request arithmetic is exactly32: 2 +5 +1 +6 +3 +10 +3 +2.
  Twenty-two ordinary requests retain pinned aiohttp, exact numeric loopback,
  no proxy/cookies/redirect/retry. Guard modification is solely8-to32 count
  binding; ConnectEx visibility remains limited, not an OS sandbox.
- Default create_app, canonical native lock-before-prepare, fresh G: fixture,
  pre-import private logging, three canonical profile uploads, encrypted account
  save, mixed two-member desired service and snapshot field names align with
  source. AccountStore.snapshot performs decryption before safe projection.
  Six private byte comparisons stay in memory; no engine control/plan/action.
- Post-success import ownership, target94 closure, guard[], one bind and all
  five cleanup facts remain required. HOLD is the cleanup failure-path issue,
  not a claimed product defect or a prediction of a normal-path status failure.

## Evidence and limits

Read immutable public initial/ClientRequest/protocol/raw-matrix preflights and
both live prefixes. First live Host remains UNKNOWN; v2 Host HTTP1.0/400 is
confirmed, v2 Origin remains UNKNOWN. Neither suffix is backfilled.
`results.json` pins these inputs and contains static finding witnesses.
`static_review.py` is a review-only Git/AST check, not a replay/preflight.
No driver import, server, socket, HTTP, browser, native operation, package
build/install, child except readonly Git, or private state/log/key access.
Only this reviewer's new directory was written; no canonical/index/main/push.

Private orchestration SHA8e052 authority is carried from parent, not independently
recovered/latest-certified; native G00/G17, G12 cost, human/browser/ordinary
handoff/live/full-security holds remain separate. Actual cost UNKNOWN, no
throughput claim. Next concrete action is the narrow cleanup recipe correction
and review, not another live retry. Parent still owes actual test output and
published Git checkpoint/readback before final journey closure.
