# Independent review receipt — lane L106 (VALIDATE) — 2026-12-11

Subject: independent soundness review of the L46 container-lifecycle qualification receipt
(`docs/web-control-centre/container-lifecycle-qualification-l46-receipt-20261210.md`, landing
commit `62b8b9fb`) — the ORIGINAL container-lifecycle qualification that L51r (reviewed SOUND by
L97) and L88 (reviewed SOUND by L95) follow up, and whose NOT_RUN gaps feed the pending
blocker-report reframe's frontier section.

Repo: H:\nexus-wcc-v01, branch `feature/web-control-centre-v01`.
Reviewer HEAD pin (self-pinned, read-only): `2e250b62e86a15e952eac356805d512652447b78` — matches
expected "dc7304ce or later" (2e250b62 is the orchestrator fold dispatching L106). Currency note:
HEAD drifted during the audit to `22c276f6e2337ebbe6ffe19ac33151e00f17bde4` (orchestrator folds
of L102/L104/L105); `git diff 2e250b62..HEAD` on both L46 paths and the register is EMPTY, so
everything audited here is byte-identical at final HEAD.

**Overall verdict: SOUND** (4 advisories A-1..A-4 and 4 nits N-1..N-4; none undermines any
disposition, and none is a closure or register matter). Advisory only — single-reviewer audit;
no register change; no closure claims.

Evidence directory: `docs/web-control-centre/evidence/independent-review-l106-20261211/`
(`custody-and-hygiene.md`, `case-backing-crosscheck.md`).

Method: read-only git + file audit; read-only docker listing for continuity only. No test runs,
no docker mutations, no worktrees, no edits outside the two boundary paths.

## Framing correction (premise check)

The review dispatch describes the receipt as qualifying an "L46 N1–N4 journey". The receipt does
NOT use N-labels and does NOT qualify N1–N4. It qualifies **six cases (1–6)** on local Docker and
explicitly lists four NOT_RUN items. The N1–N4 labels are downstream names (CURRENT-STATUS L84 fold,
L90 Q2, L97) for follow-up cases derived from L46's NOT_RUN gaps:

| Downstream label | Origin in L46 receipt | L46 disposition | Follow-up coverage (as recorded elsewhere) |
| --- | --- | --- | --- |
| N1 lockout/429 | receipt line 31/49; CL 179–180 | NOT_RUN (explicit) | L51r `f0f52fa7` real lockout; reviewed SOUND by L97 |
| N2 natural 900 s expiry | receipt line 31/50; CL 181 | NOT_RUN — simulated only (explicit) | L51r real expiry; SOUND per L97 |
| N2b tight-boundary probe | not an L46 item; split out by L51r/L97 | — | stays open (authority-gated per L84) |
| N3 interrupted lifecycle | receipt line 51; CL 182 | NOT_RUN (explicit) | L88 `1dd88250` interrupted-variant probe; SOUND per L95; H02 stays NOT_RUN |
| N4 clean-host journey | receipt line 52; CL 183–184 | NOT_RUN — out of lane scope (explicit) | not covered anywhere; authority-gated (L84) |

So the receipt's relationship to N1–N4 is the opposite of qualification: it is the honest
NOT_RUN source that the follow-ups were dispatched against. That framing is exactly right and is
consistent with every downstream record checked.

## Per-question verdicts

### Q1 — Case structure and evidence backing: **SOUND** (advisory A-2)

The receipt qualifies 6 cases; every disposition row is backed by its cited evidence file
(`case-log.md`, the sole cited evidence — exists, enumerated, fully read):

| # | Case | Verdict as recorded | Backing in case-log | Verdict check |
| --- | --- | --- | --- | --- |
| 1 | Fresh start, bootstrap surface, state creation | PASS (observed) | CL 23–58: verbatim startup log, HTTP statuses, state listing with modes/owners/byte counts, in-memory token-leak check labeled inference | BACKED |
| 2 | Foreign/valid/replayed/expired token | PASS (observed; expiry via controlled simulation) | CL 60–92: A–E probe sequence verbatim, simulation explicitly labeled, lockout not exercised stated | BACKED (simulation caveat carried in the verdict line itself — no over-claim) |
| 3 | Restart persistence, session invalidation, token reissue | PASS (observed) | CL 94–115: identical 64-hex instance-id sha256 before/after restart (verified as identical strings), session→401, reissue, health 200 | BACKED |
| 4 | Occupied published port | PASS (observed) | CL 117–129: verbatim daemon error, exit 125, stray removal, case1 healthy | BACKED |
| 5 | Read-only root filesystem | PASS (observed) | CL 131–142: "Read-only file system" exit 1, /proc/mounts summary, writability set | BACKED (nit N-1: receipt says "EROFS"; case log records the strerror message — equivalent, but the errno name is an interpretation) |
| 6 | Wrong container UID | PASS (observed, generic branch) | CL 144–166: verbatim stderr, exit 1, generic-vs-specific branch honesty note, inference labeled, concurrency deviation disclosed | BACKED (weakest case, and the receipt says exactly that) |

Unqualified items: all four are explicitly enumerated in the receipt's NOT_RUN section (lines
47–52) and the case-log's (CL 177–184). No case is left unqualified silently. The observation-vs-
inference section (receipt 37–40) matches the case log's labels line-for-line. Advisory A-2:
evidence is transcript-style with only an approximate UTC window (CL 3); timing-adjacent sub-claims
("Up 2 hours after cleanup", ">10 min after start", "≈15 s concurrent") are internally consistent
and plausible against the landing time (12:22 UTC) but not independently re-verifiable from the
evidence directory. This is weaker timestamp granularity than later lanes preserved — advisory,
not a defect, because no load-bearing verdict rests on a precise timestamp.

Register-mapping latitude (nit N-4): the receipt frames the set as "subset of H01/H02" without
per-case mapping; case 5 (read-only rootfs) is not among H01/H02's enumerated scenarios (register
lines 937/951). No case-level coverage is claimed, so no over-claim.

### Q2 — Evidence-vs-prose fidelity: **SOUND** (advisories A-1, A-4; nits N-1..N-3)

Full line-by-line crosscheck in `case-backing-crosscheck.md`. Every disposition one-liner, every
deviation, every cleanup line, and the isolation contract match the case log (statuses, counts,
byte sizes, exit codes, error text, image id). No mis-transcription found; no prose references
nonexistent evidence. Findings:

- **A-1 (advisory):** receipt line 16's "host Docker 29.10.1" is NOT recorded in the cited
  evidence. Corroborated only by contemporaneous preserved preflight evidence from other lanes on
  the same host/date (L51r `00-preflight.txt`, L60/L65/L68/L73 receipts, deployment-entry-boundary
  line 102). Plausible and corpus-consistent, but unbacked by the receipt's own evidence dir.
- **A-4 (advisory):** receipt line 68's "pre-existing ledger modification left alone" is not
  retroactively verifiable — the ledger is clean at HEAD and its last recorded change (9ada5bf1)
  predates the pin, inside the claimed intervening window. Verifiable facts consistent with the
  claim: the landing commit contains no ledger change.
- **N-2 (nit):** "committed nothing" / "No commits, no pushes" is lane-scoped truth; the landing
  commit 62b8b9fb exists and was made by the orchestrator identity under the sole-committer rule.
  Read literally it could confuse; the surrounding framing (line 66) makes the intended scope
  clear. No action needed beyond awareness.
- **N-3 (nit):** case-log internal sequencing — CL 76 says the bootstrap files "were consumed"
  after probe B, while CL 80–82 rewrite `expires_at` and post "the still-present valid-shape
  token". File state between consumption and simulation is not fully pinned. The 401 outcome and
  server-side-expiry inference are unaffected; simulation is labeled.
- Pin-chain claims (lines 5–8) verified exactly: `ae2fb7c3..90f56d3f` = the four named commits;
  90f56d3f = landing parent.

### Q3 — No-closure framing: **SOUND**

- Receipt lines 16–19 state explicitly: "This does NOT close H01/H02 in the register", gives the
  two scope reasons, and states "Register files were not modified."
- Verified at HEAD: register disposition map keeps H01/H02 at `"not_run"` (lines 53–54) and case
  status `"NOT_RUN"` (lines 939/953); `git diff 62b8b9fb..HEAD` on the register is EMPTY — the
  register has not moved since the L46 landing, so no later lane inferred closure from it either.
- No acceptance-by-inference: the three notable inferences (token-leak absence, natural expiry,
  case-6 internal cause) are quarantined in a dedicated section and labeled in the case log.
- No H02/H03 conflation risk: **"H03" does not exist** — zero grep matches across
  docs/web-control-centre; the register's H-series is exactly H01/H02. The dispatch label
  "H02/H03" appears to be a mislabel of the stage-08 NOT_RUN pair; the receipt correctly scopes
  to H01/H02 and its non-closure statements are sound against the actual register text.
- The receipt makes no downstream-coverage claims about N1–N4 or N2b — it never uses those labels.

### Q4 — Hygiene + custody: **CLEAN / INTACT**

- Hygiene: regex scan `[A-Za-z0-9+/_=-]{40,}` over both files found only repo path strings and
  the instance-id sha256 digest (2×, identical — the restart-persistence state check; known
  false-positive class, not a credential). Token/csrf/session appear only as "token (redacted)",
  "<redacted>", file names and byte counts. No credential-shaped literal anywhere; nothing echoed
  into this review. CLEAN.
- Custody: landing `62b8b9fb` (committer = orchestrator identity) touched exactly the two boundary
  paths, +252 lines. `git log`/`git diff --stat 62b8b9fb..HEAD` on both paths: EMPTY. Worktree
  hash-objects match HEAD blobs exactly (receipt `7fa5df5c3ff7…`, case-log `8f39870788d3…`).
  Byte-identical landing→HEAD. INTACT.
- Docker continuity (read-only): zero `nexus-l46-*` containers, zero `nexus-l46-state`-family
  volumes, owner preview Up — the cleanup record matches observable current state.

## Boundary confirmation

This lane wrote exactly two paths: this receipt and
`docs/web-control-centre/evidence/independent-review-l106-20261211/` (2 files). Pre-existing
untracked artifacts of other lanes (L102/L104/L105 dirs and receipts) were observed and NOT
touched. No source/test/doc/register/ledger/CURRENT-STATUS edits, no worktrees, no test runs, no
docker mutations, no commits/pushes (orchestrator remains sole committer).

## Non-claims

Single-reviewer audit (not independent-agent multi-review). No register change made or
recommended as executed. No closure of any kind — H01/H02 remain NOT_RUN; N2b and N4 remain
authority-gated open; H12/H14 matters untouched by this review. All findings are advisory to the
orchestrator; per sealed-receipt practice the L46 receipt was not edited — advisories recorded
here for fold. No live deployment, no credential material reproduced.