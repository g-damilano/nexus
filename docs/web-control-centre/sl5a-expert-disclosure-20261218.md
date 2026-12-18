# SL-5a receipt — governed Simple/Expert disclosure contract (2026-12-18)

Slice: SL-5a of the provider-settings slice plan
(`provider-settings-obligations-map-20261209.md:241-245`). Static-only, bounded.
Branch `feature/web-control-centre-v01`, base HEAD `333a6035`. **Not committed,
not pushed** (per task directive).

## Outcome

The existing persistent Advanced disclosure (`#advanced` checkbox +
`#advanced-toggle` label, `index.html:40`; `localStorage["nexus.management.advanced"]`;
`advancedPreference()`/`showAdvanced()` app.js:363-369; `#advanced-panel`
index.html:306-329; `renderAdvanced()` app.js:2274-2295) is now framed in the
served UI as the governed **Expert** presentation preference of the Simple/Expert
contract:

- Simple (default) = Control overview; all normal controls stay discoverable
  without the toggle (UX-IMPLEMENTATION-PLAN-v1.md line 74).
- Expert adds detailed health/logs, the saved revision ledger, the bounded
  runtime retry log and lifecycle controls.
- Expert grants **no additional privileges**, does not change routing or
  permissions, and is **not** the Admin/User authorization level
  (DEPLOYMENT-SPECIFICATION.md §0 line 19, §0.4; design-system README.md §2.6
  line 24).

## What changed (exact file:line)

1. `src/nexus/management/static/index.html:310` — one additive line: a
   `<p class="nx-muted">` framing note inside `#advanced-panel`, immediately
   after the existing "Explicit local display preference, not an additional
   privilege level." sentence (line 309, untouched). Copy states: Expert view
   reveals detailed service health, the saved revision ledger, the bounded
   runtime retry log and runtime lifecycle controls; grants no additional
   privileges; does not change routing or permissions; is not the Admin/User
   authorization level; normal controls remain available without it. Sentence
   case. Existing classes/tokens only (`.nx-muted`); no style.css edits.
2. `nexus/management/static/index.html:310` — byte-identical mirror replication
   of (1).
3. `src/nexus/management/static/app.js` — **unchanged** (zero changes, the
   preferred option; frozen regions servicePresentations/controlBlocker/
   requestControl untouched, sha256 pins intact). `nexus/.../app.js` mirror
   likewise untouched.
4. `#advanced-toggle` markup (index.html:40) — **unchanged**. It is already
   discoverable/consistently labeled: a `<label class="nx-check">` wrapping the
   `#advanced` checkbox with visible text "Advanced" (accessible name from the
   label text). No aria attributes were added: any addition would be
   non-additive noise here, and the duplicate-id check
   (tests/test_management_composition.py Elements parser; replicated in
   tests/test_sl5_expert_disclosure.py) passes on the shipped document.
5. `tests/test_sl5_expert_disclosure.py` — new, 6 static-contract tests
   (SL-3 pattern, tests/test_provider_setup.py:362-446).
6. `docs/web-control-centre/sl5a-disclosure-harness-20261218.js` — new Node
   replay harness (full packaged app.js under node+vm+stub DOM, per
   option-b-workspace-harness-20261214.js pattern), 27 assertions.
7. `docs/web-control-centre/sl5a-expert-disclosure-20261218.md` — this receipt.

No ids, handlers, storage keys, gating logic, api() call sites, permissions or
defaults were renamed or changed. No pinned copy string was modified (the
existing privilege sentence and the composition guidance sentence both remain
verbatim; grepped tests/ for pins on every string touched before editing).

## Test populations and exact results

Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`,
run via `scripts/safe_pytest.py` (offline guard, packaged imports only).
Node: v24.22.3.

1. `python -B -P scripts/safe_pytest.py --check-guard` — PASS:
   `Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution`
2. `python -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_sl5_expert_disclosure.py`
   — **6 passed in 0.09s**, `Offline guard blocked events: []`.
3. `python -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_management_composition.py tests/test_provider_setup.py tests/test_management_v10_control_collection.py`
   — **64 passed in 2.65s** (frozen sha256 pins, structural control-chain pins,
   mirror equality, adjacent static contracts unchanged),
   `Offline guard blocked events: []`.
4. Extended assurance (all other suites parsing index.html/app.js):
   `... -o addopts= -q -rs tests/test_runtime_log_ui_contract.py tests/test_management_visual_contract.py tests/test_management_status_workspace.py tests/test_inventory_review_ui_contract.py tests/test_management_v10_navigation.py`
   — **74 passed in 0.24s**, `Offline guard blocked events: []`.
5. `node docs/web-control-centre/sl5a-disclosure-harness-20261218.js`
   — **27/27 assertions passed, exit 0**. Covers: default boot writes no
   preference key and the real `showAdvanced()` gating keeps the panel hidden;
   `openWorkspace()` hydrates the checkbox from `localStorage["nexus.management.advanced"]`;
   the existing change listener persists true/false under the one existing key
   and re-gates the panel; zero POSTs from disclosure toggling; the storage
   holds exactly the session + advanced-preference keys; the panel stays hidden
   outside the control overview (existing mode/view fence); shipped-markup
   contract of the framing note and toggle. Harness-only correction: the stub
   `document.activeElement` now defaults to `<body>` as real browsers do (the
   stub's `contains()` ignores its argument, so a null activeElement crashed
   `renderAccounts()`); no app.js change resulted.

## Mirror blob-hash evidence (`git hash-object`, worktree CRLF normalized by core.autocrlf)

| asset | src/nexus/management/static | nexus/management/static | state |
|---|---|---|---|
| index.html | `439bd8112615a26516092d88d6247e0920cae7ec` | `439bd8112615a26516092d88d6247e0920cae7ec` | equal; was `6349cab0f7b20dd35fc78d4e8f9687d2e942f937` at 333a6035 (one line added) |
| app.js | `f7b0dff3d7e3ceaef6c4a2699327073995cb5047` | `f7b0dff3d7e3ceaef6c4a2699327073995cb5047` | equal, unchanged from 333a6035 |
| style.css | `694fa59a6b485d4c6444286a0f3a56114f2341fc` | `694fa59a6b485d4c6444286a0f3a56114f2341fc` | equal, untouched |

`git status --porcelain` after the slice shows only: the two edited
index.html files, the two new files above plus this receipt, and the
pre-existing log noise (`nexus_debug.log`, `nexus_info.log` — modified before
this slice, not touched) and pre-existing untracked evidence/scripts/tests
from earlier sessions. No commit, no push, no stash interaction.

## NOT CLAIMED

- **Full O-GUIDE-4 closure — stays PARTIAL.** This slice only frames the
  existing governed disclosure; the obligation map's remaining SL-5 content
  (effect-derived boundary, topology/DNS/firewall reveal, a11y/responsiveness
  qualification) is not delivered here.
- **ND-04 journey flags stay False/PENDING_AUTHORIZATION** —
  `scripts/management_local_journey.py` untouched; no deployment/journey
  claim.
- **Accessibility, 200%-zoom and installed-browser qualification — H-4/H-9
  held.** All checks here are static source contracts and offline stub-DOM
  replay; no browser render, keyboard, zoom or human acceptance is claimed or
  implied.
- **No Expert≡Admin equivalence claim.** The slice states the opposite: Expert
  is a display preference, not an authorization level; Admin/User authorization
  was read-only throughout (no permission changes).
- **Topology/DNS/firewall Expert reveal — SL-5c, server-dependent, not
  implemented.** The note deliberately does not claim those reveals.
- **Effects-derived action boundary — SL-5b, future.** The non-disruptive vs
  expert action boundary derivation from actual effects is not implemented.
- No live behavior, server, VPN or engine change of any kind.