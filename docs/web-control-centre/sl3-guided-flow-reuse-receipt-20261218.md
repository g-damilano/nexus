# SL-3 receipt — Settings-driven entry into the SAME guided providers view (2026-12-18)

Bounded slice: reuse the first-run providers guided flow for later provider changes via a
Settings-dialog-driven entry into the SAME existing guided view. No new wizard, no new
endpoint, no new route, no server change.

## HEAD

- Start: `7610a7e7ad33d60a940f223dd5deb9e0c67e38f4` (feature/web-control-centre-v01, as expected).
- End: `7610a7e7ad33d60a940f223dd5deb9e0c67e38f4` (no commit/push/stash/checkout performed, per packet).

## Files changed (one line each)

- `src/nexus/management/static/index.html` — settings-help disclaimer reworded to reflect the
  guided entry (line 335); one new plain secondary entry button
  `#settings-providers` "Open provider setup" appended to the existing globals row (line 337;
  row keeps its single primary `#settings-import`).
- `src/nexus/management/static/app.js` — `#settings-providers` added to the existing settings
  busy fence (line 3141); one new click listener (lines 3935–3945) that guards on
  `busy || !session || initialisationMode`, closes the dialog with `close("navigate")`
  (suppressing focus restore) and invokes the existing `openProviders()` flow. `loadProviderSetup`,
  `renderProviderSetup`, `providerOperation` and `PROVIDER_PHASE_LABELS` (incl.
  `account_state_changed`) reused as-is; no new phase labels, no server state, no
  provider_setup.py/server.py change.
- `nexus/management/static/app.js`, `nexus/management/static/index.html` — byte-identical
  mirrors of the two src files (history mirror preserved).
- `tests/test_provider_setup.py` — additive `from pathlib import Path` import plus 5 scoped
  SL-3 static-contract tests appended at end of file; the existing 16 test functions are
  byte-unchanged (32 collected tests unchanged).
- `docs/web-control-centre/option-b-providers-harness-20261214.js` — additive section 17
  (17 assertions) before the final tally; the existing 107 assertions are unchanged.
- `docs/web-control-centre/sl3-guided-flow-reuse-receipt-20261218.md` — this receipt.

Frozen functions `servicePresentations`, `controlBlocker`, `requestControl`: untouched —
`git diff` on app.js shows exactly two hunks (line 3141 fence; lines 3935–3945 listener);
no other line differs.

## Test evidence

Guard self-check (separate invocation, see deviation D1):

- `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py --check-guard`
  → "Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution" (pass).

Baseline before the change (same interpreter/guard):

- `… python.exe -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_provider_setup.py` → 32 passed.
- `node docs/web-control-centre/option-b-providers-harness-20261214.js` → 107/107 assertions passed.
- `node docs/web-control-centre/option-b-workspace-harness-20261214.js` → 755/755 assertions passed.

After the change:

- `… python.exe -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_provider_setup.py`
  → **37 passed** (32 existing unchanged + 5 new; "Offline guard blocked events: []").
- `node docs/web-control-centre/option-b-providers-harness-20261214.js`
  → **124/124 assertions passed** (107 existing unchanged + 17 new, section 17).
- `node docs/web-control-centre/option-b-workspace-harness-20261214.js`
  → **755/755 assertions passed** (regression; app.js changed).
- Adjacent static-contract regression (not in the packet list, run because app.js/index.html changed):
  `… safe_pytest.py -o addopts= -q -rs tests/test_management_visual_contract.py tests/test_management_v10_navigation.py tests/test_management_v10_providers.py`
  → **66 passed**.

New pytest nodeids (tests/test_provider_setup.py):

- `tests/test_provider_setup.py::test_sl3_settings_dialog_carries_one_guided_provider_entry`
- `tests/test_provider_setup.py::test_sl3_settings_disclaimer_reflects_the_guided_entry`
- `tests/test_provider_setup.py::test_sl3_settings_entry_reuses_the_existing_guided_flow`
- `tests/test_provider_setup.py::test_sl3_later_change_framing_reuses_the_existing_phase_labels`
- `tests/test_provider_setup.py::test_sl3_changed_assets_are_mirror_equal`

New harness assertions: section 17 of option-b-providers-harness-20261214.js, labels
"17: …" — entry closes the dialog; closes as navigation (`returnValue === "navigate"`); opens the
SAME existing providers view; focus lands on `#providers-title` via the existing flow; exactly one
new gated GET; zero provider POSTs; existing catalogue renders through the unchanged renderer;
`account_state_changed` label reused; busy guard refuses (dialog stays open, view unchanged, no
POST); shipped-markup pins (entry is a plain secondary `nx-btn` button; dialog holds exactly five
buttons; one primary per row group; disclaimer reflects the guided entry; no provider-pane ids leak
into the dialog).

## Mirror equality evidence

`git hash-object` (blob level, autocrlf clean filter applied) and `cmd /c fc /b` (raw bytes) both
report equality:

- `src/nexus/management/static/app.js` == `nexus/management/static/app.js`
  → blob `f7b0dff3d7e3ceaef6c4a2699327073995cb5047` (both); `fc /b`: no differences.
- `src/nexus/management/static/index.html` == `nexus/management/static/index.html`
  → blob `6349cab0f7b20dd35fc78d4e8f9687d2e942f937` (both); `fc /b`: no differences.

Pinned in-test by `test_sl3_changed_assets_are_mirror_equal` (byte comparison) and by the
existing out-of-scope `test_changed_assets_are_mirror_equal` (still passing).

## Known out-of-scope oracle conflicts (caused by the settled decisions; NOT weakened)

Two assertions in `tests/test_management_option_b_providers.py` — outside this packet's write
scope — pin the pre-SL-3 contracts that settled decisions 1 and 2 mandate changing. They now fail
exactly as follows (2 failed, 27 passed for that file); no oracle was weakened or modified:

- `tests/test_management_option_b_providers.py::test_settings_dialog_is_global_only` —
  line 112 `assert dialog.count("<button") == 4`; the dialog now holds five buttons because
  decision 1 adds the `#settings-providers` entry control.
- `tests/test_management_option_b_providers.py::test_settings_help_points_to_the_workspace` —
  line 118 `assert "Provider library setup is a workspace view, not a setting here." in dialog`;
  decision 2 replaces that disclaimer with the guided-entry sentence.

Follow-up required in a slice that owns `tests/test_management_option_b_providers.py`: update
those two pins to the new contract (five buttons; guided-entry disclaimer). Until then this
branch carries those two known failures; they are recorded here, not hidden.

## Deviations from the settled decisions

- D1 (test command form): the packet's single command
  `… safe_pytest.py --check-guard -o addopts= -q -rs <paths>` cannot run as one invocation —
  `scripts/safe_pytest.py` treats `--check-guard` as a standalone mode (exact `sys.argv[1:]`
  match, line 123); combined, pytest rejects it ("unrecognized arguments: --check-guard").
  Ran the guard self-check as its own invocation, then each test path without `--check-guard`.
  The offline guard was active in every pytest run ("Packaged imports: <repo>/src/nexus; offline
  guard active", "Offline guard blocked events: []").
- No other deviations: decisions 1–4 implemented as settled (entry reuses `openProviders()`;
  disclaimer reworded, sentence case; existing phase labels reused incl. `account_state_changed`;
  no provider_setup.py/server.py change; existing `nx-btn` secondary class only — no CSS change,
  44px target from the frozen style.css tokens, one primary per row group preserved).

## Closure statement

Full O-PROT-1 closure NOT claimed — existing-provider signal requires held provider_setup.py changes; this slice delivers Settings-integrated guided entry + later-change framing reuse only.

## Addendum (2026-12-18) — out-of-scope oracle conflicts RESOLVED

The follow-up edit to `tests/test_management_option_b_providers.py` updated the two pins named
above to the intended post-SL-3 contract without weakening any oracle: `test_settings_dialog_is_global_only`
now asserts five buttons plus the exact `#settings-providers` markup and the explicit one-primary rule
(`#settings-import` sole `nx-btn-primary`); `test_settings_help_points_to_the_workspace` pins the new
guided-entry disclaimer byte-exact. Re-run: 29 passed / 0 failed. Independently re-verified by the
validation pass (validator, 2026-12-18): tests/test_provider_setup.py 37 passed;
tests/test_management_option_b_providers.py 29 passed; adjacent static contracts 66 passed;
providers harness 124/124; workspace harness 755/755; mirror blobs equal (app.js
f7b0dff3d7e3ceaef6c4a2699327073995cb5047, index.html 6349cab0f7b20dd35fc78d4e8f9687d2e942f937).
