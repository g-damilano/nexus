# A08 / conditional L03 — requirements-first freeze v1

Owner `work/bulk-profile-import-v1`; published parent
`b6f60e3bee6dc4c22a92f5160a0a69be5ce55010`.
This freeze precedes inspection of the import implementation and tests.
No implementation rationale, test result, UI wording or human acceptance is
claimed here. Historical handoff82b429cf is not the current implementation.
All intervening work is preserved. Stage06 L01/L02 remain PASS_SCOPED;
L03/A08 remains conditional HOLD.

## Protected outcome

Reduce repeated setup work for an existing profile library without changing
canonical parser, importer, endpoint IDs, account/credential ownership, selected
service membership or live behavior. Already configured library discovery
must remain usable without reimport. No archives, new syntax/framework,
credential-file upload by default, automatic account assignment or membership.
Inline credential handling remains exactly the existing parser policy.

One canonical server/service owns import and filesystem writes. No blind
client parallel fan-out. A candidate must distinguish per-file accepted,
duplicate, blocked, unsupported, unconfirmed and not-attempted states, retain
successes, and permit retry only for definite nonwrites or reconciled uncertain
outcomes. These are proposed semantic categories, not invented existing API
fields or UI labels. No whole-batch atomicity or exactly-once claim.

## Threat / contract obligations frozen before implementation inspection

- Explicit per-file basename, existing location and profile bytes; no arbitrary
  server-directory/path selector or credential sidecar discovery/upload.
- Bounded count, per-file and total decoded bytes, plus transport-body bound
  before expensive decoding/writing. Initial proposal budget: at most32 files,
  at most2MiB decoded total, per-file limit no greater than the actual existing
  qualified single-file cap. Final transport encoding/ceiling requires source
  evidence and parent review, not silent tuning or a new syntax policy.
- Reject or classify without writes: traversal, POSIX/Windows/UNC/drive-relative
  absolute paths, path separators, control/NUL/newline characters, unsafe
  basenames, links/reparse/aliases/target collision and existing targets.
  Preserve canonical no-overwrite checks; do not invent content deduplication.
- Authentication, CSRF/origin, strict body shape/type/cap, backend-owned target
  derivation, safe temporary-file cleanup and secret-redacted responses/logs.
  No raw profile/credential/error/path echo; imported files may contain secrets.
- Preserve exact unrelated profile/config/account bytes and IDs, no selection
  widening, no activation or readiness inflation. Backend inventory refresh
  after a write is not another import and must not cause retry.
- Lost/ambiguous mutation response is unconfirmed, not definite failure. Reuse
  only qualified authoritative reconciliation; observed filename alone is not
  proof of which request wrote it. No hidden retry.

## Bounded NO_CHANGE questions / predeclared cohort

See [cohort/oracle freeze](evidence/bulk-profile-import-v1/requirements-cohort-v1.json).
Inspect implementation only after this freeze. Map these obligations to existing
tests, inspect side effects, then freeze exact selected node IDs/source identities
before executing. Preserve unavailable cases as NOT_RUN, not fabricated PASS.

Baseline must characterize actual single-file accepted import, duplicate and
blocked/malformed refusal, successful import followed by failed refresh, and
uncertain transport semantics; source-only versus executed evidence stays
separate. A mixed sequence of single-file requests is **not** a batch API.
Use existing guarded Python/source/HTTP capacities only; synthetic files and
isolated own G: state. No operator profiles, real credentials, OS/Desktop,
WSH/Form/browser, Docker/VPN, broad regressions or global dependency changes.

## Comparison and gate

Compare NO_CHANGE/existing discovery, bounded multi-file and directory import
textually on identical tasks: library already installed; several new profiles
with mixed outcomes; interrupted response and safe continuation. Rank operator
decisions, dependencies, safety, implementation/validation cost and integration
surface separately. No click quota, invented controls or human usability claim.

Deliver contract map, actual scoped baseline, negative controls and ranked
minimum candidate for parent assessment. No production/UI/route/dependency
implementation, viewer/app/hooks/core edits, push, main/index or integration.
Commit local source/tests/receipt only if coherent; parent decides next slice.
Single-agent analysis, not independent product review/native-method execution.
