# UI-FNEXT — rounded-corner rectangular-sample falseFAIL diagnosed

ONE fresh diagnostic ran on held wheel e69cafd4a4155f3a29c901faf4ad7b16e06056888a5a39c7f002365fd98e5195/source479c1885419749ec401e00a5fad987898254ba9e. Parent-resolved owner24f271ea6fb084216c42cc1088e588db89e8fdad/tree77f92317b24c3dc2be5349cabbd921dc3a423434 was carried, not independently re-read. No blocked Git/trust command was retried.

## Observations

- Original activeElement/AX: `batch-files`, button, “VPN profiles (.ovpn)”, focused/enabled/native/focus-visible. No late helper. Element33..272 ×748.125..792.125; outline27..278 ×742.125..798.125 inside320×800, clipped=false.
- Original **four element-corner samples all failed hitOK**, each returning `DIV.nx-field`, selector `#batch-fields > div:nth-of-type(1)`, a focus ancestor (AX ignored/role none). Its rect33..272 ×723.125..792.125.
- Element center(152.5,770.125) hit the focused input and passed.
- All four original outline samples passed: left/right hit ancestor `#library`; top hit ancestor `div.nx-field`; bottom hit ancestor `#batch-fields` (group “Files and explicit locations”).
- Every original sample's full elementsFromPoint stack contained only focus/ancestors, no unrelated element. The input was absent from the corner stacks, present at its center.
- Computed input: four10px radii,1px solid border, white background, pointer-events:auto,8px vertical/12px horizontal padding. Native rounded outline visibly present in individually inspected preassert frame.
- Canonical source: components.css43 `.nx-input` uses `border-radius:var(--nx-radius)`; tokens.css46 radius10px. components.css7 supplies3px outline/3px offset; style.css22 supplies8px library scroll margin.

## Inference and limits

**Classification: transparent rounded-corner hit-test falseFAIL for this occurrence**, not a sampled actual occluder. Original test samples rectangular bounding-box corners, outside the input's canonical circular corner contour. Relative to each10px corner center, the four squared distances are200,181,181,162px², all greater than radius²100px². Ancestor hits there are consistent with the CSS shape and inspected frame, not an overlay collision. No attribution to a particular hidden overlay is warranted.

This resolves the per-sample cause of this aggregate failure; it is not universal pixel/occlusion/accessibility proof. No additional coordinates were tested, no revised oracle executed and no product/tokens/rounded grammar changed. Proposed semantic correction is separately gated in PROPOSAL.md.

## Original outcome / scope

The unchanged original evaluator actually raised `AssertionError: unoccluded focused element and outline`; raw atom/unoccluded=false and failure retained. No retroactive PASS. Validation320 ATTEMPTED/FAIL; results320/validation1440/results1440/final NOT_RUN. Original generic NOT_RUN list also includes attempted validation320; retained unchanged.

Zero mutation requests in retained healthy observer trace; no batch POST occurred. Served7 BEFORE retained; AFTER/completed guards/blocked/page-error report NOT_OBTAINED. Narrow pre/post-stop93 source/root/wheel/install pairs/entries5/no extras/no bytecode PASS, not runtime final preservation. Original2-positive/9-negative controls carried unchanged without execution; same two-span transport/observer. Only driver delta: observation hook plus explicit postassert STOP if unexpectedly passed.

Old uifd1 blocker ZIP remains unchanged (8f4d3f622fb82c4fe42fb9bba9159665c2e70753eeeb924ae77ddbc21a68b4df); its0-app/UNKNOWN result is not backfilled. U01–U07 scoped evidence carried; U08/all-eight closure remains OPEN. All zoom/picker/wire-loss/human/assistive/install/live/native-authority holds unchanged.

Trial/cost: selected one discriminating observation instead of speculative CSS/oracle repair; source-only inference was insufficient. One app launch,0 retries/control/other-cohort runs; subprocess wall10.782s (not active/wait time). Tokens/provider cost and comparative savings UNKNOWN; no efficiency claim. Newly resolved obligation: individual failed-hit attribution only;0 newly accepted complete focus transitions. Next gate: parent validation-owner approval of proposal/controls before any oracle change or further execution.

Public explicit allowlist excludes private logs/bodies/profiles/credentials/identity digests. No owner/parent worktree, product, permissions/trust, guard/protocol/dependency or Git/push changes.
