# Stage05 identity boundary — parent decision required

Status: **CRITICAL IDENTITY-PROOF HOLD**, not an observed exploit.

`src/nexus/management/configuration.py` `_snapshot` exposes whole-file content
digest and allowlisted service ID/port/region/membership/desired revision;
`_find` locates the current service by stable ID. Creation starts desired
revision1; no persisted incarnation identifier or tombstone exists. The service
edit contract accepts `expected_revision` for current file content, not an
incarnation precondition. Session/CSRF authenticates current authority, not a
durable operator/instance restoration identity.

Candidate2 can and actually does block an **observed** disappearance and retains
that hold when the same ID returns. It also conservatively blocks an observed
desired-revision regression. These are observations, not a complete history.
Equal/greater desired revision, matching ID/fields, digest or URL cannot prove
absence of deletion/recreation, cross-instance continuity, operator continuity
or causal ownership of an uncertain save. Account-only whole-revision changes
remain reviewable; unchanged target fields are not called monotonic-history proof.

The current review authorizes an explicit proposed desired intent against a
fresh current stable-ID projection and current CAS. It does not automatically
restore/rebind an original incarnation or replay an old request. Sign-out/401
still clears the entire local draft/comparison/input state. No backend, schema,
auth policy or engine change is made. Current process-local lock/atomic replace
checks are not full external-writer/interprocess locking.

## Smallest optional contract for canonical same-process continuity

Coordinator independently identifies existing canonical `remove_service`/
`create_service` and `AccountStore`'s same-store `_transact` seam. These support a
smaller **optional proposal**, not authorization or implemented authority:

1. Keep server-issued opaque incarnation tokens in the existing store object's
   memory, keyed by stable service ID. Mint at the initial same-process
   observation, retain across ordinary edits and known unrelated account
   transactions, rotate on successful canonical remove/create. Do not derive
   identity from fields/revisions or store config/credential contents.
2. Publish the opaque metadata in allowlisted snapshots. A new browser captures
   B's token and sends it as an explicit expected-incarnation precondition on
   edits, in addition to whole-file CAS. Reject a mismatched token; the browser
   holds/requires explicit new targeting rather than silently accepting L's token.
   Capture a new revision only through actual review, not metadata arrival.
3. Token publication/rotation must follow successful canonical commit, not a
   speculative mutation or failed replace. Canonical account changes retain the
   token because their transaction is known, not because observed fields happen
   to match. Define handling of an observed unknown external revision
   conservatively: invalidate continuity rather than infer a stable history.
4. Preserve direct legacy ConfigurationStore call compatibility; introduce any
   optional precondition and management-client protocol explicitly with positive/
   negative tests, not a silent mandatory schema or legacy-client change.
   Restart already invalidates in-memory sessions/401-clears browser drafts;
   do not restore old tokens/drafts across that boundary.
5. Before implementation, qualify: initial snapshot/token idempotence, edit/
   account stability, remove/create rotation, failed transaction no rotation,
   stale incarnation with fresh whole-file CAS rejection, unrelated encrypted
   bytes preserved, legacy/direct calls, restart401/no replay, and explicit
   observed/unobserved external-writer limits.

This proposal only proves the named same-store/process canonical lineage.
Unobserved byte-identical external-writer ABA is still unprovable, including
external histories between observations. It is not durable installation/operator
identity or interprocess locking. It may be sufficient for a separately declared
canonical-process scope, subject to parent authorization and actual qualification.
No backend change is necessary to render B/D/L or explicitly review current
desired intent; full original-incarnation restoration remains held in candidate2.

If *durable* per-incarnation continuity beyond that process is separately
required, persisted incarnation metadata plus migration and edit preconditions
is a larger alternative. It requires separate schema/compatibility authority;
it is not the minimum for the above bounded canonical-process scope.

Do not implement either proposal silently or treat a random browser token as
backend identity. It still would not establish same-operator reauthorization,
full interprocess locking or save-request causal identity; those are distinct
contracts and remain outside this bounded slice. Parent decides whether current
explicit current-intent review suffices for a named scope or separately authorizes
the minimum metadata extension. Full R04 identity closure is not claimed here.
