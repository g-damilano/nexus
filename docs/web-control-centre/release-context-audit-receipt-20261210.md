# L30 Receipt — S1 Release Build-Context Audit (2026-12-10)

- **Lane:** L30 (Lane L27 map §3 item S1, `deployment-bootstrap-obligations-map-20261209.md`)
- **Date:** 2026-12-10
- **Scope:** Read-only checker comparing `docker/management.Dockerfile` COPY inputs and
  `docker/management.Dockerfile.dockerignore` against a fixture inventory of user
  config/secrets/regions/logs. Fixture-only conflict/unknown output; unknown never
  becomes OK; malformed input fails closed. Pure in-process text parsing — no network,
  no docker daemon, no subprocess calls.
- **Deliverables (all uncommitted, feature branch):**
  - `scripts/management_release_context_audit.py` — checker (SHA-256 `ea58d36d628a9d4b1142a1b72c687a2116c6c39d58980cbdd816289581e7df8d`)
  - `tests/test_management_release_context_audit.py` — frozen oracle, 19 nodes (SHA-256 `e8520422bd21f13bcbfeb76271a05303189bc51f7ca171b8554d82befaeecaaa`)
  - `docs/web-control-centre/evidence/release-context-audit-20261210/` — evidence package

## HEAD pin and drift custody

- Pin at slice start: `5f074578e97acc58081cbbe1cc9ead5ac2101de2`.
- Drift observed during the slice (other lanes landing live): `5f074578` → `75439153`
  (L28 R2 + L32 F3, additions-only, docs/receipts/tests) → `3c2e52d4` (L29 S2).
- Custody verified: `git diff --stat` across both drift ranges shows **no changes** to
  `docker/`, `.dockerignore`, `src/nexus/`, or `nexus/`. Audit-target blob hashes are
  identical at every checkpoint:
  - `.dockerignore` `0cead70ec186cf022ae6d99b5f040a50b3b7573a`
  - `docker/management.Dockerfile` `bc0596c6011f04c1bb79dbd3ffd5f6b6d2c2d5fd`
  - `docker/management.Dockerfile.dockerignore` `d6abeeb35e61263c440d3d069a00f4d49e17c412`
  - `docker/Dockerfile.debian` `6a4920ea6d04c67cf0f6b0041b475aa46fe59003`
- `docker/Dockerfile.debian` CMD state (L31 fix, landed at `1ac15390`) is committed at
  all checkpoints: exec-form `["nexus-management"]`, no pytest default.
- Note: the oracle's section header comment ("at pinned HEAD 5f074578") predates the
  drift; blob-hash equality above establishes the assertions still bind at `3c2e52d4`.

## Frozen oracle — node IDs and results (19 nodes)

Node IDs (`tests/test_management_release_context_audit.py::…`, verbatim
`--collect-only` output in evidence):

1. `test_contract_identity_and_fixture_domains`
2. `test_authority_flags_are_always_false`
3. `test_parse_dockerfile_extracts_copy_sources`
4. `test_parse_dockerfile_handles_continuation_and_flags`
5. `test_parse_dockerfile_malformed_fails_closed`
6. `test_parse_dockerignore_detects_allowlist_style`
7. `test_parse_dockerignore_detects_blocklist_style`
8. `test_parse_dockerignore_malformed_fails_closed`
9. `test_fixture_secrets_included_by_allowlist_is_conflict`
10. `test_fixture_domains_excluded_by_allowlist_pass_scoped`
11. `test_fixture_domains_in_blocklist_context_default_to_unknown_when_unproven`
12. `test_malformed_inventory_entry_fails_closed_to_unknown`
13. `test_missing_dockerfile_or_dockerignore_fails_closed`
14. `test_missing_cmd_fails_closed_to_unknown`
15. `test_synthetic_pytest_cmd_is_conflict`
16. `test_real_management_context_and_fixture_inventory_pass_scoped`
17. `test_real_debian_dockerfile_cmd_is_management_not_pytest`
18. `test_sample_config_is_intentionally_allowlisted_source_artifact`
19. `test_allowlist_covers_declared_copy_sources_of_management_dockerfile`

Before/after results:

| Stage | Population | Result | Exit code | Evidence |
|---|---|---|---|---|
| RED (implementation absent) | 19 collected, 0 ran | Collection error: `ModuleNotFoundError: No module named 'scripts.management_release_context_audit'` | 2 | `red-noimpl-run-20261210.txt` |
| Interim (implementation present, pre-correction oracle) | 19 | 3 failed, 15 passed (0.08s) — see disclosed corrections below | (nonzero) | session record only; no verbatim file retained |
| GREEN #1 (with impl, before implementation-aside RED recapture) | 19 | 19 passed in 0.05s | 0 | `green-run-1-20261210.txt` |
| GREEN #2 (final, at HEAD `3c2e52d4`) | 19 | 19 passed in 0.04s | 0 | `green-run-2-20261210.txt` |
| Baseline adjacent frozen oracles (`test_docker_source_gaps.py`, `test_management_topology_preflight.py`) | 56 | 56 passed in 0.07s | 0 | `baseline-run-20261210.txt` |

Guard lines, verbatim, in every run: `Packaged imports: <repo>/src/nexus; offline guard active`
and `Offline guard blocked events: []`. Harness:
`$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <test paths>`.
The pre-existing pytest-asyncio `asyncio_default_fixture_loop_scope` deprecation warning
appears in every run's stderr and is unrelated to this slice.

RED was re-acquired honestly at final HEAD by temporarily moving the implementation aside
(`scripts/_l30_red_hold.tmp`, restored via move-back in the same command; verified
present afterwards, hold file absent).

## Disclosed oracle drafting corrections (made during RED→GREEN iteration, pre-freeze)

Two assertion errors in the first oracle draft were corrected **before** the oracle was
frozen; no behavioral assertion was weakened:

1. **CMD/ENTRYPOINT format** — the draft asserted quoted first-token strings
   (`'"nexus-management"'`). Corrected to the verbatim exec-form body actually stored by
   `parse_dockerfile` (`'["nexus-management"]'`, `'["--container-gateway"]'`), matching
   the implementation's documented contract.
2. **Sample-config classification** — the draft's real-file fixture inventory listed
   `src/nexus/nexus_config.sample.json` as a user-config fixture, producing a spurious
   `fixture_user_config_in_build_context` conflict. It is a bundled repo source artifact
   intentionally re-included by dockerignore allowlist line 9
   (`!src/nexus/nexus_config.sample.json`), not a user fixture. Removed from the fixture
   inventory; the classification decision is now recorded by dedicated node 18
   (`test_sample_config_is_intentionally_allowlisted_source_artifact`), and conflict
   detection remains proven by node 9's synthetic secrets case.

## Evidence files (SHA-256, `docs/web-control-centre/evidence/release-context-audit-20261210/`)

| File | SHA-256 |
|---|---|
| `red-noimpl-run-20261210.txt` | `9ce5dc34f1256c7c6db002706a05a72e0a7063743f5458df661ec4c17a58a755` |
| `red-noimpl-run-stderr-20261210.txt` | `9d09dfe919a3f018edbc4932476045da31e17eafcbe67edc6ad382d51215b2fb` |
| `green-run-1-20261210.txt` | `a3bf801127979805f9c1db97c2ca14260cb085d99637ea8e0e011a01ceea5fd6` |
| `green-run-1-stderr-20261210.txt` | `9d09dfe919a3f018edbc4932476045da31e17eafcbe67edc6ad382d51215b2fb` |
| `green-run-2-20261210.txt` | `7adc58a4a7bab7d58d8e5a15955ec571a07f4517e4b48adc1ad4a3e961e0321a` |
| `green-run-2-stderr-20261210.txt` | `9d09dfe919a3f018edbc4932476045da31e17eafcbe67edc6ad382d51215b2fb` |
| `baseline-run-20261210.txt` | `955f243eb2be185188a17763517bd5a8e3ad2f26405a35e7427e3367f1470ed1` |
| `baseline-run-stderr-20261210.txt` | `9d09dfe919a3f018edbc4932476045da31e17eafcbe67edc6ad382d51215b2fb` |
| `oracle-collect-only-20261210.txt` | `2d629e050d3f1630879ff6416cb1d3f6206b29ad6bb9cfc1a7125b5580e5e8f9` |
| `oracle-collect-only-stderr-20261210.txt` | `9d09dfe919a3f018edbc4932476045da31e17eafcbe67edc6ad382d51215b2fb` |
| `real-context-audit-result-20261210.json` | `1405f15d6b419ea09ffd8203fa608c968a36e51e2f8e4175462472b9c464d53e` |
| `synthetic-demo-audit-results-20261210.json` | `2cbcf62657cd79db38614c53f8aef688dab0e99b04c45865bf607d84c03c055d` |
| `debian-context-audit-result-20261210.json` | `36380da4cda4efe71aaf44eeab43f2e93f239d99aee65a5d9e25911dd74adb93` |

Audit-result semantics:

- **Real management context** (management.Dockerfile + allowlist dockerignore + real
  fixture inventory): `PASS_SCOPED`, code `build_context_audit_passed_scoped`, zero
  conflicts, zero unknowns. All fixture domains are excluded by the allowlist.
- **Synthetic demos** (clearly labeled synthetic inputs, mirroring frozen oracle cases):
  secret re-included by allowlist → `CONFLICT` (`fixture_secrets_in_build_context`);
  blocklist context with arbitrary fixture domain → `CONFLICT`/`UNKNOWN` (never OK);
  malformed inventory entry → `UNKNOWN` fail-closed.
- **Debian context** (Dockerfile.debian + root blocklist `.dockerignore`):
  `cmd_exec_form: OK` (L31 fix confirmed), but overall `UNKNOWN`
  (`insufficient_context_input`, `blocklist_coverage_unprovable_from_text`) — honest
  fail-closed output: text analysis cannot prove coverage of a blocklist context.

## Boundaries observed

- No files under `docker/`, `src/nexus/`, `nexus/` were created, edited, or deleted by
  this lane. No other-lane files touched or committed (including live working-tree
  changes from other lanes present during the slice, e.g. `src/nexus/management/server.py`).
- No commit, push, or merge performed; orchestrator is sole committer. All lane work
  remains uncommitted on the feature branch.
- No secret values echoed anywhere in this receipt or evidence. (`scripts/start_docker.sh`
  contains a literal credential-encryption key; it was never read into any evidence file.)
- Offline guard active in every run; zero blocked events; checker performs no network,
  subprocess, or daemon calls (pure text parsing, per `tests/test_docker_source_gaps.py`
  precedent).

## §4 HOLD items (all remain in force)

1. **Image-level `docker build`/`docker run` qualification: HOLD** — no image was built or
   run; all results are text-level, fixture-only.
2. **`run-runtime.sh` bash-execution: HOLD** — not executed.
3. **Live provisioning/deployment: HOLD** — no server access, no deployment.

## Residual risk

- The checker proves **text-level allowlist coverage only**. It cannot prove actual build
  behavior, image contents, or runtime isolation; those require the held image-level
  qualification.
- The glob-to-regex approximation implements the observed dockerignore pattern subset;
  exotic dockerignore syntax (escaped characters, nested negation interactions) is not
  covered by the frozen oracle's cases and could be mis-evaluated.
- The fixture inventory in the real-file test is a representative snapshot of user
  config/logs at repo root, not an exhaustive enumeration of every possible fixture path;
  novel fixture names not matching the snapshot are not screened.
- CMD/ENTRYPOINT parsing is line-based exec-form only; shell-form CMD would surface as an
  unparseable/absent body (fail-closed to UNKNOWN rather than analyzed).
- Blocklist contexts (e.g. root `.dockerignore` with Dockerfile.debian) correctly remain
  UNKNOWN; closing that requires either converting to allowlist form or image-level
  inspection under separate authority.
- Interim run (3 failed, 15 passed) has no retained verbatim artifact; it is disclosed
  here from the session record and superseded by the RED and GREEN runs above.
