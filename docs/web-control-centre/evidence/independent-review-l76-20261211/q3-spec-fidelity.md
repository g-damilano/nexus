L76 — Q3 spec-fidelity of the tolerance verdict (DEPLOYMENT-SPECIFICATION.md at pin,
355 lines, read from committed blob)

Verdict: SOUND — the verdict is honestly argued; no genuine conflict rule glossed over.

Line 29 (verbatim, verified): "For SSH installation use operator-approved host
identity ... Resume by exact installation identity and phase, not by blind rerun. ..."
The receipt's claim — line 29 governs resume_transaction, which the retry seam does
not alter — is accurate: resume_transaction (producer 350-385) matches identity by
exact string, returns the first non-OK step as resume point, and is untouched by
record_step/retry_step overwrite paths. A recovered entry (CONFLICT -> OK in place)
simply changes what resume sees next; the resume rule itself (exact identity +
first-incomplete-step, never blind rerun) is unchanged and independently tested.

Line 110 (verified): ND-03 roadmap row — "Common versioned lifecycle contract, local
Docker adapter, reusable preflight/access/recovery, and compatible native target-side
transaction interface | G06/G08/G09/G14; fresh and existing/conflict/failed install,
idempotent retry, restart and reboot; prior workloads unchanged".
- The conflict rule at open time (conflict entries never open, BLOCKED
  install_entry_conflict, fail-closed) is intact and pinned (Q1/Q2 item 4). The
  receipt's "line 110's matrix gate is at open time" is a fair reading: the row
  requires conflict/failed installs to be handled by the contract, and the contract
  handles conflict by refusing open and failed by retryable recovery.
- Exhaustive check performed: grepped the full spec for "conflict", "retry", "rerun".
  No spec rule anywhere makes conflict state sticky across retries, requires
  conflict entries to remain uncleared, or forbids re-evaluation of a failed step.
  Line 275 (port conflicts, preflight) and lines 42-43 (DNS/VPN/firewall conflicts)
  are host-inventory concerns, unrelated to the ledger seam. "prior workloads
  unchanged" concerns existing host workloads, not ledger entries.
- Therefore the verdict "deliberate fixture-level tolerance, NOT a genuine defect
  against spec line 29/110" does not gloss over a genuine conflict rule: there is no
  such rule at this layer. The tolerance is a documented design property
  (docstring 314-321), and the receipt explicitly retains L67's standing advice
  (re-qualification before real installers) rather than converting tolerance into
  acceptance.

Strict caveats (advisory, do not change the verdict):
1. Line 110 is a roadmap row, not a normative gate; calling its matrix requirement
   "the matrix gate" is shorthand for the module's fail-closed open-time design that
   implements the row. Acceptable, but the spec itself does not literally place a
   "gate at open time" — that is the module's (correct) interpretation.
2. The declared machine-readable retry_semantics string ("idempotent_replay_of_
   completed_steps", producer 92) does not describe the non-OK re-evaluation. If the
   seam ever feeds a real installer, the contract declaration and the actual behavior
   should be reconciled — this is exactly L67's re-qualification advice, which the
   receipt keeps. No future module change is needed for spec fidelity today; one may
   be needed for contract honesty at qualification time.

Gate consequence checked: the verdict correctly gates future module change — it says
no module change made or needed NOW, and that any change would still need
orchestrator qualification. It does not claim the recovery semantics are qualified.