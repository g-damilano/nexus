# Round 10 — verified publication

Date: 2026-12-03. Source custody, not live operational acceptance.

- Feature source commit: `81006800a5111ec8fdf9aa7c38f0e810c66e089c`.
- Parent: `ac518c6a2d84c51611ce39dbc774f5ceb4047295`.
- Source tree: `6211139da36758d0b510112cc8c65c674a09be2f`.
- Exact GitHub readback: **63 changed paths PASS**, 49 unique blobs; commit,
  parent, tree and feature head matched. See `evidence/round10/source-readback.json`.
- Pre-commit checks matched the final frozen executable manifest and all **70**
  packaged/root mirror pairs, excluding unrelated CI/probe work.
- Main index commit: `890044822e8386418577dce6f51921f4ddf9dbb3`.
  Changed path: **README.md only**, verified by metadata and byte readback.
  README SHA-256:
  `e670b76fd751bc2b48404f971f865fc6730260f46836c9457e556b46a77a63ac`.
  See `evidence/round10/main-index-readback.json`.

Independent custody review read back **13 critical paths / 10 unique blobs**,
including executable UI/mirrors, harness/tests and final evidence; all matched
the committed bytes. **142/142** manifest source Git blobs matched the source
commit. The reviewer verified the main README-only commit remotely and did not
execute application tests.

That review identified an important byte-identity distinction: Windows
`git archive` converted **139 of 142** tracked replay inputs from LF to CRLF
(three were exact). All **70** packaged files matched the frozen candidate and
wheel bytes; served asset hashes match those candidate bytes, **not raw Git LF
bytes**. `evidence/round10/package-source-custody.json` records each Git blob,
raw/frozen SHA-256, exact permitted newline transformation and package identity.
Every path passed; no non-newline source delta was found. This is explicit
source-custody qualification, not a new runtime change or execution round.

This completes the source increment's G16 custody obligation. It does not upgrade
native-method authority, full G17, deployment, actual accessibility or product
acceptance.

Corrected frozen source replay: **893 passed, 1 retained Windows interface-binding
failure, 5 skipped, 4 reviewed capability deselections**, zero audit-guard events.
Exact selected population: **899**. Installed wheel: **268 passed**, verified
package bytes and actual installed imports. Installed browser: **15 control
scenarios**, six Control/stop-review render checks. The unchanged prior
import/editor recovery replay also passed with twenty render checks. Actual
browser zoom and full accessibility are not claimed. Populations overlap.

Independent static review found and rechecked configuration-failure cleanup
boundaries. Parent compatibility replay found an import-warning regression that
the broad component suite did not detect. Correction passed both new and old
installed browser workflows. Initial evidence and a checked reverse patch retain
the superseded failed source; see [round 10](round-10-browser-control.md).

Service cards now bind to canonical plan/action/state with exact disruptive
target/peer review, stale-observation labels, no uncertain automatic retries and
retained cleanup independent of editable configuration retrieval. Default
management still has **no runtime binding**. Positive qualification and adapter
claims in tests remain simulated; no live VPN runtime was used in the browser
fixture.

No production runtime merge, deployment, release, repository setting change,
real credential publication or live VPN operation occurred. Unrelated local
CI/probe work remains preserved. Next: canonical account/credential and qualified
runtime/evidence acquisition, then qualified installation/recovery and verified
availability. Do not make Start usable by bypassing absent evidence.

Local tracked `nexus_debug.log` / `nexus_info.log` modifications were left
unstaged and preserved, not discarded or included in publication. Raw local
runtime logs are not evidence approved for this public repository.
