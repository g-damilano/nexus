# V10 endpoint-editor STAGE A+B combined integration evidence (2026-12-15)

Docs-only staging fold for the combined endpoint-editor increment
(STAGE A markup/behavior + STAGE B scoped CSS). No source edits, no test
reruns, no commit in this fold. Staging-only; commit requires separate
explicit authorization.

- HEAD at plan/stage time: `bd5fd2bf2a8a7e479b590f8ae9607809ea7721bd`
  on `feature/web-control-centre-v01` (unchanged; index empty pre-stage).
- Disk verification: 52 checks, 0 failures (`disk-verification.txt`).
  Read-only script; no tests executed.

## Files (individually enumerated; this README self-included)

- `README.md` - this file.
- `disk-verification.txt` - sanitized derivative of the read-only disk
  verification (52 checks / 0 failures); originals in session-local temp.
- `qualification-results.json` - qualification numbers kept separate
  (never merged), exits, guards, preserved failures, holds, findings.
- `staging-plan.json` - whitelist paths with measured SHA-256 / sizes /
  HEAD blobs, written BEFORE any repo write; evidence files enumerated
  (this file and the three above; staging-plan.json self-excluded from
  its own hash list).

## Key measured pins (full 64-hex, machine-measured from disk)

- `src/nexus/management/static/app.js` == `nexus/management/static/app.js`
  `34e3a56c02b36fcf7b42894cf59e111fcb6c6734aa21b0756899309f87fdd4dc` (240282 B)
- `src/nexus/management/static/index.html` == mirror
  `500b00ad68fd0536e464a947beaadfae71dbebe35bc75517e2c639b18cacc546` (41119 B)
- `src/nexus/management/static/style.css` == mirror
  `0e445174308fa7c5e26893beff0a7e1cc8b54d69a103c72ad54bdab1c903191b` (26587 B)
- `tests/test_management_v10_endpoint_editor.py` (new)
  `59f6e782b21cae2e639767e5896686bf85dff0d712b66efe1b934bf4e7cfd58b` (20690 B)
- `tests/test_public_status_style.py`
  `313d7396a5d9c406adc402badc6b4fa50e64f6c33500737254c69e39bd7aef89` (42628 B)
- `docs/web-control-centre/option-b-workspace-harness-20261214.js`
  `aac0b20943508e50e773880b294617790f8d2736502e6748c10b27a2488d53aa4381`
  (106876 B); git hash-object `62e4a1d4d7f2f648eb2f27b9f47eedd4cf5756e9`
  (both raw and path-aware forms identical).

## Finding: verdict-token transcription corruption (recorded, NOT retro-approved)

The session-local combined independent verdict document
(`verdict-combined-stageb-20261215.md`, temp, not staged) contains two
62-character SHA tokens that are invalid-length transcriptions:

- index.html token: 62 chars vs the verified 64-char full form
  `500b00ad...acc546`; the middle window differs (`dfae71dbeb` vs disk
  `adfae71dbebe`), 2 chars short.
- endpoint-editor test token: 62 chars; a clean 2-char deletion at offset
  57 (`7c`) reproduces it exactly from the verified full form
  `59f6e782...e7cfd58b`.

Root cause: transcription defects in the temp review document, NOT disk
drift. Disk is corroborated by full-form pins in the Stage A independent
verdict (line 15), the Stage A receipt (line 12), and the behavior
evidence `results.json` post_sha256 values; index.html confirmed by two
independent hash computations (PowerShell Get-FileHash and Python hashlib).
The combined verdict's substance (DONE, source-only, H9 hold stands) is
unchanged; the corrupted tokens carry no authority.

## Qualification numbers (separate runs, never merged or summed)

- 329 passed - canonical 14-file population run.
- 429/429 - repo harness, post-STAGE B.
- 30/30 - legacy repair gate.
- 495 - cited from prior temp evidence, NOT rerun here.
- All native exits 0; offline guard events `[]` on every run.
- 10 pre-existing RED failures (a02 projection / 94-member package pins)
  preserved individually; retirement requires separate authority.
- Stage A receipt figures cited unchanged: 173 baseline / 192 population /
  19 new-file / 9 composition, all exit 0, guard `[]`.

## Coordinator refresh (2026-12-15) - replayable traces + privacy ruling

- Privacy ruling applied NARROWLY: operator-specific downloads/python/home path literals redacted in the NEW UNCOMMITTED main receipt only (operator download-directory prefix -> `<DESIGN_ATTACHMENT>/`, filename + full SHA-256 + byte count retained). Pre-redaction custody copy + exact literal replacement map + hashes recorded in session-local temp (public metadata carries non-user-path aliases only). Not applied to old committed CURRENT-STATUS prefix, raw captures, or frozen/raw source. No broad text rewrite.
- NEW replayable evidence, from REAL independent temp captures (originals byte-intact, aliases applied, all warning/count lines retained, no deleted lines):
  - `canonical-329-trace.txt` - sanitized canonical 329 raw output (source `indep-canonical-14.txt`, original SHA in file header; python-install prefix aliased to `<PYTHON312>`).
  - `canonical-native-command.json` - exact 14-file list, runner, interpreter, native exit 0 (from `indep-canonical-14-exit.txt`, original SHA recorded), guard `[]`, glyph census 72+72+72+72+41=329. Raw argv NOT captured - command labeled as reconstructed from documented runner + file list, not presented as a capture.
  - `repair-30-trace.txt` - 30/30 gate trace (small: 3808 B UTF-16LE source -> UTF-8; `MODE: current (post-repair)`; exit 0).
- 429 harness raw NOT included (52082 B UTF-16LE - not small); provenance recorded in qualification-results.json (original SHA-256/encoding/exit). 495/495 extended-harness run remains cited-not-rerun.
- Full source/test current map matching the review base: machine-measured in qualification-results.json (`source_test_current_map_machine_measured`) and staging-plan.json - not transcription.
- Re-stage refresh: only changed owned docs/metadata + individually enumerated new traces; all previously staged source/test/CSS/harness blobs retained unchanged. No untracked raw producer dirs or new source staged; no extra B producer report staged.

## Holds (stand, unchanged)

H9 render, H12, H02, asset-503, native-prefix, Linux/runtime/live/GUI,
full UI design acceptance. No visual or deployment acceptance claim.

## Producer deviations (recorded, NOT retro-approved)

Broad-scope test run under B; `git ls-remote` under NO_NETWORK; extra
stageb receipt document (untracked, deliberately not staged here).

## Privacy / hygiene

No user paths, no credentials, no raw captures in any derivative. User-path
warning lines stripped from independent captures. Originals remain in
session-local temp directories (outside the repo, untracked). ASCII-only
authored text; staged content checked with `git diff --check` and
`git diff --cached --check` (native exit 0, empty output expected).