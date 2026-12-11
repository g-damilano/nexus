# L104 receipt — independent soundness review of the L57 favicon-401 receipt (`838163b8`), 2026-12-11

Lane: L104 (VALIDATE). Single-reviewer audit. Backs L96's nit B (L48→L57 attribution
correction) and L92's "v2 excludes later 838163b8" staleness flag. Findings are
advisory to the orchestrator; no register change, no closure claims, no acceptance
by inference anywhere in this receipt.

- Write boundary (exact): this receipt + `docs/web-control-centre/evidence/independent-review-l104-20261211/`. Nothing else written by this lane. No edits to CURRENT-STATUS, ledger, register, `src/nexus`, `nexus/`, tests, scripts, or any other lane's artifacts (L99/L101/L102/L103 dirs observed pre-existing and untouched).
- Orchestrator is sole committer: **no commits, no pushes** by this lane.
- **No test runs, no docker, no worktrees.** Audit method: read-only git commands, file reads, and file-hash computations only.

## HEAD pins (verified at audit; orchestrator active — drift recorded)

- First pin: `107b69e09f5700005c5eb04c76686d8d00e28032`.
- Mid-audit: `1a377907` (fold L100 + dispatch L104) — committed by the orchestrator during the audit.
- Audit-time re-pin: `d3fceab5ebe0ef758a492ac0e184a8a7351d4f62`.
- Task expectation "d192fcc0 or later": `merge-base --is-ancestor d192fcc0 HEAD` exit 0 — **VERIFIED**. All observed pins are on `feature/web-control-centre-v01` and descend from the L57 landing.

## Q1 — Claim backing: SOUND (all 8 substantive claims carry their evidence)

| # | Receipt claim | Evidence checked | Verdict |
|---|---------------|------------------|---------|
| C1 | Root cause: `/favicon.ico` in neither the session-gate public set nor `ASSETS` → 401; pre-fix `<head>` (lines 3–10) had no `<link rel="icon">`, so browsers implicitly request it | `investigation.md` §Root cause; server.py refs **re-verified at `838163b8^`** (L42–49 ASSETS, L290–291 fetch-site, L292–295 public set, L296–298 401 gate — all exact); `before-state.txt` head excerpt shows no icon link pre-edit; L48 receipt check-9 line 31 ("favicon.ico → 401 … not in public-path list"); L45 receipt §3.4 line 51 + line 78 (same-origin favicon → 401) | SOUND |
| C2 | Fix option (a): one `<link rel="icon" href="/nexus-mark.svg">` line in `<head>` of BOTH index.html files; zero new public surface; mark already public `ASSETS` served `image/svg+xml`, covered by CSP `img-src 'self'` | `diff-l57.patch` (single `+` line per file; blob `45dbe511..18811bb9` for both); git blob transition **independently verified** (`838163b8^` → `838163b8`, src and mirror identical); icon-link count = exactly 1 in each file at HEAD; current sha256 `B344D225…`/30020 B matches receipt line 67; ASSETS/CSP/asset-handler refs re-verified at server.py:42–49/360/372–379 | SOUND |
| C3 | Mirror parity verified two ways (script exit 0; 6 nodeids) | `mirror-parity-l57.txt` (sha256/byte/length equality, fully-CRLF, icon line once per file, all True, exit 0); `verify-mirror-parity-l57.py` code-inspected (read-only, sound checks, no credential-shaped strings); `test-mirror-parity-nodeids-l57.txt` (6 passed, exit 0, guard lines); sha256 equality **independently recomputed at HEAD** | SOUND |
| C4 | Visual contract: 15 passed baseline → 16 passed after (1 new test `test_explicit_icon_link_targets_existing_public_static_asset`); static-markup contract only, explicitly NOT a browser claim | `test-baseline-preedit-l57.txt` RUN 1 (15 passed, exit 0); `test-visual-contract-l57.txt` (16 passed, exit 0); new test in `diff-l57.patch` and present at HEAD (`tests/test_management_visual_contract.py` line 86); guard lines on both runs | SOUND |
| C5 | Pinned-hash suites: 7 failed / 49 passed **identical before and after**; zero new failures; corroborated by L58's machine-generated floor at `3922ed75` | Baseline FAILED nodeids (lines 40–46) vs after FAILED nodeids (lines 165–171): **byte-identical, same order**; progress markers identical (`FF.FF..F…FF…`); both exit 1; guard lines on both; after-run failure detail shows the new normalized index digest `7048c234…` consistent with receipt line 69 and `mirror-parity-l57.txt` line 11; L58 commit subject "7F/…floor 7/7 verbatim" at `3922ed75` | SOUND (advisory A-2) |
| C6 | Lane window: start `3922ed75`, pre-edit effective `43cee469`, intervening commits docs-only (10 files), post-edit docs-only (17 files), lane-close HEAD `4ff95bae`; nothing touched `src/nexus`, `nexus/`, `tests/` | `git diff --name-only 3922ed75..43cee469` = 10 files, all docs; `43cee469..4ff95bae` = 17 files, all docs; `4ff95bae` is the parent of `838163b8`; `before-state.txt` pins match | SOUND |
| C7 | Guard-line format is the harness's own literal (`<repo>` not a redaction), `safe_pytest.py:171/178` | `scripts/safe_pytest.py:171` prints `Packaged imports: <repo>/src/nexus; offline guard active`; `:178` prints `Offline guard blocked events: {blocked}`; guard lines present in all 4 test evidence files | SOUND |
| C8 | Non-claims: no browser re-verification (preview pinned to older image), Safari SVG-favicon caveat, 401 for genuinely non-public paths unchanged, stale-pin failures remain open | Receipt §Non-claims consistent with `investigation.md` §Honest non-claims; landing commit touched 13 files — none is the register, CURRENT-STATUS, or any ledger | SOUND |

**No claim found that the evidence does not carry.** Every substantive claim in the
receipt is backed by at least one evidence file, and the git-side facts (blobs,
timestamps, ancestry, file hashes, line refs) were independently re-verified rather
than taken on faith. Full captures: `evidence/independent-review-l104-20261211/git-attribution-verification-l104.txt`.

## Q2 — `838163b8` attribution: SOUND

- `838163b8` = `838163b8acb202c1c3b419b25ae88315a0ee015c`, a **valid commit** on the branch (ancestor of every observed HEAD pin; 70 commits behind `1a377907`). Subject: "fix(ui): explicit icon link to existing public asset — favicon 401 root-cause resolved (L48 check-9), zero new public surface, mirror parity held, visual contract 16 passed". 13 files: the L57 receipt + 9 `*-l57*` evidence files + 2 index.html (+1 each) + 1 test (+16). **It IS the L57 landing** — confirmed.
- Position: parent is `4ff95bae` (the L58 receipt = the L57 receipt's own "HEAD at lane close"); preceded by `61a952f9`, `f0f52fa7`. Timestamp `2026-12-11 05:10:55 +0100` — matches L96's cited time exactly. Fold `55a84c24` ("fold L58 4ff95bae + L57 838163b8 landings", 05:22:09) exists exactly as L96 cited it.
- **The mislabel is NOT in the L57 receipt.** The L57 receipt (read in full, 163 lines) labels itself "Lane: L57 (BUILD)" (line 3) and correctly attributes the *finding origin* to "L48 rendered-browser-checks receipt (check 9)" (line 4) — a true statement, not a lane mislabel. The commit subject's "(L48 check-9)" likewise attributes the finding, not the lane. The mislabel lives in the **L60 receipt** (`upgrade-rollback-h02-l60-receipt-20261211.md`) **line 16**, within its §1: "`838163b8` (fix(ui): favicon/icon link, concurrent lane L48)". L96's nit B ("receipt line 16") refers to that L60 receipt line, which I verified verbatim.
- **CURRENT-STATUS fold correction is accurate**: line 2006 records "L57 landed at `838163b8`" with correct substance; lines 2045–2047 record the correction ("receipt §16 calls `838163b8` an 'L48 UI fix' — it is in fact the **L57** favicon landing; substance … unaffected"); lines 2890–2892 fold L96's nit B. One residual quirk: CURRENT-STATUS says "receipt §16", but the L60 receipt has **no section 16** — the attribution sits at line 16 of its §1. L96 already flagged this as a minor reference quirk (its receipt lines 68–69); the substantive correction is factually right. No action needed beyond the orchestrator's fold hygiene.

## Q3 — Build-context citations: SOUND (no build re-run)

- `bc0596c6011f04c1bb79dbd3ffd5f6b6d2c2d5fd` and `d6abeeb35e61263c440d3d069a00f4d49e17c412` both resolve as git **blob** objects (`git cat-file -t`).
- They equal `docker/management.Dockerfile` / `docker/management.Dockerfile.dockerignore` at **all** of: `0fefb182` (L92's verification pin), `e17721d8` (v2 build pin), `838163b8`, and HEAD (`d3fceab5`). `git diff --name-only e17721d8..838163b8 -- docker/` is **empty**.
- Coherence of "v2 excludes later 838163b8": the v2 image was built at pin `e17721d8` (03:40:52+01:00); `838163b8` postdates it (05:10:55+01:00) and is a descendant (`merge-base --is-ancestor e17721d8 838163b8` exit 0); the only build-relevant change in that range is the one-line index.html icon link; the Dockerfile/dockerignore blobs are identical across the range. The claim is **coherent and verified** — consistent with L60's own post-lane drift disclosure and L92's staleness flag. No build was executed by this lane.

## Q4 — Non-closure framing + hygiene: SOUND

**Non-closure framing** — the L57 receipt claims NO register change, NO gate closure, NO acceptance by inference:
- Line 134: register/CURRENT-STATUS/ledger/other-lane artifacts explicitly NOT touched; line 149: "the Q02 / L48 check-9 disposition remains the orchestrator's decision".
- §Non-claims (lines 146–163): no browser re-verification (preview serves an older pinned image; rebuild forbidden/out of scope), Safari caveat not qualified, genuinely-non-public-path 401 unchanged, stale-pin failures remain open ("neither fixed nor caused").
- `investigation.md` §Honest non-claims mirrors all of the above. The landing commit's 13-file stat contains no register/status/ledger file. **Framing is clean.**

**Hygiene** — independent credential scan of the receipt + all 9 evidence files (see `credential-scan-l104.txt`):
- **Zero credential literals.** Hits: `tokens.css` stylesheet filename ×2 (known false-positive class, disclosed by the receipt) and the receipt's own scan-section text ×4 (self-referential pattern names). `verify-mirror-parity-l57.py` inspected as code: paths, sha256 hex, CRLF logic only — no credential-shaped strings. No digest-class hits arose.
- Advisory A-3: the receipt's "The only pattern match was `tokens.css`" slightly under-describes its own scan-section text (which also matches the pattern set, self-referentially — the same class L61's CURRENT-STATUS entry disclosed). The zero-literal conclusion holds independently.
- **Byte-identity**: `git diff --stat 838163b8..HEAD -- <receipt path> <evidence dir>` is EMPTY (exit 0) at both `1a377907` and `d3fceab5`; `git log 838163b8..HEAD -- <paths>` is empty. The receipt and evidence dir are byte-identical from the landing commit to HEAD. Custody inventory (line counts + sha256 of all 10 files) recorded in the receipt's evidence dir.

## Q5 — Boundary: SOUND

- Pre-existing working-tree state recorded BEFORE this lane's writes: `M docs/web-control-centre/CURRENT-STATUS.md` (orchestrator's; later observed staged by the orchestrator mid-audit) + untracked L99 receipt/evidence dir. Concurrent-lane L101/L102 artifacts appeared mid-audit (orchestrator landing them). **None were touched.**
- This lane added exactly two boundary paths: `docs/web-control-centre/independent-review-l104-receipt-20261211.md` and `docs/web-control-centre/evidence/independent-review-l104-20261211/` (3 evidence files: git-attribution-verification-l104.txt, credential-scan-l104.txt, evidence-inventory-l104.txt). Zero modifications anywhere else by this lane; no source/test/doc edits; no CURRENT-STATUS/ledger/register edits; no commits/pushes; no test runs; no docker; no worktrees.

## Advisories (non-falsifying; for orchestrator fold hygiene only)

- **A-1**: `diff-l57.patch` context lines carry an encoding artifact ("Nexus ┬À Local management", "┬º", "ÔÇö") — a capture-time code-page artifact in the evidence file. The substantive facts (blob hashes `45dbe511`/`18811bb9`/`f2da3065`/`f45d3b67`, single-line additions) are independently git-verified and exact; the inserted icon line is pure ASCII. Cosmetic.
- **A-2**: the baseline pinned-hash transcript is a **verbatim transcription** from shell background output (provenance disclosed at `test-baseline-preedit-l57.txt` lines 4–9), not a runtime file capture; the after-edit run is a direct capture. The receipt discloses this (lines 86–87). Failure-set identity is corroborated by identical nodeid strings, identical progress markers, and L58's machine-generated floor. Non-falsifying.
- **A-3**: receipt's "only pattern match was `tokens.css`" under-describes the self-referential scan-section hits (see Q4). Zero-literal conclusion independently confirmed. Cosmetic.
- **A-4**: the dispatch brief's evidence-file list differs from the directory in name/detail (brief: `test-pinned-hash-suites-l57.txt` / `diff-l57.txt`, 7 files; actual: `test-pinned-hash-suites-after-l57.txt` / `diff-l57.patch`, 9 files incl. `investigation.md` + `before-state.txt`). The receipt itself references the **correct actual** filenames (lines 38, 79, 99, 113) and is internally consistent — the brief's list was approximate. Recorded for completeness; this scan covered all 9 (superset).

## Non-claims (this receipt)

- Single-reviewer audit (L104); not an independent-agent multi-review chain.
- No register change; no gate closure; no acceptance by inference — H02/H12/Q02 dispositions remain exactly as the register and orchestrator holds define them.
- No build re-run, no docker operation, no browser verification, no test execution.
- Findings are advisory to the orchestrator; nothing here authorizes a fold, a landing, or a disposition change.

## Evidence index (this lane)

- `evidence/independent-review-l104-20261211/git-attribution-verification-l104.txt` — raw read-only git captures (pins, timestamps, ancestry, blob transitions, build-context blobs, byte-identity, lane-window diffs, server.py line refs, harness literals).
- `evidence/independent-review-l104-20261211/credential-scan-l104.txt` — scan method, all hits verbatim, classification, zero-literal conclusion.
- `evidence/independent-review-l104-20261211/evidence-inventory-l104.txt` — custody inventory: line counts + sha256 of the L57 receipt and all 9 evidence files at HEAD, plus working-tree index.html parity cross-check.