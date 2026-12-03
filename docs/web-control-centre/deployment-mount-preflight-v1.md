# Wrong/missing mount observation and preflight capacity v1

Date: 2026-12-03. Owner `work/deployment-mount-preflight-v1`; new clean worktree
from `975e539882db45ca525b9259f2e649f766500b1f`.
No source reset or original F:/coordinator/stage03 worktree edits.
Coordinator reports feature/source G16 and README-only main
`dd2b7c6e0290e9b0987b6b370dc8b9c34df5a3af` verified; this increment does not
repeat that remote review and remains local-only pending parent review.

## Recovery, objective and decision

Recovered AGENTS, handoff/goal, deployment specification, design baseline,
[stage02 integration](ux-stage02-integration-20261203.md),
[entry-boundary receipt](deployment-entry-boundary-v1.md) and method limits.
The handoff's original `82b429cf` baseline is historical; all later integrated
work through 975e5398 is preserved. The private pinned v0.3 directive and four
separately recovered native/candidate objects were hash checked again. Directive:
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Their [authority limits](method-authority-recovery.md) remain unchanged.
Actual substitute: bounded source-grounded experiment, pure counterexample
tests and installed observation. Single-agent review, not independent UX or
native-method certification; no convergence/human acceptance inference.

Deployment specification sections 3–6 require explicit persistent storage and
recoverable mount/prerequisite errors. Prior collision/read-only/root/restart
cases do not answer whether a missing declaration or wrong destination prevents
startup. Selected the two disjoint mount conditions, plus one recreation of
the absent-declaration case to resolve state reuse. Rejected an unchanged
correct-mount happy-path rerun, combinatorial matrix, new image/build, full
regression and any production policy change. No src/root mirror, pyproject,
Dockerfile, Compose, auth/state/routing/default or stage03 editor change.

## Actual findings — not presumed failure

Existing immutable image, no pull/build:
`sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f`.
Its image declaration is `VOLUME /var/lib/nexus`. All **92 installed package
files** matched the current raw-Git expected bytes in every completed case;
installed import is site-packages, UID10001, all five console registrations
match pyproject and management targets bootstrap.

Actual host-loopback port **18771** was checked unused. Only newly owned
containers used it, sequentially; previews 18765–18770 were not inspected,
started, stopped or changed. The lab ran management only, read-only root,
cap-drop ALL, no-new-privileges, no TUN/OpenVPN/socket, explicit loopback
publication, bounded resources and a new dedicated bridge. No profiles,
credentials, services, route actions or external probe were supplied.
Ordinary bridge egress is not network-isolation evidence.

| Condition | Actual observation |
|---|---|
| No user-declared state mount | Docker injects a fresh anonymous volume at `/var/lib/nexus`; management health200, API401 before login, protected first access succeeds, desired configuration is empty |
| Recreate with the same absent declaration | Another fresh anonymous volume, **different instance identity/key**; the old stopped container and old anonymous volume remain retained |
| Fresh labelled named volume at `/var/lib/nexus-wrong` | Named volume remains empty. Docker separately injects anonymous canonical state; management and protected first access succeed |

Therefore **missing declaration is not missing storage** on this image. Docker
anonymous volumes persist beyond container stop, but an unqualified recreate
without explicit reuse selects new state. No data deletion or ordinary-installer
lost-data defect is established. The old volume was confirmed retained, not
remounted/read after stop; do not promote that existence check to byte-level
backup/restore proof.

Health/auth success does **not** establish that the operator-selected volume is
used. The raw application does not validate the operator's mount declaration.
Neither Docker behavior nor this experiment makes misconfiguration impossible.
Expected protected-bootstrap behavior for this image is now explicitly frozen:
new anonymous canonical storage can initialize and serve authenticated,
unconfigured management in either case; recreation need not reuse it.
Changing that behavior requires a separate reviewed proposal.

## Installer gap and minimum reusable capacity

Inspected pyproject's five installed commands, candidate
`docker/compose.management.yaml`, scripts inventory and
`src/nexus/management/service_packaging.py`. Compose declares the correct named
state mount but remains a source-build candidate, not a qualified ordinary
installer. `service_packaging.py` explicitly builds offline/versioned candidate
artifacts and declarative installer input, **not a host installer**. Existing
expert qualification scripts and legacy Docker developer paths are not a
guided installation authority. No normal deployment adapter connected to a
mount preflight was found in these repository paths; no claim about unknown
external distributions is made.

Added only `scripts/management_deployment_preflight.py`:
`state_mount_preflight(declared, observed=None, state_dir=...)` is a **pure
capacity seam**, not installed production code, CLI launcher or enforcement.
The future adapter must retain the user's declaration separately; Docker's
injected mount list cannot be reclassified as the user's declared plan.

- Missing explicit state or wrong destination returns BLOCKED with a fixed
  machine-readable code; no untrusted value is echoed.
- The narrow qualified candidate is an explicit named RW volume at canonical
  state, without shadowing. Bind/custom-state paths are outside this seam's
  qualification, **not newly forbidden application behavior**.
- With observations supplied, match exact volume type/name/destination/RW and
  reject missing, ambiguous, shadowed or mismatched bindings.
- Positive controls return only `PASS_DECLARATION_ONLY` or `PASS_BINDING_ONLY`.
  **Every result**, including positives, leaves `launch_authorized`,
  `management_ready` and `persistence_verified` false.

The actual lab deliberately observes raw application behavior first, then
evaluates this independent seam: absent declaration gets
`explicit_state_volume_missing`; wrong target gets `state_destination_mismatch`.
It did **not** prevent those launches. No ordinary installer was executed.
No second configuration authority, application default or bootstrap state
policy was introduced.

**Bounded proposal returned to parent, not implemented:** authorize an eventual
guided launcher to preserve the explicit selected state identity, resolve the
effective application state path from authoritative args/environment, check
declaration and actual binding **before startup**, and refuse mismatches with
operator recovery guidance. Keep health, protected first access and persistence
qualification separate. Existing-instance adoption/repair needs explicit
authority; a passing mount string is not permission to overwrite a volume.
No automatic volume adoption/deletion, Docker socket in UI, default change or
anonymous-volume prohibition is proposed for bootstrap without review.

## Source, oracle correction and execution

Added expert `scripts/management_container_mount_qualify.py`, reusing the
unchanged reviewed Docker wrapper/storage guard and exact owned-label/image
cleanup. It creates stopped containers first, checks each generated canonical
volume against the **pre-create volume inventory**, verifies exact mount
lineage, then starts only that fresh state. Wrong-target state is a separately
new labelled volume. Names/IDs/image/mounts remain bound at every operation;
unknown/foreign/pre-existing state fails closed. Cleanup stops only exact owned
objects and never removes any volume or unrelated container.

One retained initial harness failure occurred **before any app start**:
the oracle expected anonymous volumes to have no labels. This engine actually
sets `com.docker.volume.anonymous=""`. The initial guard failed closed;
its never-started container, volumes/bridge, raw-LF source and logs remain.
Corrected only the observation oracle to recognize that exact current-engine
marker, while rejecting foreign session labels, missing/unqualified markers,
wrong name and pre-existing state. Five added counterexamples/positive controls
preserve this new knowledge. The engine marker is **not** an owner-session
label: anonymous custody comes from freshness plus exact new-container lineage.
No stateful action or deletion is performed on anonymous volumes.

Raw source freezes use **both** Git archive options
`core.autocrlf=false` and `core.eol=lf`, then four exact staged new-file overlays.
All **2020 frozen files** have a private source manifest; all 92 package files
and their historical mirrors were checked equal. First and corrected freezes
are separately retained, not overwritten. Public source/raw blob hashes and
allowlisted actual results:
[qualification.json](evidence/deployment-mount-preflight-v1/qualification.json).
The image/source application is unchanged. No package build or new dependencies.

| Actual offline execution | Result |
|---|---|
| New-head bounded baseline: existing wrapper and entry-boundary modules | **21 passed**, 1.15s |
| Initial new scope, raw-LF, before observed engine-marker correction | **66 passed**, 1.09s |
| Corrected final raw-LF scope | **71 passed**, 1.04s |

All selected cases passed, no skips/deselections, zero guard violations.
Final population: 32 pure preflight tests, 18 state-lineage tests, nine existing
wrapper tests, 12 existing entry-boundary tests. All 21 baseline IDs retained;
50 new cases. Counterexamples cover malformed/missing declarations, wrong
target/source/type/RW, duplicate/shadowing mounts, foreign/prior volumes,
unknown labels, false health/launch/persistence inference and private-value
disclosure. Positive controls prevent rejection-only evaluation from passing.
Exact selected IDs/outcomes and raw-log hashes are adjacent `*-population.json`.
The initial Windows-working scope also passed66 before raw-LF materialization.

**No full regression was run:** no packaged runtime/UI/installer candidate
changed, and the directive excludes another unchanged full-suite rerun.
The previously reported full-suite known Windows failure remains a separate
historical hold, not rerun, waived or relabelled by these 71 passes. No collision/
read-only/root, existing preview, ordinary-install, live VPN, update/rollback/
uninstall or native-host deployment replay.

## Storage, resources, custody and replay

Supported host Python **3.12.10**, Docker client/server **29.10.1**, existing
local `desktop-linux` named pipe, Linux/amd64. Actual storage preflight ran before
workloads/readback and verified G: WSL/data VHD location and no default-C Docker
data VHD. No infrastructure startup, context/storage switch, pull, prune or
global config/dependency change. Git ownership exceptions are command-local.
Child-only LOCALAPPDATA/TEMP/TMP, raw source, logs, credentials/state and Docker
data remain G:. The offline audit guard is **not an OS sandbox**.

Two attempts total: **four retained nonrunning containers** (one never started,
three ran), **six retained volumes** (two fresh session-labelled wrong-target
volumes, four engine-marked anonymous volumes) and **two session-labelled
bridges**. Exact private lineage/label/image/mount readback confirmed custody.
No volumes were removed; no anonymous resource was assumed owned by name alone.
All previous rounds' containers/volumes/bridges remain untouched.

Private source manifests, exact commands, raw errors/metadata, resource lineage
and protected fingerprints: `G:/NexusQualification/mount-preflight-private-v1`.
First failure `mounts-79f5e06b6697`; completed observation `mounts-846bf5733d23`.
Public derivatives omit token/key/config bytes, protected-state hashes, private
host inventory and unrelated resource names. Installed package source hashes
are deliberately distinct from private state fingerprints.

Replay after reviewing source/tests: recover raw Git with both archive options;
run supported Python `-P scripts/safe_pytest.py` against the four named modules,
with new child-only G: temp scope and `PYTHONDONTWRITEBYTECODE=1`. Real Docker
is separate, never inside pytest:

```text
python -P scripts/management_container_mount_qualify.py --docker "C:/Program Files/Docker/Docker/resources/bin/docker.exe" --context desktop-linux --image sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f --source RAW_G_SOURCE --workspace NEW_PRIVATE_G_CHILD --port 18771
```

Use only a checked unused authorized loopback port; do not start an engine or
alter storage to satisfy a failed prerequisite. Never point this lab at existing
operator/prior-lab state. The image is deliberately reused, not rebuilt.

**Qualification:** PASS_OBSERVATION_ONLY for the two mount conditions/recreate,
PASS_SCOPED for pure preflight capacity; ordinary installer enforcement and
delivery remain HOLD/NOT_RUN. G16 awaits parent review/push/exact remote/index
readback. G00 native authority, G13 clean-host install-to-service, G14 full user
acceptance, G15 sufficiency and whole-product G17 remain held. No independent
UX review or numerical convergence credit.

Ranked frontier: parent review of the bounded launcher proposal; then minimum
authorized guided preflight/launch integration using one canonical state path
and explicit existing-instance handling. Do not expand into bootstrap or
Dockerfile policy changes from this observation alone.
