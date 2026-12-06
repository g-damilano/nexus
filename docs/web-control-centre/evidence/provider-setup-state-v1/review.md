# Independent review — provider Settings state machine

**ACCEPT_SCOPED_PROVIDER_SETUP_STATE_MACHINE — reviewed source and coordinator-executed synthetic evidence.**

Declared base: `69b1cec123c3e75c275ad788cee4259834e06faa`. Independent reviewer read source, fixtures, protocol/HTTP tests, visual assertions and the initial contract, and computed file hashes. No tests, application/browser execution, SSH, credentials, private provider data or additional agents were used. Base/remote publication was not independently verified.

## Accepted bounded source behavior

- Default empty catalogue and absent verifier cannot stage credentials or initiate setup. Synthetic adapters are trusted Python injection only; HTTP cannot supply adapters, scope or proof.
- Provider/session-owned drafts use the canonical instance key for transient encryption, bounded admission and expiry. No second persistent account store or configuration write is introduced.
- Explicit sample consent precedes the injected verifier. Typed outcomes bind an opaque attempt; current manifest metadata, sample bytes/hash, configuration revision, session authority and proof lifetime gate promotion and continuation.
- Continuation requires a fresh successful sample and a new explicit action. Completion is synchronous, typed and synthetic; proof is consumed before callback. Uncertain completion holds the provider against retry through cancellation or another owner.
- In-flight limits, cancellation signalling, late-result/current-authority checks and a non-bypassable cleanup hold protect asynchronous transitions.
- Protected HTTP routes retain Host/Origin/session/CSRF/body boundaries, recheck authority after body parsing and sample completion, and return fixed nonsecret failures. Logout, other-session revocation and initialisation invalidate affected drafts.
- Settings uses existing components, labelled fields/status, simulation disclosure, backend action flags and revision checks. Secret inputs clear on stage/provider change/close/sign-out; view/session/fetch fences and status refresh avoid automatic mutation retries.
- Canonical and historical copies of the five changed production files are byte-identical at review.

No critical source-level bypass was identified in this bounded synthetic behavior. This is not certification of a future real verifier or installer.

## Final evidence and remaining gates

Coordinator evidence records baseline182 PASS/28.72s, earlier73 PASS/19.34s, and final seven-file combined **311 PASS/29.16s**, native exit0/empty guards. The combined log retains pytest-asyncio configuration deprecation and an aiohttp `NotAppKeyWarning`. After five catalogue test-only additions, a separate library replay records **55 PASS/4.00s**, exit0/empty guards—not a fresh316-case combined result.

Reviewed all three browser reports, replay source, final receipt/results, added catalogue controls and narrow/desktop/completed-state screenshots. Runs1–2 retain keyboard-completion HOLD with12 prior true atoms; run2 shows no completion HTTP request. Run3 records **PASS_SCOPED_SYNTHETIC_DOM**, all17 atoms true: default unavailability, simulation disclosure, sample/completion gates, credential clearing, provider isolation, retained rejection, dirty-edit blocking, no horizontal overflow at360/768/1440, keyboard continuation, cancellation, focus/origin return, unchanged configuration and no foreign requests.

Run3 observes `document.hasFocus()` false before conditional `Page.bringToFront`, true before real Enter activation. Focus and character delivery changed together; this does not establish missing character delivery as the sole original cause. No DOM-click substitute was used for completion and the production source was unchanged. Screenshot review supports explicit simulation disclosure and shared visual grammar; the long Settings dialog scrolls vertically and is not full usability/accessibility acceptance.

Independently rehashed production files still match the accepted source and their historical mirrors. Reported frozen-candidate hashes match these reviewed production identities. Reviewer assessed supplied executed evidence, not independently executed tests/browsers. The replay script is accepted as this bounded synthetic evidence producer, not a general browser qualification framework or a packaged product.

Persistent multi-provider accounts, minimal-profile retrieval, real sample login, full-library installation, downloads/updates and actual VPN cleanup are not implemented or accepted here. Source-copy replay is not installed-wheel, visible-browser, full accessibility/200% zoom or human qualification. No runtime activation or installed changes are authorized.

PIA redistribution rights,35 invalid legacy CRLs, provider compatibility, application-wheel, native-method, human and full-product holds remain unchanged. Keep held data private and the shipped catalogue empty.

## Reviewed SHA256 — raw workspace bytes

Production paths below have identical `nexus/` historical mirrors.

| Path | SHA256 |
|---|---|
| `src/nexus/management/provider_setup.py` | `9f63d75f48babb68109c333052f5819e2643ac191bc077f2bac381c370f621de` |
| `src/nexus/management/server.py` | `6e956ac8fcf5db1425c37f874f1b6af15e19f92be2fd1fb24a2652363e0d915f` |
| `src/nexus/management/static/index.html` | `4c8f25f74ffdf6f7bf643108c688ed0d3131236c43c0bc0382db3567c8c74dce` |
| `src/nexus/management/static/app.js` | `53762619ed047138d637a31f04fa0727c2b48fe784a0ca0bf02a28c2608ccf9e` |
| `src/nexus/providers/library.py` | `f218c2e5529c6b3282c13ab1464b306f08b11396dc4f5ded9dd7a4eec658983a` |
| `tests/provider_setup_fixtures.py` | `48ea4c90f6986a54607a955a0acce55a07c8c568c1500f7014b5907fb88a3b00` |
| `tests/test_provider_setup.py` | `e496965bf191b98714255937a0fbedf68cfeaf5151ea031a6de6df2d8e473093` |
| `tests/test_management_service_control_http.py` | `da7eec49f5804b3e3fc6dcc3142b1c8a426be8509886a80d0c79da58ec16579e` |
| `tests/test_management_visual_contract.py` | `248f0b0bb27cc8b4d7a34a9fba23db87e66f926445856581c3de43e3d503dd97` |
| `tests/test_provider_library.py` | `d513f123ecb5bba93fd3a0505b829627687fc715e7f73191d5026b3ad6ef2db3` |
| `scripts/provider_setup_browser_trial.py` | `cf02bf47d7a90fd57f29431eaaa54bae0e93459454db68736013b9aeef9a7b3b` |
| `docs/web-control-centre/provider-setup-state-v1.md` | `61cee8d9270c9ef7aff8685cded493817b402e3f35d7999c944efb1d9efa1aec` |
| Evidence `results.json` | `9eb150556279e721aba6582ae6f691b5aca36f334b7ecb1d9acd913e61d31ca8` |
| Evidence `browser-1.json` | `575de7c278485999298a4bcc60525d504b6c0f90a760c71771fbd43d865a605c` |
| Evidence `browser-2.json` | `c859a994f157f723e30fbf946a3db3212770dc70766260ae417cf692b3fc63cd` |
| Evidence `browser-3.json` | `e3b80bc282acfff087524bd230dc2a1279606613b713042fd8c1bd6ed3280665` |

Only owned source/synthetic fixtures/redacted documentation are eligible for the scoped checkpoint. No critical source/evidence gap was identified within that boundary. Coordinator retains staged-tree/private-data exclusion, feature commit/exact remote readback and README-only default-branch discovery responsibilities; publication has not been independently observed here. No data release, deployment, live operation, native-method certification or full-product acceptance follows.
