# A07 candidate2 — semantic review passes, launcher qualification held

**HOLD for clean-launcher qualification. No product defect inferred.**
Candidate source `954098bcf491e68b70cab5493152608186e69a1d`,
owner artifact `efff91e65fb5bb68ea2dbe70d15512863c1be515`.
Core remains outside the qualified feature application.

[Requirements-first freeze](evidence/ec-pr1-v1/ORACLE-FREEZE.md),
[original source/test packet](evidence/ec-pr1-v1/REPLAY.md),
[actual candidate2 review](evidence/ec-ir1-v1/review.json),
[adapter/replay](evidence/ec-ir1-v1/REPLAY.md).
Prerequisite ZIP SHA256
`545688dee6d5439ecbbfc1e20ef658efd09e671fc4d89ce121d0f95a8a7ed9f0`;
candidate ZIP `d6bba1e6ce4411d7a5193ef2952651dd97a42f590243d8a00fa3e3e332fda49c`;
review `21731faeff8b877a2e8a14cbfd82c8d35961e49404394c91fd924622d8842ec4`.
Original23/44 packet entries retained, with source/rationale/failure cohorts
separate from private runtime logs or protected state.

## Actual result, not an all-green launcher

All18 semantic cases/72 required facts and nine strict controls pass, pytest
progress27/27, zero offline-guard events. Auth/origin/CSRF/query/canary/retention/
filters/restart/context-error/no-feedback/routing boundaries were actually tested
with real parser/middleware and owned synthetic I/O. All2763 raw source paths,
all93 package pairs and five entrypoints match before/after.

Then the safe launcher failed removing an owned temporary log with WinError32;
**exit1**. It reached all semantic facts/guard footer but did not complete cleanup.
No retry, ignored exception, forced unlock, source edit, test predicate or guard
change was made. Exact historical held-handle root cause was not independently
established. Original private failure identity/coverage and source hashes remain.

Coverage distinctions remain:

- E06 expiry/logout/restart/reauthorization executed; active-session replacement
  while A is still valid was source-qualified, not independently isolated.
- E01 did not invent positive live-applied evidence from unbound control.
- E17 actual synchronous export/discard/re-read is not mid-stream cancellation.
- E18 stub coordinator proves argument/response routing, not live lifecycle.

## Bounded follow-up approved

Establish owned logger/cleanup association or a fresh discriminating reproduction
before reusing the already qualified child-only logger teardown hook. No host
tool/global policy, ignored cleanup failure or deleted evidence.
Replay only necessary cleanup-sensitive scope and isolated E06 replacement plus
original strict controls; original18-case exit1 cohort stays immutable.

The replacement test uses real HTTP login A, verifies A active, controlled
fixture-only public prepare_state on the same private synthetic directory,
then real login B and actual old-session/CSRF/cookie rejection. No private session
dictionary/consume-login approval patch, logout/expiry/server restart disguised
as replacement, or product token-reissue capability. Protected state/generation,
event counts and control boundaries must remain unchanged.

Future source replays keep explicit outside-source G: caches and no bytecode.
Clean follow-up success cannot erase the old launcher failure or be described
as a newly clean18-case run unless actually executed. No blanket native/full-
product, D02 runtime/UI, human/installation/live or actual creation acceptance.
G16 source/index custody is separate from this remaining qualification hold.
