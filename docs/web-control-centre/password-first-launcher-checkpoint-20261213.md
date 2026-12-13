# Password-first launcher checkpoint readiness (2026-12-13)

**Role:** checkpoint-readiness coordinator over the uncommitted password-first
lane set at HEAD `a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb` on
`feature/web-control-centre-v01` (verified by `git branch --show-current`).

**Verdict: DONE — coherent checkpoint readiness. Documentation/evidence fold
only.** All 44 prospective paths are classified to known lanes with known
ownership; no unknown file blocks the checkpoint; no foreign-lane (runtime /
bootstrap / server / static) modification exists. This record confers **no
source qualification** and authorizes nothing beyond itself.

## 1. Scope and constraints honored

- Files written by this fold: the append-only `CURRENT-STATUS.md` fold
  (+47 lines; the file's pre-existing uncommitted +85 lines untouched, 0
  deletions tree-wide), this NEW record, and NEW
  `evidence/password-first-launcher-checkpoint-20261213/` (3 files).
- **No tests re-run** (67 / 485 / 27 / 37-check populations reused by
  unchanged-hash custody per the handoff directive), no staging, no commit,
  no push, no merge, no deploy, no browser, no SSH, no Docker commands of any
  kind, no network probes, no container operations.
- All prior-session records and evidence read-only; nothing rewritten. The
  two prior one-time authorizations (a97f0b5f commit; a97 capture exceptions)
  are **not** extended or re-inferred.

## 2. Git census and lane classification (44 prospective paths)

Whole-tree `git diff --stat`: **only** `docs/web-control-centre/CURRENT-STATUS.md`
(132 insertions, 0 deletions — 85 pre-existing + 47 this fold, append-only).
`git status --porcelain=v1 -uall` before this fold: 40 entries (1 modified +
39 untracked). After: 44 (adding this record + 3 evidence files). Exact
allowlist with lane tags: `evidence/password-first-launcher-checkpoint-20261213/prospective-path-allowlist.txt`.

| Lane | Paths | Ownership / status |
|---|---|---|
| A status fold | 1 (modified `CURRENT-STATUS.md`) | Prior sessions' folds preserved; this fold appended; append-only verified (0 deletions) |
| B native installed replay record | 6 | Prior session; sanitized transcription of private workspace; untouched |
| C committed-replay 485 record | 8 | Prior independent review session; untouched |
| D launcher producer record | 6 | Producer session; untouched |
| E launcher independent review | 17 | Independent validator session; untouched |
| F source additions | 2 (`scripts/Start-NexusPasswordFirstCandidate.ps1`, `tests/management_password_first_launch_offline.ps1`) | Launcher lane only; both NEW/untracked; hashes verified below |
| G this checkpoint record | 4 | Written now |

**Foreign-lane check (STOP rule):** no tracked file under `src/`, `nexus/`,
runtime bootstrap, server, or static assets is modified or added anywhere in
the census; the core launcher, compose precedent and committed offline
template are byte-identical to HEAD (empty `git diff --stat`, re-verified
this session). The STOP rule was **not** triggered; nothing foreign to
preserve was found.

**Source-path ownership (complete):** the only source paths in the working
set are the two Lane-F additions. The three legacy launch/template files are
tracked and unchanged. No other `.ps1`/`.py`/`.pyw`/source file appears in
status.

## 3. Custody verification (measurement, no re-runs)

- **Manifest 5-file hash check: 5/5 match** — recomputed this session against
  the producer's `source-hashes.txt` and the independent reviewer's
  `custody.json`:
  - `scripts/Start-NexusPasswordFirstCandidate.ps1` `a44d2ff3…73c1a`
  - `tests/management_password_first_launch_offline.ps1` `cf9fd2ba…a24b`
  - `scripts/Start-NexusManagementCandidate.ps1` `245eeaa2…5d6da` (unchanged)
  - `scripts/Start-NexusComposeCandidate.ps1` `1a2942b7…f699` (unchanged)
  - `tests/management_launch_candidate_offline.ps1` `45c731df…ef64a` (unchanged)
- **Producer record integrity since independent review: 4/4 match** —
  launcher receipt `8c705c83…b73`, `source-hashes.txt` `d23d0e60…fc`,
  `pin-provenance.json` `eb8a733d…2c`, `offline-summary.json` `b55219f4…43`
  all equal the values recorded in the independent `custody.json`.
- **Offline-only, nothing actually created (launcher lane):** the 67-case
  harness mocks Docker at the captured seam; the independent session's
  `docker-leak-check.json` recorded **0** `nexus-unit*` containers/volumes/
  networks after all runs and probes; the direct CLI smoke created nothing
  (tag → `image_not_qualified` exit 1; pin without `-ApproveCreation` →
  `CONSENT_REQUIRED` plan-only exit 2). The pre-existing audit container
  `nexus-audit-password-first-20261213` predates the increment and was
  untouched. This checkpoint fold ran no Docker commands at all.
- **Reused results by unchanged hash (not re-run):** 485 passed / 2
  pre-existing warnings / exit 0 (committed-replay record + `union-run-output.txt`,
  collect pin `485 tests collected`, guard events `[]`); 67/67 producer and
  67/67 independent harness summaries (`ALL_CASES_PASSED`, `total_cases=67`,
  per-case parity 0 mismatches); 27/27 held-out probes (21 main-block + 6
  create-rewrite, exit 0 each); 37/37 candidate structural checks and
  108/108 installed files == proof population (native replay record +
  evidence); register re-parse 34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN
  (`register-parse.txt`).

## 4. Lane record inventory (coherent, pre-existing uncommitted set)

1. `current-native-installed-replay-20261213.md` — source commit a97f0b5f
   native candidate (wheel `26261d78…e65e`, candidate `.deb` `1e81c4b6…437c`,
   proof `e19964bd…2561`, 108-entry population) and its **Docker Debian 12
   bookworm** installed replay: `PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_CURRENT_MANAGEMENT`,
   37/37 structural checks, 108/108 installed, health 200 / config 401 on
   8766, no bootstrap file, hardened isolated container; first attempt held
   (read-only rootfs TMPDIR) corrected runtime-only with `TMPDIR=/work`,
   recorded not concealed. Scope: payload install only — not systemd/H01/H02,
   not deployment.
2. `password-first-committed-replay-20261213.md` — independent read-only
   review + ONE focused replay of the committed candidate: 119-path commit ==
   allowlist; five frozen custody hashes + 5 new blobs verified by
   measurement; **485 passed / 2 warnings / exit 0 / 107.80s**; pre/post
   drift identical; `git show --check` capture exceptions documented; H12
   floor stands unfixed (both containing files absent from the commit);
   authors UNKNOWN; harness-hash truncation in sealed integration evidence
   recorded (harness file itself unchanged).
3. `password-first-launcher-receipt-20261213.md` — producer receipt for the
   additive overlay + offline harness (single pin; create-tail rewrite;
   validator parity; health-only output; 67/67; CLI smoke; G:-drive template
   deviation disclosed).
4. `password-first-launcher-independent-20261213.md` — independent validator:
   custody 5/5, provenance chain re-walked, three-way image identity, 67/67
   reproduction with per-case parity, static audit, 27/27 fresh held-out
   probes, zero daemon footprint; verdict qualified source/offline only.

## 5. Provenance-figure correction (old records preserved, not rewritten)

The producer's `pin-provenance.json` and launcher receipt §2 state: "12 raw
mismatches are pure line-ending artifacts." The independent reviewer measured
(`image-blob-comparison.txt`, receipt §3 table):

| Comparison | Raw matches | CRLF-normalized | Hard mismatches |
|---|---|---|---|
| installed ↔ proof map | 1 | 107 (→108) | 0 |
| git blob ↔ proof map | 108 | — | 0 |
| git blob ↔ installed | 1 | 107 (→108) | 0 |

No tested pair yields 12 raw mismatches, so the producer's figure is not
reproducible as stated (likely a worktree-vs-installed comparison, ≈1, or a
transcription slip). The substantive claim is independently confirmed:
**108/108 identity after legitimate CRLF normalization, 0 hard mismatches.**
The correction is recorded here and in the CURRENT-STATUS fold; the producer
records stay byte-identical (hash-verified above).

Minor non-blocking record observations (preserved, not edited): the
independent receipt §8 evidence index names `case-name-diff.txt` while the
directory holds `case-name-diff.ps1` + `probe-output-case-name-diff.txt`
(the lane README lists both correctly); the independent receipt §1 describes
the then-current `CURRENT-STATUS.md` modification as "+91 lines" — measured,
the pre-existing diff was 85 insertions within a 91-line hunk (6 context
lines).

## 6. Image pin status

`sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641`
is a **reviewed local artifact**: read-only `docker image inspect` matched Id
and RepoDigests (`nexus-audit@sha256:58c9…`, linux/amd64) and the audit
container's `.Image` equals the pin; three-way source/image identity closed
per §5. It is **not published, not attested**, and pinning it is **not a full
Docker acceptance**. The native wheel's identity rests on the producer's
self-reported artifacts (proof is self-reported custody); the independent
session verified the Docker image and source-blob chain, not the wheel.

## 7. Whitespace / hygiene census (all prospective files, not just code)

Full enumeration in `evidence/password-first-launcher-checkpoint-20261213/privacy-hygiene-exceptions.md`:

- **0 trailing-whitespace lines** in all docs, all JSON evidence, all probe/
  holdout scripts and both NEW source files.
- Trailing whitespace exists **only** in 2 verbatim capture files:
  `git-show-check-capture.txt` (21 lines — the captured `git show --check`
  output itself) and `union-run-output.txt` (5 lines — captured pytest
  output). Fidelity intentionally preserved; recorded, not cleaned.
- Line endings recorded as-is: `CURRENT-STATUS.md` mixed (3556 CRLF history +
  LF additions incl. this fold); 19 pure-CRLF PowerShell captures; 20 pure-LF
  files; the 4 NEW checkpoint files are LF, 0 trailing-ws, final newline
  present. 19 pre-existing files lack a final newline — unchanged.
- Committed a97f0b5f capture exceptions (21 `--check` flags / 4 files; 36
  whole-scan lines / 7 capture files; 3 binary-committed captures not scanned
  by `--check`) restated as context; user-authorized for that commit; this
  fold neither repeats a non-compliance claim nor re-adjudicates.
- **No whitespace-clean-everywhere claim is made.** No code warnings exist in
  any prospective file; the exceptions above are output-capture artifacts.

## 8. Blob hash map and privacy

- `evidence/password-first-launcher-checkpoint-20261213/blob-hash-map.txt`
  maps 42 of the 44 prospective files (git blob SHA-1 + bytes), generated
  programmatically; `CURRENT-STATUS.md` measured post-append
  (`d8c2301f…f6190b`, 329674 B). Excluded by construction and documented in
  the map: this record (written after the map) and the map itself; both
  hashes are recorded below and in the coordinator handoff.
- Evidence-file identities: allowlist blob
  `a878c9cd5f1f8f86010636b558073449cf85489f` (5568 B); privacy/hygiene blob
  `d27557080f82471f73df3caf73e0c8ef81f156b9` (4666 B); blob-hash-map blob
  `d0a092c4e8cd19167950f2bde49b52938ed2af3a` (6690 B). This record's own blob
  hash cannot be embedded here; it is reported in the coordinator handoff.
- Privacy: no tokens/credentials/keys in any prospective file (launcher
  strips token fields before public emission; evidence JSONs contain none);
  private workspace paths appear as references only; raw logs/inspect output
  stay private; `192.168.1.16` appears only as "unchanged, not probed";
  committer identity in records is the user's own public noreply email
  (pre-existing); exact source authors remain UNKNOWN everywhere.

## 9. Standing holds and unknowns (unchanged)

- First-password setup completion by the first running user on the audit
  container (port 18766): **UNKNOWN** — user manual activity; no claim either
  way; not performed or touched by any session in this lane set.
- Register: **34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN** (re-parsed read-only by
  the committed-replay review); H9, H12 (7 AMBIGUOUS static-asset floor —
  unfixed, both containing files absent from a97f0b5f), Q01, G17 and the
  viewer STOP remain held.
- Server **not updated**; no deployment, push, merge or live authority;
  no native-method conformance claim; no method certification.
- Last full-suite result (7 failed / 4466 passed) predates these commits;
  the 485 run is a focused union, not a full-suite claim.

## 10. Readiness and next step

The uncommitted set is coherent: 4 lanes of records + 2 NEW source files +
status fold, all hashes verified, all lanes offline-qualified within their
declared scope, no foreign changes, no unknown files. **Commit permission is
not inferred** — the prior one-time authorizations do not carry over. The
coordinator may request one fresh explicit commit permission; until then
everything stays uncommitted. No source-qualification credit derives from
this support record.

## Evidence (`evidence/password-first-launcher-checkpoint-20261213/`)

- `prospective-path-allowlist.txt` — exact 44-path allowlist with lane tags.
- `blob-hash-map.txt` — programmatic blob SHA-1 + size map for 42 files.
- `privacy-hygiene-exceptions.md` — full whitespace/line-ending census,
  sealed-capture exception restatement, privacy notes.
