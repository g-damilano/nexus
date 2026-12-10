# Legacy-path separation declaration receipt — S4 (2026-12-10)

Lane: BUILD lane L40, slice S4 "legacy-path separation declaration"
(per obligations map §3 item 4, gated on S1 `1702efa4`, S2 `3c2e52d4`,
S3 `a6009c08`). Not the committer; orchestrator is sole committer.
All deliverables below are untracked in the working tree; nothing was
staged, committed, pushed, stashed or checked out by this lane.

## Scope

A pure static declaration that the ordinary journey service stage uses the
management entrypoint only, that the legacy expert paths
(`scripts/start_docker.sh`, `docker/run-runtime.sh`) are expert-path-only,
and that the fixed credential-encryption key is excluded from packaging,
consistent with the S1 release-context audit contract. Static text/regex
parsing of docker/ and scripts/ files only. No Docker engine, systemd, live
host, VPN, deployment, bash execution of any script, or network operations.
No credentials, keys or secrets reproduced anywhere in this lane's files;
the fixed key is referenced only as a named placeholder.

## HEAD

- At dispatch start: `fbb0f5c7415bc6498f26bb9ee338aec915655cc8`
- Orchestrator moves during the lane (no conflict with lane files):
  `ca5da693` (L37 landed), `31c81aed` (L39 R4 landed).
- Current HEAD at lane end: `716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d`
  (re-verified immediately before this receipt was written).

## Deliverables and `git hash-object` values

| File | Git blob hash |
|---|---|
| `scripts/management_legacy_path_separation.py` | `61d0f921f6246122f7f7aa879fe54169651be7fe` |
| `tests/test_deployment_bootstrap_legacy_path_separation.py` | `1af840d16045b9ae351a83dafa7803517e7c064b` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/red-module-missing.txt` | `0591eef070bb1141a9b568d470a42d58cc155dbe` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/green-replay.txt` | `5e803baa304a0a6c904383fb3e1d79e37d193b00` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/green-replay-prefix-superseded.txt` | `d1adc1a06a28f54e610f54aedf7f6ca275519dce` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/sibling-s1-oracle.txt` | `4877d90b023040f32970421a406ff34a52a36349` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/sibling-s2-oracle.txt` | `e539f69ae863d4a4f649d2b403a876d1d0ef6446` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/sibling-s3-oracle.txt` | `a23a4571ced8184217639bc215f4c04684d28cbf` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/sibling-s3-set.txt` | `5110041129a865ce117c7bf24f09f000cc2d458e` |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/boundary-record.txt` | (sealed in-dir; hash recomputed at handoff) |
| `docs/web-control-centre/deployment-bootstrap-legacy-path-separation-receipt-20261210.md` | (this file; hash computable after write) |

All nine pre-receipt hashes were mechanically re-verified against the
working-tree files at lane end (every line matched `git hash-object`).

## Oracle discipline

- Frozen oracle written first: 23 tests, expectations fully pinned
  (fixture-driven plus read-only real-file qualification). Never weakened
  after freeze.
- Honest RED with the declaration module absent: exit code 2,
  `ModuleNotFoundError: No module named 'scripts.management_legacy_path_separation'`,
  `EXIT_CODE=2` as final line, in `red-module-missing.txt`.
- Implemented to GREEN. During implementation the module carried a
  SyntaxError (double-quoted regex); the fix was made in the
  implementation module only — the frozen oracle was never edited.
- The first post-fix green run's prefix was stale relative to a later
  module-only correction (trailing shell line-continuation backslash strip
  on captured credential-assignment RHS); that stale log was renamed
  (content untouched) to `green-replay-prefix-superseded.txt` and kept as a
  diagnostic record. It was never accepted as GREEN. The valid GREEN is
  `green-replay.txt`: 23 passed, exit 0, both guard lines present.

## Replay commands and results

Template (exact; no bare pytest at repo root):

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE path>
```

| Command target | Result | Exit |
|---|---|---|
| `tests/test_deployment_bootstrap_legacy_path_separation.py` (frozen oracle) | 23 passed | 0 |
| `tests/test_management_release_context_audit.py` (S1 sibling) | 19 passed | 0 |
| `tests/test_management_bootstrap_journey.py` (S2 sibling) | 41 passed | 0 |
| `tests/test_management_server_install_contract_check.py` (S3 sibling) | 8 passed | 0 |
| S3 sibling set (`test_linux_server_package.py` 28 + `test_management_packaging.py` 3 + `test_service_packaging_review.py` 7 + `test_service_packaging.py` 30) | 68 passed in 2.75s | 0 |

Guard lines confirmed present in every run:
`Packaged imports: <repo>/src/nexus; offline guard active`
(`Offline guard blocked events: []` in each).

## Declaration outcome (real repository, static only)

`declaration_from_repo('.')` → outcome `PASS_SCOPED`,
code `legacy_path_separation_declared_scoped`:

- **Ordinary service stage**: `docker/management.Dockerfile`,
  `docker/compose.management.yaml`, `docker/entrypoint.sh` — management
  entrypoint `["nexus-management", "--container-gateway"]`, container-gateway
  command confirmed, loopback-only publish, hardening (`10001:10001`,
  read-only, cap-drop-all, no-new-privileges), state volume
  `nexus-state:/var/lib/nexus`; `exec "$@"` exec-chain confirmed in
  `docker/entrypoint.sh`.
- **Legacy expert paths**: `scripts/start_docker.sh` (kind `expert_start`,
  interactive shell, build target `docker/Dockerfile.debian-bullseye`) and
  `docker/run-runtime.sh` (kind `runtime`, exec target
  `python -m nexus.runtime_service`) — both `role: legacy_expert_only`,
  `ordinary_stage_usage: false`, config/region entry guards present.
- **Credential shape audit**: all `NEXUS_CREDENTIAL_KEY` assignment RHS
  values in `scripts/start_docker.sh` are runtime shell expansions only
  (`NEXUS_CREDENTIAL_KEY` env var or `NEXUS_CREDENTIAL_FILE` secret file,
  with fail-fast when neither resolves; lines 13–27). Both findings masked;
  RHS values never stored or echoed. `credential_assignments_expansion_only`,
  `PASS_SCOPED`.
- **Gap naming**: S2's gap (d) (`legacy_path_separation_declaration`, stage
  `service`) is named with `closed: false`. S2's `evaluate_journey`
  `gap_closure_unauthorized` behaviour is respected: this declaration is a
  standalone artifact and makes no fixture closure claim.
- **Missing pieces**: empty.
- All authority flags hardcoded false: `deployment_authorized: false`,
  `live_operation_authorized: false`, `image_gate_qualified: false`,
  `bash_execution_performed: false`, `gap_closure_authorized: false`.

## Mission discrepancy (recorded)

The obligations map cited `docker/start_docker.sh`; that path never existed
in this repository. The real legacy expert launcher is
`scripts/start_docker.sh` (added `b3c1a385`). The declaration binds the real
path, and the discrepancy is carried in the declaration's `mission_note`.
The fixed key was remediated out of `scripts/start_docker.sh` at `63a5b67e`;
the declaration states the key is exposed, never reused, and not packaged,
verified structurally without ever printing the literal.

## Gates and limits

- L20 residual HOLD stands: docker/ scripts were never executed with bash,
  never modified; read-only structural parsing only.
- No deployment/live/ND-06/ND-03 image-gate claims. Consumer install is not
  claimed by this lane.
- Single-agent lane; no independent-agent review claimed.
- Declaration module has no subprocess/network use; banned-token surface is
  clean by construction and enforced by the frozen oracle and safe_pytest
  audit hooks.

## Evidence encoding

Evidence log files (`red-module-missing.txt`, `green-replay.txt`,
`green-replay-prefix-superseded.txt`, sibling logs) are UTF-16LE with BOM
(PowerShell 5.1 `Out-File` default); content verified intact via raw-byte
inspection. The `??????` rendering in some console output is an artifact, not
corruption. `boundary-record.txt` and this receipt are UTF-8.

## Boundary confirmation

Write boundary respected: only `scripts/management_legacy_path_separation.py`,
`tests/test_deployment_bootstrap_legacy_path_separation.py`,
`docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/`
and this receipt were created. docker/ scripts, landed S1–S3 modules and
oracles, L36/L37/L38/L39 files: untouched. Other lanes' untracked
working-tree files (`provider_settings_integration.py` copies,
`test_provider_settings_integration.py`, `test_provider_setup_http_integration.py`,
`.tmp-l36-red-full.txt`) were not touched or attributed to this lane.
No commit/push performed.