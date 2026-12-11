# L75 receipt — topology oracle hardening (2026-12-11)

Lane L75 (BUILD). Bounded tests-only slice converting the L71 independent review's
advisory findings into permanent oracles for the ND-05 topology preflight module.
Orchestrator is the sole committer: **no commits, no pushes** by this lane. No docker,
no app runs, no module edits.

## 1. Pin and custody

- **Lane HEAD pinned at start:** `8c4176e5fb78cc18bb118fcc73f643974c979815`
  (branch `feature/web-control-centre-v01`; `git rev-parse HEAD` verified).
- **Source advisory:** `docs/web-control-centre/independent-review-l71-receipt-20261211.md`
  (landed at `8c4176e5`), reviewing commit `4b50f056`. All three advisory items were
  re-verified against the working tree at this pin **before** any edit; every claim
  matched (see evidence `observed-behavior-l75.md`). Nothing required a STOP.
- **Module blob identity:** `scripts/management_topology_preflight.py` =
  `d222271499feb84f7ca225eed410a7a890816416` (git hash-object), byte-identical to the
  id L71 recorded at `4b50f056` and to the committed blob at `8c4176e5`.
- **Post-edit test blob:** `tests/test_management_topology_preflight.py` =
  `ecf410df29675612e71eecbeacfa3a8bae5b6ee6`.

## 2. Behaviors pinned by the new oracles (stated precisely)

1. **Contradictory-declaration fail-closed rule, second case** (L71 finding 1 —
   previously proven by a single mutation at test line ~320): module lines 221–223
   return `(UNKNOWN, None)` when `dns_server_present=False` and `port53_occupants` is
   non-empty, **before** the `publishes` conflict branch. New test
   `test_contradictory_dns_declaration_with_multiple_occupants_fails_closed` uses a
   different shape: two occupants with mixed `dns_owner` (True and False) plus
   `nexus_publishes_dns=True`. Asserts outcome `UNKNOWN`, code
   `insufficient_observation`, `domains["dns_ownership"] == "UNKNOWN"`,
   `dns_ownership` in `unknown_domains`, **no `conflicts` key** (fail-closed precedes
   conflict detection), and all six read-only flags False. If the contradiction rule
   were deleted, this case yields CONFLICT `port_53_occupied_by_existing_listener` —
   the test is discriminating, not tautological, and proves the rule is not
   single-case-specific (occupant count 2, mixed ownership, publication declared).
2. **Module import-set oracle** (L71 finding 2 — previously review-verified only):
   observed at the pin, the module's sole import is `import ipaddress` (line 16); no
   relative or function-level imports; no I/O imports. New test
   `test_module_imports_are_pinned_to_the_approved_stdlib_set` statically AST-scans
   the module source via `module.__file__` and asserts the imported top-level module
   set is **exactly** `{"ipaddress"}`, rejecting relative imports. Any future added
   import fails the test unless the pin is deliberately updated.
3. **Cosmetic item 3 (included — trivial):** `read_only_flags(result)` appended as a
   single line to `test_diagnostic_vocabulary_is_closed_and_covers_every_conflict_code`
   (the only new test that omitted it). No parametrization structure touched.

All new tests live in a clearly-labelled appended section (lines 386–438 of the test
file) citing the L71 receipt findings in comments.

## 3. Test results (exact harness, never bare pytest)

Harness: `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <file>`

| Run | File | Result | Guard lines |
|---|---|---|---|
| Primary | `tests/test_management_topology_preflight.py` | **76 passed**, 0 failed, exit clean (74 pre-existing + 2 new; reconciliation: 46 baseline + 28 ND-05 + 2 L75) | `Packaged imports: <repo>/src/nexus; offline guard active` and `Offline guard blocked events: []` — both verbatim |
| Adjacent regression | `tests/test_management_deployment_preflight.py` | **49 passed**, 0 failed, exit clean (as expected) | both guard lines verbatim |

No collection noise on the adjacent file: L72's in-flight file is
`tests/test_management_deployment_transaction.py`, which is a different file and was
not run or edited by this lane. (The pytest-asyncio `asyncio_default_fixture_loop_scope`
deprecation warning is environmental and pre-existing.)

## 4. Module-unmodified confirmation

- `git status --porcelain` shows **no** entry for `scripts/management_topology_preflight.py`.
- `git diff --stat -- scripts/management_topology_preflight.py` is empty.
- `git hash-object scripts/management_topology_preflight.py` =
  `d222271499feb84f7ca225eed410a7a890816416`, identical pre- and post-edit and to the
  committed blob at the pin.

## 5. Boundary confirmation

Written/modified by this lane, exactly:
- `tests/test_management_topology_preflight.py` (modified — appended L75 section + one-line cosmetic addition)
- `docs/web-control-centre/topology-oracle-hardening-l75-receipt-20261211.md` (this receipt)
- `docs/web-control-centre/evidence/topology-oracle-hardening-l75-20261211/` (diff patch, test-output capture with guard lines, observed-behavior note)

Untouched: module files, receipt files, `CURRENT-STATUS.md`, ledger,
`UX-ACCEPTANCE-REGISTER-v1.json`, L72's `tests/test_management_deployment_transaction.py`,
L74's `tests/test_management_no_login_posture.py`, all other lanes' evidence dirs
(L69, L45c, L72, L74 — all observed in flight, none read-modified or written).
**Mirror parity: N/A** — changes are tests-only; `src/nexus` and the historical
`nexus/` mirror are untouched and require no parity action.

## 6. Credential scan

Full appended test section and all three evidence files scanned for
credential-shaped literals (password/secret/token/api key/private key/credential/Bearer):
**zero hits in anything written by this lane.** The pre-existing intentional
`PRIVATE_TOKEN` test canaries (baseline lines 82–343, unchanged) are the only
credential-shaped tokens in the test file and remain assertions that the token does
NOT propagate. No credential literals written.

## 7. Non-claims

- **No H5/H14 closure** is implied or claimed; real DNS/traffic qualification and
  live Pi-hole interoperability remain authority-gated and unqualified.
- **Fixtures-only stance unchanged:** the module still never inspects a host, runs a
  process, opens a socket or mutates anything; the new oracles test declaration
  evaluation and static source only.
- **Register untouched:** `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md` and
  the ledger are unmodified by this lane; no acceptance is claimed by inference.
- **No claim of Pi-hole/DNS interop acceptance** — coexistence vocabulary remains
  fixture-qualified modelling only.
- Single-agent slice; independent review of these oracles was not performed here and
  is not claimed. Verdicts apply to pin `8c4176e5` working tree only.
- No commits or pushes were made; the orchestrator remains sole committer.

## 8. Evidence directory

`docs/web-control-centre/evidence/topology-oracle-hardening-l75-20261211/`:
- `test-diff-l75.patch` — verbatim `git diff` of the test file (pre- vs post-edit blob ids in the patch header)
- `test-output-l75.txt` — both suite runs captured verbatim with guard lines, count reconciliation, module-unmodified verification
- `observed-behavior-l75.md` — pre-edit verification of all three L71 advisory claims with line citations, and what was pinned
