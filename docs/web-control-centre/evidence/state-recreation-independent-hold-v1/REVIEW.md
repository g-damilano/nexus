# Independent SOURCE/SECURITY review — HOLD

Reviewed head `a7737eb5e8dd289056d6427362cbc068f112e94d`, base
`4941594c84140067866c8fe916bf0f3b3d96ae16`.
Read frozen contract, source results, governing handoff/goal/deployment constraints,
new module, bootstrap integration, canonical account helper and supplied tests.
Method authority custody is inherited from the parent, not independently recovered.
Native/full G00/G17, G12 cost and human/product acceptance remain held.

## Blocking finding: lexical parent traversal defeats disjointness

`src/nexus/management/state_recreation.py:86–91` uses `Path.absolute()` and
lexical `is_relative_to`. On the tested supported Windows Python, `absolute()`
retains `..`. Given an ordinary existing sibling `detour`, destination
`detour/../source/nested-recovery` passes that check but is physically inside
the canonical source. No symlink, junction, external writer or privilege attack
is required.

Independent held-out test expected BootstrapError before mutation, but recovery
returned successfully. The retained witness contains a completed nested recovery
with identity/key/configuration inside source and no incomplete marker.
This violates the frozen disjointness and source-mutation boundary.
The otherwise-valid copied canonical files do not make this destination safe.

Minimum repair direction: retain no-link checks on the supplied path spelling,
then reject ambiguous parent traversal or perform containment checks using an
appropriately normalized, link-checked canonical path identity. Do not silently
resolve links before checking them. Add held-out-equivalent traversal controls
for destination and source spellings, including overlap in both directions.
No production repair performed here.

## Independent execution

Six new held-out tests, not a replay of the supplied 44-pass population:
existing destination sentinel, absent parent, busy source/auth preservation,
hardlinked configuration preflight/no lock mutation, unconfigured copy exclusion,
and parent-traversal containment.

Actual result: **5 PASS, 1 FAIL, 0 skips**, stopped at the first semantic failure;
pytest elapsed **0.57 seconds**. Canonical unmodified safe_pytest enforced src
imports and offline audit guard; blocked events **[]**. Existing pytest warnings
and nonfatal Git commit-graph diagnostics retained in private raw output.
No retries, threshold overrides, reduced oracle or test exception.

Both changed package files were bound to pinned raw Git SHA-256 before importing;
mirror Git blobs equal; filtered checkout Git blobs equal to head. No application
files copied, no dependency installation, no production/owner writes, no network,
HTTP, actual listener, Docker, VPN, deployment or main merge.

## Reproduction and custody

In a new absent review directory, copy `test_independent.py` and `run_review.py`
from this archive; invoke the recorded supported interpreter with
`-B -P run_review.py`. The runner requires the exact recorded source checkpoint
and its own fresh resource names; do not rerun against the retained witness.
It verifies source/mirror pins and uses canonical `scripts/safe_pytest.py`.

Public archive excludes all generated state, credentials, capabilities, private
logs and raw output. Retained private resource prefix is not deleted or resumed.
`results.json` records only booleans/counts; `custody.json` records code pins.
`MANIFEST.json` identifies public artifact hashes; sibling ZIP digest binds archive.

Verdict: **HOLD** for this candidate. Other closed unchanged source cohorts remain
carried, not reopened. Ordinary installer/GUI recovery, Docker recreation, complete
backup/restore, native certification and full product acceptance are not claimed.
Actual active/wait/tokens/provider/compute costs UNKNOWN; no efficiency claim.
