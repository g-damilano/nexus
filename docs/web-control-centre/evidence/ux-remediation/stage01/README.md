# UX stage 01 — bounded service presentation projection

Receipt: NEXUS-UX-20261203-S01-LOCAL. Starting owner branch
`work/ux-remediation-v1`, checkpoint
`1becb49c2b5b1259266e09a5772b172968476526`. **Execution PASS_SCOPED;
independent review, integration, publication and stage closure pending.**
No Git staging, commit, merge, rebase or push performed by this line.

**Review override:** independent review reproduced three new failures in nine
contradictory-projection assertions; the failed checkpoint records S01/S02 FAIL.
The bounded repair now passes producer replay, but S01/S02 and stage 01 remain
HOLD pending independent repaired-artifact review. See
[the remediation receipt](review-remediation/README.md). Original scoped
positives below are historical execution records, not aggregate acceptance.

## Delivered candidate

Only production changes are `src/nexus/management/static/app.js` and its exact
`nexus/management/static/app.js` mirror. No server, authentication, engine,
bootstrap, Docker, transport, CSS, canonical asset, schema or default changed.

One reusable presentation derivation feeds Control and Service status:

- Match status by stable service identity, port and desired revision; require
  an unambiguous port for anonymous legacy records. No port-only join.
- Positive request availability additionally requires current configuration
  revision, matching event/current generation, passive-request provenance,
  nonhistorical event, finite source time, current live admission and the existing
  freshness budget. Delayed/conflicting/unprovable evidence remains unknown.
  Correctly identified historical/storage facts are retained independently.
- Project configured addresses directly from the existing authoritative desired
  snapshot's `configured_address`, not an old status row or a guessed host.
  Configured address is never described as an observed listener.
- Show qualified saved-only, confirmed stopped, request-success/incident,
  observed pending and cleanup summaries. Existing detailed revision/admission/
  retained-intent ledger remains visible; card redesign belongs to stage 02.
- Reuse unchanged `controlBlocker` and unchanged plan/review/action sequence.
  Highlight a relevant existing permitted action; request incident can open
  existing Service status without a probe. Each blocked action has a visible
  reason and exact `aria-describedby` relation, not a hover-only title.
- Expiry re-derives Control and status without network traffic and preserves
  the originating service-action focus. Failed inventory refresh retains exact
  nonsecret draft but disables stale selection/Save until successful recovery;
  independently authorized retained Stop remains unaffected.

No additional framework, runtime dependency, eligibility authority or permission
rule. A single-agent source/render review examined actual desktop and mobile
screens. The full-page composition remains long and text-heavy: **not** UX01–UX11
closure or measured cognitive-effort improvement.

## Stage 00 dependency and alternatives

Read the handoff, goal, v0.2/v0.3 product specs, deployment spec, canonical design
README, UX review/plan/register, index, latest receipts and exact pinned private
v0.3 directive. Separate coordinator authority audit recovered six immutable
objects; native method applicability remains HOLD. No private source in Git.
Actual substitute: structured-English contract/role review, NO_CHANGE comparison
and non-compensatory executable counterexamples; not native certification.

Coordinator's exact raw-LF baseline matched all 201 historical inputs:
**1866 passed, one retained Windows failure, 5 skipped, 4 deselected**, zero audit
events. Sole failure:
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
Recovery publication checkpoint:
`de5caeda6cdd8ac5e2f408fc2777d31929b96748`. Its evidence is coordinator-owned,
not reproduced or silently substituted by this line.

The UX line independently verified 91 raw-LF source/root-mirror/wheel/installed
pairs and four canonical assets; see stage00 custody and actual installed
before-state reports. The initial Windows working-byte wheel is separately
identified; its CRLF bytes are not passed off as raw Git.

NO_CHANGE reproduced false prior-service success on a reused port, old status
address binding, revision/generation/historical mismatch promotion, tooltip-only
blockers and enabled stale inventory selection/Save. Draft membership and
canonical backend safety were already preserved. Prefer bounded projection to
no change; reject broad redesign for this dependency stage.

Initially proposed a server status-revision field. Further contract recovery
found the desired snapshot already provides the address. **No server edit was
necessary or made.** This eliminates the metadata coordination dependency.

## Exact execution and artifact

Python 3.12.10, isolated G: environment; Chrome 158.0.8127.38.
`custody.json` records all dependency versions and exact 91 package-file hashes.
Candidate wheel:
`G:/NexusQualification/ux-runtime/candidate3/artifacts/nexus_router-0.1.0-py3-none-any.whl`,
SHA-256 **5b176c1d183efbaae35b60405ad04d0d2890f244fbff6206d920a3d4fe5a9b1a**.
Installed import root: `G:/NexusQualification/ux-runtime/candidate3/installed`.
All new temporary state/profiles/cache/browser data stay under G: qualification
directories. Developer wheel is **not** ordinary host installation qualification.

| Replay | Actual result / retained evidence |
| --- | --- |
| Unchanged offline guard self-check | PASS; application bind/connect/DNS/process blocked, internal asyncio socketpair permitted. Guard is not an OS sandbox. |
| Five unchanged affected test files before | 170 passed, 15.17 s; stage00 `targeted-before.log`. |
| Same files plus new case-gate tests | **180 passed**, 14.61 s; `targeted.log`. Ten new tests reject false/missing/truthy/unexecuted or compensated critical results. |
| Historical installed population, exact 38 files | **1193 passed**, 101.96 s; `installed-tests.log`; exact collected IDs in `installed-collection.log`. Launcher preserves every existing audit protection and changes only import root after exact installed/source byte comparison. |
| Projection counterexamples | **17 explicit assertions true**; `projection-after/counterexamples.json`. Actual HTTP mutation count zero; exact configuration hashes equal. Earlier paired negatives retained in stage00. |
| Extended canonical control replay | **29 explicit assertions true**, including all 16 existing cases; `action-after/action-counterexamples.json`. |
| Empty/unavailable distinction | **3 assertions true**; `empty-after/report.json`; paired installed baseline under stage00. |
| Unchanged diagnostic replay | **8 scenarios true / 9 captures**; `diagnostics-after.json`. |
| Unchanged history restart replay | **7 scenarios true / 12 captures**; `history-after.json`. |
| Unchanged archive/recovery replay | **15 scenarios true / 18 captures**; `archive-after/report.json`. |

All final browser runs: zero guard events, blocked page requests and page errors;
all reported capture heuristics show no page overflow, unnamed controls or
sub-44px targets at 360×800, 768×1024, 1440×900. These are scoped heuristics, not
complete accessibility or human usability. Actual paired PNGs and DOM/layout
facts for affected projection/action/empty tasks are retained; the unchanged
archive replay's full 18-capture matrix is retained too.

`task-trace-after.json` and stage00 `task-trace-before.json` contain actual
scripted activation/field-entry traces, focus snapshots and elapsed automation
time **including screenshots**. No artificial human timing, decision burden,
scroll-distance measurement or satisfaction claim is made.

### Replay commands

Set `LOCALAPPDATA=G:/NexusQualification/ux-runtime`,
`TEMP=TMP=G:/NexusQualification/ux-runtime/tmp`,
`PYTHONPATH=<this worktree>`. Use the isolated Python executable with `-P`.

```text
scripts/safe_pytest.py --check-guard
scripts/safe_pytest.py tests/test_management_visual_contract.py tests/test_management_server.py tests/test_management_service_control_http.py tests/test_service_diagnostics.py tests/test_service_diagnostics_review.py tests/test_management_ux_projection.py -o addopts= -q -ra --tb=short
scripts/management_ux_installed_tests.py --installed <installed> --source <matching raw source fixture>
scripts/management_ux_installed_tests.py --collect-only --installed <installed> --source <matching raw source fixture>
scripts/management_ux_projection_browser.py --installed <installed> --browser <chrome.exe>
scripts/management_ux_action_browser.py --installed <installed> --browser <chrome.exe>
scripts/management_ux_empty_browser.py --installed <installed> --browser <chrome.exe>
scripts/management_diagnostics_browser.py --installed <installed> --browser <chrome.exe>
scripts/management_history_browser.py --installed <installed> --browser <chrome.exe>
scripts/management_archive_custody_browser.py --installed <installed> --browser <chrome.exe>
```

Baseline projection/action runs require explicit `--baseline` to retain negative
observations without qualifying them. Candidate defaults fail on **any** result
that is not exactly true. Before/after fixtures and operator task are otherwise
identical; no altered server policy or relaxed backend oracle.

Build/reconstruction: materialize the starting commit with both
`git -c core.autocrlf=false -c core.eol=lf archive`, overlay the two app.js files
identified by `source-manifest.json`, build with `pip wheel --no-index --no-deps
--no-build-isolation`, install to a separate G: target with `--no-index --no-deps`,
then run custody and replays. Test fixture source root must contain the unchanged
tests/scripts and the exact packaged bytes. Installed launcher asserts no Nexus
module imports from the root mirror or F: source. New test tools are not runtime
package dependencies.

## Negative/intermediate evidence and discovered relationships

- Initial build in existing F: environment lacked setuptools. Created an
  isolated G: venv; runtime/test dependency versions match the supported existing
  environment. No global install. Build artifacts accidentally created in this
  worktree were cleaned only for the files generated by this line; original
  tracked egg metadata restored exactly, generated build moved to G: scratch.
- First new CDP harness used top-level await; fixed the harness to an async IIFE
  before successful replay. Not a product failure.
- A first conservative candidate removed saved-only configured-address copying.
  The added capability-preservation case caught it:
  `intermediate-address-regression.json` records false. Resolved from the real
  desired-snapshot field, not by weakening the oracle. `final-to-candidate1.patch`
  permits reconstruction of that rejected production candidate.
- Source review found that binding *all* status/storage/history to the last
  event's current config revision would hide legitimate unknown/corrupt-storage
  evidence. Kept historical identity binding separate from positive availability
  binding; final unchanged history and archive suites pass. This source-review
  risk was corrected before running a failing history candidate; do not invent
  an observed failure.
- Original reused-port address assertion required every address to disappear.
  Refined the fixture to change actual desired host from 127.0.0.1 to 127.0.0.2
  while retaining the old response; the stronger oracle now requires **no old
  address and the exact new desired address**. Original observation retained.
- One concurrent Chrome startup hit a Windows `DevToolsActivePort` read sharing
  error before authentication. A single isolated rerun passed. No application
  assertion, audit guard or browser readiness oracle weakened.
- Impact token validity is bound to exact current peer context/revisions, not a
  new wall-clock TTL. Changed peers during review yield actual 409 and zero
  adapter execution. A genuine completed server mutation followed by synthetic
  fetch transport rejection is distinct from an HTTP 502: both are tested and
  never automatically replayed.

## Protected obligation trace

| Invariant | Preservation evidence / residual scope |
| --- | --- |
| INV01 | Exact selected ID retained through failed/recovered inventory; no widening; zero incidental HTTP mutations. Engine and selector policy unchanged; full later selector matrix remains stage 04. |
| INV02 | Dirty port and membership survive refresh failure. No secret persistence added. Existing stale-draft cancel/reopen defect is **not fixed**; stages 03/05 remain mandatory. |
| INV03 | Configured address/desired revision, actual lifecycle/admission/applied state, and fresh request success are separate fields and tests. |
| INV04 | Delayed/wrong identity/revision/generation, expired/historical/dry-run/unavailable evidence never promotes health. Historical/storage evidence remains separately reachable. |
| INV05 | Unchanged canonical blocker/plan/action, exact target/revisions, review/cancel; pending and uncertainty fenced. No mutation on projection or navigation. |
| INV06 | Existing shared-impact confirmation preserved. Changed peer context rejects old token. No tunnel engine or ownership change, no new live qualification. |
| INV07 | Retained cleanup survives simultaneous desired/inventory/status failures with fresh server control; Stop cancel/confirm and focus replayed. |
| INV08 | Unchanged session/CSRF/private server authority and credential/archive contracts; installed 1193 and archive 15-case replay retained. No private state/keys/tokens/raw logs in public evidence. |
| INV09 | Four canonical design assets and other six UI assets unchanged; exact root mirror; real responsive renders/keyboard focus. Full 320–1920/zoom/AT/contrast acceptance remains later/independent. |
| INV10 | No capability removed. Saved-only address regression explicitly caught/fixed; disabled reasons visible; cleanup and status inspection reachable. Broader composition/cognitive-effort repair remains stage 02 onward. |

UX01/UX05 and the stage-01 portion of UX03 are addressed only in this bounded
state/action scope. UX02/UX04/UX06–UX11 remain independently classified in stage00
and governed by their later register cases. The acceptance register keeps all
**41** obligations: **9 PASS_SCOPED execution records, 32 NOT_RUN**; no later
critical case closed or waived.

## Gates and handoff

- G00: exact directive recovered; native method applicability HOLD.
- G01–G05: bounded single-agent contract/alternative review; protected product
  intent unchanged. Independent review pending.
- G06/G08/G09/G10: PASS_SCOPED for recorded synthetic installed application,
  tests and custody only. Coordinator final integrated frozen replay still due.
- G07/G14: scoped actual render/keyboard/accessible-reason evidence; cognitive
  efficiency, complete accessibility and human acceptance remain HOLD.
- G11/G12: concrete upstream discovery removed unnecessary server metadata;
  reused existing guard/CDP/backend; no framework or broad redesign.
- G13/G15: whole-product delivery/convergence HOLD; no clean-round claim.
- G16: HOLD until coordinator commit, exact remote readback and default-branch
  index. Local work not claimed published.
- G17: reproducible local source/artifact/replay custody scoped; native/full
  integrated continuity HOLD.

Coordinator: review the exact manifest/source/tests and retained negatives;
integrate with the separately owned Docker branch only under your freeze;
run final shared-source tests/render where integration affects semantics,
publish atomic source/tests/receipt and verify remote/index custody. Do **not**
proceed to stage 02 based solely on these local execution results.

### Coordinator freeze authorization

After receiving this local handoff, the coordinator authorized a local-only
coherent commit on `work/ux-remediation-v1`. The preceding uncommitted status is
historical. Source, tests, paired evidence, retained intermediate negative,
receipt and register execution records are frozen together. The staged-byte
audit is retained in `increment-manifest.json`. No push, merge, stage 02
implementation, independent-review acceptance or stage closure is authorized
by this local persistence step. G16 remains HOLD for remote/index custody.

### Frozen-LF audit and expanded independent-review failure checkpoint

The freeze audit detected mixed CRLF/LF in both tested working app.js copies.
Original working/source SHA-256 `b10f2a0a5328a089914c07abee589fca31c40aba3e7aae105fab7876d64f4ffd`
normalizes **exactly**, with no semantic change, to staged Git LF SHA-256
`bcf143bddddf3d463d0e971e82330650406b2d59a4dd00d37d26c275dadab8e1`.
Both owned working copies now equal the staged LF bytes. The original
`source-manifest-working-bytes.json`, candidate3 wheel/source locators above
and `candidate3-line-endings.json` preserve exact reconstruction of b10f…
from the committed LF source. No reviewer source/harness/report was modified.

An additional exact staged-LF candidate was built in
`G:/NexusQualification/ux-runtime/candidate4-source`, installed at
`G:/NexusQualification/ux-runtime/candidate4/installed`, wheel
`G:/NexusQualification/ux-runtime/candidate4/artifacts/nexus_router-0.1.0-py3-none-any.whl`,
SHA-256 `3d4253649ef4e4a566a4592fd3e78ab2537056e83bac0613e373367aa8ada3f8`.
All 91 source/mirror/wheel/installed pairs match exact LF bytes.
`frozen-lf/` retains the audit, 180-pass targeted replay (11.63 s), 1193-pass
installed replay (135.79 s), and unchanged 17/29/3 author, 8 diagnostic,
7 history and 15 archive scenarios. All completed replay guards are empty.
Six representative fresh exact-LF screenshots are included; full generated
render-file hashes/approved G: locators are in `render-artifact-locators.json`.
These unchanged-positive repetitions are byte-custody replay, not convergence.

One exact-LF archive attempt encountered a Windows sharing PermissionError while
reading the just-created encrypted download; one unchanged isolated rerun passed.
Original DevTools startup and this download read race are harness/environment
limitations, not waived product assertions. No readiness/audit oracle changed.
The initial reverse-patch generator also used Windows' default codepage: retain
`superseded-reverse-patch-cp1252.patch`. Explicit UTF-8 fixed it; applying the
corrected LF reverse patch, normalizing any Git checkout CRLF, and restoring the
recorded candidate1 CRLF line map reconstructs the exact rejected original
source SHA-256. That reconstruction was executed successfully.

The coordinator's independent reviewer independently verified all 91 original
b10f… candidate3 pairs and the author 17/29/3 and ten pure gate tests. Their new
unchanged nine-case harness produced **6 PASS / 3 FAIL**, no runtime mutations.
The copied public original report is
`review-remediation/reviewer-report-before.json` (original file remains owned
and unchanged by the reviewer). Findings:

- **UX-S01-IR1:** an injected optional conflicting top-level status revision
  made the frontend's own reason unknown, but `eventBound` ignored `bound` and
  still promoted availability. Current backend does not emit that optional
  field; this is explicitly a defensive-input contradiction, not a claimed
  canonical backend fault.
- **UX-S01-IR2:** missing/unconfigured canonical `runtime_binding` made controls
  unavailable but retained live/active row evidence still promoted availability.
  No unauthorized backend action was demonstrated.

S01/S02 now record FAIL while retaining their original PASS_SCOPED execution
history; the other seven scoped records and 32 future NOT_RUN obligations do
not compensate for these critical failures. This local commit intentionally
preserves the failed source checkpoint. Next bounded repair must require both
consistent `bound` and configured runtime authority for positive event binding,
without hiding history/storage, removing desired-address copy or weakening
current valid retained Stop. No server/schema/permission change or stage 02 work.
The reviewer owns the independent harness/report; those original files are
left unmodified and unstaged by this line.

Before repair, this line also replayed that **unchanged** independent harness
against exact-LF candidate4: **6 PASS / 3 FAIL**, expected exit 1, the same
three contradictions, zero runtime mutations. Preserve
`review-remediation/failed-lf-independent-counterexamples.json`.
Candidate3's CRLF line map was executed against this checkpoint's LF source and
reconstructed the original b10f… bytes exactly.
