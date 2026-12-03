# A07 candidate2 — configuration-independent history, scoped handoff

**LOCAL_ONLY; bounded repair PASS_SCOPED, parent review/integration pending.**
Exact source fix `954098bcf491e68b70cab5493152608186e69a1d`.
No post-freeze production or test edits.

- [Source contract correction and retained parent failure](management-events-config-availability-repair-v1.md)
- [Early source manifest](evidence/management-events-core-v1/repair-candidate2-source.json)
- [Exact mirrored production diff](evidence/management-events-core-v1/repair-candidate2-server.diff.txt)
- [New raw93/all5 custody](evidence/management-events-core-v1/candidate2-custody.json)
- [Ordered actual executions and exact nodes](evidence/management-events-core-v1/candidate2-validation.json)

## Correction / contract

Only mirrored `management/server.py` changes package bytes from candidate1:
lazy canonical lookup **only** when a syntactically valid service filter is
requested. Unfiltered history/export and severity/time/cursor/limit selection
read the same bounded retained memory evidence with **zero configuration reads**.
No reset, synthetic event, operation, retry, writer, raw exception/config body,
new API shape or stored-state mutation.

Current canonical service filtering still requires one fresh snapshot. Unreadable
context returns fixed **503** `Management event service filter context unavailable.`
It does not silently return empty history, authorize an unknown/stale ID, echo a
label or claim filtering available. Malformed service selector400 precedes the
lookup; readable context retains all original unsafe/unknown-service400 rules.
Original authentication/origin/no-query/CSRF/session/cookie/cache/download
policies, fixed templates/redaction provenance, bounded page/cursor/loss/retention
and control/config result contracts remain unchanged.

## Actual ordered executions on the immutable fix

| Execution order | Outcome | Guard |
| --- | --- | --- |
| First source execution, unchanged original parent2 | 2 passed in8.00s | zero events |
| Own affected source core | 227 passed in22.66s | zero events |
| First installed execution, same unchanged parent2 | 2 passed in7.83s | zero events |
| Same affected installed core | 227 passed in21.72s | zero events |

All exit0; same existing aiohttp request-storage recommendation warning, no
suppression/minimum dependency change. Core227 preserves all205 original cases/
assertions/pass outcomes, plus22 explicitly new cases. External parent2 are
separate:229 unique across both populations, not458 unique source+installed.
No skip/xfail/deselection or predicate change. No separate broad112 baseline;
original shared-auth/control cases replay only within the affected existing core.

Both actual aiohttp routes: missing/corrupt/config-read-denied state, empty or
existing real rejected event, successful unfiltered/non-service filters, rejected
false-token/origin/query, fixed unavailable service context, malformed service
without lookup/echo, restored readable unknown-service rejection, exact lookup
counts, no append/read feedback/control actions, unchanged stored file bytes.
Denial patch affects only own config read, never auth or service approval.

## Immutable new artifact / custody

Source: `G:/NexusQualification/management-events-core-runtime/candidate2-source`

Installed: `G:/NexusQualification/management-events-core-runtime/candidate2-installed`

Wheel: `G:/NexusQualification/management-events-core-runtime/candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl`

Wheel SHA256:
`207c0bd074930c469d854251dd5f6915e5792b8ae3c14addf165a6de49bf0348`

Raw93-file package manifest SHA256:
`45e0e104bcd40a55b4935e88fb2f7f76af5ef936dc4b7746b6e3fe78ab3a6bd3`

Complete2,763-file raw Git source proof SHA256:
`182cf6c9f756932e7a9e8252dfa3e8b95f6715559757c5b7cacbd03a49622d76`

New raw archive explicitly used both LF flags; every Git blob and separate
prebuild copy checked before build. Materialization/first test command exceeded
foreground120s and completed once in background; no interruption/duplicate replay.
Offline no-dependency wheel/install in new paths, existing isolated build
environment, supported F: test Python. All2,763 original source files/paths,
all93 source/root/wheel/installed pairs and unchanged5 entrypoints match before/
after. Other92 package files—including events ring, A05, UI, runtime, strict
namespace, logger, configuration/control/history—remain candidate1-identical.
Each replay used an explicit fresh outside-source G: cache and
`PYTHONDONTWRITEBYTECODE=1`; no source extras, normalization or cleanup deletion.

## Historical truth / holds

Original ca232 parent **2FAIL/9.34s** and exact original predicate/test/log hashes
are retained, not rewritten into a passing history. Original producer205 source/
installed cohorts and manifests remain historical exact. Parent later introduced
its own pytest cache by omitting cache_dir, then moved only that owned cache to
`G:/NexusQualification/events-config-failure-observation-v1/source-cache-retained`.
Parent recovery and producer followup verify all2,756 original files/hashes and
no extras. This is an explicitly **recovered** snapshot, not untouched by parent.
No candidate1 source/artifact/build/install reused or overwritten for this fix;
no retained cache deleted.

Parent review before UI integration/functional extension. No full2534/2539/
1194/native114/browser/Docker/broader replay, push/main/release or A01/other-agent
work. Full D02/A07 UI and runtime-redacted event scope remains HOLD, as do actual
VPN/live/human/ordinary installation/native/G00/G17 and remote G16 assurance.
