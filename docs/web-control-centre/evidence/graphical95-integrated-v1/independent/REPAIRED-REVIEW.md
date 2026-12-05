# Combined graphical95 review — bounded repair disposition

Decision: **ACCEPT_SCOPED_GRAPHICAL95_BATCH_AND_RECIPE**.

This closes the sole blocking finding in `REVIEW.md` for candidate-package-v3. The original HOLD remains intact; this is the repair disposition within the same combined batch, not actual-execution acceptance.

## Static confirmation

- HEAD remains `d17a85dbbb3830c96f2b1d17d8ab43769eb6f95a`.
- `CreationChecks.ps1:25` restores the exact legacy NTFS assertion beside the Docker executable check, before canonical prerequisites. Comparing packaged v2 and v3 workers shows exactly that one added production line.
- All other 12 packaged source blobs are unchanged from v2, including the UI, library and native child implementation reviewed previously. Existing image/subnet propagation, frozen approval input, provenance and child-custody conclusions carry forward.
- All 13 v3 packaged source SHA-256 values and manifest entries match the package record; all 13 recorded blobs match the current Git index. No mismatch found.
- Existing preflight test adds the explicit NTFS-condition presence check before mocks. Saved `candidate-preflight-v3/result.json` reports `PASS_SCOPED_MOCKED_PREFLIGHT`, eight cases, all passing. This reviewer did not rerun it. No unsupported-filesystem qualification is inferred.
- Actual recipe is unchanged: `tests/creation95_integrated.ps1`, SHA-256 `ddc2ea9b395be0071d1cc72c1c8326c2eaad5220952d941b636286d438517540`.

## Accepted execution binding

- Bundle: `G:\NexusQualification\graphical95-integrated-v1\candidate-package-v3\Create Nexus`.
- Archive SHA-256: `71a39cca6428e1fc660d395f29d035a2e9e429088938723606328d6d24266d3c`.
- Source-manifest SHA-256: `f72e046913d88bf12a37efd1092b986fa538e54ce38d8ccd4715522c292eb2aa`.
- Worker Git blob: `d5f394876ccd11dc5d2033fc7d62f5cf7eb67de1`.
- Fresh scenario root: `G:\NexusQualification\graphical95-integrated-v1\actual`.

No remaining static blocker was found for **one** previously scoped actual scenario using this exact v3 bundle and unchanged recipe: current95 GUI create → authenticated verification → protected dialog open/cancel → protected HTTP boundary → canonical owned stop. Retain the existing consent, desktop, allocation-helper pin, fresh-root and custody gates; a failed gate means HOLD, not bypass or blind retry.

This acceptance is not evidence that the scenario has run or passed. No tests, GUI, Docker, network, token/key operation, production source edit or new agent was performed by this reviewer. Source-free candidate workflow only: no login/browser success, VPN operation, ordinary installer/public-trust delivery, full accessibility/usability, human/native-method or whole-product acceptance. Existing viewer and G00/G17 holds remain untouched. Keep raw authority private on G: and retain prior evidence/failures without copying histories.
