# L85 — Independent soundness review of the L45c full installed-app browser replay receipt (2026-12-11)

Lane: L85 (VALIDATE). Reviewer: single-agent independent review. **No register change, no closure
claims, no browser re-execution.** Findings are advisory to the orchestrator (inputs: register L03/H17
dispositions, blocker-report reframe). Orchestrator is sole committer; this lane made no git commits
or pushes.

Reviewed artifact: `docs/web-control-centre/installed-browser-replay-full-l45c-receipt-20261211.md`
and `docs/web-control-centre/evidence/installed-browser-replay-full-l45c-20261211/` at commit
`fd7838eb`. Evidence dir: `docs/web-control-centre/evidence/independent-review-l85-20261211/`
(`audit-log-l85.txt`).

## 0. Pin identity (verified first)

HEAD has moved past `fd7838eb` through concurrent lanes' commits (L73, L80, L81, L82, L83, L84
receipts/status folds, plus one test commit `c81249e9` touching
`tests/test_management_topology_preflight.py`). `git diff --stat fd7838eb HEAD` restricted to the L45c
receipt + evidence dir is **empty**, and a blob-by-blob re-check at audit time (HEAD `bc1d5c9a`) shows
**0 differing** of the 14 artifacts (hashes listed in `audit-log-l85.txt` §A). All findings below apply
equally to the landed artifact.

## 1. Q1 — Receipt↔evidence consistency: **SOUND** (one evidence-chain gap, one cosmetic typo)

Per-case disposition support, checked claim-by-claim against the result files:

| Case | Receipt §4 disposition | Backed by result file? | Notes |
|---|---|---|---|
| U01 | Partial; NOT_RUN error variant; port-readback gap; no screenshot | YES | `u01-results.json` records NOT_RUN + both capture-gap deviations verbatim; `u01-empty-inventory.json` carries the 0-profile summary line. Receipt's "Partial" is honest, not overclaiming. |
| U02 | Executed; 9 probes; ordered mixed batch; 0600/0700 readback | YES | 9 probes A–I recorded with statuses 400/415/413/200 matching expectations; container readback recorded; mtimes 04:56:56Z confirmed against live container. |
| U03 | Executed; accepted/duplicate/unsupported; u03c never published; no-overwrite | YES | Live container confirms synthetic-c contains ONLY u03a.ovpn; duplicate sha-unchanged claim internally consistent (both sides carry the same string — see §5 finding F-2). |
| U04 | Executed — controlled simulation, not real wire loss; V1 real write 05:44:39Z; V2/V3 zero wire | YES (with gap F-1) | Live container confirms synthetic-d/e exist (79 B, 0600, 05:44:39Z) and synthetic-f/h/i absent. **Gap:** receipt's U04 "sha readback `9b9ff09c…1d92`" is not recorded anywhere in `u04-results.json` (which records only size/mode/existence for d/e); the value is plausible (79 B ⇒ the known digest, independently confirmed in §5) but the evidence file does not carry it. |
| U05 | Executed; refresh notice verbatim; 11 rows / 5 attempts; Attempt 6 synthetic-g 06:14:53Z | YES | Row arithmetic checks: 3 accepted + 1 duplicate + 1 not_attempted + 5 unconfirmed + 1 unsupported = 11 ✓. Container confirms synthetic-g/u04d.ovpn 79 B 0600 @ 06:14:53Z. |
| U06 | Executed; ONE POST 201; sha match; contextual return; secret-sink | YES | Container confirms synthetic-j/u06a.ovpn 79 B 0600 @ 06:49:15Z. Secret-sink detail also carried in `u07-results.json` §secret_sink_qualification. |
| U07 | Executed (named lifecycle subset); 3 fence tests; history NOT exercised | YES | Fence verbatim recorded; NOT_RUN history export/repair/archives disclosed in file and in §6 item 12. |
| U08 | Executed (named focus/keyboard/AX subset, both widths); container readbacks 79 B, 0600/0700, mtimes 08:31:32Z / 08:38:13Z | YES | Container confirms synthetic-k/u08a.ovpn and synthetic-l/u08b.ovpn at exactly those mtimes. PNG byte sizes in the receipt/file (23499 / 50295 / 50280) match the actual files exactly. |

Final-state paragraph (§4 last paragraph) vs read-only container listing:

- **9 published profiles** synthetic-a/-b/-c/-d/-e/-g/-j/-k/-l: **EXACT MATCH** (12 dirs total = 9 + 3 probe dirs).
- **3 probe dirs** probe-exact1, probe-exact2-0, probe-exact2-1, empty, 0700, left in place: **EXACT MATCH**.
- **8 attempts, last "Attempt 8"**: browser-side in-memory claim — not container-verifiable and not
  re-executable here; internally consistent (8 batch attempts + U06 single import = 9 published
  files; u05 refresh arithmetic closes at 5 attempts; Attempt 6/7/8 sequence coherent). No contradiction found.
- **Summary line verbatim** ("9 existing profiles inspected · 0 blocked or missing · 1 account setup
  required · all connectivity unverified"): matches u08-results.json:91; the progression 0→2→3→5→6→7→8→9
  across files is coherent. "1 account setup required" is consistent with synthetic-b's managed bare
  `auth-user-pass` (u02-results.json:29,37).
- synthetic-f/h/i absent ⇒ U04 V2/V3 zero-wire claim holds at container level ✓.

**Drift vs inconsistency:** the live container state (checked 2026-12-11 ~10:13Z) is identical to the
receipt's ~08:45Z description in every particular — **no drift**. Everything below is internal to the
artifact set, not drift.

Minor timing note (not a disposition defect): §8 says the final-state check was "at ~08:45Z" and quotes
`docker ps` "Up 8 hours"; with startedAt 01:22:48Z, "Up 8 hours" requires a check after ~09:22Z. The
quoted output is consistent with a check later than the stated ~08:45Z (the lane's correction work ran
~08:45Z and the session expired ~09:30Z). Immaterial to any disposition.

## 2. Q2 — Timestamp correction (§5): **SOUND**

- All nine corrected anchors were re-verified against live container mtimes (`ls --time-style=full-iso`):
  probe dirs 04:31:08Z ✓; synthetic-a/b 04:56:56Z ✓; synthetic-c 05:12:45Z ✓; synthetic-d/e 05:44:39Z ✓;
  synthetic-g 06:14:53Z ✓; synthetic-j 06:49:15Z ✓; synthetic-k 08:31:32Z ✓; synthetic-l 08:38:13Z ✓.
  Every anchor matches to the second; u08's recorded readback mtimes match exactly.
- Non-write windows are marked approximate with bounding anchors: U01 "02:26Z..04:31Z (approximate; no
  file writes)" bounded below by baseline `written_utc` (explicitly flagged host-clock/unverified) and
  above by the probe-dir mtime; U07 "06:50Z..07:30Z (approximate; no file writes)" bounded below by
  U06's final write 06:49:15Z and above by U08's first write 08:31:32Z, with "exact U07/U08 boundary not
  recoverable" disclosed. Write-windows (U02–U06, U08) are each anchored to a real mtime. Consistent.
- `baseline.json` `written_utc` 02:26:12Z left as-is and flagged unverified in §5 ✓ — the flag is
  present in both the receipt and the U01 window text.
- The original failure mode described in §5 (U07 recorded before U02's writes) is fixed: corrected U07
  window (06:50–07:30Z) postdates U02 writes (04:56:56Z) ✓.
- Window-overlap observation (advisory, not a defect): U01's window ends at 04:31Z (bounded by U02's
  first write) while U02's window starts at 04:25Z — a ~6-minute overlap between two sequential cases.
  Both windows are explicitly approximate and U02's 04:25Z start is unanchored (the first container
  anchor in U02 is 04:31:08Z). This is estimate slack, not an internal contradiction; worth knowing
  because the U01 upper bound is derived from a U02-side write.
- Plausibility against the observed container clock: `docker exec date -u` returned
  2026-12-11T10:13:52Z, consistent with the host clock; the corrected values sit entirely within the
  container's lifetime (01:22:48Z → now) and in monotonic case order. No anchor postdates the lane's
  ~09:30Z session expiry. Plausible and verified where verifiable.
- In-place correction disclosure: §5 states the correction was applied by this lane ~08:45Z and that
  estimates were corrected against the container's authoritative clock. The receipt does not reproduce
  the pre-correction values, so the correction is disclosed as a correction (what changed and why) but
  not as a before/after diff — acceptable; the anchors are all independently re-verifiable (as done here).

## 3. Q3 — Deviation-list completeness (§6, claimed complete): **PARTIAL** — 4 omissions found

The 15 §6 items are accurate as far as they go (each was cross-checked against the result files), but
the "complete" claim does not hold. Anomalies/gaps recorded in the result files but absent from §6:

1. **U02 resource-timing limitation** (u02-results.json:23): "resource-timing probe could NOT confirm
   wire-level absence (isolated-world fetches not recorded in document performance timeline — recorded
   as tooling limitation, not evidence of sending)." This is a capture gap in the same class as §6
   items 2 and 5; not listed.
2. **U08 first-pass name-audit artifact** (u08-results.json:16): the first accessible-name audit
   (without `label[for]` resolution) falsely flagged four controls; a corrected audit returned 0. The
   receipt's §4 U08 line reports only the corrected result ("0 unnamed interactive elements
   (label-aware audit)"). Same class as §6 item 10 (a tooling artifact that required re-work); not listed.
3. **U05 stale-text polling early break** (u05-results.json:40): "Final submit polling loop broke early
   on stale 'retained' text (tooling artifact, not app behavior); Attempt-6 accepted state confirmed on a
   subsequent read." Not listed. (Contrast: §6 item 8 lists the four *click* non-firings, not this
   *polling* artifact.)
4. **U07 history-open focus observation** (u07-results.json:54): opening the history details did not move
   focus into the panel (focus stayed on summary); recorded as observation, no assertion. Borderline —
   it is an observation rather than a deviation/gap — but it is exactly the kind of item §6 item 14
   admits for U08's BODY-focus ("recorded as-is"), so its absence is asymmetric.

Assessment: none of the four undermines a disposition (all are tooling-side or explicitly
non-asserted), but the §6 header claim "complete" should be read as "complete for deviations affecting
recorded dispositions." Advisories F-3/F-4 below.

Also noted (wording, not an omission): §4 U04 says "container `ls`: synthetic-f/g/h/i NOT created" in
the present tense, while synthetic-g was later created by U05's Attempt 6 (06:14:53Z) — which the same
receipt lists among the 9 final published profiles. The claim is true for the V2/V3 window; a
window-scoped phrasing ("at V2/V3 time") would remove the surface tension. Advisory F-5.

## 4. Q4 — Non-claims (§9) honored: **SOUND**

- **Register closure:** §4 opens "No register closure is claimed; L03/H17 stand as the register says";
  §9 bullet 1 repeats it. No receipt statement implies L03/H17 or any register-item movement. u07's
  secret-sink verdict is explicitly "retained as carried, not newly closed." ✓
- **Skip-link verification:** §2 known-delta paragraph, §6 item 9, §9 bullet 2, and
  u08-results.json:6/99 all consistently state the served index.html lacks the `3922ed75` tabindex fix
  and no skip-link focus claim is made. baseline.json provenance block carries the matching blob
  mismatch (served `3d53a3a0…` == dispatch pin ≠ lane HEAD `45dbe511…`). ✓
- **Real wire loss:** U04 disposition is labeled "controlled simulation, not real wire loss" in §4,
  §6 item 6, §9 bullet 3, and u04-results.json's `honesty_note` ("These are controlled
  application-delivery simulations, NOT real wire loss"). The V1/V2/V3 distinction is carried
  consistently: V1 = real fetch (realResponseStatus 200, server write confirmed by container) +
  client-side AbortError; V2/V3 = fabricated envelopes, zero wire exchanges (network capture 0 +
  container absence of synthetic-f/h/i, both confirmed live here). ✓
- **Full accessibility qualification:** §4 U08 says "named focus/keyboard/AX subset"; §9 bullet 4 limits
  to "geometry, hit targets, names, focus chains, live-service attributes"; u08-results.json:96-101
  lists four NOT-exercised categories (full AX tree, reduced-motion/forced-colors/zoom-200%, skip-link,
  screen-reader announcement). ✓
- **Boundary-17 full coverage:** §6 item 13 and §9 bullet 5 both limit to the named subset
  (400/413/415, body/bytes, 32/33-file, exact 1 MiB/2 MiB); u02-results.json:51 carries the same
  NOT_RUN-remainder note. ✓
- **U01 partiality:** receipt says Partial with NOT_RUN error variant and two capture gaps; the result
  file matches exactly (NOT_RUN recorded "honestly; not claimed"; port-readback gap; no screenshot).
  No implicit full-U01 claim anywhere. ✓
- **U08 BODY-focus:** §4 "focus falls to BODY after failure … observed at both widths, recorded as-is";
  §6 item 14 "observed behavior, not qualified as pass or defect"; u08-results.json:44 honest_note
  identical in substance. Observation-only, never upgraded to pass/defect. ✓
- **Inference labeling:** u08-results.json:102-104 separates observations from three labeled inferences
  (Attempt 7 numbering, server-side origin of the validation message, stale-read root cause); §6 items
  10/15 correspond. The §7 login-budget "0 burned" claim carries its own caveat (counter not directly
  observable, same inference class as L45 §5) in both receipt and baseline.json. ✓
- One nuance: §4 U06 says "sessionStorage holds only the session key" — backed by
  u07-results.json:48 ("only 'nexus.management.session'"). Consistent. ✓

## 5. Credential hygiene: **SOUND — receipt's clean-scan claim independently confirmed**

Scan of all 14 artifacts (11 text: receipt + 10 JSON; 3 PNGs binary) with bearer/basic/JWT/password-key-value/
cookie/PRIVATE-KEY/hex≥32/base64-run≥40 patterns (details in `audit-log-l85.txt` §E):

- **Text hits:** exclusively git blob IDs (40-hex) of public static assets, sha256 digests of the
  synthetic profiles and working-tree bytes, and baseline.json provenance hashes. **Zero credential
  literals.** Token/password references are descriptive only ("43 chars + newline = 44 B", "18-char
  password", `<REDACTED>` in receipt §1). No session, CSRF, token, password or cookie value appears
  anywhere — matching §8's claim.
- **PNGs:** no keyword hits, no printable runs ≥40 chars; byte sizes match the receipt/file records
  exactly (23499 / 50295 / 50280). Nothing credential-shaped embedded.
- **F-2 (cosmetic, advisory):** u02-results.json:41 and u03-results.json:18 record the 79-byte profile
  digest as a **62-char** string `9b9ff09cf6105c7b…` — not a valid SHA-256 length. Independent local
  reconstruction of the 79-byte synthetic content (same shape as tests/test_managed_service_control.py:55)
  hashes to the **64-char** `9b9ff09cf0f6105c7b…1d92`, which equals the values in u05/u06/u08; the 94-byte
  u02b reconstruction equals u02's recorded u02b digest exactly. So u05/u06/u08 carry the true digest and
  u02/u03 carry a transcription error (2 chars dropped). The digest is of a public synthetic profile — no
  hygiene impact. Each file's `match: true` is self-consistent (both sides carry the same string), so no
  disposition is falsified; the receipt's truncated form `9b9ff09c…1d92` is consistent with the true value.
  Classification: cosmetic evidence typo, advisory.

## 6. Findings summary (advisory; none falsifies a disposition)

| ID | Severity | Finding |
|---|---|---|
| F-1 | Minor (evidence chain) | Receipt §4 U04 claims a sha readback for synthetic-d/e that `u04-results.json` does not record (file records existence/size/mode only). Value independently plausible (79 B ⇒ confirmed digest), but the claim outruns its named evidence file. |
| F-2 | Cosmetic (transcription) | u02/u03 record a 62-char (invalid-length) digest for the 79-B profile; true digest is the 64-char value in u05/u06/u08, independently reconstructed and confirmed. |
| F-3 | Minor (completeness) | §6 "complete" list omits 4 file-recorded items: U02 resource-timing limitation; U08 first-pass name-audit artifact; U05 stale-text polling early break; U07 history-open focus observation (borderline). |
| F-4 | Advisory (asymmetry) | U07's recorded-but-non-asserted focus observation is treated more strictly than U08's BODY-focus item; consider listing it for symmetry. |
| F-5 | Advisory (wording) | §4 U04 "synthetic-f/g/h/i NOT created" is window-true but present-tense; synthetic-g was later created by U05 Attempt 6 (listed in the same receipt's final state). Window-scope the phrasing. |
| F-6 | Advisory (timing note) | §8 "checked ~08:45Z" vs quoted "Up 8 hours" implies the docker read happened after ~09:22Z. Immaterial; state the actual check time if quoted output is retained. |
| F-7 | Advisory (estimate slack) | U01's window (ends 04:31Z, bounded by U02's first write) overlaps U02's window (starts 04:25Z, unanchored). Both are marked approximate; no contradiction, but the unanchored U02 start is the only window bound without a container anchor. |

## 7. Container cross-check summary (read-only, ~10:07–10:14Z)

- Container `4e3fe5827e9c` running; image, user, readonly-rootfs, ports, volume mount, and
  startedAt (ns-precision) all match receipt §1 / baseline.json exactly. Left untouched; still running.
- Profile state: 9 published profiles + 3 empty probe dirs; all dirs 0700, all files 0600, owner nexus;
  synthetic-c contains only u03a.ovpn; synthetic-f/h/i absent. **Exact match to §4's final-state
  paragraph — no drift since 08:45Z.**
- All nine §5 timestamp anchors confirmed to the second; u08 readback mtimes exact.
- State-dir files (admin-auth.json 351 B, admin-password-required 12 B, configuration.json/credential.key/
  instance-id untouched Dec 10 10:29, bootstrap-token/bootstrap-auth.json absent) match
  baseline.json §state_dir_after_initialise exactly.
- No app HTTP calls, no auth-requiring requests, no login/token/initialise attempts, no writes, no
  restart/recreate — container untouched as required.

## 8. Per-question verdicts

1. **Receipt↔evidence consistency: SOUND** — every §4 disposition is backed by its result file except
   U04's sha readback (F-1, minor); final-state claims match the live container exactly (no drift).
2. **Timestamp correction: SOUND** — all anchors verified against the live container clock; approximate
   marking and host-clock flag are consistent; corrected values plausible and in case order.
3. **Deviation-list completeness: PARTIAL** — 15 items accurate but the list is not complete (F-3/F-4);
   the "complete" claim should be scoped or the four items added.
4. **Non-claims honored: SOUND** — no implicit closure, skip-link, wire-loss, accessibility-completeness,
   or Boundary-17-completeness claim anywhere; U04 simulation labeling, U01 partiality, and U08
   BODY-focus observation-only treatment are all carried consistently.
5. **Credential hygiene: SOUND** — scan clean across all 14 artifacts; §8 claim confirmed; only
   cosmetic digest-transcription issue (F-2), no credential content involved.

**Overall:** the L45c receipt is sound as evidence for its stated (scoped, non-closing) dispositions.
The findings above are advisory corrections/completions for the orchestrator; none changes a disposition
or supports any register movement. L03/H17 and the blocker-reframe inputs may rely on this audit's
verdicts as stated, with F-1…F-7 noted.

## 9. Non-claims of this review

Single-reviewer audit (no independent-agent review performed here); no register/ledger/CURRENT-STATUS
change; no test-suite re-execution (documentation/evidence audit only); no browser re-execution, no app
HTTP calls, no login/token/initialise attempts; container checked strictly read-only and left running;
no git commits or pushes by this lane; findings advisory only — all dispositions and register states
remain the orchestrator's to decide.