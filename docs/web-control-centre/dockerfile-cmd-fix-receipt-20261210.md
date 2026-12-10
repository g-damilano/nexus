# Dockerfile CMD spec-gap fix — BUILD L31 receipt (2026-12-10)

Fixes L23b follow-up F1 (full-suite-replay-post-l22-20261209.md §10 item 1: commit the
Dockerfile CMD fix `CMD ["nexus-management"]` with its own receipt) — the BUILD half of
the disposition; this lane does not commit, the orchestrator integrates.

## Unit scope

- Lane: L31 (BUILD, oracle-first). No commit, no push, no merge — orchestrator is sole committer.
- Branch: `feature/web-control-centre-v01`.
- Pinned HEAD before: `e2ab3ca19b410fb4cac290f2dc1fcf5d5ac22157`.
- Pinned HEAD after: `e2ab3ca19b410fb4cac290f2dc1fcf5d5ac22157` (unchanged — no commits made).
- Worked in the MAIN worktree at `H:\nexus-wcc-v01`. No docker build/run, no bash execution
  of run-runtime.sh, no live VPN operations — out of authority. Oracle is structural/text-only.
- Interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe` (python 3.12.10, pytest 9.2.0),
  always via `scripts/safe_pytest.py` harness with explicit absolute test paths. Guard lines
  recorded in captures: `Packaged imports: <repo>/src/nexus; offline guard active` and
  `Offline guard blocked events: []`.

## The fix

`docker/Dockerfile.debian` line 57: `CMD ["pytest", "-q"]` → `CMD ["nexus-management"]`.
Nothing else changed. Verification:

- `git diff -- docker/Dockerfile.debian`: exactly one line changed (blob
  `8556a0c9a0b04b4b0710f50333fd4da2cba72987` → `6a4920ea6d04c67cf0f6b0041b475aa46fe59003`).
- Line endings preserved: pure CRLF, 57 CR / 57 LF bytes, 1857 bytes total.
- `docker/run-runtime.sh` untouched (no gap-2 edit per the L15 reconciliation ruling).
- Console-script target confirmed read-only: `pyproject.toml` line 45
  `nexus-management = "nexus.management.bootstrap:main"`.
- In-process import check: `nexus.management.bootstrap.main` resolves and is callable
  (`True`, EXITCODE=0). Text/import check only; the application was NOT started.
- No `src/nexus/` or `nexus/` change was needed — mirror obligation not triggered
  (docker/ only).

## Frozen-oracle node ids with before/after results

Oracle: `tests/test_docker_source_gaps.py` (FROZEN, never edited — `git status` shows it
unmodified).

BEFORE — default-CMD node only, against unmodified Dockerfile (RED, expected FAIL):

- `tests/test_docker_source_gaps.py::test_dockerfile_default_cmd_starts_management_application`
  → FAIL (`AssertionError: image default must not be pytest (spec gap 1)`), EXITCODE=1.

AFTER — ENTIRE oracle file re-run (GREEN, all nodes):

- `test_dockerfile_default_cmd_starts_management_application` → PASS
- `test_dockerfile_entrypoint_preserved` → PASS
- `test_dockerfile_build_knowledge_preserved` → PASS
- `test_dockerfile_keeps_pytest_reachable_via_test_extra` → PASS
- `test_run_script_shebang_and_strict_mode` → PASS
- `test_run_script_resolves_config_path_contract` → PASS
- `test_run_script_fails_closed_when_config_absent` → PASS
- `test_run_script_fails_closed_when_regions_dir_absent` → PASS
- `test_run_script_exports_and_runtime_exec_preserved` → PASS
- `test_run_script_bytes_are_lf_for_image_install` → PASS

Summary line (verbatim): `10 passed in 0.04s`, EXITCODE=0.

Commands (verbatim):

```
cmd /c "set PYTHONIOENCODING=utf-8&& J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin H:\nexus-wcc-v01\tests\test_docker_source_gaps.py::test_dockerfile_default_cmd_starts_management_application > ...before-default-cmd-node.txt 2>&1 ..."   (before, EXITCODE=1)
cmd /c "set PYTHONIOENCODING=utf-8&& J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin H:\nexus-wcc-v01\tests\test_docker_source_gaps.py > ...after-full-oracle.txt 2>&1 ..."   (after, EXITCODE=0)
J:\GitHub\nexus\.venv\Scripts\python.exe -B -c "import nexus.management.bootstrap; print(callable(nexus.management.bootstrap.main))"   (import check, True, EXITCODE=0)
```

Note: the pre-existing pytest-asyncio `asyncio_default_fixture_loop_scope` deprecation
warning appears in the captures; unrelated to this unit (also present in L15 runs).

## Evidence files

Directory: `docs/web-control-centre/evidence/dockerfile-cmd-fix-20261210/`

| File | SHA-256 | Bytes |
| --- | --- | --- |
| `before-default-cmd-node.txt` | `5709C35D65CCFE8E5FD3C8C6607FE424431A4F2450FEE8CE481D4C6E78A7214E` | 2258 |
| `after-full-oracle.txt` | `EB62F9047AC43ECEDCBA485E6C3A164B23C12DA783F816524836AFABCE4627DB` | 885 |
| `console-script-target-import-check.txt` | `DA554ACCE50EC93513B11D390D5F13DC1D8B193C2A62D5657C5518797C2FF5C5` | 21 |

## Boundaries observed

- EDITED (1 file): `docker/Dockerfile.debian` (single line 57 only).
- CREATED: evidence dir `docs/web-control-centre/evidence/dockerfile-cmd-fix-20261210/`
  (3 files above) and this receipt.
- NOT TOUCHED: `tests/test_docker_source_gaps.py` (frozen oracle); everything under
  `src/nexus/` and `nexus/` (no src change required); `scripts/management_release_context_audit.py`
  (L30); `scripts/management_bootstrap_journey.py` (L29); `src/nexus/management/provider_setup.py`
  (L28); `src/nexus/management/qualification_fence.py` / `server.py` (L19);
  `docs/web-control-centre/CURRENT-STATUS.md` (orchestrator); any sealed evidence file or
  acceptance register; `docker/run-runtime.sh`; `docker/entrypoint.sh`; other Dockerfiles.
  Untracked worktree files belonging to other lanes (`scripts/management_bootstrap_journey.py`,
  `tests/test_management_bootstrap_journey.py`, `tests/test_provider_setup_obligations.py`)
  were observed but not read into or modified.
- Concurrency: lane L30 audits `docker/Dockerfile.debian` read-only in parallel; pinned HEAD
  recorded above for timing reconciliation. No interaction with L30 files.

## Deviations

- First BEFORE capture attempt used PowerShell `Tee-Object`, which wrote the artifact as
  UTF-16 (unreadable as text) and mis-appended the exit-code line via cmd `%ERRORLEVEL%`
  expansion. The bad artifact was deleted and re-captured via `cmd /v:on` redirection with
  delayed expansion; the recorded `before-default-cmd-node.txt` is the clean re-run
  (1 failed, EXITCODE=1). No test content changed between attempts.

## Not checked / residual risk

- No image-level `docker build`/`docker run` was performed (out of authority): the new CMD's
  runtime behavior inside the container — entrypoint exec of `nexus-management` in the venv,
  bootstrap bind of loopback 8765, token issuance — is NOT executed or verified here. The
  import check is text-level only.
- `docker/entrypoint.sh` behavior under the new CMD is not executed; structural oracle only.
- Consumers that relied on the pytest default must now pass `pytest -q` explicitly
  (the test extra is still installed, so this works) — behavioral impact not re-qualified.
- No equivalent evidence is claimed for any HOLD gate (deployment/live, native-method,
  acceptance registers). This receipt closes only the L23b §10 item-1 BUILD scope: the
  source gap fix plus frozen-oracle RED→GREEN in-process evidence.
- All changes are uncommitted working-tree state on `e2ab3ca1`; orchestrator integrates.
