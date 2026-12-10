# Provider-settings integration receipt — slice R1 (2026-12-10)

Lane L38 (BUILD), branch `feature/web-control-centre-v01`, HEAD at sealed replay
`716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d` (moved during the slice from checkpoint `fbb0f5c7`;
see disclosures item 3). Scope: wire the qualified provider-setup state machine into the
Settings surface as fixture-verified source integration (mission R1), consuming the landed R2
semantics (`9eae1371`) via the read-only `ProviderSetup` API.

## Files changed by this lane

- `src/nexus/management/provider_settings_integration.py` — NEW integration module (owned).
- `nexus/management/provider_settings_integration.py` — NEW byte-identical mirror
  (blob `43283bc32e7a1e8b0687e8a9df8e48e0c5a22eca` on both paths; SHA256 identity verified,
  see evidence `mirror-hashes.txt`).
- `tests/test_provider_settings_integration.py` — NEW frozen oracle (10 functions / 13 nodes,
  blob `6716d0c32cb3e833cea157ce718e9ee4620eefcd`).
- `docs/web-control-centre/evidence/provider-settings-integration-20261210/` — NEW evidence
  (`run-log.md`, `red-transcript.md`, `mirror-hashes.txt`, `disclosures.md`).
- `docs/web-control-centre/provider-settings-integration-receipt-20261210.md` — this receipt.

Nothing else was touched. No commit/push by this lane (orchestrator is sole committer).
`src/nexus/management/provider_setup.py` and its mirror (blob `8af80116...` both paths, matching
the R2 record), `server.py` (blob `17bfda92...`), scripts, CURRENT-STATUS.md, sealed evidence,
and all other lanes' in-flight artifacts were left untouched (`git status` clean on all).

## Oracle-first sequence

1. **Oracle frozen first**: `tests/test_provider_settings_integration.py` written and compiled
   before any source change.
2. **Genuine RED** (transcript sealed in `red-transcript.md`): collection
   `ModuleNotFoundError: No module named 'nexus.management.provider_settings_integration'` at
   oracle line 14, **exit code 2**, guard lines present, imports resolved to `src/nexus`.
3. **Implementation** of the full frozen API in `src/nexus/management/provider_settings_integration.py`.
4. **Intermediate replay** (disclosed, superseded): 1 failed / 12 passed, exit 1 — sole failure
   `primary_action` pending-invariance at oracle line 152; fixed by row-deriving primary
   (disclosures item 2).
5. **Consolidated all-pass replay** at HEAD `716aacb4`: 9 files, 352 tests, all exit 0, offline
   guard `[]` in every run (run-log.md).

## Exported API (frozen contract)

`PHASE_LABELS`, `CONTINUE_GATES`, `UNCERTAIN_LABEL`, `DIRTY_LABEL`, `PENDING_LABEL`,
`UNKNOWN_LABEL`, `phase_label`, `continue_gate`, `action_flags`, `primary_action`,
`provider_decision`, `settings_decisions`, `map_error`, `ContinueBlocked`.

Gate semantics: `continue_gate` collects ALL failures in order `focus, enabled,
no_dirty_fields, no_pending_operation, sample_verified, proof_current` (exhaustive
`blocked_by`, not short-circuit); `proof_current` ≡ `row["can_complete"] is True`;
`CONTINUE_GATES` is exactly that six-name set. `map_error(ProviderSetupError)` maps
`provider_setup_changed` to `conflict: True` (409) with `outcome_unconfirmed: False`; any other
exception yields `outcome_unconfirmed: True` and never echoes exception text. Phase-label
precedence mirrors app.js 384–388 (uncertain > setup_hold > cleanup_hold > dirty > pending >
phase; unknown → `UNKNOWN_LABEL`). Action flags mirror app.js 389–392 (pending folds all three
non-cancel actions to False; cancel stays available while pending). `primary_action` is a
deliberate row-derived deviation from app.js 393's dirty-folding — disclosed in disclosures
item 2, anchored by oracle lines 60 and 152.

## Verification (R1 ledger obligations)

| Check | Result | Exit |
|---|---|---|
| NEW oracle replay (`test_provider_settings_integration.py`) | 13 passed | 0 |
| R2 landed oracle sibling replay (`test_provider_setup_obligations.py`) | 23 passed | 0 |
| `test_provider_setup.py` | 32 passed | 0 |
| Baseline population (5 files: 27+55+16+15+75) | 188 passed | 0 each |
| `test_management_service_control_http.py` | 96 passed | 0 |

All via `scripts/safe_pytest.py` with absolute paths; every run printed
`Packaged imports: <repo>/src/nexus; offline guard active` and `Offline guard blocked events: []`.
No bare root pytest was used. Orchestrator independent replay remains outstanding (not this lane).

## Constraints honored

- `provider_setup.py` read-only; no genuine gap blocked the slice (no STOP triggered).
- No held wheel build, no real verifier, no PIA catalogue/redistribution — H15/H16 HOLDs stand.
- No static/UI edits; no edits to L33/L37-owned files or other lanes' untracked artifacts
  (`.tmp-l36-red-full.txt`, deployment-bootstrap artifacts, `test_provider_setup_http_integration.py`
  untouched).
- Fixture-only: synthetic fixtures only, no network, no live provider, no credential literals
  beyond owned synthetic constants; all 13 oracle nodes pass `decision_json_asserts` (no
  USER/PASSWORD literals in JSON, no `*_encrypted` keys).
- No silent default/routing-scope/credential-persistence changes; no deployment, no live VPN,
  no merge, no main-branch contact.
- Single-agent lane; no independent-agent review claimed. Fixture evidence advances no HOLD gate.

## Disclosure pointer

Post-RED oracle edit (kwargs merge), the `primary_action` deviation from app.js 393, the HEAD
move, and the oracle node-count correction (10 functions / 13 nodes) are recorded in
`docs/web-control-centre/evidence/provider-settings-integration-20261210/disclosures.md`.
