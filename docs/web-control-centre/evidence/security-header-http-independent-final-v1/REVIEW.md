# SEC-H-HTTP final independent driver/evidence review

**ACCEPT_SCOPED_LIVE_EVIDENCE** at
`708848d85f8be06fabf515f8de4a986c8034230a`.
Closes the named bounded SEC-H-HTTP evidence review, not broader product gates.

Accepted/executed recipe SHA256:
`0a5a69c3b1d1a593303b22da69808547a49b7692e7f0073e16273b1c757becfd`.
Generated public result SHA256:
`e90f1abe8ba180db52841c215dcf82e1c29293916d291b655dff2f476e721c2d`.
Both are pinned directly from immutable Git, not only current working files.

## Independent checks and observations

`verify_evidence.py` completed successfully, exit0; detailed pins and results in
`results-custody.json`. This verifier reads public Git/AST/JSON only:

- Recipe bytes equal the independently accepted1a2a recipe. No new driver
  execution or repeated cleanup preflight. Every changed path from b801 through
  producer708848d8 is documentation; packaged/mirror source, tests, scripts and
  pyproject are unchanged. Accepted review packet payload hashes match its
  retained public manifest.
- Actual generated result is PASS_SCOPED/complete. Exact ordered32 request names
  and statuses match the driver: health200/unauth401; five duplicate-login400;
  login200; three uploads201/account revision200/save200/service200; before
  snapshot3; five duplicate-logout400 each followed by session200; after snapshot3;
  logout200/old-session401. Twenty-two ordinary requests, ten raw negatives.
- All ten negative rows verify two serialized selected fields and raw sender.
  Ten pre-assertion protocol atoms agree with those rows: Host2 HTTP1.0/400,
  head162, parser rejection; other8 HTTP1.1/400, head471, middleware rejection.
  Driver requires actual400 with bounded unambiguous length/no TE, exact parser
  message for parser classification, or exact middleware message/no-store/CSP.
  Host parser evidence is not counted as middleware execution.
- Complete success is reachable only after all negative-response secret
  exclusions, five prelogin token/auth byte comparisons, normal token consumption,
  canonical seed, six critical file-byte comparisons and safe before/after DTO
  comparisons. Accounts GET invokes mandatory canonical decryption. Assertions
  retain desired revision1, applied revisionNone, runtime false, mixed selected
  members, three inventory entries, session preservation, final logout revocation.
  No engine operation, live endpoint verification or LOG-R backend was requested.
- Five actual cleanup facts are true, including exact listener fileno=-1 before
  defensive close, not merely after it. Native lock acquired, state prepared
  under lock, cleanup under lock, context exited; package closure afterward true.
  Accepted nested-finally cleanup remains unchanged. Prior fake controls qualify
  only their branches, not a general native fault-recovery guarantee.
- Guard reports one owned bind, blocked[], ConnectEx events0. Numeric-owned-port
  source scope and Windows audit-visibility limitations remain explicit; zero
  connect audit events is neither no traffic nor an OS sandbox claim.
- Target pins match retained SEC-H source874a/servercc671/wheelfc61 and exact94
  closure. All imported Nexus ownership checks and pre/post target maps are
  enforced by the unchanged source. Other93/entry5 artifact proof is carried
  from prior qualification, not independently rebuilt or re-inspected here.
- Closed public result schema contains only fixed labels/statuses, safe
  protocol/count atoms, booleans and artifact pins; no arbitrary raw headers,
  payloads, paths, ports, credential values or logs.

The parent's receipt records actual shell exit0 and release after recipe/hash/
fresh-root checks. Source return0 iff PASS_SCOPED is consistent with that report.
Reviewer did not independently witness the shell, timestamp release, access
private raw output or authenticate private artifact bytes anew. Acceptance is
independent driver/public-evidence consistency review of the producer's actual
run, not a second independently executed journey.

## History and scope

One completed v3 journey follows two stopped actual prefixes. Original first-run
Host remains UNKNOWN (two earlier requests confirmed); v2 Host HTTP1.0/400 is
confirmed and v2 Origin remains UNKNOWN (three requests confirmed). Their
NOT_COMPLETED statuses and five-true cleanup facts remain immutable. Do not sum
them into37 completed tests or retroactively pass their unknowns. Earlier
preresource locator/client/protocol holds and independent cleanup HOLD remain
history; subsequent accepted-recipe release legitimately supersedes the old
preflight CLOSED gate without rewriting it.

No product defect demonstrated or production repair introduced. Existing wheel
and installation were reused: this closes only the bounded installed application
loopback wire journey, not a new installation/build or ordinary user handoff.
No reviewer HTTP/server/socket/DNS/browser/Docker/VPN/native operation, live
replay, package build/install, private artifact/state/key/log or retained-lab read.
Only readonly Git children and this new public-safe review directory were used.
No canonical/index/main/push/global-config writes.

Pinned private orchestration authority is carried, not independently recovered
or latest-certified. Native G00/G17, G12 actual cost, browser/human/ordinary
installation/handoff/live-service/whole-product-security gates remain separate.
Actual cost and throughput benefit UNKNOWN; no efficiency claim.

**Next concrete action:** parent integrates this review into the coherent
qualification checkpoint, publishes feature evidence with exact remote
readback, and updates only the README default-branch index. Supply actual test
output plus Git checkpoint to the user; no further journey replay is justified
by this accepted unchanged driver/evidence scope.
