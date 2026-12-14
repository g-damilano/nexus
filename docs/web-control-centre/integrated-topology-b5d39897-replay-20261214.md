# Integrated full-suite replay at committed HEAD b5d39897 — receipt (2026-12-14)

**Verdict: DONE — one fresh exact-HEAD full guarded offline integration replay after the three
commits since `cb701560` (`c1f832ac` docs custody, `27876285` passive Linux topology
preflight collector, `b5d39897` packaged installed topology-preflight command / current-v2
six-entry integration). The known AMBIGUOUS-H12 10-node failed family is fully reproduced
(0 disappeared), but there is **1 NEW failed node**
(`tests/test_topology_installed_command.py::test_packaged_evaluator_keeps_the_frozen_byte_pin`)
whose earliest cause is identified by direct byte measurement (checkout line-ending smudge vs
the committed LF blob the frozen pin matches). The set is therefore NOT exactly equal to the
known 10; no exemption beyond the exact known set was applied. Passed 4899→4979 (+80); the
closure test still fails at the same node with the package measured at 113 members vs the
sealed inventory's 94. The campaign remains RED with a new failure family; no
READY/acceptance claim is made.**

## 1. Identity and isolation

- HEAD `b5d398971590239ef8235853237830151c1cb3bb`, branch `feature/web-control-centre-v01`,
  verified before and after the run. Commits under replay since baseline `cb701560`:
  `c1f832ac` (docs: backend replay and native artifact custody), `27876285` (passive Linux
  topology preflight collector), `b5d39897` (install topology preflight expert command).
- Fresh detached worktree at the exact commit:
  `C:\Users\giaco\AppData\Local\Temp\opencode\nexus-b5d39897-replay-20261214`
  (`git worktree add --detach`). No existing worktree reused or modified.
- Primary checkout preserved: HEAD/branch unchanged; stash sha `b65b6e51…a358` and reflog
  count 271 unchanged; `scripts/safe_pytest.py` SHA-256 identical before/after
  (`4a462e01…84ad`); static members identical (`app.js 05C4206A…`, `index.html E08008FC…`,
  `style.css 8E653835…` — matching prior custody values); zero tracked files modified, zero
  staged changes. The parked `tests/test_management_native_replace_transaction.py` is NOT
  present in the isolated worktree and could not enter collection.
- Untracked reconciliation (measured, not assumed): 22 pre-run worker paths → 30 post-run =
  22 pre-existing native-replace/option-b worker records + 3 native-topology-b5d39897-artifacts
  worker additions observed after the run + the 5 files this receipt wrote. Worker writes are
  disjoint legitimate additions, not drift.
- Isolated worktree finished **git-clean** (tracked state pristine; 0 `.pyc`/`__pycache__`);
  test-generated state stayed in harness-isolated tempdirs under the approved OpenCode temp.
- Mirror equality preserved at this HEAD: `src/nexus` 113 files, `nexus/` mirror 113 files,
  zero hash mismatches (per-file SHA-256 comparison). Inventory grew 111 → 113 with the two
  new topology modules and their mirrors.

## 2. Baseline resolution (exact receipts, not inference)

- Baseline receipt: `integrated-provider-cb701560-replay-20261214.md` — **10F/4899P/8skip/
  4deselected**, collected 4921, guard `[]`, native exit 1 at `cb701560`. The known-10 set is
  3 `a02` projection nodes + 3 `parent[*]` + 3 `batch[*]` batch-composition nodes + the
  closure node (`test_all_94_composed_package_members_and_mirrors_are_closed`).
- Comparison is by **actual normalized node-id set** against the baseline
  `failed-nodeids.txt`, with the worktree path prefix stripped; not counts alone.

## 3. Method (established invocation, executed once)

- Interpreter `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe` (3.12.10);
  observed stack: pytest 9.2.0, pytest-asyncio 1.5.0, loguru 0.8.0 (site-packages),
  aiohttp 3.14.5, cryptography 51.0.1 — same interpreter/stack as the baseline receipt.
- Real-loguru plugin `zt_real_loguru` at `H:\nexus-fullsuite-wt\zt_real_loguru.py`, SHA-256
  `c56915f7…9934` — **computed directly from current on-disk bytes before the run** (not
  transcribed from the baseline's corrected record). Preflight import check: the plugin
  resolves from the qualified path and `loguru.__file__` resolves to site-packages; no
  dummy-loguru collection path.
- Guard `scripts/safe_pytest.py` committed bytes `4a462e01…84ad` (worktree and primary
  identical); guard self-check **PASS (exit 0)**: asyncio internal socketpair permitted;
  application bind/connect/DNS/process blocked before execution.
- Environment: `PYTHONIOENCODING=utf-8`, `PYTHONPATH=H:\nexus-fullsuite-wt;<worktree>`,
  approved OpenCode TEMP/TMP, `PYTHONDONTWRITEBYTECODE=1` plus `-B`. **LOGR_FACTS
  provisioned fresh in the SAME shell as the full run** via
  `scripts.management_replay_preformat_provision.provision_logr_facts()` (facts dir
  `nexus-logr-facts-th964cia`; not a placeholder, not reused). Post-run the facts file exists
  (329 B), SHA-256 `497d4f8d…8cbab` — byte-identical to the baseline's recorded deterministic
  payload; the frozen preformat consumer node is not in the failed set.
- Preflight sequence: guard self-check → plugin/loguru import check → collect-only
  (**5002 total / 4998 selected, 4 deselected**, guard `[]`, exit 0) → full suite exactly once:

  ```text
  python -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests
  ```

  No arbitrary deselection, no skip waiver, no oracle/pin edits, no suite repetition (the run
  was executed once and its native results are final). The four canonical NETWORK_TESTS
  exclusions are unchanged; the 8 marker skips are unchanged. No collection errors; no unknown
  failures waived.

## 4. Actual result

**11 failed / 4979 passed / 8 skipped / 4 deselected**, 8 warnings, 306.25s; native exit 1;
guard blocked events `[]`; "Packaged imports: <repo>/src/nexus; offline guard active".
Best-effort tempdir cleanup PermissionError note — same known benign note as prior receipts;
exit code reflects the pytest result. Not a green result.

### Failed-set comparison — known 10 reproduced, +1 NEW (set NOT equal)

Normalized failed-node set vs the baseline known-10 (see
`evidence/integrated-topology-b5d39897-replay-20261214/failed-nodeids.txt`, all 11 listed):

- **All 10 known nodes present** — 3 `a02` projection pins, 3 `parent[*]`, 3 `batch[*]`
  batch-composition pins, and the closure node. **Disappeared: 0.** The 9 static projection
  pin failures carry the same signatures as the baseline (verified against the retained
  cb701560 full-run capture: identical drift values and hash pairs), so they are the same
  family, not new regressions. No sealed-pin re-freeze or oracle change was attempted
  (H12 stays RED).
- **New (1): `tests/test_topology_installed_command.py::test_packaged_evaluator_keeps_the_frozen_byte_pin`**
  — first observable because the test was added at `b5d39897`. Earliest cause measured by
  direct byte comparison (no waiver, no re-freeze):
  - committed blob of `src/nexus/management/topology_preflight.py` at `b5d39897`: LF, 17,766 B,
    SHA-256 `4B63F535…4435` — **exactly matches the test's frozen byte pin** (pin extracted
    mechanically from the test file at evidence-generation time).
  - the fresh detached worktree's on-disk bytes: CRLF, 18,169 B, SHA-256 `6173B305…DCE7C` —
    the checkout smudged text to CRLF (`core.autocrlf=true` + `.gitattributes` `* text=auto`),
    while `git status` still reports the worktree clean.
  - the primary checkout retains LF bytes on disk and matches the pin.
  - the test reads raw bytes without newline normalization, so the failure is
    checkout-environment-induced: committed content is correct, the worktree materialization
    is not. Recorded as a new failure family with its earliest cause; not waived, not exempted,
    oracle not weakened.

### Closure node — same node, now "113 vs 94"

The closure node fails at the same test as baseline: `src/nexus` now measures **113 files**
(baseline measured 111; `+src/nexus/management/topology_collector.py` and
`+src/nexus/management/topology_preflight.py`, mirrored in `nexus/`) versus the sealed
inventory's **94**. Inventory-closure mismatch, not a new regression. No re-freeze performed.

## 5. Population delta (measured from actual collect node ids + commit diff — not estimated)

Collected 4921 → 5002 (**+81**); selected 4917 → 4998 (+81); passed 4899 → 4979 (**+80**);
failed 10 → 11 (+1, the new byte-pin node); skipped 8 unchanged; deselected 4 unchanged.
`git diff --name-status cb701560..b5d39897 -- tests/` shows exactly 2 added test files and
3 modified files; per-file collected node counts from the actual collect captures attribute
the +81 exactly:

| File | Old | New | Δ | Basis |
|---|---|---|---|---|
| `tests/test_management_topology_collector.py` (added) | 0 | 65 | **+65** | counted from collect capture |
| `tests/test_topology_installed_command.py` (added) | 0 | 16 | **+16** | counted from collect capture |
| `tests/test_linux_server_package_current.py` (modified) | 40 | 40 | 0 | count-neutral rename (five→six entry targets) |
| `tests/test_management_entry_boundary.py` (modified) | 13 | 13 | 0 | count-neutral rename (boundary name) |
| `tests/test_management_topology_preflight.py` (modified) | 77 | 77 | 0 | modified content, same collected count |
| **Total** | | | **+81** | equals measured collected delta; no other file's count changed |

All 81 new nodes accounted: **80 pass** (65 collector + 15 installed-command) and **1 fails**
(the byte-pin node) — exactly the passed +80 / failed +1 deltas. Count-neutral node-id
changes measured from the collect captures: the two renames above, plus two
`test_management_integration.py` param ids whose runtime-epoch values differ between runs
(file not in the commit diff; both nodes pass in each run; net-new-id arithmetic 85 new −
4 vanished = 81, consistent).

## 6. Side effects and privacy

- Private artifacts (paths and hashes only; contents never published), machine-computed at
  save time (full 64-hex): full-run capture `…\nexus-b5d39897-replay-20261214-fullrun.txt`
  `9be33b4d…f9f2`; collect capture `…-collect.txt` `d69804ea…02eb`; guard-check `76390cbd…2082`;
  import-check `b8c38af9…f5d5`; pre-state `d918e892…6afb`; post-state `ce0d7e57…0c30`; facts
  file `497d4f8d…8cbab`. Full hashes and byte sizes are in `run-record.json` /
  `post-run-state.txt`.
- Custody limit stated honestly (same as the baseline's hash-correction erratum): the plugin
  pin is a current-disk recomputation before the run; historical execution hash is not
  independently proven beyond path/mtime continuity.
- No source/test/STATUS/register/builder/old-record edits by this replay; no staging or
  commits; no network, Docker, SSH, browser, worker/netns/OpenVPN, real profiles, credentials
  or live actions. Engine behavior was exercised only through existing unit-level seams and
  the guard. The isolated worktree is left as-is (tracked-clean at `b5d39897`).
- Writes by this replay: only this receipt and
  `evidence/integrated-topology-b5d39897-replay-20261214/` (new untracked files in the
  primary docs tree).

## 7. Gates

- **H12**: the unchanged known family is still RED (all 10 present); no automatic green
  exemption beyond the exact known set was applied — the new node keeps the campaign RED.
- **Campaign status: RED** with a **new failure family** (byte-pin, checkout line-ending
  interaction) recorded with its earliest cause. No real-driver/host/human sign-off, no
  READY claim. `Q01/G17` untouched. The topology collector/command commits are offline
  source/docs work; nothing here certifies live behavior or deployment.
- This replay attests committed `b5d39897` under the guarded offline harness only.

## Evidence index (`docs/web-control-centre/evidence/integrated-topology-b5d39897-replay-20261214/`)

- `run-record.json` — identity, isolation (pre/post untracked reconciliation), interpreter,
  plugin/guard/capture pins, environment, commands, exits, counts, same-shell LOGR_FACTS
  provisioning, mirrors, new-failure earliest-cause measurement.
- `failed-nodeids.txt` — all 11 normalized failed node ids (the known 10 plus the new one).
- `baseline-comparison.json` — set comparison vs the known-10, family counts, closure
  113-vs-94, population-delta attribution with per-file counts and count-neutral renames.
- `guard-and-summary.txt` — guard self-check output, import check, verbatim harness summary
  lines, plugin/guard hashes.
- `post-run-state.txt` — pre/post primary state, worktree state, mirror counts, private
  artifact paths/hashes.

## Correction (2026-12-14, same day, after receipt): source-policy repair for the NEW byte-pin failure family

**This correction changes nothing about the full-run result recorded above.** The full guarded
replay at `b5d39897` remains **11 failed / 4979 passed / 8 skipped / 4 deselected** (collected
5002, native exit 1, guard `[]`), and its records/counts/failed set stay immutable. The campaign
remains **RED**: the known-10 family remains held; no H12 refreeze, exemption, waiver, or
assertion/test-pipeline/skip normalization was applied anywhere. The narrow pass below is a
repair qualification, not a new full result; no green or 10F-equivalent state is inferred.

What was repaired (lead-authorized, bounded source-policy repair):

- **Repository-policy fix (not an oracle change):** `.gitattributes` gains a comment block and
  **exactly two root-anchored rules** — `/src/nexus/management/topology_preflight.py text
  eol=lf` and `/nexus/management/topology_preflight.py text eol=lf` — so both deliberately
  pinned mirrors check out LF under the existing `core.autocrlf=true`. No global Python/EOL
  change; no gitconfig edits; collector/defaults/runtime untouched. Applied append-only in the
  owned detached worktree (165 B → 536 B), then append-only to the primary checkout's
  `.gitattributes` (tracked-modified, unstaged; index stays empty).
- **Bounded fixture checkout (owned worktree only):** after a fresh `checkout-index --prefix`
  probe proved `eol=lf` is honored (LF 17766 B, sha `4B63F535…4435` == frozen pin), the two
  owned worktree files were removed and re-materialized with
  `git checkout-index -f -- <both explicit paths>`. Both paths now read `i/lf w/lf attr/text
  eol=lf`; on-disk raw bytes are LF 17766 B, sha256
  `4B63F53513CFD207FA33C108686BE3FE13AF159016B3A111686500ACD2E04435` == frozen pin ==
  `git cat-file blob d2222714…` bytes (blob identity True for both). Index blob OIDs unchanged;
  test files never touched; 0 `pyc`/`__pycache__`. The two `M` status flags on the preflight
  paths are conversion bookkeeping only (porcelain v2 index OID == worktree OID;
  `git diff --name-only` lists only `.gitattributes`).
- **Narrow qualification run (canonical 3.12 + offline guard, exactly 4 explicit nodes):** the
  byte-pin node (the former failure), the mirror byte-equality node, and the evaluator AST
  purity cases `test_module_imports_are_pinned_to_the_approved_stdlib_set` and
  `test_module_has_no_dynamic_import_or_code_execution_vectors` (names recovered from the b5
  test file). Result: **4 passed in 0.14 s, native exit 0, guard `[]`** — the former failure
  now passes against the LF-materialized packaged source (the guard puts `SRC` first on
  `sys.path`, so `nexus.management.topology_preflight` resolves to
  `<worktree>/src/nexus/management/topology_preflight.py`). Fresh `LOGR_FACTS` provisioned in
  the same shell (`nexus-logr-facts-mzaye3fa`; the facts file was not written because none of
  the 4 nodes emit loguru events — no exit impact). Guard self-check and plugin import checks
  are byte-identical to the full run's captures.
- **No acceptance derived:** this narrow pass qualifies the repair of one failure family; it is
  not a full-suite rerun, does not alter the 11-node failed set, and grants no
  READY/G17/H01/H9/H12 acceptance and no deployment/live claim. Full-suite re-qualification
  would require its own guarded full run.

Records added by this correction (same evidence directory):

- `source-policy-checkattr-and-byte-evidence.txt` — check-attr before/after, `ls-files --eol`
  ledger, blob OIDs, pre/post raw byte hashes, blob identity, worktree/primary state.
- `narrow-test-run.txt` — the 4 selected node ids, counts, native exit, guard, provisioning
  note, private capture paths/hashes, post-run custody.

Private captures (TEMP only; full hashes in the records above): pre-bytes `1470edab…6623`
(1547 B), blob-identity `9a284cc7…b821` (428 B), guard-check `76390cbd…2082` (118 B),
import-check `b8c38af9…5d5` (184 B), narrowrun `ad3cfa3f…900b` (905 B), post-state
`107e32a3…5047` (2028 B).

## Independent source-policy verification (2026-12-14, subagent outcome review — no full rerun)

- **Verdict: PASS_SCOPED_SOURCE_POLICY_ONLY.** Machine evidence: `evidence/integrated-topology-b5d39897-replay-20261214/eol-policy-independent-verification.json` (verdict, raw SHA-256s, blob OIDs, commands, actual results — all measured; producer chat not trusted).
- Re-measured from actual git/disk at b5d39897 (primary + owned worktree): `.gitattributes` append-only — original 5 lines incl. `*.sh text eol=lf` preserved in content (HEAD blob 160 B LF → 536 B on-disk CRLF; exact content prefix after EOL normalization); exactly two root-anchored `text eol=lf` rules added; no broad Python/EOL rule; no gitconfig edits; index empty in both.
- check-attr: both preflight mirrors `text: set / eol: lf` (primary + worktree); collector remains `text: auto / eol: unspecified` — unpinned worktree control still `w/crlf` (29,238 B, 641 CRLF pairs).
- Frozen pin: both mirrors, both checkouts = LF 17,766 B, CRLF=0, sha256 `4b63f535…4435` == `EVALUATOR_PIN_SHA256` (test line 26, asserted line 100); HEAD/index/clean-filter hash-object OID `d2222714…` for both mirrors; mirrors 113/113; tests/ untouched.
- Worktree `M` classification: only content change is `.gitattributes` (`git diff --name-only`); the two preflight `M` flags are stat/eol bookkeeping (porcelain v2 index OID == worktree OID; on-disk == pin == blob). Primary tracked-modified: `.gitattributes` only; stash `b65b6e51…`/reflog 271 unchanged.
- Independent canonical narrow rerun (3.12.10, guard self-check exit 0, plugin import exit 0, fresh same-shell LOGR_FACTS `nexus-logr-facts-nqskg3rz`): the 4 listed nodes **4 passed in 0.13s, native exit 0, guard `[]`**; post-run pyc/__pycache__ 0, HEAD/porcelain unchanged. NOT a full-suite rerun: the immutable 11F/4979P/8skip/4deselect result and known-10 RED family stand; no H12 refreeze, no acceptance, no deployment/live claim.
- Record-integration erratum: `narrow-test-run.txt` line 56 cites `source-policy-check-and-byte-evidence.txt`; the actual file is `source-policy-checkattr-and-byte-evidence.txt` (reported here, not edited by this review).

## Retention disposition (2026-12-14, post-commit gate review — append-only correction)

- Retained commit `a7ef2aafa43133ce2673ebfd61c5098f5ab1db6d` (parent `b5d398971590239ef8235853237830151c1cb3bb`, exact 16 paths: source policy + metadata + evidence/docs); all 113 runtime/test blobs unchanged. No amend/revert/push; history preserved; HEAD/index untouched by this disposition.
- Byte facts (re-measured): `git diff --check` exit 2; `guard-and-summary.txt` lines 1–16 carry the 16 diagnostic warnings plus 16 echoes — 32 array lines, NOT 32 warnings; stored raw 1023 B = 16 CRLF + 2 lone CR, raw SHA-256 `EBAA3B3414AF73A48FA98C69B2BB0F4C98A51614CB41983026BA73CEA04231F2`, committed == disk == pre-commit raw; summary data lines content-match the retained captures — authored headers/blanks/EOL make the composed summary NOT a raw copy.
- Process deviation preserved, NOT retroactively authorized: the original worker crossed the explicit STOP-on-unexpected-whitespace gate; no global whitespace exception and no guard weakening; future unexpected findings still STOP; future control (procedural clarification only, no new framework/file/test): commit jobs stage-and-report first, and the coordinator reviews actual gate exit/warnings before a SEPARATE explicit commit authorization — no worker self-qualification of unexpected findings, even apparently benign raw captures. Coordinator RETAIN after independent PASS_RETENTION_REVIEW — private pointer only, not a full incident-JSON copy: `C:\Users\giaco\AppData\Local\Temp\opencode\topology-campaign-integration-20261214\postcommit-gate-review.json` (9794 B, SHA-256 `00C4106A3C64C5596938D9A260E2312203629DEB846994F3D2D360E9897BBE5A`).
- Numbers unchanged, no new acceptance: full 11F/4979P/collected 5002, narrow 4P, native 92; no G00/G17, no READY, no all-gates-passed claim; earlier worker receipt assertions are not erased, corrected by this append. These two doc appends stay owned-pending for the next coherent source increment (not a correction-only commit).