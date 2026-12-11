# L45c — Full installed-app browser replay U01–U08: receipt (2026-12-11)

Lane: L45c (VALIDATE). Orchestrator is sole committer; **this lane made no git commits or pushes**. All artifacts below are untracked working-tree files for the orchestrator to land.

Evidence directory: `docs/web-control-centre/evidence/installed-browser-replay-full-l45c-20261211/`

| File | Content |
|---|---|
| `baseline.json` | Pins, served-vs-repo provenance, container facts, authorization/bootstrap record, session transfer, boundary |
| `u01-results.json`, `u01-empty-inventory.json` | Inventory display + empty-inventory artifact |
| `u02-results.json` | Boundary probes, client limits, ordered mixed batch |
| `u03-results.json` | Partial batch dispositions, no-overwrite |
| `u04-results.json` | Lost-delivery simulation V1 + fabricated V2/V3 |
| `u05-results.json` | Refresh recovery + definite-nonwrite confirmed delivery (Attempt 6) |
| `u06-results.json` | Fresh single-file import contract + secret-sink check |
| `u07-results.json` | Lifecycle/File-clearing/fences/history subset |
| `u08-results.json` | Focus/keyboard/AX subset at 320px and 1440px |
| `u08-320.png`, `u08-1440.png`, `u08-1440-results.png` | Frame-inspection screenshots (320px results state; 1440px pre/post-Attempt-8) |

## 1. Scope and authorization basis

- Target: running `nexus-preview` container (id `4e3fe5827e9c`, image `nexus-management:development`, cmd `--container-gateway`, `127.0.0.1:8765->8766/tcp`, started 2026-12-11T01:22:48Z) at `http://127.0.0.1:8765/`.
- Authorization: orchestrator directive for L45c, recorded in `baseline.json` §authorization_and_bootstrap. Restart basis: L45 blocker (a) — expired bootstrap token; authorized restart + one fresh-token read + exactly ONE `/api/admin/initialise`.
- Bootstrap: fresh 15-min token read once, used once, never persisted; login 200 at 01:30:37Z; initialise with an in-memory 18-char password (`<REDACTED>`, unrecoverable by design) at ~01:30:38Z. The bootstrap token was deleted by initialise, so admin password sign-in is impossible in this lane; the injected session is the only access (SESSION_SECONDS = 8 h, issued ~01:30Z, expires ~09:30Z; no recovery path authorized).
- Boundary honored: no `src/`, `nexus/`, `tests/`, register, ledger or CURRENT-STATUS edits; no VPN runtime action (every import response carried `runtime_applied=false`); other lanes' untracked evidence untouched; container kept running throughout.

## 2. Pins and provenance

- Dispatch pin `f5ddc4f784544bcc1c8a5b7d12d97abb83ac98b2`; lane HEAD at first observation (02:02Z) `3922ed754993b39695fe896718d60801af8dd759`; dispatch pin is an ancestor. Intervening commits `f5ddc4f7..e17721d8` were docs-only except `3922ed75` (index.html `tabindex=-1` on `#main`, +14 B). app.js unchanged across all intervening commits.
- Served `app.js` blob `18d99398…` matches dispatch pin and lane HEAD; served css/mark/icons byte-match repo (hashes in `baseline.json`).
- **Known delta:** served `index.html` (blob `3d53a3a0…`) matches the dispatch pin but NOT lane HEAD — it lacks the `3922ed75` tabindex change. The skip-link focus target is therefore **outside the running preview and is not claimed verified** anywhere in this receipt.

## 3. Method and tooling notes

- Session injection: in-page eval from the same-origin 403 page → `GET /api/session` → `sessionStorage` → in-page `location.assign('/')`. Session/CSRF values never reproduced in any artifact.
- File staging: DataTransfer + `change` events instead of the OS picker (REVIEW.md line 18 caveat applies to all import cases).
- U04 simulation used `world: "main"` eval to patch `window.fetch` (CSP `script-src 'self'` blocks DOM-injected scripts); each patch one-shot, native fetch verified restored (`[native code]`) after firing.
- Click strategy deviations recorded per case (§6, item 8).
- Timestamps: see §5 — original estimates were corrected against the container's authoritative clock.

## 4. Per-case dispositions

All dispositions describe **observed outcomes only**. No register closure is claimed; L03/H17 stand as the register says.

| Case | Disposition | Key observations (full detail in result file) |
|---|---|---|
| U01 | **Partial** | Inventory summary verbatim ("7 existing profiles inspected · 0 blocked or missing · 1 account setup required · all connectivity unverified" at that time); empty-inventory artifact captured. Error-inventory variant **NOT_RUN** — no safe in-scope way to induce `inventory.unavailable`. Port-readback capture gap. No screenshot artifact (capture gap). |
| U02 | **Executed** | 9 server boundary probes matched expectations; client-limit UI checks; ordered mixed batch u02a/u02b accepted (mtimes 04:56:56Z); 0600 file / 0700 dir readback. |
| U03 | **Executed** | Partial batch → accepted / duplicate_existing / unsupported dispositions; u03c never published; no-overwrite sha unchanged on synthetic-c. |
| U04 | **Executed — controlled simulation, not real wire loss** | V1 lost-delivery: real fetch executed (server really wrote synthetic-d/e at 05:44:39Z, `realResponseStatus: 200`) then AbortError thrown client-side; sha readback `9b9ff09c…1d92`. V2 (trusted-suffix) and V3 (malformed): fabricated envelopes with **zero wire exchanges** (network capture: 0; container `ls`: synthetic-f/g/h/i NOT created). Each fetch patch restored to native. |
| U05 | **Executed** | Refresh notice verbatim: "Evidence refreshed. Results retained; no file reimported or selected. Identity alone cannot reconcile unconfirmed writes."; 11 rows retained, all 5 unconfirmed still fenced; definite-nonwrite chain (retry checkbox → `batch-remaining` → managed submit) → **Attempt 6** accepted synthetic-g/u04d at 06:14:53Z, sha readback match. |
| U06 | **Executed** | Single import u06a.ovpn → synthetic-j: exactly ONE `POST /api/profiles`, HTTP 201, sha `9b9ff09c…1d92` match, 0600/0700; contextual return (task stays open → "Back to library overview" → focus `library-task-title`); secret-sink check: password inputs empty, localStorage empty, sessionStorage holds only the session key. |
| U07 | **Executed (named lifecycle subset)** | 3 fence tests (accepted synthetic-a/u02a, case-alias SYNTHETIC-A, unconfirmed synthetic-d/u04a) all → verbatim fence blocker "Previously accepted or unconfirmed targets are fenced. Do not resend." with 0 wire exchanges; lifecycle clear on view switch (injected u07a.ovpn → status view: file input and account fields cleared, 12 result rows retained); history light-touch (details open, verbatim summary "History and incident coverage: not collected…", close → focus `status-title`). History export/repair/archives **NOT exercised**. |
| U08 | **Executed (named focus/keyboard/AX subset at both widths)** | 320px and 1440px: no horizontal overflow, min control height 44px (0 under), 0 out-of-bounds, 0 unnamed interactive elements (label-aware audit). Focus chains pass: open→`library-task-title`, import→`import-region`, back→`library-task-title`, close (keyboard and pointer)→`library-open`; Enter activation verified. Validation: invalid region → verbatim server region-label rule message with `nx-note-error`, `role=status`, `aria-live=polite`, file retained; **focus falls to BODY** after failure (busy disables submit) — observed at both widths, recorded as-is. Results focus: Attempt 7 synthetic-k/u08a.ovpn (320px) and Attempt 8 synthetic-l/u08b.ovpn (1440px) both accepted, focus lands on `batch-results-title`, strict containment pass, paint-aware occlusion pass (`elementFromPoint` hits the title itself), screenshots as frame inspection. Container readbacks exact (79 B, 0600/0700, sha `9b9ff09c…1d92`, mtimes 08:31:32Z / 08:38:13Z). |

Final container profile state: 9 published profiles (synthetic-a, -b, -c, -d, -e, -g, -j, -k, -l), 3 empty probe dirs (probe-exact1, probe-exact2-0, probe-exact2-1, 0700, left in place), 8 batch attempts (last confirmed "Attempt 8" by section title). Summary line at lane end: "9 existing profiles inspected · 0 blocked or missing · 1 account setup required · all connectivity unverified".

## 5. Timestamp correction (this lane, applied 2026-12-11 ~08:45Z)

The `executed_utc` values originally written into u01–u07 result files were estimates that did not match the container clock and were mutually inconsistent (e.g., U07 recorded before U02's writes despite depending on later state). They have been **corrected in place** to windows anchored on the container's authoritative mtimes (`ls --time-style=full-iso`, captured after all writes): probe dirs 04:31:08Z; synthetic-a/b 04:56:56Z; synthetic-c 05:12:45Z; synthetic-d/e 05:44:39Z; synthetic-g 06:14:53Z; synthetic-j 06:49:15Z; synthetic-k 08:31:32Z; synthetic-l 08:38:13Z. Non-write windows (U01, U07) are marked approximate with their bounding anchors. `baseline.json`'s `written_utc` (02:26:12Z) is host-clock derived and has no container-side anchor — left as-is and flagged here as unverified.

## 6. Deviations and capture gaps (complete list)

1. U01 error-inventory variant NOT_RUN — no safe in-scope way to induce `inventory.unavailable`.
2. U01 port-readback capture gap; no U01 screenshot artifact exists.
3. Native confirm dialogs: in-page `window.confirm` override does not suppress them; the browse `dialog` tool (accept/dismiss) was used instead.
4. **U08 dialog incident:** `press` with a selector clicks the element first; a Tab-on-`#control-tab` press clicked control-tab, dropping focus to `#revoke-sessions`, and a subsequent Enter opened "Sign out all other devices?". Dismissed **before** any request — handler `app.js:2534` returns before the API call on confirm=false. No revoke request sent, no state change. Tooling-interaction deviation only.
5. DataTransfer injection used instead of the OS file picker (REVIEW.md line 18 caveat) for all staging.
6. U04 variants labeled "controlled simulation — not real wire loss"; V2/V3 had zero wire send (proven by network capture + container `ls`).
7. Empty probe dirs left in place (0700) rather than deleted.
8. Flaky click non-firings — 4 instances: U05 refresh, U06 mode switch, U08 `#import-batch-mode`, U08 `#batch-submit` at 1440px. Fallback: in-page `.click()` dispatch (handler confirmed to run).
9. Served `index.html` lacks `3922ed75` tabindex fix — skip-link focus NOT verified (known delta, §2).
10. U08 `#library-open` stale-read anomaly: first state read after the click sequence contradicted `openLibrary`; re-running the exact sequence with per-step reads showed correct behavior (title "VPN library tasks", tasks open, focus `library-task-title`). Diagnosed as a tooling observation-timing artifact, not an app defect; recorded honestly.
11. One non-deterministic empty-focus read on library re-open (focus-settling race when the previously focused button is hidden by the same state change); not reproducible on subsequent reads.
12. U07 history export/repair/archives NOT exercised (light-touch subset only).
13. Boundary-17 population not fully enumerable; the named subset (400/413/415, body/bytes, 32/33-file, exact 1 MiB/2 MiB) was executed; the remainder is honest NOT_RUN.
14. U08 validation-failure focus falls to BODY at both widths — observed behavior, not qualified as pass or defect.
15. U08 validation error's server-side origin is an inference (message text matches the server rule; no U08 network capture) — labeled as inference in `u08-results.json`.

## 7. Login-failure budget accounting

**0 burned.** Basis: the single token-bearing login used the fresh valid token and succeeded (observed LOGIN-OK); `server.py:432` zeroes `login_failures` on success (source reading); no 401/429 observed anywhere in this lane; the earlier PowerShell script error aborted before any HTTP request was sent. Caveat (same inference class as L45 §5): the counter is not directly observable via any endpoint.

## 8. Container final state (checked ~08:45Z)

- `GET http://127.0.0.1:8765/` → **200**; `GET /health` → **200** `{"management": "available"}`.
- `docker ps`: `4e3fe5827e9c nexus-management:development Up 8 hours 127.0.0.1:8765->8766/tcp`. **Container left running** as required.
- Credential scan of all evidence artifacts (JSON text + PNG binary): clean — no session, CSRF, token, password or cookie literals; all matches are descriptive "none recorded" statements.

## 9. Non-claims

- No closure of any register item; L03/H17 and all UX acceptance register entries stand exactly as the register says.
- No claim that the skip-link focus target works in the preview (served bytes predate `3922ed75`).
- No claim about real wire loss (U04 was controlled simulation), about real VPN connectivity, or about live runtime behavior.
- No claim of full accessibility qualification (subset only: geometry, hit targets, names, focus chains, live-region attributes).
- No claim of complete Boundary-17 population coverage (named subset only).
- No method certification or human acceptance by inference; single-agent observations only — no independent-agent review was performed in this lane.
