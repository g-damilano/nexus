# Round 12 — managed credential profiles and trusted acquisition

Receipt: NEXUS-DEV-20261203-12. Owner: `feature/web-control-centre-v01`.
Recovered checkpoint: `15cc6102de90dc57b9043448e2ad8871ea10376e`.
Scope: functional onboarding and offline acquisition orchestration; no live VPN.

## Recovery, requirements and bounded choice

Recovered AGENTS, handoff, active goal, design baseline, deployment requirements,
component index and round 11 publication. Exact remote feature head matched the
checkpoint above; local CI/probe/log modifications remain preserved and excluded.
Pinned private orchestration source was authenticated again and matched SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Separate native recovery-index SHA-256 matched
`e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Private source remains outside this repository. Current/native method authority
remains partial as recorded in `method-authority-recovery.md`; actual substitute
is bounded workflow/architecture review and independent offline counterexamples.
No native-method certification or convergence round is claimed.

Fresh frozen baseline: **293 passed, 1 existing platform skip**, zero guard
events. Exact five-file population: `evidence/round12/baseline.log`.

NO_CHANGE prevents importing ordinary bare `auth-user-pass` profiles even though
managed encrypted account configuration now exists. Globally relaxing the old
validator or accepting client-authored qualification would weaken protected
boundaries. Selected the smallest explicit alternative: opt-in managed import,
a separate credential-requirement projection, and trusted observation acquisition
over a supplied isolated probe adapter. No second runtime or account database.

This is an architectural/textual comparison, not measured comparative usability.
An actual qualified platform probe driver is a separate remaining dependency;
the new orchestrator must not turn an unavailable driver into a successful test.

## Protected obligations and interfaces

R12-01: Keep legacy/default inventory and import behavior unchanged. An explicit
managed policy may accept **one bare, no-argument** `auth-user-pass` directive.
Credential paths, private-key passphrase input, scripts/plugins, duplicate or
ambiguous directives remain blocked without reading credential files. Parse the
entire profile; an accepted authentication directive must not hide unsafe lines.

R12-02: Separate syntax validity, managed account presence and live connectivity.
An imported profile may be stored for account setup but is never automatically
selected, assigned credentials, started or qualified. Existing certificate-only
evidence must retain its old fingerprints. Managed-auth policy evidence must
bind its distinct interpretation.

R12-03: Extend the existing protected upload contract only with the optional exact
`credential_mode: "managed"` value. This authorizes static import policy only,
not VPN execution or qualification. Preserve create-only publication, bounded
bodies, account encryption, CSRF/Origin/session checks and draft membership.

R12-04: Acquire only through a trusted Python probe adapter declaring isolated
live scope, with separate current authorization and exact configuration/account/
environment/profile/runtime binding. Missing adapter, credentials, isolation,
live mode or permission must produce no successful proof and no probe activity.
No HTTP route accepts observations, proof, isolation or authorization claims.

R12-05: Require all four checks for **every** selected endpoint. Only typed,
literal successful, live, route-bound, timely observations tied to the exact new
target identity count. Reject mixed targets, stale/future/nonfinite time, skipped/
dry-run/partial/truthy results and raw dictionaries. Revalidate inputs and
authorization around awaits.

R12-06: Preserve shared tunnels/account concurrency by refusing acquisition while
runtime resources or unsettled ownership exist. Serialize with the canonical
control mutex. Revoke the attempted cached scope before rechecking. No proof
is published until all checks and verified cleanup succeed and inputs remain
current. Timeout/cancellation/failed cleanup must not permit overlapping reuse.
Cleanup retry does not manufacture qualification.

R12-07: Never expose credentials, raw probe errors, profile contents or private
state/logs. Status and failure reasons are allowlisted. Positive test observations
are explicit fake-adapter fixtures, not acquired live evidence or user acceptance.

Parent owns registry revocation/factory policy wiring, end-to-end integration
tests, manifests and custody. Separate agents own static/profile policy,
acquisition orchestration and HTTP/guided onboarding. Independent review owns
adversarial boundary tests. Parent testing is not independent review.

## Assurance boundary

The implemented acquisition path is actual orchestration, input/observation
validation, cleanup ownership and proof publication. It does **not** include an
automatically trusted host/network isolation mechanism or a qualified production
probe driver. Legacy diagnostics can fall back to default routing, so their
generic success dictionaries must not be promoted to route-bound qualification.
No such legacy fallback is used to qualify this increment.

Default bootstrap remains management-only. No real credentials, infrastructure,
network probes, VPN operations, release, deployment, repository setting changes
or runtime merge into main are authorized by this increment. Supported
installation/recovery, verified availability and complete accessibility remain
open. Actual execution evidence and publication follow after validation.

## Counterexamples and corrective work

The parent onboarding-only installed pilot passed five real DOM/HTTP scenarios:
unchecked legacy hold, unsafe opt-in rejection, safe import with no automatic
membership/account assignment, explicit encrypted account setup and exact desired
service creation with Start still disabled. This pilot did not contain or qualify
the acquisition component; its separate tree/hash is in `onboarding-pilot.json`.
Parent's three-file profile/onboarding/integration replay passed 142 tests, zero
guard events (`onboarding-scoped.log`).

Independent review then reproduced two acquisition/control integration failures:
an allocated-but-failed open and a cancellation-resistant check retained probe
resources, but a peer service's previously cached proof still allowed Start.
The acquisition object blocked its own reuse, not the whole control plane.
The parent independently replayed both failures: **2 failed**, zero guard events
(`quarantine-before.log`), without starting a service or operating any VPN.

Correction: pending resource custody is explicit and read-only. Canonical
Start/Reconnect planning now fails closed while any acquisition cleanup is
unconfirmed; Stop remains separate and available. The browser mirrors that
server-owned blocker. Retry cleanup can release the fence only after verified
cleanup and never records a proof.

Failed opens also retain custody before the backend invocation. Synchronous
exceptions, invalid/nonawaitable session returns and late operations cannot
silently imply no resources were allocated. Optional trusted `abort(target)` is
available only through verified cleanup retry; absent/unknown abort stays held.

`quarantine-manager-reverse.patch` reconstructs both pre-fence manager copies;
`quarantine-source.json` pins the original Git-LF source and patch hashes.
Its final format is zero-context unified diff, avoiding embedded context-blank
lines being treated as trailing whitespace. After source-hash verification use
`git -c core.autocrlf=false -c core.eol=lf apply --unidiff-zero` in a disposable
checkout. Both reconstructed files were compared byte-for-byte to the original.
An initial roundtrip inherited CRLF output and was correctly rejected by that
byte comparison; explicit command-local LF settings passed. No executable
candidate changed and no test/convergence credit comes from artifact formatting.
The first parent attempt to select node IDs through the offline launcher selected
no tests; that harness selection error is preserved separately. The corrected
explicit file plus `-k` command produced the two real negative controls above.
No test result or gate credit is inferred from the selection error.

The two original assertions then passed unchanged: **2 passed, 32 deselected**,
zero guard events (`quarantine-after.log`). Independent review's expanded scope
passed 141 tests, including a separate retained-Stop check; its owned review
population contains 34 cases. Parent's five-file integration replay passed 189
tests before that last added Stop case. These overlapping development populations
are not final whole-product acceptance.

## Final execution evidence and reproduction

Frozen executable tree: `8f5e1c7742f972fb2d5c72259719e740002de0a9`.
Wheel SHA-256:
`93b4401f66f56c80f6514400688332af2ee011fe49fcbc58dadea79df7766f07`.
All **73** packaged files matched raw Git, frozen source, wheel and installed
bytes exactly; command-local LF archive settings avoid hidden transformations.

| Population | Actual result | Evidence under `evidence/round12/` |
| --- | --- | --- |
| Full guarded source regression | **1284 passed, 1 retained Windows interface-binding failure, 5 skipped, 4 existing capability deselections**; zero guard events | `final-regression.log`, `final-population.json` |
| Installed explicit sixteen-file replay | **608 passed**, zero guard events, observed isolated installed imports | `final-installed.log`, `final-package.json` |
| Installed managed onboarding | **5 scenarios passed**, three responsive captures | `onboarding-browser.json` |
| Existing installed account workflow | **7 scenarios passed**, three captures | `accounts-browser.json` |
| Existing installed control workflow | **16 scenarios passed**, six Control/review captures | `control-browser.json` |
| Unchanged prior import/editor workflow | Functional create/edit/import/retry/refresh/session recovery and 20 render checks passed; identity/key preserved | `compatibility-browser.json` |

Exact selected source denominator: **1290**. Source blobs, raw SHA-256 values,
node IDs/counts, Python/dependency versions and package identity are pinned in
the manifests. Populations overlap; do not sum or award duplicate convergence
credit. No retained failure was removed or newly skipped.

The combined outer replay command reached its 120-second orchestration deadline
after saving full regression, installed and all three browser results. This was
not a target assertion failure. Recovery reran only the remaining compatibility
step with a larger deadline; see `outer-harness-timeout.json`. Owned stage Python
and isolated headless-browser process inspections found none left running.
The original context-format reverse patch passed `git apply --check` against the
corrected frozen source. The final zero-context version additionally passed exact
two-file reconstruction with the command-local LF recipe above.

Twelve installed onboarding/account/Control/review captures at 360×800,
768×1024 and 1440×900 passed overflow, accessible-name and target-size heuristics.
Two additional actual import captures are retained from the compatibility replay.
Parent inspected 360×800 and 1440×900 onboarding/account and opt-in import views:
identities wrap, secret fields are blank, the opt-in is explicit and configured
accounts are not labelled authenticated. Screenshot/layout SHA-256 manifest:
`browser-artifacts.json`. Edge 158.0.4370.45.

Actual 200% browser zoom, full screen-reader/contrast coverage, file-picker/pointer
usability and subjective operator acceptance remain unqualified. The existing
CSS-equivalent viewport check is not actual browser zoom.

Reproduce only with fresh disposable synthetic state and approved private paths:

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests/test_qualification_review.py -k quarantined_failed_open_must_block_peer_activation -o addopts= -q -ra --tb=short
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <raw-Git-frozen-source>
python -m pip install --no-deps --target <private-install-outside-checkout> <wheel>
python -m scripts.management_onboarding_browser --installed <private-install-outside-checkout> --browser <Chromium-family-executable>
python -m scripts.management_accounts_browser --installed <private-install-outside-checkout> --browser <Chromium-family-executable>
python -m scripts.management_control_browser --installed <private-install-outside-checkout> --browser <Chromium-family-executable>
python scripts/replay_management_candidate.py --stage <frozen-wheel-stage> --state <new-private-synthetic-state> --browser <Edge> --port 19765 --exercise-upload
```

Initialize only the disposable compatibility state with `prepare_state()` first;
use a free numeric loopback port. Other browser harnesses allocate their own
isolated fixtures. Installed pytest uses the unchanged frozen offline launcher
with ROOT at frozen tests, SRC at the isolated installation and the explicit
files in `final-package.json`. Verify raw input/package hashes before replay.
Guards are defensive allowlists, not an OS sandbox. Do not publish private
state, logs, keys, credentials or browser profiles.

## Objective verification, gates and frontier

The requested concrete step is implemented: guided safe credential-profile
onboarding and executable trusted acquisition orchestration with real negative
controls, input invalidation, ownership/cleanup and proof publication. The parent
end-to-end test imports a managed profile, stores encrypted credentials, saves
exact service membership, acquires fake typed observations, then uses the real
canonical runtime with fake external I/O. Mid-acquisition profile change revokes
the old proof and prevents another Start. Availability remains unknown.

This is **not actual acquired live qualification**: there is no qualified
concrete platform probe driver or OS-isolation attestation. Probe adapter flags
are trusted integration assertions, not evidence that this host is isolated.
Default bootstrap is still management-only, and no new web Test button pretends
otherwise. A qualified isolated driver/environment and explicit live-test
authority remain prerequisites to operational acceptance.

G01–G05 have bounded requirement/interface traceability above. G06/G08 and scoped
regression populations passed as listed, with no whole-suite green claim.
G07/G14 have limited installed render/keyboard evidence. G10–G12 preserve actual
failures and reconstructable versions, integrate cross-authority custody and
reuse canonical state/CDP tools. G00 native authority, complete G13–G15/G17,
supported installation/recovery, verified availability/history and whole-product
acceptance remain HOLD. G16 awaits commit, exact readback and README-only index.

Learning: quarantining one asynchronous component does not quarantine the
control plane. Every activation path must respect outstanding resource custody,
including peer services with otherwise valid cached proofs. Strong cleanup and
freshness requirements cannot be traded for a shorter passing test count.

Next: implement and qualify a concrete isolated platform probe adapter, then
connect qualified acquisition/runtime bootstrap and installation/recovery under
their required environment/permission gates. Do not reuse legacy diagnostics'
default-route fallback as route-bound evidence or start/provision infrastructure
merely to remove these holds.
