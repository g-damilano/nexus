# SL-6 receipt — server-served per-action impact preview (2026-12-18)

Bounded slice on `feature/web-control-centre-v01` (base HEAD `05d6caf2`). Not committed by this
worker; changes left in the working tree per dispatch. No live deployment, no live VPN operation,
no merge into main.

## What changed

### Server — `src/nexus/management/service_control.py`
- Extracted pure helper `_impact_facts(self, service_id, action, intent)` computing exactly the
  facts `_plan` computed inline before: sorted shared peer names (other retained records whose
  endpoint ids intersect the intent), runtime `routing_dependents` minus the service (exception →
  empty list + `dependents_error` flag), and `reconnect_blocked(intent)` only for `reconnect`
  (exception → keep `False` + `reconnect_error` flag). Adapter queries never raise out of the
  helper.
- `_plan` now consumes `_impact_facts` and applies the identical blocker precedence
  (`impact_unavailable`, `shared_physical_reconnect_blocked`, `physical_reconnect_unqualified`)
  and the identical `impact` dict/token derivation. No blocker string, precedence, or token
  computation changed.
- New pure `_action_impact_preview(self, service_id, record, desired)` and a new snapshot row
  field `action_impact_preview: {"start": p|null, "stop": p|null, "reconnect": p|null}`. Intent
  per action mirrors `_plan`: `start` → desired-config intent via the same `_intent` lookup
  (null when desired is unavailable or `_intent` raises, e.g. `explicit_membership_required`);
  `stop`/`reconnect` → `record.resource` (null when none). Each preview entry carries only
  `shared_endpoint_services`, `routing_dependents`, `untracked_shared_use` (same expression as
  the plan line: `external_shared is True and not shared`), `requires_acknowledgement` (same rule:
  `action != "start" and bool(dependents)`), and `impact_complete` (False iff an adapter query
  raised). No `impact_token`, no `allowed`, no `blocker` keys anywhere in the preview. Every
  action's preview is guarded in try/except → null on unexpected error, so `snapshot()` never
  raises because of preview computation.
- No other snapshot shape change; `server.py` untouched (its handler returns `snapshot()`
  verbatim).

### Client — `src/nexus/management/static/app.js` + byte-identical mirror `nexus/management/static/app.js`
- Inside `serviceCard()` only, after the action buttons/explanations and before the details
  track: when the control row carries `action_impact_preview`, ONE muted paragraph
  (`nx-muted` class only; `style.css`/`index.html` untouched) summarizes each served action:
  - `requires_acknowledgement === true` → "impact-bearing — acknowledgement required";
  - else `impact_complete === false` → "server could not establish complete peer impact" (never
    "no impact" for that action);
  - else → "no server-reported dependent impact";
  - counts rendered only when non-zero, with sentence-case pluralization
    ("1 shared endpoint service · 2 affected routing dependents").
  Field absent or all three actions null → renders nothing. Only served fields are read; nothing
  is re-derived from endpoint membership or target data. No disabled-state, blocker, or
  `aria-describedby` logic changed.
- Frozen `servicePresentations`, `controlBlocker`, `requestControl` untouched (composition pins
  re-verified passing below).
- Mirror equality verified with `git hash-object` on both working files after the edit:
  both `1afb89f67b54167684b611c9f818a4ebaa49e142`.

### Tests — `tests/test_service_control_impact_preview.py` (new, oracle-first)
- Fixtures model `tests/test_managed_control_review.py` (services a/b sharing `east:alpha`,
  synthetic runtime). Cases: previews present with intent / null when intent missing (no desired
  → start null; no retained resource → stop/reconnect null); fact parity with `plan()` on the
  shared-endpoint rig (shared list, routing dependents incl. canonical active dependent "b",
  `requires_acknowledgement` true); start preview never requires acknowledgement; dependent-query
  failure → `impact_complete` false, empty lists, snapshot still returned; reconnect-query failure
  → `impact_complete` false for reconnect only; pin: no `impact_token`/`allowed`/`blocker` keys
  in any preview; all existing snapshot row keys still present.

### Node harness — `docs/web-control-centre/sl6-impact-preview-harness-20261218.js` (new)
- Modeled on the sl5b harness (node:vm stub DOM, full packaged `app.js`, no network). 21
  assertions: absent field renders nothing; all-null renders nothing; classification text comes
  only from served fields; exact singular/plural counts and zero-count suppression;
  `impact_complete === false` never renders "no server-reported dependent impact" for that
  action and null actions render no segment; anti-fabrication pins (empty lists +
  `requires_acknowledgement` true still renders "impact-bearing"; non-empty lists +
  `requires_acknowledgement` false still renders the served no-impact classification); source
  pins (preview read only from `control?.action_impact_preview`, same three service-control call
  sites, no endpoint-membership re-derivation in the preview block).

## Commands and results (Python: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`)

1. `... -B -P scripts/safe_pytest.py --check-guard`
   → `Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution` (baseline guard check; no blocked events reported).
2. RED (before implementation): `... -B -P scripts/safe_pytest.py -o addopts= -q -rs tests/test_service_control_impact_preview.py`
   → **8 failed** (`KeyError: 'action_impact_preview'` on the unimplemented field; the shared-rig
   setup failures were a fixture bug — `active.add("b")` before `act start b` trips the
   `runtime_service_untracked` blocker — fixed in the test before implementation, not in
   production code). Guard: `Offline guard blocked events: []`.
3. GREEN (new tests only, after server change): same command → **8 passed**, guard events `[]`.
4. Preservation populations (unchanged): `... -B -P scripts/safe_pytest.py -o addopts= -q -rs
   tests/test_managed_service_control.py tests/test_managed_service_control_integration.py
   tests/test_management_service_control_http.py tests/test_managed_control_review.py
   tests/test_sl5b_effects_classification.py tests/test_management_composition.py`
   → **159 passed**, guard events `[]`.
5. Combined final run (preservation populations + new file): same command with
   `tests/test_service_control_impact_preview.py` added → **167 passed**, guard events `[]`.
6. `node docs/web-control-centre/sl6-impact-preview-harness-20261218.js` → **21/21 passed**, exit 0.
7. `node docs/web-control-centre/sl5b-effects-harness-20261218.js` (re-run after app.js edit) →
   **37/37 passed**, exit 0.
8. `git hash-object src/nexus/management/static/app.js nexus/management/static/app.js` → both
   `1afb89f67b54167684b611c9f818a4ebaa49e142` (mirror equality).

## Guard events

- Baseline `--check-guard`: guard self-check line only; no blocked events.
- Every pytest run above: `Offline guard blocked events: []`.

## NOT-CLAIMED

- No UX-acceptance-register closure is claimed; the register was not touched.
- No human acceptance is claimed or implied by any result above.
- No installed-app or live-system claim: all runs are offline synthetic replays against packaged
  source; no browser, no VPN, no server provisioning, no deployment.
- Plan/action contract preservation is claimed only as proven by the unchanged, passing
  populations listed above (159 preservation tests + 37/37 sl5b harness), not as an exhaustive
  proof.
- The visual rendering of the preview paragraph has not been qualified in a real browser or
  against `style.css` beyond the existing `nx-muted` class contract.