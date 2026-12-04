# A02 explicit context return — producer scoped PASS, acceptance HOLD

Immutable product `ba01a78bfc882ec6282d08186dbf515dddfc49e7`.
Pre-edit freeze dcc50458; base product383f9822/checkpoint93b18c5b and all
old sources, signed proofs, stopped results and actual failure frames remain
unchanged and historical. A02/viewer/genuine200/full acceptance HOLD; new
artifact requires separately authorized independent replay.

See [frozen contract](workspace-context-return-freeze-v1.md),
[precise package93/entry5 manifest](evidence/workspace-economy-v1/package-candidate6.json)
and [exact bounded results](evidence/workspace-context-return-v1/candidate6-results-v1.json).

## Exact production delta: three literal focus spans

Only mirrored app.js changes against candidate5:

```diff
-    if (libraryReturnFocus?.selectionKey) restoreEndpointFocus(libraryReturnFocus.selectionKey);
+    if (libraryReturnFocus?.selectionKey) restoreEndpointFocus(libraryReturnFocus.selectionKey, true);

-function restoreEndpointFocus(key) {
+function restoreEndpointFocus(key, reveal = false) {

-  if (node && !node.disabled && node.getClientRects().length) node.focus({preventScroll: true});
-  else $("endpoint-search").focus({preventScroll: true});
+  if (node && !node.disabled && node.getClientRects().length) node.focus({preventScroll: !reveal});
+  else $("endpoint-search").focus({preventScroll: !reveal});
```

Only explicit Close's selection-key return opts in. Existing renderEndpoints and
setBusy calls keep their exact single arguments; default false maps to native
preventScroll:true as before. Key/busy/draft/session/mode/controlView, identity,
disabled and rectangle checks stay exact. Both node and fallback support explicit
native reveal using unchanged canonical CSS clearance.

Other92 package paths—including CSS/index/tokens/dimensions/TAB order—and the
repaired BUTTON/SUMMARY guard, Back versus Close, draft/account selection,
API/backend/routing/writer code remain byte-exact. No custom scroll/window
positions, new widget or unrelated focus change.

Historical whole-app/source pins retain original hashes. New normalization
removes only the three declared literal spans and verifies the exact old app
hash before the existing guard/A02 proof chain. It does not claim new function
bytes equal old function bytes. Seven negative mutations reject default true,
render/setBusy opting in, busy/identity guard removal or altered node/fallback
scroll defaults.

## First run and gated continuation

| Separate recorded cohort | Producer result |
|---|---|
| Original accounts72 necessary setup |30 PASS /0 FAIL|
| Unchanged original accounts T6 |46 PASS /0 FAIL|
| Existing dedicated native guard-controls |13 PASS /0 FAIL|
| Small default-scroll/fallback proof |9 PASS /0 FAIL|
| Focused literal/source checks |12 PASS /0 FAIL|

Do not sum these into a fictional count of unique tests. Original account/T6
source, fixture bijection, native helper and fullrect/outline predicates are
unchanged; their hashes are in the exact receipt. No new tolerance.

**First new browser run** is original accounts72 then original accounts T6.
All320/360/768/1440/1920 widths complete. At the previous320 failure:
- same exact origin endpoint-account:R-C:c-024;
- old y1004.078125..1064.078125/windowY179, new
  y370.078125..430.078125/windowY813, same212x60 target;
- fullrect/unoccluded focus and solid outline pass, with existing margin/ring
  clearance. Window movement is native focus behavior, not forced coordinates.

Back remains library overview; Close reveals exact origin. Original immutable
draft/base references, selected IDs, values/revision and zero-added-write/submit
gates pass. The deliberately changed port value is retained. Original trace is
primary evidence for320 return; no claim of a new PNG exactly at that return.
Original independent baseline29/30 is not rerun or retroactively made PASS.

Only after accounts completed, the existing native controls execute:
Enter/Space/pointer open and close both original disclosures without submit/write;
identity/search/port Enter remains prevented; native Review Enter is read-only;
one explicit Save is the only trusted submit/successful current exact desired
write, with actual persisted membership/readback. No runtime/event intent.

Only after that cohort completed, a fresh read-only ordinary-focus proof records:
- Native search: focus retained, windowY243 and internalTop0 unchanged.
- Actual renderEndpoints caller: same region:R-A focus, windowY601/internalTop0.
- Direct default-helper probes preserve windowY1228/internalTop0 for existing,
  missing and naturally search-disabled targets.
- Explicit missing/disabled probes focus safe search fully visible/unoccluded,
  native windowY243 and canonical outline clearance. The expansion control is
  disabled by actual search state; no injected disabled/permission flag.
- Same immutable B/D, values/selected IDs/revision/dirty flag survive every
  ordinary/helper probe; zero writes/submits/runtime and saved bytes unchanged.

Probe setup focus/scroll is labelled separately, not human effort or native
traversal. Offscreen default probes intentionally verify preserved no-scroll
semantics; they are not a relaxed version of the explicit fullrect oracle.

## Source, actual served assets and immutable custody

New nine source tests cover exact three-span normalization, seven regressions
and unique explicit opt-in/default caller contract. Three focused carry checks
verify historical guard/A02 app normalization and mirror equality:12 PASS.
Fresh outside-source cache/JUnit nodes retained; no old41/full/viewer/session
tests, baselines or full editor T6216 repeated.

All three browser cohorts complete with actual served7 BEFORE/AFTER equality,
zero reported guard events, page errors and blocked requests. No new failure
in these named scopes. Old failure frames and all old stopped AFTER=NOT_RUN
observations remain immutable; new completion does not rewrite them.

Raw2992 Git files, proof SHA256:
`19f5a9b9d209f50f3a4cb08c775bb3a305a617d2a111560c0b4e08bb280a24b5`.
Wheel SHA256:
`8edb4eba141d9b2ceba26c86c959a47612e7da820256d036e635541b8402a8d1`.
Canonical sorted compact93-map SHA256:
`6b6407bbaf9011339003b9586d1a94f8119d85f1a200cc1409f3e271449b8dfc`.
Raw/source/root/wheel/install93 and all5 entrypoints exact pre/post; three
custody outputs byte-identical. Build only in separate copy, immutable source
untouched. Fresh manifest contains precise candidate5 comparison/current92
unchanged paths, no inherited count claims.

## Replay handoff and holds

Artifacts: `G:/NexusQualification/workspace-economy-runtime-v2/candidate6-*`;
logs/cache `context-return-v1`; owned short state `G:/NexusQualification/a02r6`.
Accounts output `nexus-diagnostics-browser-p1xzi5ky`, guard-controls
`nexus-diagnostics-browser-9lcok8m1`, preservation
`nexus-diagnostics-browser-8tkb3dcw`. Public receipt exports only allowlisted
facts/native/geometry/source identities, no raw private revisions/incarnations,
credential/header values, configuration or logs.

After parent gate: existing `scripts/workspace_disclosure_guard_browser.py`
with exact recovered packet, fresh short owned G: state, candidate6-installed
and Chrome. First `--mode original-accounts-t6`; only after success
`--mode guard-controls`, then `--mode focus-preservation`. Existing Python/
dependencies only, bytecode off, G:-owned external cache/temp/profile/state.
No artifact overwrite or new framework.

Publish only workspace owner non-force/exact changed-blob readback. No feature/
main/index/integration/release/human claim. Parent separately authorizes new
independent artifact replay. A02/viewer/genuine200/full acceptance HOLD; full
accessibility/native/G00/G17/human/live/install/product holds stay separate.
No old full service T6/core/full/baseline/viewer/session/blocked-safety/zoom/
nativeDesktop/Docker/VPN/clipboard/live replay or automatic follow-on UI work.
