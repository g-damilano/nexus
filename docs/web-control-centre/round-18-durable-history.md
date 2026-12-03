# Round 18 — bounded durable request/incident history

Receipt NEXUS-DEV-20261203-18. Parent:
`eac83897993c43f50f90fc05da8bac163f090589`. Feature branch only.

## Recovery and choice

Recovered AGENTS, handoff, goal, round 17 receipt/publication, deployment and
design requirements. Local and authenticated GitHub feature heads matched the
parent. Preserve intervening runtime work and unrelated local CI/probe/log work.
Pinned private directive SHA-256 and separate native recovery index matched
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`
and `e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Private sources stay private; native G00/full G17 remain held as in method
recovery. Actual substitute: bounded sequential product/architecture/UX/developer
roles plus an independent adversarial reviewer, not native certification.

Human directive: durable bounded history, explicit retention/restart gaps and
configuration-generation isolation, validated through authenticated diagnostics
without live VPN changes. NO_CHANGE loses history at management restart.
An external monitoring database/daemon would add unnecessary deployment/state
authority. Selected one private versioned snapshot in the canonical management
state, reusing protected file writes, OS locks, atomic replace, the runtime
observer and authenticated API. No new traffic, routing engine or user proof API.

Fresh baseline: **61 passed**, zero guard events (`baseline.log`).

## Implemented contracts

- Fixed private state child `diagnostic-history/history.json`. No request
  supplies a path, journal document or permission. Store initialization uses
  canonical instance identity; identity/key/configuration are not replaced.
  Management without a bound runtime can show retained historical evidence,
  never current availability.
- Schema 1 strictly allowlists fields, scalar types, bounds, instance identity,
  timestamps, event codes, generation hashes and process epochs. Reject duplicate
  keys, nonfinite values, unknown schemas/fields, excess size/count, foreign
  instances, clock rollback, linked/nonregular files and unsafe POSIX ownership/
  permissions. Read bounded descriptor bytes with identity checks.
- Maximum **128 services, 64 samples, 32 incidents and 16 gaps per service**,
  plus a **4 MiB serialized byte ceiling**. Counts are upper bounds, not a promise
  that every simultaneous maximum fits the byte budget; capacity refusal is
  disclosed rather than silently claiming persistence.
- **Seven-day eligibility** for samples/incidents/gaps. Prune on load, writes
  and authenticated projection; projection also attempts to retire expired disk
  bytes. No background VPN traffic or independent cleanup service. An offline/
  stopped application cannot physically erase bytes on a wall-clock deadline.
  Gaps alone do not keep removed-service identity alive indefinitely.
- File fsync, atomic replace and POSIX directory fsync; private per-operation OS
  lock plus raw-byte compare-and-swap prevents a stale writer overwriting newer
  history. A new app lifetime records a restart gap and fences the previous
  snapshot owner. No transaction lock is held across runtime/network execution.
- At most one application-created uncommitted snapshot may remain after an
  interruption. Existing `.history-*` files cause a visible write hold rather
  than accumulating more snapshots or deleting unknown prior work. Ordinary
  failed writes clean their newly allocated temporary files.
- Corrupt, unknown, missing-after-initialization, changed-writer or unsafe data
  is preserved. Never auto-reset it to an empty “healthy” history. Diagnostics
  remain accessible with `history_storage=unavailable`; new runtime observations
  may remain memory-only and do not falsely claim successful persistence.
  Automatic repair/adoption of unknown files is not implemented.
- Loaded samples are historical only. Open incidents become `coverage_lost`,
  not resolved. Monotonic freshness and live bindings are never restored from
  disk. A new request can establish new current evidence but cannot resolve an
  incident from the old process/generation.
- Generation hashes cover both source and redistribution-target intents,
  canonical configuration revisions, endpoint membership and profile evidence.
  Persisted process epochs distinguish restarts. Source/target/profile changes
  produce a generation gap; same ID/revision alone cannot adopt old availability.
- Current-generation labels require current intent/runtime binding. UI explicitly
  labels before-restart and prior-configuration samples, storage state, retention,
  truncated records and expandable coverage gaps, reusing existing components/
  tokens/icons. Saved history is not continuous uptime or proof of VPN routing.
- Only allowlisted metadata is persisted: no request IDs, bodies, URLs, headers,
  exception strings, credentials, keys, commands or raw profile data. Storage
  errors do not replace canonical dispatch results/exceptions or authorize
  activation. Private ACL/schema/instance checks are not tamper-proof signing
  against the same authorized OS user.

## Tests, interpretation corrections and replay

Initial parent replay: **89 passed, 1 failed**, zero guard events. The hardlink
fixture had placed its unrelated target as a linked root management file;
existing bootstrap correctly refused it before API dispatch. The corrected
fixture uses a separate private child directory, retaining the hardlink-rejection
assertion. Original test bytes reconstruct from `initial-fixture.reverse.patch`.
Corrected five-file replay: **91 passed**, zero guard events; later additions are
in the final explicit populations.

Independent reviewer supplied **34 cases** and found no material production
defect on its final tested hashes. An intermediate **77 passed / 1 failed**
combined replay assumed a second empty store could initialize an already
established directory after its snapshot was missing. Parent had added the
safer missing-snapshot fence; the obsolete test assumption was corrected, not
the production protection weakened. The final combined **79 passed** and
separate owned **34 passed**, zero guard events. Source/test reverse patches,
hashes and permitted decoded/path-redacted synthetic logs retain that discrepancy.
The JSON receipt states exact source hashes; later pending-file capacity checks
received bounded static review and the final parent/installed replay.

Tests exercise actual private files and atomic/CAS behavior, overlapping threaded
writers, unchanged canonical identity/key/configuration, interrupted writes,
malformed/oversized/foreign history, links, retention, restart gaps, new epochs,
source/target/profile generation isolation and authenticated history without an
adapter. Threaded contention is not multi-process power-loss qualification.

First full frozen regression exposed a real compatibility regression:
**144 failed, 1537 passed, 5 skipped, 4 deselected**, zero guard events.
The new constructor incorrectly required `.adapter` on trusted control factories
which had historically needed only the canonical store/control contract. This
caused 143 existing account/control-HTTP failures in addition to the retained
Windows failure. Correction restores nested optional lookup; no existing account/
control assertions or authorization checks were weakened. The affected five-file
replay then passed **212 tests**, zero guard events. The failed full population
and its **190 inputs** reconstruct exactly from the pinned reverse patch.
The same replay includes authenticated retention when every service has been
removed; expiration must not depend on a nonempty per-service projection loop.

```text
python -P scripts/safe_pytest.py tests/test_diagnostic_history.py tests/test_diagnostic_history_review.py tests/test_service_diagnostics.py tests/test_service_diagnostics_review.py tests/test_management_server.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m scripts.management_history_browser --installed <isolated-wheel-install> --browser <owned-Chromium>
```

With Python `-P`, supply the explicit repository import root for the harness.
Browser replay reuses the guarded installed diagnostics harness. It closes and
reopens an actual loopback HTTP server with fresh app/runtime-adapter/session
objects, using real private stored bytes. Admission/executor outcomes are
synthetic. Old sessions fail; re-login shows historical-only incidents, a new
sample does not resolve the old incident, configuration changes isolate
generations, and corrupt history is preserved/disclosed.
This is an application/server lifetime restart in one Python process, not a
process kill, OS reboot or power-loss experiment.

## Gate ceiling and next frontier

Final raw-Git frozen tree: `1877d1abd07ae322ee720e58156a6416d8725bb0`.
All **190 executable/deployment inputs** match frozen Git bytes; all **89 packaged
files** match wheel, isolated installation and root mirror without newline
conversion. Seven unaffected shell/style/brand/bootstrap inputs remain unchanged.

- Full guarded regression: **1681 passed, 1 failed, 5 skipped, 4 deselected**;
  selected population **1687**, zero guard events (`final-regression.log`).
  The sole failure remains Windows `test_probe_egress_identity_binds_interface`.
- Explicit **32-file installed-wheel replay: 1008 passed**, zero guard events
  and observed isolated imports (`final-installed.log`). The 53 new cases comprise
  **19 parent cases and 34 independent cases**; overlapping replays are not summed.
- The real built wheel passes integrity, staging, verification and candidate
  selection before the expensive replay; selection remains `applied=False`.
- Final installed Chromium: **7 scenarios / 12 viewport-state captures / 24 PNGs**,
  at 360×800, 768×1024 and 1440×900. Zero page errors, overflow, unnamed controls,
  sub-44px interactive targets, blocked page requests or guard events. Parent
  inspected mobile restart-gap and desktop corrupt-history-hold renders.
  `browser-final/report.json` identifies exact asset/screenshot hashes and the
  application/server restart scope, not process-kill or power-loss qualification.

See `final-population.json`, `final-package.json`, `real-wheel-validation.json`
and reconstruction manifests for exact input/environment/replay populations.
Prior failures and fixture-contract corrections remain versioned, not erased or
counted as clean convergence rounds.

G01–G05 trace to the human directive and contracts above. G06/G08/G09 use exact
test/installed populations, not an inference from file existence. G10 retains
negative fixtures and source versions. G07/G14 use actual installed renders,
with full accessibility/actual zoom separate. G11 learns that restart is a gap,
not an incident resolution. G12 reuses the small private-state and browser
capacities instead of creating a monitoring platform. G16 needs source/index
publication and exact readback. Native G00, full G17, platform power-loss/security,
normal-user installation, G13 whole-product delivery and G15 sufficiency remain
HOLD.

No real VPN/network probe, privileged helper, host service activation, actual
deployment/release, settings change or runtime merge into main. Real Linux
ownership/FIFO/directory-fsync, process-kill/power-loss durability, high-traffic
snapshot-write performance, user-guided backup/repair and complete operational
install-to-browser-to-service qualification remain required. Synchronous bounded
snapshot I/O is not a throughput acceptance claim. Existing credential, routing,
qualification and shared-tunnel authority remain unchanged.
