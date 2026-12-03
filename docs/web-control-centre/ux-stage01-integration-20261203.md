# UX stage 01 — combined installed projection/control checkpoint

Increment `NEXUS-UX-S01-INTEGRATED-20261203`. Scope: stage 00 recovery and
stage 01 service-state/action projection, integrated with the Docker management
transport and corrected Linux test fixtures. Not stage 02–09 completion,
normal-user deployment, VPN operation, release or human acceptance.

## Recovery, ownership and decision

Recovered AGENTS, handoff, goal, mandatory UX plan/register, design system and
deployment requirements. Original handoff baseline `82b429cf` is historical:
preserved published feature checkpoint `7bdf86750e9016892377872c15f424af0abc1a21`
and all subsequent owner work. Original `F:/GitHub/nexus` work remains untouched.
Integration is in a third isolated worktree on G:. Docker images, persistent
state, source freezes and browser profiles remain on G:; no global prune.

UX owner commits `de4f820ab27554f2ae8f386034f8edbb4e0a2b2c` and
`829573287ea91f151d16c2f70345291f67c042d8` were integrated without rewriting
as `245ca3bd` and `5250a5c53fec7f2e333ac658fac0ff61c6a4ef67`.
Docker owner test-only fixture correction
`ddbf5ee667c9aad1620ce2671fd08fda7bd41f1d` became
`c74c543ee9200582b2ff2d1b6a5c1245f13f3a55`.
Owner locations remain `work/ux-remediation-v1` and `work/docker-round23-v1`;
consumer publication is on `feature/web-control-centre-v01`.

The next highest-value increment was qualifying the combined state/action
contract, not prematurely redesigning cards. NO_CHANGE retained independently
reproduced false-positive availability under contradictory bindings. The
bounded repair requires consistent binding and configured runtime authority,
while preserving separate historical evidence, saved intent and retained Stop.
Only mirrored application JavaScript changes production behavior in this UX
increment; no server policy, engine, auth, schema or design-token change.

Packaged `app.js` SHA-256:
`699ef646b8ad47be510b8a004a81b26d31b4d94aa5b403365ba72de00df12126`.
The earlier three independent failures, failed committed LF source, original
assertions and repaired replay remain in
[stage-01 evidence](evidence/ux-remediation/stage01/).
See [independent review](evidence/ux-remediation/stage01/independent-review.json)
and [owner custody](evidence/ux-remediation/stage01-owner-custody.json).

## Actual executions, not inherited results

- Fresh raw-LF full Windows regression:
  **1972 passed, one retained failure, five skipped, four deselected**;
  zero guard events. All 1941 selected cases from the preceding integrated
  Docker/zoom checkpoint retained, 37 additions. Timestamp normalization is
  limited to the two existing collection-time freshness parameters; raw IDs
  are retained. [Population and exact source hashes](evidence/ux-remediation/stage01/integration-final/population.json).
- Combined Windows installed wheel: **1193 passed**, then **1194 passed**
  against the corrected test fixtures, reusing the byte-identical wheel.
  Both original and follow-up records are retained. Wheel SHA-256
  `5daacf4a22f1862fcd4d71af681fc14738f459756e97240cf934a9810f18d155`.
  [Installed custody and browser receipts](evidence/ux-remediation/stage01/integration-windows/README.md).
- Actual combined installed browser: projection/action/empty/independent
  populations **17/29/3/9**; diagnostics **8**, history **7**, archives **15**,
  narrow **4**; zero reported guard events or page errors in completed runs.
  Synthetic admission/request outcomes are not real VPN evidence.
- Linux test fixture correction: **1908 passed, four existing skips, four
  unchanged deselections**; zero general offline-guard violations. Independent
  Windows changed-module review **32 passed**. Separate real installed
  diagnostics executed with exactly one authorized container-local `uname -p`;
  metadata-unit seams do not replace this execution.
  [Fixture receipt](round-23-linux-fixture-qualification.md) and
  [independent review](evidence/round23/linux-fixture-independent-review.json).

The sole Windows failure remains
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
Its assertion and exclusions were not weakened. Full-suite exit status remains
1, not an all-green claim. The Linux full result precedes the added host-side
UI trace tests; do not claim those new tests ran inside Linux.

## Combined actual Docker UI and persisted intent

Image:
`sha256:12197b8ac37758472e5fd283077aa534f451c1d302a5ff3f86263e9076110aaa`,
built from raw-LF `c74c543e`. All **92 installed package files** match the
Git archive; package import is installed site-packages, UID 10001. Both Git
archive options are required: `core.autocrlf=false` and `core.eol=lf`.
The later validation-only additions do not change any packaged bytes.

Fresh owned state on host-loopback port 18768 passed actual HTTP first access,
CSRF/forwarding/query/cache checks, desired save, restart/recreate/idle-SIGKILL
persistence and old-session revocation. Read-only root, no capabilities/TUN/
OpenVPN, no Docker socket and unchanged application security. This is expert
management-only qualification, not a supported clean-host installer.

An additional synthetic profile in a second location was imported through the
canonical authenticated API. Import preserved all prior service membership and
configuration revision. The actual installed DOM handlers then created and
edited a two-location service. Exactly two HTTP mutations occurred:

1. `POST /api/services`, exact body service ID and explicit mixed members.
2. `PUT /api/services`, the same exact body service ID, new CAS revision,
   changed port and unchanged explicit mixed members.

Both returned HTTP 200; persisted `ConfigurationStore` readback matched exact
ID/members/port and desired revisions 1 then 2, with `runtime_applied=false`.
Configuration bytes changed as requested; instance identity, encryption key
and both profile bytes did not. Every prior saved service was unchanged.
No runtime action/plan, automatic retry or VPN operation was requested.

[Allowlisted actual trace, persisted proof, image/source manifests and four
screenshots](evidence/ux-remediation/stage01/integration-container/).
Raw resource files, session/CSRF/bootstrap tokens, configuration, credentials,
private logs and synthetic private-key profile bytes are not published.

Real Chromium **100% and 200%** Control/Status replay passed on this same
installed artifact. Native zoom uses the Chromium partition zoom preference;
no CSS, pinch or viewport emulation substitutes. The exact unchanged reviewed
zoom helper is
`e2cae7f9b67fa60714c8465df95ee4f9af33295fc66eba733e9b8e2d80ffa373`.
The guarded create/edit wrapper is
`3c2195cb74b759e82c054ec07e1e68351466134ea986bff6308725b6474518e6`.
Offline validation capacity: **66 passed**, including two independently
discovered trace negatives, exact body-target negatives and a positive control.

Coordinator inspected the actual 100%/200% Control captures: mixed membership
and configured addresses are not presented as live listeners or availability.
The default cards still expose repeated unknown-state/revision ledgers and
substantial global explanation; the 200% viewport shows the header/notices
before cards. These are retained stage-02 composition problems, not aesthetic
acceptance or an excuse to remove truthful blockers. Captures are viewports,
not proof of all offscreen content or complete keyboard/screen-reader access.

### Negative evidence and originating-layer repair

Independent review found that the trace oracle initially accepted a reused CAS
revision and no actual port change. Both failures and original assertions are
retained; the repaired oracle rejects them.

The first actual Docker GUI replay successfully saved/edited but the harness
guessed `PUT /api/services/{id}`. The unchanged server's canonical route is
`PUT /api/services`, with ID in the body. That validation failure is retained
with its trace and helper bytes. Corrected only the contract fixture/validator:
now require the shared fixed URI and exact target ID in **both** request bodies.
Added a positive control so rejection for an incorrect URI cannot masquerade
as passing a negative assertion. Original negative assertion bodies unchanged.
Replayed on fresh owned state; no backend change to fit the mistaken oracle.
[Independent runner review](evidence/ux-remediation/container-ui-runner-review.json).

## Reproduction and qualification ceiling

Use the supported Python 3.12 environment. Inspect harnesses before execution.
Run `python -P scripts/safe_pytest.py --check-guard`, then
`python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short`
with fresh approved G: temp scope. Expected retained failure above.
For installed Windows population, use `scripts/management_ux_installed_tests.py`
against an independently installed exact wheel and raw-LF source fixture.
Browser runners and exact commands/environments are in the linked installed
receipt. Do not point these tools at an operator's actual Nexus.

Custody compares exact Git/index bytes, not this Windows checkout's CRLF
materialization. Decode public UTF-8 documents explicitly, not with the Windows
locale. Prepublication checks confirmed all 222 frozen executable/deployment
identities and all 41 ordered acceptance definitions unchanged. The earlier
1969-pass full run is retained separately because it preceded the three
canonical-API trace cases; the later full run qualifies the changed population,
not an artificial additional convergence round.

For Docker: inspect `docker/management.Dockerfile` and the
`scripts/management_container_qualify.py --help` contract. Build the immutable
raw-LF source in isolated G: storage, run the qualifier with an unused loopback
port and `--keep-running`, and verify labels/image/all installed bytes. Import
the second synthetic location via `/api/profiles`, renew protected local first
access only for that owned preview, and run
`scripts/management_container_ui_browser.py --url OWNED_LOOPBACK_URL
--token-file PRIVATE_FILE --browser CHROME --stage NEW_OWNED_STAGE
--app-js-sha256 699ef646b8ad47be510b8a004a81b26d31b4d94aa5b403365ba72de00df12126`.
Compare canonical persisted intent, prior services and state/key/profile hashes
before/after; do not publish those private bytes. GUI save must not activate VPN.

The pinned private v0.3 directive was recovered again by exact blob/hash.
Original CALR_ROUTE/RVR_CALR and candidate KICE/INTERPRET objects were separately
recovered and hash checked; their applicability limits remain in
[method recovery](method-authority-recovery.md). Actual substitute: bounded
source-grounded comparison, independent counterexample review and integrated
artifact replay, not certified native execution or ASD-STE100 compliance.
No ten-round convergence claim.

G01–G06/G08–G12 are supported only within the named increment's recorded
scope; G07/G14 have automated, not human/full-accessibility, evidence.
G00 native authority, G13 full deployment/live delivery, G15 product sufficiency
and full G17 remain HOLD. G16 awaits source/owner publication, exact cumulative
remote readback and README-only default-branch index. Scoped stage-01 promotion
requires that publication and independent evidence review; no gate compensates
for another. Later requirements remain NOT_RUN/HOLD as individually recorded.

Ranked frontier: (1) stage-02 executive composition after the bounded stage-01
gate, (2) stages 03–05 focused editing/selection/conflict recovery, (3) contextual
library/status and deployment stages by dependencies, (4) integrated stage 09.
Keep platform/live and native-method holds separate. Never merge runtime into
main or operate actual VPNs under this increment.
