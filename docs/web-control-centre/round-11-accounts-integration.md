# Round 11 — canonical accounts and trusted runtime integration

Receipt: NEXUS-DEV-20261203-11. Owner: `feature/web-control-centre-v01`.
Recovered checkpoint: `229fa22ccee99e48f6fb68ac5c61100d182909ff`.
Scope: functional encrypted configuration and offline integration, not VPN use.

## Recovery, authority and bounded choice

Recovered AGENTS, handoff, active goal, UX/endpoint requirements, deployment
specification, design assets/index and round 10 publication. Exact remote feature
head matched the checkpoint above. Local CI/probe files and tracked log changes
were preserved and excluded from source staging.

Authenticated recovery again verified the pinned orchestration directive,
SHA-256 `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`,
and the separate method recovery index,
SHA-256 `e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Private source stays outside this repository. Original CALR_ROUTE/RVR_CALR
custody and unresolved current/native authorities remain as recorded in
`method-authority-recovery.md`. Actual substitute: bounded requirement/architecture
comparison, independent security counterexamples and synthetic integrated replay.
No native-method certification, complete history or convergence claim.

Fresh frozen baseline: **265 passed**, zero guard events, exact six-file command
and checkpoint in `evidence/round11/baseline.log`.

The next missing dependency is account configuration and correct runtime binding,
not another control redesign. Saving desired credentials must not imply account
authentication, live evidence, runtime replacement or execution permission.

| Alternative | Outcome / lifecycle cost | Decision |
| --- | --- | --- |
| NO_CHANGE | Browser cannot configure accounts; embedders still bind runtime manually. | Retain as baseline, insufficient functional progress. |
| Extend canonical configuration and existing encryption/credential store | One atomic revision, same legacy-compatible runtime schema, existing instance key; explicit guarded integration. | Selected. |
| Separate account database and parallel runtime/qualification engine | New ownership, migrations, synchronization and recovery machinery. | Rejected for this bounded slice; no demonstrated necessity. |

This comparison is architectural/qualitative, not measured comparative usability.

## Obligations, interfaces and ownership

R11-01: Persist only encrypted username/password entries in the same
`configuration.json`, using the existing private instance key and existing
runtime credential schema. No inline/fixed key, plaintext secret file, silent
key rotation, legacy migration or credential-source change.

R11-02: Apply credentials only to explicit endpoint identities. No new region,
wildcard or implicit fallback account assignment. Public account metadata exposes
only target identity, configured state and opaque revisions, never username,
password, ciphertext or key paths. Newlines/NUL and oversized inputs are rejected.

R11-03: Reuse canonical configuration CAS, atomic replacement and the same
control mutex. A credential save changes desired configuration only. Running
instances keep their bound credentials until explicit stop/rebind and fresh
qualification. Existing retained cleanup must stay reachable.

R11-04: Trusted Python loading returns a fresh canonical `CredentialsStore`.
The managed runtime factory binds the exact saved configuration, actual library,
account material and environment revision without starting any service. Legacy
CLI/default parsing remains compatible; absent/empty managed services must not
activate legacy default listeners.

R11-05: Runtime setting/credential/library drift invalidates activation. Cleanup
uses retained authority, not newly saved account material. Authorization is a
separate trusted decision, default false. Qualification is separate typed,
process-local evidence; absent/unverified/stale/mismatched proof fails closed.
HTTP callers cannot supply proof, authorization, a runtime factory or live-mode
claims.

R11-06: Browser account configuration is guided and uses explicit target
selection. Secrets are blank on entry, never displayed back or placed in browser
storage, and cleared on submission/error/signout. Preserve service drafts and
selection after failures; do not retry an uncertain credential write automatically.
Account-fetch failure must not hide retained Stop.

R11-07: Preserve profile compatibility, membership and shared-tunnel safety.
Account storage does not relax blocked script/auth-file/profile directives or
turn static inventory into live eligibility. Unsupported account/profile
onboarding and actual verification remain explicit holds.

Parent owns coordination, integrated account HTTP → factory → canonical runtime
tests, frozen/installed replay and custody. Separate agents own account storage,
trusted runtime integration and HTTP/guided UI respectively. Independent review
owns adversarial boundary checks. Parent execution is not independent review.

## Implementation boundaries

`AccountStore` wraps the existing `ConfigurationStore` rather than introducing
another state file. Managed entries use the existing encrypted credential fields
and an explicit management-version marker. Legacy/foreign credential ownership
is read-only until a separate qualified migration. Account save never returns a
configuration rollback capability containing prior state.

`build_managed_control` is a trusted Python embedding seam only. Default bootstrap
does not call it. It reuses canonical parsing and the existing `NexusRuntime`,
adapter, executor and credential store. The registry-injection constructor seam
is additive; the legacy path retains its defaults. A process-local qualification
registry stores trusted typed claims, not acquired observations or a new proof
issuer. Positive fixtures explicitly label simulated live claims.

Existing account/profile import holds are not waived. In particular, profiles
with blocked credential-file/auth directives do not become statically valid
because an account entry was saved. No real account authentication, tunnel,
DNS or traffic probe is performed here.

## Early review and execution observations

Parent review found the initial account-revision helper also hashed unmanaged
legacy credential sections, potentially deriving a new public account revision
from plaintext secrets. It now returns fixed `legacy_unmanaged` / `unset` markers
outside managed encrypted state; managed revisions hash ciphertext metadata.
The existing whole-configuration CAS revision is unchanged. Regression tests
verify different legacy secrets retain the same account marker while preserving
their original raw configuration bytes and distinct CAS revisions.

The account component agent reports 126 passing account/configuration tests
after that correction, zero guard events. These are overlapping development
populations, not final combined or installed acceptance evidence.

Parent review also identified the executor's legacy shared/environment DNS-cache
default as unsuitable for a newly canonical managed factory. An additive runtime
constructor option now binds managed DNS state to the configuration instance's
`dns-state.json`; legacy callers retain their old default. A synthetic foreign
cache is neither loaded nor changed. Path mutation invalidates activation.

Activation-only settings/secret guards must not trap cleanup. The bound adapter's
Stop uses the original retained metadata/authority, not strict activation
validation or newly saved credentials. The independent reviewer confirmed this
separation with secret mutation plus account-key loss, as well as stale-proof
rebind, authorization revocation/errors and constructor-setting counterexamples.

Independent review added 19 adversarial cases. Its final HTTP/factory/review/
integration population passed 130 tests, zero guard events. Scope was bounded
source and offline execution, not independent actual-browser qualification.

Parent's first five-file integrated replay passed **197 tests**, zero guard
events (`initial-integrated.log`). Its account HTTP → trusted factory → canonical
runtime scenario uses fake listeners/OpenVPN processes only. Saving credentials
does not enable default runtime control. After trusted rebind and an explicitly
simulated proof, account rotation leaves the active runtime's old credentials
unchanged, rejects stale reconnect, and still permits retained Stop.

The installed browser harness additionally exercises shared credential-field
clearing, dirty service drafts, metadata outage and fresh-manager persistence.
The prior control harness now checks that an account-metadata outage leaves a
retained Stop reachable. Actual screenshots are captured only after secret
fields have been cleared.

Final frozen source uses command-local `core.autocrlf=false` / `core.eol=lf`,
with every executable input compared directly to its Git blob before testing.
This improves the proven round 10 source-custody procedure without changing
global Git settings or treating newline conversion as raw-byte equality.

## Final validation and reproduction

Frozen executable tree: `4e9a2c06a3ca842df5f3e4f209d6cf248320307a`.
Raw Git inputs, frozen files, all **72** package files and the installed wheel
matched exactly; no newline normalization is hidden in that assertion.
Wheel SHA-256:
`915988b522838f77392fa3aea5d17e8f95aa40b20be29e191944fea4dcda435b`.

| Population | Actual result | Evidence |
| --- | --- | --- |
| Full guarded source regression | **1093 passed, 1 retained Windows interface-binding failure, 5 skipped, 4 reviewed capability deselections**; zero guard events | `evidence/round11/final-regression.log`, `final-population.json` |
| Installed account/control/runtime/configuration/adoption replay, explicit 15 files | **469 passed**, zero guard events; actual isolated installed imports | `final-installed.log`, `final-package.json` |
| Installed account UI | **7 scenarios passed**; secret clearing on failed/successful saves/signout, preserved dirty draft, stale-save guard, fresh-manager metadata, no secret browser storage, keyboard order and independent metadata outage | `accounts-browser.json` |
| Installed control UI | **16 scenarios passed**, including account metadata outage with an actual retained Stop; fake adapter/proof acquisition only | `control-browser.json` |
| Unchanged prior import/editor/browser replay | Functional create/edit/import/conflict/rejection/retry/refresh/session recovery passed, installation identity/key preserved; 20 prior render checks passed | `compatibility-browser.json` |

Exact selected source denominator: **1099**. Manifests pin source blobs, raw
SHA-256 values, node IDs/counts, Python/dependency versions and wheel identity.
These populations overlap; do not sum them or count repeats as convergence.
The retained Windows failure was not removed or newly marked skipped.

Nine actual installed account/Control/action-review captures at 360×800,
768×1024 and 1440×900 had no page overflow, unnamed controls or undersized-target
heuristic findings. SHA-256 screenshot/layout manifest: `browser-artifacts.json`.
Parent inspected actual 360×800 and 1440×900 account renders: canonical styling,
wrapped identities and blank secret fields were visible. Edge 158.0.4370.45.
Actual 200% browser zoom, full contrast/screen-reader coverage and subjective
operator usability remain NOT_RUN/unqualified. DOM handler dispatch is not
pointer/file-picker usability; keyboard Tab/Escape checks use browser dispatch.

Reproduce only with new disposable synthetic state in approved private storage:

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <raw-Git-frozen-source>
python -m pip install --no-deps --target <private-install-outside-checkout> <wheel>
python -m scripts.management_accounts_browser --installed <private-install-outside-checkout> --browser <Chromium-family-executable>
python -m scripts.management_control_browser --installed <private-install-outside-checkout> --browser <Chromium-family-executable>
python scripts/replay_management_candidate.py --stage <frozen-wheel-stage> --state <new-private-synthetic-state> --browser <Edge> --port 19765 --exercise-upload
```

For the final compatibility command initialize only the disposable state using
the installed `prepare_state()` first; use a free numeric loopback port.
The other browser harnesses allocate their own synthetic state. Browser guards
permit only the exact owned browser launch and fixture/CDP loopback traffic;
they are defensive allowlists, not an OS sandbox.

For installed pytest use the frozen unchanged `safe_pytest` launcher with ROOT
at frozen tests and SRC at the isolated installation, with the explicit files
in `final-package.json`. Build source from the staged tree using command-local
LF archive settings, compare each source input with its Git blob, then compare
wheel and installation bytes before executing. Do not publish private state,
keys, credentials, raw logs or browser profiles.

## Gates, objective verification and frontier

Requested next step → delivered: canonical encrypted browser credential
configuration, real trusted factory/credential/library/settings binding, typed
proof integration, fail-closed defaults and an account HTTP → real runtime
lifecycle counterexample test with fake external I/O. No planning-only substitute
or duplicate engine was introduced.

Still not delivered: actual authentication/tunnel/DNS/traffic evidence acquisition,
automatic qualified runtime binding in normal bootstrap, blocked credential-profile
onboarding, supported installation/repair/upgrade/rollback, verified availability/
incidents and complete accessibility. The typed registry is not a proof issuer;
saving credentials is not authentication. A real qualified probe/provider and
explicit isolated live-test authority are prerequisites to live acceptance.

G01–G05 have bounded requirement/interface traceability. G06/G08 and scoped
regression populations passed as listed; no whole-suite green result is claimed.
G07/G14 have limited actual-render/keyboard evidence only. G10–G12 preserve
independent counterexamples and improve existing reusable components/custody.
G00 native authority, complete G13–G15/G17 and whole-product acceptance remain
HOLD. G16 awaits commit, exact GitHub readback and README-only main indexing.
No convergence streak or human acceptance is inferred.

Learning: account persistence, runtime credential adoption and execution authority
are distinct boundaries. Exact configuration/account revisions plus actual
runtime-input binding prevent a fresh proof from authorizing stale in-memory
credentials. Activation validation must not make old cleanup impossible.

Next bounded frontier: safe credential-profile onboarding and a trusted
qualification-acquisition component, developed with offline counterexamples first;
then qualified Linux/native or container installation and live service recovery
when the required environment/authority exist. Do not start infrastructure,
change repository settings, publish a release or enable live VPN operations as
an inferred consequence of this increment.
