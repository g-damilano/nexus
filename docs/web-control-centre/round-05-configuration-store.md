# Round 05 — credential-preserving desired configuration

Receipt: NEXUS-DEV-20261202-05. Owner: Nexus feature branch. Parent is the
recorded Git commit parent. No runtime apply, deployment, live action, credential
rotation or human acceptance.

## Recover and choose the next target

Protected source: AGENTS, UX v0.2, endpoint selection v0.3 and first-deployment
specification. Reassessed the fastest verified route to usable software:
management bootstrap needs persistent empty state and one safe editor; the
existing runtime serializer omits credentials. Building the UI on that serializer
would risk destructive edits. Selected a narrow raw-document-preserving
transaction service; kept live runtime apply separate until shared lifecycle
and rollback are qualified.

NO_CHANGE cannot qualify browser writes without credential roundtrip.
Replacing all legacy configuration would discard unknown/advanced fields.
Selected allowlisted service edits over the original raw document. This is a
source-grounded qualitative comparison, not a measured usability optimum.
Authority and substitute-operation limits remain in
[method recovery](method-authority-recovery.md); no additional native method
certification or convergence credit.

## Source, interfaces and protected properties

`src/nexus/management/configuration.py` and identical root mirror implement
`ConfigurationStore(path)`:

- `snapshot()` exposes allowlisted service intent and whole-file content
  revision only. Credentials, key paths, encrypted envelopes, unknown fields
  and raw configuration never appear in the view.
- `create_service`, `edit_service` and `remove_service` require the expected
  revision. They use stable IDs, explicit nonempty membership, validated
  listener ports and subset-safe redistribution.
- Mutations preserve unrelated fields and credential envelopes without
  decrypting secrets. Edited services increment desired revision; recorded
  applied revision remains only a saved claim.
- Shared in-process locks and exact content checks prevent stale edits within
  the supported writer boundary. Temporary files are flushed/fsynced and
  atomically replaced. Existing permissions are retained.
- The latest mutation receives a store-local rollback token. `rollback()`
  restores exact prior bytes only if the expected revision still matches.
- Empty state means no managed listeners, not legacy defaults. Existing
  anonymous listeners are visible but not silently adopted.
- New non-loopback listener exposure is blocked pending an explicit exposure
  workflow. No arbitrary raw patch API or shell execution is provided.

The store does not initialize missing files: management bootstrap owns protected
initial state creation. It does not call runtime start or load credentials.
The runtime's legacy empty-map fallback is unchanged; do not activate an empty
management document through `RuntimeConfig.load()`.

## Validation and learning

Tests: `tests/test_management_configuration.py`, existing service schema tests,
and any separately recorded reviewer counterexamples. Developer replay:
84 passed (40 management, 44 service-config), Python 3.12.10. Parent guarded
replay is retained in [evidence](evidence/round05-configuration.log); do not
infer whole-product regression from this population.

Additional-agent review supplied three failing malformed rollback-token cases
(list/dict inputs raised raw TypeError) and two positive byte-preservation/
failed-replacement controls. Corrected the earliest cause at the token boundary:
non-string tokens now return the existing safe ConfigurationError. Retained all
five cases in `tests/test_management_configuration_review.py`. This is a real
implementation correction, not a user specification gap.
Before repair, reviewer replay reported 3 failed, 42 passed, zero blocked events.
Final guarded replay is retained separately in
[final configuration evidence](evidence/round05-final-configuration.log).
Dependency identity remains [the isolated environment record](evidence/baseline-20261202/environment.json);
no dependency change was needed.

Previous understanding: canonical config can be represented by RuntimeConfig.
New observation: that representation is not a lossless persistence envelope for
credential-bearing legacy files. Interpretation delta: use the typed model for
edited structure validation, not as the entire file rewrite. Downstream
consequence: the browser must call this editor and present persisted desired
state separately from verified applied/observed state.

Known limits: an external process can race between the final content check and
replacement; current locks do not coordinate arbitrary external writers.
Rollback tokens are process-local and not restart-durable. Directory fsync is
best-effort on POSIX and unavailable through this path on Windows. Profile
qualification and operating-system port availability are separate checks.
Legacy migration/adoption, credential changes and atomic live apply are not
implemented here.

## Gates, custody and frontier

G06/G09 only for the recorded synthetic editor population. G00 partial authority
HOLD; full integration, installed/browser/live acceptance and convergence gates
remain HOLD. G16 requires exact remote source/receipt readback and default-branch
README index. G17 is scoped replay only, not restart-durable rollback or live
runtime qualification.

Prior increment custody: inventory commit
`f37f5c3ae23f0f4ab4aca7fbcee753b2a31c5626` matched all five changed GitHub blobs.
Main README-only index `afe6421f9b3a91b4b4d6e84375e0d53c86712092` matched
SHA-256 `39067cf3f4b0494d7ea05a8be7e2e65d3bd88a0c3587dc9180d2bf6dbac52cff`.

Next: wire this store and inventory into protected management-only bootstrap and
guided service create/edit; then qualify shared lifecycle and VPN-bound CONNECT
before enabling live service controls. Native/container packaging proceeds with
the same application state, not a second engine. Reassess after each actual
integration result.
