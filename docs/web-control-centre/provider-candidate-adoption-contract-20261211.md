# Provider candidate adoption — contract decision, 2026-12-11

> Historical initial report (§§1–6 and original Exit below) is preserved.
> **Current disposition: SELECTED CANDIDATE CONTRACT FOR REVIEW, NOT BUILD** —
> see Addendum A. Integrator declines the standalone assessment. The authorized
> architecture proposal now supplies a concrete storage/commit design; absence
> of an existing schema is not treated as an authority prohibition.

**Initial disposition — ADOPTION NOT READY FOR BUILD.** The precise missing decision is the authorized
durable authority/commit model for selecting a provider generation together with
its imported profiles and account bindings. Existing source does not supply that
model. A process-local reader assignment is not its substitute.

**Independent safe suboutcome: READY FOR CONTRACT REVIEW, not implementation
authorization:** a trusted, opt-in, synthetic, read-only adoption assessment
consuming the existing verified inactive candidate and canonical state (§6).
It can decisively report why this exact candidate cannot be adopted without
changing protected state. It neither installs the candidate nor closes adoption.
Do not publish that prerequisite as completed onboarding/update delivery.

## 1. Boundary, recovery and evidence

Delegated CONTRACT ONLY at `e255d004fbba1faee206924330772a8afd64a3cc`;
local HEAD readback matched. The original handoff checkpoint is historical;
intervening source and evidence are retained. Only this new document is written.
No tests, source, old records, status/register, commits, push, network, private
state/credentials, UI, Docker, workers, occupancy or runtime operations.

Governing constraints read: `AGENTS.md`, `OPENCODE-GOAL.txt`,
`DEVELOPMENT-UNITS.md`, latest provider portions of `CURRENT-STATUS.md`,
`provider-libraries-v1.md:30–58`, acquisition frontier/contract/receipts and
durable completion contract/receipts. Private v0.3 source was not newly recovered:
network is forbidden and no private source is copied. Carry the existing recovery
receipt's custody references and native-method limitations, not fresh certification.
This is one delegated source/architecture review, not independent acceptance or
native-method execution. All proposed new observations below are **NOT_RUN**.

Immutable inputs at the HEAD above, **Git blobs**, not raw-file SHA256:

| Input | Blob |
| --- | --- |
| `provider-libraries-v1.md` | `cceb67da7fd52b969b2ee0950d89e59aae63164d` |
| `evidence/terminal-reconciliation-20261211/acquisition-contract-frontier.md` | `09736b3cc42f2e3a774d5b63eefd289da94dc861` |
| `provider-inactive-acquisition-contract-20261211.md` | `2b8426b9b3a3e8bd61c3f6d94679a473f726273a` |
| `src/nexus/providers/acquisition.py` | `707dea07710517fc897d35a33afc90cbce94b25e` |
| `src/nexus/providers/library.py` | `5cb06fa7ce27606e67e7719083f914204fc15e7e` |
| `src/nexus/management/configuration.py` | `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560` |
| `src/nexus/management/accounts.py` | `8b3adc65a140debc4833c2f4baa7b026c4d7dba6` |
| `src/nexus/management/profile_library.py` | `41871dccde313523f492e65dd1c64aa2dbf0cc9b` |
| `src/nexus/management/provider_setup.py` | `c20e2b6936864372a5b19ac169e2b9c331925f38` |
| `src/nexus/management/server.py` | `5513544155f53e4a7f175b7392da9f589320303e` |

Document paths in the first three rows are relative to `docs/web-control-centre/`.

### Source observations, not inferred capabilities

- `acquisition.py:235–251`, `read_candidate(path, release)`, reconciles exact
  ownership/readiness/archive identities and actual complete reader/public-safety
  data. This is an appropriate candidate-content authority. Its readiness says
  synthetic, applied false, accounts/profiles/runtime unchanged; it is not an
  activation capability or authenticated release origin.
- `library.py:45–49,77–149,169–180`: the reader has one explicitly supplied root
  and a per-instance cache keyed by provider/raw manifest digest. It validates
  content, not active-generation ownership or startup discovery.
- `server.py:262–271,658–660`: startup owns the setup instance and current reader;
  protected catalogue reads use that reader. No durable active provider selector
  is established by this seam. Replacing a singleton reader can also hide another
  provider; it is not a multi-provider update.
- `profile_library.py:95–205`: import publishes one profile at a time, with its
  own process-local lock. It has no collection-wide prepare/commit/recovery.
- `configuration.py:355–428`: CAS and atomic replacement cover **one configuration
  file**. Rollback bytes are process-local and only the latest mutation is retained.
  This does not atomically replace the profile tree or select a reader.
- `accounts.py:198–268`: save changes explicit endpoint credentials/binding in
  that configuration transaction. It encrypts selected credentials afresh:
  invoking it is not exact ciphertext preservation. Existing unselected entries
  are preserved; this does not define a version-migration policy for selected ones.
- `provider_setup.py:89–106,470–550`: acquisition and durable completion are
  intentionally incompatible modes. Durable completion requires an already
  imported, fully mapped collection, at most128 endpoints, and a separate current
  synthetic sample proof. It does not import or select a candidate. Acquisition's
  up-to10000-profile admission does not increase that account limit.

Carry scoped independent acquisition-safety22 and prior durable correction
facts from their receipts/latest status, including original failures and residuals.
Do not upgrade them to all-IAC or adoption acceptance. The integrated
7F/4281P record predates the latest saved-account source; no new HEAD regression
is asserted here. This lane neither reviews nor changes saved-account reuse.

## 2. NO_CHANGE versus minimum complete composition

| Alternative | Outcome / decision |
| --- | --- |
| NO_CHANGE | Preserves state, but candidate remains inactive. Honest fallback, no adoption capability. |
| Assign candidate reader to `setup.library` | Reject as adoption: volatile only, stale proofs/readers can survive, restart selects old authority, singleton can hide other providers, imported/account versions remain independent. |
| Import each profile, then save accounts, then assign reader | Reject: every intermediate cut is observable or survives interruption; no common commit. Reverse order has the same defect. |
| Reuse acquisition proof as durable completion proof | Reject: mode/identity/lifetime and import prerequisites differ; acquisition clears transient secrets and proves no durable binding. |
| Roll back completed imports/config after error | Reject: compensating writes are not atomicity, can overwrite intervening work, and cannot claim exact last-good restoration. |
| Explicit read-only assessment | Safe independent prerequisite; reports actual compatibility/state deltas, never installed success (§6). |
| One authorized generation transaction | Minimum **complete adoption** shape: prepare without changing active authority, then one authoritative decision governing all readers/state, plus deterministic startup/recovery. Requires §5 decision; not an existing implemented primitive. |

For any eventual adoption, preserve exact accounts/key/profile bytes and exact
service membership until its authorized commit. Preserve unrelated providers and
service configuration even at commit. Account migration, profile replacement and
selection changes must each be explicit approved deltas, not inferred from a
download. If “exact preservation” also forbids changing selected account metadata
or imported bytes on success, refuse any candidate requiring those changes;
do not silently reinterpret that constraint as permission to rebind/re-encrypt.

That restrictive case is designable but does not implement general provider
updates or initial installation. An identical-content trial is not evidence for
changed-version transaction/recovery.

## 3. The seven frontier decisions: what can safely be frozen

These UNKNOWNs are not all external legal/live-policy questions. Most are
source/architecture decisions that an integrator can explicitly authorize for
synthetic fixtures. This document does not select new production defaults.

| Decision | Safe non-default synthetic rule | Still needed for adoption / production |
| --- | --- | --- |
| Root ownership/discovery | Exact trusted candidate plan and canonical backend protected roots; no scanning, adoption of old trees, new writable default or marker repurposing. Read only. | Authority for destination ownership, lifecycle and restart discovery of installed generations. A candidate's existing purpose remains inactive. |
| Active reader/version/cache | Assessment uses a **fresh separate** `ProviderLibrary(candidate/library)`, never alters current reader/cache. Compare provider/version/raw digest explicitly. | One selector authority for every affected consumer; invalidate old proofs/drafts and derived caches at the same generation boundary; preserve provider B when A changes; startup selection. A raw cache key alone supplies none of these. |
| Library/accounts/profiles transaction | Read canonical state under existing locks and compare original revision; no mutation. | Authorized common commit/recovery model. Existing locks/CAS cover narrower domains and do not establish a transaction merely by nesting them. |
| Removed/changed selected members | Exact set/hash diff; any removed, aliased or changed selected member is a hold. Never drop, rename, expand, reconnect or resolve automatically. | Guided explicit resolution/presentation before a later authorized selection delta. No human acceptance or replacement-ID policy inferred. |
| Last-good/interruption/downgrade/retention | Leave active state and candidate untouched, no retry/delete/resume. Different identity is not automatically newer; do not invent lexical downgrade ordering. | Retention of usable last-good generations, interruption classification and startup recovery, downgrade compatibility and separately authorized deletion. Synthetic failure-cut tests need no live rights, but require an actual transaction design first. |
| Catalogue authority | Existing injected exact release/sample envelopes bind expected content. Reconcile actual candidate using existing function/schema; no new trust marker/key. | Authenticated curated catalogue/origin/transport, distribution/redistribution authority, real sample availability and supported releases. Hashes alone do not answer trust or permission. These are genuinely external trust/data decisions for production. |
| Initial versus configured eligibility | Preserve `synthetic_initial` versus `configured_update`; latter comes only from canonical managed binding metadata, never catalogue/HTTP assertion. Neither means installed. | Initial production selection/enrollment authority and update migration behavior. Do not grant update eligibility to an unconfigured provider or infer global credentials from endpoint accounts. |

Profile compatibility and actual sample/tunnel/DNS/traffic verification remain
separate. Public safety, static inventory and synthetic proof cannot certify them.
No production transport, release, current catalogue content, runtime activation,
live tunnel replacement or normal UI enabling follows from any synthetic rule.

## 4. Commit, recovery and per-error invariants

The eventual transaction needs all of the following; naming its phases does not
implement it or authorize a schema:

1. Capture exact current provider identities, whole-config revision, key identity,
   imported profile evidence, service membership and transaction owner/authority.
   Prepare the full candidate and proposed deltas without changing active inputs.
2. Revalidate complete reader/profile compatibility, exact mapping, account
   ownership and eligibility, cancellation/authorization, cleanup/setup holds,
   original revision and all source identities immediately before commit,
   including after waits and final validation. No silent CAS refresh.
3. Identify **one real linearization point** and how every relevant consumer
   observes it. Account-file replacement plus separate profile renames plus a
   Python reference assignment is three authorities, not one.
4. Startup/recovery must deterministically choose old complete or new complete
   authority, or refuse with an explicit unresolved hold. Never assemble a
   mixed generation or fall back to unselected endpoints.
5. A return/readback failure after possible commit is unconfirmed. Reconcile
   committed authority independently of transient drafts. Never auto-retry,
   auto-delete or claim rollback merely because HTTP/caller delivery failed.

| Error boundary | Required invariant |
| --- | --- |
| Missing/invalid/partial candidate, marker/archive/profile mismatch, links/aliases | No active writes/reader changes; fixed nonsecret refusal. A ready marker alone is insufficient. |
| Untrusted release/unsupported profile | No adoption; content identity does not manufacture provenance or compatibility. |
| Wrong owner/provider, unconfigured update, stale revision, revoked/expired/cancelled authority, cleanup/inflight hold | No commit; original CAS retained, no fallback credentials or source. |
| Endpoint collision/foreign ownership, ambiguous mapping, >128 durable mapping | No subset, namespace invention, chunked account writes or provider-global binding. |
| Removed/changed selected member | Original selected IDs/order/desired/applied state preserved; explicit unresolved hold, no automatic replacement. |
| Prepare/write/readback failure before proven commit | Original config/ciphertext/key/profiles/membership/current reader remain exact; incomplete candidate is unusable, not silently cleaned/adopted. |
| Interruption before commit | Last-good authority stays selected; staged state cannot become eligible by directory presence. |
| Possible commit followed by interruption/readback/delivery failure | Unconfirmed until authoritative reconciliation; no assertion of zero writes or compensating rollback. |
| Corrupt/missing commit authority at restart | Fail closed to unresolved state; no newest-directory/default-reader heuristic or fabricated success. |
| Downgrade/retention request | Refuse unsupported transition; preserve last-good and operator data; no opportunistic garbage collection. |
| Any assessment failure (§6) | Zero mutation by the assessment, including no AccountStore.save/import/reader assignment; no installed success. |

Filesystem atomic rename is not cross-file/cross-process/power-loss durability.
Existing configuration/profile modules document external-writer and Windows
durability limits. Tests must retain those limits instead of claiming a lock
solves privileged writes or power loss.

## 5. Precise decision required from integrator/architecture owner

**Authorize a specific active-generation authority and its persistence/recovery
boundary, or explicitly narrow the requested outcome to nonpersistent reader
inspection.** The latter is not durable adoption.

For a complete adoption contract, the chosen authority must name:

- owned installed root and startup discovery;
- exact durable selector/storage integration and affected consumers;
- how account metadata/ciphertext and imported files join its commit without
  exposing mixed generations, preserving unrelated providers and service members;
- the permitted success deltas (including whether account metadata may change
  while ciphertext stays exact), and old/new/interrupted reconciliation;
- compatibility with existing restart, downgrade, last-good and retention rules.

No existing source establishes these choices. Inventing a new configuration
section, sidecar selector, marker, key or provider-global account record here
would violate the lane's no-arbitrary-schema/policy constraint. Existing
inactive markers cannot be promoted by changing their purpose/applied fields.
An explicitly authorized architecture delta can resolve this in synthetic scope;
PIA rights, production trust and live qualification need not block its design.
They still block their respective production claims.

There is no honest READY adoption transaction to hand BUILD at this checkpoint.
This is a concrete source/interface decision, not a request for network/live
authorization or an excuse to repeat the full status/audit.

## 6. Independent runnable suboutcome — exact adoption assessment

**Proposed backend-only unit, requiring separate integrator write authorization.**
Observable outcome: an explicit caller can submit an existing trusted candidate
and receive its *actual* adoption feasibility/difference assessment against
canonical local state. This is a decision result, not an inactive acquisition
rerun or an installer helper returning hypothetical success.

Input authority: existing immutable typed release/plan, original whole-config
revision and explicit synthetic intent from trusted Python; existing canonical
AccountStore/config/profile-root/current-reader objects. No URLs, credentials,
arbitrary HTTP paths/endpoints/identities, asserted proof or new persisted DTO.
Default absent opt-in performs no candidate work. Do not combine acquisition and
durable modes or mutate either setup instance.

Minimum consumed composition:

1. Call existing `read_candidate(plan.destination, release)`; then consume the
   returned real descriptor and every candidate profile, not cached acquisition
   status. Preserve raw manifest identity distinct from canonical JSON/archive.
2. Derive unique exact canonical endpoint IDs using existing rule; reject
   casefold collisions. Read fresh internal static inventory from canonical
   imported profiles, not browser projection. Classify matching, missing,
   changed or blocked bytes; never import. No permissive parser.
3. Read canonical configuration/account **metadata** and explicit service
   memberships. Report affected selected IDs as holds; identify foreign binding,
   candidate-version binding differences and durable capacity failure without
   decrypting/aggregating provider credentials or calling save. Metadata lookup
   may perform existing key/decrypt validation internally; no new secret output.
   Legacy/implicit membership whose exact affected set cannot be established
   yields unresolved, never “no selected member affected.”
4. Preserve current reader/provider B. Re-read config revision and relevant
   candidate/current-reader/import evidence at the final boundary; any change
   makes assessment stale/unresolved, not a freshened authority ticket.
5. Return detached nonsecret evidence/differences only to trusted Python; no
   private paths/raw profiles/secrets/exceptions, no new HTTP/UI enabling.
   Outcome must always say adoption not performed and runtime unchanged.
   Even a fully identical mapping is only an assessment, never permission to
   adopt later without new final checks and §5 authority.

A concurrent external writer can invalidate this read set: report observation
scope and staleness; do not claim cross-process snapshot isolation. A successful
assessment is not a reusable sample proof, account migration or commit token.

Freeze oracles before the later BUILD: consume a real generated ready candidate;
compare it to matching and changed canonical profile/account/membership fixtures,
including arbitrary mixed selected subsets and unrelated provider B. Observe
exact selected-member holds, raw identity changes, foreign/case-aliased mapping,
unconfigured update, legacy unknowns,129-profile durable capacity, final revision/
profile/candidate drift and default no-op. Every path must preserve exact
config/key/ciphertext/profile/current-reader bytes/state and make **zero**
save/import/transport/activation calls. Include a poison mutation dependency so
a report cannot hide an attempted write.

Use the existing safe pytest harness, generated temporary collections and
canonical provider fixtures in one scoped assessment/consumer round. Carry
unchanged acquisition, reader and account internals by exact versions; reopen
only the affected new caller seam. No full-suite repetition, new evaluator
framework, operational setup or per-case publication. Proposed tests/source
do not exist by virtue of this contract; nothing was executed here.

If this assessment does not immediately inform the authorized §5 decision,
queue it into the eventual integrated adoption BUILD rather than creating a
standalone qualification increment. It is optional independent work, not an
excuse to replace the missing complete product outcome with more test counts.

## Exit

Only this contract-decision document changed. No acceptance obligation is
claimed closed; G00/native, installed/UI/human/live, publication and integrated
G17 holds remain separate. Actual cost/savings unknown. Integrator next action:
decide §5, then freeze/authorize one complete adoption source/test/recovery
contract; optionally authorize §6 only where it resolves that immediate decision.

---

## Addendum A — selected non-default synthetic durable generation proposal

**Current decision: SELECTED FOR INTEGRATOR + INDEPENDENT CONTRACT REVIEW.**
Not implementation authorization, operational acceptance, or a new default.
This supersedes the initial report's request for an architecture-owner decision:
the integrator has authorized proposing the persistence delta here. The initial
report remains historical evidence. **Do not BUILD §6's assessment helper.**

No irreducible contradiction was found for the bounded data-adoption outcome
below. There would be a contradiction if both *unchanged physical configuration
bytes* and *persist a new selection in that same file* were required. That is not
the selected contract: logical legacy configuration/accounts/membership remain
exact, while the explicitly opted-in storage envelope and data selector change.
All original files outside the canonical configuration replacement remain intact.

### A1. Three concrete models against actual consumers

| Model | Concrete authority and reader consequence | Decision |
| --- | --- | --- |
| Generation-root + separate atomic selector + compatibility indirection | Copy config/accounts/profiles/libraries into generation; atomically replace a separate selector. Every `ConfigurationStore`, `BootstrapState`, runtime loader, probe and profile reader must resolve it. Fixed `configuration.json`/`profiles` aliases cannot make both atomic; symlink/junction indirection conflicts with current unlinked-path gates. A root config compatibility copy becomes another writable authority unless every legacy consumer refuses it. | Feasible only with larger relocation/resolver changes and downgrade fencing; not minimum here. |
| **Canonical configuration commit referencing prepared immutable generation** | Keep one canonical `configuration.json` and instance key. Atomically replace that file with versioned envelope containing the unchanged logical config plus one generation reference. One captured file read supplies accounts, service intent and profile/library generation. Root profiles remain untouched historical input, never a second active authority in this mode. | **Selected.** Reuses canonical CAS/replacement, does not relocate/re-encrypt accounts or introduce a second selector/journal. Requires explicit storage decoder and complete reader integration/refusal below. |
| Journaled recoverable multi-file transaction with fenced readers | Durable intent/phase journal; separately write profiles, accounts and library selector. All readers must check journal/ownership and refuse during transition; startup must recover or retain hold after each cut. Old readers need downgrade fencing as well. | Recoverable, not multi-file atomic. More write phases, ambiguity and recovery policy than prepared immutable data + one config replacement. No benefit for this data-only synthetic outcome. |

Current `ConfigurationStore` ignores unrelated dictionary fields; legacy
`RuntimeConfig.from_dict()` also uses `.get()`. Merely adding a generation field
to an ordinary dictionary would let old software ignore it and use root profiles.
Therefore that superficially smaller alternative is **rejected**, not selected.

### A2. Exact useful outcome and success deltas

One explicit trusted-Python **synthetic configured-provider data adoption**:
consume an already ready candidate, copy/validate a complete immutable data view,
commit its selection through canonical configuration CAS, reconstruct the backend
view from disk, and consume the selected provider and exact imported inventory.
This is a durable data-generation transition, not full provider setup, account
migration, live update, or runtime activation. No new HTTP/UI action is proposed.

Permitted successful deltas:

1. A new private immutable generation containing provider-library read sources
   and a full canonical profile snapshot. New candidate endpoint files may be
   added only when conservative static import qualification passes.
2. The canonical config's physical representation becomes the explicit v2
   envelope below (or retains v2 with a new reference). Its ordinary logical
   configuration is unchanged, including **the entire credentials section**,
   all ciphertext strings, endpoint/provider binding metadata, advanced settings,
   listener/service intent, desired/applied claims and exact member lists.
3. Backend data-reader/profile-root selection follows that committed reference.
   Whole-file revision changes and invalidates old drafts, proofs and bound
   control construction; it does not count as a new desired/applied service claim.

Everything else is unchanged: original root profiles and their bytes, key bytes
and key path, candidate tree/markers/archive, provider B content identities,
accounts, membership, authentication and installed defaults.

For this first proposal, existing profile paths must have **identical bytes**.
New paths must be absent without casefold/endpoint-ID collisions. No replace,
delete, rename, implicit provider namespace or selected-member resolution.
Missing/changed previously bound target endpoints refuse adoption; any selected
member whose identity/hash cannot be preserved also refuses. Removed unselected
unbound old files may remain as retained inventory; they are not asserted to be
members of the new provider release. All old selected identities remain exact.
Implicit/legacy membership with unestablished affected scope refuses this opt-in,
not the unchanged legacy mode.

All candidate profiles must map to statically valid complete imported records in
the prepared tree. Bound target entries must map to unchanged bytes in both old
and new source identities, with no foreign-provider collisions. New endpoints
receive **no credentials and no service membership**. For a bounded first BUILD,
admit at most128 candidate profiles, reusing the durable mapping population;
this is an explicit trial restriction, not a reduction of acquisition's10000
limit or a provider-global production limit. Existing unrelated inventory is
preserved within its existing supported bounds.

Accounts remain bound to the exact version/raw digest for which they were saved.
**Do not rewrite those identities to the newly adopted version.** A version
change can therefore leave “data adopted; account binding for this version not
completed.” Existing exact saved-sample lookup must refuse the mismatch; no
provider-global reuse or fake configured-current claim. A future separately
consented sample proof/completion is required to change bindings. This proposal
does not merge that action with acquisition or carry acquisition proof forward.
That explicit limitation preserves exact accounts rather than hiding a migration.

Eligibility remains configured-only from canonical valid managed metadata plus
explicit trusted fixture intent. Initial enrollment, credential persistence and
production provider selection are not silently added. Release/version equality
is allowed only as explicit data reconstruction; no lexical “newer” inference.

### A3. Proposed storage delta — no second control plane

Names/layout below are a reviewable **proposal**, not existing schema or authority
to write files. One shared decoder belongs at the canonical configuration seam.

```text
<instance>/configuration.json              # sole committed selector + config
<instance>/credential.key                  # existing exact key/path
<instance>/profiles/                       # untouched legacy tree, not v2 active
<instance>/provider-generations-v1/<id>/
    manifest.json
    predecessor-configuration.json         # exact prior config bytes, private
    profiles/<region>/<filename>.ovpn      # full copied view, no hardlinks
    libraries/previous/...                 # captured current reader data
    libraries/candidate/...                # exact candidate library tree
```

Default v1 stays an ordinary configuration object and uses the existing roots.
Only explicit synthetic adoption may write the proposed strict three-element
JSON envelope:

```text
["nexus-managed-state/2", <unchanged logical configuration object>,
 {"generation_id": <32 lowercase hex>, "manifest_sha256": <64 lowercase hex>}]
```

Exactly three elements, exact tag/ref keys, strict bounded unique-key parsing;
unknown versions/fields and malformed references refuse. No absolute paths,
key material, user-chosen paths, URL or executable parameters. Generation root
is derived from the trusted existing instance directory, never from HTTP/config
path strings. Storage version is distinct from provider data version.

Proposed generation manifest has exact fields:
`schema:1`, `purpose:"nexus-provider-data-generation"`, `generation_id`,
`predecessor_configuration_sha256`, `provider_sources`, `files`.
`provider_sources` maps each exact provider ID to one of the two fixed source
names `previous`/`candidate`. Only requested A changes source. `files` maps safe
relative ordinary-file paths to SHA256 and byte length for **every** other file
in the generation, including predecessor config and both complete library trees.
No manifest self-hash/cyclic config digest. Refuse undeclared/missing entries,
extra directories, aliases, links/multilinks/special files and unsupported bounds;
reuse existing bounded path/safety rules and define aggregate limits from the
carried library/profile populations before BUILD, not permissive unlimited copy.

Existing multi-provider source data is copied in full into `previous`; candidate
singleton data is copied unchanged into `candidate`. No release-index rewriting,
filtering or claim that a locally synthesized index is the downloaded release.
“Source data” means captured index/provenance and manifest-declared public
profile data for the full provider set, **not** a recursive copy of Python
modules, package caches or arbitrary files beside a packaged catalogue.
For subsequent transitions, flatten the previously selected per-provider sources
into bounded source slots, rather than recursively copying generations or
accumulating nested trees. If more than two distinct prior roots are necessary,
the two-source first-BUILD layout refuses that composition; it must not silently
lose B or rewrite provenance. General multi-update compaction is a later explicit
contract extension, not a reason to build a new library service now.

`ProviderLibrary` requires one explicit non-default source-routing constructor
mode (same concrete type, default constructor unchanged). Its catalogue contains
the captured provider-ID set with A updated; each provider delegates descriptor/
profile reads to a fresh ordinary reader for its manifest's selected source.
Retain per-source original index/raw manifest identity and profile safety; reject
an absent/duplicate/unexpected provider mapping. B's selected descriptor/profile
bytes are exactly unchanged even when `previous` also contains the old A.
Never expose unselected providers from the candidate/source catalogue.
Cache scopes are per pinned generation and child reader, not shared across commit.

The envelope is the only selection authority. Manifest existence, candidate
readiness, directory name, newest version, retained predecessor or memory object
cannot select a generation.

### A4. One commit and exact interruption semantics

The transaction is **single-file atomic selection of prepared immutable data**,
not atomic modification of multiple files.

1. Require explicit synthetic embedding, original canonical revision, no active
   runtime/probe work or outstanding setup/cleanup operation. These are trusted
   fixture/backend admission conditions; this task performs no occupancy check.
   Hold existing instance ownership; serialize commit with canonical control/store
   locks. Do not retain the control lock across slow preparation or any await.
2. Reconcile candidate with real `read_candidate()`. Capture original logical
   state, key identity, current provider sources and inventory. Prepare the absent
   generation create-only, copy ordinary bytes (never hardlink), and qualify full
   profiles/reader mappings in isolation. Do not use `AccountStore.save()`.
3. Retain exact predecessor configuration privately, verify its hash; write
   manifest last. Fsync files and relevant directories where supported. The
   manifest is completeness evidence, not selection authority.
4. At the short final lock boundary, recheck original whole-file CAS, key/source
   identities, all candidate/profile/account/member invariants, exact synthetic
   owner/cancel/authorization and no-inflight/cleanup gates. Reopen prepared data.
   No CAS refresh or silent retry. Invalidate captured transient authority rather
   than transplanting old proof into a new generation.
5. Canonical config replacement with the v2 envelope/new ref is the **sole
   linearization point**. Use the existing replacement/CAS semantics, extended
   only to explicit versioned encoding. No profile renames or account-save phase
   follows the commit. Runtime service revisions remain unchanged.
6. Reopen the canonical file, decode its committed reference, verify manifest/tree
   and construct a fresh pinned backend view. Consume real catalogue, descriptors
   and profile inventory through that view before reporting adopted data.
   Publication of an in-memory view is not a second durable commit.

Failure before replacement leaves original selector/config/accounts/profiles
active; retain incomplete unselected data, no delete/resume/retry. Crash after
manifest completion but before replacement leaves an orphan, not an install.
Crash after replacement selects the complete new generation on restart.
Possible replacement followed by error/delivery failure is **unconfirmed**;
read back actual canonical authority. Old exact revision means not committed;
expected new reference with verified tree means committed data; any other or
unreadable/corrupt result means held, not auto-rollback.

Startup with a v2 reference that cannot be verified refuses the data/control
view; it does not use root `profiles`, packaged library, predecessor config or
another generation. Last-good data and predecessor bytes remain retained for
explicit recovery. No automatic garbage collection, version downgrade, fallback
or live reconnection. An explicit rollback of data would itself require a new
reviewed canonical CAS and matching current config; blindly restoring the backup
would discard later edits and is forbidden.

Atomic visibility is limited to cooperating readers taking **one** canonical
snapshot and pinning its referenced immutable data. Re-reading accounts and
selector independently is forbidden. Filesystem loss/reordering, external writers
and directory-fsync limitations remain separately qualified: no Windows power-loss
durability claim. Predecessor retention does not create automatic durable recovery.

### A5. Actual consumer closure — obey one view or fail closed

The following is a required implementation dependency closure, not a claim that
current source already conforms. Omitting a row invalidates the selected model.

| Current consumers/seams | Required v2 behavior |
| --- | --- |
| `configuration.py` `_read/_snapshot/_transact/rollback` | Shared strict v1/v2 decoder; raw full-file revision; logical config validation unchanged. Preserve v2 ref on ordinary logical edits or explicitly reject unsupported edit; never serialize back to unversioned dictionary. Generic rollback cannot cross storage/generation boundary. |
| `accounts.py` snapshot/load/save/sample lookup | Read logical credentials and selector from the same canonical snapshot; same key path and ciphertext. Exact old version binding remains exact. In first synthetic scope, account writes refuse v2 until separately authorized; no hidden re-encryption. |
| `bootstrap.py` `BootstrapState/prepare_state`; `server.py` Management/create_app, inventory and import handlers | Early storage-version detection before generation-dependent preparation. Resolve one captured view, derive active profile root/provider reader from it, never create/use legacy root as v2 active data. Document/static remain backend-only503. V2 imports/batch mutations refuse; immutable generation cannot receive ordinary writer calls. |
| `provider_setup.py` proofs, mode gates and library; protected catalogue | Fresh generation-scoped reader; cancel/clear old drafts/proofs on revision change; acquisition remains separate. No automatic durable continuation or saved-credential reuse. New v2 backend serves adoption/reconciliation evidence, not completed binding or live status. |
| `service_control.py`, `integration.py` `build_managed_control`, `qualification.py` | Any construction must capture config/accounts/profile generation together. First synthetic scope **rejects v2 activation/control/probe construction** instead of attaching an old-root adapter; no `applied_revision` write or availability claim. Existing unavailable controls stay unavailable, not fabricated. |
| `probe_service.py:156–168`, `probe_broker.py`, namespace probe/worker entry | Probe service currently hardcodes root profiles separately from accounts. First v2 scope rejects before driver/worker/resource creation. Lower-level workers cannot accept a raw path as evidence of a v2 committed view. No operational proof is run here. |
| `runtime.py` `from_config`, `runtime_config.py` `load/from_dict`, `runtime_service.py`, CLI setup/configure/run | Updated direct legacy-runtime loaders explicitly reject v2 before loading credentials, registry construction, sockets or default paths; they do not decode config while dropping generation. Managed v2 runtime support is outside this synthetic contract. CLI writers must reject v2, not overwrite/downgrade it. |
| `state_recreation.py` snapshot/recreate; backup/update/rollback consumers | First scope explicitly rejects v2 before copying/writing destination. A root-profile-only copy would be incomplete. No existing recovery/support claim extends to v2 until generation-aware copying is separately qualified. |
| Registry/profile/import/populator utilities and adapters accepting explicit paths | Never handed legacy root as a v2 active view. Low-level raw utilities are not generation selectors; supported instance entry points must guard them. Synthetic immutable roots cannot be import/populator destinations. Uncooperative arbitrary Python/path access is not controlled by a JSON protocol. |

A captured old view may finish **read-only** data inspection and remains labelled
with its original revision. It cannot initiate mutation or qualification after
commit. No active runtime is permitted across this synthetic transition; supporting
running consumers requires a separate lifecycle contract, not a promise that
refreshing a cache makes active tunnels switch atomically.

This bounded rejection is explicit new opt-in storage capability, not a
production support downgrade: all existing unversioned installations and legacy
formats retain exact behavior. Nevertheless it is a real support limitation:
**v2 synthetic state is not yet a supported ordinary installed instance.**
Do not migrate an existing user instance, advertise low-effort onboarding complete,
or make routine users manage these paths. The eventual supported flow must invoke
the same canonical transaction behind guided controls, not add a second CLI/JSON
workflow.

### A6. Downgrade and external-writer limits

The list envelope intentionally fails existing inspected readers:
`ConfigurationStore._read()` rejects nonobjects; `RuntimeConfig.from_dict()`
calls `.get()` and cannot treat a list as legacy configuration. Updated binaries
must return explicit version-unsupported refusals, not rely on raw exceptions.
This is source reasoning, **not a tested compatibility claim for every old
release**. Actual older artifact consumers must be pinned and refusal-tested
before any downgrade compatibility claim. Old programs that ignore config and
scan root profiles are not converted into cooperating readers by the envelope.

Retain the old format/key/root data for deliberate recovery, but do not launch an
old version against v2 or silently remove the envelope. No compatibility export,
automatic downgrade, default migration or generic rollback is authorized.
Existing releases/tools not proven to refuse must be excluded from v2 support.

Existing `instance_lock()` is OS-released lifetime ownership for cooperating
processes; config/profile locks are process-local. CAS still cannot exclude an
uncooperative writer between check and replacement. Linked-path checks, private
owned roots, immutable-by-contract generations, before/after hashes and failclosed
readback reduce accidental races; they are not a hostile-local-writer sandbox.
No claim that the key, manifest or old config backup authenticates external
catalogues or prevents privileged tampering. Synthetic tests can inject detected
drift but cannot certify arbitrary filesystem/process/power-loss behavior.

### A7. Source boundary, dependency gates and review questions

Proposed source scope for a later **single complete synthetic adoption BUILD**:
paired canonical configuration decoder/transaction, provider generation owner/
resolver (one small module, no journal service), reader explicit source routing,
bootstrap/server/setup consumer binding, account read compatibility and explicit
v2 refusals in the actual consumers listed in A5. Root/packaged mirrors remain
equal. Existing importer/parser/safety rules are reused, not weakened; copying/
static qualification happens only in prepared private data.

Tests would share existing generated candidate/account/profile fixtures and safe
harness: one consumed prepare→commit→fresh reconstruction journey, unrelated B,
exact ciphertext/logical-config/member preservation and new-file-only admission;
fault cuts around generation completeness/config replacement/readback; original
CAS/identity changes; refusal in each old-root/mutating/runtime/recovery entry
point; unversioned parity and old-format downgrade refusal. Freeze exact aggregate
copy bounds and dependency versions before BUILD. No new test framework,
standalone assessment, installed app, network adapter, operational worker or
full-suite repetition merely for this proposal.

Review questions requiring explicit contract disposition, not an owner-unblock:

1. Is **data adopted, prior account identity retained/not rebound** the accepted
   useful bounded outcome? If account binding to the new version is required in
   the same success, change this contract explicitly; never infer authorization
   to rewrite metadata or re-encrypt credentials.
2. Does the complete A5 consumer/refusal closure cover the exact selected source
   and installed entry-point population? Review must reject any unguarded
   old-root reader rather than accept a narrower helper-only proof.
3. Accept the explicit v2 list envelope/nonpersistent legacy-default branch and
   unsupported-runtime/recovery limitations for synthetic fixtures only?
4. Accept additive-only profiles, preserved old inventory, configured-only scope
   and first-transition/two-source restriction? These are declared capabilities,
   not a general update/retention policy or complete provider setup.
5. Are preparation bounds, generation completeness checks and single-file
   readback sufficient for the named local filesystem test scope, with crash/
   external-writer limits retained?

**Current exit:** a concrete selected candidate contract is ready for architecture
and independent contract review, not BUILD or production. Lack of a prior schema
is resolved by this explicit proposal, not treated as impossibility. Review may
refine the smallest affected storage/consumer contract; no implementation,
assessment helper, live authority request, source/test execution, commit or
operational action is performed in this addendum.
