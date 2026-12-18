# SL-5b receipt — server-derived effects classification at the approval gate (2026-12-18)

Slice: SL-5b of the provider-settings slice plan
(`provider-settings-obligations-map-20261209.md`). Pure presentation change inside
the existing explicit-approval review dialog. Branch
`feature/web-control-centre-v01`, base HEAD `bf0db492`. **Not committed,
not pushed** (per task directive). No stash, no log files, no server, no VPN,
no routing, no auth change.

## Outcome

`reviewControl()` in the packaged `src/nexus/management/static/app.js`
now surfaces the server's own effects classification at the approval gate,
as a single additional muted line appended to the review content:

- **Impact-bearing** (`plan.impact.requires_acknowledgement === true`):
  "Server classification: impact-bearing — acknowledgement required."
- **Non-impact** (field absent/false): "Server classification: no
  server-reported dependent impact — acknowledgement not required."

The classification is presented, never re-derived client-side: the only new
data read is the served `plan.impact?.requires_acknowledgement` field. The
served impact facts rendered above the new line (`shared_endpoint_services`,
`routing_dependents`, `untracked_shared_use` via `plan.impact?.[key]`) are
untouched, and the classification wording is safe because within this dialog
(stop/reconnect only — "start" skips review at app.js:2258 (working tree; :2251 at base HEAD))
`requires_acknowledgement === false` ⇔ the server reported empty
`routing_dependents` (`src/nexus/management/service_control.py:260-306`).

`index.html` is deliberately untouched: the existing dialog help text
("Review the exact server target and peer impact. Cancel or Escape sends no
action.", index.html:343) already covers the gate, and §0.4
privilege/recovery wording would be fabrication since it appears in no
served payload. All aria attributes are unchanged (pinned by
tests/test_management_visual_contract.py:181-186).

## Changed files and exact line ranges

| File | Change |
| --- | --- |
| `src/nexus/management/static/app.js` | `reviewControl()` (now :2188-2235): added lines 2210-2216 — the SL-5b comment, the `acknowledgement` derivation, and the appended `nx-muted` classification `<p>`. Inserted between the existing `untracked_shared_use` line (:2209) and the `$("control-confirm").textContent` line (:2217). No other function touched. |
| `nexus/management/static/app.js` | Byte-identical mirror of the above (`Copy-Item`, verified via `git hash-object` and `read_bytes` in the new test). |
| `tests/test_sl5b_effects_classification.py` | New. 6 static-contract tests: served-classification reference + exact copy pins; served impact-fact rendering; anti-fabrication (no intersection/Set/filter/map re-derivation, `endpoint_ids` read exactly once, `plan.impact?.` reads exactly 3); dialog aria contract unchanged; start-review skip unchanged; mirror equality via `read_bytes`. |
| `docs/web-control-centre/sl5b-effects-harness-20261218.js` | New. Node+vm behavioral replay of the FULL packaged app.js (no DOM engine, no network). |
| This receipt | `docs/web-control-centre/sl5b-effects-classification-20261218.md`. |

`git diff src/nexus/management/static/app.js` shows exactly the +7 lines
inside `reviewControl()` and nothing else.

## Verification evidence

All commands run from repo root on 2026-12-18 with
`C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P`
(guarded runner `scripts/safe_pytest.py`) and node v24.22.3.

1. `…python.exe -B -P scripts/safe_pytest.py --check-guard` →
   "Guard self-check: asyncio internal socketpair allowed;
   application bind/connect/DNS/process blocked before execution".
2. `… -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_sl5b_effects_classification.py`
   → **6 passed** in 0.07s; offline guard blocked events: [].
3. `… -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_management_composition.py tests/test_provider_setup.py tests/test_management_v10_control_collection.py tests/test_sl5_expert_disclosure.py`
   → **70 passed** in 2.13s (frozen-function sha256 pins, control-collection
   structural pins, SL-5 disclosure pins — all intact); guard events: [].
4. `… -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_management_visual_contract.py tests/test_runtime_log_ui_contract.py tests/test_management_status_workspace.py tests/test_inventory_review_ui_contract.py tests/test_management_v10_navigation.py`
   → **74 passed** in 0.25s (dialog aria pins and navigation contracts intact);
   guard events: [].
5. `node docs/web-control-centre/sl5b-effects-harness-20261218.js` →
   **37/37 assertions passed**, exit 0. Covered: real boot chain with stored
   session → real `refresh()` binds a configured control projection;
   impact-bearing served plan → dialog opens, serves the impact-bearing
   classification verbatim, renders the served `svc-orphan`/`svc-beta`
   dependents, cancel closes, "Runtime action cancelled. No action was sent.",
   exactly +1 api call (the existing plan POST), zero action POSTs, zero
   storage writes; non-impact served plan (dependents empty) → non-impact
   classification verbatim, two "None reported by the server." muted lists,
   +1 plan POST, zero action POSTs; confirm path → exactly one plan POST then
   one action POST forwarding only this plan's opaque `impact_token` plus the
   five existing refresh GETs (+7 total calls), server-outcome message, fresh
   control projection re-bound; static pins for the three existing
   service-control call sites and the unchanged dialog markup/aria contract.
   Harness stub pitfalls honoured and documented in-file (activeElement
   defaults to body; getElementById auto-creates; `.click()` ignores disabled;
   `requestControl`'s promise only settles at dialog close, so the harness
   fires then interacts then awaits).
6. `node docs/web-control-centre/sl5a-disclosure-harness-20261218.js` →
   exit 0 (all assertions passed).
7. `node docs/web-control-centre/option-b-workspace-harness-20261214.js` →
   exit 0, **755/755 assertions passed** (section 18d review-dialog flow
   unchanged).
8. Mirror hashes (`git hash-object`, blob hashes normalize line endings under
   `core.autocrlf=true`):
   - `src/nexus/management/static/app.js` = `666a059d16601d7bb20d0ea6ac0a44118699e109`
   - `nexus/management/static/app.js` = `666a059d16601d7bb20d0ea6ac0a44118699e109` (equal)
   - `src/nexus/management/static/index.html` = `439bd8112615a26516092d88d6247e0920cae7ec`
   - `nexus/management/static/index.html` = `439bd8112615a26516092d88d6247e0920cae7ec` (equal, untouched)
9. `git status --porcelain` → this slice's files only, plus pre-existing
   noise that was NOT touched (modified `nexus_debug.log`/`nexus_info.log`,
   pre-existing untracked evidence/docs trees and
   `scripts/management_native_replace_transaction.py` + its test). No
   server.py, service_control.py, style.css, tokens.css or components.css
   change.

## NOT-CLAIMED

- **O-GUIDE-4 stays PARTIAL**: the approval gate now classifies, but the
  guided-configuration obligation it feeds is not closed by this slice.
- **Pre-click per-action classification on service cards is NOT implemented.**
  The served `GET /api/service-control` snapshot (service_control.py:131-148)
  carries no per-action effect data; any card-level label would be fabricated.
  Server-dependent hold.
- **§0.4 "required OS privileges / validation / recovery plan" disclosures
  are NOT implemented**: they appear in no served payload; held to avoid
  fabrication. index.html help text is the pre-existing gate sentence only.
- **Simple/Expert toggle surface is unchanged from SL-5a** (this slice does
  not touch the disclosure contract).
- **ND-04 journey flags untouched**; **H-4/H-9 held**; no server/VPN/routing/
  auth change; no commit/push; stash@{0} and log files untouched.
- No live-browser replay of the dialog in this receipt; the Node harness is
  an offline stub-DOM replay of the packaged source, not a DOM-engine or
  browser acceptance.