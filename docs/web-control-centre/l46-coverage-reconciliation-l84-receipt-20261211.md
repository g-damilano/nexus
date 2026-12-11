# L46 coverage reconciliation vs landed L45c replay — lane L84 receipt (2026-12-11)

**Status: ADVISORY ONLY.** This lane makes no closure claims, edits no register
row, and changes nothing outside its write boundary. The orchestrator is sole
committer: **no commits, no pushes** were made by this lane.

- Lane: L84 (VALIDATE) — reconcile the L46 NOT_RUN persistence/retry case list
  against the landed L45c full U01–U08 installed-browser replay; produce a
  per-case disposition map answering L69 frontier item 1.
- Date: 2026-12-11 (local). Single-agent lane; no independent-agent review claimed.
- Hard constraint honored: **no container operations of any kind** (no docker
  commands, `nexus-preview` untouched, no browser opened). The L45c preview
  session expired ~09:30Z with no authorized recovery path (initialise consumed
  the bootstrap token; admin password unrecoverable by design), so preview-
  dependent execution is authority-gated — recorded here as a finding, not a
  lane blocker.

## Pins

- Lane-start pin: `c81249e914bfd0f02d825c423b1090e8c341cde9` on
  `feature/web-control-centre-v01`.
- Writing-time re-pin: `e4e046d4ab72c3e892ee8152ef6745d95a6fa797` (the branch
  moved via three concurrent-lane docs/status landings: `1a6b2d5a`,
  `6d88b0b9`, `e4e046d4`). `git merge-base --is-ancestor c81249e9 HEAD` exit 0.
  All three intervening commits are docs/status only; every source read by this
  lane was committed at or before the lane-start pin and is unchanged.
- Final observed HEAD (after this receipt was written): `b4e57172f766689fa8b200c4e0ff23f085cacf17`,
  two further concurrent-lane docs commits (`dda9ad91` status fold/L86 dispatch,
  `b4e57172` L83 review receipt). Both docs-only; none touches any source cited
  by this lane. The lane made no commits at any point.
- Full record: `evidence/l46-coverage-reconciliation-l84-20261211/00-head-pin.txt`.

## Write boundary (exact)

This lane wrote ONLY:
1. `docs/web-control-centre/l46-coverage-reconciliation-l84-receipt-20261211.md` (this file)
2. `docs/web-control-centre/evidence/l46-coverage-reconciliation-l84-20261211/`
   (four files: `00-head-pin.txt`, `01-case-list-provenance.txt`,
   `02-per-case-map.md`, `03-credential-scan.txt`)

No existing file was edited. Concurrent-lane untracked artifacts observed at
lane start (L73 `nocache-cause` evidence dir; L81 `fullsuite-replay-new-floor`
receipt + evidence dir) were left untouched. Register (`UX-ACCEPTANCE-REGISTER-v1.json`),
CURRENT-STATUS, ledger, `src/nexus`, `nexus/`, tests and scripts: untouched.

## 1. L46 case-list provenance

The case list IS locatable in committed files. `remaining-slice-ledger-20261209.md`
contains **zero** "L46" references (grep verified); its only persistence/retry-
adjacent row is the H3 gate row (PENDING AUTHORIZATION), which is a gate, not a
case list. The authoritative committed list is the NOT_RUN section of the L46
receipt (landed `62b8b9fb`) plus its case-log, and L51r's follow-up (landed
`f0f52fa7`) which executed two of those items and disclosed one remaining
sub-item. Exact citations: `evidence/.../01-case-list-provenance.txt`.

The reconciled open set (5 tracked items):
- **N1** — 5-failure lockout / 429 on `/api/login`
- **N2** — genuine ~900 s token expiry (L46 had only simulated it)
- **N2b** — tight-boundary probe within seconds of expiry (L51r sub-item; its
  probe ran ~60 min late due to a disclosed PowerShell local-vs-UTC sleep bug)
- **N3** — H02 interrupted upgrade / rollback / uninstall-residual
- **N4** — non-Docker clean-host installation journey (out of L46's declared scope)

Note: L59 §3 item 5 ("execute L46's NOT_RUN persistence/retry cases", landed
`43cee469`) was written while L51r was in flight and predates the knowledge
that N1/N2 were already executed — the frontier wording implies a larger open
set than actually remains.

## 2. Disposition map summary (counts)

Full per-case detail: `evidence/.../02-per-case-map.md`. Verified against the
actual L45c result JSONs (`u01`–`u08-results.json`, `baseline.json`, landed
`fd7838eb`), not against receipt prose alone.

| Disposition | Count | Items |
|---|---|---|
| SUBSUMED by L45c U01–U08 | **0** | — |
| COVERED ELSEWHERE (L51r, landed PASS, real wall-clock) | **2** | N1, N2 |
| PARTIALLY covered (L60 adjacent facts only; named element uncovered) | **1** | N3 |
| NOT covered anywhere | **2** | N2b, N4 |

**Structural finding:** L45c is a pure browser replay against the already-
installed preview. Its U01–U08 cases perform no container restart/recreate/
image-swap/uninstall, no lockout probes, no token-expiry wall-clock waits, and
no clean-host install. U05 (refresh recovery → retry chain → Attempt 6) and
U04 (controlled delivery-loss simulation) are UI-level import-batch retry
behaviors in a different domain from L46's lifecycle cases. L45c therefore
cannot subsume ANY item of L46's NOT_RUN list.

**N3 detail:** L60 (landed `2514237e`) observed all 7 steps PASS (upgrade
v2-on-same-volume, rollback v1-on-same-volume, uninstall-residual as an
OBSERVATION), but exercised no interrupted operation mid-flight — the H02
scenario's "interrupted" element (register line 951) remains uncovered, and
step 6 is residual observation, not a qualified supported uninstall path. Per
the orchestrator decision folded at `1a6b2d5a`, H02 stays NOT_RUN and the
uninstall-path question is RETAINED OPEN. L60 is disposition input only.

**Register status verified this lane (no edits):** L03 = PASS_SCOPED (line
823, last history entry notes requalification against current HEAD UI bytes
open); H01 = NOT_RUN (line 939); H02 = NOT_RUN (line 953).

## 3. L69 frontier item 1

Condition: "if L45c's U01–U08 replay covers the same cases, queue them in the
integrated round." Verified: L45c covers zero of the open set. The condition
is **NOT met**. Frontier item 1 is **unchanged / recorded-open** — neither
consumed nor partially consumed. Its blocker has changed character: it is no
longer "wait for L45c" (L45c landed and provably does not subsume); it is now
execution authority — the preview session has no recovery path, so any
preview-dependent case requires owner authorization for a NEW lifecycle
(with a fresh bootstrap token), per the L45c precedent.

## 4. Net recommendation

1. **One case justifies a NEW bounded lane now: N3's interrupted-variant
   lifecycle.** It is the only uncovered item with a precedent NON-preview
   execution path (L60-style isolated local-Docker: own name prefix, own
   volume/ports, preview untouched). Requires orchestrator dispatch with
   isolation authority; the lane would design interruption injection (e.g.
   stop/kill mid-upgrade, denied-permission and occupied-port variants per the
   H02 scenario) and preserve the "disposition only, no closure" pattern.
   Whether to dispatch is the orchestrator's call.
2. **N2b (tight-boundary probe): remains recorded-open.** Needs a live
   instance under controlled clock — preview (authority-gated, no recovery)
   or a fresh isolated lifecycle instance. No fixture-only equivalent can
   honestly observe second-granularity server expiry.
3. **N4 (clean-host journey): remains recorded-open, authority-gated on
   provisioning itself.** No lane can close it without owner native-host
   authority (H01 NOT_RUN; ND-01–09 holds). The fixture-side groundwork
   (L62 `d1fa5461` ND-03 idempotent-retry producer, fixture tests only; L79
   `846937d2` retry_semantics declaration; L72 `4568e8e2` oracle pin, 74
   passed) is test-level and closes none of N1–N4/N2b.
4. **N1, N2: no further lane needed.** Already observed PASS by L51r on a
   real instance. If the orchestrator wants them reflected in any case-index
   documentation, that is a docs fold, not a qualification lane.
5. **Do not queue L46 cases into an "integrated round" on L45c-subsumption
   grounds** — the premise fails (0 subsumed). Any future round must be
   authority-gated as above.

## 5. Non-claims

- No container operations were performed by this lane; `nexus-preview` was not
  touched; no browser was opened.
- No register change; H01/H02 remain NOT_RUN, L03 remains PASS_SCOPED, H3
  remains PENDING AUTHORIZATION.
- No closure claims for any case, gate or frontier item; nothing was queued.
- Findings are advisory input to the orchestrator only.
- No credential literals were written by this lane (see §6).

## 6. Credential scan

Method and results: `evidence/.../03-credential-scan.txt` — pattern scan over
all files written by this lane (this receipt included), three passes (the last
covering the final amended state of every file), with every hit classified.
Status: **zero credential hits**; the only 6 long-hex matches are three git
commit hashes (each appearing twice), classified as non-credentials.