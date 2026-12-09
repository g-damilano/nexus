# UX register reconciliation receipt — 2026-12-09

Lane: L6 Developer (docs-only). Branch: feature/web-control-centre-v01.
Scope: gated-UX register reconciliation refresh. This receipt documents working-tree
edits only. No commit, no push, no browser run, no test execution, no publication.

## 1. HEAD state and movement during the slice

Verification HEAD at slice start: `5f4e725abc34c018758f92a015adf920d7c685cc`
("Status record: ND-06 fixture-only native transaction seam landed at 7219c404").

HEAD moved six times during the slice:

- `5f4e725a` -> `f782b106f5c8649cecdfe5205ec689a4e3d9e4a7`
  ("Status record: main-index landing ab1afb17, L5 diff review state, L8 ND-08 delegation").
  `f782b106` is docs-only: `docs/web-control-centre/CURRENT-STATUS.md` +21 lines, nothing else.
  `git diff --name-only 5f4e725a f782b106 -- src/nexus/management/static nexus/management/static`
  is empty; HEAD blob hashes for app.js/index.html/style.css re-read at `f782b106` are identical
  to the pins recorded below.
- `f782b106` -> `46f4e53514a876798f675ddd385faae823eb2746`
  ("ND-08 login-free sanitized status projection fixture seam (L8)"). Landed three files,
  +752 lines, no deletions: `docs/web-control-centre/nd-08-status-projection-fixture-slice-20261209.md`
  (+184), `scripts/management_status_projection.py` (+242), `tests/test_management_status_projection.py`
  (+326). No static-asset or register/plan files touched; `git diff --name-only f782b106 46f4e535`
  over both static dirs is empty; HEAD blob hashes for app.js/index.html/style.css re-read at
  `46f4e535` are identical to the pins recorded below.
- `46f4e535` -> `41a1bc8e34d4f0d911949af6f8846f020a5c920a`
  ("Status record: ND-08 fixture-only projection seam landed at 46f4e535"). `41a1bc8e` is
  docs-only: `docs/web-control-centre/CURRENT-STATUS.md` +22 lines, nothing else.
  `git diff --name-only 46f4e535 41a1bc8e -- src/nexus/management/static nexus/management/static`
  is empty; HEAD blob hashes for app.js/index.html/style.css re-read at `41a1bc8e` are identical
  to the pins recorded below.
- `41a1bc8e` -> `42147d02519c5c48592b441cd34bb3348af33681`
  ("Status record: ND-08 main-index landing 08b20041; L5/L6 still in flight"). `42147d02` is
  docs-only: `docs/web-control-centre/CURRENT-STATUS.md` +9 lines, nothing else. Static-dir diff
  empty; app.js/index.html/style.css HEAD blob hashes re-read identical.
- `42147d02` -> `b49e9354a6642c35afa8d5640102aefc1c515126`
  ("feat(management): fail-closed applied-revision write boundary at managed success (L5)").
  Six files, +568/−2: `docs/web-control-centre/applied-revision-boundary-v1.md` (+173),
  `src/nexus/management/configuration.py` (+40) and `nexus/management/configuration.py` (+40),
  `src/nexus/runtime.py` and `nexus/runtime.py` (+11/−1 each), and
  `tests/test_applied_revision_boundary.py` (+295, previously untracked). This landing committed
  the previously dirty runtime/configuration mirror copies noted in §9(c). Static assets untouched;
  HEAD blob hashes re-read identical.
- `b49e9354` -> `f5eca930a294313703de8228a294b27d956696fd`
  ("docs(status): record L5 applied-revision boundary landing b49e9354 and L9 launch").
  Docs-only: `docs/web-control-centre/CURRENT-STATUS.md` +23 lines, nothing else. Static-dir diff
  empty; app.js/index.html/style.css HEAD blob hashes re-read identical at `f5eca930`. All hashes
  and locators in this receipt and in the plan edits therefore remain valid at the current HEAD
  `f5eca930`.

Commit chain window (oldest first, `git log --oneline` at `f5eca930`):

| Commit | Subject |
| --- | --- |
| `7439b31c` | Record ND-02 integrator commit and exact remote readback |
| `70b4083d` | Add ND-03 deployment lifecycle contract seam with 50 fixture tests |
| `eaecd4bb` | Record ND-03 lifecycle seam integration in current status |
| `7db0bdbe` | Add regression verification receipt for d7825bd4 population replay |
| `74278053` | Add authenticated provider catalogue read seam over ProviderLibrary |
| `241396c7` | Record regression receipt and provider read-seam landings in current status |
| `7219c404` | ND-06 fixture-only native target-side transaction seam (L7) |
| `5f4e725a` | Status record: ND-06 fixture-only native transaction seam landed at 7219c404 |
| `f782b106` | Status record: main-index landing ab1afb17, L5 diff review state, L8 ND-08 delegation |
| `46f4e535` | ND-08 login-free sanitized status projection fixture seam (L8) |
| `41a1bc8e` | Status record: ND-08 fixture-only projection seam landed at 46f4e535 |
| `42147d02` | Status record: ND-08 main-index landing 08b20041; L5/L6 still in flight |
| `b49e9354` | feat(management): fail-closed applied-revision write boundary at managed success (L5) |
| `f5eca930` | docs(status): record L5 applied-revision boundary landing b49e9354 and L9 launch |

`7219c404` and `5f4e725a` are the native-transaction lane landings; `f782b106`, `41a1bc8e`,
`42147d02` and `f5eca930` touch CURRENT-STATUS.md only; `46f4e535` is the ND-08 fixture seam
(docs receipt + script + one test); `b49e9354` is the L5 applied-revision-boundary landing
(six files, +568/−2). Static-asset blobs are unchanged across the whole window since `eaecd4bb`.

## 2. Identity anchors: git blob hashes and scope-labeled SHA-256

Repository config is `core.autocrlf=true` with `text:auto` for static assets: HEAD blobs are
stored LF, the worktree is checked out CRLF. Git blob hashes are CRLF-agnostic and are the
identity anchors. SHA-256 values differ between the two scopes; both are recorded here with
explicit scope labels rather than silently picking one.

### 2.1 Git blob hashes at HEAD (identity anchors)

| File | Blob hash |
| --- | --- |
| src/nexus/management/static/app.js | `18d99398096c3eceaa341682afb8be4c6249c63c` |
| src/nexus/management/static/index.html | `3d53a3a0630b31ee8adf11a8c236267f16034ce4` |
| src/nexus/management/static/style.css | `1f37d42cbe3d83dc374502494615662a5eee5b84` |
| src/nexus/management/static/tokens.css | `b6857fdc7da4acc1f7a28007498404b3883b61ca` |
| src/nexus/management/static/components.css | `cca6ffe49cbe588c63f1f9bdebcd7811e2f0d882` |
| src/nexus/management/static/icons.svg | `9986cd8c5fd1d7c21e398ba4992d4a22f019848c` |
| src/nexus/management/static/nexus-mark.svg | `04ff014c96e38e0fcf5948eb193d769849ffb54a` |

All seven re-confirmed by fresh `git rev-parse HEAD:<path>` / `git cat-file blob` reads this
session at `5f4e725a`, `f782b106`, `46f4e535` and `41a1bc8e` (identity re-reads recorded in §1);
the app.js/index.html/style.css trio was additionally re-read fresh at `42147d02`, `b49e9354` and
`f5eca930` — identical in every case, and the static-dir diffs across all later movements are
empty. The other four static assets are unchanged since `eaecd4bb` per the commit chain above.

### 2.2 SHA-256, worktree scope (CRLF-checked-out bytes)

| File | SHA-256 | CRLF count | Bytes |
| --- | --- | --- | --- |
| app.js | `36d077ef1ab4e67a7c030435229eedd0d8efe45e5eee39e55936c8eafbe31585` | 2569 | 147476 |
| index.html | `a27759480068d2363c09c8a54c9571affbddfcf15f2526eb27a5da5c3564c118` | 268 | 29962 |
| style.css | `b65da081044e2a9147c2c9e40d9f39139f77e556753356f80af9977851d0892d` | 35 | 2399 |

### 2.3 SHA-256, HEAD-blob scope (LF-stored bytes)

| File | SHA-256 | CRLF count | Bytes |
| --- | --- | --- | --- |
| app.js | `07264d24b1060b9d5122a889bb9bef0d9a817f94d3ca41b10ed436b935dcfd45` | 0 | 144907 |
| index.html | `2a68f72e3a8381998cffdcc27052f669420fc16a0ea457b137cd4ba5a8f6d3dc` | 0 | 29694 |
| style.css | `fb53b28290b62a88d7cf77c670f0a30031e8261b083f48e4536ae5fa8512ec08` | 0 | 2364 |

Both value sets are honest; neither is "wrong". Consumers must label the scope. app.js is not
dirty in git despite the byte difference between scopes (autocrlf normalization).

### 2.4 Superseded-pin correction (f6bf7577)

The app.js blob at `f6bf7577` is `a6dbde667837a69d365bbe53dbe01015eefbd0cc`, which differs from
the HEAD blob `18d99398…`. The f6bf7577-era pin is superseded by the re-pin above. Register L03
wording "selectively integrated at f6bf7577" remains accurate as history (the integration commit
is real); this receipt flags the blob correction so the old pin is not reused.

## 3. Plan §2 baseline-hash refresh (UX-IMPLEMENTATION-PLAN-v1.md, line 13)

Edits applied (single line, 2 insertions / 2 deletions in the file diff):

1. Three stale static-asset pins replaced with HEAD blob hashes:
   app.js `8060ad15…` -> `18d99398…`; index.html `ab8174e4…` -> `3d53a3a0…`;
   style.css `c51b30e5…` -> `1f37d42c…`. The four unchanged pins (tokens.css, components.css,
   icons.svg, nexus-mark.svg) are left as-is.
2. The sentence "All seven … unchanged since round 21" was corrected minimally: the three
   re-pinned assets changed after round 21; the other four are unchanged since round 21.
3. server.py and configuration.py pins are annotated as stale and deliberately NOT refreshed
   (per the slice directive: skip in-flight edits, note pending refresh). Scope correction and
   post-landing update (fresh reads at `f5eca930`):
   - server.py stale pin `c39169775697a8ec0beac7f8e58830713e50f0a2`; HEAD blob
     `74fef880c62f729888448be9dc61d72f93d39767` (unchanged across the whole chain). Its SHA-256
     `9e6d759088a4ac3de0572c5d72f63247ac26ce28ff00e1d92cbfaa05e93fa9ce` (50361 bytes claimed) is
     the HEAD-blob (LF-stored, 49388 bytes) scope value — an earlier draft of this receipt
     mislabeled it as worktree scope. The true worktree (CRLF) SHA-256 is
     `785efd7e7d44780255455f22564d1b210dcb83f4df37346ce45249aef5e50b36`; worktree bytes ==
     blob bytes with LF→CRLF conversion, verified.
   - configuration.py stale pin `939fa29eade2291e357cd65f5a4940df4a6a1032`; HEAD blob
     `ee393413d73b302baaec095e920283a1ae948538` (changed from `bff27032da00f03595e6f9f83a37f1db3218d0ac`
     when `b49e9354` landed the +40-line edits). Blob-scope SHA-256
     `cbc762af46bc574e64fcb6b3789b85225738e739daa7fd0e4936949b7cb528e2` (22746 bytes); worktree
     SHA-256 `ef123ee0cee2e503d08de4361e23ca2239f771ffef0508e9c6eacb8d66933904` (23226 bytes).
     Both src/nexus and root-mirror copies are committed and clean at `b49e9354` — the earlier
     "both dirty" note was accurate only before that landing.
   The pending-refresh annotation in the plan text was updated to the current HEAD blob values
   (`74fef880…`, `ee393413…`) while the skip decision itself stands per directive.
4. Round 21/22 publication history text ("Read [round 21 publication]… 1866 passed… Round 22
   Windows bootstrap/packaging 50 passed / 1 skipped; Linux environment held…") left untouched —
   recorded historical results, not re-executed.

## 4. Plan §9 locator annotation (UX-IMPLEMENTATION-PLAN-v1.md, line 104)

The §9 stage-05 text cites baseline-era line numbers (updateReview 170–193, refresh handler
1095–1103, submit 1064–1094). These are obsolete. Verified HEAD locators (re-confirmed via
`git grep` at HEAD):

| Behavior | Baseline-era locator (obsolete) | HEAD locator (app.js) |
| --- | --- | --- |
| closeEditor | — | 539 |
| updateReview | 170–193 | 738 |
| requestControl | — | 1182 |
| BATCH_CAPACITY_NOTICE | — | 1764 (also referenced 1869, 2044) |
| provider-refresh / loadProviderSetup | — | 2163 |
| batch-refresh | — | 2025 |
| service-form submit | 1064–1094 | 2459 |
| refresh click handler | 1095–1103 | 2510 |

A locator note was appended to §9 marking the old numbers obsolete-with-resolution and citing
the HEAD locators. Recovery-behavior requalification against current HEAD UI bytes remains
pending (no behavioral claim is made here). The register contains no references to plan line
numbers, so no register cross-link was needed.

## 5. BATCH_CAPACITY_NOTICE correction

The register/receipt history framed batch capacity handling as "selectively integrated at
f6bf7577". Correction: BATCH_CAPACITY_NOTICE also exists at HEAD (app.js:1764, referenced at
1869/2044), so the feature is not exclusive to the f6bf7577 blob. The register L03 wording stays
as history ("selectively integrated at f6bf7577" — true of that commit); this receipt flags the
correction so HEAD-state claims are not understated.

## 6. Register edits (UX-ACCEPTANCE-REGISTER-v1.json) — per-case dispositions

All edits are audit-text/evidence/history refreshes. NO status flips, NO disposition flips, NO
new top-level keys, NO baseline changes. Disposition vocabulary used: `historical_scope`,
`reopened_composition`, `usability_followup`, `hold`, `not_run`.

Full per-case table at HEAD `f5eca930` (41 requirements; register content identical across the
whole chain `f782b106`, `46f4e535`, `41a1bc8e`, `42147d02`, `b49e9354`, `f5eca930` — none of those
commits touches the register; the register working-tree diff of this slice is the only change):

| Case | Status | Disposition |
| --- | --- | --- |
| B00 | PASS_SCOPED | historical_scope |
| B01 | PASS_SCOPED | historical_scope |
| S01 | PASS_SCOPED | historical_scope |
| S02 | PASS_SCOPED | historical_scope |
| S03 | PASS_SCOPED | historical_scope |
| S04 | PASS_SCOPED | historical_scope |
| S05 | PASS_SCOPED | historical_scope |
| S06 | PASS_SCOPED | historical_scope |
| S07 | PASS_SCOPED | reopened_composition |
| C01 | PASS_SCOPED | reopened_composition |
| C02 | PASS_SCOPED | historical_scope |
| C03 | PASS_SCOPED | reopened_composition |
| E01 | PASS_SCOPED | usability_followup |
| E02 | PASS_SCOPED | historical_scope |
| E03 | PASS_SCOPED | historical_scope |
| E04 | PASS_SCOPED | usability_followup |
| P01 | PASS_SCOPED | historical_scope |
| P02 | PASS_SCOPED | historical_scope |
| P03 | PASS_SCOPED | historical_scope |
| P04 | PASS_SCOPED | historical_scope |
| P05 | PASS_SCOPED | usability_followup |
| P06 | PASS_SCOPED | historical_scope |
| R01 | PASS_SCOPED | historical_scope |
| R02 | PASS_SCOPED | historical_scope |
| R03 | PASS_SCOPED | historical_scope |
| R04 | PASS_SCOPED | historical_scope |
| R05 | PASS_SCOPED | historical_scope |
| R06 | PASS_SCOPED | historical_scope |
| R07 | PASS_SCOPED | historical_scope |
| L01 | PASS_SCOPED | historical_scope |
| L02 | PASS_SCOPED | usability_followup |
| L03 | HOLD | hold |
| D01 | PASS_SCOPED | hold |
| D02 | HOLD | hold |
| D03 | PASS_SCOPED | hold |
| D04 | PASS_SCOPED | hold |
| H01 | NOT_RUN | not_run |
| H02 | NOT_RUN | not_run |
| Q01 | NOT_RUN | not_run |
| Q02 | NOT_RUN | not_run |
| Q03 | NOT_RUN | not_run |

Cases with content changes vs HEAD (9): S07, C01, C03, E01, E04, P05, L02, L03, D02.

Per-case edit summary:

- **S07 / C01 / C03** — A01 carry-forward audit text (receipts `a01-qualified-20261204.md`,
  `a01-paired-installed-20261204.md`). Dispositions stay `reopened_composition`; statuses untouched.
- **E01** — PASS_SCOPED A02 selective-integration history entry: N216 editor 45/45 and native T6
  216/216 recorded as SEPARATE cohorts (not merged into one population).
- **E04** — HOLD-status obligation history: 320×800 native T6 1 pass / 1 fail recorded; the 320px
  obligation lives in execution_history only (source: `a02-independent-disclosure-hold-20261204.md`
  lines 21–22, 31, 44, 70). Status untouched.
- **P05** — A02 history: N216 45/45, native T6 216/216, N72 320–1920.
- **L02** — `usability_followup` disposition with A02 text; PASS_SCOPED UI-X combined history
  (accounts 30/30 + native T6 46/46 on owner `f6bf7577add2909fcff0f7ceeeea76400737029c`; ZIP SHA256
  `1318c074…`; manifest `54ed8bfb…`). Cites `ui-x-combined-installed-20261204.md`.
- **L03** — stale-claim flag (see §7); entry reworded; PASS_SCOPED history entry added (U01–U08 on
  owner `24f271ea6fb084216c42cc1088e588db89e8fdad` + selective integration at f6bf7577); evidence
  adds `../bulk-import-ui-critical-acceptance-20261204.md` and `../ui-x-combined-installed-20261204.md`.
  Status stays HOLD.
- **D02** — `current_disposition` extended with LOG-R source-only note; evidence line appended with
  `../runtime-log-source-integrated-20261204.md` (verified inside the D02 block, not D04). No
  execution_history added. Status stays HOLD.
- **D01 / D03 / D04** — verified to already carry `UX-07-INTEGRATED-20261203` /
  `UX-07-PRODUCER-FINAL-CANDIDATE2` with 2-entry execution_history; no text edits were required,
  so they do not appear in the changed-case list. D02 vs D03 semantics were NOT conflated in any
  edit.

H01/H02 and Q01–Q03 remain NOT_RUN and were not touched. INV01–INV10 invariants untouched.
PASS_SCOPED semantics preserved: named historical evidence only, never human or whole-product
acceptance.

## 7. Contradiction flags (register claim vs actual receipt)

- **L03 stale claim — FLAGGED AND CORRECTED.** The register entry previously said batch import UI
  was "explicitly unimplemented … NOT_RUN". Actual receipts show bounded U01–U08 PASS_SCOPED on
  owner `24f271ea6fb084216c42cc1088e588db89e8fdad` (`bulk-import-ui-critical-acceptance-20261204.md`)
  plus selective integration at f6bf7577. The entry was reworded to match the receipts; the status
  stays HOLD and requalification against current HEAD UI bytes is pending. This receipt flags the
  contradiction rather than propagating it.
- **Bulk-import receipt attribution — CORRECTED.** `bulk-import-ui-critical-acceptance-20261204.md`
  is the independent bounded L03 critical acceptance (U01–U08 PASS_SCOPED; owner `24f271ea…`;
  product `479c1885…`; wheel SHA256 `e69cafd4…`; ZIP SHA256 `aa0d3679…`; manifest `e523c1b2…`).
  It is cited under L03, NOT L02. L02 cites `ui-x-combined-installed-20261204.md` (f6bf7577;
  accounts T6 46/46 seam). The earlier mis-attribution was corrected in the register evidence lists.
- **D02 LOG-R scope — recorded honestly.** `runtime-log-source-integrated-20261204.md` (LOG-R,
  PASS_SCOPED, source integrated + remote readback pending; canonical app `6bc96d67…`, repaired
  owner `162e6857…`, follow-up `d5c66c18…`; retention 256 rows; snapshots ≤64 copied rows)
  explicitly states it is "not … full D02 logs". It is linked via evidence + disposition text only;
  D02 stays HOLD; no execution_history added; no full-D02 claim made.
- **A02 receipt headers.** All four A02 receipt headers were verified this session. A02 receipts
  contain no case-ID references; entry-block links cite them generically with honest scope text.

## 8. UI-commit open obligations (receipt-only documentation)

Four UI commits have zero register coverage (confirmed by register grep):

| Commit | Subject (2026-12-06) |
| --- | --- |
| `185cb96c` | Implement owner-authorised browser password initialisation and visible Settings |
| `d7825bd4` | Gate provider Settings setup behind current sample verification |
| `d1f6719f` | Implement (provider Settings / UI lane) |
| `9da9e1e0` | Implement (provider Settings / UI lane) |

These are documented in this receipt and in entry text only. NO register case was edited to absorb
them (that would fabricate associations), NO new top-level key was added, and NO status was flipped.
Their acceptance obligations remain open pending proper register reconciliation by the owning lane.

## 9. Verification results

Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`. All checks ran
as script files under `C:\Users\giaco\AppData\Local\Temp\opencode\` (PowerShell mangles inline
Python quoting).

### (a) JSON validity and integrity (before/after counts)

- `json.load` on the edited register: OK (no exception).
- Requirements: 41 (HEAD) = 41 (worktree). Execution records: 12 = 12. per_case keys: 41 = 41.
- Top-level keys equal: `baseline, currentness_record, execution_records, requirements, scope,
  statuses, schema_version`.
- `statuses` block: unchanged. `baseline` block: unchanged. per_case key sets: equal.
- Status flips vs HEAD: 0. Disposition flips vs HEAD: 0. Requirement id sets: equal.

### (b) Cited-receipt existence cross-check

- 35 distinct `../…md` receipt paths cited in the register: ALL exist (0 missing).
- Two further `.md` mentions are in-text descriptive cross-references, not evidence citations:
  bare `producer-receipt.md` (an `execution_history` scope note) and short-form
  `stage07/producer-affected-receipt-v1.md` (within four `observed` texts). Their canonical
  full-path forms (`../evidence/ux-remediation/stage0X/…`) are present among the 35 and exist.
- This receipt file itself: created at `docs/web-control-centre/ux-register-reconciliation-20261209.md`.

### (c) Git status attribution

`git status --porcelain` at `41a1bc8e` (initial attribution window) showed these entries:

Own lane (this slice):
- ` M docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json`
- ` M docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md`
- `?? docs/web-control-centre/ux-register-reconciliation-20261209.md` (this receipt, created by this slice)

Attributed to other in-flight lanes (NOT touched by this slice):
- ` M nexus/management/configuration.py`, ` M src/nexus/management/configuration.py` — runtime/config lane.
- ` M nexus/runtime.py`, ` M src/nexus/runtime.py` — runtime lane.
- `?? tests/test_applied_revision_boundary.py` — ND-08/L5 lane residual at that point.

Later movement: `b49e9354` committed the runtime/config lane's six files (+568/−2, including both
configuration.py mirrors, both runtime.py mirrors and `tests/test_applied_revision_boundary.py`),
so all of the above other-lane dirt was cleared before the final status read. Final
`git status --porcelain` at HEAD `f5eca930` shows exactly:

- ` M docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json` (own)
- ` M docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md` (own)
- `?? docs/web-control-centre/ux-register-reconciliation-20261209.md` (own, this receipt)
- `?? scripts/management_routing_scope.py`, `?? tests/test_management_routing_scope.py` — untracked
  files from a different in-flight lane (routing-scope work), created after `f5eca930` and after
  this slice's reads; NOT touched by this slice.

### (d) Scoped diff stat

`git diff --stat -- <register> <plan>`: 2 files changed, 34 insertions(+), 30 deletions(-).
Register: 60 changed lines (32+/28-). Plan: 4 changed lines (2+/2-, i.e. §2 line 13 and §9 line 104 only).

## 10. Boundaries respected

- `docs/web-control-centre/CURRENT-STATUS.md` NOT touched (integrator-owned single-writer).
- No `src/nexus/**`, `nexus/**`, `tests/**`, `scripts/**` edits.
- deployment-topology-preflight-v1.md, deployment-profiles-v1.md, provider-setup-state-v1.md,
  admin-password-v1.md read-only; not modified.
- No commit, no push, no browser run, no test execution, no publication readback. Publication
  readback remains pending (integrator lane).
- server.py / configuration.py hash refresh deliberately skipped (in-flight edits at directive
  time); pending-refresh note recorded in plan §2 and §2.4/§3 above. Since then `b49e9354`
  committed the configuration.py lane (both mirrors clean; HEAD blob `ee393413…`) and server.py's
  HEAD blob is unchanged (`74fef880…`); the refresh itself remains deferred per directive, and §3
  records the post-landing state without re-pinning the plan's stale baseline pins.