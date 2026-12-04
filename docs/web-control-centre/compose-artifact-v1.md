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
