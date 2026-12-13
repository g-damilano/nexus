# Password-first launcher committed-custody carry-forward (2026-12-13)

**Role:** read-only independent commit-qualification carry-forward over the
committed checkpoint `b2f44a8e429a8150e77c98595c518e7e0ba65aeb` (parent
`a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb`, linkage verified). **No tests
re-run** — prior offline evidence is carried forward by unchanged source/test/
environment/oracle hashes. No staging, commit, push, network, container, SSH,
browser, or deploy actions. No code, source, test, or old-record edits.

**Verdict: DONE — commit binding qualified, offline-only scope.** The 44-path
commit matches the sealed checkpoint allowlist exactly; all five source hashes
match the values verified in my independent review; the one record/map
discrepancy is a single-character transcription slip in the checkpoint record
(measured below), not drift in any committed content.

## 1. What this record is and is not

- It **is**: measurement-based confirmation that the committed pathset, source
  hashes, and custody chain equal what the independent review qualified, so
  the review's scoped offline evidence carries forward to this commit.
- It is **not**: a live first-launch qualification, a first-password
  completion claim, an H01/H9/H12 acceptance, a native-method or deployment
  claim, or any source authorship attribution. The exact source authors of
  the launcher lane remain UNKNOWN in every record; nothing here invents them.

## 2. Measured results (all from `commit-qualification-measurements.txt`)

| Check | Measured | Result |
|---|---|---|
| Commit pathset vs sealed allowlist | 44 diff paths vs 44 allowlist paths; 0 missing, 0 extra; status types all match (1 M + 43 A) | **exact** |
| Launcher SHA-256 (worktree @ b2f44a8e) | `a44d2ff3d0075ca9e073ecef28b2edf611848ee57fdc0b2c7446a36795e73c1a` | matches independent review |
| Harness SHA-256 (worktree @ b2f44a8e) | `cf9fd2bac8026849b06689efcc811eb66fa49ef15f05af612dc53aed6a27a24b` | matches independent review |
| Core `Start-NexusManagementCandidate.ps1` | `245eeaa2…5d6da`, absent from commit diff | unchanged |
| Compose `Start-NexusComposeCandidate.ps1` | `1a2942b7…f699`, absent from commit diff | unchanged |
| Template `management_launch_candidate_offline.ps1` | `45c731df…ef64a`, absent from commit diff | unchanged |
| Runtime / mirrors / docker paths in commit | 0 paths under `src/`, `nexus/`, `docker/`, packaging | unchanged |
| Blob-hash-map (42 entries) vs committed blobs (`git ls-tree b2f44a8e`) | 0 hash mismatches, 0 size discrepancies | **all 42 exact** |
| Record §8 privacy-hygiene blob transcription | `d2755708…56b9` (4666 B) = committed = map | match |
| Record §8 blob-hash-map blob transcription | `d0a092c4…3a` (6690 B) = committed = map | match |
| Record §8 allowlist blob transcription | record `a878c9cd5f1f…489f` vs measured/committed/map `a878c9cd3f1f…489f` | **one-char slip, see §3** |
| Trailing-whitespace census | `git-show-check-capture.txt` 21/21; `union-run-output.txt` 5/5; all other 42 prospective files 0 | claims exact |
| Working tree before this record | `git status --porcelain` empty (clean) | recorded |
| Parent linkage | `b2f44a8e^` = `a97f0b5f…` | verified |

## 3. The allowlist-digest transcription discrepancy (clarified, not rewritten)

The checkpoint record (`password-first-launcher-checkpoint-20261213.md` §8)
transcribes the allowlist evidence blob as `a878c9cd5f1f8f86010636b558073449cf85489f`.
Measured against the committed tree (`git ls-tree b2f44a8e`) and against the
sealed `blob-hash-map.txt` entry, the actual value is
`a878c9cd3f1f8f86010636b558073449cf85489f` (5568 bytes, size agrees).

- The difference is a single character at position 9 (`5` recorded vs `3`
  measured). Everything else in the 40-hex string is identical.
- The **map and the committed blob agree with each other**; only the record's
  prose transcription carries the slip. No committed content drifted, and the
  allowlist file itself is intact (hash-verified in §2).
- The sealed record is preserved byte-for-byte; this record supplies the
  measured value as the authoritative transcription. This is an evidence-
  wording inaccuracy in one prose line, **not** a product or process defect;
  it does not weaken the pathset, custody, or carry-forward conclusions.

## 4. Carry-forward scope (why no re-runs were needed)

The commit changes no source file that the offline evidence exercised, no
test, no environment surface, and no oracle:

- The two launcher-lane files are byte-identical to the versions my independent
  review hashed and tested (SHA-256 above).
- The core launcher, compose precedent, and committed offline template are
  absent from the commit diff and hash-identical to the reviewed values.
- Runtime, mirrors, and docker content are untouched (0 paths in the commit).

Therefore the following scoped results carry forward unchanged to this commit:

- **67/67** offline harness cases, exit 0, producer and independent runs with
  per-case parity (0 mismatches), fresh-root reproduction;
- **27/27** held-out probes (21 main-block clobber-path + 6 create-rewrite),
  exit 0 each;
- Validator parity proof, token-field stripping, zero real-Docker footprint
  (`nexus-unit*` containers/volumes/networks = 0), provenance chain and
  three-way image identity (image pin `sha256:58c9d72d…641`, Id/RepoDigests
  match, 108/108 installed-file identity after legitimate CRLF normalization).

All of the above are **offline-scope only**: mocked Docker, no container
start, no browser, no first-password flow. The pre-existing audit container
and its port-18766 first-setup state remain UNKNOWN and untouched.

## 5. Whitespace and hygiene state (recorded, not cleaned)

- Working tree was clean before this record; after it, `git status --porcelain`
  shows exactly the two new paths of this record (see evidence JSON) and
  nothing else.
- Trailing whitespace exists only in the 2 known verbatim capture files
  (21 + 5 lines, measured exactly as the sealed record states); these were
  user-authorized exceptions for the committed captures. **No whitespace-
  clean-everywhere claim is made or implied**; all other 42 prospective files
  measure 0 trailing-whitespace lines, including both launcher-lane source
  files.
- Line endings and missing-final-newline states remain as recorded by the
  sealed privacy/hygiene record; nothing was normalized by this session.

## 6. Limitations (explicit)

1. This record confers **commit binding only** for the 44-path checkpoint —
   pathset equality, hash equality, custody continuity. It is not a release,
   deployment, or live-operation authorization.
2. No live first launch, first-password completion, browser flow, or
   first-run wizard exercise was performed or observed here.
3. No H01/H9/H12 acceptance; the H12 static-asset floor remains unfixed as
   recorded; no native-method certification; no G-gate closure by inference.
4. The native wheel identity remains producer-self-reported; the Docker image
   identity was verified read-only in the prior review and is unchanged here
   (no Docker commands were run in this session at all).
5. Source authors of the launcher lane remain unknown; no attribution is made.
6. The §3 transcription slip is preserved as-found in the sealed record; only
   this record states the measured correction.

## Evidence

`docs/web-control-centre/evidence/password-first-launcher-committed-custody-20261213/`
- `commit-qualification-measurements.txt` — full measured output (pathset,
  hashes, map comparison, transcriptions, whitespace census, tree state).
- `pre-post-tree-state.json` — `git status --porcelain` before and after this
  record's writes.