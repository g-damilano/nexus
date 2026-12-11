# L108 receipt — independent soundness review of the L80 dynamic-import oracle receipt (2026-12-11)

Lane L108 (VALIDATE). Independent, read-only review of
`docs/web-control-centre/dynamic-import-oracle-l80-receipt-20261211.md` and its evidence
dir `docs/web-control-centre/evidence/dynamic-import-oracle-l80-20261211/`, which underpin
commit `c81249e9` and the +1 floor-delta attribution used by L99's fresh replay
(4009 passed at d27acafb) and relied on by the pending blocker-report reframe §2.3.

Orchestrator is the SOLE committer: **no commits, no pushes** by this lane. No test runs,
no docker, no register/CURRENT-STATUS/ledger edits, no source/doc edits.

## 0. Pins

- HEAD pinned at lane start: `2e250b62e86a15e952eac356805d512652447b78`
  (2026-12-11 13:57:15 +0100), branch `feature/web-control-centre-v01`.
- Reviewed commit: `c81249e914bfd0f02d825c423b1090e8c341cde9`
  (2026-12-11 10:27:57 +0100).
- Lane-start pin cited by the L80 receipt: `d115cb6de13f861c4cd3e74f54e9ded3f15b7b93`
  (verified as an ancestor of c81249e9; c81249e9^ = `fd7838eb...`, i.e. orchestrator
  commits intervened between lane start and landing — consistent with sole-committer flow).

## 1. Claim-backing table (per substantive claim in the L80 receipt)

| # | Claim (L80 receipt §) | Evidence cited | L108 verification | Verdict |
|---|---|---|---|---|
| C1 | Lane-start pin d115cb6d; module blob `d2222714...`; test blob `ecf410df...` (§1) | git custody | All three blob/pin values re-derived at d115cb6d / c81249e9^ — exact matches | SOUND |
| C2 | Module grep for `__import__`/`importlib`/`exec`/`eval`: zero matches; only import is `import ipaddress` at line 16 (§2) | scan-note-l80.md | Statically re-derived at d115cb6d: 0 vector hits; single import line 16 `import ipaddress` — matches | SOUND |
| C3 | One appended test `test_module_has_no_dynamic_import_or_code_execution_vectors`; existing statement-scan test unmodified; AST-scans for 4 vector classes (§3) | test-diff-l80.txt + git diff | Regenerated c81249e9 diff confirms: exactly one new def with that exact name; appended at EOF after the import-set test; prior test content is diff-context only (sole deletion = old EOF line, re-added verbatim). Diff logic covers: `import importlib*` statements, Name-calls `__import__`/`exec`/`eval`, Attribute-calls `importlib.import_module`/`importlib.__import__` — matches the 4 described classes | SOUND |
| C4 | Residual evasion disclosed (computed attribute names, getattr indirection, string-built refs) (§3) | scan-note-l80.md | Consistent with the committed test logic — the AST patterns cannot catch those classes; disclosure is accurate and not overclaimed | SOUND |
| C5 | Discrimination replay: identical logic detected all 6 synthetic vector cases and passed a clean source (§3) | scan-note-l80.md (verbatim output block) | Output recorded in evidence; the committed test's detection logic statically matches the described classes. The replay script `l80-discrimination.py` lived in an approved temp dir and is NOT committed — the replay cannot be re-executed from repo artifacts | ADVISORY (F-1) |
| C6 | Test result: 77 passed (76 pre-existing + 1 new), guard lines verbatim (§4) | test-output-l80.txt | Capture shows "77 passed in 0.10s" and both guard lines exactly as quoted — EXCEPT the receipt prose says "0.11s" (minor mismatch, F-2). Capture also carries PowerShell NativeCommandError wrapper noise around a pytest-asyncio deprecation warning (authentic stderr, noisy rendering — F-3). Exact pass counts not re-derived by L108 (test runs prohibited); 23 defs + 9 parametrize sites makes 76 pre-existing arithmetically plausible | ADVISORY (F-2, F-3) |
| C7 | Test diff +39/−1; single deletion is the old EOF line (§5) | git | `git diff --numstat c81249e9^ c81249e9 -- tests/...` = 39/1 — exact match; deletion is the no-trailing-newline EOF line, re-added verbatim | SOUND |
| C8 | Module byte-unmodified across the slice (§5) | git | Module blob identical at c81249e9^, c81249e9 and d115cb6d (`d2222714...`) — confirmed | SOUND |
| C9 | Mirror parity N/A (tests/-only slice) (§5) | git show --stat | Commit touches tests/ + docs/ only; no src/nexus or nexus/ mirror files | SOUND |
| C10 | Credential scan zero hits (§7) | (self-attested) | Independently re-scanned receipt + all 3 evidence files: 0 credential-shaped literals; 7 prose-word hits in receipt §7/§8 are the scan-category names themselves, classified benign | SOUND |
| C11 | Non-claims: no H5/H14 closure, register untouched, no acceptance by inference, module not proven import-free (§8) | — | Disposition language checked; see Q3 below | SOUND |

No claim was found that the cited evidence fails to support. Three advisories (F-1..F-3)
are reproducibility/presentation notes, not soundness defects.

## 2. c81249e9 linkage verification

- Commit exists: `c81249e914bfd0f02d825c423b1090e8c341cde9`. Subject matches the receipt's
  description (L78 advisory A, 4 vector classes, 77 passed 76+1, module byte-unmodified,
  residual evasion disclosed, no H5/H14 closure).
- Changed files: exactly 5 — the test file, the L80 receipt, and the 3 evidence files.
  No other source/test/doc touched.
- `def test_` count at c81249e9^ = **23**; at c81249e9 = **24** → **+1**, and the single
  added function is exactly `test_module_has_no_dynamic_import_or_code_execution_vectors`
  (name matches the receipt). This corroborates the L99 attribution of the floor delta to
  this commit at the function-count level. (Exact pass-count delta 76→77 not re-run by
  L108 — test runs prohibited for this lane.)
- Evidence `test-diff-l80.txt` is a faithful capture: byte-compare against a regenerated
  `git diff` differs only by UTF-16 BOM + CRLF (PowerShell capture artifact); after
  normalization the content is identical.

**Verdict: SOUND** — no mismatch with the receipt's description.

## 3. No-closure framing

The receipt makes NO register change, NO gate closure, NO acceptance claim:
- §8 explicitly: "Register untouched; no acceptance by inference; no documentation-index change"; "No H5/H14 closure"; "The module is NOT proven import-free".
- Commit subject ends "no H5/H14 closure".
- The receipt's oracle claim is precisely scoped ("these vector classes are pinned"), and
  residual evasion is disclosed rather than glossed.
- It also correctly disclaims independent review of itself ("Single-agent BUILD slice").

**Verdict: SOUND.**

## 4. Hygiene + custody

- **Credential scan** (receipt + all 3 evidence files): zero credential-shaped literals.
  False-positive classes classified, not echoed: 40-hex git blob/commit IDs, abbreviated
  index hashes, and the oracle's own vector-name literals. UTF-16 encoding of the two
  .txt evidence files is a capture artifact (PowerShell redirection), benign. Full results
  in `credential-scan-l108.txt`.
- **Byte-identity landing→HEAD**: `git log --oneline c81249e9..HEAD -- <receipt + evidence dir>`
  is empty; `git diff --stat` over the same range is empty; HEAD blob == working-tree blob
  for all 4 files (receipt `1afdc009...`, scan-note `fd05b131...`, test-diff `476003c0...`,
  test-output `d734f7f7...`). Details in `byte-identity-l108.txt`.
- **Boundary confirmation**: L108 wrote exactly two paths —
  `docs/web-control-centre/independent-review-l108-receipt-20261211.md` (this file) and
  `docs/web-control-centre/evidence/independent-review-l108-20261211/` (3 evidence files).
  Zero modifications elsewhere: no source/test/doc edits, no CURRENT-STATUS/ledger/register
  edits, no L102/L104/L105/L106/L107 artifacts touched (their pre-existing untracked dirs
  were observed in `git status` and left alone), no worktrees, no commits/pushes, no test
  runs, no docker.

**Verdict: SOUND.**

## 5. Findings summary (advisory to the orchestrator)

- **F-1 (advisory):** the discrimination replay script (`l80-discrimination.py`) is not
  committed (approved temp dir only), so the replay output in scan-note-l80.md is
  recorded-evidence, not repo-reproducible. Mitigation: the committed test's detection
  logic itself matches the described classes and was statically verified by L108.
- **F-2 (advisory):** receipt §4 prose says "77 passed in 0.11s"; the captured evidence
  says "77 passed in 0.10s". Trivial timing-figure mismatch; pass count unaffected.
- **F-3 (advisory):** `test-output-l80.txt` contains PowerShell NativeCommandError
  wrapper text around a pytest-asyncio deprecation warning (stderr captured through the
  error stream). Content authentic; guard lines and pass line are intact and verbatim.
- No blocking findings. The L80 receipt is sound and its +1 attribution to c81249e9 is
  corroborated at the function-count level, supporting the blocker-report reframe §2.3
  premise (subject to L99/L107's own replay re-derivation lanes).

## 6. Non-claims

- Single-reviewer audit (L108); not an independent multi-agent review.
- No register change, no gate closure, no acceptance by inference — findings are advisory
  to the orchestrator, who remains the sole committer.
- No test runs were performed; pass-count claims are supported by the L80 capture and by
  static custody checks only.

## 7. Evidence directory

`docs/web-control-centre/evidence/independent-review-l108-20261211/`:
- `git-verification-l108.txt` — pins, c81249e9 existence/subject/stat, +1 def-count delta, blob custody, module static re-check, evidence-diff fidelity check
- `byte-identity-l108.txt` — landing→HEAD log/diff-stat emptiness, HEAD-vs-WT blob matches for all 4 files, working-tree state
- `credential-scan-l108.txt` — scan results and false-positive classification (no literals echoed)
