# A07 early functional backend candidate — immutable handoff

**LOCAL_ONLY; backend core PASS_SCOPED, parent review pending.**
Application/source commit `ca232ca3b3ac746d3326d710ff2cffcd95047755`,
parent `7ec1d787f461b6544750b001ac1c639f6335f762`,
owner `work/management-events-core-v1`.
Source/tests/decision/contract and actual core evidence were committed before
packaging or any broad regression. No production change after that freeze.

- [Source-grounded decision](management-events-core-decision-v1.md)
- [Plain API/field/retention/redaction contract](management-events-core-contract-v1.md)
- [Exact baseline/core populations](evidence/management-events-core-v1/core-validation.json)
- [New93-file manifest/custody](evidence/management-events-core-v1/candidate1-custody.json)
- [Exact installed replay/artifact evidence](evidence/management-events-core-v1/artifact-validation.json)

## Actual functional capacity

Authenticated fixed GET history and bounded JSON attachment export, same original
protection middleware/query rejection, explicit strictly bounded service/severity/
UTC-time/cursor/limit headers. A512-event process-memory ring records fixed
create/edit and control plan/action **actual server results**. Successful save is
desired-only; allowed plan is not applied; action requires explicit canonical live
result evidence, otherwise uncertain/rejected/failed. No runtime/health inference.
Cancellation is uncertain with no invented HTTP status. Append failure cannot
change HTTP outcome or retry the operation; loss is disclosed separately.

Opaque process-generation/sequence cursors, eviction and restart loss indicators,
fixed retention/scope and page bounds. No raw logger/file/process/traffic tail,
arbitrary body/error text, profile/filename/account input, capability or session
identifier. GET/poll/export/auth rejects do not append or invoke runtime control.
Canonical safe service identity is the only non-template label; unknown/unsafe
names are null. No configuration writer/controller/logger/sink/framework added.

This core is not an Advanced logs UI, general runtime logging, persistent audit
trail or VPN-health observation. Existing control/config/account/history/
namespace/routing/credential/default/error-response policies remain unchanged.
No frontend/app.js/assets change or unavailable-logs UI claim is removed.

## Actual source and installed qualification

- Unchanged parent baseline: **112 passed in17.24s**, exit0, guard events[].
- Source final: **205 passed in28.50s**, exit0, guard events[].
- Frozen installed: **205 passed in23.68s**, exit0, guard events[].
- The205 are93 new tests plus the original112 protection/control cases. Source
  and installed populations match exactly, not410 unique cases.
- Preliminary191/201 passing cohorts retained independently; no failing test
  erased, skip/xfail added or old assertion weakened.
- One aiohttp request-storage recommendation warning remains in source/installed,
  without payload; no warning suppression or dependency/API upgrade.
- First metadata receipt generation stopped on absent setuptools metadata in F:
  test interpreter. No result was lost or dependency installed. Existing isolated
  G: build environment reused; versions/commands recorded.

Actual aiohttp parser, middleware and routes execute in process without a
listening socket; actual ConfigurationStore create/edit and ManagedServiceControl
allowed/denied/failed action results use synthetic profiles/adapters/proof claims.
No host binding, network, process/VPN or live qualification. Retention/filter/
malformed/cursor/restart/export/canary/auth/CSRF/no-feedback/no-replay cases and
read/export file-byte preservation are in the exact populations.

## Immutable artifact

Canonical source:
`G:/NexusQualification/management-events-core-runtime/candidate1-source`

Installed:
`G:/NexusQualification/management-events-core-runtime/candidate1-installed`

Wheel:
`G:/NexusQualification/management-events-core-runtime/candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl`

Wheel SHA256:
`f0d1dff315d0db78ea3eae8081957c0575d1c7df3d5a2838a7890f589565e99d`

New93-file raw package manifest SHA256:
`c6b77a416b9e172347f0677a453cd08b36e0273ddebab3f538107dacee08042c`

Complete2,756-file source Git-blob proof SHA256:
`ad4283f15b51c582bfe8cd4b0a50a847ffea7328a6b80af1eb54a9ffe7d45a17`

Archive explicitly used **both** `core.autocrlf=false` and `core.eol=lf`.
Each file's exact raw Git blob identity was checked before build from a separate
disposable equal-byte copy. Wheel/install used offline no-dependency operations;
no global settings/dependencies. All2,756 raw source files and exact file
population, all93 source/root/wheel/installed files and unchanged5 console entries
match before/after installed replay. Cache was outside frozen source from the
start. No source normalization, cache deletion or relaxed custody comparison.
Existing92/all5 qualifications/manifests were not rewritten.

Only `management/server.py` changes among old92 files; new
`management/events.py` is paired. The91 other files—including A05 executor/
runtime, strict namespace/control/config/history/logger and seven UI assets—are
parent raw Git-identical. Working source/root pairs remain binary equal.

Recheck with `scripts/management_events_custody.py --runtime RUNTIME --root ROOT`.
Replay with supported F: Python and
`scripts/management_events_installed_core.py --source SOURCE --installed INSTALLED --runtime RUNTIME`;
set the same G:-owned environment from core evidence, including
`PYTHONDONTWRITEBYTECODE=1`. Existing safe launcher/import guard/child cleanup are
unchanged; no general host loopback allowance. External synthetic logs/proof
retain exact hashes and approved G: paths; no raw debug logs/state/tokens/private
method source are published.

## Parent review / unknowns / holds

1. Review this fixed-header/fixed-route contract before UI integration. Query
   filter alternatives were rejected to preserve existing blanket URL-query policy.
2. Safe canonical service IDs are already authorized configuration data, not
   generic arbitrary labels. A secret intentionally chosen as an otherwise valid
   canonical service name cannot be detected semantically; unknown/private aliases
   and unsafe legacy names are omitted/tested. Do not promise universal semantic
   secret detection or broaden templates to raw error messages.
3. Filters are current-service scoped. Removed/unsafe service IDs are not accepted
   as filters; retained events may still appear in unfiltered bounded history.
   No disk/history restore or sustained source coverage is claimed.
4. Parent owns independent review, any requested correction, broader affected
   regression/integration/publication and default-branch index. No source-owner/
   main push, merge, release or remote readback performed by this producer.
5. Full **D02/A07 HOLD** until filter/search/pause/resume/export UI and qualified
   redacted runtime events exist. No frontend change until contract review.
   No full2539/old1194/native114/browser/Docker replay here; parent integrated
   full replay remains separate and untouched.
6. Actual VPN/live/human/ordinary installation/native G00/G17/full product and
   remote G16 assurance remain held. This is sequential single-agent producer
   implementation/counterexample review, not independent/native certification.

Ranked next: parent review of exact core, bounded correction only if findings;
then API-to-UI/runtime-source expansion under separate qualification. Do not
reinterpret this event ring as completed Advanced logs or fabricate continuous
stream/health. No A05 source change without parent finding.
