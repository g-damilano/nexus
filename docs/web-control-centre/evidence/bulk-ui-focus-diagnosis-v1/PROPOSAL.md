# Parent validation-owner approval required — NOT implemented or executed

Objective remains original U08 meaningful visible focus, canonical shape and unobscured painted control/outline, with strict viewport/ancestor containment and native provenance. Do not square the product's corners, add viewport epsilon, accept any active element or substitute title visibility.

Proposed exact semantic change to the occlusion suboracle only:

1. Keep every existing identity/AX/enabled/focus-visible/style/fullrect/full-outline/ancestor-clip/native/no-late-helper/transition/blocker predicate unchanged.
2. Retain and record original nine samples. For an original element-corner point, compute membership in the CSS border-radius outer contour using computed radii normalized under CSS corner-overlap rules (including percentages/ellipses if applicable). A point outside that contour is **not a painted control point**. It is not evidence of occlusion merely because the hit is an ancestor. Still reject an unrelated top hit; never blanket-accept any ancestor hit within the painted contour.
3. Replace each excluded corner as an acceptance witness with a mandatory painted-border midline witness at the same corner's45° angle. For this held uniform circular10px radius/1px border, corner centers are(left+10,top+10), (right-10,top+10), (left+10,bottom-10), (right-10,bottom-10); offsets are ±(10−1/2)/sqrt(2). This is CSS-derived half-border placement, not a tolerance. Add four straight edge-midpoint painted-border witnesses and retain center. Each painted input witness must hit focus or its descendant, never an unrelated element or mere ancestor. Unknown/unsupported contour must HOLD, not fall back to a permissive result.
4. Retain original outline samples and add curved outline midline witnesses (for this circle radius10+offset3+width3/2=14.5 about the same corner centers). Since outlines are not independently pointer-targetable, require no unrelated overlying hit/stack layer, strict clip/viewport containment and actual frame review of the visible outline. Do not claim hit testing alone proves pixels. Unsupported outline geometry remains HOLD.
5. Log excluded unpainted points AND all mandatory painted replacement witnesses, their geometry/targets/provenance; never silently drop failed points or continue through a genuine occluder. No change to failure-stop or real-task scope.

Required prospective controls BEFORE revised app replay:
- Positive: canonical rounded input with only transparent corner ancestor hits; square/zero-radius input; visible focused results heading.
- Negative: original800.125/806.125 viewport failure; ancestor clipping; wrong/hidden/disabled focus; invisible/transparent outline; missing native input; late helper focus.
- Negative occlusion: unrelated overlay at original corner, center, each painted corner arc, straight border and outline arc/edge; ancestor hit at a painted control witness; absent original or mandatory witness; inconsistent contour/point/target association; unsupported contour. A positive center must never compensate for a blocked arc.
- Same evaluator must reject every contradiction; no PASS by sample count, screenshot alone or Boolean field supplied without geometric provenance.

This is a review proposal, not new acceptance evidence or authorization to change the evaluator. Parent must adjudicate semantic equivalence/control adequacy, including outline paint observability, before implementation/freeze/replay.
