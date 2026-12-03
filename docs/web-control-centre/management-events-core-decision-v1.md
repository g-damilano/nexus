# A07 management event core — decision before implementation

Owner `work/management-events-core-v1`, exact parent
`7ec1d787f461b6544750b001ac1c639f6335f762`. Destination and branch were absent;
fresh worktree created, no prior work overwritten. A05 frozen; no egress edits.
Parent reports Stage07 qualification and integrated full replay pending; no full
replay requested here. This is local-only backend capacity, not complete logs UI.

## Product / architecture decision (source-grounded)

Read AGENTS, goal/handoff, UX specification v0.2 advanced logs, Stage07 plan
§11/D02, audit A07, deployment specification, server protection and routes,
configuration/control, logger, diagnostics and diagnostic-history contracts.
`utilities/logger.py` accepts arbitrary messages/extra/exception objects and
installs console/file sinks. It is **not** a bounded redacted management event
API. `diagnostics.py` and `diagnostic_history.py` describe passive traffic samples
and protected persisted history, not operation logs. Reusing either as raw log
transport would break secrecy/scope. NO_CHANGE cannot deliver actual log history.

Selected: one manager-owned, process-memory ring, max512 fixed-schema operation
results. No global sink/framework/dependency, disk writer, file tail, runtime
controller, second configuration writer or loglevel/remote/CLI setting.
Instrument actual authenticated create/edit and plan/action boundaries only.
No page-click success, no health inference, no operation invoked by delivery/poll.
GET history and fixed JSON attachment export share one bounded selection rule;
GET/poll/export/auth rejects never append and cannot amplify history.

Preserve the existing blanket query-string rejection. Filters use explicit
`X-Nexus-Events-*` headers on fixed GET routes `/api/events` and
`/api/events/export`; no new GET auth/CSRF exemption, same protection middleware.
Unknown filter headers, duplicate headers, malformed/oversize values fail400
with fixed text and no reflected query/body. A07 UI can later bind this contract
after parent review; no frontend bytes now.

## Threat model / field contract to qualify

Sources include hostile bodies, exception text, aliases, unknown service IDs,
profiles, filenames, account/password fields and capability/session/CSRF tokens.
Never copy these into events. No raw logger records/stdout/stderr/files, shell,
config revision, IP, URL, traffic, error string or arbitrary serialization.
Kind/message/severity/outcome/action come only from closed enums/templates.
Status is the actual server response status. Runtime application needs explicit
result evidence; otherwise management-only/planned/rejected/failed/uncertain.
Canonical service identity can be included only from a successful canonical
store/control projection, with a strict short ASCII identifier check; unknown
or unsafe requested names become null, never request-value fallback.
Canonical service identity is already authorized configuration data, not a
general secret-bearing label field; private aliases/unknown IDs are not accepted.
No exception body is inspected to derive a message.

Each event has actual UTC completion timestamp, monotonic sequence and random
process-generation+sequence event ID (correlation only, not authorization).
Opaque generation/sequence cursors disclose eviction, old generation/restart
and delivery gaps explicitly. Retention is memory-only, no restart restore,
no empty-history=healthy inference. Page/export limits max128, bounded time,
severity/service filters; result metadata allowlisted. Delivery failures never
change the operation HTTP result or imply VPN failure/retry. Loss state must
remain visible independently of a successful event append.

Qualification: ring/gap/filter/cursor/restart bounds; actual aiohttp route and
middleware results; create/edit/plan/action integration with synthetic manager
and adapter outcomes, no replay/GET action; malicious canaries across inputs and
errors; origin/auth/CSRF/no-cache regression. Baseline on unchanged parent:
**112 passed in17.24s, exit0, guard events[]**, files
`test_management_server.py`, `test_management_service_control_http.py`.
Raw synthetic logs/state/cache remain on owned G: runtime; publish only safe
node outcomes and hashes, no secrets/state-content hashes/raw debug logs.

## Authority / gates / next

Five approved private local method copies rehashed against
`method-authority-recovery.md`; directive exact SHA256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Pinned directive §§1–14.4 recovered/read. Native authority is separate: originals
CALR_ROUTE/RVR and candidate INTERPRET/KICE custody retained; standalone methods
and native applicability remain held. Actual substitute is one-agent bounded
requirements/architecture/counterexample review, not independent/native execution.
No private source copied to this repo.

Early coherent source/tests/receipt commit after core results, before broad
regression. Append a new package population manifest; never rewrite old92/all5
qualification. Minimal offline wheel/install only after source contract stable.
No push/main index/merge/release; parent owns publication/integration.
G16 remote pending by instruction; G00/native/G17/full product/live/human/
ordinary installation remain held. Full D02/A07 remains HOLD until UI filters,
pause/resume/export and qualified runtime-redacted events exist.
