# Independent management-events viewer — requirements/oracles first

This is a NEW readonly frontend preparation. No UI author source, changing
worktree/progress/rationale, new artifact or prototype was inspected. No browser,
backend/API, native, Docker, evaluator test or product execution is performed.
Original goal/design/UXplanD02/auditA07 and previously reviewed core2 API
954098bcf491e68b70cab5493152608186e69a1d were read first. Exact public prerequisite
blobs and hashes are in prerequisites.json. Core contract evidence/rationale is
historical author material, NOT independent UI results or expected outcomes.

## Product/trust boundary

The task is an explicitly Advanced, authenticated **Management events** viewer.
It is NOT runtime/process/Python/raw traffic/host-file logs, continuous health,
durable audit/history, an installation result or full D02/A07 delivery.
512 process-memory records; default64/page maximum128. Backend read and export
are GET /api/events and GET /api/events/export with existing header-only session
auth and unchanged origin/Host/fetch-site/no-query/CSP/no-store policy. No new
privilege, query authentication, raw search API or reader-triggered writer/
control/probe. Technical disclosure is not an authorization grant.

Service/severity/time filtering uses only X-Nexus-Events-{Service,Severity,
Since,Until,Limit,Cursor}. Times are inclusive UTC with EXACT six fractional
digits; native local-time input must truly convert in a declared nonzero-offset
browser fixture, not append Z to local text or ship three-digit ISO fractions.
Source-bound declared input precision must be handled consistently. Empty bounds
are absent headers, not a widening invalid-string fallback. Severity is exact,
not minimum. A changed filter starts an appropriate initial memory-window read:
old cursors/results must never migrate silently into another filter/session.

Only canonical already-authorized safe service IDs are variable labels. No magic
semantic secret detector is claimed; private/unknown aliases/request values/
exceptions/profile/traffic/header/token/key data cannot be dumped. Safe structured
event IDs and bounded process cursor metadata are not auth capabilities, but
raw fixture identity values remain private in qualification evidence.

## Eight original task families /40 required boolean facts

`oracles.py` fixes V01–V08. These are user-task families, not claims of40 unique
independent behaviors or a new browser framework. Every fact is critical; its
subclauses are AND, never averages/exitcode/metadata-only success. Missing,
NOT_RUN/nonbool/false facts cannot qualify a family.

### V01 — opt in and understand what actually happened

Default normal Control/Status must not read events before explicit Advanced
opt-in. Native UI must show actual rows from authenticated core responses.
Primary positive history must include at least some actual HTTP save/edit/plan
result-derived events via existing canonical stores/control, not only injected
ring samples. Clearly label management-only/process-memory/capacity/page/loss
scope and avoid healthy/whole-runtime/durable claims. Inert specimen controls
or fake rows cannot satisfy the task. Advanced-off is a real exit/disclosure.

### V02 — narrow by service, severity and native local time

Use actual native input/select/keyboard paths and compare exact displayed record
IDs/membership to actual core data. Use a nonzero-offset timezone fixture so a
wrong local->UTC conversion fails; require exact UTC6 headers and no URL query/
body filters. Invalid ranges, stale/unrecognized service or unavailable context
must not become an unfiltered request or misleading empty view. Preserve useful
unfiltered diagnostics during config failure; service-context503 is a truthful
error, not permission to widen. No handcrafted DOM/projection eligibility model.

### V03 — search the bounded loaded scope honestly

Local search applies ONLY to its declared bounded loaded/reviewed records.
Demonstrate exact matches and no new API read/probe or global-history claim.
Search text may appear as the operator's native input value; it must not become
an event, export record, request header/body/query, error echo or log. Render
event text inertly. Clear/search changes preserve server-filter/cursor ownership.

### V04 — page, inspect loss, recover from empty/error/restart

Drive actual cursor pages, exact no-dup/no-omission memberships and finite buffer.
Core append/capacity/timestamp fixtures may add fixed synthetic ring inputs for
boundary cases; label these as source-bound synthetic core samples, never
substitute them for primary HTTP-operation-derived evidence. Eviction, generation
gap, append delivery failures, bounded retention and initial/empty scope remain
visible and truthful. No empty/failed read means healthy or no previous events.
Retained previous rows on error must be explicitly stale/current-scope. Clearing
unavailable results with an explicit current-scope error is permitted; a blank
success/no-history/healthy claim is not. No retry that widens filters.

Ordinary real owned server restart invalidates session, clears viewer state and
requires newly authorized initial-memory read. An impossible old cursor carried
into new-session private UI state must NOT be manufactured by setting private
generation/auth/draft fields. The unreachable extra-hardening branch can be
explicitly SOURCE_QUALIFIED with its actual preconditions; it is not an invented
executed positive task or a replacement for the real restart/auth path.

### V05 — pause, resume, refresh and leave without hidden work

Hold a real authenticated read at a fixture I/O boundary, then native Pause.
Visible rows and committed cursor must stay frozen after that pending response
arrives, until explicit Resume. No hidden advance/loss/duplicate caused by pause.
Resume/Refresh use only the current authorized filter/cursor scope; exact request
counts and any source-defined polling cadence must be bound BEFORE execution,
not chosen afterward to excuse extra calls. No uncontrolled retries/feedback.

Advanced-off, hidden viewer and genuinely document-hidden conditions must not
poll or launch probes/runtime. Use actual owned browser visibility/disclosure,
not defineProperty/document.hidden or manufactured events to fake the state.
If a required visibility branch cannot be exercised, report its hold—not PASS
from another branch. Obsolete responses/timers cannot revive an off/paused/stopped
task; an explicitly source-bound visible read cadence may handle transient read
errors without widening scope or invoking actions.
Read/export never invokes control, CAS/config/account/profile/history writers.

### V06 — review and export EXACT declared scope

Before export the UI must unambiguously declare the reviewed scope: filters,
bounded loaded/page/buffer selection, local-search inclusion/exclusion and
retention limits. Export must equal that exact declared reviewed row set/content
and safe metadata—not a later drifting page, silently different search scope,
all saved events or complete history. No mandated selector/format/file name or
backend-versus-local download mechanism is invented before candidate binding.
Actual authorized backend read/export behavior must be exercised; no credential
in URL or ambient cookie shortcut. A locally projected download must still
demonstrate its real authenticated core lineage, exact scope and auth races.

Export a readable fixed allowlist of known safe typed fields, never stringify
raw response objects, headers, errors or unknown future fields. Unknown-field/
secret canaries may be attached ONLY as labelled NEGATIVE additions at a real
fixture response boundary while retaining actual authenticated core rows; not
canned positive history or fake API controls. Inspect parsed file content and
native delivery in owned G download scope. No operator file picker/clipboard.
No raw search/body/error/header/auth/session/capability/credential/key/profile/
config/history fingerprint in output or public evidence.

### V07 — keep meaningful control while inspecting evidence

With viewer busy/polling/failing, native Control/Status navigation and valid
retained Stop remain usable. Use existing qualified synthetic adapter/process
fixtures honestly, no new readiness/admission model. Native Stop Cancel sends
one plan/no action; fresh plan+Confirm sends exactly one action for the exact
target, preserving peers/membership and dirty B/D. No background viewer can
weaken canonical control plan/action/CAS/recovery or shared ownership.

Carry affected A01 actions/reasons/scope grouping forward by exact source
comparison PLUS minimal actual shared-surface tasks, not inferring all newer
head correct or replaying210 cases. Preserve actual native keyboard names,
44px targets, focus/reading position, scroll and page overflow. Use canonical
tokens/components/mark/icons/hierarchy; no static board shipped as application.

Genuine200% is an affected-scope gate: half-width emulation is NOT zoom.
An exact-candidate parent combined Docker/genuine200 receipt may be cited only
as PARENT actual scope with artifact mapping, not as this review's independent
execution. If neither independent actual zoom nor qualified same-candidate
parent evidence exists, leave this fact/family pending; do not pad a PASS.
DOM/native task proof is NOT human usability, full accessibility or native method.

### V08 — late response ownership is NOT new session authority

Current-session401 clears authorized draft/events/secrets and timers and never
replays actions/reads invisibly. Genuine A200 accepted before logout but delivered
late cannot repopulate after logout or B login. Genuine A401 arriving after B
cannot revoke B; actual current B401 MUST still sign out. Demonstrate the branches
noncompensatorily using real auth/middleware responses, owned response delays and
actual logout/login/controlled PUBLIC synthetic fixture bootstrap where needed.

No private session table, csrf/generation/epoch/draft injection, forged JSON or
mocked readiness model. Test-client credential variables are not server auth
authority. Controls must reject both “sign out every late401” and “ignore all401”
implementations. No transient old-session export callback may deliver data after
the current authorization boundary. Authorized files already delivered before
logout cannot be retroactively revoked; don't invent that capability.

## Prerequisites, controls and disposition

Eight literal-only evaluator controls in test_oracles.py reject missing/false/
truthy/NOT_RUN/metadata-only success, UTC/scope widening, search/gap loss,
paused mutation/hidden polls/writers, raw export fields, unavailable Stop/draft/
fake zoom and each auth-race error. They implement NO product/browser model.
All eight are NOT_RUN, as are all eight task families/40 facts.

Selectors, event scheduling/read counts, candidate paths, browser adapters,
download format/field projection and actual viewport/zoom evidence remain
UNBOUND. Bind them to immutable candidate source before execution and freeze
verifiable adapter diffs/source cohorts; never rewrite these purposes based on
author decisions or partial results. Preserve first failures and all applicable
critical subclauses, not only exit code or labels. No current implementation
acceptance or method/private Kairos certification; no private source exported.

WAIT after this packet for an explicit immutable viewer candidate. No source/
author worktree/progress inspection, old core/native/GUI/full population replay,
production edit, new dependency/framework, commit/push/index, Docker/VPN/live/
operator browser/clipboard/profile/file picker/native action or polling.
Full D02/A07 runtime/process logs, human/install/live/native/Q/H/full-product
holds remain independent of any future Management events viewer PASS.
