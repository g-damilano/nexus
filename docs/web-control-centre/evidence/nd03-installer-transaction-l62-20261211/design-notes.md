# Design notes — ND-03 installer-transaction producer seam (lane L62)

## Spec basis (DEPLOYMENT-SPECIFICATION.md line refs)

- Line 23 (Sec 0.2 normal path): the ordered install journey — discover host
  and existing installation -> display concise preflight and change plan ->
  explicit consent for consequential changes -> install/reuse verified artifact
  -> provision owned network and persistent private state -> start management
  (routing inactive until authorised) -> check actual management readiness ->
  browser entry/recovery -> selection -> verify actual data path. This is the
  source of the additive `INSTALL_STEPS` vocabulary.
- Line 27: "Support a nonmutating preflight, a reviewable change set,
  idempotent retry, backup, rollback, recovery and data-preserving uninstall."
- Line 29: "Resume by exact installation identity and phase, not by blind rerun."
- Line 31: restart-policy is not reboot acceptance (respected: this seam models
  no reboot execution; the frozen lifecycle `reboot` phase is untouched).
- Line 110 (ND-03 row): "fresh and existing/conflict/failed install, idempotent
  retry, restart and reboot; prior workloads unchanged."
- L59 memo (nd-compliance-reconciliation-l59-20261211.md) Sec.3 item 2: the
  smallest gap is idempotent/resumable install-transaction logic consuming the
  frozen `deployment_profile_contract()`.

## Contract model

New additive contract `nexus.deployment-transaction/1` in
`scripts/management_deployment_transaction.py`. The frozen
`nexus.deployment-lifecycle/1` contract is consumed, never redefined:

- Profile resolution flows transaction -> `lifecycle_contract` ->
  `deployment_profile_contract` (single canonical chain; no duplication).
- Frozen lifecycle `PHASES`, `FLAGS` and `evaluate_lifecycle` are imported;
  the frozen module is byte-unchanged (blob `035a567c...` verified).

### Vocabulary

- `INSTALL_STEPS` (8): discover, plan, consent, artifact, state, start,
  readiness, verify — mapped one-to-one to spec line 23 clauses. Disjoint from
  frozen `PHASES` (asserted by tests); additive, not a redefinition.
- `MATRIX_KINDS` (4): fresh, existing, conflict, failed — the ND-03 row matrix,
  classified through the frozen evaluator over exactly the frozen phases
  `fresh`/`existing`/`conflict`/`failed`.
- `LEDGER_STATES`: planned, in_progress, failed, completed.
- `STEP_OUTCOMES`: OK, CONFLICT, UNKNOWN, BLOCKED (same outcome vocabulary as
  the frozen evaluator).

### Idempotent retry semantics

- `record_step` records a step evaluation once; an OK step appends its effect
  to the ledger's effect list exactly once. Duplicate records are BLOCKED
  (`step_already_recorded`) with the ledger unchanged.
- `retry_step` re-invokes a recorded step:
  - recorded OK -> strict replay: identical observable outcome/code,
    `replayed: True`, zero new ledger entries, zero new effects (the supplied
    evaluation is shape-validated but ignored — a conflicting re-evaluation
    cannot corrupt the completed record);
  - recorded non-OK -> re-evaluated (recovery), effect still recorded at most
    once; same evaluation yields the same outcome (determinism);
  - unrecorded -> runs once like `record_step`.
- Completed ledgers never accept new records (`transaction_completed`) and
  `retry_step` on them replays without reviving.

### Resumability semantics

- `resume_transaction(ledger, identity)` matches the EXACT installation
  identity (spec line 29): mismatch -> BLOCKED `installation_identity_mismatch`
  with no echoed identity. The resume point is the first `INSTALL_STEPS` entry
  not recorded OK — a transaction interrupted at step k resumes at k, never
  restarts at zero; a recorded non-OK step is itself the resume point (its
  evaluation is insufficient/failed and must be retried).
- A fully completed ledger returns the identical completion outcome on every
  re-invocation (idempotent).

### Matrix gating at open

- `open_transaction` classifies first: conflict entries (workload conflicts,
  unpreserved state, failed-install-claims-ready) never open a ledger
  (`install_entry_conflict`); a recorded failure opens with entry kind
  `failed` (retryable); fresh/existing open normally.

### Fail-closed properties (tested)

- Malformed ledgers (wrong contract/profile/invocation/identity/state,
  duplicate steps, duplicate effects, OK step without effect) -> BLOCKED
  `invalid_transaction_ledger` for all three operations.
- Invalid steps/evaluations/identities -> BLOCKED with specific codes.
- Unknown/malformed observations -> BLOCKED/UNKNOWN, never OK.
- All seven authority flags hardcoded False in every result (lifecycle FLAGS,
  single canonical source).
- No echo: caller identities and evaluation content never appear in results;
  evaluation codes are pattern-bounded (snake_case identifiers) so arbitrary
  or secret material cannot be echoed through a recorded code.

## Boundary honesty

- Pure contract/producer level: no host transaction execution, no systemd or
  adapter changes, no live behavior change. The ND-06 native consumer HOLD
  (cause UNKNOWN) stands untouched; nothing here qualifies a real host.
- The ledger is caller-owned fixture data (the installation identity lives
  inside it by design, required for exact-identity resume); operation RESULTS
  never reproduce it.