# Independent review L96 — soundness audit of lane L60's H02 upgrade/rollback receipt (2026-12-11)

Lane: L96 (VALIDATE — independent soundness review). Orchestrator is sole committer;
**this lane made no commits and no pushes**. Date: 2026-12-11 (local, +01:00). Branch
`feature/web-control-centre-v01`; review HEAD pin `f184ca28` (pinned at lane start,
matches dispatch expectation). Reviewed subject: lane L60's receipt at landing commit
`2514237e` (`docs/web-control-centre/upgrade-rollback-h02-l60-receipt-20261211.md` +
`docs/web-control-centre/evidence/upgrade-rollback-h02-l60-20261211/`, 7 evidence files;
8 files total, 457 insertions).

Write boundary (exact): this receipt +
`docs/web-control-centre/evidence/independent-review-l96-20261211/`. Nothing else was
written by this lane. No source/test/doc, register, CURRENT-STATUS or ledger edits; no
other lane's artifacts created or touched (L90's receipt read for cross-reference only);
no worktrees, no test runs, no docker build/start/stop — only read-only
`docker ps`/`inspect`/`images`/`volume ls` and TCP probes of 18772/18773, per dispatch.

## Verdict summary

| # | Review question | Verdict |
|---|---|---|
| Q1 | Step-verdict soundness (7 steps vs recorded evidence) | **SOUND** (two advisory nits, neither changes a verdict) |
| Q2 | §5 mid-flight interruption disclosure completeness/honesty | **SOUND** (one advisory: intermediate cleanup verification is prose-only) |
| Q3 | H02 linkage (no closure, no PASS_SCOPED, no native-path overstatement) | **SOUND** |
| Q4 | Isolation + cleanup claims vs current docker state | **SOUND** (all continuity claims verified true; zero l60 residue) |
| Q5 | Hygiene (credential scan) + byte-identity + boundary | **SOUND** (independent scan reproduces §8; artifacts byte-identical) |

Overall: the L60 receipt is **sound** as the H02-context foundation and as the precedent
pattern L88's N3 probe followed. It is disposition-only, honestly labels every step,
separates observed from inferred, discloses its own harness abort without implying
interruption coverage, and leaves H02 NOT_RUN with the uninstall path open. Findings
below are advisory to the orchestrator; no closure claims are made by this review.

## Q1 — Step-verdict soundness: SOUND

Full backing table in `evidence/independent-review-l96-20261211/01-step-verdict-backing.txt`.
Summary — every step verdict is backed by recorded observations in files 01–07:

| Step | Receipt verdict | Backing | Check result |
|---|---|---|---|
| 1 Precheck/pin/worktree | PASS | 01 (docker 29.10.1, empty l60 filters, ports free, preview up), 07 (worktree remove exit 0, path gone) | Backed. Nit A below. |
| 2 v2 build at pin | PASS | 02 (stages #1–#10 DONE, #11 export/name DONE, identity block; capture note discloses wrapper-line removal) | Backed; blob hashes re-hashed at pin: `bc0596c6…`/`d6abeeb35e…`/`ebf7829a…` all match. |
| 3 v1 baseline + ONE initialise | PASS | 03 (bootstrap surface, 401s, six 200 assets, exactly one initialise 200, token in-memory only, state transitions) | Backed; exactly one initialise on the final volume — no second anywhere. |
| 4 Upgrade v2 same volume | PASS | 04 (mode=password preserved, page 200, unauth 401, pre-existing session 200 **before** the phase's login, re-init 409, instance-id `4dbb4fa8…` identical to file 03, admin-auth hash changed) | Backed; session-continuity ordering genuinely supports "session from v1 phase still valid". |
| 5 Rollback v1 same volume | PASS | 05 (same checks inverted; container id `2ae7dd8fbc3f` ↔ name `nexus-l60-v1b` corroborated by file 06; instance-id identical again) | Backed. |
| 6 Uninstall residual | PASS (observation) | 06 (zero containers after removal, volume contents recorded names/modes only, both images retained) | Backed; label honest — no uninstaller command run, supported-uninstall question left open (receipt line 76). |
| 7 Cleanup verification | PASS | 07 (volume removed, empty filters, no port listeners, images retained, preview up, worktree gone) | Backed; see Q4 for the live cross-check. |

No verdict silently assumes an outcome: receipt §4 (lines 50–64) explicitly quarantines
the four inferences (admin-auth hash attribution, 14-byte page cause, `remember_days`
semantics, 409 body semantics) as inferred-not-verified. Line 48 ("No step failed;
nothing was skipped") is consistent with all seven files.

- **Nit A (advisory):** step 1's worktree *creation* at the pin is receipt §1 line 14
  "lane record", not a numbered evidence file (file 01 contains no worktree-creation
  capture despite the filename). Indirectly corroborated: file 02's capture note binds
  the build context to the scratch worktree at the pin, and the l60-v2 image CreatedAt
  `04:29:58+0100` (docker images) falls inside the 04:24:47 → 04:55:32 window. Verdict
  unaffected.
- **Nit B (advisory, already fold-only corrected by the orchestrator):** receipt line 16
  attributes `838163b8` to "concurrent lane L48"; CURRENT-STATUS line 2006 records the
  **L57** landing at `838163b8` and line 2046 records the correction ("sealed receipt
  not edited… substance unaffected"). Verified independently: `838163b8`'s own evidence
  files are `*-l57*`; fold `55a84c24` says "fold L58 4ff95bae + L57 838163b8 landings";
  the commit subject's "(L48 check-9)" explains the misattribution. Substance re-verified:
  `838163b8` (05:10:55+01:00) postdates the pin `e17721d8` (03:40:52+01:00), so v2
  cannot contain the index.html change — the receipt's substantive consequence holds.
  (Minor reference quirk in the status fold: it says "receipt §16" while the attribution
  sits in receipt §1 at line 16.)

## Q2 — §5 / mid-flight interruption disclosure: SOUND

Full audit in `02-h02-and-disclosure-audit.txt`. The disclosure (receipt lines 66–68)
is complete and honest:

- Cause correctly attributed: "aborted by a harness defect, not by the product"
  (PowerShell 5.1 quoting + `ErrorActionPreference='Stop'`).
- Extent disclosed: the aborted attempt reached initialise **on the first volume**,
  halted at the state-hash step **before any image swap**; its initialise was destroyed
  with its volume; the final volume carries exactly one initialise (file 03 line 39).
- Recovery disclosed: resources removed and verified gone before the final run; hash
  helper switched; full re-run from a fresh volume.
- No implication of interruption coverage anywhere: the word "interrupt" appears
  nowhere in the receipt; line 48 scopes the abort to "produced no initialise on the
  final volume and left no resources behind"; §6 line 75 defines upgrade/rollback as
  stop-on-A/start-on-B with the same volume and explicitly leaves
  launcher/systemd/service-manager paths untouched; no rollback-under-interruption claim
  exists. The register H02 "interrupted upgrade/rollback/uninstall" scenario element is
  not claimed as exercised — consistent with L90 Q3's independent finding (lines
  109–113) and with L88 subsequently covering a real mid-initialise SIGKILL while
  H02 stayed NOT_RUN.
- **Advisory:** §5's intermediate cleanup verification ("removed and verified gone
  BEFORE the final run") is prose-only — no numbered evidence file captures the docker
  state between file 01 (04:24:47, pre-attempt, empty filters) and file 03 (04:55:32,
  fresh volume). The aborted attempt's own observations are likewise lane-record
  narrative. Indirect consistency holds (file 01 empty → file 03 fresh single-init →
  file 07 zero residue), and the receipt does not claim file-level capture for §5, so
  honesty is unaffected; recorded as an evidence gap.

## Q3 — H02 linkage: SOUND

Register row verified at HEAD (`UX-ACCEPTANCE-REGISTER-v1.json` lines 941–954): id line
942; scenario line 951 "Empty volume, denied permission, occupied port, existing state,
**interrupted upgrade/rollback/uninstall**."; oracle line 952; **status line 953
"NOT_RUN"**. Register diff `2514237e..HEAD` empty and working tree clean — untouched.

The receipt's relevant lines (quoted):

- Line 3: "**Status: disposition only. This lane does NOT close H02.** No
  acceptance-register file was edited; H02 stays as-is."
- Line 76: "No product uninstaller command was run; whether a supported uninstall path
  exists is out of this lane's scope and remains open for H02 disposition."
- Line 80: "**No H02 closure.** This receipt is disposition input only; the acceptance
  register was not edited and H02's status is unchanged."
- Line 72: "**No live server deployment, no systemd, no real host installation** was
  performed or implied."
- Line 82: "No claim about live-server, systemd, or multi-host upgrade paths (§6)."

No PASS_SCOPED claim for H02 exists anywhere in the receipt (grep: zero matches); no
acceptance by inference; no overstatement of what the local-Docker journey proves about
the native/systemd path — §6 (lines 70–76) and §7 (lines 78–85) confine every claim to
the stand-in, and line 16/81 additionally disclaim current-HEAD source coverage. This
matches the orchestrator's recorded disposition (CURRENT-STATUS line 2461: "H02 stays
NOT_RUN… disposition INPUT only… 'supported uninstall path' question is explicitly
RETAINED OPEN… PASS_SCOPED at `e17721d8` would overstate a local-Docker stand-in for
the native/launcher journey (H3)"). The dispatch's H02-row wording (NOT_RUN, uninstall
open, Docker stand-in does not close the native journey) is fully consistent with the
receipt.

## Q4 — Isolation + cleanup claims: SOUND

The receipt records its own isolation (line 8: `nexus-l60-` prefix, ports 18772/18773,
volume `nexus-l60-vol`, preview `nexus-preview`/`nexus-state`/host 8765 never touched;
line 73: loopback-only publishes + hardened flags) and its cleanup (line 46, file 07).
Live read-only cross-check (this lane, ~13:0x +01:00; details in
`03-docker-continuity.txt`):

- **Zero l60 residue:** `docker ps -a --filter name=nexus-l60` empty; `docker volume ls`
  (filtered and full) shows no `nexus-l60*` — only historical volumes of other lanes. ✓
- **Protected images present:** `nexus-management:development c5796335857b` created
  2026-12-10 11:15:43 +0100 (matches receipt §2 and file 01); `nexus-management:l60-v2
  19d54e1969b1` created 2026-12-11 04:29:58 +0100 (matches files 02/06/07; the
  deliberately-retained image). ✓
- **Preview untouched:** `4e3fe5827e9c`, running, **RestartCount=0**, StartedAt
  `2026-12-11T01:22:48Z` (= 02:22:48+01:00, before the lane's 04:24:47 precheck and
  unchanged since; matches the L45c-authorized restart recorded by L90 Q1); image
  `nexus-management:development`, mount `nexus-state → /var/lib/nexus`, port
  `127.0.0.1:8765->8766`. ✓
- **Ports:** TCP probes 18772/18773 → no listener. ✓
- **"Up Nh" arithmetic resolved:** file 01 "Up 2 hours" (elapsed 2h01m59s), file 07
  "Up 3 hours" (elapsed 2h33m34s), this lane's check "Up 11 hours" (elapsed 10h43m08s)
  are all consistent under nearest-hour rounding — docker 29.10.1 displays it that way;
  file 07 is an accurate capture, not an anomaly. Continuity is independently proven by
  RestartCount=0 + pre-lane StartedAt regardless of display rule.

No residue claim verified false. The one claim **not verifiable from the record** is
§5's intermediate cleanup verification (prose-only — advisory under Q2 above).

## Q5 — Hygiene + byte-identity + boundary: SOUND

Full detail in `04-hygiene-and-boundary.txt`.

- **Credential scan (independent reproduction):** own pattern set (≥40-char
  urlsafe/base64 runs, `eyJ…` JWT shapes, credential-assignment patterns) over the
  receipt + all 7 evidence files. All hits classified as digests/hashes (git commit and
  repo blob hashes, image/manifest/config/attestation/wheel/instance-id/admin-auth
  sha256), public base-image identifiers (GPG_KEY fingerprint, PYTHON_SHA256, base-image
  digest), a public pip cache path fragment, or filename/prose runs. Zero JWT-shaped
  strings, zero credential assignments, zero fixture canaries in these files. This
  independently reproduces receipt §8's claim; nothing required redaction; no value
  resembling a credential was echoed by this review.
- **Byte-identity landing ↔ HEAD:** `git log -- <receipt path>` → single landing
  commit `2514237e`; `git diff --stat 2514237e HEAD --` over receipt + evidence dir →
  empty; `git status --porcelain` over the same paths → empty; receipt working-tree blob
  `0c092d86…` equals the landing blob `0c092d86…`. All 8 artifacts byte-identical.
- **Landing commit file set** (8 files = receipt + 7 evidence, 457 insertions) matches
  the receipt's §9 boundary statement.
- **This lane's writes are exactly the two boundary paths** (receipt + this evidence
  dir, files 00–04); `git status` after writing shows only these new untracked paths —
  nothing else created, modified, or committed.

## Boundary confirmation and non-claims

- This lane wrote exactly two artifacts: this receipt and
  `docs/web-control-centre/evidence/independent-review-l96-20261211/` (five evidence
  files: `00-method-and-pins.txt`, `01-step-verdict-backing.txt`,
  `02-h02-and-disclosure-audit.txt`, `03-docker-continuity.txt`,
  `04-hygiene-and-boundary.txt`). No register/CURRENT-STATUS/ledger/source/test edits;
  no other lane's artifacts touched; no commits or pushes (orchestrator is sole
  committer); no credential literals written.
- **Single-reviewer audit.** No independent-agent review claimed or performed.
- **No docker mutation, no test runs, no app/browser execution** — read-only
  docker state checks and git/file audit only.
- **No register change** (verified untouched landing↔HEAD), **no closure claims** for
  H02 or any gate/case/register entry; the H02 row stays NOT_RUN with the uninstall path
  open, exactly as the receipt and the orchestrator's disposition record it.
- Findings are **advisory to the orchestrator**: Nit A (step-1 worktree-creation capture
  gap), Nit B (L48→L57 attribution, already fold-only corrected — no action needed beyond
  awareness), and the §5 prose-only intermediate-verification gap. None overturns a
  step verdict, the disclosure, or the H02 framing.
