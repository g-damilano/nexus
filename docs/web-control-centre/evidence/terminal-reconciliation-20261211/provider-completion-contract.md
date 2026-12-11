# Provider completion seam — queued contract

Integrator transcription of provider-lane source reconciliation at `847f5232`.
No tests/state/network operations or writes by lane. This does not replace
independent AccountStore candidate validation.

## Concrete integration prerequisite

Protected explicit Settings Continue exists, but completion cannot safely save
binding today without validated imported-profile mapping and raw manifest identity.
Those are source gaps, not automatically PIA/live authority HOLD.

| Source at pin | Available authority / gap |
|---|---|
| src/nexus/providers/library.py:77–140 | Validates index raw-manifest SHA/profile paths/hashes; manifest() returns parsed metadata, not validated raw digest |
| management/provider_setup.py:85–89 | Canonical-JSON digest invalidates drafts; not interchangeable with raw manifest SHA |
| management/profile_library.py:95–175; utilities/vpn_registry.py:175–180 | Canonical endpoint ID region:filename stem; rule alone not proof collection imported |
| utilities/profile_inventory.py:35–45,97–147 | Fresh internal profile/hash/static records usable for exact mapping, not live proof |
| management/server.py:152–179 | UI inventory projection insufficient authority; no browser-supplied mapping |
| tests/provider_setup_fixtures.py:8–27 | Old mock manifest lacks schema/provenance/region/filename; use valid synthetic collection, never fabricate production metadata |

Module paths after the first row are relative to src/nexus/.

## Proposed complete bounded outcome

Protected explicit Continue can save canonical account bindings for an already
imported, fully mapped synthetic collection. No download/import/live verification
or routing activation. Default adapters remain unavailable and shipped catalogue
empty. Presentation must state saved binding, simulated verification, unchanged
runtime—not operational setup complete.

Candidate source boundary: providers/library.py trusted detached descriptor;
management/provider_setup.py completion; server.py trusted internal mapping/root
dependency; static app.js/index labels only as necessary; consistent
provider_settings_integration labels; exact mirrors and focused tests.
AccountStore implementation remains validator-owned unless a concrete defect.

Trusted backend, not HTTP input, supplies provider/version/raw verified manifest
digest and exact endpoints. Existing Continue body operation/provider/revision
allowlist, sessions/CSRF/transport and control serialization must remain.
Canonical AccountStore.save uses staged whole-document revision, existing
encrypted staged credentials and optional binding.

## Non-compensatory mapping/transition requirements

- Derive each endpoint by canonical rule from verified manifest region/filename.
  Require unique unambiguous IDs, actual library profile hash validation and
  fresh static-valid imported record with exact hash. No name-only trust.
- Validate entire collection before one transaction. Refuse missing/blocked/
  changed/aliased/conflicting mapping and >128 endpoints; no silent subset,
  chunked writes, provider namespace or wildcard credentials.
- Recheck authorization/owner/provider revision, draft/proof expiry, manifest,
  staged config revision and setup/cancel holds immediately before commit,
  including after awaited lock. Never refresh CAS silently.
- Synthetic proof stays synthetic. Binding is not provenance authentication,
  live login, installed acquisition or all-endpoint qualification.
- Precommit mapping/CAS/encryption/replace failure preserves bytes and unrelated
  bindings. Postcommit delivery/readback failure is uncertain, not rollback.
- Cancel before commit prevents write; cancel after commit clears transient
  draft only, not durable accounts. Nonsecret GET reconciliation must be
  independent of cleared draft; no automatic completion retry.
- Clear DOM/draft secrets on existing submission/provider/dialog/expiry
  boundaries, and success/consumed-uncertain completion failure. No decrypted
  credential/error reflection or new persistence authority.
- Preserve service membership, other accounts and empty default catalogue.
  UI source changes still require governing design/affected actual-app baseline
  and validation; this contract is not a waiver of owner-artifact boundaries.

Existing controls: test_provider_setup.py:290–329,332–358 and
test_provider_setup_http_integration.py:74–109. Reuse AccountStore validation;
new tests exercise consumed completion seam/negative mapping/proof boundaries.

**Queue:** after exact-version AccountStore and advanced-settings validation;
shared server ownership must be sequenced. Do not modify tested candidate while
independent replay is in progress. Broader downloader/update, >128 atomic account
capacity and real provider verification remain separate concrete gaps.
