# LOG-Q runtime-log UI — independent generation-guard retest (2026-12-13)

Narrow final retest of the generation-guard corrected candidate against the
confirmed BLOCKED DEFECT from the prior round (outdated export download after
real input during pending). Source-only qualification. No browser, no network,
no live action, no stage, no commit, no push.

## 1. Candidate and custody

| Item | Value |
|---|---|
| HEAD (pre and post, unchanged) | `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` |
| `src/nexus/management/static/app.js` | SHA-256 `FBBDC616913174248C054023F2E694D7A501FA45B4DCBD19C039D481431859A2` (blob `888801458701fb4e7d3be71a2a3ad87ffbe83300`) |
| `nexus/management/static/app.js` | byte-equal mirror, same SHA-256 |
| `src/nexus/management/static/index.html` | `34F6C226FD1902F890DE3AFF350636BF6CEF3A519F6E51DDAF5134B877F1CE32` (blob `dff85ee6afcf0eaaee09bc79f91ab328a4924078`), mirror byte-equal |
| Contract test `tests/test_runtime_log_ui_contract.py` | `C1C3E16811B161DC0AECE4943E363E7CBEBDD3DBFE9C5785C713D1665D351B21` — matches receipt line 29 exactly |
| Environment | Windows; Node v24.22.3; Python 3.12.10 via `scripts/safe_pytest.py` (offline guard active, blocked events `[]`); normal permissions, no guard bypass |

Pre == post for every file above; reviewer artifacts, source, tests and prior
records untouched. Writes limited to this report and the new evidence directory
`docs/web-control-centre/evidence/runtime-log-ui-independent-generation-guard-20261213/`.

## 2. Minimal diff — source verification

The prior round's defect was: export handler guarded only session/owner (no
generation) at the download path, and the download executed BEFORE the
generation test; diverged-delivery else branch re-served a stale file.

Verified in the corrected candidate (`src/nexus/management/static/app.js`):

- Export handler `:1410–1484`: generation-inclusive guard now at `:1445`,
  **before** the shape check and before the download at `:1457`.
- Catch path `:1465` is generation-inclusive (late-error status not
  overwritten after divergence).
- The diverged-delivery else branch is removed; `finally` owner-token cleanup
  `:1471–1479` intact.
- Contract-test pins: updated guard pin `:105`, ordering pin `api < guard <
  shape < download < update` `:116`, NEW absence pins `:119–124` (including
  "still delivered as the file" and "but the query controls changed after that
  request was sent"), `guard_line` count == 2 in the export region `:132`
  (success + catch paths), all prior protections retained (`:39/:50/:97–102/
  :134–139/:152–153`). The only removed presence pin is replaced by the
  stronger absence pin — **no weakening**.

## 3. Sealed final probe — replayed UNCHANGED, both mirrors

Pin verified first: `A548B2406B0F3B5FAB6B33094FFBF4D0AFC684E3DEE6640E7060F404D3485717`.

| Result | Detail |
|---|---|
| P1-pre PASS | freshAfterQuery=true; pendingDuringExport=true; exportBodyLimit=64; **generation 1→2 PROVED by the real input listener**; freshCleared=true; exportDisabled=true |
| P2 PASS | **downloads=0** (direct count assertion); honest status text displayed |
| SUMMARY | checks=2, defects=0, harnessError=false, EXIT_SRC=0, EXIT_MIRROR=0 |

P3 not executed — this is the probe's own `downloaded > 0` condition (unchanged
file), matching the producer's disclosure; it is not a skipped assertion.

## 4. Approved temp extension — new, bounded, one file

`runtime-log-ui-generation-guard-extension-20261213.js` (final SHA-256
`05AA9D33E4ED51A707848858554E770741497AE58426E64CCE0005DFC69D1BFC`, copied to
the evidence dir). Offline vm/stub DOM; producer G1–G4 reused for custody only,
never executed as an independent claim by this lane. Both mirrors identical,
EXIT 0/0:

| Scenario | Result |
|---|---|
| E1 — deferred QUERY + REAL registered input event; late SUCCESS ignored | PASS: downloads=0, fresh=null, evidence children=0/hidden, no "Query completed", cleanup (pending=false, owner=null, run re-enabled, export disabled) |
| E2 — late 503 during QUERY pending after real input | PASS: status not overwritten (catch-path generation relevance `:1396`), downloads=0, cleanup |
| E3 — late 503 during EXPORT pending after real input | PASS: status preserved (`:1465`), downloads=0, pending/owner cleaned, run re-enabled, export disabled |
| E4 — **mandatory critical: result A → B export, controls UNCHANGED** | PASS: downloads=1, downloaded content is exactly **B** (marker EXPORT_B, retrieved 5 — distinct from A's QUERY_A/retrieved 3), export body = stored limit 8 + `export:true`, `fresh.result` updated to B, honest "Exported as…" status |

E4 note: sealed S6b alone does **not** discriminate "downloaded B and updated
fresh" from "downloaded stale A and didn't update" (S6b compares against
`freshBefore.result`, and the candidate updates `fresh.result` at `:1458`).
E4's distinct markers close that gap; the A→B critical check is satisfied by
E4, with sealed S6b replayed additionally as corroboration (§5).

## 5. Sealed 31-check harness — replayed once, both mirrors

Byte impact of `637D4D1D…` → `FBBDC616…` could not be proven byte-disjoint from
the sealed run without execution, so the permitted "run once" path was taken.
Pin verified first: `A407F4A2FB44A28D44A85E1ECF85F145C5A5D6CF21116D5A6F991010BB26E9E9`; file never modified.

| Result | Detail |
|---|---|
| SUMMARY (src) | checks=31, defects=0, quality=1, harnessError=false, EXIT_SRC=0 |
| SUMMARY (mirror) | identical, EXIT_MIRROR=0 |

The single quality item remains S13 (unchanged historical note).

## 6. Changed test oracle — one targeted run, not a 44 repeat

`tests/test_runtime_log_ui_contract.py` changed this round (guard pin updated,
absence pins added), so it was run once via `scripts/safe_pytest.py`:
16/16 passed `[100%]`, offline guard blocked events `[]`, exit 0.
The 44-test population itself was NOT re-run (producer ran it native; custody
`620CBA5F75B5DA689A7762CE21357F415D09BA7A937B0C66775B180CFB9A4649`).
Seven historical frozen-hash composition failures (a02_projection ×2,
batch_composition ×5): untouched, not re-run, preserved.

## 7. Producer evidence custody (NOT an execution claim)

All receipt §6–§7 evidence hashes recomputed and matched exactly:

| File | SHA-256 |
|---|---|
| probe-green-src.txt | `2A0FBB38A37CB5EEF2A96275249183034E4C04A0567B96D02A9034A7C821FC18` |
| focused-after-src.txt | `09A94208D02CB8BF8B0410E2FB1DC82142AE9674DE1EC4CFFA04B12B855F7144` |
| producer-green-src.txt | `0978485CED05AA1839163694CFD678C53DBCD6A362F4A1CE9D0946E66DD08F62` |
| regression-green-src.txt | `CDA70B766CC933B712F0BB0E22CA527F19BC938F015686B68BAEFB46494AB125` |
| python-population.txt | `620CBA5F75B5DA689A7762CE21357F415D09BA7A937B0C66775B180CFB9A4649` |
| sealed-green-src.txt | `2126DC3BF9D16F735D2C6CAA1F82624313BCCA3A60C73D77F3BCC01DB96EB025` |

Receipt §4 transparency note verified against the current pin set: the producer's
first contract-population run failed on a stale pin, the pin was updated, the
final run was green; the current pin set (`:105`, `:119–124`, `:132`) matches
the corrected source.

## 8. Superseded focused harness F3b

The producer's focused-after run records 9 checks / 1 DEFECT = **F3b**, which
unconditionally demands download of the diverged-controls response D. That
expectation contradicts the coordinator's authoritative standing decision
(input during pending → generation diverged → NO outdated download; a
stale-labelled file is not equivalent to no delivery). F3b is marked
**INAPPLICABLE TO CURRENT ORACLE — superseded by the explicit no-download
decision**. The failure is preserved in the record; the harness was never
modified; this report does NOT claim all old harnesses green. Current governing
checks for this window: sealed probe P2 (downloads=0) + extension E3.

## 9. Harness transparency (this lane)

The extension's first run failed E3/E4 (`freshE3=false`; E4 consumed a leftover
503 gate). Diagnosed via a wrapped `runtimeLogError` capture: the vm context
was missing the `defaultQueryResult` exposure (harness-side omission, same
class as the earlier `fetchQueue` omission in this lane's own work). The fix
was harness-side ONLY; product source was never modified to satisfy the
harness. First-run E1/E2 passes were partially vacuous (responses never
constructed) and are superseded by the fixed final run (extension hash above).
Isolation probe confirmed the bare click→success product path is sound before
diagnosis concluded harness fault.

## 10. Verdict

**SOURCE-QUALIFIED — all applicable material defects closed**, scoped to:

- The prior BLOCKED DEFECT (outdated export download after real input during
  pending) is closed: guard sits before download and before the shape check,
  catch path is generation-inclusive, diverged-delivery branch removed; sealed
  probe P2 asserts downloads=0 with the generation bump PROVED; extension E1/E3
  confirm late success and late error are both ignored with full cleanup.
- The mandatory A→B controls-unchanged critical check passes (E4): the actual
  latest response B is delivered, not stored A.
- Sealed 31 replayed green (31/0/1) on both mirrors; changed contract oracle
  green 16/16; contract pins strictly strengthened, no weakening.

**Not qualified / still open (unchanged):** installed-app replay, D02, H9
viewer STOP, accessibility, H12, calendar-quality Q1; live deployment, native
method authority, mirror retirement. This verdict is source custody only and
does not authorize merge, deploy, or release.

## 11. Evidence

Directory `docs/web-control-centre/evidence/runtime-log-ui-independent-generation-guard-20261213/`:

- `source-hashes.txt` — pre/post custody, pins, environment
- `commands-and-exits.txt` — every command, exit code, qualified scope, marking
- `extension.js` — the extension, final post-fix hash `05AA9D33…D1BFC`
- `extension-output-src.txt` / `extension-output-mirror.txt` — 4/4 PASS, EXIT 0/0
- `sealed-replay-output-src.txt` / `sealed-replay-output-mirror.txt` — 31/0/1, EXIT 0/0

All prior reports, evidence directories, records and this report's inputs are
unmodified; `git status` for source/tests shows only pre-existing working-tree
state from other lanes (server.py, inventory files, test_management_status_workspace.py) — none touched by this lane.