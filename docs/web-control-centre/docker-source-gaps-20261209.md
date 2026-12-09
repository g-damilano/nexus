# Docker source gaps — BUILD L15 receipt (2026-12-09)

## Unit scope

- Subunit: BUILD L15 (never commits/pushes; orchestrator integrates).
- Branch: `feature/web-control-centre-v01`. Pin at start: `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec`.
- Pin drift during the slice (recorded for custody): HEAD advanced to `022e744fff5e6384c05539b7ddf699d7c8f724a6` ("CURRENT-STATUS: L16 baseline equality CONFIRMED, L18 MIRROR-EQUAL, L17 pin-drift disposition") via intervening orchestrator-landed commits `da7eb3b8…`, `fe119ae24f4aea9a3f253619198f63707e47fef3` (L17), `50bc1c4ece17d927b84f82eb71e37724ba4a6386` (L18). Verified with `git diff eb9e7fda..HEAD -- docker/ tests/test_docker_source_gaps.py docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md`: EMPTY — none of the intervening commits touched `docker/`, the frozen oracle, or the deployment specification. This unit's RED/GREEN/regression evidence therefore remains valid against the current HEAD; the uncommitted working-tree changes below sit on top of `022e744f`.
- Worked in the MAIN worktree at `H:\nexus-wcc-v01`. No containers, images, builds, deployment, live ops or release actions.
- Owned paths written: `docker/Dockerfile.debian` (1-line edit), `tests/test_docker_source_gaps.py` (new), this receipt (new).
- `docker/run-runtime.sh` intentionally NOT modified (see reconciliation ruling below).

## Verbatim spec gap text (DEPLOYMENT-SPECIFICATION.md §2, lines 136–145)

| Source | Directly observed | Implication |
| --- | --- | --- |
| `docker/Dockerfile.debian` (`8556a0c9a0b04b4b0710f50333fd4da2cba72987`) | Installs OpenVPN and Python dependencies; copies checkout; defaults to pytest | Separate development/test image from a release image whose default entry point starts the management application. Reuse build knowledge. |
| `docker/run-runtime.sh` (`cc3a0e2ea5129fc6610c2aae175d565a74a1c02c`) | Exits if configured JSON or requested region directory is absent | Clean-volume initialization cannot use this path unchanged; keep its legacy behavior where required. |

Blob-hash verification before any change (`git ls-files -s`): Dockerfile.debian `8556a0c9a0b04b4b0710f50333fd4da2cba72987` mode 100644; run-runtime.sh `cc3a0e2ea5129fc6610c2aae175d565a74a1c02c` mode 100755 — both files unchanged since the spec was written, so §2 applies verbatim to current contents.

## Reconciliation against current behavior

### Gap (1): Dockerfile.debian defaulted to pytest — gap EXISTS, fixed

- Current tail of `docker/Dockerfile.debian`: `ENTRYPOINT ["/usr/local/bin/nexus-container-entrypoint"]` + `CMD ["pytest", "-q"]` (line 57). The image default ran the test suite, not the management application. Gap confirmed.
- Fix decision: `CMD ["nexus-management"]`, plain — NOT `["nexus-management", "--container-gateway"]`.
  - `docker/entrypoint.sh` execs `"$@"` inside `/opt/nexus-venv`, so CMD must be a console script from `pyproject.toml [project.scripts]` (line 45: `nexus-management = "nexus.management.bootstrap:main"`).
  - `src/nexus/management/bootstrap.py` `main()` (lines 257–331): plain `nexus-management` binds loopback 8765, works as root, defaults state dir to `NEXUS_STATE_DIR` or `~/.nexus-management`, prints a one-time token when unconfigured, and starts no VPN — correct default for this image.
  - The `--container-gateway` relay variant is rejected in this image: `src/nexus/management/container_transport.py` `require_container()` (lines 20–23) raises unless non-root Linux with `/.dockerenv`, and this Dockerfile runs as root (no `USER`; root is needed for OpenVPN). The gateway variant remains in the dedicated non-root `docker/management.Dockerfile` (`ENTRYPOINT ["nexus-management"]`, `CMD ["--container-gateway"]`) — untouched.
  - pytest stays reachable via explicit command override because the image still installs `'.[test]'` (line 43) — locked by a test.

### Gap (2): run-runtime.sh fail-closed exits — gap DOES NOT require a source change; behavior locked

- Ruling: NO edit to `docker/run-runtime.sh`. Reasons:
  1. The spec's "directly observed" column matches current bytes exactly: the script exits 1 with `[nexus-run-runtime] Configuration file not found: %s` when the configured JSON is absent (lines 8–11), and exits when a *requested* regions directory (`NEXUS_REGIONS_DIR` non-empty; default `""`) is absent (lines 15–21).
  2. The spec's implication column is a preservation directive — "keep its legacy behavior where required" — not a change request. Clean-volume initialization must use a different path (management bootstrap / deployment flow), not an edited `run-runtime.sh`.
  3. README.md (lines ~465–493) documents the `nexus-run-runtime` environment contract (`NEXUS_CONFIG`, `NEXUS_REGIONS_DIR=/data/regions`, `NEXUS_LOG_DIR`, `NEXUS_CREDENTIAL_KEY`); the fail-closed diagnostics are part of that contract.
- The frozen oracle now locks all of this behavior (fail-closed exits, exact diagnostics, env resolution, exports, final `exec python -m nexus.runtime_service "$CONFIG_PATH"`, LF bytes) so future edits cannot silently change it. In the RED run these reconciliation tests already passed against the unmodified script (9 passed / 1 failed — the failure being only the gap-1 CMD test), which is direct evidence the observed behavior matched the spec.

## Frozen oracle: tests/test_docker_source_gaps.py

New file, 10 tests:

- Gap (1): `test_dockerfile_default_cmd_starts_management_application` (CMD must start `nexus-management`, pytest must not be the default); `test_dockerfile_entrypoint_preserved`; `test_dockerfile_build_knowledge_preserved` (all build layers survive verbatim — spec's "reuse build knowledge"); `test_dockerfile_keeps_pytest_reachable_via_test_extra`.
- Gap (2) reconciliation locks: `test_run_script_shebang_and_strict_mode`; `test_run_script_resolves_config_path_contract`; `test_run_script_fails_closed_when_config_absent`; `test_run_script_fails_closed_when_regions_dir_absent`; `test_run_script_exports_and_runtime_exec_preserved`; `test_run_script_bytes_are_lf_for_image_install`.

**Structural-test caveat (explicit):** the mandated replay harness `scripts/safe_pytest.py` installs an audit guard that blocks `subprocess.Popen`, `os.system`, `os.posix_spawn` and network events (it returns nonzero if any blocked event occurs). Therefore `run-runtime.sh` was NOT executed under bash; the oracle verifies it by structural/text parsing only, in-process. This mirrors the precedent of `tests/test_start_docker_credential.py`, whose docstring documents the same limitation. No shell run was faked. (Two `bash.exe` binaries exist on this host — `C:\Windows\System32\bash.exe` and a WindowsApps stub — but neither may be invoked under the harness; behavioral execution is left to Docker-host qualification, which is out of this unit's authority.)

## RED evidence (verbatim, against unmodified files)

Command:

```
$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_docker_source_gaps.py
```

Result: `EXIT=1`

```
Packaged imports: <repo>/src/nexus; offline guard active
F.........                                                               [100%]
================================== FAILURES ===================================
__________ test_dockerfile_default_cmd_starts_management_application __________
...
>       assert cmd_args != '"pytest", "-q"', "image default must not be pytest (spec gap 1)"
E       AssertionError: image default must not be pytest (spec gap 1)
E       assert '"pytest", "-q"' != '"pytest", "-q"'

H:\nexus-wcc-v01\tests\test_docker_source_gaps.py:59: AssertionError
=========================== short test summary info ===========================
FAILED H:\nexus-wcc-v01\tests\test_docker_source_gaps.py::test_dockerfile_default_cmd_starts_management_application
1 failed, 9 passed in 0.08s
Offline guard blocked events: []
```

(A pre-existing environment warning about `asyncio_default_fixture_loop_scope` from pytest-asyncio also appears in every harness run; it is unrelated to this unit and was present in all three runs.)

Exactly one failure — the gap-1 CMD test. All nine other tests passed pre-change, including every gap-2 lock (reconciliation evidence) and every build-knowledge preservation test.

## Minimal diff

```
docker/Dockerfile.debian | 2 +-
1 file changed, 1 insertion(+), 1 deletion(-)

-CMD ["pytest", "-q"]
+CMD ["nexus-management"]
```

- `git status --porcelain docker/` after the edit shows only ` M docker/Dockerfile.debian`; `docker/run-runtime.sh` byte-identical.
- Line endings preserved: Dockerfile.debian remains pure CRLF (57 CR / 57 LF bytes after edit); run-runtime.sh remains pure LF (0 CR bytes), as required by `.gitattributes` (`*.sh text eol=lf`) and by the image installing it via `install -m 755` without `tr -d '\r'`.

## GREEN replay (verbatim)

Same harness command after the edit: `EXIT=0`

```
Packaged imports: <repo>/src/nexus; offline guard active
..........                                                               [100%]
10 passed in 0.06s
Offline guard blocked events: []
```

## Regression (verbatim)

```
$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_start_docker_credential.py tests/test_docker_qualification_runner.py tests/test_docker95_artifact_reader.py
```

`EXIT=0`

```
Packaged imports: <repo>/src/nexus; offline guard active
..............................                                           [100%]
30 passed in 0.32s
Offline guard blocked events: []
```

Guard lines recorded verbatim for all three runs: `Packaged imports: <repo>/src/nexus; offline guard active` and `Offline guard blocked events: []`.

## Not-touched list (with reasons)

- `docker/compose.management.yaml` — not owned by this unit; unchanged behavior expected.
- `docker/entrypoint.sh` — venv activation + `exec "$@"` already supports the new CMD; no change needed; not owned.
- `docker/Dockerfile.debian-bullseye`, `docker/Dockerfile.debian-openssl111` — separate target files outside this unit's scope; spec §2 records only `Dockerfile.debian`.
- `docker/management.Dockerfile` — read-only reference; it legitimately carries the `--container-gateway` CMD with its dedicated non-root user (where `require_container()` passes).
- `nexus_runtime.*.json` — configuration/state, out of scope.
- `scripts/start_docker.sh` — owned by landed L14; also contains a literal credential-encryption key which this receipt does not reproduce.
- `scripts/bootstrap.py` — pinned mirror; never rewritten.
- `docker/run-runtime.sh` — reconciliation ruling above: preserve legacy behavior per spec implication; behavior locked by tests instead of edited.
- Untracked evidence directories (`docs/web-control-centre/evidence/integration-campaign-20261209-v1/`, `docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/`, `docs/web-control-centre/mirror-equivalence-20261209-v1.md`) belong to other units; untouched.

## Residual risk / handoff notes

- The CMD change alters the default behavior of `docker/Dockerfile.debian`-built images from "run pytest" to "start nexus-management". Any consumer that relied on the pytest default must now pass `pytest -q` explicitly as the command. This is the spec's required direction; image-level qualification (actual `docker build`/`docker run`) remains out of this unit's authority and should be exercised by the DEP-IMG95-style qualification unit on a Docker host.
- `run-runtime.sh` behavioral (bash) execution was never possible under the mandated harness; structural locks only. A host-level qualification run remains advisable before any deployment acceptance.
- All work is uncommitted on the feature branch, per BUILD subunit rules; orchestrator integrates.
