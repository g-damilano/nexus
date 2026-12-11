# Durable provider/account binding — bounded BUILD

## Frozen contract (before production edits)

Input HEAD `c8b3a5494d83ea55d5ad001337d8d44eee5be29e`; initial worktree clean.
This is later than the handoff checkpoint; preserve all intervening work.
Integrator owns commits/publication; this worker makes no commits, pushes,
worktrees, index/register edits or live operations.

Outcome: extend **existing** `AccountStore.save` and managed credential entries
with optional `provider_binding` containing exactly `provider_id`,
`library_version`, `manifest_sha256`. The library has no separate library ID:
provider ID plus exact manifest digest and provider manifest version identify
the collection (not the catalogue's aggregate version). Identity is nonsecret
metadata beside the existing encrypted username/password, not a new credential
store or change to encryption, activation, defaults or persistence policy.
Trusted callers supply identity; this API does not certify library provenance,
membership, sample verification, installation or live connectivity.

Boundary: paired `management/accounts.py`, existing account tests or new
`tests/test_management_provider_account_binding.py`, this receipt and its evidence
directory only. Actual canonical store path matches requested boundary.

Preserve: optional means old records and callers remain valid; omitting binding
preserves an existing selected record's binding. Explicit binding may attach to
unbound records or update the same provider, but cannot reassign another
provider's endpoint. Exact selected endpoints only; unselected entries (including
ciphertexts/identity), service membership, other configuration and other providers
remain unchanged. No implicit expansion, deletion or default binding.
Snapshots expose detached nonsecret identity only when present. Canonical runtime
and `load_credentials` continue consuming these same encrypted entries.

Validation: strict bounded provider/version/hash grammar consistent with the
existing library format; malformed stored or supplied bindings fail closed.
Canonical configuration-revision CAS, atomic replacement, existing key handling,
decryption checks and rollback-token disposal remain authoritative. Restart must
recover identity and credentials. Stale CAS, cross-provider collision, malformed
binding, wrong key, encryption and replacement failures preserve previous bytes.
Use only generated keys, synthetic credentials and temporary fixture files.
No network, downloader, real state, logs or operational VPN.

NO_CHANGE keeps endpoint-only persistence and cannot recover provider/library
identity after restart. Chosen extension closes that concrete integration gap
inside the consumed store. Parallel store/pure-contract-only alternatives rejected.
Settings completion wiring requires out-of-bound production changes and remains
held, not silently inferred delivered. Persistence-policy changes, new write
paths or requirements outside the boundary stop affected scope.

Dependencies inspected: canonical ConfigurationStore `_transact` validates,
CAS-checks and atomically replaces; RuntimeConfig reads encrypted entries and
ignores extra metadata; CredentialsStore remains endpoint-keyed. Existing account
tests use temporary synthetic state only. `safe_pytest.py` isolates cwd/environment,
enforces packaged imports and blocks network/process operations. No conftest found.

Authority: local private pinned v0.3 source recovered at its exact recorded SHA256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`;
no private text copied. Native method authority separately reviewed through
`method-authority-recovery.md`; originals not freshly recovered in this worker.
G00 native-method HOLD. Substitute: structured contract and non-compensatory
source/test oracles, not native method certification. Independent validator is
assigned by integrator, read-only and separately reported.

## Fresh safe baseline

Supported interpreter exists at `J:\GitHub\nexus\.venv\Scripts\python.exe`.
Commands from repository root:

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_accounts.py
```

Guard self-check exit0: asyncio internal socketpair allowed, application
bind/connect/DNS/process blocked before execution. Baseline: **70 passed / 1.54s /
exit0 / guard[]**, packaged `src/nexus` imports. Existing pytest-asyncio unset
loop-scope deprecation retained. No test failures or skips.

## Implementation / final validation

Implemented optional validated binding in the canonical entry schema,
`AccountStore.save` upsert and detached `snapshot` projection. No sidecar/store,
new production dependency, secret representation or runtime activation added.
Explicit cross-provider overlap rejects the **whole** write; legacy saves retain
selected bindings. Provider version/digest changes apply only to supplied exact
endpoints, so partially migrated versions remain represented honestly per entry.
No implicit provider-global credential update or library replacement is claimed.

Actual consumers: `AccountStore.load_credentials()` and `RuntimeConfig.load()`
decrypt the same canonical records after restart; no parallel authority.
`ProviderSetup` already consumes account/config revision: an actual bound write
invalidates a previously verified synthetic draft. Its existing no-persistence
completion assertion remains false for durable provider accounts; we did not
change Settings/API or claim that this store API completes the user journey.

Fresh implementation replays (same interpreter/harness/flags as baseline):

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_accounts.py
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_accounts.py tests/test_provider_setup.py::test_no_full_setup_before_matching_success_and_no_persistent_credentials tests/test_provider_setup.py::test_changed_inputs_expire_sample_proof
```

First implementation: **96 passed / 1.33s / exit0 / guard[]**.
Final (adds one new binding-to-proof seam case plus five unchanged setup cases):
**102 passed / 2.51s / exit0 / guard[]**. Exact final population: 97 account
cases = original70 plus27 new; setup1 completion +4 input-invalidation cases.
The earlier96 and final102 overlap; not198 unique observations.
No failures, skips, xfails or fixture/oracle corrections. Same existing deprecation.
`git diff --check` exit0 (LF/CRLF advisories only). Changed account mirror bytes
are exactly equal. Baseline owned Git blob identities, final raw SHA256s,
environment versions and commands: [results](evidence/provider-account-binding-20261211/results.json).

New oracles cover synthetic alpha/beta coexistence; mixed service membership
preserved; one selected alpha version update leaves unselected alpha and beta
entries/ciphertext exact; identity/credential restart; trusted runtime consumption;
detached snapshots/input; old-caller binding retention and unchanged unbound
projection; supplied/stored invalid identity rejection; atomic cross-provider
collision and stale CAS; wrong-key/encryption/replace failure preservation and
temporary/rollback cleanup; changed binding invalidates existing setup proof.

Concurrent integrator work appeared in `configuration.py`/`server.py` and
advanced-pool/validator receipts during execution. It was not edited or reverted.
The final configuration dependency hash was identical in capture during and after
the replay; final dependency hashes are working-copy identities, not a claim that
all dependencies still equal initial HEAD. Initial baseline was a fresh replay,
not carried evidence; unchanged cohorts outside this dependency closure were not
repeated.

## Exit / remaining gates

Producer functional BUILD is **PASS_SCOPED, LOCAL_ONLY**, pending separate
read-only validator and integrator acceptance/publication. Source shape:
`save(..., provider_binding={"provider_id": "alpha", "library_version":
"2026.12.11.1", "manifest_sha256": "<64 lowercase hex>"})`; existing callers need
no changes. Fields are bounded, lexical identifiers (not a calendar or release
authority). Trusted future completion must obtain verified manifest identity and
exact imported endpoint mapping itself; this API cannot certify either.

No actual credential, installation state, network, subprocess, downloader, live
VPN, default activation, encryption key/default or persistence-policy change.
User-origin and concurrent worker changes preserved. No commits/push/worktree.
Integrator alone owns G16 exact publication/readback and index work. G00 native
authority, integrated G17, installed/human/security-wide acceptance, real sample
verification, full Settings persistence, downloader/update recovery, library
rights/compatibility and full operational onboarding remain separate HOLDs.
Old application versions' strict AccountStore schema will reject new optional
metadata rather than silently edit it; backward application rollback/migration
is not qualified here. Existing unbound/legacy behavior in this version is tested.

Approach validation: chose functional consumed-store integration over NO_CHANGE,
another receipt-only audit or a parallel contract store. Preflight reused the
supported interpreter and canonical guard; no new harness/framework. Named gap
closed: durable provider/version/manifest identity survives canonical CAS/restart
and remains compatible with existing credential consumers. Product/architecture/
developer/scoped validation roles executed by this one worker, not independent
review. One baseline, one initial replay, one final seam replay; no failed retry.
Active/wait/token/provider costs UNKNOWN; elapsed test seconds above are not
comparative savings. G12 measured-efficiency claim remains HOLD.
Next bounded integration: authorized completion wiring into this existing
`save` API after verified identity/mapping, without widening membership. Reopen
only on changed binding/CAS/consumer contract or a concrete counterexample.

### Frozen independent contract reconciliation (final producer cut)

Read validator-owned `provider-account-binding-validation-20261211.md` PAB-01–10
without modifying its files. Strengthened existing tests (no production changes):
distinct alpha/beta password canaries; unchanged instance-key bytes; provider IDs
and unknown-provider names never appear as implicit runtime credential keys;
legacy managed entry ciphertext survives bound and old-style saves; encryption
failure on the third encryption call proves preservation after one endpoint was
already prepared in memory; previous trusted credentials remain usable after
encryption/replace failure; same-credential identity rebinding changes account
freshness and invalidates the synthetic sample proof.

Final repeated command is the same102-case scoped command above:
**102 passed / 1.83s / exit0 / guard[]**, existing deprecation only. This replaces
neither prior observations nor the independent validator's still-pending replay.
No new distinct cases claimed for the strengthened same102 population.
Production/mirror SHA256 remains
`145bc29fabec4c1ea0dcd3abe944202729809bac17801e853c60e072bbaeddc9`.
Final test SHA256 is
`3fe4aab0c4fcaa01bd6d1693f7631efe5c9a1bf5caa1d9cc5bc90119e44e2ec8`;
prior seam-test SHA256 was
`8b51b260784176c6b798506747154748d7a2d0177b505c585b1e116baec61c1b`.
Intermediate96 test hash was not captured; final replay provides the exact
recoverable candidate coverage rather than claiming intermediate custody.

Immediately **before and after** final execution, `Get-FileHash` matched for
production accounts, account tests, and concurrent dependencies:
`configuration.py` = `6c46f7f88893860c239a084601e95e351e2cf1b2fb4375ac4a1752a4afd02702`,
`server.py` = `97546a5228219976c2b8807c4011e1def8595346bdbd6cf301220f3d32e5d592`.
No in-flight hash change observed across this replay. Attribution ceiling:
these are the concurrent advanced-settings working-copy dependency identities,
not pristine `c8b3a549`; source-local account tests/seams pass on this composition.
No broad full suite or independent candidate acceptance inferred. Rebase/landed
dependency changes require integrator's smallest affected replay.

Provider lookup/mapping boundary: this slice keeps the existing **endpoint**
credential API. It does not add a provider-credential namespace or allow two
providers to own the same endpoint key. Conflicting ownership is atomically
refused. Callers identify records via allowlisted snapshot binding; there is no
unknown-provider fallback API or library-validated endpoint mapping. Those facts
must remain explicit in PAB-03/08/10 review; no silent runtime identity rewrite.
