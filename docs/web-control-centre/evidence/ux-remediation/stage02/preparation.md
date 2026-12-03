# Stage 02 preparation: executive composition

Status: **preparation only; no implementation or acceptance**. Owner inspected:
`work/ux-remediation-v1` at `829573287ea91f151d16c2f70345291f67c042d8`.
No UI, production, tests, register, index or Git writes are authorized by this
document. No new browser workload, prototype render or usability trial ran.
Stage 01 publication/G16 and explicit coordinator greenlight remain prerequisites.

## 1. Authority, custody and next owner

Apply the existing stage-02 plan and exact C01-C03 definitions in
`docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md` and
`UX-ACCEPTANCE-REGISTER-v1.json`. Preserve all UX01-UX11 and INV01-INV10
obligations; this slice addresses only executive composition for UX01/UX05/UX06.
It does not complete the editor, selector, conflict recovery, account workflow,
diagnostic composition, deployment or full accessibility stages.

The pinned v0.3 directive was previously recovered at SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Use sections 1-14.4 and the existing method-recovery receipt. Actual method here:
source-grounded structured-English product/interaction comparison and proposed
non-compensatory acceptance cases. Native-method applicability remains HOLD;
no certified CALR/RVR/DoE execution or independent preparation review is claimed.

**Do not merge or rebase the original 829573 owner.** After G16, the coordinator
will create `G:/NexusQualification/ux-stage02-v1`, branch `work/ux-stage02-v1`,
from the verified published feature HEAD. Only this preparation file may be
copied byte-exact into that worktree. Do not move other untracked files, reviewer
artifacts, caches or history. Preserve the original owner and its publication.
No actual stage-02 source change until separate explicit authorization.

On that new owner, recover the resulting exact HEAD, actual source/test hashes,
AGENTS and latest receipts before using any locator below. Coordinate later
integration by the coordinator's bounded cherry-pick, not a speculative merge.
Independent stage-08 work may branch from the same verified feature checkpoint;
this proposal gives it no UI ownership or host/deployment authority.

Coordinator-reported context, not fresh execution by this preparation:
candidate5 independent review passed; combined runtime has 92 paired package
files, app.js `699ef646b8ad47be510b8a004a81b26d31b4d94aa5b403365ba72de00df12126`;
test-only fixture follow-up collected/passed 1194 installed cases without a
runtime rebuild. Latest coordinator full replay reports 1972 passed, one known
Windows failure, five skips and four deselections, zero audit events, with 222
source hashes and 41 ordered obligation definitions verified. Preserve actual
published populations/receipts after the new owner is seeded; do not substitute
these supplied counts for its necessary before/after replay.

## 2. Inspected baseline and bounded problem

Current owner raw Git asset identities:

| Asset under `src/nexus/management/static/` | Git blob |
| --- | --- |
| app.js | `9b60207b66290c2f6ba709670df4d28070e8b243` |
| index.html | `ab8174e481a2faee19cd973c0fb1ceace464385e` |
| style.css | `c51b30e5ff9da87456b4c29524c4ee5dbded86e6` |
| components.css | `cca6ffe49cbe588c63f1f9bdebcd7811e2f0d882` |
| tokens.css | `b6857fdc7da4acc1f7a28007498404b3883b61ca` |
| icons.svg | `9986cd8c5fd1d7c21e398ba4992d4a22f019848c` |
| nexus-mark.svg | `04ff014c96e38e0fcf5948eb193d769849ffb54a` |

Observed source, consistent with prior installed renders:

- `index.html` #message and workspace evidence paragraph, Control runtime label/
  summary, and per-card text repeat explanatory material. The action-result
  message is not interchangeable with a generic runtime caveat.
- `renderServices` currently orders identity, address, summary/badge, evidence
  reason, raw control ledger, membership, then actions. Disabled-action reasons
  are already visible and individually described; preserve that correction.
- `appendControlState` prints lifecycle/admission/scope, several revision facts,
  time and cleanup. `renderAdvanced` repeats the detailed ledger and exact
  intent membership. It remains one canonical evidence model.
- #library follows the inline editor; its full account form is exposed by
  default. Import has its own native disclosure. `renderAccounts` uses exact
  endpoint IDs and retains missing selected IDs.
- `editor-import` currently opens #profile-import directly. Any new outer
  disclosure must also open before focusing #import-region. Existing
  return-to-selection, input clearing, expiry handling and submit handlers
  must keep working.
- `renderServices` rebuilds the cards, including on freshness expiry.
  Existing action focus keys do not by themselves preserve a newly introduced
  native details summary's focus/open state.
- Canonical `.nx-columns` supplies two desktop columns and one at <=720px.
  `.nx-row`, `.nx-stack`, `.nx-tight`, `.nx-service`, `.nx-btn` and the scoped
  application stylesheet already provide the required composition primitives.

Inference to test: relevant actions and qualified state can become easier to
locate when raw ledgers and unrelated forms are disclosed on request. No human
speed, satisfaction or cognitive-effort improvement is yet measured.

## 3. NO_CHANGE and two minimal alternatives

All alternatives retain the same projected facts, service identities, controls,
server authority and design assets. No alternative can compensate for a safety,
availability, capability or preservation failure.

| Alternative | Composition | Expected benefit / uncertainty | Cost and risk |
| --- | --- | --- | --- |
| A0 NO_CHANGE | Current two-column cards, default technical ledger, default account form, import disclosure | Retains existing qualified behavior; current irrelevant exposed content remains | Lowest change cost; does not meet C01/C02 improvement outcome |
| A1 progressive cards | Retain existing responsive card grid; normal task-led card order; native per-card Service details; compact library entry opens existing forms in one native task disclosure | Lower exposed irrelevant content without new navigation; meaningful controls remain direct | Smallest source delta; requires exact disclosure/focus restoration and correct library/import opening |
| A2 compact row-cards | Same facts, actions, disclosures and library behavior as A1; use one column of compact article rows at desktop, wrapping to the same mobile order | Could improve serial identity scanning at 25 services; could increase page height or make long-label action alignment worse | Additional Control-only layout rules and responsive evidence; no table, sidebar, truncation or new workflow |

**Provisional choice: A1**, because it reuses `.nx-columns` and the positive
card grammar with the fewest new layout decisions. This is a source-grounded
engineering preference, not human approval or observed dominance. Keep A2 as a
textual alternative unless paired tasks reveal a concrete layout problem.
Do not implement both full variants merely to claim an experiment.

Both candidates use the same library/disclosure policy so a later A1/A2
comparison can isolate layout rather than change eligibility or workflows.
Reject a cosmetic-only change that leaves the default ledger/form accumulation,
or any apparent simplification that deletes actions or conceals blockers.

## 4. Shared normal/details composition contract

### Card order and normal facts

Preserve server/projection collection order and stable identities; do not sort
by changing availability or visual position. For every service:

1. Service ID/real location label; neutral existing globe for mixed membership.
2. Qualified operational summary with semantic icon/text, and separate
   availability/lifecycle facts when they differ. Do not collapse saved,
   stopped, pending, cleanup and last-request evidence into "Running".
3. Configured address and **Copy configured address** together, explicitly not
   an observed listener. If current source provides no address, retain the
   truthful configured-port/unavailable explanation and no invented copy target.
4. Exact saved-member count and connectivity qualification; make selected-set
   access available through Service details without entering/resetting an editor.
5. Existing projected primary action, Configure when supported, and the remaining
   canonical Start/Stop/Reconnect actions. Incident inspection remains direct.
6. Native Service details disclosure, closed by default.

For the first bounded candidate, keep all current runtime action buttons outside
details rather than invent an overflow menu or a new action-eligibility policy.
Use `presentation.primaryAction` and existing Configure emphasis, not a second
state classifier. Keep unavailable controls truly disabled.

Keep each actual action blocker beside its action, available without hover.
Identical blocker strings may share one visible reason explicitly naming all
affected actions, with each button's `aria-describedby` resolving to that
reason. Do not merge different causes or hide a necessary reason in Details.
Unknown/stale authority must remain actionable through existing Refresh.

### Details, Advanced and freshness

- Move the existing raw control ledger into Service details; reuse the same
  `appendControlState`/authoritative row. Include exact desired/applied/retained
  memberships and source times from existing allowlisted fields. No raw config,
  credentials, tokens, traffic data or invented listener evidence.
- Normal collapsed view does not expose the revision ledger. Advanced remains
  the existing explicit orthogonal disclosure, never a new privilege or primary
  navigation mode. Technical details remain reachable without Advanced.
- Do not force every per-service disclosure open when Advanced is toggled.
  Do not lose an operator-opened disclosure merely on Refresh, expiry or a
  mode change. Here expiry means request-evidence freshness, not an ended
  authorization session. Keep new disclosure/origin state in memory only and
  clear it on sign-out, session expiry or instance change. Shared rendering must
  not create conflicting interpretations.
- Keep `servicePresentations`, its consistent `bound`, configured runtime
  authority, event/generation/freshness checks and current source-address rule
  unchanged. Preserve identified historical/storage facts separately from
  positive availability. No fresh observation may be manufactured by rendering.
- Cleanup summary, retained-service identity, actual Stop and its immediate
  blocker/review are **never inside** the optional disclosure. A retained-only
  card must survive desired/inventory/status failure as before.

### Global notices

Keep Control/Service status/Advanced in the existing header. Group concise runtime
context and existing Refresh/Sign out; add no master control or unchecked action
loop. Keep current action/save/import/uncertain-outcome messages in their live
region: they cannot be silently replaced by generic informational copy.

Remove only redundant generic explanation, not the local configured-address
qualification, saved-not-applied fact, stale-evidence warning or action caveat.
One global runtime notice is not permission to erase independent local failures.
All authenticated service/library details remain inside the existing workspace,
not copied into a signed-out-visible banner.

## 5. Library entry without a stage-03 workspace

Keep a quiet **VPN library** entry beside the existing Your services/Add service
heading so it remains reachable at 1, 5 and 25 services without manually
scrolling the whole list. Retain a compact library heading/summary at its current
section, not a default full account form.

Use one native disclosure/task container around the **existing** account/import
DOM, not cloned forms, nested modals or a new router. The overview and valid
cleanup remain in the document and are not made hidden/inert by opening it.
Explicit Open/Manage accounts/Import entry actions open that same container and
focus the relevant existing heading/field; the library summary alone does not
execute import, account save, qualification or a runtime action.

- Show actual profile/account-prerequisite facts from the existing fresh
  projections. An unavailable inventory is not a verified count of ready profiles.
- Account setup required may offer Manage accounts; it must not imply that
  saving credentials verifies authentication or enables live service.
- Editor Import opens both the task container and #profile-import before
  focusing #import-region. Preserve the exact editor draft and selected IDs.
- Existing Return to endpoint selection restores #endpoint-search. A normal
  Close library returns to its exact entry. These are view transitions, not
  cancel/discard or save actions. Do not reset fields on a harmless collapse.
- Keep existing credential clearing on submit/errors/sign-out/expiry, no new
  local/session storage for drafts or secrets, and no wider reauthorization
  boundary. Do not relabel view closure as credential cancellation.
- Legacy/read-only accounts, blocked/missing selected account IDs and import
  errors remain reachable. Preserve exact endpoint assignment and all existing
  handlers/HTTP payloads. No batch import, auto-selection, retry or new repair
  workflow in this stage.

The inline service editor stays where and how it operates now. No focused/
resumable editor architecture, conflict reconciliation or new task/draft model
is implemented here; those remain stages 03-06.

## 6. Focus and rendering obligations

Keep action targets bound to stable service identity and action, never card
index/port alone. Maintain existing data attributes and DOM IDs consumed by
protected handlers/replays. Preserve native details open state and focus by
service identity plus disclosure role across rerender; a label string or list
index is not a stable identity. Anonymous legacy keys require unambiguous
existing port/identity, without upgrading their control capability.

No entire-card collapse. On disclosure open/close, focus stays on its summary.
After Configure/cancel/save or Stop/Reconnect review/cancel, preserve the current
exact originating action behavior; if the target was removed/disabled, use a
safe existing Control/Refresh fallback. Do not steal focus on background expiry
or library refresh, or reopen a disclosure unexpectedly.

Closed task/details contents must not remain keyboard focusable or exposed as
normal expanded content in the accessibility tree. Keep native 44px controls,
visible focus, long-label wrapping and reduced motion. Preserve the existing
global busy/review/session fences; stage 02 is not permission to narrow
cross-operation exclusion. Read-only disclosure cannot trigger a mutation.

A single saved service may use an application-scoped full-width grid item;
five/25 retain two desktop columns under A1 and one at narrow widths. Scope
composition rules to Control/#services/#library so Service status/history layout
does not silently change. Reuse actual tokens, components, mark and sprite;
keep navy/teal/light surfaces, normal body typography and semantic statuses.
No new palette, dependency, fixed sidebar, icon-only critical control or shared
component hash change is currently justified.

## 7. Paired installed task design after authorization

Freeze one approved published source, wheel, environment, fixture and request
trace population before changing affected behavior. Use the existing real
management/HTTP/control fixtures with explicit synthetic admission/request
outcomes, never a source-tree mock or static reference. No live VPN.
Execute NO_CHANGE and the selected minimal candidate from identical reset
fixtures. A2 can remain unimplemented unless a discriminating need is observed.

### Concrete fixture families

- **S1:** one saved `service-01`, port 19080, exact member `{east:alpha}`.
  Profile statically valid, connection unverified. Independently replay saved-only,
  confirmed stopped, fresh request success/incident and stale/unknown variants
  using actual canonical fixture operations, not UI-only labels.
- **S5:** five identities `service-01` through `service-05`, ports 19080-19084.
  Seed respectively saved-only `{east:alpha}`, stopped `{east:beta}`, fresh
  request success `{east:alpha,west:gamma}`, request incident `{west:gamma}`,
  and blocked/unknown `{east:managed}`. The first two provide disjoint
  same-location selections; the mixed and shared sets remain exact.
  Managed-account need and blocked-plan evidence are separate backend facts.
- **S25:** 25 saved IDs, ports 19080-19104, cycling the five state patterns.
  Make service 25 a valid long stable ID, with long labels and an exact mixed
  selection. Choose service 22 as the late-list target. Twenty-five is a bounded
  scale fixture, not a claim about operator capacity or performance.
- **R1:** one visible retained-only cleanup service created through the existing
  canonical fixture control lifecycle, then desired configuration removed/
  unavailable and inventory/status reads failed; fresh valid Stop authority
  remains. Include a separate peer to assert unchanged fixture action scope.
- **L0/L1:** empty library and mixed library. The latter contains `east:alpha`,
  `east:beta`, `west:gamma`, a managed-account prerequisite, a blocked profile,
  and a saved member subsequently removed from inventory. Use actual safe
  synthetic profiles and the existing inventory/account projection contracts.

Verify fixture ports do not collide with the owned management listener. Never
infer country/flags from these neutral location labels. Fresh request budgets
remain real: record source/delivery times and refresh fixture setup between
independent tasks, not by silently extending client freshness or faking uptime.

| Task | Exact operator path and required observation | Critical mutation/preservation oracle |
| --- | --- | --- |
| T02-01 / C01,C03 / S1 | Identify state and configured address; Copy; Configure; Cancel | Exact configured address, no listener-verification claim; same service focus returns; navigation/copy/cancel cause zero HTTP mutations |
| T02-02 / C01 / S5 | Find service-04 incident, open existing Service status, return to Control; disclose service-03 exact membership/ledger | No traffic probe, no state promotion; normal/raw details distinction; exact `{east:alpha,west:gamma}`; no mutation |
| T02-03 / C01,C03 / S25 | Locate service-22; open/close its details; Configure and cancel; disclose the long service-25 identity/membership | Correct stable target despite list size/refresh; no truncation/lost selection or mutation; logical DOM/focus order |
| T02-04 / C01 / S1,S5 | Repeat normal -> Service details -> Advanced on/off; trigger refresh and actual freshness expiry with a detail open | Ledger hidden by default but reachable; openness/summary or action focus preserved; expired availability unknown; all stage-01 binding negatives retained |
| T02-05 / C03 / R1 | Find Cleanup required with details/library closed; Stop -> exact server review -> Cancel; repeat and confirm | Stop outside disclosure and enabled only by actual authority; cancel zero action; one confirmed matching action; no peer-wide loop/retry or false desired state |
| T02-06 / C02 / L0,L1,S25 | From heading open VPN library; choose Manage accounts or Import; close/return | No full unrelated form initially; real forms reachable without Advanced; exact return focus; all navigation causes zero POST/PUT/action |
| T02-07 / C02,C03 / dirty editor | Enter port 19099; use editor Import to open existing library/import; return; refresh while inventory fails then recovers | Same nonsecret draft, endpoint IDs and revision; no import/selection/save merely from opening; stale Save remains fenced; valid retained Stop unaffected |
| T02-08 / C01-C03 / blocked, legacy, expiry | No runtime integration; qualification unavailable; unknown inventory/accounts; legacy service; expire session while task/details open | Actual blockers remain readable without hover; no fake controls, stale authorized action, secret/previews replay or disclosure to signed-out view |

Then run existing profile/account/onboarding/control/diagnostic/history/archive
compatibility cases unchanged. Actual deliberate account/import/service submits
must retain their original endpoint/body/revision contracts. In particular,
service create/edit uses canonical POST/PUT `/api/services` with body identity;
do not invent REST paths or infer a mutation from a trace-validator guess.

Clipboard qualification must use an approved owned-browser/clipboard boundary.
Do not read/log or overwrite an operator clipboard to obtain a prettier pass.
If only the real handler's write argument/failure fallback can be observed,
name that scope and hold any unexecuted system-clipboard integration.

Capture paired actual 320, 360, 768, 1440 and 1920 widths, long labels and approved
real 200% browser zoom; do not substitute CSS zoom or half-width emulation.
Use the already qualified coordinator zoom capacity only after source/permission
recovery. Include keyboard-only disclosure/library/cancel/return, reduced motion,
accessible names/descriptions and hidden-content focus checks. No new workload
has been run for this preparation.

## 8. C01-C03 acceptance and comparison records

- **C01:** action-led normal cards with important orthogonal facts; raw revision/
  admission ledger not visible by default, present in reachable details/Advanced.
  Check actual rendered visibility and accessibility tree, not only
  `textContent` (closed native details may still have DOM text).
- **C02:** Control exposes a concise library entry, not full account inputs;
  opening real account/import functionality and returning are demonstrated.
  Inspect actual HTTP/config bytes and secret clearing, not just a hidden class.
- **C03:** copy truth, exact Configure identity/focus, valid retained Stop under
  failures, no overflow and critical controls reachable at each qualified size.
  Keep the unchanged review/cancel/uncertain-action and three corrected binding
  counterexamples; never trade them for fewer visible controls.

For each paired task record actual completion, relevant visible content,
decisions/activations/field entries, context switches, scroll distance, errors/
recovery, focus, request counts/targets, actual saved bytes, tool/artifact hashes
and elapsed automation time separately from human task time. No arbitrary click
quota or synthetic human-usability claim.

Accept the composition only if applicable critical cases pass, protected
capabilities remain reachable, and paired tasks demonstrate less irrelevant
default content with an intelligible action/state hierarchy. Added deliberate
library disclosure is not automatically worse or better by click count alone.
Retain all negative before/after evidence; failed layout or hidden Stop cannot
be offset by subjective aesthetics or passing unrelated tests.

## 9. Bounded implementation handoff, not authorization

After G16 and explicit greenlight, recover the newly seeded owner and compare
this proposal with its exact shipped inputs. Prefer one coherent A1 slice:
card ordering/details/focus plus the minimal library disclosure/entry needed
for C01-C03, reusing existing forms and handlers. Keep state/action permission,
schema, engine, bootstrap/container, history semantics and stages 03-09 out.

If source/test drift, unqualified library transitions, clipboard safety, details
focus or current server metadata makes that slice unsafe, hold only the affected
scope and return the discrepancy to its owner. Do not silently broaden into an
editor/workflow rewrite or weaken a baseline assertion. Any justified layout-only
oracle revision must retain the original evidence and equal/stronger protection.

Preserve canonical assets and exact root mirrors, latest frozen/full/installed
test populations and known failure/exclusions. Rebuild/install the exact approved
candidate, review actual rendered screens and mutation/state traces, obtain
independent critical review, then let the coordinator decide closure,
publication/index readback and the next dependency gate. This preparation
changes no case status and claims no implementation, test execution or delivery.
