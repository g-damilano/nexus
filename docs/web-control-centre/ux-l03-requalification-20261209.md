# L03 Requalification Receipt — 2026-12-09

**Lane:** Bounded REQUALIFICATION/EVIDENCE only. Single-agent work; **no independent-agent review claimed**. This receipt is a disposition proposal for the orchestrator, not an acceptance decision.

**Scope discipline:** No acceptance register, implementation plan, UI source, or existing test file was edited. Nothing was committed, pushed, merged, or deployed. No live VPN operation was touched. Only the two files listed in §10 were created. Working tree at receipt time contains exactly two untracked evidence directories: this lane's `docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/` and a concurrent lane's `docs/web-control-centre/evidence/integration-replay-post-l22-20261209/` (untouched by this lane).

---

## 1. Pinned HEAD and UI blob identities

| Identity | Value |
|---|---|
| Replay-pinned HEAD (`replay_pinned_head` in manifest) | `101638e6b0c0cb291b02ea59ed40228e15370adf` |
| Manifest HEAD (`head` in manifest, at refresh) | `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec` |
| Observed HEAD at receipt time (re-verified this session) | `fca0ff9b2f9b34741fd048c71b8427f938e22e91` |

HEAD moved repeatedly during the session as parallel lanes landed commits; 13 commits intervene between the replay-pinned HEAD and the observed HEAD (`git log --oneline 101638e6..fca0ff9b` → 13). Blob identity — not HEAD position — is the load-bearing invariant: **all 7 UI static files and all 6 replay-population test files were verified byte-identical (blob equality, src and mirror) at every observed HEAD**, including `101638e6`, `eb9e7fda`, `022e744f`, `b91d0acf`, `896b1c0c` and `fca0ff9b` (re-verified at `fca0ff9b` this session: all 7 src blobs equal their mirror blobs; `diff 896b1c0c..fca0ff9b` touches one docs file only). Replay results are therefore invariant across the whole observed chain, and no replay re-run was required after `101638e6`.

Head UI blob identities at the manifest HEAD (identical at every observed HEAD through `fca0ff9b`):

| File | blob (sha1) | content_sha256 (LF) | bytes |
|---|---|---|---|
| `src/nexus/management/static/app.js` | `18d99398096c3eceaa341682afb8be4c6249c63c` | `07264d24b1060b9d5122a889bb9bef0d9a817f94d3ca41b10ed436b935dcfd45` | 144907 |
| `src/nexus/management/static/index.html` | `3d53a3a0630b31ee8adf11a8c236267f16034ce4` | `2a68f72e3a8381998cffdcc27052f669420fc16a0ea457b137cd4ba5a8f6d3dc` | 29694 |
| `src/nexus/management/static/style.css` | `1f37d42cbe3d83dc374502494615662a5eee5b84` | `fb53b28290b62a88d7cf77c670f0a30031e8261b083f48e4536ae5fa8512ec08` | 2364 |
| `src/nexus/management/static/tokens.css` | `b6857fdc7da4acc1f7a28007498404b3883b61ca` | `f8e6d7365a6c68106492e869632857db3524ff078f47431f4acda60b26c64863` | 1397 |
| `src/nexus/management/static/components.css` | `cca6ffe49cbe588c63f1f9bdebcd7811e2f0d882` | (manifest) | 7656 |
| `src/nexus/management/static/icons.svg` | `9986cd8c5fd1d7c21e398ba4992d4a22f019848c` | (manifest) | 5090 |
| `src/nexus/management/static/nexus-mark.svg` | `04ff014c96e38e0fcf5948eb193d769849ffb54a` | `ea2e79bd…` (manifest) | 587 |

Mirror equality holds at HEAD for all 7 files (`mirror_equality_at_head`, all `equal: true`; re-confirmed at `896b1c0c` and `fca0ff9b`). `autocrlf=true`: HEAD blobs store LF; worktree files CRLF; `lf_normalized_sha256` equals `content_sha256_lf` wherever checkout is faithful (manifest §scope).

Replay-population test blob pins (identical at every observed HEAD through `fca0ff9b`, re-verified this session):

| Test file | blob |
|---|---|
| `tests/test_bulk_profile_import_baseline.py` | `01254311fdcfeb0dc4ae0c5abd9285c6426258f6` |
| `tests/test_management_batch_composition.py` | `0c3fa0d7862f9f1580abafce0892e81075e1ab6d` |
| `tests/test_management_batch_import_ui.py` | `0f256b4121057e2bd5a0564bd9158e84ecc6e567` |
| `tests/test_management_batch_retention.py` | `7fbaf2a7eaec2d53fb90a2cd3854fd64389c5cb1` |
| `tests/test_management_import_target_fence.py` | `9c8b93d72a0ca96d4d17d6167e92b0172c777688` |
| `tests/test_management_profile_batch.py` | `fd6e2ee8514911e87e0a6a9b9b803ddd6f8a8e97` |

**Harness continuity:** every recorded run used `scripts/safe_pytest.py` blob `55fd07a71d2a2cd978e1592e8d4922a4e83cd3da`. The harness changed to blob `dbce382ad769fb62eca143facdd841704f7a0452` at `b91d0acf` (L22: relative test-path resolution + best-effort tempdir cleanup; confirmed at current HEAD). No recorded run post-dates that change; the marker line ("Offline guard blocked events: []") is unchanged across both blobs, so all captured outputs remain attributable to the pinned harness.

## 2. Pin comparison table — L03 era vs HEAD

Historical pins from the L03-era evidence chain (manifest `historical_pins`; REVIEW.md line 32 pins product `479c1885419749ec401e00a5fad987898254ba9e`, owner `24f271ea6fb084216c42cc1088e588db89e8fdad`, wheel `e69cafd4a4155f3a29c901faf4ad7b16e06056888a5a39c7f002365fd98e5195`):

| File | L03-era owner `24f271ea` | Integration source `f6bf7577` | Current HEAD bytes (origin `f5eca930`) | vs L03 era |
|---|---|---|---|---|
| `app.js` | blob `d375946af4647520fdf8f97c63677fa70854a1ac`, sha256 `7c7aaf6b…`, 128188 B | blob `a6dbde667837a69d365bbe53dbe01015eefbd0cc`, sha256 `a08039bb…`, 128596 B | blob `18d99398096c3eceaa341682afb8be4c6249c63c`, sha256 `07264d24…`, 144907 B | **CHANGED** |
| `index.html` | blob `2f8cd9155994091eace8baf2df88cca35f8cfe03`, sha256 `224f120e…`, 25121 B | blob `eef1a09b720e24b13b1d5b53db29cb39217ed14b`, sha256 `a3450cb9…`, 25442 B | blob `3d53a3a0630b31ee8adf11a8c236267f16034ce4`, sha256 `2a68f72e…`, 29694 B | **CHANGED** |
| `style.css` | blob `64207dd5a6a1559e21d047547b5751e619667a72`, sha256 `1c5a2b4b…`, 2188 B | blob `1f37d42cbe3d83dc374502494615662a5eee5b84`, sha256 `fb53b282…`, 2364 B | blob `1f37d42cbe3d83dc374502494615662a5eee5b84`, sha256 `fb53b282…`, 2364 B | **UNCHANGED since `f6bf7577`** (differs from `24f271ea`) |

Lineage facts (re-verified at current HEAD `fca0ff9b` this session):

- `24f271ea` (L03-era owner candidate) is **NOT an ancestor** of current HEAD (`git merge-base --is-ancestor` → rc=1). The byte comparison above is blob-level, not lineage-level; the L03-era UI was never on the current branch history.
- `f6bf7577`, `f5eca930`, `101638e6`, `b91d0acf` **are ancestors** (all rc=0).
- Current UI bytes originated at `f5eca930` (an ancestor; its `app.js` blob `18d99398…` equals HEAD's). UI files were replaced since `f6bf7577` by `d7825bd4` ("Gate provider Settings setup behind current sample verification"), `185cb96c` ("Implement owner-authorised browser password initialisation and visible Settings"), `d1f6719f` ("Implement single-admin password and persistent remembered sessions for interface testing").
- **Net effect:** every L03-era acceptance pin (product, owner candidate, wheel, UI bytes) is stale relative to current HEAD UI bytes. This is exactly the condition the register entry names ("entry remains HOLD pending requalification against current HEAD UI bytes").

## 3. Per-case disposition, U01–U08

The U01–U08 cases are installed-app/browser-driven (per `REVIEW.md` named coverage, lines 5–14). No running authorized target exists in this lane, so none of them can be replayed at HEAD. Dispositions:

| Case | REVIEW.md named coverage (lines 5–14, verbatim substance) | Disposition at current HEAD |
|---|---|---|
| U01 | Carried existing/empty/error inventory, deliberate entry and exact dirty/Control context return. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case; no authorized running target. |
| U02 | Carried exact ordered mixed/managed/reselection/client-limit review; boundary 17 tests: 320/1440 geometry, 1MiB+2MiB, server 400/413/415/body/bytes. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case. |
| U03 | Carried real partial/duplicate honesty, canonical publication/protected bytes and contextual return. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case. |
| U04 | Carried unconfirmed/trusted suffix and controlled malformed/lost application-delivery variants; not real wire loss. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case. |
| U05 | Carried trusted suffix/refresh recovery and explicit definite-nonwrite confirmed delivery. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case. |
| U06 | Carried explicit contextual return and exact single-write delivery to live target, then exact readback. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case. |
| U07 | Carried ordinary lifecycle, File clearing/history/fences and exact fresh single-file contract; secret sink qualification retained. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case. |
| U08 | Carried focus/keyboard/AX subsets; validation and results focus at BOTH widths passed with strict containment and paint-aware occlusion plus frame inspection. | **NOT_REPLAYABLE_AT_HEAD** — installed-app/browser case. |

Review provenance caveat (REVIEW.md lines 1 and 3): the PASS is **single-agent scoped independent review, not whole-product or human acceptance** — it does not claim whole-product qualification. Automated test replay in this lane covers only test-level evidence; **test replay alone cannot requalify U01–U08**. Because UI bytes changed after the L03-era pins (§2), the honest disposition is **HOLD with refreshed pins** unless the orchestrator decides otherwise; full requalification requires a separately authorized installed-app/browser replay run against current HEAD bytes.

## 4. Exact commands and output summaries

Invocation form (manifest records HEAD/run attributions, not literal command lines; this is the harness invocation form used):

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P H:\nexus-wcc-v01\scripts\safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <targets>
```

All runs replayed only batch-import-related tests by naming the 6 replay-population files explicitly.

**Collect-only — 4 runs, all EXIT=0, "175 tests collected":**

| Evidence file | HEAD | Result | sha256 |
|---|---|---|---|
| `collect-only-output.txt` | `0b5da5a8` | 175 collected in 0.57s | `a0e4e661100c6436629f7d331dea15950298ddbc93e746ecdc7fdd3547b8afa1` |
| `collect-only-output-head-06b04ebb.txt` | `06b04ebb` | 175 collected in 0.59s | `07a961e32ed6f1adfbeb774816aff7c90b4d8275168fc139cd08558e2deba040` |
| `collect-only-output-head-b0d96aa4.txt` | `b0d96aa4` | 175 collected in 0.59s | `07a961e32ed6f1adfbeb774816aff7c90b4d8275168fc139cd08558e2deba040` |
| `collect-only-output-head-9f92b14b.txt` | `9f92b14b` | 175 collected in 0.65s | `42b5f75abdb06bfbfc7f9c65bd6154d218585432aa93ecd85221743baca954c1` |

**Replay — 5 runs, all EXIT=1, identical outcome: "5 failed, 170 passed, 1 warning":**

| Evidence file | HEAD | Duration | sha256 |
|---|---|---|---|
| `replay-test-output.txt` | `0b5da5a8` | 6.86s | `f059c47174b43e9603f92f692f2dec53fa5c1c37ec2199a9278131e498e85948` |
| `replay-test-output-head-06b04ebb.txt` | `06b04ebb` | 7.08s | `e6f2f1b4fda42d7bb480e031b4a6970bcdb4b0daec28e1105f6ef830ad47cb58` |
| `replay-test-output-head-b0d96aa4.txt` | `b0d96aa4` | 7.01s | `a40642f2c34167765ff5244eda79244702a2cd6a4c048d671b3372cf896f5c01` |
| `replay-test-output-head-72b0fe8d.txt` | `72b0fe8d` | 7.04s | `eacc1d9e9447b0b9d0432e584345b02cd4e38e84914372ca6aa970f5161be6c6` |
| `replay-test-output-head-101638e6.txt` | `101638e6` | 7.06s | `c0867be4334f8fea4018a914f9d1eb4d490d5bffa761a0732da6d9772aead876` |

The 5 FAILED IDs are **byte-identical across all five runs** (manifest `replay_failing_id_equality`; final-run file lines 162–166):

1. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
2. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
3. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
4. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
5. `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

The 1 warning is a `NotAppKeyWarning` at `server.py:315`. Final-run marker line (line 168): "Offline guard blocked events: []" — offline guard clean in every run.

**Diagnostic — 1 run at `06b04ebb`, `-vv`, EXIT=1**, file `diagnostic-inventory-closure-vv-head-06b04ebb.txt` (317 lines, sha256 `c29ba816889c1b82e3784f903cbe44703edfd1363ba11b1f2dc2eb47f36582dc`). The `-k` keyword used to select the single inventory-closure test is **not recoverable from the captured file header**; the command is described functionally here (single-test selection of the 94-member closure assertion). Results: collected 42, deselected 41, selected 1; assertion at `tests/test_management_batch_composition.py:117`; summary line 316: "1 failed, 41 deselected in 0.08s"; marker line 317 clean. Extra items in the on-disk set vs the pinned 94-member inventory (diagnostic lines 77–86, verbatim):

- `src/nexus/management/provider_setup.py`
- `src/nexus/providers/.gitattributes`
- `src/nexus/management/state_recreation.py`
- `src/nexus/__pycache__/__init__.cpython-312.pyc`
- `src/nexus/providers/library.py`
- `src/nexus/management/admin_auth.py`
- `src/nexus/providers/__init__.py`
- `src/nexus/providers/index.json`
- `src/nexus/providers/README.md`

Exactly **9 extra items, 0 missing** (no right-set block in the diagnostic). Tracking status confirmed via `git ls-files --error-unmatch`: 8 tracked, 1 untracked (`.pyc`).

## 5. Findings (recorded, not fixed)

1. **Pre-existing stale pins in `test_management_batch_composition.py`.** The 4 projection failures pin against `f6bf7577`-era values (`app.js` sha256 `a08039bb…`, `index.html` sha256 `a3450cb9…`); the `style.css` projection passes because its HEAD pin `fb53b282…` matches. These are stale-pin failures in the test file itself, not runtime regressions; the test file was not edited in this lane.
2. **Stale 94-member inventory.** The inventory-closure test fails because the on-disk tree contains 9 items absent from the pinned 94-member inventory (8 tracked provider/admin/state files + 1 untracked `.pyc`), with 0 missing. Inventory construction: 90 `unchanged_package` entries (projection pin; no `members` array exists in `projection.json`) + 3 static UI + 1 extension member (`src/nexus/observability/runtime_logs.py`, per the inventory-delta chain, parent `cb6066b9…`, count 94, replacing only `src/nexus/management/server.py`). Recorded as a finding for the orchestrator; no test or inventory file was edited.
3. **HEAD churn during the lane.** 13 commits intervened between replay HEAD and receipt HEAD; blob-identity verification (§1) establishes replay invariance across all of them (`101638e6..896b1c0c` diff touches 18 files, 6 non-docs — `scripts/safe_pytest.py`, `scripts/start_docker.sh` and 4 test files — with zero `src/` changes and none in the replay population; `896b1c0c..fca0ff9b` touches one docs file).

## 6. Proposed register `execution_history` refresh (text only — register NOT edited)

Current register `execution_history` (line 845, verbatim): "PASS_SCOPED on owner candidate 24f271ea; batch UI selectively integrated on source f6bf7577 via the UI-X combined installed record. Neither qualifies full combined scope, release, or human acceptance; entry remains HOLD pending requalification against current HEAD UI bytes."

Proposed appended refresh wording (for the orchestrator to land if accepted):

> Requalification evidence pass 2026-12-09 (lane `ux-remediation stage06 L03 requalification`): current HEAD UI bytes pinned (blob identity `18d99398…`/`3d53a3a0…`/`1f37d42c…`, origin `f5eca930`, ancestors of HEAD; L03-era owner `24f271ea` not an ancestor of HEAD). Automated batch-import replay at pinned HEAD `101638e6`: 5 failed / 170 passed / 1 warning, exit 1, failures are pre-existing stale pins in `test_management_batch_composition.py` (finding, not regression); U01–U08 are installed-app/browser cases → NOT_REPLAYABLE_AT_HEAD without an authorized running target. Disposition: HOLD with refreshed pins; browser/installed-app requalification requires separate authorization. No register, plan, UI, or test file edited; nothing committed/pushed/deployed by the lane.

## 7. Evidence index

Directory `docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/` — 11 files, all hashes computed this session:

| File | Lines | Bytes | sha256 |
|---|---|---|---|
| `pin-manifest.json` | 289 | 14213 | `9a9c4d376cdbfc8b22bc72f819723035a4136312e86bd282b66cf5bb23375221` |
| `collect-only-output.txt` | 183 | 22582 | `a0e4e661100c6436629f7d331dea15950298ddbc93e746ecdc7fdd3547b8afa1` |
| `collect-only-output-head-06b04ebb.txt` | 183 | 22582 | `07a961e32ed6f1adfbeb774816aff7c90b4d8275168fc139cd08558e2deba040` |
| `collect-only-output-head-b0d96aa4.txt` | 183 | 22582 | `07a961e32ed6f1adfbeb774816aff7c90b4d8275168fc139cd08558e2deba040` |
| `collect-only-output-head-9f92b14b.txt` | 183 | 22582 | `42b5f75abdb06bfbfc7f9c65bd6154d218585432aa93ecd85221743baca954c1` |
| `diagnostic-inventory-closure-vv-head-06b04ebb.txt` | 317 | 33460 | `c29ba816889c1b82e3784f903cbe44703edfd1363ba11b1f2dc2eb47f36582dc` |
| `replay-test-output.txt` | 158 | 10355 | `f059c47174b43e9603f92f692f2dec53fa5c1c37ec2199a9278131e498e85948` |
| `replay-test-output-head-06b04ebb.txt` | 158 | 10332 | `e6f2f1b4fda42d7bb480e031b4a6970bcdb4b0daec28e1105f6ef830ad47cb58` |
| `replay-test-output-head-b0d96aa4.txt` | 158 | 10359 | `a40642f2c34167765ff5244eda79244702a2cd6a4c048d671b3372cf896f5c01` |
| `replay-test-output-head-72b0fe8d.txt` | 158 | 10354 | `eacc1d9e9447b0b9d0432e584345b02cd4e38e84914372ca6aa970f5161be6c6` |
| `replay-test-output-head-101638e6.txt` | 168 | 21508 | `c0867be4334f8fea4018a914f9d1eb4d490d5bffa761a0732da6d9772aead876` |

## 8. Honesty statement

Every number in this receipt comes from a command run in this session (git blob/ancestor checks, pytest replays, hash/line computations). No number is inherited from an earlier session or inferred. This lane performed no independent-agent review; it is single-agent scoped work. The acceptance register, implementation plan, all UI source, and all test files are unmodified. Nothing was committed, pushed, merged, or deployed; the two evidence directories in the working tree remain untracked, and the orchestrator lands the work after review.
