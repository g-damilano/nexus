# Independent review — ND-04 no-login-posture contract `3f4c643b` (lane L70, VALIDATE)

Receipt: NEXUS-INDEPENDENT-REVIEW-L70-20261211-01
Date: 2026-12-11. Branch `feature/web-control-centre-v01`. This lane committed
nothing (orchestrator is sole committer); the receipt and evidence dir below are
the only writes.

## Pins

- HEAD at review start: `6a174d2e752df97249a91700d0faaf15dcc2e784`; commit under
  review `3f4c643b81313735b494f647c27db13ede875c9f` (parent `d8cafba7...`), 2 commits
  behind head at start. Branch advanced to `bd0ec57b...` during review from
  concurrent lanes; review target stayed at the committed `3f4c643b` blobs.
- All review reads used `git show 3f4c643b:<path>` committed blobs. The concurrent
  working-tree edits (L63 topology-preflight files) and L45c evidence dirs were
  never read or altered.
- Blob pins, identity checks and commit file scope: `evidence/independent-review-l70-20261211/pins-l70.txt`.

## Scope of review

Independent single-agent review of the landed ND-04 commit: `scripts/management_no_login_posture.py`
(contract `nexus.no-login-posture/1`), `tests/test_management_no_login_posture.py` (42 tests),
the L64 receipt and its evidence dir. This supplies the independent review the L64
receipt explicitly disclaimed ("single-agent lane; no independent review claimed").

## Per-question verdicts (details with blob/line citations: `evidence/.../findings-l70.md`)

| # | Question | Verdict |
|---|---|---|
| 1 | Oracle strength | **SOUND** |
| 2 | Consumption discipline | **SOUND** |
| 3 | Spec fidelity | **SOUND** |
| 4 | Non-claim consistency | **SOUND** |
| 5 | Test replay (optional) | **PASS — 42 passed, exit 0** |

1. **Oracle strength — SOUND.** Every one of the six return paths of
   `evaluate_access_attempt` is exercised; the denial-only invariant is asserted with
   exact-outcome membership plus a serialized `gate_not_required`-absence check, and
   `OUTCOMES` is pinned to four values. The all-False FLAGS invariant is asserted with
   identity (`is False`) across all four evaluators and the combined projections, with
   `len(FLAGS)==9` pinned. Fail-closed behavior for ambiguous/truthy-non-bool/unknown
   inputs is directly tested. No tautological tests; the two vocabulary tests are
   drift-pinning by design. Empirically confirmed in the scratch worktree: mutation
   probe 1 (emit `GATE_NOT_REQUIRED`) -> `1 failed, 41 passed`, exit 1; mutation
   probe 2 (flip `no_login_ready` to True) -> `3 failed, 39 passed`, exit 1
   (`evidence/.../mutation-probes-l70.txt`). Minor unpinned items (do not weaken the
   verdict): `project_disclosure_binding`'s non-dict `observed` branch (module
   lines 319-322) has no test; `_assert_denied_authority` iterates the module's own
   FLAGS tuple, so a hypothetical extra True flag key outside FLAGS would pass
   (currently impossible — flags are built solely from the FLAGS comprehension).

2. **Consumption discipline — SOUND.** The frozen resolver is imported once
   (module line 39), called read-only (line 249), and its denials are carried
   forward; server-pair `PROTECTED_PATH_GATE_REQUIRED` derives from the resolver's
   own `target_access`/`required_gates` output (preflight lines 47, 55-59), never
   locally re-decided. Blob-hash identity across `3f4c643b^ -> 3f4c643b` verified for
   `management_deployment_preflight.py` (c51168e3...), `management_deployment_lifecycle.py`
   (035a567c...) and the UX acceptance register (6b812c13...); the commit touches 10
   files, all additions. Minor notes: the module mirrors the resolver's PAIRS set
   locally (module lines 46-47, disclosed as echo-only; drift is fail-closed both
   directions), and `TRUSTED_LOCAL_PAIR` (line 51) is documentation-only, unused in
   module logic.

3. **Spec fidelity — SOUND.** DEPLOYMENT-SPECIFICATION.md lines 69 (loopback
   no-routine-login mode; host/origin/CSRF boundary; malicious-website and
   LAN/remote denial; no login-free remote admin), 71 (Expert toggle grants no
   privileges — `privileges_granted` hardcoded False in all six disclosure return
   paths), 108 (ND-01 "no unintended login removal" gate) and 111 (ND-04 gates
   G06/G07/G09/G13/G14, negative remote/origin tests, unchanged protected server
   path) all match the code's vocabulary exactly; CURRENT-STATUS.md lines 21-22
   quote verified. The module understates rather than overstates: it explicitly
   disclaims readiness, auth-switch and acceptance, and lists the qualified-run
   obligations as remaining.

4. **Non-claim consistency — SOUND.** No auth switch (pure module, no server/route
   imports, flags hardcoded False); no H4 closure (PENDING_AUTHORIZATION, gates open);
   register blob byte-identical; 42-test count and section split (14/3/8/6/4/4/3)
   match the receipt; the disclosed post-first-run corrections are visible in the
   committed artifacts (expert fallback matches `nexus.local-journey/1` semantics,
   verified against the pinned local-journey blob; both formerly-duplicate test names
   now exist distinctly). Regression counts corroborated by function/parametrize
   counts at the pin (local-journey 30; preflight 15+8 parametrize; package 11+4)
   but not replayed by this lane. No claim in the receipt is unsupported by the
   committed code. Dispatch-wording note: "project_disclosure_transition" does not
   exist; the receipt never claims it.

5. **Test replay — PASS.** Detached scratch worktree at `H:\nexus-l70-wt` on
   `3f4c643b`; exact harness
   `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_no_login_posture.py`
   -> `42 passed in 0.09s`, exit 0, guard lines `Packaged imports: <repo>/src/nexus;
   offline guard active` and `Offline guard blocked events: []` present verbatim
   (`evidence/.../test-replay-l70.txt`). Matches the landed receipt exactly.

## Credential scan

CLEAN. Pattern scan (URL-userinfo passwords, PEM headers, assignment-style secrets,
AWS/GitHub/OpenAI token shapes) over the committed module, test, receipt and text
evidence blobs found no credential literals; the only credential-shaped strings are
the disclosed fixture canaries on `.invalid` (test lines 55-65)
(`evidence/.../credential-scan-l70.txt`). No credential literals written by this lane.

## Worktree disposition

Created `git worktree add --detach H:\nexus-l70-wt 3f4c643b`; used for the replay and
two mutation probes (each restored via `git checkout --`; worktree status verified
empty); removed with `git worktree remove --force H:\nexus-l70-wt`; verified absent
(`Test-Path` False, gone from `git worktree list`)
(`evidence/.../worktree-lifecycle-l70.txt`).

## Boundary confirmation

Written by this lane, exactly: `docs/web-control-centre/independent-review-l70-receipt-20261211.md`
and `docs/web-control-centre/evidence/independent-review-l70-20261211/` (pins, findings,
test replay, mutation probes, credential scan, worktree lifecycle). No source, test or
other doc file modified; no docker; no app runs beyond the isolated test replay in the
scratch worktree; no commits or pushes.

## Non-claims (explicit)

- Single-reviewer independent review of one commit (`3f4c643b`); not a full-suite
  replay — only the ND-04 suite was re-run; regression suites were corroborated by
  count, not executed.
- No register change; no H4/Q-closure; no gate advancement (G06/G07/G09/G13/G14 remain open).
- No live/deployment/native-method authority exercised or implied.
- Mutation probes ran only inside the disposable scratch worktree at the pinned commit;
  the committed blobs and the main working tree were not modified.
- Findings are review observations at the pin; they do not certify future commits on
  the branch (head moved to `bd0ec57b...` during review from concurrent lanes).
