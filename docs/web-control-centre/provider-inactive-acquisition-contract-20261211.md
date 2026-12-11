# Inactive provider acquisition — frozen bounded design v1

**Decision: READY-FOR-BUILD for the synthetic, inactive, backend-only scope below,
conditional on integrator sequencing after current validation. NOT a production
acquisition/installation contract or product acceptance.**

Contract-only task at HEAD `57582cfa9be017ab9edce4461d4540cc5d9f54ec`.
No source/test mutations, replay, network, state/credential reads, commits or
publication. Do not change or revisit the correction being independently tested.
Existing AGENTS/goal/unit constraints and native-method/UX/live holds carry.

## 1. Immutable inputs and choice

Inputs at that HEAD, Git blob identities (not raw-byte SHA256):

| Input | Blob |
| --- | --- |
| `docs/web-control-centre/evidence/terminal-reconciliation-20261211/acquisition-contract-frontier.md` | `09736b3cc42f2e3a774d5b63eefd289da94dc861` |
| `scripts/curate_provider_library.py` | `6dff1dc63ac2ba97e0590f8971e5085d888806be` |
| `src/nexus/providers/library.py` | `5cb06fa7ce27606e67e7719083f914204fc15e7e` |
| `src/nexus/management/provider_setup.py` | `ad5a41c7018ee290861b22d68dd07b92c16737e5` |
| `src/nexus/management/accounts.py` | `c7b4f1d6ac71e0b6382c3b9409014f6f3eeddd5f` |
| `src/nexus/utilities/profile_inventory.py` | `359ee8b7a85f16aae5625ae7270853970bbe0472` |

Provider requirements: `provider-libraries-v1.md:30–58`; frontier supplies the
sample-before-full, disjoint ownership, public-safety and production-unknown
constraints. Current reader verifies raw manifest/index identity and profiles;
curator exporter emits a curated release ZIP, not the upstream curation ZIP.
Existing setup takes its sample from an already-present full library: reusing
that lookup would **not** implement acquisition ordering.

| Alternative | Decision |
| --- | --- |
| NO_CHANGE | No acquisition; cannot exercise the required consumed journey. |
| Fetch/filter multi-provider release | Reject: fetches unrequested providers, changes index/archive identity, introduces filtering/publication policy. |
| Explicit single-provider curated release | **Selected**: retain current index/manifest/profile schema; reject other providers, no filtering or rewriting. |
| Replace packaged/active library, import profiles or bind accounts | Out of scope; requires production decisions not supplied here. |

The existing exporter can emit this layout when given a validated singleton
source root. Its generic multi-provider behavior remains supported and unchanged;
acquisition's singleton admission does not redefine all curator releases.

## 2. Typed trusted-Python envelope and transport

These are frozen interface semantics for later implementation, not new HTTP
fields or a claim that code exists. Use immutable typed values, exact types
(bool is not int), bounded strings and detached collections. Unknown fields,
duplicate JSON keys/nonfinite values, malformed identities fail closed.

**`SampleEnvelopeV1` exact fields:**

- `provider_id`: existing lowercase provider grammar,1–40 characters.
- `provider_version`: existing version grammar, at most64 characters.
- `manifest_sha256`:64 lowercase hex, identity of the **full raw manifest**.
- `profile_path`, `region`, `filename`: existing manifest-row grammar; path exactly
  `openvpn/{region}/{filename}`, filename ends `.ovpn`.
- `profile_sha256`:64 lowercase hex; `profile_bytes`: exact integer1–131072.

**`SingleProviderReleaseV1` exact fields:**

- `provider_id`, `provider_version`, `manifest_sha256`: same as sample.
- `catalogue_version`: existing index `library_version` grammar, max64; distinct
  from the provider version, not an active installed-version claim.
- `archive_sha256`:64 lowercase hex; `archive_bytes`: exact integer1–33554432.
- `profile_count`: exact integer1–10000.
- `sample`: exact `SampleEnvelopeV1`, matching provider/version/manifest identity.

Trusted injection supplies this envelope out of band. It asserts expected
content identities, **not authenticated provenance, legal clearance or release
availability**. No URLs, redirect destinations, host headers, credentials,
authorization tokens, installed paths or executable parameters in either envelope.
The full release/archive identity is a separate digest from upstream
`manifest.source.archive_sha256`; never substitute one for the other.

**`AcquisitionTransport` protocol:**

```text
sample_chunks(sample: SampleEnvelopeV1, *, attempt_id, cancelled)
    -> AsyncIterator[bytes]
release_chunks(release: SingleProviderReleaseV1, *, attempt_id, cancelled)
    -> AsyncIterator[bytes]
```

The consumer enforces nonempty chunks of at most65536 bytes and cumulative exact
declared size/hashes while streaming; stop/close the iterator on overflow,
cancellation, deadline or failure. Do not trust transport length metadata.
Empty iterator, nonbytes chunks and length/hash mismatch are fixed failures.
Transport receives no staged credentials, owner/session capability or proof.
`attempt_id` is opaque and nonsecret; it is not verification authority.

Default transport/envelopes are **None**: no request, task, filesystem preparation,
sample fetch or catalogue refresh. No built-in network/HTTP adapter, scheduler,
URL downloader or credential forwarding is authorized. Later BUILD uses only
owned generated fixture transports, including slow/cancelled/malformed streams.
No dependency installation or production release publication.

## 3. Consumed setup flow — sample genuinely precedes full acquisition

One explicit opt-in `ProviderSetup` acquisition mode, separate from both legacy
simulation and durable endpoint binding. Proposed constructor seam:
`acquisition=InactiveAcquisition(release, transport, candidate_plan, intent)`.
Require an explicitly injected **synthetic** verifier; forbid combining acquisition
with `durable=True` or a legacy finish callback. None remains the default.
This mode does not manufacture a partial full-library manifest or use the current
reader's sample lookup to bypass acquisition.

1. Existing protected session-derived owner stages encrypted credentials in the
   existing in-memory draft/key authority. Record exact release+sample envelope,
   original whole-document configuration revision, draft identity/revision and
   existing draft deadline. No credential persistence or workspace creation.
2. Explicit existing sample action/consent calls **sample transport only**.
   Fully bound/read/hash-check the minimal raw sample, run the shared packaged
   public-data gate, then provide those exact bytes to the trusted verifier in
   redacted existing `SampleContext`. No full archive/index/manifest/profile-tree
   fetch or extraction occurs at this stage.
3. Only exact typed `SampleResult` with matching opaque attempt, success and
   `cleanup_confirmed is True` may create server-owned proof. Preserve typed
   rejection/network/tunnel/unsupported/uncertain outcomes. A boolean,
   `verified=True`, HTTP200, valid profile or successful transport is not proof.
4. Proof is private server state tied to current owner/session, provider,
   **entire release and sample envelope**, acquired sample bytes/hash, attempt,
   staged original revision, draft identity/revision, cancellation event,
   confirmed cleanup and bounded deadline. Reuse current300s proof/600s draft
   maxima; neither transport nor restaging silently extends an existing proof.
   Synthetic proof stays synthetic and never enters live qualification.
5. A separate explicit Continue consumes that exact proof once. Acquire the
   existing shared control lock for authority checks/consumption, **not across
   awaited transport**. Reserve owner/provider inflight state before releasing
   it; mark proof consumed, with original expiry retained in private attempt
   state. No public method accepts a caller-created proof assertion/ticket.
6. Only then call full release transport and build the absent candidate described
   below. Revalidate current owner/session/CSRF/transport/task, release identity,
   original configuration revision, original draft/proof deadlines, attempt/
   revision, cancellation and all cleanup/provider/inflight authorities before
   and after every await and immediately before readiness publication. A reserved
   inflight entry must still be the **same acquisition attempt**, not merely present.
   Short final checks/publication reuse the shared control lock; no silent CAS
   refresh or long lock preventing unrelated Stop.
7. Validate full candidate with an actual fresh `ProviderLibrary(candidate/library)`:
   singleton catalogue, exact descriptor/raw identity/version, every profile
   through `profile()`, plus shared public-data safety for every file. Confirm
   the sample row/path/hash and bytes belong to this exact full release. A sample
   proof alone does not establish full membership or full safety.
8. Only a complete successful readback may publish inactive readiness and return
   a consumed `candidate_ready` outcome. Actually read descriptor/profile results
   in the setup completion consumer; do not return success solely from a writer
   callback. Never assign this reader to `setup.library`, an active selector or
   runtime. No profile import, AccountStore.save, routing or endpoint selection.

Credentials clear at completion consumption, cancel/logout, expiry and failure;
the synthetic verifier's short-lived context is not retained for retry.
Download/extraction needs no credentials. Proof, streams and secrets are not
persisted. No automatic completion retry, resume or reuse of failed destination.
Transport deadline is the **remaining original proof/draft lifetime**, not a new
operational network timeout policy: sample fetch uses remaining draft lifetime;
full fetch uses the lesser remaining original proof and draft lifetime.
Late bytes/results cannot refresh authority.

HTTP remains the existing protected operation/provider/draft-revision flow with
sample consent and credential fields only where already permitted. No envelope,
path, transport, intent, proof, eligibility or digest input from HTTP.
Keep the backend-only document/assets gate for acquisition as well as durable
mode; do not expose existing misleading UI. Snapshot must distinguish
`sample_acquiring`, simulated verification, `candidate_acquiring`,
`candidate_ready`, rejection and uncertainty; existing simulation semantics stay
unchanged. Backend result says `applied:false`, `runtime_applied:false`,
`profiles_imported:false`, `accounts_changed:false`, `verification_scope:synthetic`.
No installed/full-setup-success wording.

## 4. Eligibility without inventing initial-production selection

`intent` has exactly two trusted modes for this bounded BUILD:

- `synthetic_initial`: explicit fixture-only chosen provider, not a production
  initial-selection policy or “configured” claim.
- `configured_update`: provider ID must be present in valid canonical
  AccountStore snapshot binding metadata at admission and every freshness check.
  Foreign/unknown/legacy-unmanaged/unavailable metadata refuses before transport;
  HTTP/catalogue assertions cannot make a provider configured.

Both require synthetic verifier/fixture transport and leave accounts untouched.
No wildcard account fallback, provider-keyed credential lookup, implicit provider
enrollment or bulk update. A requested provider selects exactly one injected
release; B's release must never be fetched or written when A is requested.
Configured eligibility authorizes an **inactive candidate trial only**, not an
installed update or initial production setup. Configuration change invalidates
proof rather than refreshing the captured revision.

## 5. Curated release ZIP admission and concrete bounds

Exact archive member set:
`index.json`, `README.md`, `{provider}/manifest.json`, and precisely the declared
`{provider}/{profile.path}` files. No other provider, metadata, marker, directory
entry or undeclared file. Index schema1 has exactly the requested singleton and
expected raw manifest SHA; index version equals envelope catalogue_version.
Manifest is the existing reader's exact schema1, provider/version/count and
original raw bytes; retain `qualification_required`/`not_run` labels.
README is bounded UTF-8 provenance text, never rendered as trusted HTML.
No rewriting/filtering index, manifest, profiles or their hashes.

Limits, chosen for this inactive v1 (not a new production retention policy):

| Item | Limit |
| --- | --- |
| Full compressed bytes | exact envelope size, max32MiB |
| Profiles / members |1–10000 / at most10003 |
| Each profile / sample |128KiB |
| Manifest |4MiB |
| Index / README |64KiB each |
| Sum of expanded profile bytes |64MiB |
| Total expanded member bytes |72MiB |
| Compression | ZIP_STORED or ZIP_DEFLATED only |

Enforce bounds on actual reads and totals, not only ZIP metadata. Fetch/spool
full archive inside owned candidate, verify exact archive length/SHA **before**
interpreting it. Never `extractall`. Validate `orig_filename` before any normalized
name: reject NUL, backslash, absolute/drive/UNC paths, empty/dot/parent/reserved
components, malformed Unicode names, duplicates and casefold aliases.
Use current `safe_component` policy for provider profile components. Reject
encrypted entries, symlinks, special files, nonregular member types (allow the
exporter's unspecified regular type), contradictory directory metadata and
unsupported compression. Every declaration must correspond exactly to one
ordinary bounded file; reject undeclared/missing members or header inconsistencies.
Archive metadata/hash validity cannot bypass public-profile safety.

**Shared packaged public-data gate extraction is REQUIRED.**
Move `public_profile` semantics from curator to proposed
`nexus.providers.public_data`, retaining curator's imported public name for
compatibility and using the same callable during curation/export and acquisition.
No runtime imports from `scripts`, copied divergent validator, parser relaxation
or promotion to runtime compatibility authority. Preserve existing allowlist,
argument limits, private-key/executable rejection, whole PEM certificate/CRL
parsing, fixed reasons and fixtures. Existing cryptography dependency suffices.
`ProfileInventory` stays unchanged and remains the later static import authority;
public-data safety does not imply compatibility or operational login.

## 6. New disjoint ownership/readiness format, not an installation marker

`CandidatePlanV1` is trusted Python only: explicit existing private `parent`
directory and a fresh backend-generated32-lowercase-hex `candidate_id`;
destination exactly `parent/candidate_id`, absent. No HTTP path, adopted tree,
resume or caller-owned arbitrary extraction paths. Reject symlink/junction/
special/multilink file inputs and linked ancestors. Check canonical and lexical
containment/aliases before creating anything.

Parent/destination must not equal, contain or lie inside any protected root:
packaged provider data, currently supplied reader root, canonical instance state,
canonical imported-profile root, or any additional trusted read-source root.
Obtain those roots from existing backend objects, not archive or HTTP metadata.
Do not select a writable production root or reinterpret ownership of old roots.
Caller supplies a separate candidate parent; package/state roots are never adopted.

Create one private candidate directory; create-only ordinary files, bounded
reads, no overwrites. Layout:

```text
<parent>/<candidate_id>/
  .nexus-provider-candidate-v1.json   # immutable ownership, never credentials
  archive.zip.part                  # may remain on failed stream; no resume
  library/                          # exact release member tree when extracted
  .nexus-provider-ready-v1.json      # created LAST, only after actual reader checks
  .nexus-provider-failure-v1.json    # optional fixed failure observation
```

Ownership JSON exact fields: `schema:1`,
`purpose:"nexus-inactive-provider-candidate"`, `candidate_id`, `provider_id`,
`provider_version`, `manifest_sha256`, `archive_sha256`, `sample_sha256`,
`state:"incomplete"`, `applied:false`. This immutable marker never changes to
“active”; a separate readiness file qualifies completeness.

Readiness exact fields: `schema:1`,
`purpose:"nexus-inactive-provider-readiness"`, same candidate/release/sample
identities, `index_sha256`, `profile_count`, `state:"ready"`, `applied:false`,
`public_data_safety:"passed"`, `compatibility:"qualification_required"`,
`live_verification:"not_run"`, `verification_scope:"synthetic"`,
`profiles_imported:false`, `accounts_changed:false`, `runtime_applied:false`.
Failure observation exact fields: `schema:1`,
`purpose:"nexus-inactive-provider-failure"`, `candidate_id`,
`reason` (fixed allowlisted code), `applied:false`.
Reason enum: `cancelled`, `authority_changed`, `sample_invalid`, `release_invalid`,
`archive_limit`, `unsafe_member`, `unsafe_profile`, `readback_failed`,
`workspace_unavailable`, `readiness_unconfirmed`, `transport_failed`.
Marker files max16KiB each, strict unique-key JSON; mismatched/unknown/partial
formats fail closed. No session ID, proof capability, encrypted/plaintext
credentials, key path, raw exception or private log in markers.

These names/purposes are NEW and separate from recreation/installation/ownership
markers. Do not overload or modify existing markers or startup discovery.
File mode0600/directory0700 where supported; no Windows ACL/installed-platform
qualification inferred from POSIX mode arguments. Trusted tests use private
temporary roots; production permissions/ownership stay outside this contract.

Readiness consumer checks ownership/readiness identity agreement, ordinary files,
absence of failure marker, and reopens actual reader/profile/public-safety data.
A marker alone is never sufficient. Pre-ready failure/cancel retains marked
incomplete unusable files with a fixed reason if writable; failed marker write
does not create success. No recursive cleanup, overwrite, deletion or automatic
retry. If initial directory/ownership creation fails before a valid marker, return
unconfirmed/unowned candidate, never adopt/retry that path.
If readiness may have been published before a write/return failure or late cancel,
report candidate outcome **unconfirmed**, not “nothing happened”; reconcile
markers + real reader, never rollback/delete. No power-loss/cross-process
filesystem atomicity or durable-release guarantee claimed.

Return only candidate ID/status and allowlisted identities in HTTP snapshots.
An explicitly trusted Python result may include its owned inactive path; no
private filesystem paths in ordinary HTTP/errors. A ready candidate is not auto-
discovered, activated, imported, credential-bound or selected after restart.

## 7. Seven production decisions remain UNKNOWN / outside this contract

Do not interpret these fixture interfaces as answering the frontier's decisions:

1. Writable production provider root, package/instance ownership/startup discovery.
2. Active reader/version/cache selection.
3. Transaction across active library, accounts and imported endpoint files.
4. Approval/presentation of removed/changed selected members.
5. Last-good/interrupted activation/downgrade/retention/deletion policy.
6. Production catalogue authority, real sample distribution and supported
   single-provider release publishing/transport format. This document freezes
   an **injected synthetic protocol/layout**, not production origin/signature/
   availability or distribution decisions.
7. Initial production selected-provider eligibility versus configured-only updates.

No additional clarification is needed for the bounded synthetic inactive BUILD.
Any later demand to enable real acquisition, production initial setup/updates,
installed persistence/ownership, activation or UI expands this boundary and must
resolve the corresponding exact UNKNOWN before implementation. Legal/data/
compatibility holds remain distinct; they do not justify omitting runnable
fixture transport/consumed-proof/reader work.

## 8. Proposed exact future write boundary and coherent validation round

This is a **proposal for integrator authorization**, not current permission to
edit or overlap the validator's composition. Reconcile accepted HEAD first.

- NEW paired `src/nexus/providers/public_data.py`, `nexus/providers/public_data.py`.
- NEW paired `src/nexus/providers/acquisition.py`, `nexus/providers/acquisition.py`
  for the typed envelope/transport and candidate implementation; no new framework.
- Paired `src/nexus/management/provider_setup.py`,
  `nexus/management/provider_setup.py`: consumed separate sample/full mode.
- Paired `src/nexus/management/server.py`, `nexus/management/server.py`: awaited
  consumed completion/short lock boundaries and backend-only gate.
- `scripts/curate_provider_library.py`: import the packaged gate, retain existing
  function name/exporter semantics; no new network/curation/publication command.
- NEW `tests/test_provider_inactive_acquisition.py`: owned generated envelopes/
  streaming fixtures, archive/marker/consumer oracles; reuse existing certificate,
  Requests and setup fixtures rather than a new evaluator framework.
- NEW `docs/web-control-centre/provider-inactive-acquisition-receipt-20261211.md`
  and `evidence/provider-inactive-acquisition-20261211/`.

Everything else read-only, especially AccountStore/configuration/runtime/
inventory/importer, ProviderLibrary implementation (existing APIs suffice),
UI/static/integration labels, shipped catalogue/data, bootstrap/ownership markers,
packaging/dependencies, original receipts, validator evidence and indices.
If BUILD proves another path necessary, request an exact adjustment, not implicit
scope expansion. Preserve mirrors for every paired change.

Dependency closure: accepted setup proof/cancel/cleanup/final guards; canonical
account **metadata/key observation only**; current reader/descriptor; curator
public-data gate/export layout; existing server auth/strict JSON/control lock;
existing safe harness and owned synthetic profile/HTTP fixtures. No runtime
connection, provider namespace, acquisition daemon or downloader dependency.

One coherent bounded round: freeze exact sources/tests/dependency hashes and
inspect side effects; one fresh safe baseline of the four existing affected files,
then one combined candidate run adding the new acquisition file:

```text
J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py
  -q -o addopts= -p pytest_asyncio.plugin
  tests/test_provider_library.py
  tests/test_provider_setup.py
  tests/test_provider_setup_http_integration.py
  tests/test_provider_durable_completion.py
  tests/test_provider_inactive_acquisition.py
```

Baseline omits the new file. Carry exact unchanged account/ownership/recovery
internals; no broad full suite, recovery replay or per-case harness. Shared
safety extraction needs the existing curator tests, not just acquisition positives.
Independent review follows one exact candidate; never edit under its replay.

Critical acceptance observations, all currently **NOT_RUN**:

1. Protected consumed sample call acquires only minimal sample; neither full
   method nor full bytes/tree is accessed before matching successful synthetic
   attempt/cleanup and separate Continue. Observe call order and bounded bytes.
2. Full transport is invoked from real setup proof consumption, not a detached
   helper/boolean. Foreign/stale/forged/replayed/expired/cancelled/unclean/current-
   release-changed proof never triggers it. All mutable guards rechecked after
   sample/verifier/full/lock awaits and immediately before readiness.
3. Separate provider/version/raw-manifest/archive/sample identities; real ready
   reader descriptor/every profile equal expected bytes. Canonical JSON digest
   cannot stand in for raw identity. Missing/foreign/extra/unsafe members fail.
4. Singleton versus multi-provider, configured A versus B, empty/malformed
   envelopes and synthetic initial versus absent configured provider; no filtering
   or misleading installed/configured claims. Default None invokes nothing.
5. Original ZIP spelling, aliases/traversal/link/special/encryption/malformed
   JSON and actual compressed/expanded/per-file/member boundaries; hash-valid
   executable/private profiles still refused. Existing curator behavior unchanged.
6. Existing/unmarked/linked/overlapping destination refuses without adoption/
   mutation; create/write/readback/readiness/marker faults retain unusable or
   explicitly unconfirmed candidate, never alter protected roots or auto-clean.
7. Cancel before readiness prevents ready publication; postpublication delivery
   uncertainty/cancel preserves candidate and reconciles real data. No retry or
   duplicated full fetch using consumed proof.
8. Byte comparisons prove accounts/key/profiles/current-library/selection/service
   state unchanged; secrets absent from transport/markers/errors/snapshots.
   No activation, import, real verifier, UI enablement or live qualification.

This product/architect pass executed no tests and earns no functional, independent,
installed, UX or product-acceptance credit. Cost/time/savings UNKNOWN. Next action:
integrator authorizes/serializes the proposed exact BUILD boundary after current
validator disposition; implement and qualify the consumed inactive journey only.
