# Deployment-bootstrap native producer receipt — 2026-12-10 (lane L39, slice R4)

Status: **producer seam complete on feature branch; CONSUMER (actual install on a
host) REMAINS ON HOLD.** This receipt records a pure-source, fixture-tested
producer surface only. No host was touched, no systemd/Docker was invoked, no
credential or default was changed, and nothing was committed or pushed by this
lane (orchestrator is sole committer).

## Scope and obligations

- Ledger: `docs/web-control-centre/remaining-slice-ledger-20261209.md` §3/§5 —
  slice R4, "Deployment-bootstrap native package/systemd pure-source
  extension".
- Mission: build fixture-tested pure-source producers for (1) systemd unit /
  state generation, (2) uninstall / rollback transaction logic, (3)
  access-handoff projection. Consumers stay on HOLD; produce producers and
  oracles only.
- Deliverables (all NEW; write boundary respected):
  - `scripts/management_bootstrap_native_producer.py` — the R4 producer module.
  - `tests/test_deployment_bootstrap_native_producer.py` — the frozen oracle.
  - `docs/web-control-centre/evidence/deployment-bootstrap-native-20261210/` —
    replay driver, RED/GREEN transcripts, nodeids, sibling replay,
    environment, hash manifest, pre-implementation RED transcript.
  - This receipt: `docs/web-control-centre/deployment-bootstrap-native-receipt-20261210.md`.

## Boundary compliance

- `scripts/server-install-v1/` and
  `scripts/management_server_install_contract_check.py` +
  `tests/test_management_server_install_contract_check.py` (L33 IN FLIGHT):
  untouched, read-only. The producer module never reads them at runtime.
- `scripts/package_linux_server.py`: tracked but not imported, not run, not
  depended on by this lane.
- No `src/nexus` or `nexus/` edits — the **mirror obligation is not triggered**
  for this slice; `scripts/` carries no `nexus/` mirror.
- No `docker/` changes; no actual systemd/Docker invocation; no host mutation;
  no live VPN, credentials or defaults touched.
- No duplication: the ND-06 native transaction seam
  (`scripts/management_deployment_native_transaction.py`), the S1 release-context
  audit and the S2 bootstrap-journey seams are referenced by vocabulary only;
  `deployment_profile_contract` and S2 logic were not re-implemented. The
  resolver was not duplicated and L19's fence files were not touched.
- Service-asset semantics come from read-only inspection of
  `src/nexus/management/service_assets/` as fixture source only; the producer
  embeds fixed templates and never reads the asset tree at runtime.
- Synthetic fixtures only; no credential literals reproduced anywhere in this
  slice.

## Oracle decisions (frozen before implementation)

The oracle file `tests/test_deployment_bootstrap_native_producer.py` was
authored and frozen before any producer code existed. Exports frozen by the
oracle: `CONTRACT, FLAGS, HOST_QUALIFICATION, PRODUCED_PATHS, PROBE_ENABLED,
RELEASE_TOKEN, STATE_MANIFEST, UNINSTALL_STEPS, UNITS` and functions
`producer_contract, generate_unit_assets, evaluate_uninstall, evaluate_rollback,
project_access_handoff`.

Key decisions encoded in the oracle and honored by the implementation:

- `STATE_MANIFEST` is exactly `("/var/lib/nexus-management","0700"),
  ("/var/lib/nexus-probe","0700"), ("/var/log/nexus-probe","0700")`; unit file
  modes are all `0o644`; probe helper is never enabled (`PROBE_ENABLED = False`).
- Release tokens must match the bounded path-safe pattern `rYYYYMMDD-NN`;
  "", None, non-str, traversal, separators, hidden-dot, spaces and 64+ chars all
  fail closed with `invalid_release_token`.
- Uninstall: clean full-reversal steps for installed surfaces; nothing-installed
  is a clean no-op; malformed observations are BLOCKED `invalid_observation`;
  state ownership unconfirmed is BLOCKED; data removal is never authorized
  (`data_removal_unauthorized`).
- Rollback: ordered steps `("restore_previous_release","restart_management",
  "preserve_state_directory")`; missing/malformed observations yield UNKNOWN
  `rollback_observation_incomplete`; conflicts are declared, never resolved.
- Container targets are BLOCKED `container_target_not_native`; unconfirmed
  native targets are BLOCKED `native_target_unconfirmed`; unknown unit names and
  active-but-not-installed units are BLOCKED.
- Access handoff projects PENDING fixed data only; `gap_closure_unauthorized`
  whenever a caller claims the map §2 gap (c) is closed — a fixture can never
  close a gap. Gap (c) is enumerated OPEN with `closed: False`.
- `producer_contract(profile="LOCAL-DOCKER", invocation="ssh")` → BLOCKED
  `unsupported_profile_or_invocation`; only the declared native pairs
  (DIRECT-SERVER × direct/ssh) are CONTRACT_ONLY.
- Module hygiene asserted: no subprocess/socket/urllib/os/shutil attributes and
  no forbidden source strings.

## Method: oracle-first, genuine RED

1. Oracle authored and frozen; one post-RED cleanup edit removed a vacuous
   `assert ... or True` line (the module-absent RED condition is unchanged).
2. **Genuine RED captured BEFORE any implementation existed**, before the
   evidence directory was created: `ModuleNotFoundError: No module named
   'scripts.management_bootstrap_native_producer'`, harness-reported exit code
   1. Full transcript preserved at
   `docs/web-control-centre/evidence/deployment-bootstrap-native-20261210/oracle-red-before-implementation.txt`.
3. Implementation written against the frozen oracle only. The first fresh
   replay showed 2 genuine GREEN failures (a flag key containing the forbidden
   substring "credential", and "systemctl" inside a docstring); the module —
   not the frozen oracle — was corrected and the full replay re-run. The
   failures and correction are disclosed here rather than hidden.
4. Replay driver (evidence dir) withheld the module (hold-file rename) to
   re-capture RED against the final frozen oracle, then restored it and ran
   GREEN, node-id collection, environment, and the sibling replays. Observed
   actual values: driver-captured RED pytest exit = 2 (collection error);
   the manual pre-implementation harness run reported exit code 1. Both are
   recorded as actual observed values (S2's historical RED exit was 2, a
   collection error — same shape here).

## Results (fresh replay, all via safe_pytest harness)

Every run used the mandatory command pattern:

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE test path>
```

Guard lines verified present in every transcript:
`Packaged imports: <repo>/src/nexus; offline guard active` and
`Offline guard blocked events: []`.

| Run | File | Result |
|---|---|---|
| Oracle RED (driver hold-file capture) | `oracle-red.txt` | exit 2 (pytest collection error, module withheld; 1 error, both guard lines present) |
| Oracle GREEN | `oracle-green.txt` | exit 0 — **49 passed** |
| Oracle nodeids (collect-only) | `oracle-nodeids.txt` | exit 0 — 49 nodes |
| Sibling: `test_management_deployment_preflight.py` (49) | `sibling-replay.txt` | 0 |
| Sibling: `test_management_topology_preflight.py` (46) | `sibling-replay.txt` | 0 |
| Sibling: `test_management_deployment_lifecycle.py` (50) | `sibling-replay.txt` | 0 |
| S1 oracle: `test_management_release_context_audit.py` (19) | `sibling-replay.txt` | 0 |
| S2 oracle: `test_management_bootstrap_journey.py` (41) | `sibling-replay.txt` | 0 |
| Environment | `environment.txt` | python 3.12.10, pytest 9.2.0 |

Evidence sealed under `docs/web-control-centre/evidence/deployment-bootstrap-native-20261210/`;
sealed artifacts were not edited in place after sealing; `hash-manifest.txt`
records SHA-256 (lowercase) of all lane deliverables and evidence files.

## Claims and non-claims

- **Claimed:** pure-source producers exist and are oracle-verified on fixture
  inputs; oracle-first RED→GREEN proven; sibling seams green; boundary respected;
  offline guard active in every run.
- **NOT claimed:** any host qualification (every result declares
  `host_qualification: PENDING_AUTHORIZATION`); any equivalence between fixtures
  and real installs; any closure of map §2 gap (c) (projected OPEN, `closed:
  False`); any completion of the consumer journey (actual install stays on HOLD).
- **Review status:** single-agent (this lane). No independent-agent review is
  claimed.

## Execution-approach validation (bounded increment)

- Frontier action: implement the producer against the frozen oracle (single
  bounded slice, no broad redesign).
- Preflight: sibling seam names confirmed from the ledger; module-absent RED
  condition confirmed genuine; L33 in-flight assets identified and excluded.
- Atoms captured: RED transcript, GREEN transcript, nodeids, sibling replays,
  environment, hash manifest.
- Earliest cause on RED: absent module (import-time failure), not test defect.
- Critical/independent gates preserved: L33 IN FLIGHT untouched; consumer HOLD
  maintained; deployment/live and native-method holds untouched.
- Newly closed acceptance obligations: R4 producer seam (producers + oracle);
  gap (c) remains OPEN by design.
- No speculative infrastructure, no measured-efficiency claim.

## Blockers / holds

- Consumer HOLD (actual install on a host) remains — out of scope for this lane.
- Map §2 gap (c) remains OPEN; closure requires qualified host evidence, which
  this lane is not authorized to produce.
- No blockers encountered within this slice; L33 in-flight files were avoided
  entirely, so no seam was found entangled.

## Next step (for orchestrator)

Commit source/tests/receipt on the feature branch with exact remote readback,
and update the default-branch documentation index only. No merge to main.
