# Inventory change-review UI — independent source/full-appVM validation — 2026-12-13

Independent verification subagent. Scope: the **uncommitted** inventory change-review UI
slice receipted in `inventory-review-ui-receipt-20261213.md` against base
`945d80bc0ffd80de34d186d5368508f900b0f433`. Source/test/docs reads only; **no source,
server, existing-test or producer-evidence edits**. No containers, server, browser,
network or real-credential actions (user's manual Docker audit on immutable 945 old UI
and the server-native artifact build are in flight and were not touched). H9 viewer
qualification remains STOPPED; no automated browser. This is **not** a committed
replay, installed-app acceptance or gate closure.

## Verdict: BLOCKED (exact)

One material defect found (D1 below): under the backend's own 64 KiB overflow fallback
(`detail_truncated: true`, `changes: []`, truthful non-zero counts), the UI renders a
false "No added, missing or changed endpoints in this comparison" claim beside the
rendered counts. Deterministic on that path; contradicts the slice receipt's own
"detail_truncated renders counts only" claim and the protected truthful-truncation
requirement. Concrete source + minimal repro below; **no fix applied, no oracle
weakened** (source edits are not this subagent's authority).

Everything else verified source-qualified: producer 35/35 replayed byte-identical,
pytest 41/41 replayed exact, 32/33 independent critical-event checks pass on src and
mirror, mirror byte-equality proven, backend contract at 945 unmodified, custody pins
below, foreign files preserved. The late-401/new-login risk is a **pre-existing
production-code limitation**, not introduced by this slice (boundary analysis in §5).

## 1. What was read and confirmed

- Receipt `inventory-review-ui-receipt-20261213.md` (scope, claims, pins, process record).
- Actual working-tree diffs: `src/nexus/management/static/app.js` (+353 lines),
  `src/nexus/management/static/index.html` (+25/-1), and both root mirrors.
- New test `tests/test_inventory_review_ui_contract.py` (13 source-contract checks).
- Committed backend contract at 945 (unmodified in the working tree):
  `src/nexus/management/inventory_review.py`, `server.py` routes
  (`/api/inventory/baseline`, `/api/inventory/changes`, ControlError serialization
  `{**details, "error", "reason"}`), `inventory_report.py` (classification constants,
  caps, `_response_payload` overflow fallback).
- Producer evidence dir (harness + outputs + exits) and the log-UI final tests
  (`tests/test_runtime_log_ui_contract.py`, `tests/test_management_batch_import_ui.py`)
  protecting the shared-`api()` semantics subset, since `api()` was touched (bounded
  conflict enrichment only; the 401 path is untouched).

Contract-shape cross-check (UI expectations vs committed backend at 945): capture reply
`{baseline_id, counts:{endpoints,regions}, consistency}`; changes reply fixed keys incl.
`contract:"nexus.inventory-change-report/1"`, `scan_complete`, `counts` (incl.
`affected_services_total`), `impact_truncated`, `detail_truncated`; conflict 409 carries
`current_baseline_id` (opaque string or null) only for the two inventory paths and the
fixed reason. UI shape gates, key allowlist and label sets match. `affected_services_total`
is never rendered; per-row refs/"unknown" only. `element()`/`textContent` rendering only.

## 2. Custody pins (pre/post, mirrors, exits, guards, foreign files)

Pre (HEAD `945d80bc`, git blob ids):
- `src/nexus/management/static/app.js` = `888801458701fb4e7d3be71a2a3ad87ffbe83300`
- `src/nexus/management/static/index.html` = `dff85ee6afcf0eaaee09bc79f91ab328a4924078`
- backend (unchanged, working tree identical to HEAD): `inventory_review.py` =
  `757e131ade9933ad91c6853de09b9779bd146451`, `server.py` =
  `51b60df56654883154d58fb50f63466cf787b001`, `inventory_report.py` =
  `b35345e26c911167075919ba6ac8959b2581b469`.

Post (working tree, SHA-256, computed in this validation):
- `src/nexus/management/static/app.js` = `830921964BC3C895A5B661C982D0980E44340B3DCE7A0CD05FB19EBBB2D87523`
- `nexus/management/static/app.js` = same (mirror byte-equality proven; git blob ids
  also equal: `14d76a1e…` both)
- `src/nexus/management/static/index.html` = `36D087B70886CE4677345F55E8613D63A58AFD7A4C272C2FD7DDA62F8641D3A1`
- `nexus/management/static/index.html` = same (git blob `b2b28c06…` both)
- `tests/test_inventory_review_ui_contract.py` = `51C3C541D7450539BB1226DF13E0F7865C50E897A8AB222135B8A3AFC5304897`
- producer harness = `C119747737A02D7E43BA67E939D7C32B14049DAFC96686EDB23A961F6473D88C`
- this validation's harness = `1DD8AE46AC7233C344419BB9672AEA8DD8D0777F16EAEAC44D1591D1B1DAD9B4`
  (`inventory-review-independent-harness.js`).
- this validation's independent outputs: src and mirror runs byte-identical
  (`E1426DF33DDD1DCF8FC7C2B58DB2D0587F6CF15165DE11EBE0A0A979BC74B48C` for both
  `independent-output-src.txt` and `independent-output-mirror.txt`).

All post hashes match the receipt's pins exactly. Working-tree modification set is
exactly the receipt's claimed set (4 static files + pre-existing CURRENT-STATUS edit);
no backend, config or service-control file is modified.

Foreign files preserved untouched (hashes recorded, not modified by this validation):
- `docs/web-control-centre/CURRENT-STATUS.md` = `E2A66CD5A1756BC4A0F5A5E9F0BD9DCB5B15A596407FBD9524FC146FAF008E66` (pre-existing working-tree edit)
- `docs/web-control-centre/inventory-log-committed-replay-20261213.md` = `B8D015B54F746C653DC6A80A277C0C8F5D4BEBD88D92A5C3D516611DEBE65CA4`
- `evidence/inventory-log-committed-replay-20261213/` files = `6336DD03…`, `9B76A3D9…`

Native exits and guards (all captured in
`docs/web-control-centre/evidence/inventory-review-ui-independent-20261213/`):
- producer harness vs src: exit 0, 35 checks 0 defects (`producer-replay-output-src.txt`, `producer-replay-exit-src.txt`)
- producer harness vs mirror: exit 0, 35 checks 0 defects (`producer-replay-output-mirror.txt`, `producer-replay-exit-mirror.txt`)
- independent harness vs src: exit 1, 33 checks 1 defect (`independent-output-src.txt`, `independent-exit-src.txt`)
- independent harness vs mirror: exit 1, same single defect (`independent-output-mirror.txt`, `independent-exit-mirror.txt`)
- safe_pytest 41-check replay: exit 0, 41 passed, offline guard active, blocked events `[]`
  (`pytest-replay-output.txt`, `pytest-replay-exit.txt`); Python 3.12.10, Node v24.22.3.
- No H12 frozen static hashes were rerun (per directive); the prior receipts and
  evidence were preserved byte-for-byte.

## 3. Replays (exact invocations)

- `node docs/web-control-centre/evidence/inventory-review-ui-20261213/inventory-review-functional-harness.js src/nexus/management/static/app.js`
  → 35 checks, 0 defects, exit 0; output byte-identical to the producer's
  `harness-output-src.txt`. Mirror run identical (exit 0).
- `python -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin
  -p zt_real_loguru -p scripts.egress_diagnostic_test_cleanup
  tests/test_inventory_review_ui_contract.py tests/test_runtime_log_ui_contract.py
  tests/test_management_batch_import_ui.py` with `PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`,
  `PYTHONIOENCODING=utf-8` → **41 passed, exit 0, blocked events `[]`** — matches the
  receipt exactly. Population: 13 new contract checks + runtime-log UI contract +
  batch-import UI (the shared-`api()`-neighbour suites, still passing unchanged).

## 4. Independent critical-event harness (33 checks; 32 PASS, 1 DEFECT)

`inventory-review-independent-harness.js` — full-app NodeVM, stub DOM, real registered
listeners, offline, exact committed backend schemas. Adds the critical actual-event
cases the producer harness does not cover. All checks observe real request records and
real post-event state; none are regex-only.

Passing coverage highlights:
- A1/A2/L2: boot fires only `/api/auth`; library navigation sends zero requests.
- B1/B4/B7: exact payload key sets — capture `{expected_baseline_id: null}` (create-only
  CAS), review `{baseline_id: <frozen captured id>}`, replace-confirm
  `{expected_baseline_id: <old captured id>}`; session header bound to the capturing session.
- B5/B6/B8/B9/C2: replace confirm/cancel single-use — open sends nothing; cancel changes
  nothing; double-click confirm while pending sends no second request; a direct capture
  closes a stale confirm panel (no stale expected-id path remains).
- D1–D3/E1–E2/F1–F3: conflict recovery choices run no request and never auto-retry;
  slots-full and transport failure are message-only with fixed guidance; local baseline
  survives transport ambiguity (no silent ID loss — a later explicit action gets the
  fixed 409 with the current id and an explicit choice).
- G1–G3: sign-out clears all review state; a **late 409 conflict after logout + re-login
  + new baseline** neither resurrects the stale conflict nor clobbers the new baseline
  (generation/owner/session guards hold).
- H2/I1: review state stays clean after a late 401; a 401 never presents a 409 choice.
- J1/K1: malformed 200 capture not adopted (baseline unchanged, no retry); truncation
  notice + counts render with "counts only"/"No missing endpoint is claimed".
- L1: dirty draft + endpoint selection preserved across library navigation.

### D1 — DEFECT (material): false empty-comparison claim under `detail_truncated`

- Source: `src/nexus/management/static/app.js` line 1742 (mirror identical), inside
  `renderInventoryReview`:
  `if (!result.changes.length) { rows.append(element("p", "No added, missing or changed endpoints in this comparison. …")) }`
- Backend path that produces the contradiction: `inventory_review.py _response_payload`
  64 KiB overflow fallback sets `changes = []` and `detail_truncated = true` while the
  truthful `counts` stay non-zero (overflow requires many changes; a zero-change report
  is small and never overflows). So `detail_truncated: true` ⇒ non-zero counts ⇒ the
  rendered sentence "No added, missing or changed endpoints in this comparison" is
  deterministically false alongside "Added: 3 · Missing: 1 …" in the same view.
- Reachability: up to `MAX_ENDPOINTS = 1024` changed rows; a >64 KiB JSON response needs
  roughly 150+ realistic change rows — reachable at contract scale. The fallback is a
  defined, UI-mandated contract state (§5 of the backend contract), not a theoretical one.
- Violates: the slice receipt's own claim "`detail_truncated` renders counts only and
  explicitly refuses any 'no missing' inference" (the notice refuses the inference, but
  the empty-state paragraph then asserts the opposite of the rendered counts), and the
  protected truthful-claims requirement.
- Minimal repro (in `independent-output-src.txt`, phase K): sign in; capture a baseline;
  serve a 200 changes reply with `contract` valid, `changes: []`,
  `counts.added: 3, counts.missing: 1`, `detail_truncated: true`; click "Review changes".
  Observed: summary renders "Added: 3 · Missing: 1 …", truncation notice renders, and
  the row set also renders "No added, missing or changed endpoints in this comparison."
  Expected under the receipt's claim: counts-only rendering with no contrary claim.
- No fix applied and no oracle weakened (per directive). A qualified fix would gate the
  empty-state sentence on non-truncated reports (or on all-zero counts) and re-run the
  producer harness plus this harness; that belongs to the slice owner, not this
  validation.

## 5. Late-401 / new-login risk in the shared `api()` — pre-existing, not a slice defect

Question posed: a late 401 from an old-session request could sign out a new session via
the shared `api()` call. Findings:

- The line `if (response.status === 401) signedOut();` exists in `api()` at base
  `945d80b` (verified via `git show HEAD:src/nexus/management/static/app.js`). The slice
  adds only the bounded conflict enrichment inside the `!response.ok` branch and does
  not touch the 401 path. The risk is therefore **pre-existing production behaviour**,
  cross-cutting every endpoint, not introduced or worsened by this slice.
- Demonstrated (harness phase H1): an in-flight old-session request resolving 401 after a
  new login completes calls `signedOut()` and wipes the new session (`session` becomes
  `""`). Reachable when the old token expires/is revoked server-side while its request is
  in flight.
- The slice's own guards behave correctly afterwards (H2): generation/owner/session
  checks prevent any review state from being restored after the late 401; no conflict
  panel, no baseline resurrection.
- Feasible boundary: a full fix requires request-session binding **inside** `api()`
  (capture the session at call time; only call `signedOut()` when the current session
  still matches the request's session). That is shared production code consumed by the
  runtime-log UI, batch import and every other flow; it would need its own qualified
  slice with the full regression population (runtime-log contract, batch-import
  contract, offline guard). It is not reachable from feature-local code alone —
  `signedOut()` runs inside `api()` before the caller's `catch` — so the slice could not
  have fixed it here without overstepping. Recorded as an existing limitation for the
  contract owner, not charged against this slice.

## 6. Process record (honest)

- Single-agent review only; no independent-agent review claimed.
- Harness-side failures fixed without touching source, tests or producer evidence: an
  initial module-scope scenario could not see app.js lexical bindings (moved into the VM
  context, producer pattern), a missing `results` context entry, and a garbled E-phase
  block rewritten. No acceptance oracle was weakened; the K2 defect is reported as-is.
- The defect verdict follows the directive: material gap ⇒ BLOCKED (exact), not DONE.
  The BLOCKED verdict is scoped to this source-level validation only; it is not a
  deployment, live or gate claim.

## 7. Explicit non-claims

- No browser/render/keyboard/zoom qualification (H9 STOPPED); no installed-app replay;
  no committed replay; no live/deployment/VPN action; no container or network contact;
  no credential handling. Visual qualification of the new section remains directional
  until H9 qualifies it in a real browser.