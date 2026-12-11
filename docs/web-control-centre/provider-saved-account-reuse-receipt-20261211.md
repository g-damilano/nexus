# Saved sample account reuse — bounded BUILD receipt

## Frozen execution basis

Clean input HEAD `6be8236caff54ff33bddbaacd20ae6debf01e230`.
Binding contract `provider-saved-account-reuse-contract-20261211.md` blob
`2f7a21995ffedbe7a2aa9916afce3be8235c8488` plus clarification blob
`3b1abb57b7e6c191a5347eead33e005d732d296c`; reviewer SAR01–12 agreement read.
Do not refreeze requirements or alter manual stage behavior. Existing integrated
7F/4281P H12 evidence carries, not fresh/full-green acceptance or repair authority.

Write boundary: management accounts/provider_setup/server mirrors, NEW
`tests/test_provider_saved_account_reuse.py`, this NEW receipt/evidence only.
No source outside that set, old tests/UI/schema/default/key/catalogue/runtime,
indices/status/validator/sealed records edits, worktree/commit/push or live work.

NO_CHANGE leaves provider-keyed sample lookup undelivered. Chosen candidate is
one exact bound sample read consumed by the existing protected setup handler,
original whole-config CAS into an existing encrypted draft, then separate
explicit consent through the existing synthetic verifier. No provider-global
credential authority, acquisition reuse or production activation.

Fresh baseline/candidate scope: account store + account HTTP/consumer tests,
provider setup/obligations/protected HTTP and durable completion. Existing tests
use generated isolated state/keys/profile bytes, mocked synthetic callbacks and
in-process HTTP only; durable completion exercises bounded fixture config writes.
No sockets, real credentials or acquisition/full integration suite. Canonical
safe_pytest harness isolates imports/state and guards network/process effects.
Prior orchestration/native-method limits carry; no new native certification.

## Results

Supported interpreter:
`J:\GitHub\nexus\.venv\Scripts\python.exe`.
All replays use `-B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin`.
Packaged imports were reported as `<repo>/src/nexus`; offline audit guard active
and blocked events `[]` in every replay. No guard bypass or plugin substitution.

Baseline population, unchanged throughout:

```
tests/test_management_accounts.py
tests/test_management_accounts_review.py
tests/test_management_accounts_http.py
tests/test_management_accounts_integration.py
tests/test_provider_setup.py
tests/test_provider_setup_obligations.py
tests/test_provider_setup_http_integration.py
tests/test_provider_durable_completion.py
```

| Replay | Exact outcome | Evidence |
| --- | --- | --- |
| Fresh input baseline, above8 files |266 PASS /14.70s /native0 /guard[] |`baseline.txt` |
| First candidate, above + NEW saved-reuse test |353 PASS /21.73s /native0 /guard[] |`candidate-first.txt` |
| Discriminating source-defect reproduction, new `test_verified_predecessor_unreadable_account_uses_lookup_failure_phase` only |1 FAIL /1.38s /native1 /guard[] |`verified-read-failure-before.txt` |
| Final coherent candidate, above8 + NEW saved-reuse test |356 PASS /22.26s /native0 /guard[] |`candidate-final.txt` |

Evidence files are under `evidence/provider-saved-account-reuse-20261211/`.
First353 = original266 +87 new; final356 = original266 +90 new. These overlap,
not709 distinct tests. No skips/xfails or old-test edits. Existing pytest-asyncio
unset-loop-scope deprecation and one aiohttp NotAppKeyWarning remain.
Raw PowerShell captures retain their native encoding/format; before-hash capture
is UTF-16LE; after/identity manifests are UTF-8. No output re-encoding/normalizing
or removal of the failed observation.

### Earliest cause and correction

After first candidate passed, source review identified missing coverage for a
verified predecessor whose account read fails inside existing `_check`/
`_account_revision`, before the explicit saved lookup. New actual protected
sample→verified→key-failure regression reproduced:
expected `saved_account_unavailable`, actual `saved_account_unconfirmed`.
Public503/reason were already correct; the cleanup **phase** violated the frozen
phase-specific contract. Failure stops at that phase assertion; later assertions
in that failed execution are not inferred passed.

Corrected only new saved-branch ProviderSetupError cleanup mapping, in both setup
mirrors: early canonical account-read failure clears with unavailable phase;
an existing stale-account invalidation retains account_state_changed rather
than being overwritten. No changes to ordinary manual stage or original
`_check`/snapshot/verification behavior. Final coherent replay includes the new
regression and two separate explicit completion cases checking original-CAS
forwarding/stale refusal. No fixture correction used (budget0/1), no relaxed
assertion, automatic retry or unrelated repair.

## Delivered source boundary and observed semantics

- AccountStore trusted exact lookup validates the complete binding and unambiguous
  exact sample endpoint against one locked canonical read/CAS, decrypts through
  existing canonical key/helpers and full section validation, and selects an exact
  detached map entry. It does not call runtime get_credentials fallback. Frozen
  secret-hidden result holds original revision and pair only; no HTTP DTO return.
- New protected `saved_credentials` operation strictly admits original whole-
  config64-hex revision plus current owner/provider draft CAS. Existing middleware
  remains authoritative; the branch waits for control lock, then stage_saved uses
  canonical RLock with no await. No delegation to refreshing manual stage.
- Candidate uses existing encrypted `_Draft`, raw descriptor/sample mapping,
  original lookup CAS, same key and fresh no-proof state. Final mode/descriptor/
  config/key/auth/row/revision/expiry/hold/inflight checks precede installation.
  Only the saved branch invalidates its matching captured manual/saved predecessor.
  Branch-local snapshot/response/late-auth failures clear the captured draft,
  never select a newer replacement for cleanup or invent a verifier cleanup hold.
- Explicit separate consented sample reaches existing synthetic typed verifier
  with reconstructed saved pair, exact profile bytes/release and original CAS.
  Sample stage alone makes no verifier/save/import/download/control call.
  Separate existing completion retains its existing explicit exact-endpoint save
  policy; new tests observe original CAS, and no save after unrelated stale edit.
- One mapping expression is shared with existing durable completion. No schema,
  encryption, namespace, credential persistence/retention, runtime fallback,
  installed account policy, UI, catalogue/default or acquisition activation change.

### Critical proof observations and ceilings

| Obligations | Actual bounded controls |
| --- | --- |
| SAR01/02/03 consumed identity/isolation |Real canonical save→new management/account objects→protected lookup/stage→separate consented typed sample. Valid noncanonical raw digest differs from normalized JSON. Heterogeneous alpha non-sample and beta credentials coexist unchanged. Missing/unbound/foreign/version/digest/case-alias/duplicate/malformed/corrupt/legacy samples refuse; direct requested-provider/sample/key lookup never calls prefix/wildcard resolver. |
| SAR04/05 original CAS/authority |Before lookup/after read/after stage config, same-plaintext ciphertext and binding mutations refuse without recapture. Descriptor/sample order/key/cancel/row replacement/holds/inflight/expiry/auth interleavings refuse after read. Tests spy lookup inputs and original CAS through draft/verifier/separate completion. Control-lock wait then expired session gives401 before decryption. Newer replacement row retains its own fields/cancellation state. |
| SAR06/07/09 failure/privacy |First/second draft encryption, missing/wrong/malformed key, corrupt section, early verified-read failure, lookup/snapshot/response/late delivery auth produce fixed refusals/cleared affected state. Poisoned account saves/transactions/replacement/manual stage/control/complete/acquire remain uncalled in reuse+sample. Config/key/library hashes stable except deliberate injected fixture changes. Trusted result frozen/detached and secret repr hidden; public response/error canaries/key/path/ciphertext excluded. |
| SAR08/10 proof/lifecycle |Stage is sample_required, verified_until0, no verifier call/proof. Consent False/1/None refuses; separate True verifies. Cancel/logout/600s expiry clear; saved override clears predecessor and proof. Initial capacity/hold/inflight/stale-CAS guards preserve predecessor. Ordinary manual override intentionally retains baseline old-object behavior. Existing retry/result/proof/lifecycle tests pass unchanged. |
| SAR11/12 modes/compatibility/security |Default unavailable503; acquisition/duck/non-durable409 before lookup/activity. Root/assets durable503 remain. Actual in-process session/origin/Host/CSRF/fetch-site/query/duplicate-header/duplicate-JSON/nonfinite/extra-field negatives; GET no staging/read-secret activity. Eight original cohorts unchanged; all three source mirror pairs raw-byte equal. |

This is BUILD's bounded synthetic evidence, **not independent SAR acceptance**,
full PAB-03, provider-wide credential consistency, real login verification,
cross-process/crash/ABA/key-rotation guarantees, arbitrary-object or all
interleaving coverage, wire/browser/installed/UI/human/deployed qualification.
Source/dependency imports and fixture effects were reviewed before execution;
no acquisition lifecycle/suite or full integration campaign repeated.

## Exact candidate custody / handoff

Before/after final-replay hashes for all20 source/test/harness/dependency paths
match exactly: `BEFORE_AFTER_HASH_DIFFERENCES=0`. Files:
`candidate-hashes-before.json`, `candidate-hashes-after.json`.
Final source/test Git blob identities:

| Artifact | Git blob |
| --- | --- |
| accounts.py mirrors |`8b3adc65a140debc4833c2f4baa7b026c4d7dba6` |
| provider_setup.py mirrors |`c20e2b6936864372a5b19ac169e2b9c331925f38` |
| server.py mirrors |`5513544155f53e4a7f175b7392da9f589320303e` |
| NEW saved-account test |`e2806751dc314c46ff1f815947b41e16968462d5` |

Candidate identity:
`0fe7e63a1b3f28fa4250952caf7cd9f03a84e7fe2bbb3aa67d7e01ac5ffbcc0c`.
This is **not a commit**: SHA256 over UTF-8 sorted `path + space + Git blob + LF`
for the six authorized source mirrors and NEW test. Exact construction/raw byte
hashes are in `candidate-identity.json`. No source/test changes after final replay.
`git diff --check` clean, Git LF/CRLF advisories only. Scope audit contains only
six allowed source paths, NEW test and this NEW receipt/evidence; original tests/
configuration/library/acquisition/harness/contracts/validator/sealed records and
all other protected files unchanged.

**Ready for integrator publication/freeze and independent exact-committed replay.**
No commits/push/worktree or in-flight tests from this BUILD. Independent replay is
pending, not inferred from the earlier contract agreement. Provider-global
lookup/storage policy, heterogeneous-account normalization, cross-version
downgrade compatibility, acquisition saved-account reuse, truthful durable UI,
installed/deployed/live journey and broader H12/Q01/G17 gates remain undelivered/
held. The original integrated7F/4281P is neither repeated nor reclassified here.

Observed test elapsed total60.07s; actual active/wait/token/provider cost and
comparative savings UNKNOWN. No measured-efficiency, new native-method
certification, deployment, real credentials/network/UI/Docker/worker/occupancy
action or all-critical product acceptance claimed.
