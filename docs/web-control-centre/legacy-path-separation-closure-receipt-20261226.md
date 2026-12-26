# Legacy-path separation closure receipt — journey gap (d), rec-0011 basis (2026-12-26)

Receipt ID: NEXUS-REC-GAPD-20261226. Slice: declaration-data-only closure of
journey gap (d) `legacy_path_separation_declaration` under the recorded
product-owner approval rec-0011. Status: implementation evidence; the
separate architect acceptance required by rec-0011 `acceptance_check` is
PENDING. No green claim is made (see §4).

## 1. Scope, base and authority

- Base HEAD: `532f2b74f322f339347007f299c8f6be9ca8c726`, branch
  `feature/web-control-centre-v01`. This receipt is precommit evidence for
  the six-file feature-branch commit (two scripts, two tests, this receipt,
  the CURRENT-STATUS count-153 entry). The commit lands on the feature
  branch only: no main, no merge, no deployment, no live-server contact.
- Exchange authority (shared Product-Exchange `nexus/PROJECT_EXCHANGE.yaml`,
  `exchange_revision: 10`, verified read-only before any edit):
  - rec-0011 — type decision, state **approved**, `spec_revision` pinned to
    the base HEAD; records the per-gap product-owner decision to close gap
    (d). The recorded answer text is held only in the private exchange; this
    receipt carries decision IDs and a neutral summary only.
  - rec-0012 — type handoff, state **offered**, same pin; dispatches this
    bounded declaration-only closure slice (flip row (d), keep the legacy
    separation declaration consistent, preserve fail-closed and
    `bash_execution_performed` false, oracle-first tests, receipt plus
    CURRENT-STATUS entry, feature-branch commit). Out of its scope:
    pre-existing dirty entries, main merges, deployment, live servers, bash
    execution of legacy scripts, runtime behavior changes.
- Journey state after this slice: rows (a)
  `release_build_context_allowlist_audit` and (b)
  `ordinary_install_procedure_composition` stay OPEN fixed data; row (c)
  `install_to_first_access_handoff_projection` is UNCHANGED (closed solely
  under rec-0008); row (d) is closed solely under rec-0011. Journey
  completion remains unclaimed until rows (a) and (b) also close.

## 2. Changes (declaration data only)

- `scripts/management_bootstrap_journey.py`: MISSING_PIECES row (d) flipped
  to `"closed": True, "closure_authority": "rec-0011"`; module docstring,
  enumeration comment and `journey_contract` docstring updated to match.
  `evaluate_journey`, FLAGS, STAGE_EVIDENCE, HOST_QUALIFICATION and rows
  (a)/(b)/(c) are byte-identical to the base HEAD.
- `scripts/management_legacy_path_separation.py`: `GAP_D` flipped to
  `"closed": True, "closure_authority": "rec-0011"`; module docstring,
  GAP_D comment and `declare_legacy_path_separation` docstring updated.
  All classifiers, FLAGS, credential-shape audit and fail-closed logic are
  unchanged. The declaration still claims no closure authority itself.
- `tests/test_management_bootstrap_journey.py`: obsolete (d)-open pins
  updated to the exact fixed states ((a)/(b) open with no closure authority;
  (c) rec-0008; (d) rec-0011) and comments updated; checks strengthened
  (exactly-two-closed-rows pin; serialized `"closed": true` count 1 -> 2;
  fixed-data loop extended to (d)); every case retained, none weakened.
- `tests/test_management_gap_d_closure.py`: new oracle-first suite (10
  tests) from the RED slice, retained unchanged.
- `tests/test_deployment_bootstrap_legacy_path_separation.py`: FROZEN, kept
  byte-identical (working blob `1af840d16045b9ae351a83dafa7803517e7c064b`
  equals the HEAD blob). No test workarounds were applied anywhere.

## 3. Baseline and test evidence

- Interpreter: Python 3.12.10 (system install, resolved via the `py -3.12`
  launcher; the repo `.venv` is absent). All runs from the repository root
  through `scripts/safe_pytest.py`; commands recorded with relative paths:
  - Baseline (before any edit):
    `python scripts/safe_pytest.py -q tests/test_deployment_bootstrap_legacy_path_separation.py tests/test_management_bootstrap_journey.py`
    -> 71 passed, exit 0, `Offline guard blocked events: []`.
  - Corrected RED (oracle-first, against unchanged scripts):
    `python scripts/safe_pytest.py -q tests/test_management_gap_d_closure.py`
    -> 8 failed / 2 passed of 10, exit 1, `Offline guard blocked events: []`.
    All 8 failures carried only the intended open-(d) reasons. Correction
    note: the first RED draft had 2 tests fail for the wrong reason
    (`KeyError: 'launch_authorized'`, conflating the journey FLAGS set with
    the declaration FLAGS set); fixed by importing both flag sets separately
    (`JOURNEY_FLAGS` / `DECLARATION_FLAGS`) before the flip.
  - Combined post-flip run:
    `python scripts/safe_pytest.py -q tests/test_deployment_bootstrap_legacy_path_separation.py tests/test_management_gap_d_closure.py tests/test_management_bootstrap_journey.py`
    -> 81 collected, 78 passed, 3 failed, exit 1.
    `Packaged imports: <repo>/src/nexus; offline guard active`;
    `Offline guard blocked events: []`.
    The captured output retains the `short test summary info` block with the
    three exact FAILED node lines (§4); the final count line was not present
    in the capture, so counts are derived from the progress markers
    (72 + 9 test results, 3 of them F).
- Per-file breakdown of the combined run: frozen legacy suite 20/23;
  `tests/test_management_gap_d_closure.py` 10/10 passed;
  `tests/test_management_bootstrap_journey.py` 48/48 passed.

## 4. Frozen-oracle failures (expected; pending disposition)

All three failures are in the byte-frozen
`tests/test_deployment_bootstrap_legacy_path_separation.py` and pin the
obsolete open-(d) state that rec-0011 supersedes:

1. `::test_contract_identity_and_vocabulary` — lines 139-144 pin
   `GAP_D == {"gap": "(d)", "name": "legacy_path_separation_declaration",
   "stage": "service", "closed": False}`; GAP_D now carries
   `closed: True` plus `closure_authority: "rec-0011"`.
2. `::test_gap_d_matches_s2_open_missing_piece` — line 177 asserts
   `s2_gap["closed"] is False`; now True. (Line 176 `s2_gap == GAP_D` still
   passes: both mirrors moved together.)
3. `::test_declaration_fixture_pass_scoped_with_gap_open` — line 293 asserts
   `result["gap"]["closed"] is False`; now True. (Line 292
   `result["gap"] == GAP_D` passes.)

Disposition requires separate authorization (a frozen-file update or an
architect ruling); none was applied in this slice.

## 5. Fail-closed and authority invariants (verified, unchanged)

- `evaluate_journey` refuses every fixture closure claim at every stage with
  BLOCKED `gap_closure_unauthorized`, including service-stage claims
  pointing at row (d); forged closure-authority canaries are never echoed;
  the fixed enumeration is never altered by a claim.
- Every declaration FLAGS entry (`deployment_authorized`,
  `live_operation_authorized`, `image_gate_qualified`,
  `bash_execution_performed`, `gap_closure_authorized`) and every journey
  FLAGS entry stays hardcoded False; `declaration_from_repo` on the real
  repository remains PASS_SCOPED / `legacy_path_separation_declared_scoped`
  with all flags false.
- Static-only: pure text parsing and read-only repo file reads; no docker,
  no shell script executed with bash, no host inspection, no socket or
  subprocess (offline guard active with 0 blocked events on every run).
- L20 residual HOLD unchanged: bash execution of the legacy expert scripts
  is not authorized and was not performed.
- Native method authority (CALR/CALR_ROUTE, RVR-CALR, INTERPRET, KICE, AKSA,
  DoE, INCREMENTAL) was not recovered in this slice; G00/G17 holds stand.
  The pinned orchestration methodology source was hash-verified only
  (SHA-256 `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`,
  matching the prior receipt; a flat copy, not a pinned-commit checkout).

## 6. Byte evidence (working tree, SHA-256 / size)

| File | Size (bytes) | SHA-256 | Working blob vs HEAD |
|---|---|---|---|
| `scripts/management_bootstrap_journey.py` | 6963 | `778ab950c009261c9fafef5218214e3ea7f7b1819a269156017cb84f3138188c` | modified (`ed8d20a5...` -> `f7f14209...`) |
| `scripts/management_legacy_path_separation.py` | 22476 | `eb0fc3cee7f862bf7bab6adee4088b5c332c3a5a558f0f4e78e66344ac3e0104` | modified (`61d0f921...` -> `292b0f38...`) |
| `tests/test_management_bootstrap_journey.py` | 14046 | `6fc6418522fe8f6bde5a54921eb10054146d557af71854f6bc44d331d2604c4f` | modified (`b48534c7...` -> `8140c3cd...`) |
| `tests/test_management_gap_d_closure.py` | 7932 | `49c2d47bbd3dfe44dbed6f68c7c5293843d479a7cbb5f16fd2cc5b5fce6c0c09` | new, untracked |
| `tests/test_deployment_bootstrap_legacy_path_separation.py` (frozen) | 15732 | `45c3523beb6363ade803997cb8d2e21d12e066fafeead9fa20572252847ed760` | byte-identical (`1af840d1...` == `1af840d1...`) |
| `scripts/safe_pytest.py` | 9182 | `4a462e0191526b0be9068dfa73562ce5f3198a2289ad8f65aab70360585284ad` | unchanged |

## 7. Custody

- This receipt lands as the reviewed six-file feature-branch evidence
  checkpoint (per user instruction; a checkpoint is evidence, not
  acceptance): the two scripts, the two test files, this receipt and the
  CURRENT-STATUS count-153 entry. No exchange edit, no other docs, no
  unrelated writes.
- The three frozen-oracle conflicts (§4) remain pending separate
  disposition; the commit message records them and claims no acceptance.
- The 28 pre-existing unrelated dirty entries, any stash, and the frozen
  suite remain untouched; no bypasses of any kind.
- `git diff --check` clean at slice time (line-ending warnings only, from
  pre-existing LF/CRLF mix).
- H13 honored: no credentials, private source, raw conversation evidence,
  personal paths or private data in this receipt or in any slice artifact.