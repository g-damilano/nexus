# Inactive acquisition frontier — 2026-12-11

Returned provider EXPLORE report at `ee762047`. Read-only audit; no execution,
writes, network, real credentials, state or installation actions.

## Governing source and alternatives

provider-libraries-v1.md:30–58 requires sample before full setup, isolated
configured-provider updates, validated identity/version/hash/path/safety and
last-good/selection preservation. Its174–188 curator/exporter consumes an
already obtained ZIP; it is not downloader/importer/activation.

providers/library.py:77–148 now exposes verified raw identity, not authenticated
provenance. Packaging marked-workspace/candidate-selection and recreation
disjoint-destination primitives are precedents, not provider installation policy.
Completion still requires already imported profiles and simulated proof.

- NO_CHANGE leaves acquisition absent.
- Unused ZIP helper is not complete delivery.
- Replacing packaged/live libraries invents unapproved activation policy.
- Candidate-only coherent outcome: trusted injected transport → separately
  validated minimal sample → current setup proof → full inactive collection →
  actual ProviderLibrary readback. No production selection/profile/account
  mutation, HTTP/UI enabling or built-in network adapter.

## Interfaces to freeze before BUILD

1. Explicit trusted-Python configuration, none by default: injected transport,
   release provider/version/raw manifest digest, archive hash/bounds and separate
   minimal-sample identity. No arbitrary URLs, redirects or credential forwarding.
2. Frozen owner/provider/release, authorization/cancellation callback, absent
   destination under caller-owned candidate parent. Update eligibility derived
   from canonical configured-account metadata, not HTTP/catalogue assertion.
3. Independently retrievable sample envelope and real acquisition-proof consumer.
   Existing setup reads sample from an already present full collection; that
   does not satisfy pre-full acquisition ordering.
4. Full transport must not occur before current matching server-owned proof,
   confirmed cleanup and explicit synthetic verification. Recheck identity,
   authorization/expiry/cancel around awaits; different version invalidates proof.
5. Setup must actually invoke acquisition and read candidate through real reader
   descriptor/profile APIs. Downloaded candidate is not imported endpoint data
   or completed durable binding. No unchecked verified=True/callback-success proof.

## Archive and workspace invariants

- Curated release layout, not upstream curation ZIP layout. Exact provider/
  version/index/raw manifest and every profile hash; permitted provider set
  must match requested provider. Existing multi-provider exporter does not
  define a single-provider acquisition format automatically.
- Validate raw ZIP spelling including orig_filename; reject traversal/absolute/
  drive/UNC/backslash/dot/reserved/casefold aliases, duplicates, links/special/
  encrypted/unsupported members, undeclared files and malformed data.
- Bound compressed bytes/count/per-file/total expansion with actual bounded
  reads, not metadata trust. Hash-valid unsafe profiles still refused.
- Reuse packaged public-profile safety authority without importing scripts into
  runtime; any extraction must preserve curator/exporter behavior and fixtures.
  Do not upgrade qualification_required/not_run compatibility/live labels.
- Explicit absent disjoint destination, reject linked/junction ancestors and
  package/live-state adoption. New purpose/version marker applied:false and
  incomplete state, create-only private ordinary files.
- Candidate ready only after complete real-reader readback. Failure/cancel
  retains marked unusable partial candidate with fixed reason, no broad
  recursive cleanup. Existing library/accounts/profiles/members untouched.
- Do not infer cross-platform power-loss durability from rename alone.

## Production/update UNKNOWNs — not supplied by this candidate design

1. Writable provider root, package/instance ownership and startup discovery.
2. Active reader/version/cache selection.
3. Transaction across active library, accounts and imported endpoint files.
4. Approval/presentation of removed/changed selected members.
5. Last-good/interrupted activation/downgrade/retention/deletion policy.
6. Catalogue authority, sample envelope and single-provider release format.
7. Initial selected-provider eligibility versus configured-only updates.

These are source/interface prerequisites, not blanket PIA/live authority holds.
No activation BUILD contract is claimed established.

## Required candidate oracles and sequencing

Real setup invocation/reader consumption; sample-before-full call order;
foreign/stale/expired/changed/late/cancelled proof refusal; configured-provider
isolation; provider/version/archive/manifest/profile identity rejection; ZIP
escape/alias/link/bomb/size negatives; profile safety≠runtime compatibility;
existing/unmarked/linked destination refusal; write/readiness fault preservation;
default no transport/acquisition and unchanged unavailable UI/server behavior.

Freeze sample/release and workspace interfaces first; then one inactive
acquisition BUILD, not detached helpers or claimed installed update support.
Shared library/setup/server source is currently under exact-version validation:
do not mutate that composition. Integrator must sequence the next source owner.
