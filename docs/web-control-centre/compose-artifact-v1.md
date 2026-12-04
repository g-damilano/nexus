# DEP-B — source-free Compose candidate

Owner `work/compose-artifact-v1`, exact parent
`c542e1443e19a7895eca1468b156312ff0ee39d8`. Local-only; coordinator owns
integration, publication/readback and README-only discovery. No runtime merge.

## Frozen unit contract (before implementation)

Outcome: generate one version-pinned, source-free Windows/PowerShell5.1 bundle
for the existing local Linux/amd64 Docker Desktop engine; run its ordinary
bootstrap entry through fresh named state to protected browser management.
This is not Docker installation, a GUI installer or a released distribution.

Boundary: generator, thin Compose entry, tests, this receipt. Reuse unchanged
`Start-NexusManagementCandidate.ps1` storage/ownership/security/health/cleanup
functions. Keep expert Compose and all application/mirror/auth/defaults intact.
Consumer needs existing Docker/Compose, not checkout/Python/manual JSON/Docker argv.
Compose substitutes only stopped container creation; original ownership-checked
volume/network creation, start, health and failure-stop remain single-writer.

Immutable inputs: current UI-X wheel SHA256
`19d8ad49f6133366844806b8ddc9f8299e27203a7244a781ad714c770deff952`,
`evidence/ui-x-installed-v1/artifact.json` (93 package files, five registrations,
seven served assets), verified available local base
`sha256:12197b8ac37758472e5fd283077aa534f451c1d302a5ff3f86263e9076110aaa`.
One offline derivative build only; no wheel rebuild, pull or registry promise.

Preserve: explicit consent, exact local immutable image, labelled fresh named RW
state at `/var/lib/nexus`, stopped binding before start, UID10001, readonly root,
cap-drop ALL/no-new-privileges, bounded resources, loopback-only management,
no TUN/OpenVPN/socket/proxy publication. Refuse existing resources/evidence,
missing/mismatched bundle/prerequisite/state/port/ownership; no adoption, retries
of state changes, reset/recreate/deletion or key rotation. Retain all resources.
No new protected token handoff: canonical private file/in-memory lab login only.

Oracles: pure positive/negative bundle contracts; existing directly reused
contracts baseline; exact installed93/entry5/current served7; one actual bundle
entry from outside checkout -> stopped exact binding -> health200/API401 ->
token-free login page -> canonical private-file browser login -> empty config.
No VPN/start/actions. A critical safety/tool/permission/product failure stops
the actual suffix, preserving facts and NOT_RUN. Routine test fixture/locator
corrections only are preauthorised; contract changes require parent review.

NO_CHANGE: checkout-built Compose remains unavailable to source-free operators.
Selected: small generator + existing-adapter seam, rather than a duplicate
launcher/framework; meaningful artifact boundary with narrow maintenance cost.
Structured English suffices; no specialised derived method views. Pinned
directive and CALR_ROUTE/RVR originals recovered separately by authenticated
read-only blob API with expected hashes; native applicability limitations remain
as in `method-authority-recovery.md`. Source-grounded bounded comparison/testing,
not full native execution/certification or independent review.

Prerequisite read-only replay: existing G: storage guard PASS (10GiB+, WSL/data
on G:, no default-C VHD); existing local engine Linux/amd64 29.10.1, Compose5.8.1;
documented immutable base exists with canonical entry/user/workdir/state.
No infrastructure settings/install/start/pull or other lab operation.

Execution/results/cost and residual gates are appended below after validation.

## Actual result — HOLD, not a functional DEP-B completion

The **single permitted derivative-build attempt failed before installing the
wheel or executing an application layer**. The producer recipe used
`FROM sha256:12197b8a…`; BuildKit interpreted that as
`docker.io/library/sha256:12197b8a…`, attempted registry metadata resolution and
received `pull access denied`. `--pull=false` does not make an unqualified FROM
image-ID spelling resolve to the locally inspected object. No explicit pull
command, successful pull, candidate image, application container, named volume
or network was created by this unit. The actual installation/browser suffix
was stopped immediately. No second build, local alias/tag workaround, fallback
base, alternate engine or infrastructure change was attempted.

Earliest cause: **producer recipe/adapter error**, not an absent Docker engine,
storage/permission failure, application defect or required user-machine change.
The earlier receipt actually described qualified *local base tags* as well as
immutable inspection; this producer failed to preserve that resolution seam.
Do not fix this by pulling a registry image. Parent review must explicitly
authorize a corrected local-reference recipe and a new bounded build allowance.

### Retained candidate, not approved execution

Added the small generator and Compose entry, leaving every existing source
file unchanged. Generated consumer bundle has just Compose JSON, manifest,
README and two PowerShell files. The original adapter is copied byte-for-byte;
the thin entry changes its stopped-create seam to `compose create --no-build
--pull never --no-recreate`, reuses the actual stopped-binding/start/health/
cleanup contracts, and checks bundle file checksums first. Manifest binds source,
image ID, exact wheel, all93 package hashes and all five console registrations.
Named volume/network creation additionally carries the image label, checked on
readback. Existing expert Compose remains untouched.

This source is **UNQUALIFIED for approved creation**. Passing generation,
plan-only entry and pure tests does not prove real Compose behavior, image
contents, stopped mount binding, cleanup, authenticated browser entry or delivery.
Self-asserted manifest/checksums establish only local custody, not publisher
authenticity. No source-free executable installation artifact was delivered.

Actual generated fixture:
`G:/NexusQualification/compose-artifact-private-v1/plan-only-bundle`.
It uses the real current wheel but an expressly synthetic all-`a` image ID;
**never approve creation from this plan-only fixture**. It is not a candidate
image identity. Its ordinary entry was invoked from outside the checkout with
no host Python. Its README describes the candidate command and residual holds.

### Exact executed populations

| Population/operation | Result |
|---|---|
| Existing launch/preflight Python contracts + first11 new cases | **48 passed**, 0.26s; no skip/deselection, zero guard events |
| Final new bundle Python file (including two added generator controls) | **13 passed**, 0.37s; no skip/deselection, zero guard events |
| Native PS5.1 entry, no creation consent, outside checkout | **2/2 passed**: consent-required exit2/health false; tampered Compose blocked exit1/health false |
| Exact parent raw Git package bytes vs UI-X manifest | **93/93 matched**, before build |
| Exact qualified wheel checksum/package/console metadata | **93/93 and5/5 matched** during real fixture generation |
| Offline derivative build | **FAIL**, one attempt, zero completed images |
| Actual installed package93/entry5/no orphan/dependency equality | **NOT_RUN** (build never reached those assertions) |
| Fresh approved entry/stopped binding/health200/API401/served7/browser login/empty config | **NOT_RUN** |

The48-case run includes37 existing cases and11 new cases; the13-case final run
repeats those11 and adds2. Thus **50 distinct Python cases**, not61. Native2 are
separate, not application coverage. No old full/UI/lifecycle/93-component suite,
browser batch or prior lab workload was repeated. All source tests use supported
Python3.12.10, pytest9.2.0 and the unchanged offline launcher; this is single-agent
implementation/review, not independent qualification.

Before the first test collection, the child-only LOCALAPPDATA fixture omitted
its expected `Temp/opencode` directory: `safe_pytest.py` raised FileNotFoundError,
zero tests collected/executed. Created only that missing new G: fixture directory;
did not change launcher/guard, permissions or test oracle. Retained this failure.
Other pre-execution source review corrections preserved entry arguments across
dot-source parameter binding, compared all five metadata values, and used an
explicit regex match object for session extraction; no actual launch was retried.

### Replay and custody

Python baseline command:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P scripts/safe_pytest.py tests/test_management_launch_candidate_contract.py tests/test_management_deployment_preflight.py tests/test_management_compose_bundle.py -o addopts= -p scripts.egress_diagnostic_test_cleanup --basetemp NEW_PRIVATE_G_CACHE -q -ra --tb=short
```

Final scope: same launcher/plugin, only `tests/test_management_compose_bundle.py`,
`-v -ra --tb=short --junitxml NEW_PRIVATE_G_XML`. Child TEMP/TMP/LOCALAPPDATA
and bytecode policy remain G:/off; create that child's `Temp/opencode` first.
Native source:
`tests/management_compose_bundle_offline.ps1 -Bundle GENERATED_PLAN_ONLY_BUNDLE
-Root NEW_PRIVATE_G_CHILD`, Windows System32 PowerShell5.1,
`-NoProfile -NonInteractive`, cwd outside checkout. No approval argument is used
for either native case. No new compiler/dependency or Pester framework.

Generator producer command (not ordinary consumer setup):

```text
python -B -P scripts/management_compose_bundle.py --output NEW_BUNDLE --wheel EXACT_UIX_WHEEL --artifact docs/web-control-centre/evidence/ui-x-installed-v1/artifact.json --image QUALIFIED_LOCAL_IMAGE_ID --instance EXPLICIT_NEW_NEXUS_NAME --volume EXPLICIT_NEW_NEXUS_STATE --port 18841 --source-commit c542e1443e19a7895eca1468b156312ff0ee39d8
```

Do not substitute the base image for a current installed candidate or claim the
plan-only fixture qualifies it. Existing Docker/Compose is a prerequisite.
Operator command in a genuinely qualified future bundle is
`powershell.exe -NoProfile -File .\Start-NexusComposeCandidate.ps1`, then the
same command with explicit `-ApproveCreation -EvidenceDirectory NEW_PRIVATE_G_DIR`.
Approval is currently **held**, not a suggested action for this checkpoint.

Private exact build recipe/log, recovery bytes, source93 comparison harness,
plan-only bundle, tampered native fixture and13-case JUnit population:
`G:/NexusQualification/compose-artifact-private-v1`. No app secrets/state existed
in this unit; no prior state/volume/container/profile was inspected or modified.
All new files/artifacts/caches remain G:. Private method bytes stay out of Git.
Public [qualification summary](evidence/compose-artifact-v1/qualification.json)
binds source hashes and private evidence hashes without exporting host inventory.

### Exit/frontier and approach trial

**DEP-B remains HOLD.** Required now: coordinator reviews build-resolution
failure and candidate code, then authorizes exactly bounded producer correction/
replay if appropriate. Installed93/entry5/dependencies/no orphan, served7, fresh
ordinary entry health/protection and the single canonical browser-login case
remain mandatory; no inference from the existing wheel/UI-X receipt.

Protected token retrieval policy was not changed. Ordinary low-effort first-access
handoff, publisher authentication/release, actual desktop GUI creation, other
platforms, updates/rollback/uninstall, human acceptance and live VPN remain
separate holds. No native-method certification/convergence/full G13/G15/G17.
G16 is pending coordinator publication/readback/index by explicit delegated
authority; this owner commits locally only.

Approach trial: one selected artifact frontier vs NO_CHANGE; one read-only
storage/engine/base/Compose preflight; one producer-build failure; actual suffix
stopped at earliest failure; pure/native artifact work continued independently.
Dependency unlocked: source-free generation/plan checks only, **zero newly
closed installation acceptance obligations**. Two Python executions after one
precollection fixture failure;11 explicitly overlapping cases; native2 once;
one build, zero application launches/browser cases/resources. Active/wait time,
tokens/provider/compute cost unavailable; no efficiency or comparative usability
claim (G12 measurement HOLD). Independent reviewer pending. Reopen only this
producer/Compose seam after parent decision, not unchanged UI/backend/lifecycle.

Local checkpoint initially failed because this worktree had no Git author
configuration. Reused the parent checkpoint's author identity through
command-local `-c user.name`/`-c user.email` only; no repository/global identity
or trust configuration was changed. This custody retry did not rerun tests/build.

## Authorized continuation — corrected build PASS, actual entry HOLD

Parent explicitly authorized **one additional build**, not a machine change or
unbounded retry. Original failed recipe/log, denied metadata resolution and its
NOT_RUN suffix above remain immutable. No product/test/oracle bytes changed.
No Python50/native2/source93 baseline was replayed.

Refreshed only the existing G: storage guard and exact local base identity/config.
Proved fresh alias `nexus-depb-local-base:depb-67ac4bb39617` absent, tagged the
existing immutable base, then proved alias ID/config exactly equal before build.
Retained the alias. Frozen corrected recipe's **actual Dockerfile bytes SHA256**:
`54599ad7eb3a802983af09958d25ea10c30674bc08c46aea7034056cb673785d`.
The separate normalized recipe-string hash is not its Windows file-byte hash.

```dockerfile
FROM nexus-depb-local-base:depb-67ac4bb39617
USER 0
COPY nexus_router-0.1.0-py3-none-any.whl /candidate.whl
COPY expected.json /candidate-expected.json
COPY verify.py /candidate-verify.py
# Capture installed dependency versions, then install the renamed exact wheel:
# python -m pip install --no-compile --no-index --no-deps --force-reinstall WHEEL
# verify exact93/no orphan/no package pyc/entry5/dependency equality; remove inputs.
USER 10001:10001
```

Exactly four allowlisted context files; wheel unchanged. Actual build used
`--pull=false --network=none --iidfile NEW_FILE`; cached base resolved to exact
`sha256:12197b8a…`. No explicit pull, registry authentication/fallback, daemon/
builder/context/storage/permission change or layer download was observed.
This is a derivative build, not canonical release-Dockerfile qualification.

| Newly executed continuation | Actual result |
|---|---|
| Corrected derivative build (one allowance) | **PASS**, image `sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1` |
| Installed content before any app startup | **93/93 exact**, no orphan package files, no package `.pyc`; canonical5 metadata and generated bootstrap script |
| Installed dependency identity | **17/17 equal** before/after; exact public versions in qualification JSON |
| Image entry/Cmd/user/workdir/env/state-volume declaration | Equal to inspected base |
| Actual bundled PS5.1 entry outside checkout, explicit consent, no host Python | **BLOCKED exit1**, `device_or_bind_rejected`, before Start |
| Exact fresh resource custody | **PASS**; two never-started retained containers (one inspector), one named state volume, one dedicated bridge, zero anonymous volumes |
| Actual health/API401/current served7/browser login/empty config | **NOT_RUN**, because stopped binding rejected |

**Earliest cause: real Compose-to-canonical-adapter representation mismatch.**
Compose5.8.1 created the intended named RW volume at `/var/lib/nexus`, observed
as `Mounts[0].Type=volume`, exact selected name/destination/RW. However it also
encoded that named-volume attachment as
`HostConfig.Binds=["SELECTED_NAMED_VOLUME:/var/lib/nexus:rw"]`.
The unchanged canonical guard refuses **every nonempty Binds array** (line206),
so `device_or_bind_rejected` is the expected strict rejection. Do not relabel it
success, weaken the guard, normalize away evidence or assume ordinary host-bind
permission. The generated Compose candidate is not yet compatible with the
canonical launch contract. Parent review/new repair authority is required.

Native event sequence proves **one stopped Compose creation, zero Start and zero
Stop calls**; cleanup read back the same exact labelled nonrunning container.
Separate read-only final custody verified exact image/session ownership for that
container, volume/bridge and inspector; workload status remains `created`/PID0.
No app/bootstrap token/session/key/profile/config was produced or read, no browser
child was spawned, no prior lab/resource was touched, nothing was deleted.
Expected loopback18841 is only a stopped publication declaration, not a verified
management URL. All resources, candidate image and fresh base alias remain retained.

Current unqualified consumer bundle:
`G:/NexusQualification/compose-artifact-private-v1/corrected/candidate-bundle`.
Manifest SHA256:
`0f5c7fca8350f7bb7c8b5c34248a8f7e63f0ff4b442b89f649d7c329b6d8fa96`.
It genuinely binds the current image/wheel/package; it must **not** be presented
as a successful installation or approved for blind retry on retained names.
Protected handoff/publisher authenticity/ordinary installation gates stay held.

Private continuation: `.../compose-artifact-private-v1/corrected/`, containing
prebuild freeze, corrected recipe/build log, stopped-inspector metadata/proof,
actual ordinary-entry command/stdout/native events and final exact custody.
Reproduction harnesses are `prepare-corrected.py` (parent private root),
`corrected/installed-proof.py`, `corrected/launch-and-browser.py` and
`corrected/custody-readback.py`; the last is read-only. Do not rerun the build or
workload without new authority. Public summary appends hashes/observations to the
same qualification JSON; original failure fields remain unchanged.

Approach update: authorized producer repair unlocked installed-artifact evidence,
not protected-browser delivery. Two total build attempts, one successful image;
one actual entry stopped at the first critical adapter failure. No repeated
unchanged test population, browser batch or alternate infrastructure. Source
repair deferred as directed; single-agent evidence, independent review pending.
Active/wait/token/provider cost unavailable; zero newly closed installation
obligations, no efficiency/convergence claim. Next decision: parent selects a
bounded representation-compatible repair **without changing host-mount authority,
copy-up/ownership semantics or canonical security conditions**, then authorizes
only affected seam validation. G16 publication/index and full G17 remain held.

## Guard-representation repair — frozen bounded contract

Parent now authorizes only the canonical guard's transport predicate: empty
Binds remains supported; alternatively exactly one literal
`SELECTED_NAMED_VOLUME:/var/lib/nexus:rw`, with canonical named-volume grammar
and no simultaneous structured HostConfig.Mounts. Raw evidence stays intact.
Actual Info.Mounts must still be exactly one Type=volume with selected name,
canonical target and strict boolean RW=true. Devices/DeviceRequests, every
other security/state/identity/publication/network check and Docker flags stay
unchanged. No copy-up/nocopy/chown/auth/application/default change.

Affected callers: fresh launch and exact-owned lifecycle share this guard.
Manager records/checks the core hash; new bytes intentionally invalidate old
owned authority (`owned_source_authority_stale`), with no migration or old
instance operation. Historical source hashes/receipts remain historical.
Freeze tests against the existing native valid fixture and mutation definitions:
original actual-equivalent rejection, both representations stopped/running,
exact new representation negatives and directly affected old guard negatives.
No broad native70/Python50/native2 replay. One fresh bundle at explicit18842,
new resource identities, same qualified image/wheel; installed proof carried.
First critical failure stops actual suffix with no further automatic repair.

## Repaired guard and fresh protected-browser result — PASS_SCOPED

Changed only the canonical guard's Binds predicate as frozen above; Devices/
DeviceRequests remain rejected and the independent exact actual-volume proof
remains mandatory. Nonempty Binds requires an actual array with one string,
literal selected-volume/canonical-target/rw equality, anchored canonical
named-volume grammar and no additional structured HostConfig.Mounts.
No raw normalization, Docker flag, permission, application or auth change.
Core SHA256 actually bundled/tested:
`dd37c10e55e78dc4e2efe5415478f7da753817d0333b0482e872015e967ff28e`.
Generator and thin Compose wrapper are unchanged.

New native test `tests/management_compose_binding_offline.ps1` invokes the
**actual shared function**, reusing only the existing native fixture and direct
mutation definitions by PowerShell AST, not executing the old70-case workflow
runner. **49/49 passed once**:

- Original actual-equivalent named-volume Binds rejection:1 retained baseline.
- Both empty/Compose representations, stopped and expected-running:4 positives.
- New exact-string/shape/mount/device negatives:18; invalid volume grammar:4.
- Existing direct identity/security/port/network/argument guard negatives:22.

Host paths/socket, extra/null/scalar Binds, wrong name/target/mode, anonymous
state, mixed structured mounts, forged actual Type=bind, observed mount/name/
target/RW/type/extra mount and DeviceRequests all reject. All49 are pure native
guard cases, not Docker/application coverage. No missing assertion was skipped;
no Python50/native2/cleanup70/owned114/full/UI/component cohort was repeated.
The same shared predicate is checked with strict false/true expected liveness;
actual old owned-lifecycle operations remain NOT_RUN under new source authority.
Old source-bound authority is intentionally stale, not silently migrated.

Before actual entry, froze exact diff/source/test/driver hashes, carried the
previous installed proof, refreshed storage/exact image inspection and read
only the retained failed container's own metadata to confirm literal `:rw`
encoding and volume type. No old container/bundle was started or retried.
No image rebuild, new tag or dependency extraction.

**One fresh actual installation workload**, new labels/instance/volume/network,
explicit loopback18842. Generated bundle copied the repaired canonical script
and checksum-bound it. Invoked its actual PowerShell5.1 entry from a cwd outside
checkout with explicit `-ApproveCreation`, new evidence directory and
`-NoBrowser`; the consumer used neither host Python nor application checkout.
Native events prove stopped exact security/mount verification **before one
Start**, then health verification and token-free URL `http://127.0.0.1:18842`.
The qualifier subsequently opened that exact URL in one owned headless Chrome,
not a desktop installer/default-browser claim.

| Fresh end-to-end atom | Actual result |
|---|---|
| Image/package/metadata/dependencies | Same `ef1bf377…`; carry installed93/entry5/no orphan/no package pyc/17 unchanged versions, exact image refreshed |
| Stopped sole named RW state, labels/image, hardening/publication/network | PASS through canonical production guard; raw Compose Binds retained |
| Health / unauthenticated configuration | **200** canonical health / **401** private API |
| Served static bytes | **7/7 exact** against current UI-X package manifest |
| UID / capabilities / TUN / OpenVPN |10001:10001 / zero / absent / absent |
| Browser login page / URL | Actual render; token-free numeric-loopback URL before and after login |
| Canonical private-file login | PASS via normal form; token only in qualifier memory/CDP request, no URL/argv/stdout/log/clipboard |
| Authenticated application | Visible workspace, empty services/inventory, `runtime_applied=false` |
| Browser safety | Existing readiness/CDP/Fetch URL guard, finite8MiB; zero guard events/blocked page requests |
| Teardown | Owned Browser.close then child exit; exact owned container ID/labels/image/liveness checked before one Stop, same nonrunning ID afterward |

Chrome158.0.8127.89. No runtime control was invoked, no VPN/service/profile/account
created, no real host provisioned. Native/browser output does not export tokens,
sessions, CSRF, keys or protected-state fingerprints. The authenticated empty
render is retained privately; no full accessibility/zoom/human UX claim.

**New resources for this replay:** one stopped retained container, one named
volume, one bridge; zero anonymous volumes. All earlier two never-started
containers/volume/bridge, corrected image and base alias remain untouched.
Final separate read-only exact-ID/session/image/mount/volume/network readback
passed. Browser profile/evidence retained G:; no deletion/prune/adoption/reset.
This fresh case does not qualify restart/recreate/persistence/update/uninstall.

Current qualified-in-this-scope bundle:
`G:/NexusQualification/compose-artifact-private-v1/guard-repair/candidate-bundle`.
Manifest SHA256
`8a830fe959c067c66f15eca4ca6c21101dca9e5f5941824a0021c1d922702fbc`.
Replay uses the same generator/consumer commands above with fresh identities,
repaired core bytes and explicit unused18842 (or separately authorised port).
Never reuse saved state/names or run a fresh attempt without authority.
Native replay command: Windows PowerShell5.1 `-NoProfile -NonInteractive -File
tests/management_compose_binding_offline.ps1 -Adapter REPAIRED_CORE
-OriginalAdapter PRESERVED_OLD_CORE -FixtureSource
tests/management_launch_candidate_offline.ps1 -Root NEW_PRIVATE_G_CHILD`.
Private actual harness `launch-repaired.py` reuses the earlier single-case driver,
changing only fresh lab path/port and references to the same image/carried proof.
Exact sources/diff/results/native commands/events/readiness/render/final custody
are retained under `.../compose-artifact-private-v1/guard-repair` and
`guard-repair-native`; hashes append to the same qualification JSON.

**Disposition:** PASS_SCOPED for current source-free candidate on this existing
qualified Windows64/Docker Desktop Linux/amd64 engine, fresh named state through
protected browser management. Not complete ordinary installation: Docker/image
acquisition, simple operator token retrieval, publisher authenticity, GUI desktop,
other platforms, live service/human/final G13/G15/G17 remain separate gates.
Self-asserted manifest is local checksum custody, not publisher authentication.
Independent review and coordinator publication/readback/index remain pending.

Trial update: earliest adapter-representation cause repaired once; one native49
run and one fresh actual workload, no further failure/retry. Newly qualified
bounded obligation: source-free current-artifact→fresh-state→protected-browser
management on the named existing-engine target. Ordinary install-to-service
remains open. Active/wait/token/provider/compute cost unavailable; no measured
efficiency or convergence claim. Next: parent reviews exact diff/evidence,
integrates/publishes once; lifecycle/ordinary handoff remain separate units.

Local commit readback exposed a custody distinction, not a runtime retry:
the tested/bundled Windows core SHA above is `dd37c10e…`, whereas Git's LF
blob is SHA256
`1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee`.
Exact byte comparison failed for that file; explicit CRLF→LF comparison matched
the complete Git blob. Native test/receipt/qualification files matched Git bytes
exactly. Preserve both identities: this is execution of the checksum-bound
Windows bundle, **not byte-identical raw-LF Git-core execution**. No source/test/
application change or extra workload followed; raw-Git replay/G17 is not inferred.
