# Integrated full-suite replay at committed HEAD cb701560 — receipt (2026-12-14)

**Verdict: DONE — one fresh exact-HEAD full guarded offline integration replay after the four
backend source commits (`e7cfac5e` local provider transport, `6677e856` namespace-worker DNS
isolation, `87f0f977` isolated provider-sample-verifier candidate, `cb701560` typed sample
rejection outcomes). The AMBIGUOUS-H12 10-node failed family is EXACTLY unchanged (0 new,
0 disappeared); passed 4774→4899 (+125, every new node passes); the closure test still fails
at the same node with the new package measured at 111 members vs the sealed inventory's 94.
The campaign remains RED; no READY/acceptance claim is made.**

## 1. Identity and isolation

- HEAD `cb7015604b92015ad428d77c6ed3958aa77a9ccf`, branch `feature/web-control-centre-v01` —
  verified before and after the run. Commits under replay since baseline `45498146`:
  `0ca1637c` (Option B replay receipt), `e7cfac5e` (local provider transport), `6677e856`
  (namespace-worker DNS isolation), `87f0f977` (provider-sample-verifier candidate),
  `cb701560` (typed sample rejection outcomes).
- Fresh detached worktree at the exact commit:
  `C:\Users\giaco\AppData\Local\Temp\opencode\nexus-cb701560-replay-20261214`
  (`git worktree add --detach`). No existing worktree reused or modified.
- Primary checkout preserved: HEAD and branch unchanged; the same 10 untracked paths (parked
  native-replace work, incl. `probe-debug.js` inside the option-b retest evidence path) are
  byte-untouched; `scripts/safe_pytest.py` SHA-256 identical before/after
  (`4a462e01…84ad`); static members identical (`app.js 05C4206A…`, `index.html E08008FC…`,
  `style.css 8E653835…` — matching the baseline receipt §1 custody values). The parked
  `tests/test_management_native_replace_transaction.py` is NOT present in the isolated
  worktree and could not enter collection.
- Isolated worktree finished **git-clean** (tracked state pristine); test-generated state stayed
  in harness-isolated tempdirs under the approved OpenCode temp.
- Mirror equality preserved at this HEAD: `src/nexus` 111 files, `nexus/` mirror 111 files,
  zero hash mismatches (per-file SHA-256 comparison).

## 2. Baseline resolution (exact receipts, not inference)

- Baseline receipt: `integrated-option-b-45498146-replay-20261214.md` — **10F/4774P/8skip/
  4deselected**, collected 4796, guard `[]`, native exit 1 at `45498146`. The 10-node set is
  the 7 baseline sealed-pin nodes plus the 3 recorded style.css drift nodes (receipt §4 list).
- Comparison is by **actual normalized node-id set equality**, not counts alone.

## 3. Method (established invocation, executed once)

- Interpreter `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe` (3.12.10);
  observed stack: pytest 9.2.0, pytest-asyncio 1.5.0, loguru 0.8.0, aiohttp 3.14.5,
  cryptography 51.0.1 — same interpreter/stack as the baseline receipt.
- Real-loguru plugin `zt_real_loguru` at `H:\nexus-fullsuite-wt\zt_real_loguru.py`, SHA-256
  `c56915f7…9934`. Preflight import check: the plugin resolves from the qualified path and
  `loguru.__file__` resolves to site-packages (the `tests/__init__.py` dummy is a no-op). No
  dummy-loguru collection path.
- Guard `scripts/safe_pytest.py` committed bytes `4a462e01…84ad`; guard self-check **PASS
  (exit 0)**: asyncio internal socketpair permitted; application bind/connect/DNS/process
  blocked before execution.
- Environment: `PYTHONIOENCODING=utf-8`, `PYTHONPATH=H:\nexus-fullsuite-wt;<worktree>`,
  approved OpenCode TEMP/TMP. **LOGR_FACTS provisioned fresh in the SAME shell as the full
  run** via `scripts.management_replay_preformat_provision.provision_logr_facts()`
  (facts dir `nexus-logr-facts-n9munb84`; not a placeholder, not reused). Post-run the facts
  file exists (329 B), SHA-256 `497d4f8d…8cbab` — byte-identical to the baseline's recorded
  deterministic payload; the frozen preformat consumer node is not in the failed set.
- Preflight sequence: guard self-check → plugin/loguru import check → collect-only
  (**4917/4921 collected, 4 deselected**, guard `[]`, exit 0) → full suite exactly once:

  ```text
  python -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests
  ```

  No arbitrary deselection, no skip waiver, no oracle/pin edits. The four canonical
  NETWORK_TESTS exclusions are unchanged (observability metrics server, runtime upstream
  proxy, two OpenVPN spawn probes — both still present and deselected); the 8 marker skips
  are unchanged from the baseline. No collection errors; no unknown failures waived.

## 4. Actual result

**10 failed / 4899 passed / 8 skipped / 4 deselected**, 8 warnings, 313.27s; **native exit 1**;
guard blocked events `[]`; "Packaged imports: <repo>/src/nexus; offline guard active".
Best-effort tempdir cleanup PermissionError note — same known benign note as prior receipts;
exit code reflects the pytest result. Not PASS.

### Floor comparison — exact 10-node set equality

Normalized failed-node set is **exactly equal** to the baseline 10-node set (see
`evidence/integrated-provider-cb701560-replay-20261214/failed-nodeids.txt`): 3 `a02`
projection nodes, 3 `parent[*]` batch nodes, 3 `batch[*]` nodes, and
`test_all_94_composed_package_members_and_mirrors_are_closed`. **New failures: 0.
Disappeared: 0.** Family counts unchanged (3/3/3/1). The static-member hashes remain the
recorded style.css/app.js/index.html drift values; no sealed-pin re-freeze or oracle change
was attempted (H12 stays RED).

### Closure node — "111 vs 94", same node still failing

The closure node fails at `tests/test_management_batch_composition.py:117`
(`assert actual == set(expected)`): the actual `src/nexus` package now measures **111 files**
(the new `src/nexus/providers/local_transport.py`, `src/nexus/management/provider_sample_verifier.py`
and other members beyond the sealed inventory) versus the evidence-chain expected set of
**94**. Same node as baseline, now measured against the grown package; the failure is the
inventory-closure mismatch, not a new regression. No re-freeze was performed.

## 5. Population delta (measured, attributed — not estimated)

Collected 4796 → 4921 (**+125**); selected 4792 → 4917 (+125); passed 4774 → 4899 (+125);
skipped 8 unchanged; deselected 4 unchanged. `git diff --name-status 45498146..cb701560 -- tests/`
shows exactly 3 added test files and 1 modified file; per-file collected node counts from the
preflight capture attribute the +125 exactly:

| File | Nodes | Basis |
|---|---|---|
| `tests/test_namespace_worker_dns_isolation.py` (added) | 7 | counted from collect capture |
| `tests/test_provider_local_transport.py` (added) | 23 | counted from collect capture |
| `tests/test_provider_sample_verifier.py` (added) | 87 | counted from collect capture |
| `tests/test_connection_executor.py` (modified, P6 append) | +8 | 1 typed-rejection test + 3-case param + 3-case param + 1 completed-sequence test, from the diff |
| **Total** | **+125** | equals measured collected delta |

Every added node passes (passed +125, failed unchanged). The prior +125 estimate is
confirmed by measurement.

## 6. Side effects and privacy

- Private artifacts (paths and hashes only; contents never published): full-run capture
  `…\Temp\opencode\nexus-cb701560-replay-20261214-fullrun.txt` SHA-256 `8b4a4b12…f42`;
  collect capture `…-preflight-collect.txt` SHA-256 `69a0670a…de`; pre/post state captures in
  the same temp dir; facts dir `nexus-logr-facts-n9munb84` (file SHA `497d4f8d…8cbab`).
- No source/test/STATUS/register edits by this replay; no staging or commits; no network,
  Docker, SSH, browser, worker/netns/OpenVPN, real profiles, credentials or live actions.
  Engine behavior was exercised only through the existing unit-level fake seams and the
  guard; root-privilege checks remained mocked, never real privileged calls.
- Writes by this replay: only this receipt and `evidence/integrated-provider-cb701560-replay-20261214/`
  (new untracked files in the primary docs tree; the isolated worktree remains tracked-clean).

## 7. Gates

- **H12** (10-node AMBIGUOUS sealed-pin family): unchanged, still RED at this HEAD.
- **Campaign status: RED.** No real-driver qualification, no installed/host/human sign-off,
  no READY claim. `Q01/G17` untouched. The four backend commits add isolated candidate
  source/tests only; nothing here certifies live behavior or deployment.
- This replay attests committed `cb701560` under the guarded offline harness only.

## Evidence index (`docs/web-control-centre/evidence/integrated-provider-cb701560-replay-20261214/`)

- `run-record.json` — identity, isolation, interpreter/plugin/harness hashes, environment,
  guard/collect/full-run commands, exits, counts, same-shell LOGR_FACTS provisioning, mirrors.
- `failed-nodeids.txt` — the 10 normalized failed node ids.
- `baseline-comparison.json` — baseline resolution, set-equality result, family counts,
  population-delta attribution, closure 111-vs-94 detail.
- `guard-and-summary.txt` — guard self-check output and verbatim harness summary lines.
- `post-run-state.txt` — pre/post primary state, worktree state, mirror counts, private
  artifact paths/hashes.

## Correction note (2026-12-14, post-receipt transcription repair)

Three recorded hash strings in the evidence files were transcription errors and were corrected
in place with machine-recomputed values (SHA-256 over the retained private capture bytes at the
approved temp paths recorded in `run-record.json`, and over the current on-disk bytes of the
`H:\nexus-fullsuite-wt\zt_real_loguru.py` plugin: the observed path/mtime (2026-12-09) supports
continuity, but the retained captures contain no explicit plugin hash, so the historic execution
hash is not independently proven (see `hash_correction_20261214` in `run-record.json`): (1) the full-run capture
hash, recorded as a 65-hex string in `run-record.json` and `post-run-state.txt`; (2) the collect
capture hash, recorded as a truncated 48-hex string in `run-record.json` only (`post-run-state.txt`
already carried the correct 64-hex value); (3) the plugin hash, recorded with a 3-char substitution.
Prior erroneous values are preserved verbatim in `run-record.json` under
`hash_correction_20261214`, with the recomputation source stated. The same erroneous plugin value
also appeared in `guard-and-summary.txt` line 16 and has since been corrected there under the
same authorization; all three published copies are corrected, none outstanding. Short prefix quotations in this receipt remain consistent with the corrected values.
No test or build rerun; outcomes unchanged: 10F/4899P/8skip/4deselect, collected 4921, guard [];
no new claims.
