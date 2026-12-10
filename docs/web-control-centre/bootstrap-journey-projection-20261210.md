# Bootstrap journey projection fixture seam (slice S2) — receipt 2026-12-10

Receipt NEXUS-S2-BOOTSTRAP-JOURNEY-PROJECTION-20261210-01. Branch
feature/web-control-centre-v01. Slice worked oracle-first on an uncommitted
working tree; current HEAD 75439153 at receipt completion (intervening landings
during the slice window are other-lane work — L28 provider-setup obligations,
L31 Dockerfile CMD fix, L32 memo erratum — none touching this slice's files;
sibling replay below was re-run against this exact tree). Slice output
uncommitted; the orchestrator is the sole committer and commits only after
independent review. No independent-review claim is made by this receipt.

Scope: slice S2 of
deployment-bootstrap-obligations-map-20261209.md §3 item 2 (lane L29): one
bounded development slice — a pure, fixture-verifiable bootstrap journey
projection composing existing install→first-access→browser→service evidence
declarations into ONE ordered projection with explicit missing-piece output
naming the four §2 gaps. Fixture-only; no new production behavior, no new auth
semantics, no flag flips. No acceptance is inferred by this receipt.

## Outcome

**Completed, fixture-only.** `scripts/management_bootstrap_journey.py` (contract
`nexus.bootstrap-journey/1`) composes existing landed declarations into one
ordered journey over fixed stage vocabulary `("install", "first_access",
"browser", "service")`. Public API: `journey_contract(profile, invocation)`
(declares the projection; mirrors the lifecycle seam's CONTRACT_ONLY shape) and
`evaluate_journey(observed, profile, invocation)` (fail-closed composition over
fixture observations). The projection never qualifies a host
(`HOST_QUALIFICATION = "not_host_qualified"`); all seven authority flags
(`FLAGS`, inherited vocabulary from the lifecycle seam) are hardcoded False in
every result; PENDING_AUTHORIZATION semantics are preserved. The four §2 gaps
are enumerated as OPEN fixed data and can never be closed — a fixture claiming
closure is rejected (`BLOCKED gap_closure_unauthorized`), and serialized output
never contains a closed gap. Caller-supplied values are never echoed; unknown
stage keys, malformed observations and evidence mismatches all fail closed.

## Oracle-first sequence (METHOD)

1. **Freeze oracle first**: `tests/test_management_bootstrap_journey.py` —
   18 test functions / 41 nodes — written before the module existed.
2. **RED captured**: with the module withheld, the oracle fails with
   `ModuleNotFoundError: No module named 'scripts.management_bootstrap_journey'`
   — exit 2, 1 collection error, offline guard active and empty.
3. **Implement minimally**: module written to satisfy the frozen oracle only;
   no oracle edits driven by implementation.
4. **GREEN**: 41 passed, exit 0, guard empty.

**Disclosure — post-freeze oracle fix.** The frozen oracle contained a latent
parametrize collection bug (3-tuple PAIRS unpacked against 2 parameter names),
masked during the initial RED by the import error. It was fixed mechanically to
`[(p, i) for p, i, _ in PAIRS]` (and the `PAIRS[:1]` equivalents); assertions
were unchanged. RED was then RE-CAPTURED against the final oracle using the
same module-withholding procedure, so the recorded RED transcript corresponds
to the final frozen oracle. Additionally, earlier PowerShell-redirected
transcripts were discarded and re-captured with clean UTF-8 encoding; all
recorded transcripts are the driver-captured final set.

## Oracle population

41 collected nodes across 18 functions (full node-id list in
`oracle-nodeids.txt`):

| Test function | Nodes |
| --- | --- |
| `test_journey_contract_declares_ordered_stages_without_authority` | 3 |
| `test_each_stage_references_existing_landed_declarations` | 3 |
| `test_unknown_pairs_are_rejected_without_escalation` | 4 |
| `test_missing_pieces_name_all_four_gaps_and_claim_no_closure` | 1 |
| `test_missing_piece_enumeration_is_independent_of_evaluation` | 1 |
| `test_consistent_fixture_composes_without_authority` | 1 |
| `test_evaluate_rejects_unsupported_pairs_fail_closed` | 3 |
| `test_evaluate_rejects_malformed_input` | 6 |
| `test_evaluate_fails_closed_on_unknown_stage` | 1 |
| `test_evaluate_fails_closed_on_missing_stage` | 4 |
| `test_evidence_must_match_landed_declarations_exactly` | 4 |
| `test_malformed_evidence_is_rejected` | 4 |
| `test_fixture_cannot_claim_a_gap_closed` | 1 |
| `test_stage_entries_must_be_dicts` | 1 |
| `test_observed_values_are_never_echoed` | 1 |
| `test_hostile_stage_key_is_rejected_without_echo` | 1 |
| `test_journey_contract_matches_lifecycle_composition` | 1 |
| `test_module_exposes_no_host_or_process_surface` | 1 |

Fixture pairs: `(LOCAL-DOCKER, local, local_docker)`,
`(DIRECT-SERVER, direct, native_systemd)`, `(DIRECT-SERVER, ssh, native_systemd)`
— all resolved through the canonical `deployment_profile_contract` resolver;
unsupported pairs (e.g. `SERVER-DOCKER`) fail closed without escalation.

## Composition guarantee — existing declarations only

Per-stage evidence references name only landed declarations and receipts
(no new evidence is invented, and nothing is re-qualified):

- **install**: `management_deployment_preflight`, `management_deployment_lifecycle`,
  PASS_SCOPED rows DEP-CHECK / DEP-ART / DEP-IMG95 / DEP-START95.
- **first_access**: PASS_SCOPED rows FA-CHECK / FA-ISSUE95 / FA-BOOT / GUI95,
  bound to `src/nexus/management/bootstrap.py` (referenced, not modified).
- **browser**: `management_local_journey`, `management_status_projection`.
- **service**: `management_deployment_lifecycle`, `docker/entrypoint.sh`,
  `docker/compose.management.yaml` (existence verified; files untouched).

The module imports only `scripts.management_deployment_preflight` (the
canonical resolver) and stdlib; `journey_contract`'s outcome/code
(`CONTRACT_ONLY` / `explicit_profile_resolved`) matches the lifecycle seam's
composition for all three fixture pairs, enforced by oracle drift check.

## Gap enumeration — four §2 pieces, all OPEN

`MISSING_PIECES` is the only missing-piece source; every entry hardcodes
`closed: False`, and the projection claims no closure:

| Gap | Name | Stage |
| --- | --- | --- |
| (a) | `release_build_context_allowlist_audit` | install |
| (b) | `ordinary_install_procedure_composition` | install |
| (c) | `install_to_first_access_handoff_projection` | first_access |
| (d) | `legacy_path_separation_declaration` | service |

This slice organizes the existing PASS_SCOPED rows into one ordered journey and
names the gaps; it closes none of them and resolves no live risk by itself.
Gap closure remains with the separately scoped work (S1 build-context audit,
S3 server-install contract, S4 legacy-path separation) and future authority.

## Sibling replay (zero contract drift)

Re-run deterministically by `replay_driver.py` against the working tree at
HEAD 75439153 (after L28/L31/L32 landed); every run wrapped by
`scripts/safe_pytest.py`, guard active and empty (`Offline guard blocked
events: []`), all exit 0:

| Sibling test file | Passed | Exit |
| --- | --- | --- |
| `tests/test_management_deployment_preflight.py` | 49 | 0 |
| `tests/test_management_topology_preflight.py` | 46 | 0 |
| `tests/test_management_deployment_lifecycle.py` | 50 | 0 |
| `tests/test_management_local_journey.py` | 30 | 0 |
| `tests/test_management_status_projection.py` | 31 | 0 |
| `tests/test_management_deployment_native_transaction.py` | 44 | 0 |

Total 250 passed. The status-projection lane's combined population (31 + 44 =
75) matches its ND-08 receipt. Verification command pattern:
`$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P
scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <absolute test
path>` (python 3.12.10, pytest 9.2.0 — `environment.txt`).

## Boundary and owned paths

Owned (new, this lane): `scripts/management_bootstrap_journey.py`,
`tests/test_management_bootstrap_journey.py`,
`docs/web-control-centre/evidence/bootstrap-journey-20261210/`, this receipt.
`scripts/` is not mirrored. Untouched (read-only inputs): obligations map §0/§2/§3,
DEPLOYMENT-SPECIFICATION.md §0, DEVELOPMENT-UNITS.md, docker95-artifact-v1.md,
CURRENT-STATUS.md (row grounding only), `scripts/management_deployment_preflight.py`,
`scripts/management_deployment_lifecycle.py`, `scripts/management_local_journey.py`,
`scripts/management_status_projection.py`, `scripts/safe_pytest.py`,
`src/nexus/management/bootstrap.py`, `docker/entrypoint.sh`,
`docker/compose.management.yaml`. Never touched: `src/nexus/` and `nexus/`
mirrors, server.py, qualification_fence.py, provider_setup.py,
UX-ACCEPTANCE-REGISTER-v1.json, sealed evidence, existing tests, `docker/`
beyond read-only existence checks, `run-runtime.sh`, `start_docker.sh` (its
exposed literal key is never repeated, reused or packaged).

Working tree at final verification: only this lane's untracked outputs plus
another lane's in-flight untracked files (`scripts/management_release_context_audit.py`,
`tests/test_management_release_context_audit.py` — L30 S1 refill), preserved
as found. No git commit/stage/push, no worktree/checkout/stash by this lane.
No live VPN operation, deployment, privileged operation or network call
(offline guard active throughout).

## Evidence

`docs/web-control-centre/evidence/bootstrap-journey-20261210/`:

- `environment.txt` — interpreter/pytest versions, exit 0.
- `oracle-nodeids.txt` — 41 collected node ids at default verbosity, exit 0.
- `oracle-red.txt` — final-oracle RED with module withheld: exit 2, 1 collection
  error, guard empty.
- `oracle-green.txt` — 41 passed, exit 0, guard empty.
- `sibling-replay.txt` — six sibling replays with per-file exit codes, all 0.
- `replay_driver.py` — deterministic re-capture driver (module withheld via
  rename/restore in `finally`; regenerates the transcripts above).
- `hash-manifest.txt` — SHA-256 for lane deliverables and evidence files.

## Residual gates and holds (never equated with this receipt)

- The four §2 gaps remain OPEN (enumerated above); S1/S3/S4 and future
  authority decide closure.
- Live server provisioning / direct-SSH native install remains on HOLD per the
  ND-06 gate; no fixture or Windows-local evidence substitutes.
- Bash execution of `run-runtime.sh` remains HOLD (L20 residual); its legacy
  behavior is preserved for expert use only (gap (d) still open).
- Installed admin-password candidate and browser handoff HOLD preserved per the
  correction receipt; the local no-login profile remains a target, not a switch
  (ND-01) — no auth semantics were added or changed.
- No method certification, no human acceptance, no visual or functional
  acceptance by inference; deployment/live holds remain separate.