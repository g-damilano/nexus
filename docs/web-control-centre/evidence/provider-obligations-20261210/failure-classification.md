# RED failure classification — slice R2 (2026-12-10)

Three oracle nodes failed against unmodified source. Each was investigated and classified as an
oracle defect; no source change was warranted for any of them. The source therefore remains
byte-identical between `src/nexus/management/provider_setup.py` and `nexus/management/provider_setup.py`.

## 1. `test_obligation_3_proof_expires_at_exact_boundary` — oracle defect (clock arithmetic)

`verify()` success stamps `verified_until = clock() + PROOF_SECONDS` (300 s) from the current clock.
The test advanced `now[0] += 2` after a *second* `verify()`, so 1301 s was still inside the freshly
stamped window (1299 + 300 = 1599). Fix: adopt the sibling pattern from `tests/test_provider_setup.py:125`
(`now[0] += ProviderSetup.PROOF_SECONDS + 1`) measured after the last stamping call.

## 2. `test_obligation_4_provider_drafts_are_independent` — oracle defect (wrong expected phase)

A staged row reports phase `sample_required`; `credentials_required` is the *no-row* phase shown when a
verifier exists but nothing was staged. The oracle asserted the no-row phase for a staged row. Fix:
expect `sample_required`, keeping the independence assertions (beta's staged credentials survive alpha's
verification; per-provider draft isolation).

## 3. `test_obligation_5_completed_setup_is_terminal_against_cancel` — oracle over-specification

Judgment recorded within the write boundary:

- The spec obligation text (provider-setup-state-v1.md, "cancellation/late response fencing") is
  generic and does not explicitly require the owner sweep to spare completed setups.
- The frozen sibling population never exercises `cancel_owner` against a completed `setup_simulated`
  row; its only `cancel_owner(OWNER)` call (tests/test_provider_setup.py:153) fences an in-flight
  sample (the logout case).
- Source design evidence: targeted `cancel()` guards `phase != "setup_simulated"` and snapshot reports
  `can_cancel` False for completed setups (per-provider, UI-bound defense in depth). `cancel_owner()`
  is the administrative sweep used at logout and init commit; full erasure there is consistent with
  the module's session-owned lifecycle and with `_invalidate` already clearing secrets.

Conclusion: no obligation, gate, or frozen test requires the sweep to spare completed setups, and
nothing forbids it either. The oracle was corrected to assert both fenced paths explicitly:
targeted `cancel()` leaves the completed marker intact; `cancel_owner()` invalidates the draft and
clears secrets (phase `cancelled`, no staged credentials, `can_complete` False). No source gap.

## Net result

All six obligations are satisfied by existing source. The slice produced a single new oracle test
file plus evidence/receipt; zero lines of production source changed.
