# Independent review L77 — no-login oracle pin `cd02c16d` (lane L77, VALIDATE)

Receipt: NEXUS-INDEPENDENT-REVIEW-L77-20261211-01
Date: 2026-12-11. Branch `feature/web-control-centre-v01`. Orchestrator is the
sole committer; this lane committed and pushed nothing. READ-ONLY review: no
source/test/doc file of the campaign was modified; the only writes are this
receipt and the evidence dir below. No docker; no live/deployment activity.

## Pins (recorded by this lane)

- Branch HEAD at review start: `56c80890ab9603427f3183abc66ea610f5ee64fe`
  (`feature/web-control-centre-v01`).
- Commit under review: `cd02c16df08e238c8cac2e71365d20a8b77c8982`
  ("test(ND-04): pin project_disclosure_binding non-dict branch per L70
  finding — …"). Verified an ancestor of HEAD (`git merge-base --is-ancestor`
  exit 0, re-verified at teardown). The branch advanced during the review with
  orchestrator commits (`56c80890` → `210aac99` → `98913cd9` → `ec1c24a4` at
  teardown); none touch the files under review.
- Module blob `scripts/management_no_login_posture.py`: `bb2d0747f542fe18bb73ae20d09b0eb5d1cc552b`
  — identical at `cd02c16d^`, at `cd02c16d`, and at current HEAD (byte-unmodified
  through the present). `git cat-file -t` confirms `bb2d0747…` is a **blob**,
  not a commit (relevant to Q4).
- Test file blobs: parent `01cb0ce1b09df5a0ada9ad5e7b89f348d1a06e01` →
  commit `d2acab4188c4cb4315f3dd6e69186f79148cf912`.
- Scratch worktree: `H:\nexus-l77-wt`, detached at `cd02c16d`; removed at the
  end with `git worktree remove --force` (record in
  `evidence/independent-review-l77-20261211/worktree-teardown-l77.txt`).

All committed blobs reviewed via `git show cd02c16d:<path>` from the main repo;
the detached worktree was used only for the test run. Concurrent lanes'
untracked dirs (L69 receipts/evidence, L73 evidence) were not read or acted on.

## Q1 — Observation veracity: SOUND

Traced the committed module (`git show cd02c16d:scripts/management_no_login_posture.py`):

- Non-dict branch, lines 319–322: `if not isinstance(observed, dict): return
  dict(result, mode="simple", posture="fail_closed_default",
  expert_disclosure_eligible=False, privileges_granted=False,
  code="fail_closed_default")` where `result = dict(_base_result())` (line 318).
- `_base_result()` (lines 119–133) is a static dict literal: contract
  `nexus.no-login-posture/1`, `host_qualification="PENDING_AUTHORIZATION"`,
  `pending_gates=("G06","G07","G09","G13","G14")`, `live_posture_changed=False`,
  `transition_authorized=False`, full `REMAINING_OBLIGATIONS`, and `flags` = all
  9 `FLAGS` set False. No input dependence, no exception path.
- All 8 claimed shapes (`None`, `str`, `int`, `float`, `list`, `bool`, `bytes`,
  `set`) fail `isinstance(x, dict)`; none is a dict subclass (`bool` subclasses
  `int`, `bytes` does not subclass `str` — irrelevant to a dict check). The
  branch body is pure dict construction. **Uniform fail-closed outcome for all
  8 shapes, never raises — claim verified against the committed code.**
- Advisory (outside the claim's scope, not a defect): a **dict subclass** (e.g.
  `collections.OrderedDict`) passes `isinstance(observed, dict)` and takes the
  dict path, where a missing `disclosure` key yields `posture="simple_default"`
  (lines 325–328), not `fail_closed_default`. The tests and receipt scope the
  claim to the 8 non-dict shapes only, so this is consistent — but the
  uniformity claim must not be generalized to dict subclasses. Likewise
  `bytearray`/`memoryview`/custom classes are uncovered non-dict types that
  would behave identically (same `isinstance` outcome), so no different path
  exists among plain non-dict types.
- Consistency check: `project_no_login_transition` (line 370–371) guards with
  `declared if isinstance(declared, dict) else {}`, so the combined path never
  forwards a non-dict into `project_disclosure_binding` — no hidden divergence.

## Q2 — Oracle strength: SOUND (two advisory notes)

Read the 3 committed tests (tests/test_management_no_login_posture.py, section 8,
lines 480–522 at blob `d2acab41`):

1. `test_l70_nondict_observed_fails_closed_uniformly` — asserts exact literals
   (`mode=="simple"`, `posture`/`code=="fail_closed_default"`,
   `expert_disclosure_eligible is False`, `privileges_granted is False`) for all
   8 shapes. **Fails if the branch raises** (exception propagates through the
   call), **if it echoes observed content** (e.g. echoing the `"expert"` string
   as mode/posture breaks the literal equality), **or returns a permissive
   verdict** (posture/eligibility mismatch). Assertions compare against fixed
   literals, not against the input — not tautological.
2. `test_l70_nondict_observed_carries_denied_authority` — `_assert_denied_authority`
   (test lines 102–108) checks contract, `host_qualification`, `pending_gates`,
   `live_posture_changed is False`, and all 9 flags False for every shape.
   Advisory: this helper compares against **module constants**
   (`CONTRACT`, `HOST_QUALIFICATION`, `PENDING_GATES`, `FLAGS`), so in isolation
   it is vocabulary-relative — if the module shrank `PENDING_GATES` or `FLAGS`,
   test 2 alone would still pass. The absolute anchors exist in the pre-existing
   `test_vocabulary_constants_are_bounded` (test lines 446–465: exact
   `PENDING_GATES` tuple, `len(FLAGS)==9`, exact contract id), so the suite as a
   whole is anchored; test 2 is not a tautology but is only as strong as section 7.
3. `test_l70_nondict_observed_never_raises_and_never_echoes` — inputs
   `HOSTILE_CANARIES[3]` (credential-shaped URL canary), `HOSTILE_CANARIES[5]`
   (raw-log canary) and `object()`; asserts posture and `_assert_no_canaries`
   (test lines 72–75: serializes the result via `json.dumps(..., default=str)`
   and asserts none of the 9 canary strings appears). **Genuine for the string
   inputs**: an echo of observed content would place the canary text in the
   serialized blob and fail. Advisory: for `object()` the echo check is
   vacuous (its repr contains no canary) — that arm is shape-only; string-echo
   detection is carried by tests 1 and 3's string arms, so the gap is covered
   in-suite.

Mutation robustness was assessed statically (strict literal assertions on a pure
function); no live mutation testing was performed (read-only mandate). No
tautology found in any of the 3 tests.

## Q3 — Commit discipline: SOUND

`git diff cd02c16d^..cd02c16d --stat`: 6 files, **256 insertions(+), 0
deletions**. Changed paths (name-only): the test file, the receipt, and 4
evidence files. `scripts/management_no_login_posture.py`, the frozen resolver
(`scripts/management_deployment_preflight.py`) and the acceptance register are
**not** in the changed set. The test-file diff is a single hunk
`@@ -476,3 +476,47 @@` appending section 8 at end-of-file — append-only; the
existing 42 tests are byte-preserved (test count verified: 42 at `cd02c16d^`,
45 at `cd02c16d`). The committed evidence `test-diff-l74.txt` matches the real
diff (same blob pair `01cb0ce1..d2acab41`, same hunk).

## Q4 — Receipt accuracy: SOUND on substance, WEAK on one pin label

Verified against committed code:

- **Counts**: 45 = 42 + 3 confirmed by function counts at both pins and by this
  lane's replay (45 passed, 0 failed — zero regressions). ✓
- **Uniform fail-closed observation**: matches the traced module behavior (Q1). ✓
- **Module byte-unmodified**: blob `bb2d0747…` identical at parent, commit and
  current HEAD. ✓ (The lane's own `module-unmodified-l74.txt` shows the same.)
- **Non-claims all hold**: no auth switch (module untouched, pure fixture-only
  seam — module lines 1–38, 29–37); no H4 closure / gate advancement
  (`PENDING_GATES` unchanged at G06/G07/G09/G13/G14, module line 107); fixture-only
  (all test inputs are literals/fixtures, no host observation); register
  untouched (not in changed file set); "only the no-login suite replayed" is
  consistent with the commit touching no other suite. ✓
- **WEAK (advisory, mislabeled pin)**: the receipt's "Pin" section states
  "HEAD at lane start (pin recorded): `bb2d0747f542fe18bb73ae20d09b0eb5d1cc552b`",
  and the observed-behavior note states "Pin: HEAD bb2d0747…". `git cat-file -t`
  proves `bb2d0747…` is a **blob** hash (the module blob), not a commit hash —
  the lane-start HEAD pin is conflated with the module blob hash. The same
  conflation appears in the committed test-file comment ("behavior observed at
  HEAD bb2d0747f542fe18bb73ae20d09b0eb5d1cc552b", tests section 8 header). The
  substance (module invariance, final-verification HEAD `0fefb182…` which is a
  real commit) is unaffected; recommend the orchestrator relabel these as
  "module blob at lane start" in a future doc commit. No other claim in the
  receipt is contradicted by the committed code.

## Q5 — Test replay: SOUND

In the detached scratch worktree at `cd02c16d` (`H:\nexus-l77-wt`), exact
harness:
`$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_no_login_posture.py`

Result: **45 passed, exit code 0** (capture in
`evidence/independent-review-l77-20261211/test-run-l77.txt`). Guard lines
present verbatim: `Packaged imports: <repo>/src/nexus; offline guard active`
and `Offline guard blocked events: []`. The only warning is the pre-existing
pytest-asyncio `asyncio_default_fixture_loop_scope` deprecation, identical to
the lane's recorded output — not a regression.

## Verdict summary

| Question | Verdict |
|---|---|
| Q1 observation veracity | SOUND (advisory: dict-subclass uniformity out of scope) |
| Q2 oracle strength | SOUND (advisories: test 2 vocabulary-relative, anchored by section 7; `object()` echo arm shape-only) |
| Q3 commit discipline | SOUND |
| Q4 receipt accuracy | SOUND on substance; WEAK on one mislabeled pin (blob recorded as HEAD) |
| Q5 test replay | SOUND (45 passed, exit 0) |

## Non-claims (explicit)

- Single-reviewer independent review of one commit (`cd02c16d`); not a full-suite
  replay, not a regression-population run, not mutation-tested.
- No acceptance register, ledger or CURRENT-STATUS change; no H4/Q-closure; no
  gate advancement; no method certification or human acceptance by inference.
- No auth switch, no live/deployment/native-method activity, no docker.
- Findings are advisory to the orchestrator (sole committer); nothing was
  committed or pushed by this lane.

## Credential scan

CLEAN. This lane wrote no credential literals. The receipt and evidence reference
hostile canaries only by index (`HOSTILE_CANARIES[3]`, `[5]`); the pre-existing
fixture canaries (test lines 55–65, `.invalid` domains) are disclosed fixtures,
not credentials, and were not reproduced in full in this lane's files.
