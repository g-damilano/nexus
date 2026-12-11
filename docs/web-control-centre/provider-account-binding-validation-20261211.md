# Provider account binding — independent validation contract

Date: 2026-12-11. Phase 1: **CONTRACT_REVIEW_ONLY; REPLAY_NOT_RUN**.
Frozen input: `c8b3a5494d83ea55d5ad001337d8d44eee5be29e`,
`feature/web-control-centre-v01`. Initial worktree observation was clean.
This checkpoint is later than the historical handoff; no intervening work was
reverted. All runtime/test inspection used `git show` at this exact commit,
not BUILD's mutable files.

## Unit and authority

- **Outcome:** freeze independent semantic oracles for durable provider/library/
  version binding in the existing encrypted account authority.
- **Boundary:** this receipt and `evidence/provider-account-binding-validation-20261211/`
  only. BUILD owns both `management/accounts.py` mirrors and binding tests.
- **Preserve:** legacy account persistence/encryption/defaults, canonical instance
  key and configuration transaction, endpoint membership, provider isolation,
  sanitized projections and failure preservation.
- **Authority:** delegated separate validation session, same model as parent;
  not model diversity, human acceptance or a second implementation. No tests
  against in-flight files. No commits, push, index/register/status edits, network,
  real credential/state reads, Docker, deployment, worker or occupancy changes.
- **Exit now:** contract/oracle handoff only. Integrator resumes this same session
  after BUILD lands and supplies exact candidate/test identities. No progress
  polling. Publication and remote readback remain integrator-owned.

Governing product authority:
`provider-libraries-v1.md` lines 17–18 requires installation-private encrypted
persistent credentials; lines 30–44 requires provider-specific saved accounts,
library versions and evidence, with failed/cancelled setup preserving other
providers; lines 134–136 explicitly leaves persistent binding undelivered.
`provider-setup-state-v1.md` lines 160–163 keeps durable binding, real verifier,
downloader/update and installed delivery separate. AGENTS and
`DEVELOPMENT-UNITS.md` require one canonical authority, fixed-point preservation,
frozen semantic oracles, affected replay and no detached-contract delivery claim.

Pinned orchestration v0.3 was recovered from approved local private custody and
SHA-256 verified as
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Sections 1–14.4 were read; 14.5 is not a Nexus product requirement. Native method
authority was recovered separately to the limited extent documented in
`method-authority-recovery.md`: local original CALR_ROUTE and RVR_CALR bytes
freshly match its pinned hashes. This phase does not claim complete/current
native authority or native procedure execution. Substitute: structured contract
inspection and non-compensatory counterexample design. No private source copied.
Local hash verification is not fresh remote readback.

## Frozen existing contract — observations, not candidate acceptance

1. `src/nexus/management/accounts.py` and root mirror have identical committed
   blob `b46ec1e46e313ed1a59f1578e3affa3bc03a2862`. Packaged source is `src/nexus`.
   AccountStore wraps ConfigurationStore; no separate persistent credential file
   is created by account saves.
2. Managed credentials have exactly `management_version: 1`,
   `fernet_key_file` matching the canonical absolute instance-key path, and
   `entries`. Each entry has exactly `endpoint`, `username_encrypted`,
   `password_encrypted`. Arbitrary additional managed fields fail closed.
   Unsupported versions are legacy-unmanaged, not implicitly migrated.
3. Missing credentials or supported empty unmanaged sections are unconfigured.
   Foreign/unrecognized legacy sections cannot be saved over or loaded through
   the managed API. Malformed sections fail without repair.
4. `save()` requires 1–128 distinct explicit endpoint IDs and bounded secret
   fields; it upserts only selected entries, preserving other ciphertext.
   Key validation rejects links/junctions, nonordinary/multilink files and invalid
   Fernet keys. Reads use the existing key; saves do not generate/rotate it.
5. Snapshot exposes endpoint/configured status, opaque revisions and
   `live_verification: not_run`, never secrets, ciphertext, key/path or rollback
   bytes. Trusted Python `load_credentials()` returns a fresh CredentialsStore.
6. Configuration CAS hashes exact whole-file bytes. Account revision hashes the
   managed credential section; unrelated document edits invalidate configuration
   CAS but not account revision. Legacy/unconfigured account revisions are fixed
   markers, not hashes of low-entropy plaintext credentials.
7. Save uses canonical `_transact`, shared in-process lock and atomic replacement.
   Its rollback token is discarded. Failure before replacement preserves original
   bytes. External-process final-check/replace races and Windows directory-fsync
   limits remain documented; no cross-process/crash-proof guarantee is inferred.
8. RuntimeConfig reads endpoint entries; CredentialsStore itself retains legacy
   prefix/wildcard fallback. Managed explicit entries do not create prefix or
   wildcard entries. A new provider binding must not make provider IDs masquerade
   as runtime endpoint credentials or change those legacy lookup rules.
9. Existing setup drafts are encrypted and in-memory. They bind current account
   revision and library/sample identity to an expiring sample attempt. Synthetic
   completion is not durable installation. A durable store API alone cannot
   establish Settings completion wiring or verification provenance.

## Independent acceptance oracles frozen before candidate review

All fixture state and secrets below must be freshly generated **synthetic**
canaries in isolated test storage. “Credentials excluded” prohibits real values,
real state and key reads; it does not prohibit synthetic encrypted roundtrips.
Do not publish fixture keys, cleartext/ciphertext dumps or private paths as evidence.

| ID | Required observable / counterexample |
| --- | --- |
| PAB-01 Canonical durability | Save provider A with distinct provider/library/version identity and synthetic credentials via AccountStore's real configuration transaction; reconstruct both store objects from the same isolated files and recover the exact trusted values/identity. No second store/key, volatile-only map or sidecar credential authority. Metadata equality alone is insufficient. |
| PAB-02 Encryption boundary | Neither synthetic username nor password appears in persisted bytes, snapshots, errors or evidence. Existing Fernet helpers and instance key remain authoritative. Key bytes are unchanged. Trusted credential retrieval returns a detached object; mutating it cannot alter persistence. |
| PAB-03 Provider isolation | Save A and B with different canaries, including libraries whose endpoint labels could collide. Updating/rebinding A preserves B's complete stored binding and ciphertext, and vice versa. Reads resolve the requested provider only; unknown provider never falls back to another provider or runtime wildcard. Ambiguous ownership must fail closed rather than silently share/overwrite. |
| PAB-04 Legacy coexistence | Starting with existing managed endpoint entries, provider save preserves their exact entries/ciphertext and runtime lookup. An old-style endpoint save preserves all provider bindings. With no provider operation, legacy saved schema, snapshots/defaults and runtime semantics remain compatible with frozen tests. Provider records never materialize arbitrary endpoint credentials or alter service membership. |
| PAB-05 Revision/CAS | Stale whole-document revision refuses without a write, including after unrelated service/document changes. Two store objects using the same revision have at most one successful mutation under the existing in-process guarantee. Provider credential or identity changes affect the account freshness boundary; unrelated edits retain its documented independence. Test identity-only rebinding, not only changed passwords. |
| PAB-06 Failure preservation | Inject encryption failure after partial in-memory preparation and canonical replacement failure; previous configuration bytes, key, other providers, legacy entries and usable old credentials remain unchanged. No rollback bytes/token escape; no leftover transaction temporary files on the exercised replacement failure. Sanitized error/cause behavior is preserved. |
| PAB-07 Refusal and nonmigration | Missing configuration/key, wrong/invalid key, malformed or foreign credential sections, unsupported version, duplicate JSON/provider identities and malformed identity types fail safely without initializing/repairing/migrating real or fixture state. New schema must be narrowly admitted; unknown managed policy fields remain refused, not dropped. |
| PAB-08 Binding semantics | Persisted provider/library/version fields have explicit bounded validation and exact stable identity semantics. Reject malformed/ambiguous values without partial writes. A saved version is a binding claim, not proof a library was downloaded, installed, hash-verified, login-tested or all endpoints qualified. No automatic catalogue/network access. |
| PAB-09 Public projection | Only explicitly allowlisted nonsecret identity/status is projected; no username/password, ciphertext, key/path, raw document, rollback material or reflected hostile input. Existing HTTP request admission must not silently gain a credential/authority bypass merely because trusted Python supports binding. |
| PAB-10 Actual integration ceiling | Review real AccountStore read/write/validation integration and both mirrors; detached helpers or tests of an unrelated contract cannot count as delivery. If setup completion is not wired, report store-level binding only and keep Settings/full onboarding held. No sample proof may become fresh merely by saving binding metadata. |

Each oracle is independently critical; a passing roundtrip does not compensate
for provider cross-write, changed legacy policy, stale CAS acceptance or disclosure.
Exact pass counts and reached atoms will be recorded only after actual execution.
Failure after a successful replacement is not automatically evidence that old
bytes survived: preserve the observed commit boundary and reconcile status.

## Authority pitfalls and stop rules

- An additive, explicit provider binding using the same key and canonical
  transaction is within the requested store integration; it is not permission to
  migrate legacy accounts, change retention, rotate keys, switch encryption,
  loosen key checks, change defaults or activate runtime credential fallback.
- Strict frozen managed-schema checks mean simply adding arbitrary fields is not
  backwards compatible. Candidate must explicitly validate its extension and
  preserve legacy behavior, including provider data across old-style saves.
- Account/library identity is not verification authority. Raw caller-controlled
  provider/version strings cannot mint sample success or trusted download proof.
- If candidate inspection shows a persistence-policy change is required, stop
  candidate acceptance and return a scoped report for authority resolution.
  Do not “fix” BUILD files or infer approval.
- Existing endpoint IDs lack a provider dimension. Do not silently solve collisions
  by changing runtime identities or widening credentials/membership. Report any
  unresolved mapping boundary; durable provider storage need not activate it.

## Resume plan, evidence and limits

After explicit integrator resume: resolve the landed commit; inspect its diff,
tests and dependencies at that version; establish exact mirror/test hashes and
packaged import path. Review new test side effects first. Use existing supported
Python 3.12.10 and `scripts/safe_pytest.py`, preserving its offline guard and
isolated state/log locations. Interpreter availability/version is NOT freshly
preflighted in this phase. No test command was executed or collected.

Proposed affected replay: producer binding tests plus
`tests/test_management_accounts.py` and
`tests/test_management_accounts_review.py`; include only directly affected
account HTTP/integration or provider-setup seam cases after dependency review.
This is a proposed population, not a claim that every reviewed test is necessary
or currently passing. Reuse prior unaffected results as carried, never fresh.
Any independent held-out controls stay inside this receipt's evidence directory,
using the existing harness; no new framework/full-suite repetition. Capture exact
command, Python/import/source/test identity, native exit, collected/pass/fail/
deselected counts, elapsed time, guard events and per-oracle observations without
dumping fixture credentials. Preserve original failures before any scoped repair.

Evidence: [frozen input manifest](evidence/provider-account-binding-validation-20261211/contract-inputs.json).
One initial source lookup used nonexistent `src/nexus/web/accounts.py` and failed;
corrected by locating `management/accounts.py`. No application execution occurred.

Execution-approach check: selected immutable contract review while BUILD proceeds;
credible alternative is waiting for BUILD then recovering contract and candidate
together. Selected action freezes independent oracles without shared-file tests
or implementation duplication. New product obligations closed: **none**.
Validation delta: frozen contract/pitfalls only. Active/wait time, tokens/provider
cost and measured savings: UNKNOWN. No additional infrastructure, repeated suite
or progress polling. G00 native authority remains partial; G06/G08/G09 replay
NOT_RUN; G12 comparative cost HOLD; G13/G14/G15 installed/human/product delivery
remain held; G16 publication/readback NOT_RUN by delegation; integrated G17 HOLD.
This local report is not approved implementation, product closure or convergence.
