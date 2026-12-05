# Independent static review — derived Compose port startup v1

Verdict: **HOLD**. Do not release the live resource gate for the reviewed recipe.

Date: 2026-12-05. Reviewer: separate delegated agent, static source review only.
Repository head observed: e27a55aaaf6aab7574e139e3637dd518143bc06f,
on work/integrate-ux-docker-v1; bounded producer base:
9426ad56dab5672830cdeffb1781c7e642a54cea.
Uncommitted replay/helper changes were preserved, not edited.
Exact reviewed source identities are in `SHA256SUMS.txt` (LF-normalized where
explicitly indicated). No Docker, native helper, HTTP, browser, application,
private artifact/state/log access, owner edits, subagents or push performed.

## Blocking finding F1 — helper's first real observation cannot finish

Evidence:

- `docs/web-control-centre/evidence/compose-port-startup-v1/fixture_lifecycle.ps1:20`
  dot-sources the canonical core.
- Its first `Invoke-NexusCheckedDocker` is at line45, followed by container,
  volume and network inspections. The helper never initializes
  `$script:NexusEvidence` or `$script:NexusEventBuffer`.
- `scripts/Start-NexusManagementCandidate.ps1:104` unconditionally calls
  `Write-NexusCandidateEvent` after a Docker invocation. Lines55–62 select a file
  sink if `$script:NexusEvidence` is truthy, otherwise call
  `$script:NexusEventBuffer.Add($Value)`.
- Core buffer initialization is inside `Invoke-NexusManagementCandidate`
  (lines268–269). Dot-sourcing does not invoke that function: lines408–413
  explicitly exclude dot-source invocation.
- `replay.py:132–135,230–235` launches each helper in a fresh `powershell.exe
  -NoProfile -NonInteractive -File` process. No previous launcher script state
  supplies the missing buffer.

Static inference: after successful fresh launch and provenance validation, the
first fixture context inspection reaches `.Add()` on a null event buffer and
throws; the helper catches it and returns generic HOLD. This happens before
fixture container binding/health observation. `launch()` then fails at its first
`observe()` (`replay.py:294`). The parent has set `proof_uncertain`, so its
failure cleanup correctly refuses another state call. The fresh fixture can
therefore remain running and retained, with no auth/persistence replay completed.
This is an executable-path defect, not evidence of an actual live run or leak.

Required bounded repair: explicitly initialize a helper-local canonical event
sink before its first Docker call, without calling the product launch routine,
overriding production functions, appending to original creation provenance, or
manufacturing product ownership authority. Preserve original creation events.
Qualify that the positive, provenance-accepted helper route can record a
canonical Docker event without null-sink failure; retain wrong-root/operation
negative controls. Re-freeze recipe/helper hashes and refresh prepared custody
under the parent's authorized process before renewed independent review.
The existing two cold denials return before this dependency and cannot establish
positive route readiness. Do not weaken the HOLD/uncertain cleanup guards to
compensate.

Parent independently reported the same F1 after this reviewer had identified and
written it. The reported v2 preparation PASS remains historical preparation-only
evidence but is invalidated as a sufficient live-release readiness argument by
this composition gap. A bounded no-Docker `Preflight` helper mode that initializes
the sink and invokes the unchanged canonical `Write-NexusCandidateEvent`, then
checks the captured event, is a suitable specific prerequisite control. It must
return before Docker/context/state operations and retain scope/negative guards.
Changed helper/recipe pins require fresh-v3 preparation, not editing or resuming
the preserved v2 artifact. These are parent repair requirements, not reviewer
authorization to execute native code.

## Required wording correction F2 — inherited client timeout behavior

`scripts/Start-NexusManagementCandidate.ps1:91–94` waits45seconds for a Docker
client and calls `$process.Kill()` on that client on timeout. Consequently,
`compose-port-startup-v1.md:43–46` must not imply an absolute absence of
force-kill behavior throughout the recipe. State the narrower fact: no new
parent PowerShell-process kill/retry is introduced; inherited canonical Docker-
client timeout handling is unchanged. Killing a timed-out Docker client does
not prove cancellation or termination of the daemon-side operation. Preserve
uncertain-state retention and do not infer a stopped container from client exit.
This is a source-grounded behavior/documentation correction, not a request to
alter canonical production timeout handling or weaken guards.

## Other reviewed properties (source-grounded, not runtime acceptance)

- Freshness: absent output during prepare, random fresh name family, absent
  evidence/name checks in the unmodified canonical launcher, exact image,
  explicit desktop-linux local pipe check, and exclusive one-attempt lock.
  Original/derived bundle byte inventories and recipe/helper pins are checked
  before launch. Preparation results/private artifacts were not independently
  read; the reported preparation PASS is supplied context only.
- Actual port seam: the producer serializes host loopback18898 to container8766
  and application `--port18898`; the real derived Start is invoked unmodified.
  Launch-event checks demand the actual derived `compose.json` create command,
  exact-ID start and image/nonce-labelled volume/network creation.
  Canonical binding checks independently enforce command, port, user,
  rootfs/capabilities/devices, mount and network restrictions.
- Lifecycle scope: no manager authority is manufactured or adopted. The fixture
  helper has fixed Root/operation/name/image constraints and fresh-launch
  provenance. Exact-ID transitions follow canonical binding checks plus
  mount-source/network-ID and image/nonce-labelled resource checks. This is
  qualification-only fixture authority, not ordinary product management.
- Reader: exact pinned prior source uses nonroot10001:10001, seven fixed paths,
  ancestor no-follow descriptor traversal, bounded regular owned single-link
  files, before/after metadata checks, no shell or stopped-container execution.
  Raw stdout is memory-only in the secret process branch; raw exception output
  is not exported. These are source properties, not a full security audit.
- Oracles/populations: normal path has 13 A-stage and 6 B-stage HTTP responses,
  four running-only private reads and three fixture state calls (Stop/Start/
  Stop), plus the launcher start. Safe API, six persistent files/ciphertext,
  desired mixed two-of-three membership, old token/session denial and fresh
  token consumption checks are retained. The count19 is Python proof requests,
  not total network traffic: child native health probes are additional.
- Stable identity projection retains Config/HostConfig/Mounts and volume/
  network creation/security identity, excluding lifecycle endpoint leases and
  network Containers membership. Final state is stopped with resources retained,
  not removed.
- Failure paths: state/proof uncertainty prevents parent cleanup/retry. A safe
  HTTP-stage failure permits one reobserved exact-fixture stop; no automatic
  deletion or cross-lab adoption was found. Native child subprocess/network
  activity is not OS-instrumented by the parent's Python audit hook; no stronger
  containment claim is justified.

## Ceiling and handoff

Selected static dependency review over an unchanged broad rerun: it exposes an
earliest fixture integration cause before expensive resource creation. No new
product acceptance obligation closed. Actual execution cost/time UNKNOWN; no
efficiency or native-method certification claim.

Private orchestration/native authority was not recovered in this public-source-
only delegation. Existing G00/native/full G17 and ordinary installation,
protected first-access handoff, release, security/accessibility/human/live-service
holds remain separate. This review neither authorizes resource execution nor
publication. Parent should repair F1, preserve this failed recipe review, and
request re-review of exact new bytes before any explicit live release.
