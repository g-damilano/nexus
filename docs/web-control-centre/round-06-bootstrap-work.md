# Round 06 — protected management bootstrap (work in progress)

Receipt: NEXUS-DEV-20261202-06. Started 2026-12-02; continued 2026-12-03.
Status: development candidate; do not treat this receipt or container files as
a published or qualified normal-user release.
Owner: Nexus feature branch. No actual host provisioning, VPN operation or
production merge.

## Reassess the fastest route

Recovered the concurrent deployment addendum before continuing. Early management
bootstrap is protected product work, not a final packaging task. Configuration
transactions and inventory are now separate, reusable, verified components.
Selected the next integrated target: empty persistent state -> protected browser
access -> real inventory and guided saved service editing. Keep desired state
visibly distinct from running or verified service availability.

In parallel, shared endpoint ownership and stop-safe admission/queue completion
are under development. Do not expose live lifecycle controls merely because a
button can call an existing unconditional disconnect. VPN-bound CONNECT remains
an explicit held capability, with selected services failing closed.

## Candidate deployment boundary

The candidate `docker/management.Dockerfile` runs the same packaged application
as non-root UID/GID 10001. It has no OpenVPN installation, tunnel device,
elevated capability or host control socket. Its specific Docker ignore file
uses an input allowlist rather than copying the whole working repository.
State is separate in `/var/lib/nexus`; secrets are not baked in the image.

The candidate Linux-only Compose adapter uses host networking solely to preserve
the application's loopback management binding without a public all-interface
listener. It drops capabilities, enables no-new-privileges, has a read-only
root filesystem and a persistent state volume. It does not publish proxy ports
or authorize live routing. Other host/container networking arrangements need
separate qualification, not inferred Docker Desktop compatibility.

These are developer build candidates, not normal-user release artifacts:
base-image digest, dependency lock, actual image contents, clean-volume startup,
permissions, port exposure, restart and update/rollback still need evidence.
Do not advertise source-build commands as meeting clean-host normal deployment.

## Environment evidence and execution holds

Read-only capability checks on 2026-12-02:
- Docker CLI was not found.
- Podman CLI was found; `podman info --format json` exited 125.
- `podman machine list --format json` exited 0 and reported the existing
  `openbot` WSL machine as stopped.
- No container, network, machine, volume, installation or running workload was
  started or changed. Do not repurpose existing user WSL services silently.

Actual Linux/container build and clean-volume qualification remain HOLD pending
an authorized available isolated engine. Continue package and offline management
development; do not repeatedly retry the unchanged stopped-engine condition.
Starting/provisioning infrastructure or publishing a release needs separate
authority. This hold does not block independent functional work.

## Prior custody

Round 05: `42f69f369cc571b22401e462b7bab4324bcef03b`; exact GitHub readback
matched all nine changed paths. Default-branch index:
`da5eec0f647e1cc25a663bdb59ebd8d3ef700f8b`, README only, exact SHA-256
`bf986fc2d6c323146725fa62f3968a1dc0fa209e1e6c5d9f2bc4602afcfd5179`.
Guarded configuration replay: 89 passed, zero blocked events.

G00 remains partial authority HOLD. This round's G06/G08/G09/G13/G14/G16/G17
are pending actual candidate replay and remote persistence. No clean convergence
round, human acceptance, browser rendering, install success or live service
success is claimed.

## Functional implementation and observed corrections

The same packaged application now supplies `nexus-management`:
`server.main(argv)` delegates to the bootstrap. `--state-dir`/`NEXUS_STATE_DIR`
select private persistent state; `--port` selects management separately from
service listeners. Empty state boots without configuration or VPN profiles.
Identity and a unique generated Fernet key persist across restart; incomplete
identity/key state fails without silently rotating secrets. POSIX ownership/modes
and Windows protected DACLs enforce private state; an OS lock prevents concurrent
token rotation. No runtime or VPN is constructed.

The functional browser shell uses fresh static inventory and the canonical
configuration store to create/edit explicit service selections. It labels
connectivity unverified and writes desired state only. It provides no inert
start/reconnect buttons. Profile import, accounts, applied runtime lifecycle,
diagnostics and a complete clean-host-to-service journey remain mandatory work.

Initial local authentication used an HttpOnly/SameSite cookie. Additional-agent
review demonstrated that loopback cookies cross ports: another local service
could receive/replay the capability. Duplicate JSON token/membership keys also
accepted conflicting values. Reviewer replay: 3 failed, 28 passed, 1 skipped.
Retained the negative controls and corrected the originating server boundaries:
- Authentication now requires an explicit `X-Nexus-Session` header, never a
  cookie. Browser capability is kept in origin-scoped sessionStorage; fetch
  omits cookies. Restart clears server sessions. CSRF, exact Host/Origin,
  local-only address, no forwarded headers, one-time expiry, rate limiting,
  CSP and secret-safe errors remain enforced.
- Duplicate JSON object fields fail before token consumption or persistence.
- Startup communicates its entry point only after aiohttp has started listening;
  an occupied port returns a concise recovery message without false readiness.

Parent guarded replay after these corrections:
**162 passed, 1 POSIX-permission test skipped on Windows**, zero guard events,
exit 0; see [management replay](evidence/round06-management.log). The Windows
DACL test ran. This is not Linux permissions or browser outcome qualification.

An initial developer wheel built and was installed into an isolated target;
its protected login shell rendered in the actual desktop browser. That
candidate used the rejected cookie scheme: authentication/render evidence is
superseded, not promoted. The process was stopped; its session became invalid.
The old wheel is not a release; its hash is retained only as
[superseded negative evidence](evidence/round06-superseded-cookie-package.json).
A new header-session wheel built successfully with static assets and entry point;
[build/source hashes](evidence/round06-package-build.json) bind the frozen
published base plus exact selected overlays. Pending executor/queue/import work
was excluded from the package snapshot. No arbitrary working-tree snapshot
is presented as the qualified package.

The explicit user deployment directive was re-read on 2026-12-03. Fetch verified
the feature head remained `42f69f369cc571b22401e462b7bab4324bcef03b`; all
uncommitted parallel work was preserved. No restart, reset or discarded validated
source. Deployment simplicity, protected initial access, persistence, recovery,
updates, migration and rollback remain product-level gates across qualified
local/server/container/platform adapters.

## Actual integration evidence and closure scope

[Installed developer browser replay](evidence/round06-browser-replay.md) records
actual protected login, empty state, synthetic inventory, mixed-set create,
port-only edit preserving membership, desired revision 2 file readback and logout.
It retains the screenshot, process-lifetime/tool failures and a Chromium HTML
pattern defect. Corrected that defect in both mirrors, checked valid/invalid
values in Chromium and added a narrow permanent regression guard.

Final corrected wheel built successfully:
`623d3451d84bd2bd4c67cc89d86d9d968f360655c7d8e2598acd21c7e461ee4f`.
The browser full-flow candidate and final one-line pattern correction are
separate evidence, not a claim of final-wheel full-flow replay. The wheel is a
developer artifact, not a supported normal-user installer or external release.

Replay with the final source regression guard:
[final management log](evidence/round06-final-management.log).
Source code, tests, selected build-overlay hashes, replay instructions and
permitted synthetic render evidence define this increment. Existing dependencies
are recorded in the round 03 environment receipt. Build reproduction:
`python -m pip wheel --no-deps --wheel-dir <isolated-output> <exact-checkout>`.
No bit-reproducible ZIP/timestamp or clean-host dependency-install claim.

G06/G08/G09/G14 have PASS_SCOPED management evidence only. G00 native authority,
G13 complete delivery, G15 convergence and clean-install/live G17 remain HOLD.
G16 awaits exact source/receipt GitHub readback and a README-only main index.
No live release, host change or production runtime merge.

Fastest-route reassessment: connect safe single-profile import to this actual
guided editor next; it removes the manual file prerequisite observed in the
browser. Shared ownership/stop-safe queues proceed independently, but do not
enable live service controls until their integration is qualified. Complete
deployment adapters/recovery must use this same application and persistent state.

## Concurrent visual authority delta

The pre-commit remote-head check recovered commits `329241be` and
`9440b898632caff5ce66386a78885f7f70c1e2e4`, which add the mandatory visual
design baseline. Read updated AGENTS/handoff/goal and all actual design assets;
fast-forwarded without discarding staged or parallel development.
The previous plain application render is now historical NO_CHANGE functional
evidence, not qualification against the new visual authority.

Reuse canonical tokens, components, original mark and icon sprite unchanged.
The reference HTML remains design-only and is not served as the application.
Preserve the backend and authentication improvements; bind new Control/Service
status views to actual configuration and explicitly missing observations.
The new authenticated status API returns unknown availability, null observation
time and empty history with `not_collected` coverage; it does not manufacture
green history or incident-free uptime.

This is a newly received protected design requirement, not permission to restart
validated runtime/configuration work. Actual new renders, viewport/keyboard
checks and any justified deviations must be recorded separately before visual
acceptance. Earlier developer wheel/source manifests remain scoped to the exact
pre-adoption candidates they name.

## Canonical application checkpoint — 2026-12-03

Recovered the exact pinned private directive again by authenticated blob read;
the authorized local attachment matched its bytes and SHA-256. No private source
was copied into Nexus. Native authority limits in `method-authority-recovery.md`
remain unchanged. This work uses bounded engineering review and counterexample
testing where native procedures are unresolved; it is not method certification.

Remote recovery also found `a71376da` and
`be054d78870d87c085d7ef8a9e22d1e01c6508d8`. Fast-forward preserved all pending
work. Adopted the corrected canonical CSS. Its first manual application produced
mixed line endings: the custody test failed (201 passed, 1 failed, 1 skipped).
Retained [negative evidence](evidence/round06-current-management.log), then
materialized exact canonical bytes in both source mirrors. Corrected replay:
[202 passed, 1 platform skip](evidence/round06-current-corrected-management.log),
zero offline guard events. The command and exact ten-file population are in the log.
The earlier 196-test and 16-test populations overlap; do not sum them.

The new reusable picker has a ready/live-eligibility contract distinct from this
editor's **save statically valid desired intent only** contract. Do not map static
validity to ready to force reuse. The current application implements equivalent
group/individual mixed membership, indeterminate groups, retained search selection,
missing-member review and revision-checked saving. Its actual DOM-handler replay
uses synthetic profiles, not fictional operational readiness. Further shared
component integration must preserve these semantics and is not claimed here.

`configured_address` is an allowlisted saved-host/port projection. Wildcard
bindings project to local loopback; IP literals and localhost are supported;
unknown hosts and non-string values yield no copy action. No DNS resolution,
listener observation or connectivity proof occurs. Copy text explicitly says
configured-only. Desired, recorded applied and observed status remain separate.

Package static data and Docker context now enumerate public asset filenames,
not `static/*`. An actual wheel negative-control build placed synthetic key,
configuration, profile and log files beside assets; none entered the wheel:
[manifest](evidence/round06-allowlist-wheel.json). This is not an image-content
proof. Build candidates exclude the pending profile library and lifecycle edits.
Developer wheels are not normal-user installation acceptance.

The installed canonical wheel replay exercises real application DOM handlers:
location selection, individual deselection, mixed-location selection, search
hiding a selected member, review, save, port-only edit, API readback at desired
revision 2 and logout. Identity/key persistence was checked without retaining
their values. `scripts/replay_management_candidate.py` wraps this replay against
approved disposable synthetic directories; `management_browser_smoke.py` records
the browser and delivered asset hashes. This is not a pointer/keyboard task study.

Actual responsive evidence covers Control, Service status, editor and Advanced
at 360×800, 768×1024 and 1440×900, plus four CSS-equivalent reflow states.
Effective checkbox targets include their associated labels. Earlier canonical
renders are retained as superseded evidence; final package/browser manifests are
`evidence/round06-qualified-package.json`, `round06-qualified-browser.json` and
`round06-qualified-render/report.json`. Actual browser 200% zoom, complete
keyboard/contrast/error-state qualification and human usability remain HOLD.

An independent agent prepared Linux candidate CI in separate, **unpublished**
files. It reported repository Actions disabled. No settings were changed, no
workflow dispatched, no local VM/container started. Image/clean-volume proof
remains NOT_RUN. The files and pending executor/queue/profile components are
excluded from this bootstrap checkpoint, not discarded. Prior broad replay of
those pending files does not qualify this isolated source checkpoint.

Reassessment: checkpoint this recovered, functional bootstrap now; then connect
safe single-profile upload to the same guided editor. This removes a concrete
manual setup prerequisite at lower integration risk than enabling runtime
controls. Persist ownership/queue changes separately with counterexamples before
service-control integration. Deployment recovery/rollback remains required.
G06/G08/G09 are PASS_SCOPED for management only; G07/G14 have partial rendered
evidence, not complete accessibility or acceptance. G00/G13/G15 and complete G17
remain HOLD. G16 is pending exact remote source readback and README-only main
index publication. No runtime merge, release, real deployment or VPN operation.

### Independent review and replay-oracle correction

A separate reviewer inspected bootstrap/session/address and desired-only
boundaries; it found no new material defect in those inspected application
boundaries. It did find three replay-wrapper defects: a reused pip target could
retain old code, an existing token was not owned-process readiness, and capture
metrics were not evaluated before declaring success. Corrected the wrapper to
use a fresh target, compare all installed application bytes with the wheel,
require its own unbuffered child startup marker and survival, and reject the
recorded overflow/name/target/request defects. Added three offline regression
tests. This is independent-agent review of the named scope, not whole-product
acceptance or native-method execution.

One hardened browser replay failed with suppressed private diagnostics; no PASS
was recorded. The cause was not recovered. Added fixed phase labels for future
secret-safe diagnostics. The subsequent hardened run passed installed-byte,
owned-process, functional-editor and capture checks:
[reviewed replay](evidence/round06-reviewed-browser.json). This retains an
intermittent harness-reliability uncertainty, not a claim of clean consecutive
rounds. The captured replay is synthetic and does not qualify live behavior.

The first frozen-index regression command supplied pytest options but omitted
the explicit test directory. Because the guard changes to a private directory,
it collected **zero tests** and failed. See `round06-frozen-regression.log`;
this is not a product regression or evidence of acceptance. The corrected
command explicitly names `tests`; its separate log preserves the actual result.

Frozen source replay (pending lifecycle/import/CI excluded): **432 passed,
1 failed, 4 skipped, 4 deselected**, zero offline guard events. The failure is
the retained Windows interface-binding expectation
`test_probe_egress_identity_binds_interface`; no new green whole-suite claim.
See [exact result](evidence/round06-frozen-corrected-regression.log), including
the frozen source tree and command. The three new wrapper regression tests ran
in this population. The frozen source uses the existing engine, not pending
ownership/queue changes. Full Linux replay remains required.

Reviewer follow-up found the three replay defects addressed by static inspection;
it did not run tests or promote parent evidence to independent execution.
Pre-publication checks matched every recorded frozen source blob against the
index and verified 67 packaged/root mirror pairs. Pending components remain
unstaged. Generated negative-evidence logs retain their original CR line endings;
the whitespace checker reports those log lines, not source-code whitespace.
