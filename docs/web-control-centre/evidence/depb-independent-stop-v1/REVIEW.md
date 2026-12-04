# DEP-B independent review — STOP_CUSTODY / NOT_RUN suffix

Immutable owner: `4887e9899ac113a204bb5217ff953bf7f358bcab`.
Base/current trusted-parent head: `c542e1443e19a7895eca1468b156312ff0ee39d8`.
Guard-source commit supplied: `f62cc0a46eeb0e985a11bd68139cf67f33e9d4c2`.
Historical handoff predates these inputs; no intervening work was changed.

## Earliest unexpected failure

Pre-test extraction used binary `git show` through the supported existing
`F:/GitHub/nexus/.venv/Scripts/python.exe`, with command-local safe.directory,
commitGraph=false, autocrlf=false and eol=lf. Only this new G: root was written.
Raw core matches the published raw-Git hash exactly:
`1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee`.
It is 24338 bytes, zero CR and 411 LF.

The preflight assumed uniform LF-to-CRLF reconstruction would reproduce the
reported Windows runtime core hash. It did not:

- Actual reconstructed CRLF SHA256:
  `99926202254d12d8d57e01d24adc8cf42b884a7f00936427c4219b05a24d732a`
- Reported Windows runtime SHA256:
  `dd37c10e55e78dc4e2efe5415478f7da753817d0333b0482e872015e967ff28e`

`extract.py` line28 raised AssertionError; exit1. Original script is retained
unchanged. The requested critical-stop rule was applied: no correction/retry,
no native execution and no source or semantic-oracle edits. `stop-atoms.json`
records the hashes and reached phase; the follow-up hash-only observation
did not execute extraction or product code again.

**This is not proof of a product defect or non-line-ending source divergence.**
A mixed-line-ending Windows file could yield the reported runtime hash while
normalizing to the Git file. The uniform reconstruction assumption is therefore
an unproven preflight adapter assumption. Exact tested Windows bytes were not
read, so the requested complete only-line-ending relationship is not independently
established. Parent must authorize the smallest custody diagnosis if desired;
do not silently replace the hash or weaken the predicate.

## Scope / population

Executed:
`F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/depb-independent-v1/extract.py`

Native49: **0 executed, 49 NOT_RUN**. Planned exact unchanged producer population:
1 old-baseline rejection +4 representation/liveness positives +18 new negatives
+4 invalid-volume cases +22 legacy direct guard negatives =49.
No additional tests or unique-coverage credit. The exact native runner and old
fixture/core dependencies were extracted before the assertion; their source is
retained, not executed. No minimal binding adaptation or oracle revision occurred.
The runner's AST extraction of the old fixture/mutations was inspected; the
old full workflow was not invoked.

Canonical guard diff was read: only the Binds transport predicate changes.
Generator/Compose integration and full adversarial source review: **NOT_COMPLETED**
after the critical pre-test stop. No independent PASS_SCOPED.

Producer qualification JSON is carried public-safe evidence only, not independently
replayed Docker evidence. Producer's failed FROM attempt and stopped-Binds failure
remain in its receipt. Actual fresh build/install/browser PASS claims remain
producer-carried; no Docker/socket/browser/network/port/permission/lifecycle calls
or old-resource operations were made here. No owner writes, pushes, trust changes
or subagents.

## Residuals / approach trial

Selected frontier: exact raw-LF native49 and independent changed-risk review;
alternative was broader Docker replay, rejected as unnecessary and unauthorized.
Newly closed product obligations: zero. Raw Git hash independently established;
exact Windows comparison and native49 remain open. First failure occurred before
test execution. Source-custody/adapter cause is provisional, not product attribution.
No retries, broad cohorts, new framework, efficiency or convergence claims.
Tokens/provider cost/active-vs-wait telemetry unknown.

AGENTS, handoff, goal, DEVELOPMENT-UNITS, APPROACH-VALIDATION and deployment
constraints were recovered. Exact private directive/native method sources were
not independently recovered in this stopped scope: G00/native certification HOLD.
No private method source or logs included. No UI/installer implementation occurred.
Publisher authentication is not established by self-checksums; canonical expert
file-token login is not ordinary protected operator handoff. New core bytes
invalidate old lifecycle ownership authority; no adoption/migration is inferred.
Protected state/core hashes were not rewritten. Complete operational delivery,
live VPN, ordinary first access, lifecycle, publisher/release, full G17, human
acceptance and parent publication/readback remain held/separate.

Packet uses an explicit public-safe allowlist: extracted public source, public
producer summaries, stop atoms, extraction command source, this review and per-file
SHA256 manifest. No raw image/host inventory, credentials, sessions, CSRF,
protected-state fingerprints, browser profiles or private logs are included.
