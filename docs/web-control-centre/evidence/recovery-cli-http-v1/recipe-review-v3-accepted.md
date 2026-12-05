# Independent static recipe re-review — DEP-REC-H v3

Verdict: **ACCEPT_SCOPED_RECIPE**

No remaining concrete pre-run blocker found in the bounded change reviewed.
This is recipe acceptance only, not independent live replay or evidence that the
installed recovery journey has passed.

## Frozen input

- Observed owner HEAD:
  `c63b521ff45a675bcb81edd711e671ffda51130b`.
- Reviewed current uncommitted
  `docs/web-control-centre/evidence/recovery-cli-http-v1/replay.py` against
  `b568e5ee`, using public source/Git only.
- Current actual-file SHA-256:
  `19f90dd2de5d5635585d96624d9b14f81c9e493bf242bdfbebf7a13396d99a86`.
- Read public `attempt-v1-initialization-hold.json`. Its original frozen recipe
  SHA-256 is `1304e5bb4f4dc70a1eba2316a815567d04aef26f1cde1818a3155f2620ea988a`.
- No recipe/test execution, application import, native operation, HTTP/server,
  private read, owner edit or delegation was performed for this review.

## Retained failure and review limitation

The public attempt receipt reports initialization exit1 before source/destination,
child, management listener or HTTP creation. Guard output/public results were
unavailable, not empty successful guard evidence. These are owner-reported public
facts, not a private-resource inspection by this reviewer.

The previous static ACCEPT missed a real evaluator bug: the audit hook inspected
the frame before event filtering, recursively auditing its own `sys._getframe`.
The prior ACCEPT and both HOLD records remain historical; they do not establish
that startup ever passed. No product acceptance credit follows from that attempt.

## Repair assessment

1. **Recursive audit cause removed.** The restricted event set is now established
   in the guard closure. Lines 113–115 return for unrelated events before frame
   inspection, and inspect frames only for socket bind/connect. An audit event
   emitted by `sys._getframe` therefore returns immediately without another frame
   lookup.
2. **Scope predicates preserved.** Restricted event names, self-pipe ownership
   checks, parent reservation restriction, child production bind restriction,
   own-port connect bound, exact Windows spawn predicate and denial/counting
   behavior are unchanged. Passing `None` for non-socket event code does not
   loosen those predicates: their existing branches do not use caller code.
   This repairs guard instrumentation, not a bypass of a denied operation.
3. **Actual-hook regression added.** `--guard-preflight` installs the actual hook,
   exercises unrelated audit/frame/import operations, binds/closes one owned
   numeric-loopback reservation, expects DNS and an extra bind to be denied, and
   creates/closes an actual asyncio event loop. It asserts exactly the expected
   denial list and ordinary counters. The explicit command branch does not run
   as part of `--run`, so these intentionally blocked controls do not contaminate
   the live qualification's required empty denial list.
4. **Fresh attempt namespace.** OUTPUT changes only from private-v1 to private-v2;
   SOURCE/DEST derive from it. Existing create-only output-directory behavior
   remains. No cleanup/adoption of the failed attempt or artifact mutation is
   introduced. Actual freshness was not checked through private inspection.
5. **Previously repaired H1/H2 retained.** Diff inspection shows no change to the
   final-source/destination revision oracles, ten wire requests, real installed
   CLI/bootstrap startup, observer, account decryption, preservation checks,
   graceful-stop/error/liveness capture or success lifecycle predicates.

The reported PASS_HOOK_PREFLIGHT is not independently executed here. The control
exercises actual hook installation, unlike the original pure predicate controls,
but does not itself prove the installed application, production bind, child
startup or recovery journey.

## Next gate

Freeze and recheck this exact recipe hash before the separately authorized fresh
attempt. Preserve the failed-attempt receipt, original HOLD and earlier ACCEPT
without replacing their historical outcomes. No automatic retry, force kill,
signal expansion or extra HTTP is authorized by this review.

If the attempt fails, retain its prefix/error/ownership facts and stop the affected
qualification. If it completes, return public-safe parent/child facts for
independent evidence review before any acceptance/publication claim.

Native/full G00/G17, human/ordinary-installation/live-service and exact-publication
gates remain separate. No native-method certification is claimed. Actual review
cost/active-time telemetry is unavailable; G12 remains UNKNOWN.
