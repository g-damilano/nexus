# Independent review — owned provider-library safety foundation

**ACCEPT_SCOPED_OWNED_PROVIDER_LIBRARY_SAFETY_FOUNDATION**

Static source review only, against declared base `06234cc02b7175b4a85a9b06b5b66527e090af59`. No independent tests, CLI execution, host access, credentials or live VPN.

## Accepted scope

- Owned generic curator with explicit declarative option/argument policy and typed public certificate/CRL validation.
- Original ZIP-path validation, Windows reserved-alias refusal and fresh-output envelope checks.
- Bounded ordinary-file reader with linked-parent refusal, strict schema/version/hash validation, fixed errors and copied public manifests.
- Data-only exporter revalidates profiles and index/manifest consistency before output.
- Empty public catalogue and synthetic fixtures only.

**Copied PIA data is NOT approved for publication.** Redistribution basis remains unresolved;35 legacy CRLs failed strict parsing in the reported private audit. Keep the full collection private; neither the other2768 profiles nor prior archive/hash passes establish permission or compatibility. No relaxed crypto, silent repair/subsetting or data release is accepted.

Final coordinator evidence records **50 PASS / 4.11s / exit0 / empty guards** for `tests/test_provider_library.py`, plus successful developer CLI `--help` import/parser preflight without profile/state reads or downloads. The86 inventory cases are carried unchanged from the earlier132-case run—not a fresh136-case result. Reviewer read the receipt/results and rehashed frozen source; reviewer did not execute these checks. The application-wheel build remains separately held.

Settings multi-provider accounts, minimal sample login, full-library setup/download and automatic updates remain unimplemented by this foundation. No installed state/authentication, shared engine or runtime parser changed; no connectivity or release qualification.

## SHA256 — reviewed raw workspace bytes

| File | SHA256 |
|---|---|
| `scripts/curate_provider_library.py` | `e0ba394c72615b2a06ee8a10cf7087c4eb1dbd6f73dad8262263e5b102cbea5b` |
| `src/nexus/providers/library.py` and mirror | `a68adbb1bb72cf5dff3ef762eb750df4ae832e88b26bacea447dce661641f141` |
| `tests/test_provider_library.py` | `ebaef3e08a8134c0c70aba02e43793183d9f9b7b88d261b9d066dd548572a024` |
| Empty `index.json` and mirror | `3166060a47d66f0997c5f2798c591996a3e89ba0dacf2a97d9a82b113ff93344` |
| Provider README and mirror | `4673b207de34c2875934c7dc86ed7b07deed7e7d4aa7489cc6631b4b00c5a1e4` |
| `pyproject.toml` | `69d7e208ada3b303e6a6c089de53cd335da0bd209c001bbb89884ac986aa2c78` |
| `docs/web-control-centre/provider-libraries-v1.md` | `29316bf3f03825499a491ab94a51dcc7a133da36f0f6feb7ab94d4e934a686f3` |
| `docs/web-control-centre/evidence/provider-libraries-v1/results.json` | `19acaf94e1a13fb3045559d7710f286d74b905af769910967d4a30d8d36c3249` |

Acceptance applies only to owned code/synthetic fixtures/redacted documentation. Coordinator must verify no held data enters the staged commit or package inputs, preserve private custody and unrelated drafts, and verify exact remote blobs plus documentation-only default-branch discovery. This review confers no legal clearance or general installer/updater/human/live-product acceptance.
