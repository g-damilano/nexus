# Round 07 — authenticated single-profile import

Receipt: NEXUS-DEV-20261203-07. Development candidate, management only.
Owner: `g-damilano/nexus`, `feature/web-control-centre-v01`.
Recovered source head: `8b3ce916e19f858c5379c8a5200cf56b0938ee14`.

## Objective, authority and bounded choice

Continue the published bootstrap rather than redesign it. Remove the observed
manual profile-file prerequisite from the same guided editor. Preserve exact
selection, legacy configuration, private state, canonical visual assets and the
separation of saved intent from applied/observed runtime.

Read AGENTS, handoff, goal, deployment/design specifications and round 06 custody.
The exact pinned orchestration attachment/private blob was recovered in the
preceding checkpoint; the backend implementer rechecked its hash in this round.
Use its recovery, role, evidence and persistence procedures. Applicable native
method authority remains partial as recorded in `method-authority-recovery.md`.
This round uses bounded engineering review and counterexample testing, not
certified native execution, independent human acceptance or convergence credit.

NO_CHANGE requires manual filesystem placement. A second upload wizard would
duplicate library ownership and editor state. Selected one reusable import form
in the existing library, reachable from the guided endpoint step, with an
explicit return to the unchanged draft. The operator provides one file and its
location grouping label; filename/location are not evidence of real geography.
No measured usability comparison or globally optimal interaction claim.

Create-only import is sufficient for this increment. Do not expose component
replacement/deletion through HTTP: replacing a selected profile changes tunnel
inputs and needs separate lifecycle/impact qualification. A collision explains
how to choose a different label or rename the local file; it never overwrites.
Archives, companion-file upload, account setup and live verification remain
future required capability, not silently widened validation.

## Architecture and API

- `ProfileLibrary` is rooted at bootstrap's canonical private profiles directory.
  It stages bounded bytes, uses the existing conservative static validator, and
  publishes accepted new files without clobbering existing ones. No shell,
  OpenVPN, DNS lookup, runtime construction or configuration writer is called.
- `POST /api/profiles` requires the existing header session, exact Host/Origin
  and CSRF protection before handler body reads. JSON fields are exactly
  `region`, `filename`, `content_base64`; duplicates and replacement fields fail.
- Only this route increases aiohttp's body bound. Decoded limit: 1,048,576 bytes;
  base64 text limit: 1,398,104 characters; JSON request limit: 1,406,296 bytes.
  Other routes remain at 16 KiB. Nonidentity Content-Encoding is rejected.
- Outcomes: 201 imported; 409 conflict; 422 validation hold; 400 rejected;
  413 too large; 415 unsupported media type. Response exposes only outcome,
  fixed reason codes, endpoint ID/region/static status/unverified connectivity,
  `live_verification: not_run`, `runtime_applied: false`. It excludes contents,
  dependency paths, profile hashes, temporary paths and raw exceptions.
- Import never edits configuration or selects new members. Fresh inventory is
  fetched after success; a previously complete location group becomes partial
  when a new unselected member appears. Search-hidden members, dirty listener
  fields and the draft's configuration revision remain unchanged.
- File contents enter no browser persistent storage or log. The file input is
  cleared after success and sign-out. A failed refresh after a confirmed import
  is not treated as a reason to upload again.

## Roles, negative findings and corrections

Parent: coordination, product/UX, UI integration, installed replay and custody.
Separate backend agent: endpoint and socket-free body-parsing tests. Separate
reviewer: upload/backend boundary, UI recovery and test-oracle review. Distinguish
its independent 43-test request replay from parent browser execution.

Backend test development exposed two fixture failures: the request helper used
a nonexistent public aiohttp size attribute (43 failed, 121 passed, 1 skipped);
after correction, two inline-key fixtures lacked matching certificates (2
failed, 162 passed, 1 skipped). Corrected fixtures, not validator policy.
Permitted aggregate findings are retained here; raw logs contained ephemeral
synthetic login capabilities and were kept outside Git. Corrected backend
four-file replay reported 164 passed, 1 skipped, zero guard events.

Parent's first UI contract replay found one mirror indentation mismatch:
1 failed, 23 passed. Corrected the source mirror; no behavior was relaxed.

Independent review found two UI defects: expiry feedback appeared only in the
now-hidden workspace, and cancelling an editor left an enabled inert return
button. Corrected both mirrors. Expiry during upload now explains that success
is unconfirmed in the visible login view and focuses its token field; expiry
after confirmed import has a distinct do-not-repeat explanation. Closing the
editor hides the return control.

The first responsive capture collection opened the import disclosure but did
not scroll it into the viewport. Retained it as pre-correction probe evidence,
not proof that the import form was visible in those viewport screenshots.
The harness now scrolls state-specific panels into view and collects a full-page
import capture. This fixes the validation proxy, not the application layout.

## Execution and reproducibility

- Frozen pre-change baseline plus the existing library component:
  **172 passed, 1 POSIX-only skip**, zero guard events. Exact base, overlays and
  four-file population: `evidence/round07/baseline.log`.
- Initial integrated 11-file scoped replay: **257 passed, 2 platform skips**,
  zero guard events: `evidence/round07/scoped.log`.
- Initial frozen regression: **573 passed, 1 retained Windows interface-binding
  failure, 5 skipped, 4 capability deselections**, zero guard events.
  `frozen-regression.log` and `frozen-population.json` retain that exact source.
  It predates the two UI recovery fixes; do not promote it to final-source proof.
- Initial installed wheel: actual DOM File/form submission produced
  `[201, 201, 201, 422, 409]`, preserved group/search membership and config bytes,
  and supported mixed-location service create/port edit at desired revision 2.
  `package.json` and `browser.json` bind that pre-review candidate.

Final-source replay and review-corrected installed evidence are recorded
separately below. Build/replay entry points:

```text
python -m pip wheel --no-deps --wheel-dir <private-stage>/artifacts <frozen-source>
python scripts/replay_management_candidate.py --stage <private-stage> \
  --state <private-synthetic-state> --browser <chromium-path> --exercise-upload
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
```

The wrapper requires approved disposable directories, verifies every installed
application file against the wheel, and requires its owned child to become
ready and remain alive. The browser probe blocks external page requests.
Synthetic File objects and programmatic DOM handlers are not pointer/file-picker
or keyboard UX qualification. Dependency versions, exact selected test IDs and
source Git blobs accompany each frozen replay. No developer-wheel success is
promoted to supported clean-host installation, release or live VPN qualification.

## Protected holds and next frontier

G06/G08/G09: scoped import/configuration evidence only. G07/G14 remain partial
until complete keyboard, contrast, actual 200% zoom and user-task qualification.
G00 native authority, G13 complete journey, G15 convergence and complete G17
remain HOLD. G16 awaits commit, exact remote readback and README-only main index.

Pending lifecycle/ownership/controller/proxy/queue and CI edits remain separate
and preserved. Docker is unavailable, existing Podman infrastructure is unchanged,
repository Actions remain disabled; no provisioning or settings change.

Next ranked work: persist reviewed ownership/queue components with counterexamples,
then qualify their service-control integration before enabling Start/Stop.
Account/credential setup and qualification are necessary before most real provider
profiles can be admitted. Installation, backup/migration/update/rollback and
full accessibility remain protected product work on the same application/state.
No runtime merge into main, real deployment, external release or VPN operation.

## Review-corrected evidence and publication boundary

Reviewer follow-up found both UI findings addressed by source inspection. It
did not execute the confirmed-import/refresh-401 branch; that branch remains
source-reviewed only. Parent's corrected installed replay did execute a real
server logout followed by an unauthorized upload: 401, visible explanation,
login focus, cleared capability/file input, and no published profile.

`evidence/round07/reviewed-browser.json` also records a corrected retry after
validation hold, an injected inventory-fetch failure after confirmed import,
explicit refresh recovery, unchanged dirty name/port/search and selected IDs,
and cancellation hiding the return control. The corrected response sequence was
`[201, 201, 201, 422, 409, 201]`. Collision bytes and instance identity/key were
preserved. The review-corrected frozen regression at that point had **575 passed,
1 retained Windows failure, 5 skipped, 4 deselected**, zero guard events;
`final-frozen-population.json` records its 581 selected test IDs.

Inspecting the actual 360 px import screenshot found a remaining feedback
inconsistency: after a successful explicit refresh, the local import note still
showed the earlier refresh failure. Added a small pending-refresh state so a
successful refresh updates that note without changing membership. The browser
oracle now rejects stale failure feedback after recovery. Earlier captures and
manifests remain historical and are not overwritten.

Publication-source evidence uses `publication-package.json`,
`publication-browser.json`, `publication-regression.log`,
`publication-population.json` and `publication-render/` in `evidence/round07/`.
Unlike earlier overlay builds, this package and test run use the same exact
frozen Git index source with no overlays. The future commit differs only by
receipt/index/evidence additions. Verify its executable source blobs against
`publication-population.json` before commit.

The publication source completed with **575 passed, 1 retained Windows
interface-binding failure, 5 skipped, 4 reviewed deselections**, zero guard
events. Exact selected population: **581**. Its frozen source tree is
`17e064157ca1903379ef91058a3eb584cc65dca9`. No known baseline failure was
removed or silently skipped.

The wheel built from that same tree passed the hardened installed replay.
Imports, unsafe rejection, collision, corrected retry, generic refresh-failure
recovery, dirty-field/search/member preservation, cancel recovery, real expired
session rejection, login focus, no overwrite and revision-2 service editing
all passed their declared synthetic assertions. Identity/key were preserved;
the unauthorized upload produced no file. The browser replay left no management
process running. Twenty state captures (five states at three actual viewport
sizes plus CSS-equivalent reflow) reported zero page overflow, unnamed-control
heuristic findings, small effective targets or external page requests.
Actual 200% browser zoom, native file-picker/complete keyboard usability,
confirmed-import/refresh-401 execution and human acceptance remain open.
