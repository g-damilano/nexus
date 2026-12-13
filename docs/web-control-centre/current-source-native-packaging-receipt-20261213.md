# Current-Source Native Packaging Receipt — 2026-12-13

Increment: additive current-source native candidate packaging for `feature/web-control-centre-v01`
at HEAD `945d80bc0ffd80de34d186d5368508f900b0f433`. **Not committed** — independent review precedes
any commit; no stage/commit/push/deploy performed in this increment.

## Scope (additive only)

New files (owned by this increment):

| File | Role | SHA-256 |
|---|---|---|
| `scripts/package_linux_server_current.py` | New builder: `inspect_current_wheel`, `build_current` | see `file-custody.json` |
| `tests/test_linux_server_package_current.py` | 35 synthetic-fixture counterexample tests | see `file-custody.json` |
| `tests/linux_server_package_current_replay.py` | Container replay (written, compile/import checked, **not executed**) | see `file-custody.json` |
| `docs/web-control-centre/current-source-native-packaging-receipt-20261213.md` | This receipt | — |
| `docs/web-control-centre/evidence/current-source-native-packaging-20261213/` | Sanitized evidence (5 files) | — |

Never touched (byte-verified against HEAD in `file-custody.json`): the retained builder
`scripts/package_linux_server.py` (retained95-v1, byte-frozen), `scripts/management_compose_bundle.py`
pins, `scripts/server-install-v1/*` maintainer scripts (reused byte-exact as packaged control/data),
`tests/test_linux_server_package.py`, `tests/linux_server_package_replay.py`, `pyproject.toml`, and
all runtime/static/auth sources. The retained 93/95 pin path is untouched and the new builder
explicitly **refuses** retained-pin wheels even with a well-formed v2 proof.

Parallel in-progress work preserved untouched: firsttimepassword auth edits
(`src/nexus/management/bootstrap.py`) and UI static edits appeared in the live worktree during this
increment and were neither modified nor treated as part of this baseline.

## Builder contract

- **Strict v2 proof binding**: actual wheel SHA-256, 40-hex `source_commit`, member map covering
  **every** `nexus/` wheel member (measured, never hardcoded), exactly 5 console-script entry
  targets with `nexus-management = nexus.management.bootstrap:main`; CLI `--source-commit` must
  equal the proof pin (`source_commit_proof_mismatch`), not merely be independently valid.
- **No TOCTOU**: each input is read exactly once and the same bytes are validated and packaged.
- **Version binding**: `0.1.0+candidate.<12hex>` binds wheel SHA + proof source commit + builder
  helper/maintainer bytes + management port; changed wheel or port cannot reuse a version.
- **Truthful manifest**: purpose `nexus-current-source-first-install-candidate-v2`,
  `wheel_source_commit`, measured `package_count`, `proof_sha256`, proof scope explicitly
  "self-reported custody, not attestation"; `publisher_authenticated/vpn_started/upgrades_qualified`
  all false.
- **Explicit port** (no silent default); fresh-output requirement; canonical `_wheel` validator
  reused in the same packaging mode (`match_current_assets=False`) as `service_packaging`'s own
  packaging path; first-install guards and no-adoption semantics come from the byte-exact
  retained maintainer scripts.

## Test evidence (exact, replayed this session)

- Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`, Python 3.12.10
  (no `.venv` exists; supported interpreter used). Harness: `scripts/safe_pytest.py`, packaged
  `<repo>/src/nexus` imports, offline audit guard active, `Offline guard blocked events: []`.
- Guard self-check: PASS (asyncio internal socketpair allowed; application bind/connect/DNS/process
  blocked before execution).
- Combined run `tests/test_linux_server_package.py tests/test_linux_server_package_current.py -q`:
  **63/63 passed, exit 0** (retained v1 population 28 unchanged + new v2 population 35).
  One expected UserWarning from the duplicate-member counterexample fixture.
- CLI smoke (synthetic fixture, private temp): positive build exit 0; two fresh outputs produced
  identical SHA-256 (`a4d109a1…5630`); mismatched `--source-commit` rejected with
  `source_commit_proof_mismatch` and created no output; manifest truthful (purpose v2, port 8766,
  count 9 for the synthetic fixture, all false flags).
- The worker's broad full-suite run was an unqualified invocation (known real Loguru preload);
  per operator direction it is not treated as a baseline and was not rerun. The existing
  **392-test qualified 945 population remains binding**; no new tests were created for that
  collection quirk.

## Real-artifact acceptability (read-only; details in `real-artifact-acceptability.json`)

- Wheel (built by the separate worker from clean detached 945): 359,514 bytes,
  SHA-256 `2b9d93a1c67760f11c4c821b340fa697c2bdae68a4a5ced2b2cfad7f46370ffe`, independently
  re-measured: 113 unique members = 108 package + 5 dist-info, no others. Git `src/nexus` carries
  109 tracked files; `providers/.gitattributes` is intentionally unpackaged. **No count is
  hardcoded anywhere in builder or tests** (the earlier "all 109 mirror diff" claim was a retracted
  scripts bug; actual git 109 pairs are identical).
- Custody map cross-check: worker's 108-entry `package_sha256` map is byte-equal to my independent
  measurement of the wheel; source commit `945d80bc…` matches HEAD.
- Derived v2 proof (labelled derived, field-by-field transcription of the worker's measured values;
  SHA-256 `b0b9b197a47e5b5f037123a2a35b19685851bb05e227433a75360f98a24a1bf7`):
  `inspect_current_wheel` **PASSES** with `package_count=108`, 5 console targets, correct
  management entry, and in-wheel entry-point bytes matching the derived entries.
- Old retained inspector: **expected rejection** ("Current qualified wheel missing or
  mismatched.") — pins untouched, no alternate path, consistent with the worker's receipt.
- Canonical validator: packaging mode (the builder's mode) **PASS**. Default
  `match_current_assets=True` mode fails `candidate_assets_mismatch` — **expected and disclosed**:
  the wheel carries committed-945 static assets while the live worktree holds in-progress
  firsttimepassword UI edits; the worker's PASS was against its clean detached checkout.
- Candidate build (private temp only): deterministic identical SHA across fresh outputs,
  `nexus-server_0.1.0+candidate.e07bc3b9abc3_all.deb`, 356,832 bytes, purpose v2, count 108,
  port 8766, all false flags. **Not published, not installed, not deployed.**

## Remaining gates (not closed by this increment)

1. **Installed replay**: `tests/linux_server_package_current_replay.py` requires an owned non-root
   Linux container (uid 10001, `/proof` mount, network isolation) — separate authority; not run.
   It derives the member population from the v2 proof length and the port from the manifest, never
   hardcoded 93/95/8765.
2. **Firsttimepassword auth**: uncommitted bootstrap/static work in the live worktree supersedes the
   945 wheel; once committed, a fresh wheel and fresh candidate are required. No deployment while
   this is pending.
3. **Independent review** before any commit of this increment.
4. **Target/deployment qualification** (Debian 12/13 amd64, apt/systemd, first-access journey) is a
   separate authority; this candidate confers none of it.
5. Wheel proof remains **self-reported custody**, not cryptographic attestation or publisher
   authentication.

## Evidence index (`evidence/current-source-native-packaging-20261213/`)

- `file-custody.json` — branch/HEAD, committed=false, interpreter, protected-file hashes vs HEAD
  blobs, new-file hashes, preserved unrelated worktree changes.
- `scoped-tests.json` — commands, collected/passed counts, exit codes, guard state.
- `cli-smoke.json` — synthetic CLI smoke results (determinism, mismatch rejection, manifest).
- `real-artifact-acceptability.json` — real-wheel read-only checks and disclosed limitations.
- `replay-status.json` — replay written/compile/import-checked, not executed, and why.

## Versioned delta: password-first helper rendering (v2delta-1)

Evidence: `evidence/current-source-native-packaging-20261213/helper-render-evidence-v2delta.json`.
Prior independent-review hashes for the three delta files are superseded by this section;
delta review is required before commit.

- **Render contract**: inside the NEW builder only, the frozen v1 helper's human-token print
  (`print("One-time sign-in token: /var/lib/nexus-management/bootstrap-token (private; expires in
  15 minutes).")`) is replaced by exact **single-marker match** with
  `print("Open the management URL to create your administrator password on first use; later sign
  in with that password.")`. Zero or duplicate marker matches raise
  `management_helper_token_print_boundary_rejected` and refuse the build — never a silently wrong
  helper. Ready/systemd/loopback/listener machinery, PORT rendering and no-password-reads are
  unchanged; rendered bytes are bound by the manifest `files` hash.
- **Frozen sources untouched**: `git diff --exit-code` clean for `scripts/server-install-v1/`,
  `scripts/package_linux_server.py`, pins, v1 tests/replay, `service_packaging.py`,
  `pyproject.toml`; frozen helper hash `482dbceb…` recorded in evidence. The byte-frozen v1
  helper is never edited; only the rendered copy inside the candidate changes.
- **Manifest truthfulness**: `runtime_target` documents the password-first runtime as *being
  qualified* and states the 945 human bootstrap-token runtime is **not ready for user
  deployment** — no ready-for-deploy mislabel.
- **Tests (replayed)**: `safe_pytest` canonical harness, native guard active, blocked events
  `[]`: **68/68 passed, exit 0** = retained v1 population 28 (unchanged) + current population 40
  (35 prior + 5 new: positive packaged-helper assertions, marker absent/duplicated refusals,
  frozen-v1 byte-identity proof, manifest target documentation).
- **CLI smoke v2delta** (synthetic fixture): positive build exit 0; deterministic identical SHA
  across fresh outputs (`…candidate.493a20de8758_all.deb`, `5bab0d0a…`, 15,064 B); differing
  `--source-commit` refused (`source_commit_proof_mismatch`, no output); packaged helper carries
  the guidance exactly once, no token/expiry strings, manifest hash binds the rendered bytes.
- **Replay**: installed-candidate guard added (human-token string must be absent); compile-checked,
  still not executed (container authority separate).
- **Remaining gates unchanged**: installed real-wheel replay; firsttimepassword commit → fresh
  wheel + fresh candidate; independent delta review before commit; deployment/target authority;
  proof remains self-reported custody. No broader first-access script cleanup in this increment;
  ordinary current v2 output no longer instructs users to use codes.