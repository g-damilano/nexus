# E04/L03 exact predicate reconciliation

Returned acceptance-lane findings, pinned `847f5232`. No tests, browser,
network, state changes or lane writes. Static UI unchanged from `8ff4ae67`.

## Immutable evidence

Paths relative to docs/web-control-centre:

- H `a937c7b8`: a02-independent-disclosure-hold-20261204.md.
- T/D/driver `a64f9226`: evidence/a02-ir3-v1/editor-t6-T6.json,
  native-defaults-supplement.json and t6.py.
- Combined `8da6e342`: evidence/a02-installed-v1/editor/t6-facts.json.
- Validation/Review `c542e144`: evidence/bulk-ui-l03-critical-v1/
  validation-320.json and REVIEW.md.
- Later `fd7838eb`: evidence/installed-browser-replay-full-l45c-20261211/
  u08-results.json.

| Exact predicate | Matched evidence | Disposition |
|---|---|---|
| Native Enter opens/closes scope SUMMARY at320 | H:31–35 stopped; D:22–31 directly passes closed→open→closed, zero mutation; driver:110–117 same selection-help target | Historical scoped predicate satisfied, no inference from aggregate216 |
| Repair does not enable accidental input submit | D:10–19 input Enter prevention;26–75 disclosure Enter/Space/pointer;78–83 Review distinct from Save | Historical scoped satisfied |
| Import fully visible after native Tab at320×800 | H:69–73 bottom800.296875 failed; T:3667–3700 later bottom792.296875, focused editor-import, visible/unoccluded; Combined:4988–5021 matching independent cohort | Historical stopped target resolved |
| Visibility oracle not relaxed | Driver:72–77,121–132 requires visible/unoccluded/outline; T:29–34 and Combined:121–126 actual pass | Strict historical oracle supported |
| Same predicates on installed847f5232 | app.js:2395–2397 BUTTON/SUMMARY retained; index:63–76 controls and style:15–16 scroll clearance retained; surrounding app changed | Missing current installed observation, not source defect |

**E04 historical stopped-predicate linkage is resolved.** Plan87/88/150 full
current observations and broader accessibility/task acceptance remain open.

## L03 fixture distinction

Original Validation:2–5,20–22,81–97 is batch-files oversized1MiB validation
triggered by trusted file change at320×800; painted focus remains batch-files.
Review:18–22 qualifies that original validation/result focus sequence.

Later:37–45 uses single-file mode, invalid region, clicking import-submit,
retained file and BODY focus; network rejection origin unobserved.
Later:78–80 is another invalid region variant at1440. Different mode/input/
trigger/rejection/expected target means it is not the old batch-size predicate.

Current app.js:2000–2010 batch-size handling is distinct from single import
error branches:2114–2118,2353–2358, which display errors without a focus call.
The BODY observation is UNKNOWN as a separate accessibility defect until a
comparable before/after oracle is established; regression against original
batch focus is not supported. Original batch focus still lacks current
installed observation. No repair or acceptance closure is inferred.
