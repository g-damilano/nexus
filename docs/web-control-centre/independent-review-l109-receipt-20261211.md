# Independent Review L109 — L52c H01 Native-Journey Receipt (2026-12-11)

Lane: **L109 (VALIDATE)** — independent soundness review of `native-journey-h01-l52c-receipt-20261211.md` and its evidence dir. Read-only audit: no commits, no pushes, no register/status/ledger edits, no test runs, no docker, no source/test changes. Orchestrator remains sole committer. Findings are **advisory** to the orchestrator.

Review pins:

- HEAD at review start: **`2e250b62e86a15e952eac356805d512652447b78`** (recorded verbatim in the evidence log, line 12).
- HEAD at review completion: **`c5b6511897f69e46198364ab68121a93951e6377`** — HEAD advanced during the review by parallel docs-only landings (L107 `97baf0b7`, L110 `c5b65118`); neither touched the L52c paths. The byte-identity check below was re-run against this final HEAD: still empty diff.

## Per-question verdicts

| # | Question | Verdict |
|---|----------|---------|
| 1 | Claim backing | **SOUND** (2 advisories: F-1 unbacked static-asset byte sizes; F-2 non-re-verifiable wall-clock/teardown observations) |
| 2 | H01 state coherence | **SOUND** (1 advisory: CURRENT-STATUS fold phrase "journey observed PASS at HTTP level" is a compression, fold-level only) |
| 3 | No-closure framing | **SOUND** |
| 4 | Hygiene + custody | **SOUND** |

## 1. Claim-backing table (substantive claims → verification)

| Receipt claim | Cited evidence | L109 verification | Result |
|---|---|---|---|
| §1 HEAD pins `f5ddc4f7…` (lane start), `4fdb39ef…` (mid-lane); zero commits by lane | git history | Both resolve; both are ancestors of landing `6a298389`; landing commit contains only docs paths (no src/tests/register) | **BACKED** (wall-clock HEAD not retroactively re-verifiable → F-2) |
| §2 cancelled L52 left exactly 8 evidence files (task text said 9); 4 launch logs 0 B; no receipt written | l52-20261210 dir; CURRENT-STATUS line 1793 | 8 files on disk confirmed; 4 zero-byte logs confirmed; dispatch text indeed says "9"; no L52 receipt file exists | **BACKED** (honest discrepancy recording) |
| §2 cancelled run: health 200 `{"management":"available"}`; root 200 CL 29962 + full headers; Server `Python/3.12 aiohttp/3.14.5`; state issued (token 44 B, auth 114 B, key 45 B, instance 37 B) | cancelled dir files | get-health-response.txt, get-root-headers.txt (CL 29962, CSP complete), state-dir-listing.txt (44/114/45/37/49) all match | **BACKED** |
| §2a invocation, import-path qualification, loopback-only bind | source | `bootstrap.py:315` binds `127.0.0.1` unless `lan_address`; no LAN flags passed; PYTHONPATH/`-B` claims are process-level, internally consistent with stdout banner | **BACKED** (bind claim source-verified) |
| §3 step 1 launch: banner + token guidance, stderr 0 B, exit 1 from teardown kill | launch-stdout/stderr, teardown.txt | stdout verbatim match; stderr 0 B on disk; teardown records exit 1 expected | **BACKED** |
| §3 step 3 token issuance: sizes 44/113/45/37 B, admin-auth absent, verifier hash present (value not recorded), expires_at 2026-12-11T01:31:51Z ≈ 900 s | token-issuance.txt | All values match; expiry arithmetic exact: 1796952711 − 1796947200 (= 2026-12-11T00:00Z) = 5511.44 s → 01:31:51Z; implied launch ≈ 01:16:51Z inside claimed window | **BACKED** |
| §3 step 4 health: 200, CL 27, JSON, no-store, security headers | health-response.txt | Verbatim match; CL 27 = len(`{"management": "available"}`) ✓ | **BACKED** |
| §3 step 5 root: 200, CL 29962, headers | root-headers.txt | Verbatim match; identical CL to cancelled lane ✓ | **BACKED** |
| §3 step 6 protected first access: 6× GET → 401 "Local login required."; login no-Origin → 403; same-origin → 401 invalid-token; cross-origin → 403; 2 attempts, threshold 5, no lockout | protected-probes.txt, protected-probe-bodies.txt | All 9 probe lines match; bodies verbatim; threshold 5 source-corroborated (`server.py:441/453` `login_failures >= 5`; "Local login required." at `server.py:302`) | **BACKED** |
| §3 step 7 first-run markup + `/api/auth` bootstrap mode | root-body.html, auth-mode-response.txt | All 5 markers present (`Sign in to Nexus` L27, `login-guidance` L29, `login-form` L30, `initialise-confirm`/`confirm-password` L32); auth response verbatim | **BACKED for markup/auth** |
| §3 step 7 static assets "served (147729/2399/7731 B, all 200)" | **none cited** | No evidence file records any asset response; git blobs (LF) 144907/2364/7656 unchanged at every nearby pin; working tree (CRLF, clean) 147476/2399/7731 — CSS figures match working tree, **app.js 147729 matches no plausible tree state (+253 B)** | **UNSUPPORTED sub-claim** → F-1 (advisory; journey HTML/auth claims unaffected) |
| §3 steps 8–15 NOT_RUN (login, admin-init, installer, Linux, Docker, milestone, lifecycle, live) | — (absence claims) | Consistent with all evidence: no successful-login artifact, no admin state, no installer/container activity anywhere in the 10 files | **COHERENT** |
| §4 capture note: root-body.html 29996 B on disk vs CL 29962; re-encoding artifact also in cancelled copy | file sizes; both HTML copies | 29996 confirmed on disk; `â`/multibyte artifacts present in both copies (cancelled lines 29/96/113/139/149) | **BACKED** |
| §5 Windows-approximation caveat | — | Present, explicit, matches register A06 rationale and deployment-spec route qualification | **BACKED** |
| §6 logger NEXUS_LOG_DIR redirect; no src/ residue; root logs at baseline sizes | logger.py; filesystem | `logger.py:40` matches quoted code verbatim; `src/*.log` absent; root logs 0 / 9475515 / 29521957 + two 2025 rotated logs — exact match | **BACKED** |
| §7 teardown: port free, temp dirs gone, preview untouched, l51r untouched, uptime observation, M index.html attributed to L54 | teardown.txt | All recorded in teardown.txt; L54 attribution plausible (3922ed75 landed the skip-link fix touching index.html, after the lane window) | **BACKED as recorded** (live observations not retroactively re-verifiable → F-2) |
| §7 credential-boundary claim (token values never read/recorded) | token-issuance.txt; scan | Evidence records only names/sizes/expiry; scan found zero credential material | **BACKED** |

**Unsupported-claim flags:** exactly one — F-1 (static-asset byte sizes in step 7). No other substantive claim lacks backing.

## 2. H01 state coherence — SOUND

- Register (`design-system/UX-ACCEPTANCE-REGISTER-v1.json`, read-only): H01 entry — stage 08, scenario "Actual supported clean-host install, protected access, expired/reused/foreign token and reissue/restart", `"status": "NOT_RUN"`, no execution_record; disposition map `"H01": {"disposition": "not_run", "audit": "A06; narrower management/IO scopes do not qualify ordinary installation"}`.
- The receipt nowhere implies the register case was run or qualified: steps 8–15 are NOT_RUN; §5 states the run "qualifies nothing on the Linux native or Docker routes"; the final line is "H01 closure: not claimed. Any kind of closure claim: not made." A source-tree Windows run with PYTHONPATH pinning is precisely the "narrower management/IO scope" that A06 excludes from qualifying ordinary installation. **No tension with NOT_RUN.**
- CURRENT-STATUS.md: the L52c dispatch (lines 1792–1795) and landing fold (lines 1849–1866) match the receipt item-for-item, including the honest NOT_RUN list, the no-closure statement, and the teardown attribution. The "19 committed files" arithmetic checks out (1 receipt + 10 L52c evidence + 8 cancelled-lane evidence = 19; `git show --stat 6a298389` confirms exactly 19 files). H01 remains inside the NOT_RUN set everywhere CURRENT-STATUS records the register tally (lines 1811, 2981, 3064). **Consistent.**
- Advisory N-1: the fold phrase "journey observed PASS at HTTP level" (line 1854) compresses per-step OBSERVED results into a PASS-sounding phrase. The receipt itself never claims overall PASS. Fold-level wording only; no register impact; orchestrator may note it when the blocker-report reframe cites H01 records.

## 3. No-closure framing — SOUND

No register change claimed, no gate closure claimed, no acceptance-by-inference anywhere in the receipt; the browser-rendering NOT_RUN and the eight further NOT_RUN steps are explicit; §5 routes the disposition explicitly to "the orchestrator/register". The receipt's framing is fully compatible with the pending blocker-report reframe's §2.5 HOLD rows for H01.

## 4. Hygiene + custody — SOUND

- **Credential scan** (receipt + all 10 L52c evidence files + all 8 cancelled-lane evidence files): regex for 40+ char alphanumeric runs and credential assignments. Hits: receipt only — 2 commit SHAs (40-hex) and 4 long file paths, all classified false-positive; zero credential assignments anywhere. The probe literal `invalid-probe-not-a-real-token` (28 chars) is the deliberate placeholder the receipt itself discloses. No token/verifier/key values recorded in any file. **Clean.**
- **Custody**: landing commit `6a2983891f52947b2e0e964e704babe80fe1f965` (2026-12-11 03:00:19 +0100) is an ancestor of HEAD; `git diff --stat 6a298389 HEAD` over the receipt + both evidence dirs is **empty** — byte-identical from landing to HEAD (re-confirmed at review-completion HEAD `c5b65118…` after parallel docs-only landings). Both receipt-pinned HEADs (`f5ddc4f7…`, `4fdb39ef…`) resolve and are ancestors of the landing commit.
- **Boundary**: L109 wrote exactly two paths — this receipt and `docs/web-control-centre/evidence/independent-review-l109-20261211/l109-verification-log.txt`. Zero modifications elsewhere (pre-existing untracked L102/L104/L105 artifacts untouched; no tracked file changed; no register/status/ledger edits; no worktrees; no commits/pushes).

## Findings (advisory, none overturn the verdicts)

- **F-1 (advisory):** Receipt §3 step 7's static-asset byte sizes are unbacked by any cited evidence file, and `/app.js 147729 B` matches no plausible tree state (LF blob 144907 at every pin from `d7825bd4` through HEAD; CRLF working tree 147476, clean status). The two CSS figures match the working tree exactly, suggesting working-tree measurement; the app.js figure is unexplained (+253 B). Recommend the orchestrator annotate or strike the specific app.js byte count when folding; the load-bearing claims (root markup markers, `/api/auth` mode) are independently backed.
- **F-2 (advisory):** Wall-clock/process observations (HEAD at lane start/teardown, nexus-preview uptime, working-tree M state at teardown, "src logs deleted before this lane") are not retroactively re-verifiable; all are internally consistent, plausibly attributed (L54 landing at 03:01 +0100 follows the ~02:13–02:37 +0100 lane window), and honestly labeled. Recorded per the L106 A-4 precedent.
- **N-1 (advisory):** CURRENT-STATUS fold phrase "journey observed PASS at HTTP level" is a compression of per-step OBSERVED results; fold-level wording only.

## Non-claims

Single-reviewer audit (not independent-agent multi-review); no register change; no closure claims of any kind; no source/test/doc edits outside the two boundary paths; findings are advisory to the orchestrator. H01 remains NOT_RUN.