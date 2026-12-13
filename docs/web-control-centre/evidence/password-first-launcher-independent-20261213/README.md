# Evidence — password-first launcher independent validation (2026-12-13)

Companion to `docs/web-control-centre/password-first-launcher-independent-20261213.md`.
All artifacts produced by an independent offline session at HEAD
`a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb`. Docker use was read-only
(`docker image inspect`, `docker inspect --format`, `docker ps/volume/network ls`,
and a prior-session `docker cp` of the image's installed package tree).
No container starts, no browser, no credentials, no commits.

## Files

| File | What it proves |
|---|---|
| `custody.json` | Independently computed SHA-256 of launcher, harness, core, compose precedent, committed offline template, producer receipt/evidence, independent harness summary, and `proof.json`; cross-check of the five producer source hashes (5/5 match) |
| `docker-inspect.json` | Read-only `docker image inspect` of pin `sha256:58c9d72d…641`: Id and RepoDigests match, linux/amd64; pre-existing audit container `nexus-audit-password-first-20261213` `.Image` equals the pin |
| `image-blob-comparison.txt` | Three-way comparison: image-installed files vs 108-entry proof map (1 raw + 107 CRLF-normalized, 0 hard); git blobs `a97f0b5f:src/nexus` vs proof map (108/108 raw, blobs are LF); blob vs installed (1 raw + 107 normalized, 0 diffs). CRLF normalization is legitimate: image carries CRLF, repo blobs/proof are LF |
| `harness-run1-offline-summary.json` | Independent harness run at fresh root `pwf-independent-harness-run1`: `total_cases=67`, `status=ALL_CASES_PASSED` (console emitted `offline_cases_passed: 67`, harness exit 0) |
| `case-name-diff.ps1` / `probe-output-case-name-diff.txt` | Per-case parity of the independent run vs producer's `offline-summary.json`: 67/67 names, identical order, 0 per-case field mismatches (outcome/code/counters); mock-internal effect counters only |
| `main-block-clobber-holdout.ps1` / `probe-output-main-block-clobber-holdout.txt` | 21 held-out probes closing the gap the 67-case harness leaves (it dot-sources the adapter and calls the function directly, never exercising the overlay main block): the param clobber is real (A1), all 10 `Requested*` captures survive it (A2–A10), pin literal (A11), and main-block end-to-end outcomes B1–B8 (consent exit 2 with requested plan and no token fields; port/target/legacy-pin/tag/instance/preflight-conflict/empty-image rejections) all pass with zero Docker reach |
| `create-rewrite-holdout.ps1` / `probe-output-create-rewrite-holdout.txt` | 6 held-out probes beyond the harness mock's last-5-tail check: full head preservation byte-identical (C1), exact tail `PIN --container-gateway --container-first-setup --port PORT` (C1), single downstream call (C1), all 8 non-create call arrays pass through byte-identical (C2), all 7 malformed tails refused before any downstream call with 0 downstream calls (C3), injection content inert via array passing (C4) |
| `validator-parity2.ps1` / `probe-output-validator-parity2.txt` | Programmatic proof that the overlay's `Assert-NexusStoppedBinding` token stream is identical to the core's modulo the single documented command-check insertion (`--container-first-setup` added to the expected `Cmd` join) |
| `docker-leak-check.json` | After all runs and probes: 0 `nexus-unit*` containers, volumes, or networks exist in the real Docker daemon |
| `git-state.json` | HEAD `a97f0b5f…`; `git diff --stat` on core/compose scripts empty (byte-identical to HEAD); working tree status captured |
| `collect-evidence.ps1` | The script that produced custody/inspect/comparison/leak/git artifacts and re-ran the probes capturing outputs |

## Reproduction notes

- Probe scripts are self-contained; run with
  `powershell -NoProfile -ExecutionPolicy Bypass -File <script>` from any cwd.
- `create-rewrite-holdout.ps1` and the C-probes replace the docker entry with an
  in-process recorder — they never touch the real daemon.
- The B-probes in `main-block-clobber-holdout.ps1` invoke the overlay as child
  processes; every case ends in BLOCKED/CONSENT_REQUIRED before any docker call,
  confirmed by the zero-leak check.
- Windows gotchas honored: `git cat-file` blob extraction via `cmd /c` redirect
  with pre-created directories and forward-slash paths; no `Compare-Object`
  positional usage (element-wise comparison used instead).