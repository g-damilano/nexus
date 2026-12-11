# L78 receipt — independent review of topology oracle hardening 56c80890 (2026-12-11)

Lane L78 (VALIDATE). Independent single-reviewer review of the landed L75 BUILD
lane commit `56c80890` (oracle hardening of the ND-05 topology preflight tests).
Orchestrator is the sole committer: **no commits, no pushes** by this lane.
READ-ONLY review: no source/test/doc file modified, no docker, no app runs, no
live deployment. Findings are advisory to the orchestrator.

## 1. Pin and custody

- **Commit under review:** `56c80890ab9603427f3183abc66ea610f5ee64fe` —
  "test(topology): harden L71 advisories — second mutation case for
  contradiction rule + AST import-set oracle pinning {ipaddress}; 76 passed
  (74+2) + adjacent 49 passed, integrator-replayed; module byte-unmodified; no
  H5/H14 closure". Branch `feature/web-control-centre-v01`.
- **HEAD pinned at review start** (`git rev-parse HEAD`): the same commit
  `56c80890ab9603427f3183abc66ea610f5ee64fe`.
- **Module blob** `scripts/management_topology_preflight.py` =
  `d222271499feb84f7ca225eed410a7a890816416` — identical at `56c80890` and at
  `56c80890^` (`cd02c16d`): byte-unmodified by the commit, matching the id the
  L75 receipt claims.
- **Test blob** `tests/test_management_topology_preflight.py` =
  `ecf410df29675612e71eecbeacfa3a8bae5b6ee6` — matches the L75 receipt.
- All blob inspection via `git show 56c80890:<path>` / `git rev-parse`
  (committed blobs only). Concurrent-lane untracked artifacts (L69/L73 evidence
  dirs) were never read or acted on. At teardown the main worktree HEAD had
  moved to `98913cd9` (concurrent-lane commits); those commits are out of scope
  for this review.

## 2. Verdicts per review question

| # | Question | Verdict |
|---|---|---|
| 1 | Contradiction-rule second case: precedence + discrimination | **SOUND** |
| 2 | AST import-set oracle: real parse, exact pin | **SOUND** (2 advisory notes; no weak verdict) |
| 3 | Commit discipline: tests+docs only; existing assertions unmodified | **SOUND** |
| 4 | Receipt accuracy: counts, blob ids, line cites, non-claims | **SOUND** |
| 5 | Run: exact-harness replay at the pin | **SOUND** (76 passed + 49 passed, exit 0, guard lines verbatim) |

Details with blob/line citations in
`evidence/independent-review-l78-20261211/findings-l78.md`. Key points:

1. **Precedence is real and the new case is a genuine second discriminator.**
   Module blob lines 221–223 (`if not server_present and occupants:` →
   `return "UNKNOWN", None`) precede the `if publishes:` conflict branch at
   lines 224–228 (port-53 conflict return at 226). In-memory mutation replay:
   with the rule DELETED the new test's shape yields CONFLICT
   `port_53_occupied_by_existing_listener` (the test would FAIL — it is
   discriminating, not tautological); with the rule REORDERED after the conflict
   branch the new shape still yields CONFLICT (fails) while the existing
   line-320 case (one occupant, `nexus_publishes_dns=False`) still yields
   UNKNOWN (passes). The new case is therefore the only committed oracle that
   pins fail-closed PRECEDENCE over conflict detection, and it additionally pins
   shape-independence (two occupants, mixed `dns_owner`, publication declared).
   Not a duplicate of the existing case.
2. **The AST oracle parses the real module source and pins exactly
   `{"ipaddress"}`.** `module.__file__` resolves to
   `scripts/management_topology_preflight.py` (harness puts SRC then ROOT on
   sys.path; the repo contains exactly one topology module — no src/nexus or
   nexus/ mirror copy at this pin). `ast.walk` is a whole-tree scan, so the
   "only top-level imports" concern does NOT apply: simulation confirmed a
   top-level `import subprocess` fails the pin, a function-level
   `from pathlib import Path` inside a module function is detected and fails the
   pin, and relative imports trip the explicit assertion at test line 436.
   - Advisory A (minor, disclosure gap): dynamic import without an import
     statement (e.g. `__import__("subprocess")`) is not detected; the receipt's
     "any added import in a future edit ... fails this test" is strictly true
     for import statements only. Acceptable for this pure, reviewed, single-import
     fixture module; noted, no code change required.
   - Advisory B (cosmetic wording): the L75 receipt's "imported top-level module
     set" means root package names (e.g. `import foo.bar` pins `"foo"`), not scan
     scope. The implementation is correct; wording could be misread.
3. **Discipline verified:** `git diff 56c80890^..56c80890 --stat` = 5 files
   (test file +58/−1, L75 receipt +116, three evidence files +59/+68/+48);
   348 insertions, 1 deletion. The single deletion is the old EOF line (no
   trailing newline), re-added verbatim with a newline. The only change inside
   existing test code is the disclosed one-line `read_only_flags(result)` at
   committed test line 383; all other pre-existing test content is untouched
   diff context. Module/resolver untouched (blob identical across the commit);
   `UX-ACCEPTANCE-REGISTER-v1.json` / `CURRENT-STATUS.md` not in the diff (last
   register commit remains `b6b18a92`).
4. **Receipt counts reproduce:** 76 passed primary (74 pre-existing + 2 new;
   the two new functions are unparametrized and the diff removes no test items,
   so 74 pre-existing is arithmetically exact) and 49 passed adjacent, both
   exit 0 with both guard lines verbatim. Blob ids and line citations verified
   (module 221–223; appended test section 386–438; prior single mutation case at
   line 320). The historical "46 baseline + 28 ND-05" split is inherited from
   the L71 receipt and was not independently recounted (noted; not required).
   Non-claims consistent: no H5/H14 closure (module docstring lines 12–14 still
   gate real DNS/traffic qualification), fixtures-only stance unchanged, register
   untouched, single-agent status correctly disclaimed by the L75 receipt.
5. **Run record:** `evidence/independent-review-l78-20261211/test-output-l78.txt`;
   mutation replay: `mutation-experiment-l78.txt`; worktree lifecycle:
   `worktree-record-l78.txt`.

## 3. Boundary confirmation

Written by this lane, exactly:
- `docs/web-control-centre/independent-review-l78-receipt-20261211.md` (this receipt)
- `docs/web-control-centre/evidence/independent-review-l78-20261211/`
  (`findings-l78.md`, `test-output-l78.txt`, `mutation-experiment-l78.txt`,
  `worktree-record-l78.txt`)

Untouched: all source/test/doc files (module, resolver, register, other
receipts, other lanes' in-flight artifacts). No commits, no pushes — files are
left uncommitted for the orchestrator (sole committer). No docker, no app runs,
no live deployment. The mutation replay ran only on in-memory copies of
committed source from a script in the approved temp dir. Scratch worktree
`H:\nexus-l78-wt` (detached at `56c80890`) was removed with
`git worktree remove --force` and its absence verified.

## 4. Credential scan

- Commit diff scanned for credential-shaped literals (password/secret/token/api
  key/Bearer/private-key headers): the only hits are the L75 receipt's own
  §6 prose naming the pre-existing placeholder test canaries — zero credential
  literals introduced by the commit. Canary strings are not reproduced here.
- Files written by this lane scanned with the same patterns: zero hits.
- No credential literals were read, written or echoed during this review.

## 5. Non-claims

- Single-reviewer review of ONE commit at ONE pin; not a full-suite replay
  (primary + adjacent preflight suites only); not a campaign-level
  requalification.
- No register change; no acceptance by inference; no H5/H14 closure — real DNS/
  traffic qualification and live Pi-hole interoperability remain authority-gated.
- Findings are advisory to the orchestrator; the two Q2 advisory notes are
  disclosure/wording items, not defects requiring code change.
- The 46+28 historical test split was not independently recounted (inherited
  from the L71 receipt).

## 6. Evidence directory

`docs/web-control-centre/evidence/independent-review-l78-20261211/`:
- `findings-l78.md` — per-question findings with blob/line citations and boundary confirmation
- `test-output-l78.txt` — both suite runs captured verbatim with guard lines and exit codes
- `mutation-experiment-l78.txt` — in-memory mutation replay (script + verbatim output + interpretation)
- `worktree-record-l78.txt` — worktree creation/use/teardown record
