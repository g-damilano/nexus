# Binding only — original18/72 and9 controls unchanged

Candidate954098bc / handoffefff91 / wheel207c0bd, raw2763/all93/all5.
`oracles.py` and `test_oracles.py` are exact originals, not revised expectations.
`test_core.py` is new actual-request extraction, not a new event API/model.

GET /api/events and /api/events/export; header filters X-Nexus-Events-*
(limit/cursor/service/severity/since/until). Source-bound128-page/512-ring,
inclusive microsecond UTC times. No new POST query/export capability is invented:
E04 probes inherited protection of unsupported POST before405, verifies real
matching GET and existing logout CSRF positive boundary. GET no-Origin retains
existing policy. The fixed service-filter503 during unavailable configuration is
not permission to block unfiltered history/export (E13).

Original real-byte Requests helper is copied byte-for-byte. Duplicate-header
case and absent-Origin GET use actual aiohttp make_mocked_request directly,
because a Python dict cannot represent duplicate keys/absent default headers.
No Request.json mocks, projected events or listener sockets.

Only inventory I/O returns a fixed synthetic member/status metadata list: no
profiles/credentials/traffic/host inputs. Actual canonical configuration create/
edit, real ManagedServiceControl without runtime binding, actual middleware
denials/plans, event producers, timestamps, filtering and output are used.
E01 proves saved/edit/blocked/rejected results, never live/applied success.
E18 alone uses the explicitly original StubControl for exact response/argument
routing, not lifecycle/admission evidence.

The supported ManagementEvents(clock=...) constructor receives a synthetic
clock in the fixture; the core class, policies, append and page are original.
Core-only filter/eviction cases append actual fixed-catalogue records through
the trusted core ingress, not fabricated response rows. Service labels used
there are the already truly configured synthetic IDs. E10/12 separately probe
actual HTTP provenance for unconfigured aliases and legitimate tokenlike ID.

Event GET handlers/page have no awaited reader seam. E17 exercises actual
completed export whose response the caller discards and a subsequent exact read;
it does NOT claim mid-stream cancellation, a server cancel API, live UI pause/
resume or cancellation of a mutating operation. The original purpose explicitly
permits this synchronous completion/delivery-loss branch.

Every fixture is a new owned tmp state from prepare_state. Local snapshot reads
inspect only the own middleware closure/core; no private approval/session/
projection/draft values are written. Expiry uses the original test's local
time.time patch, not session-table edits. Configuration failure is an actual
owned file corruption, never a manufactured page; original raw state not public.

Tests serialize only fact booleans and response-status/count aggregates to own
output/E*.json. Raw generations/sessions/config/key/instance/history hashes and
responses never enter public evidence. All source/script/parser failures remain
with first versions and zero-execution classifications.

Source-native offline review only, not an installed process or delivered UI.
Exact installed/wheel bytes are custody-bound. No A01 merge, runtime-success/
positive live admission proof, full D02/A07, human/native/ordinary-install/live/
whole-product closure. No replay of parent227/229 or known-ca232 failure;
that disclosed parent counterexample is historical, not a preblind finding.
