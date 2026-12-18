# SL-7 safety disclosures (validation + recovery) — receipt (2026-12-18/19)

Status: implemented in the working tree at slice base `1d77e8ab` (branch
`feature/web-control-centre-v01`). NOT committed by directive; changes remain
unstaged. Single-agent review; no independent-agent review performed.

## Obligation

Deployment specification (`docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md:71`)
requires operators to see, before acting, what validation an action needs and how
a failure recovers. SL-6 landed the served per-action impact preview; SL-7 adds
the served `safety_disclosures` pair to every non-null preview entry and renders
it in both served surfaces (service-card preview paragraph, review dialog).

## Served shape (server)

`src/nexus/management/service_control.py`:

- Two module-level recovery constants (`_RECOVERY_STOP_RECONNECT`,
  `_RECOVERY_START`) with source comments citing the verified lines at HEAD
  `1d77e8ab`: `_plan` (retained-intent act, `service_not_managed` refusal),
  `_run` failure path (`cleanup_failed`/`operation_failed`, one cleanup stop
  for non-stop actions, retained cleanup intent, operator-initiated retry only),
  `shutdown` (walks every retained resource).
- `_impact_facts` now returns `safety_disclosures`:
  `{"validation": {"required_checks": sorted(REQUIRED_CHECKS), "max_proof_seconds": MAX_PROOF_SECONDS}, "recovery": <per-action text>}`.
  Validation is served verbatim from the class constants — nothing invented.
- `_action_impact_preview` copies `facts["safety_disclosures"]` into each
  non-null preview entry. `_plan` builds its `impact` dict from explicit named
  keys only, so disclosures never leak into the plan response, its
  `impact_token`, or its `allowed`/`blocker` verdicts. Preview entries stay
  additive-fields-only (no token/allowed/blocker at any depth).

## Rendered surfaces (client)

`src/nexus/management/static/app.js` (+ byte-identical mirror
`nexus/management/static/app.js`; both `git hash-object`
`e080593e15ab1689a624e88306e05e0f134e48e0`):

- `serviceCard()`: after the SL-6 impact-preview paragraph, a
  `Safety disclosures — …` paragraph (`nx-muted`) rendered from served fields
  only: served check order preserved (no client re-sort), identical served
  validation merged once, identical served recovery texts merged under one
  combined action label. Entries without served disclosures render nothing.
  Placement keeps the new code outside the SL-6 harness's pinned source slice
  between `const impactPreview = …` and `card.append(details)` that must stay
  free of `endpoint_ids`.
- `reviewControl()`: the dialog reads the disclosure for the exact plan action
  from the same served snapshot row (`controlProjection` → `action_impact_preview[plan.action].safety_disclosures`) and renders it in the existing
  `nx-note` register. Never re-derived from the plan or target; nothing
  rendered when the server served no disclosure for that action. Adds no
  `api()` call site.

Frozen surfaces untouched: `servicePresentations`, `controlBlocker`,
`requestControl` (sha256 pins in `tests/test_management_composition.py:13-25`
still pass); `index.html` untouched; `style.css` untouched.

## Tests

- `tests/test_service_control_impact_preview.py` (+97/−1): `PREVIEW_KEYS` pin
  extended with `safety_disclosures`; forbidden-key test extended to the
  disclosure subtree (no `impact_token`/`allowed`/`blocker` at any depth);
  four new tests: validation equals `sorted(REQUIRED_CHECKS)` /
  `MAX_PROOF_SECONDS`; stop≠start recovery and stop==reconnect recovery with
  the operator-initiated/never-automatic contract pinned; disclosures present
  on every non-null preview entry with no token at any depth; plan shape
  unchanged and disclosures never leak into the plan. **12 passed.**
- `tests/test_sl6_gap_followup.py` (+1/−1): `PREVIEW_KEYS` pin extended; the
  real-HTTP-wire test passes with the new served field. **3 passed.**
- Preservation populations: `tests/test_managed_service_control.py`
  **44 passed**; `tests/test_management_composition.py` **9 passed**
  (frozen-function sha256 pins intact).
- Guard: `python -B -P scripts/safe_pytest.py --check-guard` — asyncio internal
  socketpair allowed; application bind/connect/DNS/process blocked before
  execution. Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`.

## Behavioural replay (offline node harnesses)

- NEW `docs/web-control-centre/sl7-safety-disclosures-harness-20261218.js`
  (486 lines): drives the real `serviceCard()` and `reviewControl()` in a vm +
  stub DOM with SYNTHETIC served disclosure values (deliberately not the
  production constants, so any client re-derivation fails). Proves verbatim
  rendering, merge behaviour, null/absent/empty anti-fabrication, dialog
  no-call read, and source pins (three call sites, no `endpoint_ids` in the
  card block). **31/31 passed, exit 0.**
- Regression: `sl6-impact-preview-harness-20261218.js` **21/21 passed**;
  `sl5b-effects-harness-20261218.js` **37/37 passed**.
- Wider app.js-pinning population (28 files, 665 tests): 655 passed, 10
  failed — ALL 10 proven pre-existing, not slice-caused:
  - 9 × `tests/test_management_a02_projection.py`: the A02 projection oracle
    fails for `app.js`, `index.html` AND `style.css` (the latter two byte-
    unchanged by this slice); re-running the oracle logic against the HEAD
    blobs of all three assets returns `matches_projection == False` at HEAD
    `1d77e8ab` → pre-existing failure at the slice base.
  - 1 × `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`: fails on stray `__pycache__/*.pyc`
    files inside `src/nexus`; all 88 pyc files predate this session (newest
    2026-12-16), so pre-existing environment noise. Not fixed (out of scope;
    removal of untracked noise not authorized).
  - Known tolerable pre-existing failure `test_management_workspace.py::test_single_submit_handler_and_field_enter_rule_preserve_button_keyboard` was not re-run (not in
    population) and is not claimed fixed.

## Git state (no commit by directive)

Modified by this slice (unstaged): `src/nexus/management/service_control.py`
(+46/−1), `src/nexus/management/static/app.js` (+54/−0),
`nexus/management/static/app.js` (+54/−0),
`tests/test_service_control_impact_preview.py` (+97/−1),
`tests/test_sl6_gap_followup.py` (+1/−1).
New untracked: this receipt, the sl7 harness. Pre-existing noise untouched:
`nexus_debug.log`, `nexus_info.log` (modified), all pre-existing untracked
evidence dirs/receipts. Nothing staged, nothing committed, nothing pushed.

## Dropped claims (recovery text honest to code)

1. **Dropped: "cleanup stop attempted" inside the stop/reconnect text.**
   `_run` (:394-443 at base) only attempts the cleanup stop when
   `action != "stop"`. The stop/reconnect text therefore claims only that a
   failure surfaces `cleanup_failed` with its reason and the retained cleanup
   intent stays visible (`cleanup_required`), is walked at `shutdown()` (:445-
   456), and keeps Stop available for operator-initiated retry.
2. **Dropped: retained-intent start recovery.** The start text explicitly
   disclaims it ("No retained-intent start recovery is claimed"); `_run`
   performs no start-side retained recovery.
3. **Refined: reconnect vs stop wording.** Reconnect requires the saved
   configuration to still match at plan time; the retained-intent
   missing/invalid-config behavior is claimed for Stop only.
4. **Held: OS-privileges disclosure.** `runtime_adapter.py:18-165` declares no
   privilege surface in the adapter contract; serving a privileges value would
   be fabrication. Requires a new adapter capability declaration — future
   slice.

## NOT claimed

- Real-browser rendering of either surface remains unverified (gap-3);
  harnesses are vm + stub DOM only.
- Live adapter `routing_dependents`/`reconnect_blocked` queries remain
  unexercised (gap-4); synthetic runtimes only.
- E01, deployment authority, native-method authority, installed-app replay,
  H12, provider-library holds unchanged.
- No UX acceptance-register closure, no human acceptance, no independent-agent
  review; method certification not claimed.
- No commit: the directive for this slice is working-tree only.