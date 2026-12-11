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

## Phase 2 — exact committed candidate independent replay

Resumed by explicit integrator directive at
`847f5232b02b5cd12e42c040d8e09962b394e89d`. Initial HEAD matched and worktree
was clean. Outcome: **ACCEPT_SCOPED_ENDPOINT_ACCOUNT_BINDING** for this
source candidate's canonical endpoint-record metadata extension; **HOLD** for
true provider-account lookup/full PAB-03 and operational onboarding. No source
fixes, production/test-tree edits, commits or publication were performed.
This is execution by the separate delegated validation session using the same
model family, not model-diverse review or human acceptance.

### Exact composition, prerequisite and scope

Read `c8b3a549..847f5232` changes to accounts/configuration/server and account
tests. Accounts adds only optional validated `provider_binding` to existing
encrypted endpoint entries, detached snapshot metadata and save-time ownership
checking. Configuration/server also carry desired regional-pool settings.
Their advanced-pool cohort belongs to the disjoint validator and was not run
here; this validation exercises their shared canonical transaction/server seams
through account consumers. No broad whole-suite regression is implied.

Fresh source verification before/after:
`git diff --exit-code 847f5232b02b5cd12e42c040d8e09962b394e89d -- src/nexus nexus tests scripts/safe_pytest.py pyproject.toml`
returned exit0 both times. Three changed mirror pairs are identical in committed
blobs **and raw workspace bytes**:

| Pair under `src/nexus/management/` and `nexus/management/` | Committed blob | Raw SHA256, both copies |
| --- | --- | --- |
| `accounts.py` | `c7b4f1d6ac71e0b6382c3b9409014f6f3eeddd5f` | `145bc29fabec4c1ea0dcd3abe944202729809bac17801e853c60e072bbaeddc9` |
| `configuration.py` | `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560` | `0b776eb6d0bd765f51ffaabaf03c291448c700041134c59478c59b847bf06349` |
| `server.py` | `ed673912cded54b096db50c2ab804adc8864c45e` | `97546a5228219976c2b8807c4011e1def8595346bdbd6cf301220f3d32e5d592` |

The actual configuration hash is **not** the producer's earlier
`6c46f7f8...`; producer execution is not substituted for this fresh composition.
All 25 captured source/dependency/test/evaluator hashes match before/after.
Complete values:
[before](evidence/provider-account-binding-validation-20261211/candidate-hashes-before.json),
[after](evidence/provider-account-binding-validation-20261211/candidate-hashes-after.json).
Raw workspace hashes and Git blob identities are distinct; no newline-normalized
hash is presented as a raw-byte hash.
The two captured hash manifests and raw guard/replay text files retain PowerShell
`Tee-Object` output as **UTF-16LE with BOM**, verified from their leading bytes;
read those manifests with `encoding="utf-16"`. Authored result JSON and evaluator
source are UTF-8. No raw capture was re-encoded or whitespace-normalized.

Interpreter freshly observed:
`J:\GitHub\nexus\.venv\Scripts\python.exe`, CPython **3.12.10**, Windows AMD64;
pytest9.2.0, pytest-asyncio1.5.0, cryptography51.0.0, aiohttp3.14.5.
Harness uses packaged `src/nexus`, clears Nexus environment overrides, isolates
cwd/profiles/DNS state/log outputs, and validates imported Nexus module paths
during collection. Guard preflight exit0:
[capture](evidence/provider-account-binding-validation-20261211/guard-preflight.txt).
Only stdlib asyncio's internal Windows socketpair is permitted; no application
listener, connect, DNS, network test or process spawn is authorized by the guard.
This is the existing defensive audit guard, not an OS sandbox.

Side effects reviewed before execution: account tests create generated Fernet keys
and synthetic configurations in `tmp_path`; account-review controls use synthetic
profiles/proofs with execution authorization fenced; HTTP tests dispatch mocked
aiohttp requests in-process. The lifecycle consumer case stubs listeners,
OpenVPN spawn and termination before its synthetic start/stop assertions.
Selected setup cases use injected synthetic verifier/completion and no provider
downloads. Independent controls use the same fixture/harness boundaries.
No real credentials, state, profiles, login tokens or key files were read.

### Fresh execution

From repository root, supported interpreter above:

```powershell
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_accounts.py tests/test_management_accounts_review.py tests/test_management_accounts_http.py tests/test_management_accounts_integration.py tests/test_provider_setup.py::test_no_full_setup_before_matching_success_and_no_persistent_credentials tests/test_provider_setup.py::test_changed_inputs_expire_sample_proof docs/web-control-centre/evidence/provider-account-binding-validation-20261211/test_independent_pab.py
```

**174 passed / 5.24s / native exit0 / guard[]**. No failures, skips, xfails or
deselections reported. Retained existing pytest-asyncio unset-loop-scope
deprecation and one aiohttp `NotAppKeyWarning`; no fixture/evaluator repair.
PowerShell wraps native stderr as `NativeCommandError` in the capture; the
printed native exit0 and pytest result are the actual execution outcome.
[Unmodified replay capture](evidence/provider-account-binding-validation-20261211/exact-candidate-replay-1.txt).

| Population | Fresh cases | Why affected |
| --- | ---: | --- |
| `test_management_accounts.py` | 97 | Complete changed account contract, including27 new binding cases and canonical restart/runtime load |
| `test_management_accounts_review.py` | 19 | Independent historical counterexamples: exact schema, disclosure, CAS, rollback, proof/consumer authority |
| `test_management_accounts_http.py` | 44 | Shared changed server dependency; unchanged request/projection/security boundaries |
| `test_management_accounts_integration.py` | 1 | Canonical account→runtime binding, stale credentials/proof fence and retained cleanup, with fake I/O |
| Selected provider setup completion + changed-input cases | 5 | No persistence/completion overclaim and sample-proof freshness |
| [Independent held-out controls](evidence/provider-account-binding-validation-20261211/test_independent_pab.py) | 8 | Metadata-only freshness isolated from random encryption, collisions, bound CAS, duplicate JSON, nonmigration and real HTTP projection of bound rows |
| **Total, one combined run** | **174** | Not added to overlapping producer populations |

The eight held-out observations comprise one case each for identity freshness,
collision, two-store CAS, duplicate binding JSON and HTTP, plus three foreign/
unsupported-policy refusal cases. The metadata-only control deliberately
reuses existing valid encrypted tokens for identical synthetic cleartext:
only binding metadata changes, and both account/config revisions change.
This removes randomized Fernet output as a confounder without replacing the
canonical transaction or weakening its revision oracle.

### Critical oracle disposition

| Frozen ID | Actual outcome and coverage ceiling |
| --- | --- |
| PAB-01 | **PASS_SCOPED**: identity/version/digest and actual trusted credentials reopen after reconstructing canonical stores; RuntimeConfig consumes those same records. Metadata is stored per endpoint, not once per provider. |
| PAB-02 | **PASS_SCOPED**: synthetic cleartext absent from disk/projections, canonical key bytes unchanged, Fernet helpers unchanged, fresh trusted objects/snapshots detached. Baseline and held-out HTTP checks exclude ciphertext/key/path as well. |
| PAB-03 | **PARTIAL / HOLD for full provider lookup**: distinct endpoint records for alpha/beta preserve unselected ciphertext/identity and refuse explicit conflicting ownership atomically, including colliding same endpoint keys. No provider-keyed lookup exists; therefore the frozen “read requested provider” portion is **NOT_IMPLEMENTED**, not a pass inferred from endpoint misses. |
| PAB-04 | **PASS_SCOPED, current-version compatibility only**: legacy managed entries and runtime lookup coexist; old-style saves retain selected binding and preserve unselected legacy/provider entries; exact membership/other configuration unchanged. No cross-version downgrade claim. |
| PAB-05 | **PASS_SCOPED**: stale whole-document CAS refuses after unrelated service edit, two bound writers at one revision yield one saved/one conflict, unrelated edits leave account revision unchanged; isolated identity-only change changes account revision and existing synthetic setup proof becomes unusable. |
| PAB-06 | **PASS_SCOPED**: wrong key, third encryption-call failure after one prepared endpoint, canonical replacement failure preserve prior configuration and provider records; original usable credentials survive encryption/replace failure; no exposed/retained new account rollback or transaction temporary files in tested failures. Existing rollback-fence controls pass. No crash/power-loss/post-replacement guarantee. |
| PAB-07 | **PASS_SCOPED**: complete legacy/malformed/key baseline plus bound malformed identity, duplicate JSON/provider-id key, foreign/plaintext legacy, unsupported management version and unknown future-policy refusals; no partial write/migration. |
| PAB-08 | **PASS_SCOPED to lexical binding claim**: strict exact fields and bounded provider/version/digest grammar, malformed admission refusal and exact entry persistence. Library identity is provider ID + provider manifest version + digest; no separate library-ID field exists. No catalogue/hash/provenance verification is performed by save. |
| PAB-09 | **PASS_SCOPED**: trusted snapshot only adds detached binding metadata; HTTP remains stricter and strips it completely. HTTP supplied binding is400/no write; ordinary selected endpoint credential save remains possible and retains binding; secret/ciphertext/key/rollback material excluded. This is not provider-aware HTTP mutation. |
| PAB-10 | **PASS_SCOPED store integration, NOT Settings delivery**: reviewed real AccountStore read/write/schema/transaction and both mirrors, executed canonical consumers/proof freshness. Existing Settings still declares `durable_provider_accounts: false`; no workflow completion inferred. |

All executed cases passed; this does **not** convert the unmet PAB-03 provider
lookup into a pass. The accepted scope is the useful integrated endpoint-record
foundation only; there is no full all-critical-PAB acceptance.

### Findings and compatibility risks

1. **Endpoint-keyed identity, not provider account authority.** The credential
   map remains `endpoint -> username/password`; passing a provider name to
   `get_credentials()` is merely an endpoint lookup and returns no provider
   account. Two providers cannot own one endpoint key. Explicit cross-provider
   binding is refused, but an existing legacy save with omitted binding can
   still update selected bound credentials while retaining metadata. That is
   intentional current API compatibility, not a provider authorization fence.
   Different selected endpoints for one provider may carry different versions
   and credentials; no provider-global update/account consistency is enforced.
   Future completion must supply trusted manifest identity and exact endpoint
   mapping; collisions cannot be solved by silently changing runtime membership.
2. **Old management schema rejects the new entry.** At frozen base `c8b3a549`,
   blob `b46ec1e4...`, `_section` requires the exact three-field entry set.
   A fourth `provider_binding` field raises `AccountError`; there is no
   unknown-metadata passthrough. Candidate still writes `management_version: 1`.
   Thus current-version reading of old unbound records passes, but old
   AccountStore reading bound records is statically incompatible. Unchanged
   RuntimeConfig's permissive credential parser alone cannot qualify old
   management/control consumers or safe application rollback. This finding is
   **source-observed**, not a fresh old-version executable replay. No production
   migration, destructive binding stripping or downgrade fix was authorized or
   attempted. Operational update/rollback compatibility remains **HOLD** and
   must be resolved before claiming a safe released transition.
3. **Nonsecret metadata is not cryptographic verification.** Binding is adjacent
   JSON metadata, not authenticated proof of library acquisition, endpoint
   membership, account login or sample-test success. Valid-looking arbitrary
   digests and lexical dates are accepted as trusted caller claims. This matches
   the bounded store API; it cannot substitute for future verifier/import wiring.
4. **Transaction limits unchanged.** CAS/replace preserve the exercised
   pre-replacement failures and in-process races only. External writer races,
   Windows fsync limitations and a read failure after successful replacement
   retain their original ceilings. No new persistence-policy/encryption/default
   change requiring expanded authority was identified for this scoped extension.
   Broadening it to migrations/provider-global credential behavior would require
   returning to the owning contract rather than inferring authority here.

### Retained handoff and approach check

Selected action: one joint exact-candidate affected replay, rather than carrying
the producer's stale configuration dependency or repeating a full suite.
New held-out controls close named missing observations, not a new framework;
the disjoint advanced validator retains its own cohort. Baseline historical
contract and failures above remain intact. New failures/retries: **zero**.
Measured test time5.24s; active/wait time, tokens/provider cost and comparative
savings UNKNOWN. No measured-efficiency or clean-convergence claim.

Evidence summary:
[machine result](evidence/provider-account-binding-validation-20261211/exact-candidate-results.json),
before/after hash manifests, guard/replay raw captures and eight held-out cases.
G06/G08/G09/G10 now have the declared174-case synthetic source replay, not
installed/live/human qualification. G00 native authority remains partial;
G12 comparative economics, G13/G14/G15 broader delivery, G16 remote publication
and integrated G17 remain held/not run here. The author-directed provider journey,
true provider-account lookup, full Settings persistence, download/update/recovery,
release/downgrade, real sample login, deployed artifact and human acceptance remain
separate obligations. Integrator owns publication/readback and final scope decision.
