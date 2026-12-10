# L35 Receipt — F2 Deterministic Preformat Replay Provisioning (2026-12-10)

- **Lane:** L35 (BUILD role; slice F2 per orchestrating session brief)
- **Date:** 2026-12-10
- **Branch/HEAD pin at slice start:** `feature/web-control-centre-v01` @
  `6d2a6c58dd5bd22efb3fe045f0d431527ff105f2`. All lane work is uncommitted
  working-tree state; the orchestrating session is sole committer. No git
  commit/add/checkout/stash/worktree commands were run by this lane.
- **Scope:** Make future replays of the frozen preformat test
  `tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks`
  deterministic and **observed** (not implicit), closing the two-layer diagnosis in
  `full-suite-replay-post-l22-20261209.md` §5.2 and the §10 item 2 follow-up:
  the import layer needs the real-loguru plugin (`-p zt_real_loguru`, else exit 4
  `No module named 'loguru._datetime'`), and the call layer needs `LOGR_FACTS`
  provisioned (else exit 1 `KeyError: 'LOGR_FACTS'` at `<frozen os>:714`).

## Deliverables (all uncommitted)

| File | Role | SHA-256 |
|---|---|---|
| `scripts/management_replay_preformat_provision.py` | provisioning module (pure composition; stdlib-only; no subprocess, no network, no secret literals) | `bf9664d3f40154b4c98ff90fd462bdb4306ac6d841d24cfd6ad8647a96222cf6` |
| `tests/test_management_replay_preformat_provision.py` | frozen oracle, 40 nodes | `473cca556513d92cc3973f9230cb4ec34c3feb77c4b2826c2b6a3d60127fa0a1` |
| `docs/web-control-centre/evidence/preformat-replay-provision-20261210/` | evidence package (7 files + hash-manifest.txt) | see `hash-manifest.txt` |
| this receipt | lane report | — |

Module API (pinned by the oracle before implementation):
`CANONICAL_PYTEST_ARGS`, `PLUGIN_MODULE_NAME`, `PLUGIN_OBSERVATION`,
`REQUIRED_RECORD_KEYS`, `sha256_of_file`, `build_invocation_record`,
`provision_logr_facts`, `build_replay_invocation`. The record pins interpreter,
`scripts/safe_pytest.py` wrapper, the canonical pytest baseline, the plugin pin
(module name, path, SHA-256 recorded as `observed` — never `inferred`), and
provisions `LOGR_FACTS` to a fresh temp-file path per run. Records reject
incomplete fields, malformed SHA-256 (must be 64-char lowercase hex), inferred
observation, and non-canonical pytest args. Records and base env are never
mutated.

## Oracle-first sequence and results

| Stage | Population | Result | Exit code | Evidence |
|---|---|---|---|---|
| RED (module withheld) | oracle file | collection interrupted: `ModuleNotFoundError: No module named 'scripts.management_replay_preformat_provision'` | 2 | `oracle-red.txt` |
| GREEN (module implemented) | oracle file, 40 nodes | `40 passed` | 0 | `oracle-green.txt` |
| Targeted replay (provisioned invocation) | frozen preformat node | `1 passed` | 0 | `transcript-targeted-node-replay.txt` |
| Sibling regression (zero drift) | oracle + `tests/test_management_bootstrap_journey.py` | `81 passed` (40 + 41) | 0 | this receipt (§ below) |

Every mandated run printed `Packaged imports: <repo>/src/nexus; offline guard
active` and `Offline guard blocked events: []`. Full suite was **not** run.

## Node-id freeze caveat (disclosed)

The oracle imports the module at top level, so with the module withheld
collection exits 2 **without enumerating node ids**. The frozen node list was
therefore taken by deterministic AST extraction (test names + evaluated
parametrize cases) into `oracle-nodeids.txt` (40 nodes) before RED, and then
verified against real `--collect-only` output after GREEN: **40 collected vs 40
frozen, identical set and order**.

## Targeted replay under the provisioned invocation

The invocation was composed **by the provisioning module itself** (end-to-end
demonstration: `build_invocation_record` → `build_replay_invocation` → subprocess
via a driver script; the module never executes anything). Recorded in the
transcript: the full invocation record JSON, the provisioned `LOGR_FACTS` fresh
temp path, the prepended `PYTHONPATH` plugin dir, and the exact command line.
Result: `1 passed`, `EXITCODE=0`, both guard lines present. (Harness note carried
verbatim from the transcript: "isolated tempdir cleanup incomplete
(PermissionError); exit code reflects the pytest result" — benign, matches the
sealed L23b precedent's note.)

Plugin custody (read-only, never modified): `H:\nexus-fullsuite-wt\zt_real_loguru.py`,
365 bytes, SHA-256 `c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934`
(`plugin-hash.txt`; same digest recomputed live during record composition).

Read-only reference inputs re-verified at capture time (no drift):
`tests/test_independent_preformat.py`
`2fc2628ffa63f85e437708bf06b8dc515c815219102fb08151632bf9fb903a0a`;
`scripts/safe_pytest.py`
`4a462e0191526b0be9068dfa73562ce5f3198a2289ad8f65aab70360585284ad`.

## Environment

`environment.txt`: python 3.12.10, pytest 9.2.0, loguru 0.8.0, interpreter
`J:\GitHub\nexus\.venv\Scripts\python.exe`; replay worktree `H:\nexus-fullsuite-wt`
@ `896b1c0caf6274579dd36fa5c8373139234cc0de` (clean except untracked plugin).

## Deviations disclosed

1. **Pre-freeze mechanical edit to the oracle** (before the freeze, therefore not
   a post-freeze semantic change): the `test_record_rejects_malformed_plugin_sha256`
   parametrize case `"ABCDEF" * 10 + "AB"` was replaced with `"A" * 62 + "B"` so
   the freeze extractor could evaluate expressions. Both inputs are rejected, but
   by different validators: the original tripped the invalid-character check
   (uppercase), the replacement trips the length check (63 chars). Coverage of the
   length validator remains via `"A" * 63` / `"A" * 65`; the invalid-character
   path is covered by `"G" * 64`. Net oracle coverage: unchanged in kind.
2. **AST-freeze of node ids** (see caveat above) instead of collect-only freeze;
   verified equal post-GREEN.
3. The targeted replay transcript carries the driver's benign tempdir-cleanup note,
   identical in character to the sealed L23b precedent.

No other deviations. No existing test, sealed evidence file (full-suite stdout/exit,
hash manifests, receipts, L23b evidence dir) or any file outside the four
deliverable groups was edited. In-flight lane paths (L19, L30, L33, L34) untouched.

## Sibling regression (zero drift)

Single run, both files under the mandated invocation:
`81 passed in 0.14s`, exit 0, guard lines present. 40 oracle + 41 sibling nodes —
the bootstrap-journey population is unchanged.

## Scope of closure — what this does NOT do

- Closes **only** the determinism-provisioning obligation for the frozen preformat
  replay (the §10 item 2 follow-up).
- Disposes **none** of the 7 AMBIGUOUS pin-drift HOLD tests
  (`pin-drift-disposition-20261209.md`).
- Touches **no** ND-06 live gate; no deployment, no live VPN/server operations,
  no network calls (offline guard active throughout), no credential literals.
- Makes **no equivalence claim** for any HOLD gate, no method certification, and
  no human acceptance.
- This lane report is **not accepted evidence** until the orchestrating session
  replays; no single-agent work is presented as independent review.
