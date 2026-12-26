# First-access handoff gap (c) closure receipt (count-152, 2026-12-26)

Receipt: NEXUS-FIRST-ACCESS-HANDOFF-CLOSURE-20261226-01
Date: 2026-12-26. Branch `feature/web-control-centre-v01`.
HEAD pin at slice start and landing base:
`6e32245e7460622613ed502358c1647710e58834` (verified via `git rev-parse
HEAD`; remote `refs/heads/feature/web-control-centre-v01` verified at the
same hash via `git ls-remote origin` before this write; working tree held
the 28 pre-existing dirt entries plus the four reviewed slice files,
`stash@{0}` intact, index empty).

## Scope and authority

Declaration-data-only closure slice (rec-0009 item scope): under the
recorded product-owner approval rec-0008, flip the fixed declaration of
journey gap (c) `install_to_first_access_handoff_projection` to closed in
`scripts/management_bootstrap_journey.py` (MISSING_PIECES row (c),
`closed: True`, `closure_authority: "rec-0008"`) and mirror the same
recorded basis in `scripts/management_first_access_handoff.py`
(`JOURNEY_GAP_C`, `handoff_projection()["gap_closed"]`), with oracle-first
tests (RED before implementation, GREEN after), this receipt and the
CURRENT-STATUS count-152 entry.

This is NOT execution authorization, NOT host qualification, NOT a runtime
change:

- `AUTHORITY` stays `"PENDING_AUTHORIZATION"` in both seams.
- All seven FLAGS (journey vocabulary, inherited by the handoff seam) stay
  hardcoded False; `host_contacted` and `runtime_changed` stay False.
- `evaluate_journey` stays fail-closed: every observed-stage
  `missing_piece_closed` claim - including gap (c) and including the
  `first_access` stage - is rejected with `gap_closure_unauthorized`; a
  forged closure-authority payload is never echoed. Fixture closure claims
  are never accepted, even for (c).
- No file under `src/` or `nexus/` touched; no installer, service, container,
  SSH, network or host contact; nothing installed, started, stopped or
  restarted; no `installation.json` field; no new config key/env/CLI flag.
- No main merge, no release publication, no exchange edit.

## rec-0008 basis (the recorded closure authority)

- rec-0008 (decision, actor `architect`, state `approved`, timestamp
  2026-12-26T01:00:00Z, base_exchange_revision 7) in the private project
  exchange: the product owner approved closing gap (c) now - a neutral
  summary of the recorded answer to the question whether, with the
  web-only requirement recorded (rec-0007) and the launcher/CLI option
  gated in the docs, the install-to-first-access handoff piece (gap c)
  should be closed. The verbatim answer text is held only in the private
  exchange and is deliberately not reproduced in this public receipt
  (public-custody correction, 2026-12-26). `requirement_id`:
  `management_bootstrap_journey.MISSING_PIECES.(c)`.
- Closure acceptance carried by rec-0008, and its disposition in this slice:
  1. the handoff projection documents web-interface login only,
     password-only first use, no bootstrap token, no first-time-use timeout
     - DONE (step 3 text plus the rec-0007 mapping below);
  2. the gated-expert wording in the three governance docs is committed
     under repo custody - DONE at `6e32245e` (prior slice);
  3. `evaluate_journey` fail-closed behavior is preserved - DONE (byte-
     identical; inverted oracle probes across all four stages, including
     `first_access`, assert continued rejection);
  4. the journey stays open until all four rows close - DONE (rows (a),
     (b), (d) remain open; journey completion stays unclaimed).
- The recorded approval is the only closure basis: row (c) carries
  `closure_authority: "rec-0008"` in both declarations; no other row
  carries any closure authority (oracle-pinned); the serialized journey
  projection carries exactly one `"closed": true`.
- Per rec-0008's acceptance_check, the architect independently compares the
  slice's diff, tests and receipt against this acceptance before accepting.
  This receipt is an input to that comparison; NO architect acceptance is
  claimed here, and no method certification or human acceptance is inferred.

## rec-0007 mapping (verified code evidence)

rec-0007 (decision, actor `architect`, state `approved`, timestamp
2026-12-26T00:45:00Z, base_exchange_revision 6): product owner rejected any
non-web first-access option; login is within the web interface only; first
use is set up with an administrator password; no token of any kind; no
timeout during first-time use; the legacy CLI/Python/launcher option is
expunged from the documented ordinary path and gated expert-only behind an
explicit gate. Mapping to the already-verified anchors (all runtime files
byte-unmodified by this slice; blob IDs are normalized Git blobs):

- Gate custody (prior slice, commit `6e32245e7460622613ed502358c1647710e58834`,
  3 files / 3 insertions / 3 deletions): `AGENTS.md` blob
  `bafcdeee19ca75db72a88b951d4a5c1c60fd66b6` (6,610 B);
  `docs/web-control-centre/OPENCODE-GOAL.txt` blob
  `894c79bf6a556599ccd846ff9a71a6768aa5d442` (10,049 B);
  `docs/web-control-centre/OPENCODE-HANDOFF.md` blob
  `c7d8f7537979c92aab439e22f3c6fef80ae8d01f` (12,228 B).
- `src/nexus/management/bootstrap.py` lines 1-8 (blob
  `6b4520b7cbd5008cbe2412d69f3b01aa7282a3c5`, 19,361 B): module docstring -
  fresh instances open with browser-side administrator password setup; no
  bootstrap token is issued, printed or stored, and no token is ever
  accepted.
- `src/nexus/management/server.py` lines 961-976 (blob
  `49831041808c94772a9123f0d0dd1f44468e4d61`, 114,587 B): password-first
  fresh setup at `POST /api/admin/initialise` - brand-new instance creates
  its administrator password in the browser first-run screen with no
  bootstrap token and no prior session; admission local-only (never in LAN
  mode; container relay only with the explicit installer local-owner
  assertion); configured instances never reopen setup.
- `src/nexus/management/server.py` lines 1151-1160: unconfigured instances
  have no credential to verify; no bootstrap token is accepted and legacy
  token files are never read; refusal is
  401 "Administrator password setup is required. Create it on the
  first-run screen."
- `src/nexus/management/static/index.html` lines 49-50 (blob
  `dc3bdd42bc0c72ff6c81b5412496e52c4326a967`, 46,649 B): first-run/login
  screen markup - "Administrator password" label with password input and
  the initialise-confirm password field; the first-access surface is the
  web interface only.
- `src/nexus/management/static/app.js` line 4859 (blob
  `fcfa5ff575415d83d4e536cd3cc734798984b7d2`, 286,699 B): password payload -
  `POST /api/admin/initialise` with `{password, confirmation, remember}`
  (fresh setup) and `POST /api/login` with `{password, remember}`.
- `src/nexus/management/static/app.js` timer scan (whole file): exactly
  three timer sites exist - line 3479 `diagnosticsExpiryTimer =
  setTimeout(...)` (diagnostics-expiry re-render only), line 3979 and line
  4072 `setTimeout(() => URL.revokeObjectURL(url), 1000)` (download-URL
  cleanup). There is NO first-run/initialise timer: the UI enforces no
  first-time-use timeout, corroborating the rec-0007 "no timeout during
  first-time use" direction on the first-run banner path.
- Handoff step 3 `fresh_instance_browser_password_setup` now documents this
  explicitly: "ordinary first access is the web interface only -
  administrator-password-only first use, no bootstrap token of any kind is
  issued, printed or stored, no token is ever accepted, and there is no
  timeout during first-time use" (oracle-pinned grounded tokens:
  "web interface only", "administrator-password-only", "no bootstrap
  token", "no timeout during first-time use").

Ancestry note: the rec-0007/rec-0008 `spec_revision` pin `c73b6070…` is a
strict ancestor of the landing base `6e32245e…`
(`git rev-list --count 128a7f7c..c73b6070` = 176;
`git rev-list --count 128a7f7c..6e32245e` = 177; the single commit between
them is the gate-doc commit `6e32245e` itself).

## Superseded historical obligation wording

The count-151 declaration recorded gap (c) with
`closure_authority: "separate_orchestrator_decision"` and open-only
oracles ("closure is a separate orchestrator decision and is never claimed
here"; receipt lines 17, 98, 143). That token wording is SUPERSEDED by the
recorded product-owner approval rec-0008: the closure token in both
declarations is now `"rec-0008"`, and the open-only oracles were inverted
accordingly (coverage strengthened, not weakened: every prior assertion is
retained in adapted form, plus new closure-basis, other-rows-open,
cross-seam-mirror, never-echoed-payload and rec-0007-documentation
probes). Historical receipts and CURRENT-STATUS entries (count-151 and
earlier) are preserved as written - no retroactive edits.

Additionally, the deployment bootstrap obligations map
(`docs/web-control-centre/deployment-bootstrap-obligations-map-20261209.md`,
section 2 "Clean-host bootstrap journey walkthrough") describes
unconfigured instances as issuing "a short-lived local bootstrap token"
(First access row of its journey table). That historical wording is
SUPERSEDED by rec-0007: ordinary first access is the web interface only,
first use is set up with an administrator password, no token of any kind
is issued, printed or stored, and no token is ever accepted (verified
anchors above). The map predates rec-0007 and is preserved as written;
this receipt is the superseding record (public-custody correction,
2026-12-26).

## Step 1 lifecycle join

Handoff step 1 `install_ends_with_service_running` joins the deployment
lifecycle seam: the journey module's FLAGS vocabulary and aligned-evidence
references are inherited from `scripts/management_deployment_lifecycle.py`
(journey module lines 31-32, 45, 50, 68), and step 1's "install ends with
the management service running on its qualified exposure" is that seam's
terminal state, grounded at `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md`
line 69 (ND-01) and `src/nexus/management/bootstrap.py` lines 254-255.
This slice references the lifecycle declarations read-only and never
re-qualifies them.

## Remaining open items and holds

- Journey rows (a) `release_build_context_allowlist_audit`, (b)
  `ordinary_install_procedure_composition` and (d)
  `legacy_path_separation_declaration` stay OPEN fixed data (`closed:
  False`, no closure authority); journey completion stays unclaimed until
  all four rows close (rec-0008 acceptance item 4).
- The native producer (`scripts/management_bootstrap_native_producer.py`)
  keeps its OWN separate row (c) OPEN until its own decision (byte-
  unmodified; oracle-pinned after seam use).
- Native-method authority, deployment qualification (clean-host journey,
  ND-01..ND-09), live-server operation and release publication remain on
  their existing holds; nothing in this slice relaxes them.
- Provider-Settings obligations and all other lane holds are untouched.

## Write boundary (exactly six committed paths)

| Path | Role |
|---|---|
| `scripts/management_bootstrap_journey.py` | MISSING_PIECES row (c) `closed: True` + `closure_authority: "rec-0008"`; docstrings/comments updated; `evaluate_journey`, FLAGS, AUTHORITY, STAGE_EVIDENCE and rows (a)/(b)/(d) unchanged |
| `scripts/management_first_access_handoff.py` | `JOURNEY_GAP_C` `closed: True` + `closure_authority: "rec-0008"`; `gap_closed` mirrors the recorded closure; step 3 rec-0007 web-only wording; docstring/boundary/anchor updates; brittle journey line-number refs replaced with name-based refs; AUTHORITY/FLAGS/copy-only imports unchanged |
| `tests/test_management_bootstrap_journey.py` | Oracle-first inversion: exact closure basis (only (c), rec-0008 only), all-stage closure-claim probes (incl. `first_access`) still `gap_closure_unauthorized`, never-echoed forged-authority probe, enumeration independence updated |
| `tests/test_management_first_access_handoff.py` | Oracle-first inversion: `gap_closed` True with rec-0008 basis, mutation probe inverted (never sticks), cross-seam mirror, other-rows-open, producer-open kept, rec-0007 documentation test, step-3 grounded tokens extended |
| `docs/web-control-centre/first-access-handoff-closure-receipt-20261226.md` | This receipt (pure LF, UTF-8 no BOM) |
| `docs/web-control-centre/CURRENT-STATUS.md` | count-152 entry appended (CRLF, no BOM, no trailing newline) |

Untouched and verified by `git status`/`git diff`: `nexus_debug.log`,
`nexus_info.log` (pre-existing dirty), all pre-existing untracked evidence
folders and scripts/tests (`scripts/management_native_replace_transaction.py`,
`tests/test_management_native_replace_transaction.py`,
`nexus-ui-repair-execution-20261216/`), `scripts/management_bootstrap_native_producer.py`,
all `src/` and `nexus/` mirrors, the private exchange, `stash@{0}`, and the
index (empty before and after).

## Test evidence (exact commands and parsed results)

Environment (all runs): Python 3.12.10 (per-user install, portable form
`$env:LOCALAPPDATA\Programs\Python\Python312\python.exe`), pytest 9.2.0,
`PYTHONPYCACHEPREFIX` set to `$env:TEMP\opencode\nexus-pycache`, `-p
no:cacheprovider` (the pre-existing `.gitignore`d `.pytest_cache`
untouched). User-specific absolute paths are normalized to these
portable environment-variable forms in this public receipt (public-
custody correction, 2026-12-26); the original invocations used the
corresponding absolute local paths.

1. Scoped baseline at `6e32245e` BEFORE the test edits (population 57):
   `python -m pytest -q -p no:cacheprovider tests/test_management_bootstrap_journey.py tests/test_management_first_access_handoff.py`
   -> exit 0, `57 passed in 0.08s`.
2. RED (tests edited first, scripts untouched) with the same command:
   exit 1 - 13 failed / 53 passed of 66 collected
   (progress line `..........FF.......................FFFF............F....FFF...FFF.`;
   the 13 named failures were exactly the new/inverted oracles). This RED
   was observed live against the unchanged scripts, not inferred.
3. GREEN (after the script edits) with the same command: exit 0 - 66/66
   passed.
4. Pre-write confirmation run with JUnit XML (fresh file under the approved
   temp dir), normalized to portable form (the original invocation used
   absolute local temp paths; public-custody correction, 2026-12-26):
   `$env:PYTHONPYCACHEPREFIX="$env:TEMP\opencode\nexus-pycache"; python -m pytest -q -p no:cacheprovider --junitxml=$env:TEMP\opencode\junit-rec0009-20261226-105208.xml tests/test_management_bootstrap_journey.py tests/test_management_first_access_handoff.py`
   -> exit 0; parsed `testsuite` attributes: `tests="66" failures="0"
   errors="0" skipped="0" time="0.091"`
   (`timestamp="2026-12-26T10:52:08.855838+01:00"`). Per-module parsed
   counts: `tests.test_management_bootstrap_journey` tests=48 failures=0
   errors=0 skips=0; `tests.test_management_first_access_handoff`
   tests=18 failures=0 errors=0 skips=0.
5. Adjacent consumers of `MISSING_PIECES` (out of edit scope, kept green):
   `python -m pytest -q -p no:cacheprovider tests/test_deployment_bootstrap_legacy_path_separation.py tests/test_management_ordinary_install.py`
   -> exit 0, 39/39 passed (row (d) and row (b) open-state oracles intact).

Capture note: this terminal's pipe swallows pytest's final summary line;
counts above are from the XML parse (authoritative) and progress-line
character counts, with exit codes recorded.

## Byte evidence (normalized Git blobs and sizes)

Working tree is pure LF for the four scope files (verified: raw
`git hash-object` == `git hash-object --path` for each; repo convention
`* text=auto` with `core.autocrlf=true` stores LF blobs), so the IDs below
are the exact blobs the six-path commit will store:

| Path | Blob ID | Size |
|---|---|---|
| `scripts/management_bootstrap_journey.py` | `ed8d20a5e88b50584c279f5403dfbaa57e3cefca` | 6,737 B |
| `scripts/management_first_access_handoff.py` | `1cccbf6d279cbb3c66c61452fcdfc609cd2dad7d` | 12,477 B |
| `tests/test_management_bootstrap_journey.py` | `b48534c7f0b967b9e70bed9b2ce63885cec6992f` | 13,279 B |
| `tests/test_management_first_access_handoff.py` | `86f72e1ac81c23f10a4e47525d7b18ff665c5a1e` | 15,166 B |
| `src/nexus/management/bootstrap.py` (anchor, untouched) | `6b4520b7cbd5008cbe2412d69f3b01aa7282a3c5` | 19,361 B |
| `src/nexus/management/server.py` (anchor, untouched) | `49831041808c94772a9123f0d0dd1f44468e4d61` | 114,587 B |
| `src/nexus/management/static/index.html` (anchor, untouched) | `dc3bdd42bc0c72ff6c81b5412496e52c4326a967` | 46,649 B |
| `src/nexus/management/static/app.js` (anchor, untouched) | `fcfa5ff575415d83d4e536cd3cc734798984b7d2` | 286,699 B |

Gate-doc blobs at commit `6e32245e` (see rec-0007 mapping above):
`bafcdeee…` (AGENTS.md, 6,610 B), `894c79bf…` (OPENCODE-GOAL.txt,
10,049 B), `c7d8f753…` (OPENCODE-HANDOFF.md, 12,228 B).

CURRENT-STATUS.md append (2026-12-26):

- Pre-append: 518,328 bytes; SHA-256
  `3416A920FD7844A257C5DEE14924FDD0554E367F6F72C654F045B1FB8AEEB4E3`;
  CR count == LF count == 5,581; last bytes `6D 69 74 22 29 2E` ("mit")."
  - no trailing newline); no BOM (first 3 bytes `23 20 4E` = "# N"). This
  matches the count-151 receipt's recorded post-append state byte-for-byte
  (file untouched since).
- Appended: 2,886 bytes as landed at `e79785bd` (separator + H2 + blank
  line + five bullets; every line ending CRLF; final byte NOT a newline -
  no trailing newline preserved; the entry embeds this receipt's blob ID
  and size). The entry is then amended in place by the custody-correction
  commit below (verbatim quote removed, local paths normalized, blob/size
  references refreshed); the corrected entry's final size is recorded in
  the landing report rather than here, because the entry embeds this
  receipt's blob and the receipt must be finalized first (same ordering
  constraint as the original append).
- The entry cannot embed its own post-append hash and this receipt is
  finalized before the append, so the post-append status hash is recorded
  in the landing report rather than in either file (count-151 precedent).
- This receipt's own blob ID and size are recorded in the CURRENT-STATUS
  count-152 entry (computed against this finalized pure-LF file); the
  receipt is written pure LF, UTF-8 no BOM.

## Public-custody correction (2026-12-26, post-landing)

Independent review of the landed slice commit `e79785bd` found two
public-custody issues in this receipt and its count-152 CURRENT-STATUS
entry: a verbatim quote of the private product-owner answer, and
user-specific absolute local paths. Both files are corrected in place by
a docs-only two-path commit (this receipt + the count-152 entry only; no
history rewrite, no other edits):

- The rec-0008 answer is recorded by decision ID with a neutral summary;
  the verbatim answer text stays in the private exchange only.
- User-specific local paths are normalized to portable
  `$env:LOCALAPPDATA` / `$env:TEMP` forms and labeled as normalized; all
  facts (versions, counts, exit codes, parsed XML attributes, blob IDs
  of untouched files) are preserved unchanged.
- The obligations map section 2 "short-lived local bootstrap token"
  wording is explicitly identified as superseded by rec-0007 (see
  "Superseded historical obligation wording" above).
- The count-152 entry's embedded receipt blob/size references are
  refreshed to this corrected receipt; historical entries and receipts
  are untouched. No private source, credentials, conversation evidence
  or private logs are published by this correction.