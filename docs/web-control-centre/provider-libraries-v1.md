# Versioned provider connection libraries — active implementation

**Next implemented slice:** [provider-specific Settings state machine](provider-setup-state-v1.md)
adds protected API/UI gates and actual synthetic browser replay. It does not
implement real verification, persistent provider accounts or downloads/updates.

**Current publication boundary:** only owned generic tooling/reader, synthetic
fixtures and this redacted receipt may be checkpointed. The copied PIA collection
is retained privately and is NOT included in the repository or approved for
redistribution. The packaged catalogue is deliberately empty pending permission
and data/compatibility qualification; do not present it as available PIA setup.

Base `06234cc02b7175b4a85a9b06b5b66527e090af59`. Latest author direction:
provider setup, not manual profile handling. Start with PIA. Maintain curated
provider collections in Nexus GitHub as versioned software data libraries.
Use the standard OpenVPN format and one generic importer rather than bespoke
provider integrations. Keep credentials installation-private, encrypted and
persistent; never include them in GitHub or library releases.

## Corrected evidence and intended complete journey

The earlier inventory missed PIA: its provider-name heuristic omitted PIA and
privateinternetaccess. That was a recovery failure, not missing user input.
The existing `src/nexus/utilities/vpn_populator.py` defaults to
`https://github.com/Lars-/PIA-servers`; README also shows that source. No need to
ask the operator for provider identity again. The preserved332-profile old-host
observation remains historical; the current upstream snapshot is a separate
population, not proof all those endpoints are live.

Normal journey: Settings → select provider → enter service credentials once →
obtain the provider's minimal sample profile → explicitly test the login on that
one isolated sample connection → only after success complete the provider's full
library setup → guided location/individual endpoint selection and normal use.
The sample stage must distinguish credential rejection from DNS/network,
unsupported profile, tunnel and uncertain outcomes; no fake success from HTTP200
or static validity. Cancellation/failure must not disturb existing providers.
An actual sample connection needs the appropriate explicit operational authority
and private credential handling; this feature requirement does not trigger a
live VPN test on the current installation.
Settings is provider-specific: each provider has its own saved account, library
version, sample-test evidence and state. Multiple providers may coexist, without
overwriting another account/library or widening a service's endpoint membership.
No normal file upload, repeated credentials or SSH/JSON editing. Providers label
collections and credentials; they do not require separate import engines.
OpenVPN is the current connection format, not a claim that WireGuard and every
provider authentication mechanism are interchangeable.

After setup, track the installed provider-library version and check the curated
Nexus release catalogue for newer versions. Provider changes can trigger a new
**data-library release independent of the application version**. Download only
configured providers. Validate identity/version, hashes, safe paths, profile
safety and compatibility before activation. Preserve the last known-good library,
credentials and selected endpoint identities on failed/interrupted updates.
No automatic widening to newly added endpoints, silent deletion of selected
members, unapproved reconnect or live-tunnel replacement. Display removed/stale
members and require explicit resolution. A successful download is not live
connectivity or human acceptance. Actual release publication remains separately
authorised; this source work does not publish a GitHub Release.

## Current bounded slice

Build the versioned public-data foundation first: provider folder tree, pinned
source commit/archive hash, per-profile hashes, complete manifest, generic
read-only library access and package-data inclusion. Preserve original public
profile bytes and provenance; never import retired credential/key material.
Curation rejects private keys, account-file references and executable directives
before creating the output collection. It is not a runtime compatibility bypass.

Upstream currently has no license file/reported SPDX license. Preserve attribution
and source headers; do not relabel upstream material under Nexus's proprietary
license or claim legal clearance. Any wider redistribution/release terms remain
explicitly unresolved. Public OpenVPN connection data is distinct from private
accounts. No upstream application code or README is copied into the collection.

Existing conservative `ProfileInventory` remains authoritative for import. Raw
legacy PIA profiles contain options outside its currently qualified subset
(including `tls-client`, `compress`, `disable-occ`). Do not weaken that parser or
silently rewrite the collection to make an import test green. Compatibility
curation/qualification is a required follow-up before effortless running can be
claimed. Source-copy completeness is not operational provider onboarding.

Initial snapshot curation safely stopped before creating output:35 public PIA
profiles contain inline `crl-verify` certificate revocation lists, in addition to
the2803 public CA blocks. Correct the public-data gate to accept those explicit
public blocks while retaining private-key/client-material/executable rejection.
Preserve this negative result; no application parser or runtime limit is relaxed.

Corrected curation retains2803 exact public profiles across209 locations from
`Lars-/PIA-servers@324467198952a6e9662d5118f789610bfb28e675`,
archive SHA256 `7ae33f6a34ecaf3e57e78d8ad45ece6995f2ffec85f616b952cba930499af96a`.
Library version `2026.12.06.1`; all profiles remain compatibility-unqualified.
Initial combined library/inventory tests:107 PASS/1 FAIL/29.90s, guard[],
native exit1. The backslash ZIP-member fixture was normalized by Windows
`ZipInfo` construction, so the intended unsafe spelling did not reach the
production guard. Correct only that fixture to preserve the raw malicious
member name; retain the same rejection oracle and unchanged production parser.
That bounded fixture correction still failed:107 PASS/1 FAIL/11.49s,
guard[]/native exit1. Further inspection identifies the earliest cause in the
**curation guard**, not another fixture: `ZipInfo.filename` is normalized on
Windows while reading too; `orig_filename` retains the actual archive spelling.
Correct the production member gate to validate original, unnormalised path
components. No second harness expansion or weakened oracle. Re-review that
material path guard and rerun its affected cases before publication.

Corrected path-gate replay:22 PASS/7.65s/native exit0/guard[] in
`tests/test_provider_library.py`, including all2803 current profile hashes,
byte-equal mirrors and public-data checks. The unchanged86 inventory cases
passed in each earlier combined run; not relabelled as a new full replay.

An offline application-wheel build stops before metadata:
`setuptools.build_meta` is unavailable in the retained interpreter, native exit2.
No dependency install, network package resolution or build retry. Package-data
declaration is implemented but application-wheel consumption remains HOLD.
The independently versioned library has a data-only ZIP producer in the same
curation module; its manifest/profile validation precedes output creation.
This does not publish a Release or depend on an application-wheel rebuild.

New data-only archive cases:2 PASS/22 deselected/0.09s/native exit0/guard[].
Actual archive/fresh-reader replay passes2806 exact entries (2803 profiles plus
index/manifest/provenance), SHA256
`586663b40c227b9cbbd57454b675f57d33dcccc255a85f4519b73e9a2ce5c544`.
All2803 profile hashes reopen correctly in a fresh temporary library. No profile
is imported into an instance, credential saved, connection started or Release
published. See [replay results](evidence/provider-libraries-v1/results.json).
Original archive, candidate ZIP and raw replay logs remain in operator-local
`H:/NexusQualification/provider-settings-v1/`, not a downloadable release.

Independent static review accepts
**ACCEPT_SCOPED_OWNED_PROVIDER_LIBRARY_SAFETY_FOUNDATION** for owned code,
synthetic fixtures and redacted documentation only:
[sanitized review](evidence/provider-libraries-v1/review.md). It does not clear
copied data, sample login, automatic setup/update, application packaging or live
operation. Exact source readback/default-branch discovery remain publication gates.
Provider-level persistent account binding, Settings-driven library download,
update scheduling/recovery and actual supported connection replay remain active
implementation obligations, not delivered by a new folder alone.

### Independent HOLD and owned-code safety correction

Independent review held publication on unresolved redistribution basis and
concrete source gates: incomplete executable/private-material classification,
unvalidated inline public blocks, linked/special/unbounded reader inputs and
schema gaps, exporter hash-only admission, and Windows reserved-device names.
No copied data was pushed. Preserve both original2803-file mirrors/indexes under
operator-local `publication-hold-20261206/` inside the custody directory above;
pre-correction source/tests are preserved in its `source-before-safety/`.

Owned corrections now use an explicit reviewed declarative-option/argument
allowlist, actual PEM X509 certificate/CRL parsing with whole-block matching,
reserved-name refusal, bounded ordinary-file reads/parent-link refusal,
schema/version/canonical `.ovpn` validation and fixed failures. Export reuses
the public-data gate on hash-valid bytes and revalidates captured metadata before
creating output. Runtime ProfileInventory and live settings remain unchanged.

The full-copy test is retained in private pre-correction custody, not silently
waived. The public test now explicitly proves no held provider files are shipped;
all owned functional controls use generated synthetic certificates/CRLs and
profiles. Private dataset qualification remains a separate held obligation.

Fresh owned library + unchanged inventory replay:132 PASS/8.03s/native exit0,
guard[]. Subsequent fixed-reason CRL rejection control:1 PASS/46 deselected/
3.87s/native exit0/guard[]. These are separate populations, not a fresh133-case run.
Final owned-library replay after reserved-stem alias correction:
**50 PASS/4.11s/native exit0/guard[]**. Existing86 inventory cases are carried
from the preceding combined run, not replayed again. Developer curator `--help`
also passes the packaged-source import/parser prerequisite without reading
profiles, installation state or contacting a download service.
Actual private audit reopens all2803 hashes:2768 pass stricter public-data
admission;35 legacy CRLs fail ASN.1 parsing. No revocation list is removed or
silently repaired. These profiles require corrected upstream material and
compatibility qualification before a release. Permission and data-quality
holds are separate; passing source tests resolves neither.

## Reproduction and gate boundaries

Supported local Python3.12.10, `scripts/safe_pytest.py`, packaged `src/nexus`
imports and existing offline guard. Curator accepts only a pinned, already
obtained public source ZIP; it neither downloads arbitrary URLs nor touches
installation state. Its output root must be absent. `build_data_archive(root,
output)` verifies the data library and creates an absent data-only ZIP. The
application's generic `nexus.providers.library.ProviderLibrary` reads a chosen
collection and hash-verifies exact bytes/version before returning a profile.
The helper is not a compatibility authority or automatic updater.

Profile files are marked binary in both `.gitattributes`; manifests/index use
LF. Preserve hashes across Windows checkouts. Existing source/runtime/bootstrap,
encrypted account persistence, engine membership and installed sessions are not
changed. New data is not automatically imported or activated.

G00 retains native-method/source-permission holds; v0.3 pinned authority and
recovered original method custody carry from ND-01. Parent executes bounded
product/architecture/developer/validation roles; separate static review must be
distinguished from independent execution. G06/G09 apply only to named curation/
reader/data tests, not sample-login or live operational proof. G07/G13–G15,
application-wheel acquisition/lifecycle, full setup/update workflow, human,
live-routing and integrated G17 remain HOLD. G16 requires exact authorised
feature readback and README-only discovery; do not publish held material.

Approach choice: implement the user-requested standard-format curated data
dependency instead of bespoke provider APIs, unrelated ND-02 work or disabling
existing profile safety checks. Reuse the canonical account/import/qualification
services in the subsequent Settings integration. Original curation/fixture/guard/
build failures are retained above; no hidden retry or relaxed safety oracle.
Actual active/wait/token/provider costs UNKNOWN; test seconds are not human
effort or evidence of improved throughput.

The interrupted ND-02 effort only executed its unchanged49-test preflight
baseline: PASS/0.08s/native exit0/guard[]. No ND-02 source was changed. Retain that
result externally; provider onboarding is the author's new active priority.
