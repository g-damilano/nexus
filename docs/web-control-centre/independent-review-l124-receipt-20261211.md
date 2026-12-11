# Independent review receipt — L124 (VALIDATE) — 2026-12-11

Subject: `docs/web-control-centre/deployment-bootstrap-native-receipt-20261210.md`
(lane L39, slice R4 — deployment-bootstrap **native** producer seam) and its
evidence directory `docs/web-control-centre/evidence/deployment-bootstrap-native-20261210/`
(8 files enumerated below). Deployment-family record; contrasts with the legacy
counterpart `docs/web-control-centre/deployment-bootstrap-legacy-path-separation-receipt-20261210.md`
(lane L40/S4). Feeds the deployment picture of the pending blocker-report reframe
(H4/H6 PENDING AUTHORIZATION; ND-03/L112 and ND-04/L118 previously reviewed SOUND).

Reviewer: lane L124, single-agent read-only audit. HEAD pinned at dispatch:
`25a6a15822b2b5b9075089ec4dd0c4ac88a37ae3`; HEAD moved during review (orchestrator
parallel commits) to `36b4a339b1c2fa3c02ec440cf11e38550187f8a2` at audit close —
reviewed artifacts byte-identical at both pins. Landing commit under review:
`31c81aed9c50d1e9d3c5420bfc6dd9a61a510636` (sole commit touching all four reviewed
paths; 11 files, 1261 insertions, 0 deletions → all deliverables NEW as claimed).

Evidence of this audit: `docs/web-control-centre/evidence/independent-review-l124-20261211/custody-audit.txt`.

## Per-question verdicts

| # | Question | Verdict |
|---|---|---|
| 1 | Claim backing | **SOUND** (2 advisory notes, U-1/U-2 below) |
| 2 | Source verification at HEAD | **SOUND** (no drift; post-landing changes are other-slice evolution) |
| 3 | No-closure framing | **SOUND** (explicit non-closure throughout) |
| 4 | Hygiene + custody | **SOUND** (all 10 manifest hashes match; manifest intentionally not self-hashed, disclosed) |

## Q1 — Claim-backing table

| Claim (receipt §) | Cited evidence / source | Verdict |
|---|---|---|
| Producer module + frozen oracle + evidence dir + receipt all NEW, write boundary respected (Scope) | Landing commit stat: 11 files, all insertions, none outside declared boundary | Supported |
| L33 IN FLIGHT assets untouched (Boundary) | `git show --stat 31c81aed`: none of the L33 paths in the commit; files exist in repo, unmodified by this lane | Supported |
| No src/nexus or nexus/ edits; mirror obligation not triggered (Boundary) | Landing commit touches neither tree; producer imports only `re` | Supported |
| ND-06 seam referenced by vocabulary only, not re-implemented (Boundary) | `scripts/management_deployment_native_transaction.py` exists (landed `7219c404`); producer does not import it | Supported |
| Oracle frozen exports: 9 constants + 5 functions (Oracle decisions) | Oracle file lines 14–18 import exactly that list | Supported |
| STATE_MANIFEST = three 0700 paths; unit modes 0644; PROBE_ENABLED=False (Oracle) | Producer lines 50–58, 55 (`UNIT_FILE_MODE = 0o644`), 58 | Supported |
| Release-token pattern `rYYYYMMDD-NN`, fail-closed `invalid_release_token` (Oracle) | Producer line 39 regex `^r[0-9]{8}-[0-9]{2}$`, line 235 block | Supported |
| Uninstall/rollback/block semantics incl. `data_removal_unauthorized`, `rollback_observation_incomplete`, ordered rollback steps (Oracle) | Producer lines 260–324; ROLLBACK_STEPS order at 300–301 matches receipt verbatim | Supported |
| Container/unconfirmed-target blocks; `gap_closure_unauthorized`; gap (c) OPEN `closed: False` (Oracle) | Producer lines 223/225/366–367/179 | Supported |
| LOCAL-DOCKER × ssh → BLOCKED; only DIRECT-SERVER × direct/ssh CONTRACT_ONLY (Oracle) | Producer lines 199–204 | Supported |
| Module hygiene: no subprocess/socket/urllib/os/shutil; no forbidden source strings (Oracle) | Only import is `re`; "socket" occurrences are unit-template strings; oracle asserts "credential" absent from serialized output (line 376) | Supported |
| Genuine RED before implementation, manual run exit 1; driver RED exit 2 — both recorded as actuals (Method) | `oracle-red-before-implementation.txt` (exit 1, harness-reported); `oracle-red.txt` (EXIT_CODE=2); receipt discloses the divergence explicitly | Supported |
| 49 passed GREEN, exit 0; 49 nodeids (Results) | `oracle-green.txt`, `oracle-nodeids.txt` (49 `::` lines) | Supported |
| Siblings 49/46/50/19/41 all exit 0 (= 205; matches commit message) | `sibling-replay.txt` all sections EXIT_CODE=0 | Supported |
| Guard lines present in every pytest transcript (Results) | Verified in green/red/nodeids/sibling files; `environment.txt` is not a pytest run and carries no guard lines — receipt's claim is scoped to test transcripts, consistent | Supported |
| Environment python 3.12.10 / pytest 9.2.0 (Results) | `environment.txt` | Supported |
| Hold-file rename RED capture with finally-restore (Method item 4) | `replay_driver.py` lines 68–75 (abort if hold exists; rename; finally restore) | Supported |
| Sealed artifacts not edited in place; manifest records SHA-256 of all deliverables+evidence (Results) | All 10 hashed entries recomputed at HEAD: exact match (see evidence file) | Supported |
| Non-claims: host_qualification PENDING_AUTHORIZATION, no gap-(c) closure, consumer HOLD, single-agent review (Claims/non-claims) | Receipt text; `HOST_QUALIFICATION = "PENDING_AUTHORIZATION"` in producer line 31; every result carries the field | Supported |
| Ledger §3/§5 slice R4 scope citation | Ledger L140 (§3 R4 heading), L186 (§5 item 3) | Supported |

Unsupported claims: **none found.** Advisory notes (do not downgrade the verdict):

- **U-1 (advisory):** "oracle authored and frozen before any producer code existed" and the
  single post-RED cleanup edit (`assert ... or True` removal) are **not git-verifiable** —
  oracle and module landed in one commit. Backing is the preserved manual RED transcript
  plus the receipt's own disclosure. Ordering claims of this shape are inherently
  transcript-backed; accepted as disclosed, flagged for future lanes that could stage
  oracle-only commits.
- **U-2 (advisory):** test outcomes are transcript-based; this audit ran no tests (boundary).
  Internal consistency verified (nodes==passes; sibling sum==commit-message count), but
  replay fidelity rests on the transcripts themselves.

## Q2 — Source verification at HEAD

- `scripts/management_bootstrap_native_producer.py` and
  `tests/test_deployment_bootstrap_native_producer.py` exist at HEAD exactly as landed
  (byte-identical; `git diff 31c81aed..HEAD` empty for both, re-verified at final HEAD).
- All constants, block codes, function signatures and the hygiene assertion described by
  the receipt are present as stated (line-level citations in evidence file).
- 135 commits landed between `31c81aed` and the audit-close HEAD; four touch
  `src/nexus` / `scripts/server-install-v1` (ND-08 status seam, two UI fixes, R1
  provider-settings). None touch any reviewed path. Classified: **post-landing evolution
  of other slices — not drift, not contradiction.** The receipt makes no claim about
  current wiring of those trees; its read-only `src/nexus/management/service_assets/`
  inspection claim remains consistent (directory exists; producer embeds templates and
  never reads the asset tree at runtime — confirmed by its sole `re` import).
- No source fixes made (boundary); nothing required.

## Q3 — No-closure framing

SOUND. The receipt claims producer-seam completion only. It explicitly keeps:
consumer HOLD, `host_qualification: PENDING_AUTHORIZATION`, map §2 gap (c) OPEN with
`closed: False`, deployment/live and native-method holds untouched, and states
"single-agent (this lane). No independent-agent review is claimed." No register edit,
no gate closure (H4/H6/ND gates untouched), no acceptance by inference anywhere in the
receipt or its evidence. The "Next step" section correctly routes commit/readback/index
to the orchestrator.

## Q4 — Hygiene + custody

- Credential scan of the receipt and all 8 evidence files: **zero substantive hits.**
  Only prose mentions of "credential(s)" in boundary/disclosure sentences and one
  disclosed historical flag-key substring issue. SHA-256 hex strings classified as the
  known false-positive class (hash custody material) — not echoed as credential hits.
- Custody: all 10 manifest-hashed files match their recorded SHA-256 at HEAD, exactly.
  `hash-manifest.txt` is intentionally not self-hashed (disclosed in the manifest); its
  current SHA-256 is recorded in the audit evidence file for custody.
- Byte-identity landing→HEAD confirmed for all four paths at two HEAD pins.

## Boundary confirmation

Writes by this audit — exactly two paths, nothing else:

1. `docs/web-control-centre/independent-review-l124-receipt-20261211.md` (this file)
2. `docs/web-control-centre/evidence/independent-review-l124-20261211/custody-audit.txt`

No source/test/doc edits; no CURRENT-STATUS/ledger/register edits; L120/L121/L122/L123
artifacts observed pre-existing and untouched; no worktrees; no test runs; no docker
(nexus-preview container on 8765 not contacted); no network; no commits/pushes.
Pre-existing working-tree items belonging to the orchestrator/other lanes (modified
`CURRENT-STATUS.md`, L120/L122/L123 evidence dirs, L120 receipt) were left exactly as found.

## Non-claims

Single-reviewer audit (L124). No register change. No closure claims of any kind — this
review does not close, advance or reframe H4/H6/ND gates. Findings are advisory to the
orchestrator only. Remaining unknowns U-1/U-2 above are recorded, not resolved.