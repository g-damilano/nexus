# Stage 02 — independent review preparation

**Preparation only; every proposed check below is NOT_RUN.** Parent-provided
starting checkpoint: `b94e57a583e079c74d98f474236e5df64d2a2ff2`,
branch `work/ux-stage02-v1`. Stage-01 remote/index custody is coordinator-owned
and was still in progress at assignment. This document does **not** clear that
gate, authorize stage-02 implementation, or claim new tests/browser execution.
No application, test, harness, register or other preparation file was changed.

## Recovered obligations and current source

Read this worktree's AGENTS/goal, canonical design README/tokens/components,
stage-01 projection/render/action/account source, stage-02 plan and acceptance
register. Scope is **C01–C03**, currently `NOT_RUN`:

| Case | Required outcome | Protected invariants |
|---|---|---|
| C01 | Action-led service cards; normal view excludes unnecessary technical ledger, details retain it; state and configured-address qualifications survive. | INV03, INV09, INV10 |
| C02 | Concise library/account entry on Control, not full unrelated forms; real existing import/account tasks remain reachable without Advanced. | INV08, INV10 |
| C03 | Exact address copy, contextual Configure, valid retained cleanup and correct focus survive re-render on desktop/mobile. | INV07, INV09 |

Authority: `design-system/UX-IMPLEMENTATION-PLAN-v1.md` §6 and register C01–C03.
Its explicit card order is name/region → concise observed state → qualified
address/copy → membership/qualification → relevant action and secondary controls
→ details. This refines composition, not the stage-01 evidence or permission
contract. Baseline design assets remain normative, not static application data.

Source inspection, **not a new defect execution**:

- `app.js:servicePresentations` contains the repaired identity/revision/generation,
  freshness and configured-runtime binding. Preserve its orthogonal facts and
  historical evidence; do not replace it with a new “ready” or permission rule.
- `renderServices` currently places address before summary, emits both summary
  and badge, calls `appendControlState` in ordinary cards, and repeats a Start
  caveat after the action row. `appendControlState` exposes lifecycle, admission,
  scope, desired/applied/retained revisions and observation time.
- `index.html:#library` exposes the account form on Control; profile import
  already has a disclosure. `renderAccounts` retains exact endpoint targets and
  fences stale/unavailable metadata. Existing submit clears new credentials.
- `controlBlocker`/`requestControl` retain canonical plan/action/revision/impact
  checks. Valid retained Stop is independent of desired/inventory/status reads,
  but still subject to current authority and existing pending-operation fences.
- `renderServices` restores focus using a presentation key;
  `requestControl` restores by stable service ID/action, then safe fallback.
  `closeEditor` returns to the originating Configure or Add service.
  Composition/label changes must not silently break these relationships.

Carry forward the qualified raw-LF stage-01 app identity
`699ef646b8ad47be510b8a004a81b26d31b4d94aa5b403365ba72de00df12126`.
This is not a new byte/readback certification of the Windows checkout. Freeze
actual candidate/index/wheel/installed identities before later execution.

## Small non-compensatory review matrix

These are review subcases, **not new register statuses**. Record each assertion
separately; a favourable screenshot or shorter page cannot compensate for one
failed safety/capability assertion.

| Review subcase | Fixture / task | Exact critical oracles |
|---|---|---|
| C01-A — information order | 1, 5 and a declared “many” population, proposed **25** services; normal view, details/Advanced closed | Render every expected stable ID exactly once, including last/offscreen and long/near-identical labels. DOM, keyboard/accessible reading order and rendered order follow the plan. Relevant state, configured-address qualification, membership and actionable controls remain in the normal card. Raw revision/admission ledger is absent from ordinary exposure unless necessary for the current blocker; its exact authorized values remain reachable in details. No readiness, listener or continuous-uptime inflation. |
| C01-B — disclosure and current evidence | Mixed saved-only, confirmed stopped, fresh successful/incident request, stale/unknown, pending and retained-cleanup cards; open/close details and toggle Advanced | Disclosure changes presentation only: no save, plan/action, probes or qualification request. Technical facts are complete and bound to the same service; actionable blocker/uncertainty/cleanup warnings are not hidden with the ledger. Expiry without refresh removes positive availability in both views, preserves relevant focus and does not manufacture observations. Critical reasons remain available with Advanced off. |
| C02-A — library access and return | From Control, discover library summary, open existing import/account task, return; repeat with missing-account, blocked-profile and unavailable inventory/account metadata | No full unrelated account form is exposed by default. Every existing supported task and safety explanation remains reachable through a named normal-mode control, not an Advanced-only path. Counts reflect actual projections; unavailable is not zero/ready. Open/close/return alone sends no mutation, preserves exact service/account selections and existing authorized nonsecret draft state, and returns focus to the invoking control or declared safe fallback. Hidden forms leave tab/accessibility exposure; no duplicate submit handlers or accidental default submit. |
| C02-B — preserved real functionality | Invoke existing single-file import and endpoint-specific account flow from the new entry, including rejected import and metadata failure | Existing authoritative endpoints, target IDs, revision/security checks and credential clearing remain unchanged. Import never auto-selects/widens membership or starts routing; account save never claims connectivity. Retained Stop survives these independent failures. This preserves existing capabilities; it does not claim new batch import, focused editor or conflict recovery. No credential retention is introduced merely to preserve a view. |
| C03-A — copy/Configure and identity | Target first, middle and last service in 5/25 cards; re-render/reorder, change a desired port, remove a target/reuse its old port | Clipboard receives the exact authorized **configured** address, never an invented localhost/observed address. Copy success/failure feedback retains the “not a reachability test” distinction. Configure opens the exact stable target and original members; no mutation occurs merely by opening. Focus returns to the originating service/action, not the same list index or new owner of a reused port; removed/disabled targets use a safe existing fallback. Labels are not an identity oracle. |
| C03-B — retained cleanup and keyboard | Fresh allowed retained Stop with simultaneous desired/inventory/status failures; then stale/absent control, pending operation, cancellation and expiry | Valid cleanup is visible/reachable without opening technical details or unrelated forms. Do not override canonical busy/authority fences to make it look reachable. Existing plan → exact target/impact review → one confirmed action sequence remains; cancel sends zero action, uncertain outcome/refresh/reauthentication never retries. Native keyboard activation/Escape and focus return work. Each blocked runtime action has an existing visible reason and valid accessible association, not only a tooltip or a hidden details descendant. |
| C01/C03-R — responsive reachability | Same fixtures/tasks at 320px and desktop; supplementary widths and genuine browser zoom below | Long IDs, addresses and reasons wrap without clipping identity or page-level horizontal overflow. Service controls/library entry/details remain reachable with logical order; actual actionable targets meet canonical 44px rules. Preserve visible focus, reduced-motion handling and semantic text. Offscreen controls must be reached and exercised: a viewport PNG alone is insufficient. |

### Finite execution coverage to agree before coding

- Freeze 1/5/25 populations and state-to-service assignments. Use 5-service
  fixture for mixed states; rotate a retained-cleanup and a long-label target to
  the last card in the 25-service fixture. Explicitly record all expected IDs.
- Run order/capability/count checks for **all three populations** at 320 and
  1440 CSS-pixel widths. Exercise critical last-card actions, not just first-card
  selectors. Empty versus unavailable remains an unchanged stage-01 regression.
- At 360, 768 and 1920 widths use the mixed 5-service task, not an assertion that
  one generic responsive class proves every width. Pair baseline/candidate at
  identical state, viewport, scroll position and disclosure state.
- At a fixed physical browser window, capture actual 100%/200% zoom and verify
  DPR/viewport changes using the qualified guard-enabled method. Reach cards and
  library controls at 200%; do not substitute half-width/device/CSS/pinch zoom.
- Keyboard replay must include details, library entry/return, Configure return,
  blocked-reason discovery, retained Stop cancel/confirm and expiry re-render.
  Do not report physical touch or screen-reader acceptance without executing it.
- If an agreed applicable critical subcase is not executed, record **NOT_RUN/HOLD**
  rather than quietly reducing the matrix. This finite matrix does not close
  whole-application Q02 or later-stage accessibility obligations.

## Safety oracles and false-closure traps

1. **Keep useful facts, not repetitive prose.** Remove unnecessary default ledger
   exposure, not qualified unknown/stale, configured-only, uncertainty or peer
   impact warnings. A shorter `innerText` or fewer notices alone is not success.
2. **Presence is not exposure or reachability.** CSS ordering can contradict DOM
   order; text in a hidden disclosure does not qualify a normal-view warning.
   Disabled buttons cannot be the only keyboard route to their explanation.
3. **Preserve the capability inventory.** Hiding/deleting account/import controls
   or putting them only in Advanced is not C02. Changing which controls exist
   cannot “improve” target/name counts by shrinking the evaluated population.
4. **No vacuous or compensated pass.** Check exact expected card/control/reason
   counts before `.every(...)`; require strict boolean results and named positive
   controls. Deliberately omitted last card, hidden Stop, mismatched reason target,
   wrong copied address, silently cleared draft and extra mutation must each fail.
5. **Use canonical API authority, not a guessed REST shape.** Both desired
   service POST/PUT use `/api/services` with body identity. Runtime control still
   uses the existing server plan/action contract. A valid baseline must pass
   before each altered negative so wrong-route rejection cannot mask a weak oracle.
6. **Measure real task outcome.** Retain exact requested service/member/address,
   persisted bytes where a save is intentionally exercised, HTTP method/path/
   target/revision counts and fixture adapter calls. Disclosure/navigation/copy
   should not cause configuration/runtime mutations or a new diagnostic probe.
   Count authentication/setup separately from the traced operator task.
7. **No new permission/eligibility policy.** Card prominence is not action
   authority. Preserve server checks, stage-01 status binding, stale inventory
   fencing and independent cleanup. A last successful request is not a verified
   current listener or healthy interval.
8. **No proxy for usability or accessibility.** Screenshot/target-count/overflow
   heuristics do not prove reading order, offscreen access, contrast, keyboard
   operation, cognitive-effort improvement or human acceptance. Replayed tasks
   and inspected paired renders answer only their stated scope; automation time
   is not user decision time. Do not invent a click-count threshold.

## Asset and scope boundaries

Reuse canonical `tokens.css`, `components.css`, `nexus-mark.svg`, `icons.svg` and
their packaged/root mirrors. Existing tokens specify 44px controls, visible
focus, navy/teal semantic roles, wrapping rows, <=720px single-column behaviour
and reduced motion. Prefer bounded app composition changes; no second theme,
framework, fabricated data or new runtime dependency. If a canonical component
really must change, require explicit rationale, matching canonical/package/root
bytes and justified visual-contract tests—not a pinned-hash bypass.

Keep Control/Service status primary modes, Advanced explicit and nonprivileged.
Stage 02 may reorganize access to existing library tasks; it must not pretend to
deliver stage-03 resumable workspace, stage-04 selector redesign, stage-05
conflict reconciliation, batch import, new logs or a schema migration. Existing
defects in those scopes remain recorded; do not worsen draft/secret preservation.

After explicit clearance, retain the unchanged stage-01 nine-case negatives/
positives, projection/action/empty/diagnostic, account/import and relevant
history/archive regressions, plus canonical visual/source-custody checks.
Actual installed candidate—not the static reference—must be replayed.
Baseline counts/failures/exclusions are not replaced by preparation.

**Current disposition:** C01/C02/C03 and every subcase above remain **NOT_RUN**.
Await coordinator clearance after stage-01 publication custody. Native-method
applicability/certification, full G17/product delivery, deployment/live routing,
full accessibility and human acceptance remain separate holds. No nested agent,
test, browser, network, Docker or Git operation was performed for this preparation.
