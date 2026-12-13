# Password-first committed-candidate focused replay — receipt (2026-12-13)

**Scope:** independent, read-only verification and ONE focused replay of the
committed password-first candidate `a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb`
(parent `945d80bc0ffd80de34d186d5368508f900b0f433`) on
`feature/web-control-centre-v01`. **No source/test/old-record edits, no staging,
no commit, no push, no deploy, no browser, no SSH, no credential use.** The only
files written by this review are this receipt and
`evidence/password-first-committed-replay-20261213/`.

## Verdict: DONE — source-qualified committed-candidate replay, with declared limits

## 1. Commit identity and path set

- HEAD `a97f0b5f`, parent `945d80bc` — both verified by `git rev-parse`.
- Commit subject: "feat(management): replace installation codes with password-first
  setup". The author/committer field records the user (Giacomo Damilano) as the
  **committer**, not the implementation author.
- **Path set exact:** `git diff-tree` on the commit yields **119 paths**; the
  prospective allowlist (`password-first-integration-receipt-20261213` evidence)
  yields 119 paths; `Compare-Object` is empty — **committed set == allowlist**.
- **Privately preserved logs:** `nexus_debug.log` and `nexus_info.log` are tracked,
  last touched by commit `267b0d1b` (not this commit), absent from the commit path
  set, and clean in status. Excluded from the commit as directed; preserved
  privately; not product changes.
- Working tree porcelain: **0 entries** before and after this review.

## 2. Custody — verified by measurement, not inherited

All frozen custody values re-measured this session (SHA-256 + `git hash-object`):

| File | SHA-256 | Blob | Match |
|---|---|---|---|
| bootstrap.py (src+mirror) | `48A3D69E…FE9B` | `cc8d0da6…` | ✓ custody §1 |
| container_transport.py (src+mirror) | `AAE81EFC…8FE79` | `103ce64b…` | ✓ |
| server.py (src+mirror) | `F154184A…02AA` | `18d78445…` | ✓ |
| app.js (src+mirror) | `91792E1A…3364` | `fa4606d7…` | ✓ |
| index.html (src+mirror) | `E3E6C3A8…93CF` | `6d00d5a3…` | ✓ |

All five mirror pairs byte-identical. The five §3 new product/test blobs match
exactly (`4367B74D…`, `61CC26A6…`, `5B76E124…`, `19B1463C…`, `51C3C541…`).

**app.js note:** the change from `7CBCF019…` to `91792E1A…` is the single-line
sign-in-guidance text edit (line 122, removing the negative-concept sentence that
was the narrow finding in `password-first-independent-20261213.md`). No auth
logic changed; the session-bound late-401 fix (line 241, batch variant 2661) and
initialisation-mode handling are intact. **No material source change for auth →
the held-out security cases were NOT re-run** (per the review directive).

**Harness custody discrepancy (recorded, sealed evidence not edited):** the
integration evidence `custody-verification.txt` line 59 records the functional
harness as `C119747737A02D14049DAFC96686EDB23A961F6473D88C`, dropping 16 middle
characters. The two original receipts record the full
`C119747737A02D7E43BA67E939D7C32B14049DAFC96686EDB23A961F6473D88C`, which matches
this review's measurement exactly. This is a transcription artifact of the same
kind as the already-documented index.html truncation; the harness file itself is
unchanged.

## 3. Focused 485-union replay — ONE run

- **Selected count pinned before the run:** `--collect-only` through the canonical
  harness → **485 tests collected**, collect exit 0, guard blocked events `[]`.
  Exact match with the integration receipt's collect total and per-file sum.
- **Run:** same explicit 11-file union, canonical `scripts/safe_pytest.py`,
  Python 3.12.10 (`C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`;
  campaign-pinned J interpreter deviation carried forward), plugins
  `-p pytest_asyncio.plugin -p zt_real_loguru -p scripts.egress_diagnostic_test_cleanup`,
  real-loguru preload qualified via PYTHONPATH.
  **Result: 485 passed, 2 warnings, native exit 0, offline-guard blocked events
  `[]`, 107.80s.** Import assertion printed: "Packaged imports: <repo>/src/nexus;
  offline guard active".
- The 2 warnings are the same pre-existing, non-blocking pair as the integration
  receipt: asyncio fixture-loop-scope deprecation, and `NotAppKeyWarning` at
  `server.py:512` (native-package build test; the zipfile duplicate-name line in
  the summary belongs to that same build test).
- **No full-suite replay** and **no re-run of the 7 AMBIGUOUS-H12 HOLD-floor
  tests**: both containing files (`test_management_a02_projection.py`,
  `test_management_batch_composition.py`) are absent from the 119-path commit —
  unmodified — so the recorded static-asset HOLD floor stands, unfixed, unweakened.

## 4. Post-run drift check

19 distinct files (5 frozen sources, 5 new product/test blobs, 11 union test
files) hashed before and after both harness invocations: **all identical**. HEAD
unchanged; porcelain 0 before and after. (`custody-hashes-pre-run.txt`,
`custody-hashes-post-run.txt`.)

## 5. `git show --check` — code clean, capture exceptions recorded

- `git show --check a97f0b5f` reports **21 trailing-whitespace flags across 4
  files** — all verbatim pytest-output captures (2 password-first-independent
  captures: 11 lines; 2 integration union captures: 10 lines). **Zero flags on
  any source, test, script, or product file: code clean.**
- Independent whole-file scan finds **36 trailing-whitespace lines across 7
  capture files** — exactly the declared figure, and matching the integration
  §5 breakdown (10 in the two union captures + 26 in the five sealed historical
  captures). The 15-line difference (3 inventory-review captures:
  `pytest-output.txt`, `pytest-rerun-output.txt`, `pytest-replay-output.txt`) is
  because those files are committed as **binary** (`Bin 0 -> 2526/2524 bytes`),
  which `--check` does not scan; their blobs do contain the lines (verified by
  `git cat-file` + scan).
- All 7 files are verbatim output captures whose fidelity was intentionally
  preserved; the exceptions are **explicitly user-authorized for this commit**.
  Recorded as capture exceptions — this is neither a repeat of any prior
  non-compliance claim nor a claim that the tree is whitespace-clean everywhere.

## 6. Register and standing exclusions

`UX-ACCEPTANCE-REGISTER-v1.json` re-parsed read-only: **41 requirements —
34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN**, unchanged. Exclusions remain: register
34/2/5, **H9** (browser/installed-app qualification), **H12** (7 AMBIGUOUS
static-asset HOLD failures).

## 7. Custody and authorship statement

- **Original author: UNKNOWN.** The commit's author field identifies the committer
  (the user), not the implementation author. The producer receipt for the auth
  source work remains **MISSING** (carried from `password-first-independent-…`
  and integration §6); the `7F4715P` reference remains unresolved. Nothing here
  invents an author or a method-compliance claim.
- **Source custody verified by measurement, not browser proof:** the five frozen
  hashes match the commit and the custody tables; this is source-level custody
  only and certifies no browser-level or installed-app behavior.

## 8. Hygiene limits (not performed, separate authorities)

- The standalone actual-first-screen **user manual Docker preview on port 18766**
  was **not touched** by this review: no browser, no password entry, no SSH, no
  container interaction. It remains a separate user/manual activity.
- The **new native qualification** owned by the other worker is isolated; no
  source overlap with this commit's reviewed set; nothing here certifies it.
- Deployment, push, merge, and live-server authority remain untouched.

## Evidence index (`evidence/password-first-committed-replay-20261213/`)

- `commit-pathset-verification.txt` — 119-path set identity, log exclusion,
  committer-vs-author note.
- `custody-hashes-pre-run.txt` / `custody-hashes-post-run.txt` — frozen sources
  (+blobs), mirrors, new blobs, harness files, union test files; pre/post
  identical.
- `git-show-check-capture.txt` — verbatim `git show --check` output (48 lines:
  header + 21 flags + 21 content lines).
- `union-collect-pin.txt` — pinned 485-test collection tail.
- `union-run-output.txt` — full 485-passed run output.
- `register-parse.txt` — 41 requirements, 34/2/5.