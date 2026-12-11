# Independent Review of the L99 Fresh Full-Suite Replay Receipt (Receipt, Lane L107 / VALIDATE)

- **Lane:** L107 (VALIDATE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-11
- **Authorship:** single-agent review. **No independent-agent review is claimed by or for this lane.**
- **Scope:** read-only soundness audit of the L99 receipt `docs/web-control-centre/fullsuite-replay-head-l99-receipt-20261211.md`
  (committed at `de3e01e1`) and its evidence dir `docs/web-control-centre/evidence/fullsuite-replay-head-l99-20261211/`
  (13 files incl. `hash_manifest_sha256.txt`), which the pending blocker-report reframe §2.3 cites as the fresh
  full-suite replay. The re-derivation is load-bearing. **This lane performed NO commits, pushes, test runs,
  docker, or worktree operations; only read-only git and file inspection plus the two boundary writes in §7.**

## 1. Identity pins

| Item | Value |
|---|---|
| HEAD at dispatch | `dc7304ce` (expected "dc7304ce or later" — satisfied at pin time) |
| HEAD at audit end | `22c276f6` (orchestrator folded L102/L104/L105 mid-audit; `dc7304ce` is an ancestor, exit 0) |
| L81 floor pin | `195ef60dbd601e7df58e46ab79941d297c00d561` (confirmed in the L81 receipt §1) |
| L99 replay pin | `d27acafb0140dbdea6d2d90715acbe872ec34c70` |
| Delta commits | `c81249e914bfd0f02d825c423b1090e8c341cde9`, `846937d2b6660fbf5b55d52d7a39ed6671f3bfa2` |
| Ancestry (all `git merge-base --is-ancestor`, exit 0) | `195ef60d`→`d27acafb`→`dc7304ce`→`22c276f6`; `d448a04f`→`d27acafb`; `d448a04f`/`cfd7d105`/`1a377907`→`22c276f6` |

## 2. Per-question verdicts

| # | Question | Verdict |
|---|---|---|
| 1 | Delta attribution re-derivation (4008→4009, residual 0) | **SOUND** |
| 2 | Identical-set failure comparison (7/7 vs L81 floor) | **SOUND** |
| 3 | Guards + harness + disclosed deviations | **SOUND** |
| 4 | No-closure framing + hygiene + boundary | **SOUND** |

No question rated ADVISORY or WEAK. Three advisory observations (A-1..A-3, §6) are recorded; none overturns
any verdict and none touches a gate.

## 3. Q1 — Delta attribution re-derivation (SOUND)

`delta-reconciliation.md` evidence: `independent-review-l107-20261211/delta-rederivation.txt`.

- Range `195ef60d..d27acafb` = **32 commits** (`git rev-list --count`); path-scoped `git log -- tests scripts src`
  lists **exactly** `c81249e9` and `846937d2`; all others docs-only. `git diff --stat` over
  tests/src/scripts/pyproject/conftest lists **exactly 3 files**; `pyproject.toml`, `conftest.py`,
  `tests/conftest.py` diffs are **empty** — matching the receipt's population-surface claim.
- `c81249e9` adds **exactly one** `def test_` line, named exactly
  `test_module_has_no_dynamic_import_or_code_execution_vectors` in
  `tests/test_management_topology_preflight.py` (confirmed from the commit diff; non-parametrized).
  Commit message records "77 passed (76+1)" for that file.
- `846937d2` changes only the asserted `retry_semantics` value in
  `test_install_transaction_contract_declares_steps_matrix_and_semantics` plus the matching declaration in
  `scripts/management_deployment_transaction.py` — **zero `def test_` delta, zero parametrize delta**.
- Aggregate counts at both pins (`git grep` over `tests/`): `def test_` **1457 → 1458 (+1)**; `parametrize`
  occurrences **476 → 476 (0)**. The +1 delta in pytest totals (4008→4009) is therefore fully explained by
  `c81249e9`'s single added passing test; **residual 0; no unexplained count drift**. (Raw `def` counts do not
  equal pytest totals because parametrize expands; the delta-level equality is the load-bearing check and it
  holds exactly.)
- Minor observation (A-1): one `-`/`+` pair in the `c81249e9` hunk (`assert imported == {"ipaddress"}`) is
  textually identical and vanishes under `--ignore-cr-at-eol` — a pure CR-at-eol artifact, content-neutral,
  zero count impact.

## 4. Q2 — Identical-set failure comparison (SOUND)

Evidence: `independent-review-l107-20261211/failure-set-comparison.txt`.

- `failure-names-l99.txt` (L99), `floor-reference-l81.txt` (L99), and the **committed** L81
  `failure-names-l81.txt` are **byte-identical**: all 694 bytes, SHA-256
  `e836cafb19f0a984f59e7157739be47d9d70995f4a7ff911ce899c1210f4f2b0` — the exact SHA the L99 receipt quotes
  and both manifests record. `SequenceEqual` on raw bytes: True/True.
- The 7 `FAILED` lines in `full-suite-stdout.txt` (lines 249–255), normalized by stripping the
  `H:\nexus-l99-wt\` prefix, match `failure-names-l99.txt` **byte-for-byte, same order, case-sensitive**.
- Composition confirmed: A02 projection ×2, batch composition ×4 (2×2 parametrization), 94-file inventory ×1.
  The L81 receipt §4 (lines 70–76) lists the same 7 names in the same order. L81 floor totals (7/4008/8/4,
  6 warnings) match the delta table's L81 row.
- **Result: IDENTICAL-SET 7/7 — zero new failures, zero disappeared names, no name drift.** The set-equality
  holds at byte level, not merely at name-normalization level, exactly as the receipt claims.

## 5. Q3 — Guards, harness, deviations (SOUND)

Evidence: `independent-review-l107-20261211/deviation-audit.txt`.

- **Guards:** stdout line 15 `Packaged imports: <repo>/src/nexus; offline guard active` matches
  `safe_pytest.py` line 171 at `d27acafb` verbatim (the `<repo>` placeholder is the harness's ROOT-relative
  print, as documented); line 257 `Offline guard blocked events: []` matches line 178's print with an
  **empty** list. Both guards held; no STOP condition.
- **Harness:** the recorded invocation `-B -P scripts\safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin
  -p zt_real_loguru tests` is corroborated by the capture itself — the NativeCommandError record at stdout
  lines 3–7 shows the same command prefix — and matches the L81 canonical form. Exit 1 = pytest failure signal
  from the 7 floor failures; WALL 100.02s vs pytest 96.22s is plausible overhead.
- **Deviation (a) stray file:** `docs/web-control-centre/docs-placeholder-check.md` — `Test-Path` False;
  `git log --all -- <path>` empty (never committed); `git ls-files` empty (never tracked); `git cat-file -t`
  at HEAD exit 128 (absent). No tracked-file modification is observable in history or current status.
  Accurately described as process-only and fully reverted.
- **Deviation (b) HEAD drift:** `d27acafb` is docs-only (`CURRENT-STATUS.md` +29 only); the drift chain
  `d448a04f`→`d27acafb`→(`cfd7d105`, `1a377907`)→`22c276f6` is fully ancestor-verified; the replay ran in a
  detached worktree pinned at `d27acafb`, so later landings cannot alter the replay population. Accurately
  described.
- **Deviation (c) UTF-16LE→UTF-8:** `full-suite-stdout.txt` is UTF-8 with BOM (EF BB BF), same format as the
  L81 capture; 258 lines; guard lines at 15/257; summary at 256; 7 FAILED lines at 249–255 intact; summary text
  verbatim. All internal-consistency claims verified (see caveat A-3). Accurately described.
- **Deviation (d) tempdir PermissionError note:** present at stdout line 258, matching the disclosed
  best-effort handling and the L41/L44/L58/L81 precedent.
- **Evidence custody:** L99's `hash_manifest_sha256.txt` recomputed against the actual files: **12/12 match,
  0 mismatches**. Manifest custody intact.

## 6. Q4 — No-closure framing, hygiene, advisories (SOUND)

Evidence: `independent-review-l107-20261211/hygiene-credential-scan.txt`.

- **No-closure framing:** a targeted scan of the receipt for closure/acceptance/register/ledger/H12 language
  finds only **negations or descriptive statements** ("No gate closure is claimed; the H12 gate stays OPEN",
  "claims no resolution and closes no gate", "resolves nothing, certifies no method, and accepts no gate by
  inference"). **No register change, no H12 closure, no acceptance by inference is claimed anywhere.** The 7
  failures stay AMBIGUOUS/HOLD regardless of totals — the framing is correct and the blocker-report §2.3
  consumption inherits it.
- **Credential scan (independent, L41 §10 pattern):** receipt + **all 13** evidence files (including
  `hash_manifest_sha256.txt`, which L99's own scan list omitted — see A-2): **0 candidates**. No
  false-positive class required classification (the embedded word in `test_credential_qualification_integration.py`
  is `\b`-bounded out; `csrf`/`BasicAuth(*creds)` are outside the pattern; hex digests contain no keyword). CLEAN.
- **Hygiene:** at audit baseline, `git status --porcelain` showed only L106's in-flight untracked paths
  (observed, never touched) and **zero tracked-file modifications**; earlier in the audit window L102/L104
  artifacts were likewise observed uncommitted-then-committed by the orchestrator (`22c276f6`) — concurrent-lane
  activity outside this lane's boundary. After this lane's writes: baseline + exactly the two L107 boundary
  paths; still zero tracked-file modifications.
- **Advisories (none load-bearing):**
  - **A-1:** CR-at-eol artifact in the `c81249e9` test-file hunk (content-neutral; zero count impact).
  - **A-2:** L99's `credential-scan.txt` enumerates 12 files and omits `hash_manifest_sha256.txt` from its own
    scan list (plausibly because the manifest was regenerated after the scan per deviation (c)); this lane
    scanned it — clean. No substantive gap; noted for scan-completeness hygiene only.
  - **A-3:** deviation (c)'s byte-level losslessness cannot be re-derived against the overwritten pre-conversion
    original; the verification basis is internal consistency (line count, line positions, guard/FAILED/summary
    text all intact and self-consistent) plus the lossless nature of the described conversion. The receipt does
    not claim byte-level re-derivation, so the description stands as written.

## 7. Boundary confirmation and evidence inventory

This lane wrote **exactly two new paths**: this receipt and the evidence dir below. No source/test/doc edits,
no CURRENT-STATUS/ledger/register edits, no L101–L106 artifacts created or touched, no worktrees, no commits,
no test runs, no docker. Post-write `git status --porcelain` = baseline (L106 paths) + these two paths, zero
tracked-file modifications (verified at receipt finalization; recorded in the hygiene evidence file and
re-checked after writing).

**Final snapshot at receipt finalization:** HEAD had moved on again to `c012942b` (orchestrator folded L106 at
`55764d7e` and dispatched L111; concurrent-lane activity continues). `git status --porcelain` then showed:
L108/L110 in-flight untracked paths (other lanes, observed never touched) + **this lane's two boundary paths**
— and **0 tracked-file modifications**. The invariants hold at finalization: the only paths this lane added
are the receipt and the evidence dir; nothing else was modified. Self-hygiene: this receipt + all 5 evidence
files were re-scanned with the L41 §10 pattern — **0 candidates**.

| File | Content |
|---|---|
| `delta-rederivation.txt` | Q1 pin/count re-derivation (ancestry, range, commit diffs, def/parametrize counts) |
| `failure-set-comparison.txt` | Q2 byte/normalized failure-set comparison |
| `deviation-audit.txt` | Q3 guards, harness invocation, deviation (a)–(d) audit, L99 manifest recomputation |
| `hygiene-credential-scan.txt` | Q4 no-closure scan, credential scan, git-status hygiene |
| `hash_manifest_sha256.txt` | SHA-256 over the four evidence files above (excluding itself), UTF-8 BOM, programmatically generated and re-verified (4/4 match) |

## 8. Non-claims

- **Single-reviewer audit:** this is one VALIDATE lane's independent re-derivation; no independent-agent review
  is claimed, and this receipt does not convert the AMBIGUOUS-H12 set's status.
- **No register change:** no register, ledger, acceptance-register, or CURRENT-STATUS file was edited; fold and
  dispatch decisions remain with the orchestrator.
- **No closure claims:** no gate closure, no method certification, no acceptance by inference. The 7 failures
  remain AMBIGUOUS/HOLD; H12 stays OPEN; deployment and native-method holds remain separate and untouched.
- **Findings herein are advisory to the orchestrator.** All four questions rate SOUND; advisories A-1..A-3 are
  recorded for hygiene, not as blockers.
