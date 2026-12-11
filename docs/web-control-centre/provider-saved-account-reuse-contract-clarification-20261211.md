# Saved-account reuse — versioned replacement-scope clarification

Applies to `provider-saved-account-reuse-contract-20261211.md` at `882d35f1`.
The original frozen document remains unchanged. This addendum resolves the
reviewer's identified conflict between §5's manual-preservation requirement
and its “successful explicit manual or saved override” table wording.

## Binding decision

**Only the new `saved_credentials`/`stage_saved` operation owns the new
replacement-cleanup semantics. Ordinary manual `credentials`/`stage()`
behavior remains unchanged in this unit.**

For a successful saved-stage replacement, after all existing authorization,
revision, mode, library, account and hold checks succeed:

- Atomically install only the captured owner's/provider's new encrypted draft.
- Invalidate/cancel/clear the replaced matching row's secret fields and proof,
  whether that predecessor was manually entered or previously saved-staged.
- Require a new explicit consented sample action; do not carry an old proof.
- Never alter another owner/provider row, durable account or saved configuration.

For failed saved staging, keep the phase-specific captured-row refusal/cleanup
rules already frozen in §§4–5. Bad/stale/unauthorized requests cannot select an
unrelated newer row for cleanup. No new verifier cleanup hold is invented.

The §5 table's manual-override phrase is superseded by this scope decision.
It does **not** authorize refactoring manual `stage()`, adding new cleanup there,
changing its cancellation/result behavior, or claiming newly qualified cleanup
of manual replacements. Existing manual compatibility is an unchanged dependency
to replay within the affected cohort.

All other contract semantics and boundaries remain: exact Reader/raw-release/
sample identity, original whole-config CAS, no provider-global fallback, default
unavailable verification, no acquisition reuse, no persisted schema/key/runtime
change, no UI enabling, and no source/test execution or acceptance in this
clarification. Source handoff remains gated on explicit reviewer reconciliation.
