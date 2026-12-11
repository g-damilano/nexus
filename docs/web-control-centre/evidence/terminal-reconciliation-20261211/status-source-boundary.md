# ND-08 canonical observation boundary — 2026-12-11

Returned deployment EXPLORE assessment at `e3819d4f`. Exact Git objects only;
no tests, writes, probes, workers, network, credentials or runtime actions.
Shared server work remains sequenced after validator release.

## Authority and available observations

DEPLOYMENT-SPECIFICATION.md:81–85,115 requires login-free bounded read-only
sanitized evidence, timestamps/freshness/incidents and canonical reuse. Missing
or stale data cannot be green; private traffic/configuration must stay private.

server.py:404–423 currently supplies management operational, routing unavailable
and dns_configured=False. status_projection.py:79–92,128–172 evaluates supplied
classifications, not timestamp/age/incidents; unknown DNS configuration cannot
be distinguished from false. Frozen route expectations at
tests/test_management_status_route.py:112–173 need explicit contract delta,
not weakened assertions.

Paths below relative to src/nexus/management:

| Source | Facts | Ceiling/effect |
|---|---|---|
| diagnostics.py:116–174 | Validated passive completion, config/member/profile/controller/epoch binding | Requests only, not independent DNS/listener/VPN health |
| diagnostics.py:176–220 | observed_at/availability/fixed kind/revisions/incidents | Private service-specific data, no continuous uptime |
| diagnostics.py:223–281 | Current intent/binding, monotonic age, TTL60, finite clocks | Snapshot can mutate invalidation/incidents/prune/persist |
| runtime_adapter.py:18–44 | Live/dry-run/unverified observer scope | Mode alone not successful request |
| service_control.py:108–159 | Lifecycle/admission/binding/time | availability unknown, lifecycle_only coverage |
| diagnostic_history.py:88–143,160–174 | Instance-bound bounded validated history | saved_at is persistence, not observation; load locks/may apply permissions |
| diagnostics.py:45–75 | Restore loses live binding/tick, marks coverage lost | Recent wall time cannot revive historical green |

Semantic authorities: round-17-runtime-diagnostics.md:38–77 and
round-18-durable-history.md:30–77. TTL60 and seven-day historical retention are
different policies; reuse them, do not invent a new threshold.

## Unsafe direct reuse

Do not call manager.service_status()/existing diagnostics.snapshot() unchanged
from public status. server.py:185–228 and diagnostics.py:223–225,271–278 can
retain/prune/persist/invalidate or mark coverage_lost. History loading may lock/
alter permissions. ConfigurationStore.snapshot() can alter process-local identity
trust; profile-fingerprint currentness checks have dependencies, not mere bool
copies. Removing checks to look pure would not establish valid currentness.

Time semantics: observed_at is event time, current age is canonical monotonic
age with binding/finite-clock rules. Missing sample has absent time/age.
Response time/HTTP200/config revision/file mtime/history saved_at cannot refresh
routing observations. Restored history is non-current.

## Privacy boundary

Permissible: fixed coarse component names/status/evidence kinds, last-observation/
freshness and bounded fixed-vocabulary current/previous incident state.
Never serialize private DTOs wholesale. Exclude service/endpoint IDs, addresses,
ports/regions/profiles, revisions, generations/epochs/sequences/incident IDs,
controller identities, fingerprints, free text/exceptions/raw history, documents,
credentials, paths and storage metadata. Public sample arrays, per-service counts
and detailed incident timestamp series are not authorized by private availability.

## Supported prerequisite slice, not complete public health wiring

Canonical defensive non-mutating observation view in diagnostics.py/mirror:
reuse one currentness evaluator; explicit trusted currentness inputs; defensive
copies; no observer/control/probe/timer/store load/save/retention deletion or
incident mutation. In-memory retention filtering may omit expired history without
deleting it. Authenticated snapshot preserves existing effects/results. If exact
current attribution needs an effectful missing dependency, return unknown rather
than unchecked cached trust.

Oracles: records/incidents/invalidation/sequence/files unchanged; no store/observer/
runtime calls; no records/adapter unknown with absent time; restored/foreign/
changed membership/profile/controller non-current; TTL/negative/nonfinite/wall
rollback handling; sample time stable on repeat reads; no invented incident
resolution; matched authenticated behavior unchanged; dependency failure fixed
unknown without disclosure. This prerequisite is missing source capability,
not an actual-host HOLD, but alone does not deliver public status.

## Six contract questions before complete `/status`

1. Passive source/redistribution event attribution: coarse request path versus
   independent ingress/egress; cannot prove DNS/every component.
2. Conservative multi-service aggregation; neither latest-wins nor any-success
   green is recovered authority.
3. Last-request available/degraded versus operational/confirmed outage vocabulary.
4. Unknown DNS evidence/configuration versus observed false/unconfigured.
5. Bounded public incident choice/privacy without per-service traffic chronology.
6. Pure exact current saved-intent input without mutating identity trust or
   skipping profile/currentness validation.

Queue safe canonical access contract after owning source/reviewer release.
Do not treat six unresolved decisions as approved green/history wiring, a second
responder/control plane or independent-monitor/uptime qualification.
