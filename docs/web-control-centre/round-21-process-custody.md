# Round 21 — actual separate-process crash/restart custody

Receipt NEXUS-DEV-20261203-21. Parent:
`0a4f07fcfc379b0fe2c5dad8f8689706cc72f22e`. Feature branch only.

## Recovery, intent and bounded decision

Recovered AGENTS, handoff, goal, protected deployment/design/selection
specifications and round 20 source/publication. Local and authenticated remote
parent matched; intervening work is preserved. Fresh six-file baseline:
**191 passed**, zero offline guard events (`baseline.log`).

Pinned private directive SHA-256 remains
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`;
separate native recovery index:
`e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Private source stays outside public Git. Native authority remains incomplete;
bounded role-based experiments and independent executable review are substitutes,
not native-method certification or whole-product acceptance.

Explicit next request: qualify real separate-process crash/restart with private
state, no live VPN, retained failures and exact GitHub publication. Prior object/
listener restart and injected I/O failures do not satisfy this request. NO_CHANGE
would preserve an untested process boundary. A broad privileged deployment or
real routing exercise would require different authority. Selected exact owned
Python workers, instrumented persistence checkpoints, forced termination and
fresh-process reconstruction using the existing installed application.

Parent roles were sequential coordinator/product/architecture/developer/reviewer.
Independent reviewer owned separate tests and source snapshots. No separate
human/UX-agent acceptance is inferred. The process harness is reusable
qualification capacity, not another engine, supervisor or normal user CLI.

## Experiments and discovered defects

1. Initial launcher failed before executing a worker: Windows Popen audit data
   uses an optional executable and a command-line string. The adapter now sets
   the executable explicitly and compares exact Windows `list2cmdline` bytes;
   no general subprocess or network permission was added.
2. The next run correctly refused to treat a launcher PID as the worker PID.
   A separate tiny experiment proved the Windows venv launcher had different
   handle/executing PIDs, whereas the direct base interpreter matched.
   `launcher-pid-discovery.json` records both actual observations. Killing only
   the wrapper would not establish a Python-worker crash.
3. Workers now execute the direct same-version interpreter with `-P -S`, explicit
   canonical venv dependencies and installed Nexus. Module origins are checked.
   Every paused and normal worker result must match the launched process PID.
4. An early process attempt encountered source edits while later workers started.
   It is retained as `process-pre-freeze.json`, explicitly **not** exact-input
   qualification. The harness now copies its exact source to an owned immutable
   worker file, binds its SHA-256 and checks every worker checkpoint/result.
5. Frozen replay against the prior installed round-20 wheel reached **five
   actual forced terminations** and reproduced a real product failure at
   `repair_temporary`: after a scratch file was fsynced, termination left a valid
   backup unable to enter guided repair. The old safety hold preserved data but
   left normal operator recovery blocked. See `process-before.json` and the
   redacted synthetic `process-worker-before.log`; this is not dismissed as a
   fixture failure. Parent unit replay also retained **1 failed / 17 passed**.
6. Independent old-source replay retained **8 failed / 21 passed**, zero guard
   events. Correction passes all **29 unchanged independently authored tests**.
   Reviewer also required stronger incident assertions: restart must produce
   `coverage_lost` and no resolution timestamp, not merely “not open.”
   Corrected eight-file parent integration: **238 passed**, zero guard events.

Original production source and the exact frozen negative harness reconstruct
from reverse patches with declared hashes. Original unit test bytes also
reconstruct; guard expectations changed only to represent the real direct-worker
command, not to weaken recovery assertions. Initial fixture failures remain
separate from the qualified frozen product failure. Reviewer noted a then-stale
root mirror; final source/wheel/installed mirror checks are required, not inferred.

The first complete installed/frozen replay passed ten process cases across 47
workers, nine actual terminations, the existing regression/installed populations
and unchanged browser workflows. It remains under `pre-strengthening-*` and
`browser-pre-strengthening/`. Final acceptance additionally requires nonempty
incident data whenever seeded history survives. Global PID uniqueness was
removed as an invalid metric because an OS may reuse an exited PID; each fresh
launch/handle/handshake/result remains independently bound, with an instance
ordinal and worker/parent PID distinction. Final replay uses that strengthened
harness. These repeated populations are not clean convergence rounds.

## Bounded product correction

HistoryRecovery now permits at most one `.history-*` pending file **and at most
one canonical-shape** `.restore-[0-9a-f]{32}` scratch candidate in an explicit
restore preview. Naming is not proof of ownership or trusted contents. The same
private ordinary-file/read/byte limits, exact identities/hashes, session/config/
memory/epoch/installation binding and one-use review remain enforced.

Scratch bytes are **never adopted** as history, configuration or authority.
Preview counts all displaced files. Confirmation encrypts exact main, pending
observation and scratch bytes in the existing preserved-evidence archive before
atomic installation and explicit removal of those exact bound files. Existing
archive format/key purpose and three-slot/24 MiB limits remain unchanged.

Malformed names, multiple scratch candidates, links, unsafe or oversized data,
stale files and exhausted evidence capacity remain visible holds. Existing
unknown `.restore-interrupted` counterexamples pass unchanged. Compound repeated
crashes producing multiple abandoned candidates, worst-case maximum-size archive
capacity and unqualified evidence still require qualified custody; this is not
an unrestricted cleanup facility or automatic reset.

No HTTP/API/UI contract, normal operator flow, defaults, canonical key/identity/
configuration, routing policy, credential persistence or runtime authority is
changed. Existing guided repair now handles the bounded ordinary process-crash
case while retaining displaced evidence.

## Process qualification contract

`scripts/management_history_process.py` is standalone. Existing `safe_pytest.py`
is unchanged and still denies every application subprocess/network operation.
The new parent permits only the exact fixed worker command, direct executable,
isolated cwd and explicit sanitized environment. Workers deny all child launch,
DNS, sockets and network operations before application imports. Audit hooks are
defensive allowlists, **not an OS sandbox**. No listener or runtime factory starts.

Every run allocates new approved private-temp state and a random ownership marker.
Hooks are local to each test worker, after actual Management startup. A flushed
checkpoint handshake proves the boundary and actual PID; parent terminates that
owned process without its Python cleanup and requires a nonzero exit. Fresh
processes load real installed Management/history/crypto state under actual time.
No OS-service configuration, live profile, operator state or privileged helper.

Ten cases cover partial and complete pending snapshot writes, snapshot replacement,
preserved archive completion, restore scratch completion, history replacement,
pending-file removal, archive removal before directory sync, in-memory review
loss, and stale separate-process writer CAS. Nine are forced-termination cases;
the writer case releases a paused old writer after a distinct new process wrote.

Fresh-process assertions require unknown current availability, before-restart
samples, coverage-lost incidents without fabricated resolution, lock release,
lost review/session capabilities and unchanged canonical config/identity/key.
Guided recovery must complete, clear the bounded candidates only explicitly,
and authenticate a new archive whose main/pending digests match exact displaced
bytes. Archive removal changes only the selected local archive. Stale writer
CAS must leave the new writer's exact snapshot bytes intact.

Synthetic service bindings/terminal observations are injected at the diagnostic
boundary; there is no actual proxy request or live endpoint proof in this
process harness. Its private session-capability fixture checks fresh-process
in-memory revocation, not a new HTTP/login or browser qualification. Prior
installed HTTP/browser workflows are replayed separately for regression.

## Reproduction and gates

```text
python -P scripts/safe_pytest.py tests/test_history_process.py tests/test_history_process_review.py tests/test_diagnostic_history.py tests/test_diagnostic_history_review.py tests/test_history_recovery.py tests/test_history_recovery_review.py tests/test_archive_custody.py tests/test_archive_custody_review.py -o addopts= -q -ra --tb=short
python -P scripts/management_history_process.py --installed <isolated-wheel-install>
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
```

Retain the newly allocated private directory on failures. Only public synthetic
reports, hashes and redacted derivatives belong in Git; never copy its key,
bootstrap/session capabilities, state, raw logs or backups. Exact final
environment, populations and source/installed identities are recorded separately.

G01–G05 preserve the bounded request and canonical ownership; G06/G08/G09 require
actual separate-process plus integrated/installed/regression outcomes. G10
retains platform/harness and product failures without mixing their attribution.
G11 routes the scratch dead end into safe explicit preservation; G12 reuses
existing engine/schema/crypto and adds only demonstrated process capacity.
No UI redesign or new human usability acceptance; G07/G14 retain prior limits.
G16 requires exact source/index/readback and independent custody.

Windows TerminateProcess at instrumented Python file boundaries is **not power
loss, OS/kernel crash, Linux/POSIX/filesystem certification, complete normal
installation-to-service or live VPN acceptance**. Native G00/full G17,
high-traffic/maximum-size behavior, full accessibility/actual zoom and complete
product G13/G15 remain HOLD. No clean convergence count from repeated tests.
No release, deployment, host service activation, settings change or runtime merge
into main. Unrelated CI/probe/evidence/log work remains preserved and excluded.

## Final frozen execution

Frozen raw-Git tree: `71d87e1d62444535f0a4c12e73e68fad6e442866`.
All **201 manifest inputs**, **91 source/mirror/wheel/installed pairs** and
**eight unchanged static/bootstrap inputs** match exact bytes. Actual wheel
integrity, staging, verification and candidate selection PASS with `applied=False`;
this is not host installation.

Final actual process replay: **10 cases / 47 workers / 9 forced terminations**,
PASS, zero guard events, immutable worker hash and direct handle/PID checks.
Completion ordinals are not claimed as launch order or globally unique OS PIDs.
All bounded pending/scratch recovery cases finish durably and retain exact
authenticated displaced-byte digests. Fresh-process projections remain unknown
with before-restart history and unresolved coverage-lost incidents.
See `process-final.json`; no private keys, state, tokens or raw logs are included.

Full replay: **1866 passed, 1 failed, 5 skipped, 4 deselected**, zero guard events.
Sole retained Windows failure:
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
Explicit installed-wheel population: **38 files / 1193 passed**, zero guard
events, confirmed isolated installed imports. New cases: **18 parent + 29
independently authored**. Exact node IDs, package versions, source blobs/hashes,
wheel identity and file population are in `final-population.json` and
`final-package.json`.

Unchanged installed HTTP/browser regression: **15 scenarios / 18 responsive
captures / 36 PNGs**, zero overflow, unnamed controls, sub-44px targets, page
errors, blocked page requests or guard events. This regression does not imply a
browser/server running across the actual process kills: the process and browser
harnesses have explicitly different scopes. All seven UI assets and bootstrap
remain byte-identical to the parent; no new UI acceptance is inferred.

Next required frontier: actual Linux/filesystem/installation qualification and
compound-crash/maximum-capacity recovery, with explicit suitable environment and
permission checks before any host/infrastructure or live change. Do not replace
these with another mock and call it operational acceptance.
