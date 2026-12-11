L84 (VALIDATE) — per-case disposition map: L46 NOT_RUN list vs landed evidence — 2026-12-11

Scope of this map: the authoritative L46 case list (provenance in
01-case-list-provenance.txt) — four NOT_RUN items N1–N4 plus L51r's disclosed
remaining sub-item B0 (tight-boundary expiry probe). Question answered: does
L45c's U01–U08 installed-browser replay subsume any of them (L69 frontier
item 1 condition)? What is each case's runnability? What justifies a new lane?

Verified inputs read this lane (all committed at or before the lane-start pin
c81249e9, unchanged by the three intervening docs commits):
- L45c evidence JSONs: u01..u08-results.json + baseline.json under
  docs/web-control-centre/evidence/installed-browser-replay-full-l45c-20261211/
  (landed fd7838eb).
- L51r receipt (landed f0f52fa7); L60 receipt (landed 2514237e); L62 receipt;
  L72 receipt (landed 4568e8e2); L79 receipt (landed 846937d2).
- Register statuses: UX-ACCEPTANCE-REGISTER-v1.json — L03 (line 830)
  PASS_SCOPED; H01 (line 939) NOT_RUN; H02 (line 953) NOT_RUN. No register
  edit by this lane.

=== KEY STRUCTURAL FACT ===
L45c is a pure BROWSER replay against the already-installed preview at
http://127.0.0.1:8765/. Its eight cases exercise UI/import/session-honesty
behaviors. It performed NO container restart, recreate, image swap or
uninstall, NO lockout probes, NO token-expiry wall-clock waits, and NO
clean-host install journey. Therefore L45c cannot subsume any item of L46's
container-lifecycle NOT_RUN list. Subsumption count = 0.

=== PER-CASE MAP ===

N1 — 5-failure lockout / 429 on /api/login
  L45c coverage: NONE. No u0X case probes authentication lockout. (U04's
  fetch-wrapper variants concern application-delivery loss on import writes,
  not /api/login auth state.)
  Other landed evidence: EXECUTED ELSEWHERE — L51r Case A, PASS observed,
  landed f0f52fa7 (5x fixed 401; 6th -> 429 fixed cooldown; valid token gated
  429/unconsumed during block; recovery 200 ~12 s after 60 s cooldown).
  Disposition: covered by L51r, NOT by L45c. Does NOT trigger L69 frontier
  item 1 (item 1 is specifically about L45c subsumption).
  Runnability: moot — already observed on a real instance. No new lane needed
  for N1 itself.

N2 — genuine ~900 s token expiry (L46 had only simulated it)
  L45c coverage: NONE. U05's refresh-recovery is UI-level batch retry
  ("Evidence refreshed. Results retained..."), not token expiry; no wall-clock
  expiry wait in any u0X case.
  Other landed evidence: EXECUTED ELSEWHERE — L51r Case B, PASS observed,
  real wall-clock (token1 +901.5 s honored; token2 reissued via restart,
  401 post-expiry, token provably unused).
  Disposition: covered by L51r, NOT by L45c.
  Runnability: moot for N2 itself.

N2b — TIGHT-BOUNDARY probe (L51r disclosed sub-item; probe ran ~60 min late
  due to a PowerShell local-vs-UTC sleep bug)
  L45c coverage: NONE.
  Landed coverage: NONE anywhere. The second-granularity boundary behavior
  (state exactly at/within seconds of expiry) remains unobserved.
  Runnability: needs a live instance under controlled clock. Preview session
  is expired with NO recovery path (initialise consumed the bootstrap token;
  admin password unrecoverable by design) — preview-dependent execution is
  authority-gated. An isolated lifecycle instance (L60-style, own names/
  volume/ports) is the alternative precedent path, but that is a new
  orchestrator-dispatched lane, not runnable inside this lane's boundary.
  Classification: NEEDS PREVIEW or fresh isolated lifecycle — blocked pending
  owner authorization / orchestrator dispatch. Recorded-open.

N3 — H02 interrupted upgrade / rollback / uninstall-residual
  L45c coverage: NONE (browser replay; no lifecycle operations at all).
  Related landed evidence (orchestrator input ONLY, per CURRENT-STATUS fold
  1a6b2d5a): L60 landed 2514237e — all 7 steps PASS observed (v2 build, v1
  baseline + single initialise, upgrade v2-on-same-volume, rollback
  v1-on-same-volume, uninstall-residual observation, cleanup). BUT: (i) no
  step interrupted an operation mid-flight — the "interrupted" qualifier in
  the H02 scenario (register line 951) was not exercised; (ii) step 6 is an
  OBSERVATION of residual files, not a qualified supported uninstall path;
  (iii) L60 is disposition-only and did not close H02; register H02 remains
  NOT_RUN (verified line 953). Orchestrator decision: H02 stays NOT_RUN;
  uninstall-path question RETAINED OPEN; revisit when L46/preview evidence
  or owner qualification arrives.
  L45c subsumption: NO. Partial coverage by L60: adjacent facts only
  (non-interrupted lifecycle PASS + residual observation) — the named H02
  scenario element (INTERRUPTED) is still uncovered.
  Runnability: an interrupted-variant run does NOT require the preview — an
  isolated local-Docker lane (L60 precedent: nexus-l60-* style names, own
  volume/ports, preview untouched) could execute it. Requires orchestrator
  dispatch with isolation authority. Within this lane: no container
  operations permitted (hard constraint; L45c preview session expired; no
  recovery path authorized).
  Recommendation candidate: yes — a NEW bounded lane "interrupted-variant
  lifecycle" is the only uncovered L46-family case with a precedent non-
  preview execution path. Orchestrator's call whether to dispatch.

N4 — non-Docker clean-host installation journey
  L45c coverage: NONE (replay targets an already-installed preview; no
  install journey in scope of U01–U08).
  Landed coverage: NONE. Register H01 (clean-host install scenario) NOT_RUN
  (line 939). Deployment spec ND-01–09 and AGENTS.md hold: actual server
  provisioning requires separate owner authority; packaging/testing in
  isolated scope is distinct from live provisioning.
  Runnability: needs a native clean-host host (native systemd route) or a
  qualified installer path — authority-gated (owner). NOT preview-blocked
  specifically; authority-gated on provisioning itself.
  Recommendation: remains recorded-open; no lane can close it without owner
  provisioning authority. Fixture-level ND-03 producer work (L62 d1fa5461,
  fixture tests only; L79 846937d2 retry_semantics declaration; L72 4568e8e2
  oracle pin, 74 passed) is test-level groundwork, NOT closure of N4/H01.

=== COUNTS (open set = 4 L46 NOT_RUN items + 1 L51r sub-item = 5) ===
  SUBSUMED BY L45c:                 0
  PARTIALLY COVERED (by landed non-L45c evidence): 1  (N3 — L60 adjacent
      facts only; named interrupted element uncovered)
  COVERED ELSEWHERE (L51r, landed PASS): 2  (N1, N2)
  NOT COVERED ANYWHERE:             2  (N4, N2b)
  Of the not-covered/adjacent set:  preview-or-lifecycle authority-gated: 2
      (N3 interrupted variant needs dispatch; N2b needs live instance);
      provisioning authority-gated: 1 (N4).

=== L69 FRONTIER ITEM 1 ===
Condition: "if L45c's U01–U08 replay covers the same cases, queue them in the
integrated round." Verified against the u0X JSONs: L45c covers ZERO of L46's
NOT_RUN items (structural fact above; per-case map above). The condition is
NOT met. Frontier item 1 is NOT consumed and NOT partially consumed: it
remains UNCHANGED / recorded-open. Its blocker is no longer "wait for L45c"
(L45c landed and provably does not subsume); it is now "owner authorization /
orchestrator dispatch for lifecycle execution paths", since the preview
session has no recovery path.

=== BOUNDARY NOTES (this lane) ===
- No container operations performed (no docker commands; nexus-preview
  untouched; no browser used).
- No register, CURRENT-STATUS, ledger, source, test or script edits.
- Only files written: this receipt + this evidence directory.
- No commits, no pushes (orchestrator is sole committer).
- Concurrent-lane untracked artifacts (L73 evidence dir, L81 receipt +
  evidence dir) observed at lane start and left untouched.
- Advisory only: findings herein are input to the orchestrator; no closure
  claims (H01/H02 stay NOT_RUN; L03 untouched at PASS_SCOPED).