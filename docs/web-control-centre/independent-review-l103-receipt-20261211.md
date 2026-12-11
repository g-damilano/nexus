# Independent review — L74 no-login oracle-pin receipt (lane L103, VALIDATE)

Receipt: NEXUS-INDEPENDENT-REVIEW-L103-20261211-01
Date: 2026-12-11. Branch `feature/web-control-centre-v01`. Orchestrator is the sole
committer; this lane committed and pushed nothing. Read-only git + file audit; no test
runs, no docker, no worktrees.

**Subject:** `docs/web-control-centre/no-login-oracle-pin-l74-receipt-20261211.md` plus
its evidence dir `docs/web-control-centre/evidence/no-login-oracle-pin-l74-20261211/`
(`test-output-l74.txt`, `test-diff-l74.txt`, `observed-behavior-l74.txt`,
`module-unmodified-l74.txt`). Scope: the receipt's INTERNAL claims, beyond L91's
chain-integrity scope, load-bearing for the reframe's evidence-quality register.

**HEAD pin (verified at lane start):** `b581736927810a50670dfa3c50058881e83f199e`
(L98 landing or later, as expected). **L74 landing commit (found via
`git log --oneline -- <receipt path>`):** `cd02c16d`.

**Evidence dir:** `docs/web-control-centre/evidence/independent-review-l103-20261211/`
(`pin-verification-l103.txt` — all read-only git audit outputs; `hygiene-scan-l103.txt` —
independent credential scan + boundary confirmation).

## Q1 — Oracle-pin claim: SOUND (2 advisories)

**What is pinned:** the non-dict `observed` branch of `project_disclosure_binding`
(`scripts/management_no_login_posture.py`, module lines 319–322 — citation verified
exact against blob `bb2d0747`): uniform fail-closed projection, no exception, across
eight non-dict input shapes. **What is asserted:** three appended tests pinning
mode/posture/code/eligibility/privileges vocabulary, `_assert_denied_authority`, and
non-raise + no-canary-echo.

**Is the assertion backed by the recorded evidence?** Yes, and the evidence
*demonstrates* rather than merely describes, through three mutually corroborating
records:
- `observed-behavior-l74.txt` records the empirical execution over all eight inputs
  with per-field values; every value it lists matches the module blob's actual
  non-dict branch field-for-field (independently re-checked by L103).
- `test-diff-l74.txt` shows the assertions themselves (not just a description of
  them): exact-vocabulary asserts over the same eight-input tuple, denied-authority
  assert, non-raise/no-echo assert. Diff blob indices `01cb0ce1..d2acab41` match the
  actual committed pre/post test-file blobs exactly.
- `test-output-l74.txt` shows `45 passed`, exit 0, and both guard lines verbatim
  ("Packaged imports: <repo>/src/nexus; offline guard active"; "Offline guard blocked
  events: []"). Population arithmetic independently verified: 42 `def test_` at
  `cd02c16d^` → 45 at `cd02c16d`, matching "45 passed (42 existing + 3 new)".

**Advisories (non-blocking):**
1. `observed-behavior-l74.txt` is a curated observation note, not a raw stdout dump of
   the interpreter run — it states method and results but no per-input raw output.
   The pin is nonetheless carried by the test assertions + passing output, so this is
   a records-quality observation, not a claim gap.
2. The receipt describes test 3 as pinning "no raise, fixed vocabulary, no canary
   echo", but the diff shows test 3 asserts only `posture == "fail_closed_default"` +
   no-canary + non-raise; the FULL vocabulary is pinned by tests 1–2. Slight prose
   overstatement for test 3; substance unaffected.

## Q2 — bb2d0747 mislabel: SOUND (no load-bearing conclusion on a nonexistent commit; the reader-trap occurrence is confined and sealed)

`git cat-file -t bb2d0747f542fe18bb73ae20d09b0eb5d1cc552b` → **`blob`** (L103 re-run,
not inherited from L91). Occurrence table for the receipt + its evidence dir only
(6 occurrences; occurrences elsewhere — CURRENT-STATUS, L77/L91 receipts, L70/L64
evidence — are outside this lane's subject and were not re-adjudicated):

| # | File : line | Context | Classification |
|---|---|---|---|
| 1 | receipt : 12 | "HEAD at lane start (pin recorded): `bb2d0747…`" | **MISLABEL** — reads as a commit SHA; a reader would take it as a commit. Sealed original error. No command or conclusion in the receipt resolves this value as a commit. |
| 2 | receipt : 16 | "Module blob invariant … = `bb2d0747…` at start AND at `0fefb182`" | Correct blob usage (blob-to-blob equality). |
| 3 | module-unmodified-l74.txt : 2 | "committed blob (git rev-parse HEAD:…): `bb2d0747…`" | Correct blob usage. |
| 4 | module-unmodified-l74.txt : 3 | "working copy blob (git hash-object): `bb2d0747…`" | Correct blob usage. |
| 5 | test-diff-l74.txt : 16 | test-file comment "behavior observed at HEAD `bb2d0747…`" | Conflation carried into the sealed test-file comment (L91 documented this as intentional no-churn). |
| 6 | observed-behavior-l74.txt : 8–9 | "Pin: HEAD `bb2d0747…`" (L8) + "module blob `bb2d0747…` == working-copy hash-object" (L9) | L8: conflation ("HEAD <blob>"); L9: correct blob usage. |

`test-output-l74.txt`: zero occurrences.

**L91's characterization holds from this receipt's perspective:** the single mislabel
in the receipt prose is occurrence 1; it is a blob hash presented under a "HEAD at
lane start" label. **No load-bearing conclusion rests on it**: the receipt's
substantive pin claim is the module blob invariant, which L103 verified independently —
blob at `0fefb182`, at `cd02c16d` and at `cd02c16d^` are all `bb2d0747`, so the
invariance claim is TRUE regardless of the mislabeled start pin (the actual lane-start
commit was a real ancestor whose module blob is that same value). The receipt's other
pin, `0fefb182` (final verification), IS a real commit (type verified; ancestor of
`cd02c16d` and of HEAD). Internal-consistency answer: yes, receipt line 12 cites
`bb2d0747` as what a reader would take as a commit SHA — that is the mislabel and it
is confined; no other receipt prose or evidence prose builds on it as a commit. The
reframe ("the mislabel lives in the L74 receipt, not L77") is consistent with what
this audit finds in the L74 artifacts.

## Q3 — Module-unmodified + test-diff claims: SOUND (1 advisory)

- `module-unmodified-l74.txt` compares, at pin `0fefb182`: committed blob
  (`git rev-parse HEAD:scripts/management_no_login_posture.py`) vs working-copy blob
  (`git hash-object`) — both `bb2d0747` — plus an empty `git diff HEAD -- <module>`.
  It therefore evidences the module unmodified **at the final pin only**. The
  receipt's "at start AND at `0fefb182`" start-leg is not directly evidenced inside
  that file; it rests on the same blob value recorded in the receipt (and L70's
  `pins-l70.txt` recorded the identical blob). **Advisory:** the start-leg equality is
  an inference from a recorded value rather than a pinned-start capture — but L103
  verified it independently (blob equal at `0fefb182`, `cd02c16d`, `cd02c16d^`), so the
  claim is true.
- `test-diff-l74.txt` is fully consistent with the receipt's description: section-8
  header string matches verbatim; exactly three appended test defs with the receipt's
  names; the eight-input tuple matches the receipt's list and the observed-behavior
  note; hunk arithmetic (`@@ -476,3 +476,47 @@` = 3 context + 44 added lines) matches
  the diff body; blob indices match the committed test-file blobs; referenced helpers
  (`HOSTILE_CANARIES` line 55, `_assert_denied_authority`, `_assert_no_canaries`) all
  pre-exist the append. No mismatch found between evidence and prose except the Q1
  advisory-2 wording nuance.
- `test-output-l74.txt` contains PowerShell `NativeCommandError` noise from a
  pytest-asyncio deprecation warning on stderr — cosmetic harness noise; the pytest
  result lines (45 passed, exit 0, guard lines) are present and verbatim.

## Q4 — No-closure framing: SOUND

Full-text scan of the receipt: zero mentions of H02 or H12. "Closure" appears only in
negations ("No H4 closure; no gate advancement (G06/G07/G09/G13/G14 remain open)").
The acceptance register is explicitly untouched; "no method certification or human
acceptance by inference" is stated; host qualification stays PENDING_AUTHORIZATION;
the contract is framed fixture-only ("never a host observation or readiness"). No
register change, gate closure, or acceptance by inference is claimed anywhere. The
disposition language is advisory-to-orchestrator throughout ("no contract defect
requiring orchestrator decision was found" — an observation, not a decision claim).

## Q5 — Hygiene + boundary: SOUND

- **Credential scan (independent, 7 patterns over receipt + all 4 evidence files):
  CLEAN — zero hits.** See `hygiene-scan-l103.txt`. False-positive classes classified,
  not echoed: 40-hex/8-hex strings are git SHAs/digests; `HOSTILE_CANARIES` are
  referenced by name/index only, values never echoed; the disclosed fixture canary
  block (`.invalid` domains, test lines 55–65) lives in the test file, not in the
  scanned set. No credential literals written by this lane.
- **Byte-identity landing→HEAD:** `git diff --stat cd02c16d..HEAD -- <receipt>
  <evidence dir>` → empty (exit 0); `git status --porcelain` on the same paths →
  clean. Receipt + all 4 evidence files are byte-identical between landing `cd02c16d`
  and HEAD `b5817369`.
- **Boundary:** L103's writes are exactly the two boundary paths:
  `docs/web-control-centre/independent-review-l103-receipt-20261211.md` and
  `docs/web-control-centre/evidence/independent-review-l103-20261211/`. Nothing else
  touched. Note: the working tree already carried untracked L99/L100 artifacts and a
  modified CURRENT-STATUS.md before this lane started (observed at entry via git
  status); they are not L103's and were not created, touched, or altered.

## Verdicts

| Q | Question | Verdict |
|---|---|---|
| 1 | Oracle-pin claim structure & evidence backing | **SOUND** (2 advisories: curated-note evidence format; test-3 "fixed vocabulary" wording slightly overstates the diff) |
| 2 | bb2d0747 mislabel — no load-bearing commit dependency; internal consistency | **SOUND** (mislabel confined to receipt line 12 + sealed evidence/test-comment conflation; substance verified true) |
| 3 | Module-unmodified + test-diff consistency | **SOUND** (1 advisory: start-leg equality inferred from recorded blob value, independently confirmed true) |
| 4 | No-closure framing | **SOUND** |
| 5 | Hygiene + boundary | **SOUND** |

## Non-claims (explicit)

- Single-reviewer audit; not an independent-agent panel review.
- No register change, no gate closure, no acceptance by inference — findings are
  advisory to the orchestrator only.
- L91's chain-integrity scope was not re-adjudicated here; this review covers the
  receipt's internal claims only, and concurs with L91's characterization of
  `bb2d0747` from these artifacts' perspective.
- No test runs, no docker, no live/deployment/native-method activity; read-only git
  and file audit only. No commits, no pushes.