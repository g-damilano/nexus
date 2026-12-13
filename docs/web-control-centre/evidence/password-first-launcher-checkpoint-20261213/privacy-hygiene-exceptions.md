# Privacy and hygiene known exceptions — password-first launcher checkpoint (2026-12-13)

Companion to `prospective-path-allowlist.txt` and `blob-hash-map.txt`.
Scope: all 44 prospective paths. Every existing file was scanned
(whole-file, raw bytes); the 4 NEW checkpoint files were authored LF-only,
zero trailing whitespace, final newline present. **No whitespace-clean-
everywhere claim is made**; the exceptions below are enumerated, not cleaned.

## 1. Trailing whitespace in the prospective set (2 files, verbatim captures)

| File | Trailing-ws lines | Nature |
|---|---|---|
| `evidence/password-first-committed-replay-20261213/git-show-check-capture.txt` | 21 | Verbatim capture of `git show --check a97f0b5f` output (48 lines: header + 21 flags + 21 content lines); the flagged whitespace lives inside quoted pytest-output lines |
| `evidence/password-first-committed-replay-20261213/union-run-output.txt` | 5 | Verbatim pytest 485-run output; trailing whitespace is in the captured tool output |

Both are output captures whose fidelity was intentionally preserved by their
producing sessions. They are records, not code. All other 38 prospective
files: **0 trailing-whitespace lines**, including both NEW source files
(`scripts/Start-NexusPasswordFirstCandidate.ps1`,
`tests/management_password_first_launch_offline.ps1`) — no code warnings.

## 2. Line endings (recorded as-is, mixed across the set)

- `docs/web-control-centre/CURRENT-STATUS.md`: mixed — 3556 CRLF lines
  (committed history) + 1149 LF lines (the recent uncommitted fold additions
  and this session's checkpoint fold). Git normalizes per repository config
  at commit time; recorded, not forced.
- 19 pure-CRLF files: PowerShell-generated captures/summaries
  (`offline-summary.json`, `harness-run1-offline-summary.json`,
  `custody*.json`, `docker-*.json`, `git-state.json`, `direct-cli-smoke.txt`,
  `source-hashes.txt`, `image-blob-comparison.txt`, the four
  `probe-output-*.txt`, `union-collect-pin.txt`, `custody-hashes-*.txt`,
  `git-show-check-capture.txt`, `union-run-output.txt`, and
  `tests/management_password_first_launch_offline.ps1`).
- 20 pure-LF files: all authored markdown records, JSON evidence, probe
  scripts, and `scripts/Start-NexusPasswordFirstCandidate.ps1`.
- 19 files lack a final newline (authored docs/JSON from prior sessions);
  recorded, not altered.

## 3. Known sealed-capture exceptions carried from commit a97f0b5f (context only)

These belong to the **committed** tree, not to this prospective set, and are
restated so the checkpoint does not obscure them:

- `git show --check a97f0b5f` flagged 21 trailing-whitespace instances across
  4 committed files — all verbatim pytest-output captures (2
  password-first-independent captures: 11 lines; 2 integration union
  captures: 10 lines). Zero flags on any source/test/script/product file.
- Independent whole-file scan of the committed evidence found 36
  trailing-whitespace lines across 7 capture files (10 in the two union
  captures + 26 in five sealed historical captures). The 15-line difference
  vs `--check` comes from 3 inventory-review captures committed as **binary**
  (`Bin 0 -> 2526/2524 bytes`), which `--check` does not scan; their blobs do
  contain the lines (verified by the committed-replay review).
- These exceptions were explicitly user-authorized for that commit. This
  record neither repeats a non-compliance claim nor re-adjudicates the
  authorization; it preserves the finding.

## 4. Privacy

- No tokens, credentials, keys or bootstrap secrets in any prospective file.
  The launcher strips `token_file`/`token_handling` before any public emission
  (recorded in the producer receipt and verified by the independent review);
  evidence JSONs contain no token fields.
- Private workspace paths (`C:\Users\giaco\AppData\Local\Temp\opencode\…`)
  appear only as location references; raw logs, raw inspect output and
  proof files stay private and are not copied into the repo.
- Port facts referenced are loopback-local (8766 replay, 18766 audit
  container, 18799 smoke). The live target `192.168.1.16` appears only as
  "unchanged and not probed" — no fresh observation.
- The committer identity in commit-metadata records is the user's own public
  noreply email, previously documented; no third-party PII is introduced.
- The exact source authors of a97f0b5f remain UNKNOWN in every record; this
  checkpoint invents no author.

## 5. No invented claims

No clean-tree, no attestation, no publication, no Docker-acceptance, no
native-method, no deployment claim is made anywhere in this fold. The
checkpoint record confers no source qualification.
