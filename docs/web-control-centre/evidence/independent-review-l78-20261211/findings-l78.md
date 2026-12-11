L78 independent-review findings — commit 56c80890 — 2026-12-11.

Pins and custody
- Commit under review: 56c80890ab9603427f3183abc66ea610f5ee64fe
  ("test(topology): harden L71 advisories ..."), branch feature/web-control-centre-v01.
  HEAD pinned at review start = 56c80890 (verified `git rev-parse HEAD`).
  At teardown the branch had moved to 98913cd9 (concurrent-lane commits); those
  are OUT of scope of this review.
- Module blob scripts/management_topology_preflight.py =
  d222271499feb84f7ca225eed410a7a890816416 — IDENTICAL at 56c80890 and at
  56c80890^ (cd02c16d): byte-unmodified by the commit under review, and matching
  the id the L75 receipt claims.
- Test blob tests/test_management_topology_preflight.py =
  ecf410df29675612e71eecbeacfa3a8bae5b6ee6 — matches the L75 receipt claim.
- All blob reads via `git show 56c80890:<path>` / `git rev-parse` (committed blobs
  only). Untracked in-flight lane artifacts (L69, L73 evidence dirs) were never
  read or acted on.

Q1 — Contradiction-rule second case. VERDICT: SOUND.
- Precedence verified in the committed module blob: line 221
  `if not server_present and occupants:` / line 223 `return "UNKNOWN", None`
  (line 222 is the explanatory comment) sits BEFORE line 224 `if publishes:` and
  the port-53 conflict return at line 226
  (`return "CONFLICT", "port_53_occupied_by_existing_listener"`). The receipt's
  "lines 221–223 ... before the publishes conflict branch" is exact.
- The new test (committed test file lines 398–417) uses dns_server_present=False,
  TWO valid occupants with mixed dns_owner (True/False), nexus_publishes_dns=True;
  asserts UNKNOWN / insufficient_observation / domains["dns_ownership"]=="UNKNOWN" /
  dns_ownership in unknown_domains / NO "conflicts" key / read-only flags False.
- Empirical mutation (evidence: mutation-experiment-l78.txt):
  * M0 committed: shape evaluates UNKNOWN, no conflicts key — test passes.
  * M1 rule deleted (lines 221–223 removed): shape evaluates CONFLICT with
    conflicts=["port_53_occupied_by_existing_listener"] — the new test WOULD FAIL.
    Discriminating, not tautological; the receipt's deletion claim is exactly right.
  * M2 rule reordered (moved after the publishes branch): NEW shape -> CONFLICT
    (new test fails); OLD line-320 shape (single occupant, publishes=False) still
    -> UNKNOWN (old test passes). The new case is therefore the ONLY committed
    oracle that pins the PRECEDENCE of fail-closed over conflict detection; the
    existing case (line 320, on dns_ownership_base defaults with publishes=False)
    can only detect rule deletion, not reordering. NOT a duplicate — it is a
    genuine second discriminator, and it also pins shape-independence (occupant
    count 2, mixed ownership, publication declared).

Q2 — AST import-set oracle. VERDICT: SOUND (two advisory notes, no weak verdict).
- The test (committed test file lines 424–438) imports
  scripts.management_topology_preflight, parses `module.__file__` source with
  ast.parse, walks ALL Import/ImportFrom nodes and pins the root-package set
  to exactly {"ipaddress"}; relative imports trip an explicit assertion
  (line 436). It genuinely parses the module source and pins the set.
- Resolution of `module.__file__`: the harness (scripts/safe_pytest.py main())
  puts SRC then ROOT on sys.path; the repository contains exactly ONE topology
  module (scripts/management_topology_preflight.py — no src/nexus or nexus/
  mirror copy exists at this pin), so the scan target is the reviewed blob.
- The review question's worry ("only top-level imports scanned") does NOT apply:
  ast.walk is a whole-tree traversal, so function-level imports are caught.
  Verified by simulation (mutation-experiment-l78.txt): added top-level
  `import subprocess` -> set becomes {ipaddress, subprocess} -> oracle FAILS;
  function-level `from pathlib import Path` inside a module function ->
  {ipaddress, pathlib} -> FAILS (detected); relative import -> AssertionError.
- Advisory note A (disclosure gap, minor): dynamic imports without an import
  statement (e.g. `__import__("subprocess")`, or importlib usage introduced
  WITHOUT the importlib statement being scanned... note: `import importlib`
  itself WOULD be caught; only bare `__import__`-style calls evade the scan) are
  not detected. The receipt/test comment "any added import in a future edit is
  deliberate and fails this test" is strictly true for import STATEMENTS only.
  For this pure, reviewed, single-import fixture module this is acceptable;
  flagged for disclosure only, no action required.
- Advisory note B (wording): the receipt's phrase "asserts the imported
  top-level module set" means root PACKAGE names (e.g. `import foo.bar` pins
  "foo"), not top-level SCOPE. The implementation is correct; the wording could
  be misread as the scope limitation that does not exist. Cosmetic.

Q3 — Commit discipline. VERDICT: SOUND.
- `git diff 56c80890^..56c80890 --stat`: 5 files, 348 insertions, 1 deletion —
  tests/test_management_topology_preflight.py (+58/-1), the L75 receipt
  (+116), and the three L75 evidence files (+59/+68/+48). Nothing else.
- `git diff --name-status`: exactly 4 additions (docs/evidence) + 1 modification
  (the test file). scripts/management_topology_preflight.py absent (blob identical
  pre/post: d2222714 at both parents); no resolver/register/CURRENT-STATUS file
  touched (last register commit remains b6b18a92, older).
- The single deletion is the old EOF line of the test file (no trailing newline);
  it is re-added verbatim with a newline. Within existing test code the ONLY
  change is the disclosed one-line `read_only_flags(result)` appended to
  test_diagnostic_vocabulary_is_closed_and_covers_every_conflict_code
  (committed line 383). All other 74-test content is untouched context in the
  diff hunk. The appended section (lines 386–438) adds exactly two new
  unparametrized test functions.

Q4 — Receipt accuracy. VERDICT: SOUND.
- Counts: my replay at 56c80890 gives 76 passed (primary) and 49 passed (adjacent),
  both exit 0, guard lines verbatim — matching the receipt's table exactly
  (evidence: test-output-l78.txt). 76 = 74 + 2 confirmed arithmetically: the two
  new functions are unparametrized (1 item each) and the committed diff removes
  no test items. The historical "46 baseline + 28 ND-05" split is inherited from
  the L71 receipt and was not independently recounted (not required; noted).
- Blob ids claimed (d2222714..., ecf410df...) verified via git rev-parse.
- Line citations verified: module 221–223 (exact); test appended section
  386–438 (comment block starts at 386, final assert at 438); prior single
  mutation case at line 320 (exact).
- Non-claims consistent: the commit touches no authority/acceptance surfaces; the
  module docstring still gates H5 real-DNS qualification (module lines 12–14);
  fixtures-only stance holds (module unchanged; new tests evaluate declarations
  and static source only); register/CURRENT-STATUS untouched (verified in Q3);
  receipt §7 explicitly disclaims independent review — which this L78 receipt
  supplies. Nothing in the commit overstates closure.

Q5 — Run. VERDICT: SOUND (reproduced).
- Harness exactly as specified, detached worktree H:\nexus-l78-wt at 56c80890:
  primary 76 passed / exit 0; adjacent 49 passed / exit 0; both guard lines
  ("Packaged imports: <repo>/src/nexus; offline guard active" and
  "Offline guard blocked events: []") present verbatim; no collection errors.
  Full verbatim capture: test-output-l78.txt.

Boundary confirmation (L78)
- Written by this lane, exactly:
  * docs/web-control-centre/independent-review-l78-receipt-20261211.md
  * docs/web-control-centre/evidence/independent-review-l78-20261211/
    (findings-l78.md, test-output-l78.txt, mutation-experiment-l78.txt,
     worktree-record-l78.txt)
- No source/test/doc file modified; no commits, no pushes (orchestrator is sole
  committer; these files are left UNCOMMITTED for the orchestrator); no docker;
  no app runs; no live deployment. The mutation experiment ran entirely in
  in-memory copies of the committed source from an approved temp-dir script.
- Other lanes' untracked artifacts (L69, L73) not read or acted on. Other lanes'
  worktrees (l41, campaign, l44, fullsuite, l73) observed only as names in
  `git worktree list` output at teardown; never entered or modified.
- Credential scan: see receipt §6 — no credential literals written or read.
