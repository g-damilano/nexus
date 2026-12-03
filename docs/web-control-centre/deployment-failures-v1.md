# Docker deployment failures v1 — safety passes, diagnostics held

Date: 2026-12-03. Owner branch `work/docker-deployment-failures-v1`.
Base `2745eeb5b0cb149206b4197d05cf77e202639eca`; clean at recovery.
This is independent **Docker qualification**, not independent UX review.
No push, index/register change, release, deployment or production-code change.

## Authority, scope and selection

Recovered AGENTS, handoff, goal, deployment specification, stage-01 integration
and publication, round-23 Docker/raw-Git/Linux-fixture receipts and method recovery.
The original handoff baseline is historical; all intervening work is preserved.
Original dirty F: checkout and coordinator integration were not edited.

The private pinned v0.3 directive was read and SHA-256 checked:
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Separately checked the four recovered native/candidate source hashes against
[method authority recovery](method-authority-recovery.md), with the same limits.
The private resume directory contains the sources, not a new recovery receipt;
the branch-local recovery receipt supplies the authority limits. Actual method:
bounded source-grounded experiments, single-agent counterexample review and
artifact replay. No native-method certification, full-history recovery,
independent-agent review, ten-round convergence or human acceptance claim.

The deployment specification sections 3–6 require safe failure and recoverable
state, not merely successful boot. NO_CHANGE repeated happy paths would not
resolve mount/port/root uncertainties. Selected: a small expert harness using
the existing Docker wrapper/storage preflight and canonical HTTP. Rejected:
installer redesign or production repair without coordinator review.
No UI, server, auth, bootstrap, engine, defaults or schema was changed.

## Exact artifact and environment

Reused local image, with `--pull=never`; no pull/build/test-image:
`sha256:12197b8ac37758472e5fd283077aa534f451c1d302a5ff3f86263e9076110aaa`.
Raw-LF package producer `c74c543ee9200582b2ff2d1b6a5c1245f13f3a55`.
Fresh actual installed readback matched **all 92 package files**, installed
site-packages import and UID 10001. All 92 expected raw source files also match
current base Git bytes and their root mirrors. The package is unchanged.

Host supported Python **3.12.10**, pytest **9.2.0**; Docker client/server
**29.10.1**, server Linux/amd64, explicit `desktop-linux` local named pipe.
Exact host/kernel/image metadata, commands and failures remain private on G:.
Every workload ran the existing `storage_preflight` first; it checked actual
Docker WSL/data location on G: and absence of a default-C Docker data VHD.
No engine/storage/context switch, prune, other VM/WSL/Podman or global config
change. Process-local LOCALAPPDATA/TEMP/TMP and all application/test state use G:.
Git uses command-local `safe.directory`; no global Git changes.
The audit guard is defensive Python instrumentation, **not an OS sandbox**.

## Actual failure experiments

Final frozen-harness run: private `failures-b768cfc9ba8d`.
The preceding complete held run and every failed attempt are also retained.
The public [actual results](evidence/deployment-failures-v1/actual-results.json)
contain only allowlisted checks, source hashes, versions and lifecycle counts,
not tokens, raw config/profiles/keys, private-state hashes or host inventories.

| Case | Observation | Scope result |
|---|---|---|
| New persistent instance | Nonroot, read-only root, cap-drop ALL, no-new-privileges, no TUN/socket/OpenVPN; actual protected login, synthetic profile import and tiny desired service via canonical HTTP; `runtime_applied=false` | PASS scoped |
| Occupied loopback 18769 | Second labelled container, distinct fresh volume, real daemon exit 125: exact `Bind for 127.0.0.1:18769 failed: port is already allocated`; Docker left a non-running created object | PASS; no false ready |
| Primary isolation during collision | Same primary container ID, live authenticated config unchanged, unauthenticated API still 401, private identity/key/config/profile fingerprints unchanged | PASS |
| Preserved state mounted read-only, UID 10001 | Container exits 1; no ready marker; import-time logger raises `OSError`, errno 30, read-only filesystem | Safety PASS; actionable startup diagnosis HOLD (F01) |
| Failed read-only attempt | Protected identity/key/config/profile plus unconsumed bootstrap-token/auth bytes unchanged, verified through nonroot read-only owned inspection containers | PASS |
| Restore correct read-write mount | Same primary container ID; new protected first-access login works, unauthenticated API still 401, saved service/revision and identity/key/profile hashes preserved | PASS; expected new startup token is not mislabelled loss |
| Explicit root, default image working directory | Container exits 1 in import-time logger with `PermissionError`, errno 13, **before** the intended non-root guard; fresh volume tree remains empty | Intended guard diagnostic FAIL/HOLD (F02), not a guard pass |
| Discriminating extra case: root, `/tmp` workdir | Same image, root, no network/publication, no capabilities; actual guard rejects with `Container transport requires a non-root Docker Linux container.`; protected state remains uninitialized | PASS scoped; does not repair/qualify default startup |

No VPN activation or runtime action was requested. Synthetic desired service
port 19081 was never host-published. Bridge egress is not network-isolation proof.
The primary alone published host `127.0.0.1:18769` to container 8766; inspectors
and root guard cases used network none. Other previews 18765–18768 were untouched.

### Originating-layer proposals, not implemented repairs

F01/F02 share the import chain: installed `nexus-management` entry point imports
`nexus.management.server`, then profile inventory/utilities logger; its
module-level logger opens state-directory files before the explicit container
guard/bootstrap checks. Read-only startup exposes a traceback rather than a
bounded operator recovery message. Root startup masks the explicit guard with
the logger's permission exception. The extra `/tmp` case isolates this cause.

Return to bootstrap/entry-point owner: review a minimal startup ordering boundary
that validates container mode and persistent state before importing modules with
file-logging side effects; map mount/permission failure to concise, safe recovery
guidance. Do not weaken permissions, allow root, rotate missing keys, silently
redirect state or change production here. Preserve canonical entry-point,
native/legacy behavior, auth and mirror equality. Review first; then add
entry-point-level regression tests and replay these same installed cases.
F01 is an operator-diagnostic gap, not lost data. F02 is a failed diagnostic
requirement, not evidence that root obtained management access.

## Harness changes, negatives and tests

Added `scripts/management_container_failure_qualify.py` and pure offline tests.
Resource checks bind exact name, ID presence, session label, image and persistent
mount type/name/destination/RW. Cleanup stops only verified exact owned IDs,
rechecks the same stopped identity, and never removes a volume. Failed/unknown
startup cannot be labelled ready because a different primary answers HTTP.
Negative controls include running/absent candidates, success exit, wrong reason,
both native/container ready banners, wrong host/port bind failure, altered
identity/label/image/mount and unknown/unowned cleanup. Positive controls ensure
rejection-only evaluators cannot masquerade as useful oracles.

The existing wrapper had a tooling defect: this Docker version returns lowercase
`error: no such object`. Its optional inspection only recognized title-case
absence. Narrow correction: casefold that existing comparison. Added two
counterexamples; daemon/engine failure still raises and cleanup remains unknown.
No audit-guard change.

Retained failures, in execution order:
1. Container/volume alias in the initial harness: generic Docker inspect found
   its same-named volume. No application container started. Kind-qualified names
   and a pure counterexample correct the harness.
2. Lowercase missing-object message: wrapper failed closed before startup;
   fixed only as above.
3. Harness incorrectly decoded plain-text HTTP 401 as JSON. Primary was stopped;
   canonical response handling was restored, with a pure test.
4. Root case initially reused the occupied primary publication, so the daemon
   bind failure masked application startup. Separate root networking/publication
   fixes the experiment, not the product.
5. Original root-reason oracle then failed on the actual logger permission error.
   Kept as F02; not weakened into a guard pass.
6. Complete run retained both F01/F02 with all safety/recovery checks.
7. Final exact-bind oracle additionally rejects unrelated port failures; replayed
   the frozen final harness. Still **HOLD_PRODUCT_DIAGNOSTICS**, exit 1.

| Actual test population | Result |
|---|---|
| Baseline full `tests` at base (before edits), supported source launcher | **1972 passed, 1 failed, 5 skipped, 4 deselected**, 112.41s |
| Pre-workload initial eight-module scope | **98 passed, 1 skipped**, 4.28s |
| Final frozen eight-module scope | **109 passed, 1 skipped**, 6.17s |
| Exact raw-index eight-module scope, separate raw-LF G: materialization | **109 passed, 1 skipped** |
| Final frozen complete `tests` population | **2008 passed, 1 failed, 5 skipped, 4 deselected**, 103.18s |

Every run above reports zero guard blocked events. The sole full-suite failure
remains `test_connection_executor.py::test_probe_egress_identity_binds_interface`,
with its original assertion. Final adds **36 cases** (34 new harness cases and
two wrapper cases); no original test, skip or deselection was removed/weakened.
Final full population: **2018 collected, 2014 selected**. Scope: 110 selected.
The Windows POSIX-mode test is the single scope skip. Raw baseline stdout,
intermediate test runs and commands remain private; the baseline quiet run does
not contain per-case outcome lines. Final exact selected node IDs/outcomes and
raw-log hashes are published in the adjacent `*-population.json` files.
One intermediate full run collected before the last five oracle cases were
added; it is retained privately and is **not** final-artifact qualification.

## Lifecycle, replay and holds

Seven attempts created **53 labelled containers, 21 fresh labelled volumes and
seven labelled bridges**. Exact resource-by-resource readback confirmed every
owned container stopped/non-running, all volume and network labels intact.
Failed-created objects, state and evidence are deliberately retained; **nothing
was broadly removed**. No keep-running preview remains on 18769. Cleanup did not
stop/remove a primary while cleaning a failed secondary; final lab teardown
stopped only its own primary. Resources and private credentials are discoverable
only through each private run's `resources-private.json`.

Replay (expert qualification, not ordinary installation):

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -P scripts/safe_pytest.py tests -o addopts= -v -ra --tb=short
F:/GitHub/nexus/.venv/Scripts/python.exe -P scripts/management_container_failure_qualify.py --docker "C:/Program Files/Docker/Docker/resources/bin/docker.exe" --context desktop-linux --image sha256:12197b8ac37758472e5fd283077aa534f451c1d302a5ff3f86263e9076110aaa --source G:/NexusQualification/docker-deployment-failures-v1 --workspace G:/NexusQualification/NEW_PRIVATE_G_CHILD --port 18769
```

Set child-only LOCALAPPDATA/TEMP/TMP to new G: directories; precreate
`LOCALAPPDATA/Temp/opencode`. Set `PYTHONDONTWRITEBYTECODE=1`.
Inspect source/tests first. Use a new private workspace and explicitly checked
unused authorized loopback port. Do not start Docker or alter storage to satisfy
a failed preflight. Real Docker lab execution is separate from guarded pytest.
Final harness intentionally exits nonzero when diagnostic findings remain.
Private raw evidence: `G:/NexusQualification/docker-failures-private-v1`.
Final working source hashes are recorded separately from staged raw-Git custody
in [source custody](evidence/deployment-failures-v1/source-custody.json).
The new harness/test bytes equal their raw index; the existing wrapper, launcher
and wrapper tests have verified CRLF/LF-only working/index differences. The
raw-index scoped replay explicitly checks all five raw file hashes and replays
the 110-case population. Actual Docker runs and full Windows regression used
the recorded working dependency bytes; do not call those differing dependency
artifacts byte-identical. The Docker application's 92 installed bytes remain
exact raw-LF producer bytes throughout. No raw-index full Windows rerun claimed.

**Gates:** bounded safety/integration/counterexample evidence supports only the
named cases; startup-diagnostic requirements remain HOLD/FAIL, not compensated
by persistence passes. G00 native authority, G13 ordinary install-to-service,
G14 full user access, G15 product sufficiency and full G17 remain HOLD.
G16 remote publication/index/readback is pending coordinator review: this branch
is local-only by instruction. No push or default-branch edit was attempted.
No independent UX or human acceptance claim.

Ranked next frontier: (1) originating-layer F01/F02 startup diagnostic review and
minimal authorized repair, (2) replay failure/recovery against the reviewed
installed artifact, (3) separately qualify wrong/missing mount and ordinary
installer preflight without claiming unspecified anonymous-volume loss,
(4) clean-host Linux/native and upgrade/rollback/uninstall under separate scope.
Live routing and release remain separately unauthorized.
