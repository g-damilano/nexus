# Password-first + inventory-UI + native-packager integration readiness — 2026-12-13

Reviewer: integration-readiness subagent (single agent; NOT an independent
multi-agent review). Reviewed the full uncommitted working tree on
`feature/web-control-centre-v01` at HEAD `945d80bc0ffd80de34d186d5368508f900b0f433`
(verified by `git rev-parse HEAD` this session). **No staging, commit, push,
merge, browser, network, container, live-server or credential action.** The
only files written by this review are this receipt and
`evidence/password-first-integration-receipt-20261213/`. All prior receipts,
evidence and sealed captures are untouched.

## Verdict: DONE — integration-ready as an uncommitted candidate, with declared limits

The three uncommitted slices (password-first auth, inventory change-review UI
incl. the D1 fix, current-source native packager) coexist on the current tree
with zero test failures across a combined 485-test focused union, all frozen
custody hashes match, both reviewer harnesses replay byte-identically on src
and mirror, the register is intact at 41 entries, and every modified/untracked
file is attributable to a known slice — except two runtime log files excluded
from the prospective allowlist (§6). Limits: no commit authority exercised,
source authorship UNKNOWN, the 7 AMBIGUOUS-H12 HOLD failures stand as recorded,
and installed-replay/Docker/browser gates remain separate authorities.

## 1. Frozen custody — verified by measurement (not inherited)

`evidence/.../custody-verification.txt` §1. All five frozen files match the
post-edit table in `password-first-source-custody-20261213.md` exactly:
bootstrap `48A3D69E…FE9B`, container_transport `AAE81EFC…8FE79`,
server `F154184A…02AA`, app.js `91792E1A…3364`, index.html
`E3E6C3A8…93CF`. Mirror equality proven byte-for-byte (identical SHA-256 per
pair; identical `git hash-object` blobs per pair). Diff stat vs HEAD:
48 tracked files, +2519/−671 — identical to the stat recorded in
`password-first-independent-20261213.md`; no drift since that review.

Reconciliation note: the D1 receipt's `36D087B7…` index.html reference was a
truncated record of a different measurement; the measured value
`E3E6C3A8…93CF` matches the custody evidence file exactly. app.js moved from
`7CBCF019…` (pre-fix) to `91792E1A…` via the single-line sign-in-text edit,
as that receipt records.

## 2. Reviewer harness replays (unchanged harnesses, current source)

Harness files re-measured, byte-unchanged (§ custody-verification §4):
D1 `8F16F1C5…563`, independent `1DD8AE46…D9B4`, functional `C1197477…D88C`.

| Run | Target | Exit | Result |
|---|---|---|---|
| D1 regression (7 probes) | src app.js | 0 | 7/7 PASS |
| D1 regression (7 probes) | mirror app.js | 0 | 7/7 PASS, byte-identical output |
| Independent 33-check | src app.js | 1 | 32 PASS, 1 recorded expectation change (H1, §3) |
| Independent 33-check | mirror app.js | 1 | identical output (hash-equal) |

**H1 explained, not weakened:** the independent harness's check
`H1-late-401-signs-out-current-session-existing-behaviour` asserts the LEGACY
unconditional late-401 sign-out (`session === ""` documentation probe). The
current product contains the session-bound fix at app.js:241
(`if (response.status === 401 && session === sentSession) signedOut();`, batch
variant at :2661), so the legacy behaviour no longer reproduces. This is a
superseded expectation of a frozen reviewer harness against newer product
code — recorded, harness left untouched, oracle not modified. All other 32
checks pass, including `K2-no-false-empty-comparison-claim-under-truncation`
(the D1 fix). The D1 fix region (app.js:1689–1760) was read directly and the
empty-claim gate requires `!detail_truncated && !impact_truncated` with
honest counts.

## 3. Combined focused-union pytest — ONE run, exact counts

`evidence/.../union-run-summary.txt` + full outputs. Canonical harness
`scripts/safe_pytest.py`, explicit 11-file union, Python 3.12.10
(`C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`; J:
interpreter deviation recorded as before):
**485 collected → 485 passed, native exit 0, offline-guard blocked events
`[]`, 0 failures, 2 pre-existing non-blocking warnings.** Per-file counts
sum exactly to 485.

The 7 AMBIGUOUS-H12 HOLD-floor tests were deliberately NOT included and NOT
re-run: both containing test files
(`tests/test_management_a02_projection.py`, `tests/test_management_batch_composition.py`)
are confirmed unmodified this session (empty `git status`/`git diff`), so the
recorded static-asset drift failures stand as HOLD, unfixed, unweakened.

## 4. Register verification — structured parse, unchanged

`evidence/.../register-parse.txt`: `UX-ACCEPTANCE-REGISTER-v1.json` parses to
41 requirements: **34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN** — matching the
CURRENT-STATUS fold. The register file was not modified by this verification.
No promotions, no register edits.

## 5. Privacy / hygiene scans

- Secret-pattern scan (private-key headers, AKIA, ghp_, sk-, long Bearer) over
  all tracked-modified and untracked files <2MB (excluding .log): **0 hits**.
- Trailing whitespace: new evidence files clean except 10 lines inside the two
  verbatim pytest-output captures (original-output fidelity preserved —
  exception recorded). The 26 trailing-whitespace lines in five sealed
  historical evidence files (inventory-review-ui / password-first-independent)
  are **sealed and were not edited**; exception recorded, not fixed.
- No static-asset text regressions: grep for `installation code|one-time
  token|access code` in app.js → 0 matches (both copies), consistent with the
  one-line sign-in-text fix.

## 6. Change attribution and prospective allowlist

`git status -uall` measured: 48 tracked-modified (46 excluding the two runtime
logs) + 65 untracked at draft time; **final prospective allowlist: 119 unique
paths** (`evidence/.../prospective-allowlist-20261213.txt`), composed of:

- 5 frozen management sources + 5 mirrors (password-first + D1 slice),
- ~35 modified test files (auth login-signature updates, inventory-UI,
  packaging-adjacent) — all consistent with the slices receipted in
  `password-first-independent`, `inventory-review-ui*`,
  `current-source-native-packaging*`,
- 3 new packager files + 2 new test files (untracked; hashes in custody §3),
- receipts + evidence directories of the prior slices,
- `docs/web-control-centre/CURRENT-STATUS.md` (fold added by the
  inventory-log-committed-replay slice; diff read and attributed),
- this receipt + its 12 evidence files.

**Excluded from the allowlist (recorded, not committed):** `nexus_debug.log`
(+407) and `nexus_info.log` (+391) — tracked runtime log files mutated by
local test runs during this campaign. They are runtime artifacts, not product
changes; no slice claims them. They must not be swept into a slice commit;
.gitignore treatment would be a source change outside this review's authority.

**Authorship:** every file above is attributed to a *slice*, not to a person.
Source author is UNKNOWN (as recorded in `password-first-independent-…md`);
the `7F4715P` producer reference remains unresolved. No authors invented.
No unexplained product change was found — nothing BLOCKED on attribution; the
two log files are the only non-slice mutation and are excluded above.

## 7. Declared limits (unchanged authorities)

- This is an uncommitted-candidate readiness review only: no commit/push/merge
  authority exercised; the allowlist is prospective.
- Installed-app replay (owned Linux container), Docker/Compose provisioning,
  browser qualification (H9) and any live/VPN action remain separate
  authorities and were not performed.
- Single-agent review; independent reviews cited are prior receipts, read-only.
- The 485-test union is focused, not a full-suite replay; no full-suite
  repetition was performed (anti-fragmentation rule respected).