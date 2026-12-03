# Round 10 — browser control integration

Receipt: NEXUS-DEV-20261203-10. Owner: `feature/web-control-centre-v01`.
Recovered checkpoint: `ac518c6a2d84c51611ce39dbc774f5ceb4047295`.
Scope: guarded browser integration, not live qualification or product acceptance.

## Recovery, authority and target

Recovered AGENTS, handoff, goal, UX v0.2, endpoint specification v0.3, deployment
specification, actual design assets, component index and rounds 08–09 receipts.
Round 09 source and publication were pushed and exact-readback verified before
starting this increment. Main received README only.

Recovered the pinned private Kairos directive again by authenticated blob API;
decoded bytes matched SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Private bytes remain outside this repository. Separately recovered CALR_ROUTE
original, RVR_CALR original and SOURCE_INDEX with the exact blobs and SHA-256
values in `method-authority-recovery.md`. The index still identifies unresolved
native sources/latest authority. G00/native execution and complete G17 remain
HOLD. Actual substitute: bounded textual workflow comparison, architecture
review, independent counterexample review and synthetic integrated tests.
No native-method certification or full-history recovery is claimed.

Frozen checkpoint baseline: **178 passed**, zero guard events. Exact five-file
population, command and checkpoint: `evidence/round10/baseline.log`. This is a
fresh replay, not adoption of the previous receipt.

The human objective remains a working browser-operated VPN product, including
installation/recovery and actual evidence acquisition. This increment connects
the existing guarded backend, without silently authorizing VPN operation or
adding synthetic evidence to product code.

## Narrow alternatives and role handoff

| Candidate | Same operator task: control one selected service | Disposition |
| --- | --- | --- |
| NO_CHANGE | Browser can only edit desired configuration; backend control remains inaccessible. | Safe baseline, but no progress on executive controls. |
| A1: inline service actions, server plan, contextual disruption review | Keep service identity and state visible; use the same backend revisions, impact and action contract. | Selected: minimal new ownership, reusable for saved and retained-only services. |
| A2: separate operation wizard/control engine | Re-enter service context and maintain a second operation representation. | Rejected for this slice: no demonstrated benefit over A1; higher drift and recovery cost. |

This is a qualitative design comparison, not measured comparative usability.
Selection prioritizes useful control integration, dependency reuse, low rework
and fail-closed behavior. A full account/live-proof issuer is still a larger
dependency; installing another engine or accepting HTTP-supplied proof is not
an admissible shortcut.

Parent owns coordination, recovery, regression/source custody and receipt.
A separate implementation agent owns the canonical static UI/mirrors. A separate
test agent owns the isolated browser replay and harness tests. Independent
review is distinct from parent sequential checks; actual review scope and
findings must be recorded before qualification.

## Protected obligations and canonical workflow

R10-01: Use the existing header sessions, CSRF, origin checks and canonical
plan/action/state endpoints. The client must not issue qualification evidence,
invent runtime authority, infer availability, or widen selected membership.

R10-02: Read saved desired, last successful applied, retained cleanup and current
runtime admission/scope separately. Availability remains unknown. Preserve
runtime-only retained services after desired removal so stop/recovery stays
reachable. A changed desired configuration is not silently applied.

R10-03: Default adapter-free management has no usable runtime action controls.
Explain the missing integration/evidence. A configured trusted integration may
offer server-planned actions, but a blocked plan must not issue an action.

R10-04: Capture exact expected control/configuration revisions. Request a plan
for the chosen service/action. For a disruptive action, show the exact server
target, retained endpoint membership, affected service identities and consequence.
Cancel/Escape must send no action. Confirm must use the reviewed revisions and
server impact token, not silently replan and act on different impact.

R10-05: Lock duplicate operations and competing local edits while planning or
performing an action. Show progress. Refresh authoritative state afterward.
On stale/error/uncertain response, do not retry an action automatically. Require
fresh state before another attempt. Session expiry must not replay a command.

R10-06: Preserve guided drafts, explicit mixed endpoint selection, import,
copy/configure controls and advanced disclosure. Stop remains possible from
retained intent even when configuration/qualification is unavailable. Return
focus to the originating service/action or a stable fallback after rerender.

R10-07: Use the actual navy/teal design tokens, components, mark and icons.
Render actual application states at the required widths; inspect overflow,
accessible names, action targets and keyboard operation. Layout heuristics are
not full accessibility or human acceptance; viewport emulation is not actual
browser zoom.

## Qualification ceiling and frontier

No product-side proof fixture, runtime factory enablement, credential migration,
live probe, deployment, release, repository setting change or main runtime merge
is authorized. Synthetic trusted claims and fake adapters are test-only.
Installation-to-service, account setup, evidence freshness acquisition, verified
service traffic, incidents/history, full accessibility and recovery remain
required work. Docker/Actions constraints and legacy runtime behavior remain
unchanged.

## Counterexamples and corrective work

Independent static review identified two cleanup-access failures in the
in-progress implementation:

1. A corrupt/missing desired configuration rejected the whole refresh, despite
   a valid control snapshot retaining the service's cleanup intent.
2. A transient configuration GET failure produced a null editable revision.
   Comparing it to a fresh non-null control revision then disabled Stop.

Correction: adopt control independently; guard start/reconnect/edit/save by
editable configuration consistency, but allow server-planned Stop from fresh
retained control evidence. The final bounded independent static recheck found
no remaining material issue in these boundaries.

Parent review also found stale lifecycle/admission projections could still say
“currently runtime-applied: yes” after an uncertain action. Shared state rendering
now explicitly marks old snapshots stale in Control, Status and Advanced and
suppresses that current-apply assertion until refreshed.

The first installed control browser replay passed 15 scenarios and six render
checks. A separate **existing** import/editor replay then failed at
`upload-refresh-failure-and-retry`: the new recovery-friendly refresh swallowed
an inventory failure and hid the established “import succeeded, refresh failed”
warning. This is an implementation regression, not a defective old oracle.
The first broad replay (893 passed, one retained failure) and installed component
replay (268 passed) did **not** detect it. Preserve those narrower passing results
without promoting them to product acceptance.

Correction must preserve independent retained cleanup while returning inventory
availability to the import workflow, retaining its pending-refresh warning until
inventory recovery. The unchanged older browser scenario is the regression
oracle; it must not be removed to obtain a pass.

Superseded source/package/population evidence: `evidence/round10/initial-*`;
the first control replay is `browser-report.json`. These records overlap and
cannot be summed. `initial-ui-reconstruction.patch` reconstructs the superseded
failed UI from this increment's corrected source in a disposable checkout
(both required mirrors); the initial manifest pins its exact original blobs.
One parent manifest check mistakenly compared generated
`__pycache__` files after testing; it was corrected to enumerate tracked Git
source blobs. No runtime/source file was changed to repair that harness error.

The initial-source reconstruction patch passed `git apply --check` against the
corrected frozen checkout. No package source changed during that check.

Native authority, real evidence acquisition, actual browser zoom and
whole-product delivery remain HOLD regardless of component counts.

## Design and interaction scope

The implementation retains the actual canonical design assets and service-first
composition. A native dialog provides explicit stop/reconnect target/impact
review, cancel/Escape handling and focus return. This is a bounded alternative
to a separate operation wizard; no framework or second control plane was added.
No automatic action follows login, save, refresh or evidence recovery.

Extra textual lifecycle/revision distinctions on service cards are an interim
clarity trade-off, not a claim of optimal cognitive economy. Detailed retained
intent is also available through the existing Advanced disclosure. Complete
operator usability, screen-reader operation, contrast combinations, actual
browser zoom and lifecycle history/incident guidance remain open.

## Corrected execution evidence and reproduction

Final frozen executable source tree:
`aff17919035f7f87a3d1767221585c5415485de6`.

- Full guarded regression: **893 passed, 1 retained Windows interface-binding
  failure, 5 skipped, 4 reviewed capability deselections**. Exact selected
  denominator: **899**. Zero audit-guard events.
- Isolated installed wheel: **268 passed** across the explicit ten-file
  backend/control/lifecycle/harness/adoption population. All **70** tracked
  package files matched the installation and every installed package member
  matched its wheel bytes. Actual imports came from the isolated installation.
- Corrected installed control browser: **15 scenarios passed**, six actual
  Control/stop-review captures at 360×800, 768×1024 and 1440×900; no page overflow,
  unnamed controls, undersized target heuristics, audit-guard events or blocked
  page requests. Edge **158.0.4370.45**, JavaScript **15.8.13.4**. These are
  bounded heuristics, not full accessibility.
- The **unchanged existing** installed import/editor replay now passed, including
  the previously failing successful-import/failed-refresh warning, explicit
  refresh recovery, search-hidden membership, conflict/rejection/corrected retry,
  draft preservation, create/edit, logout/expired import and retained installation
  identity/key. Twenty prior render checks passed; its CSS-equivalent viewport
  check is **not actual 200% browser zoom**.

Final evidence: `evidence/round10/final-population.json`,
`final-regression.log`, `final-installed.log`, `final-package.json`,
`final-browser-report.json`, `final-browser-artifacts.json`, and
`final-compatibility-browser.json`. Screenshots/layouts have SHA-256 manifests.
The package SHA-256 is
`495863baed269bb3aaaeb5808299fec5eef14657028f07d19ec8e94e6ff28b3c`.
Manifest dependency versions and source blobs define the replay population;
builds are developer candidates, not bit-reproducible releases.

Independent publication review additionally verified 13 critical paths and
142/142 source Git identities. It found the Windows archive had transformed
139 replay inputs from LF to CRLF; three inputs were exact. All 70 package files
and served assets match the candidate/wheel bytes, not raw Git LF bytes.
`package-source-custody.json` records raw Git and frozen/package SHA-256 values
and checks the exact newline-only transformation for every input. No
non-newline delta was accepted. This explicit distinction does not create a
new replay or resolve native-method authority.

The browser harness correctly rejected an installation nested inside its frozen
source checkout. A second byte-verified installation of the same wheel outside
that checkout satisfied its isolation precondition; no source policy was relaxed.

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <frozen-source>
python -m pip install --no-deps --target <private-install-outside-checkout> <wheel>
python -m scripts.management_control_browser --installed <private-install-outside-checkout> --browser <Edge-or-Chromium-executable>
python scripts/replay_management_candidate.py --stage <frozen-wheel-stage> --state <fresh-protected-synthetic-state> --browser <Edge-or-Chromium-executable> --port 19765 --exercise-upload
```

Initialize only a new disposable compatibility state with the installed
`prepare_state()` first; use approved private temporary storage and a free
numeric loopback port. The control harness creates its own isolated state.
Installed pytest replay uses the unchanged `safe_pytest` launcher with ROOT at
the frozen test checkout and SRC at the isolated installation, then its explicit
manifest population, as in round 09. The only allowed browser process is the
owned isolated Chromium launch; requests stay on the fixture origin.

These tests invoke real DOM handlers and authenticated HTTP/coordinator
boundaries. Transport and qualification claims are simulated. DOM `.click()`
is not a pointer/file-picker usability test. Escape and focus return use actual
browser keyboard dispatch. No VPN runtime or live evidence acquisition is
used in the new browser fixture; round 09's unchanged fake-process canonical
runtime integration remains in the regression population.

## Gates, learning and next frontier

G01–G05 have bounded requirement/architecture traceability above; this is not
human acceptance or an empirical UI-family comparison. G06/G08/G09 are
PASS_SCOPED for the declared simulated and installed populations, with the
retained full-suite failure explicit. G07/G14 have bounded actual-render and
keyboard evidence only. G10–G12 preserve negative evidence, source versions
and a reusable small harness over existing CDP infrastructure. G00/native
authority, complete G13–G15/G17 and whole-product acceptance remain HOLD.
G16 awaits this increment's commit, exact readback and README-only index.
Do not count repeated/overlapping replay as new convergence rounds.

Learning: separating cleanup authority from editable configuration is necessary,
but making refresh fault-tolerant changes callers' error contracts. Preserve
explicit partial-result semantics and replay older integrated workflows, not
just new action tests. The old browser regression found a real omission that
893 passing component/source tests did not establish away.

Ranked next frontier:

1. Canonical account/credential handling and a qualified configuration/runtime
   factory; acquire/cache/invalidate actual authorized evidence without
   HTTP-supplied permission or profile scripts. Develop safely offline first.
2. Qualified isolated Linux/native or container installation/recovery and service
   journey when the required environment and explicit live-test authority exist.
   Do not silently start a Podman machine, change Actions settings or provision.
3. Verified availability/incident observations, contextual recovery, remaining
   executive operations and complete accessibility/actual zoom qualification.

No release, supported-installation claim, live operation, production merge or
fixed-point change follows from this increment.
