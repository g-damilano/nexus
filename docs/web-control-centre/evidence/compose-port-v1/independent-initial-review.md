# Independent source/security review — DEP-PORT v1

Date: 2026-12-05. Reviewer: separately requested independent review session.

**Verdict: CHANGES REQUESTED (static review).** Two concrete source counterexamples
need resolution and targeted qualification. Native PowerShell, Docker startup and
ordinary-installation acceptance are not claimed.

## Scope and custody

Parent-supplied baseline HEAD: `5bb18f4eac4dd5b8f3e1b49bc37b65d1e18c133e`.
This review covers the uncommitted files below, plus the canonical core dependency.
Baseline HEAD was not independently resolved: the checkout's `.git` file points
outside the authorized public-source tree. No external repository metadata,
private authority, retained resources, HTTP, Docker, browser, shell, PowerShell
process or tests were accessed/run. No owner source was edited; this report is
the only reviewer-authored filesystem change.

Exact byte identities were obtained using read-only Craft Anything
`core_target_open` calls (no execution). Paths below are relative to
`G:/NexusQualification/integrate-ux-docker-v1/`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `scripts/Prepare-NexusComposePortCandidate.ps1` | 9250 | `93f7b09d927d4a4ca10a7cf8553feef61ba9667c5d417c35c2f50f3c14c38325` |
| `scripts/Start-NexusComposeCandidate.ps1` | 5351 | `5a2aeb002431374c200265570283633349607b2b0796997e14d4a96bc3a06f30` |
| `scripts/Start-NexusManagementCandidate.ps1` | 24993 | `c7037772dbcebab5c134ced5a5caa9550c788aec8191d83ecb16689c2ef8e507` |
| `scripts/management_compose_bundle.py` | 6522 | `80d2bcb1c693609f2a2352f7625f67bdf173f357c40e1b8d717800d57381f560` |
| `tests/test_management_compose_bundle.py` | 5586 | `849cd16ab8113e98f1c1a13ebc74560ee196c5abdd3e7746427337d1d8d9a57d` |
| `docs/web-control-centre/compose-port-recovery-v1.md` | 3278 | `d55db6799d58e774846eb8d28ff148ed087b5a19d1e5a4930081b292b3919515` |

Source was read with the dedicated file reader. Hashing and source reads were
separate operations, not an atomic snapshot; owner must compare these hashes
before applying this verdict to a later candidate.

Authority scope: public AGENTS/handoff, deployment specification, design baseline
and approach-validation instructions read. Private directive/native authority
not recovered under this public-only assignment. This is ordinary independent
source review, not native-method certification; G00/G17 and prior desktop holds
are unchanged. Reported parent baseline/after 13-pass populations are not reviewer
executions or evidence of native behavior. No application-wheel or startup
acceptance credit is assigned.

## R1 — High: Win32 path aliases undermine disjoint-output containment

Observed source: `Prepare-NexusComposePortCandidate.ps1:10-29,71-79,138-148`.
The allowed path alphabet includes spaces and dots; no component-level
trailing-dot/space rejection exists. `GetFullPath` and a textual prefix comparison
are used as the containment boundary. Reparse-point checks do not address
ordinary Win32 name aliases.

Counterexample to qualify on Windows PowerShell 5.1 / .NET Framework:

- Existing valid bundle: `G:\NexusQualification\port-review\bundle`.
- Requested absent output:
  `G:\NexusQualification\port-review\bundle.\derived`.
- Choose an otherwise valid, different, free port and a core-allowed image so
  image validation does not mask this case.

Inference from Win32/.NET Framework path semantics: the output spelling can
remain `bundle.\derived` during lexical checking, so it is neither equal to the
bundle nor prefixed by `bundle\`. The filesystem resolves `bundle.` as `bundle`;
the parent exists and is not a reparse point. Creation therefore occurs inside
the original bundle, contradicting the explicitly disjoint destination and
original-bundle-nonmutation contract. Intermediate trailing-space aliases need
the same negative control. This is a static counterexample, not a claimed native
reproduction; exact API/provider normalization remains for the parent harness.

Bounded remedy: reject noncanonical trailing-dot/space path components before
containment checks (or prove a filesystem-equivalent canonicalization boundary),
on both source and destination. Test literal child, case alias, trailing slash,
trailing-dot and trailing-space aliases. Assert blocked output leaves the entire
original tree unchanged, including no newly created child directory.

## R2 — Medium: preparation and Compose launch disagree on valid image IDs

Observed source:

- Producer `management_compose_bundle.py:22-24` accepts any syntactically valid
  immutable `sha256:` image ID.
- Compose launcher `Start-NexusComposeCandidate.ps1:45-51` validates the manifest
  image binding, calls the canonical planner using a fixed accepted image, then
  substitutes the manifest image into the returned plan.
- Preparation `Prepare-NexusComposePortCandidate.ps1:118-120` calls the unwrapped
  canonical planner using the actual manifest image.
- Core `Start-NexusManagementCandidate.ps1:34-40` accepts exactly two image IDs.

Concrete counterexample: a correctly generated bundle whose image ID is
`sha256:` followed by 64 lowercase `a` characters (already used by the pure
generator tests). Its normal no-consent Compose plan passes the wrapper's image
gate. Preparation at any different valid port instead receives
`image_not_qualified` from the core and returns `port_bundle_plan_rejected`,
before probing or creating output. The same discrepancy applies to any actual
otherwise-valid local Compose image outside the two historical core IDs.

This is not a request to weaken canonical image policy. Choose and document one
consistent Compose policy, preserving immutable-image binding and existing launch
scope. Add a no-Docker positive control proving that a producer/launcher-accepted
image can prepare, plus a genuinely rejected-image negative control. Failure of
that control must not be mistaken for a port or environment failure.

## Other reviewed boundaries

- Core dot-sourcing: the current dependency contains definitions and a final
  invocation-name guard (`408-413`); that guard suppresses startup when sourced.
  Its parameter defaults can overwrite caller-scope names, notably `$Port`.
  Preparation saves `$selectedPort` before sourcing and uses it afterward, so
  that specific overwrite is handled. No direct Docker/browser/token operation
  is reachable on the inspected preparation path absent replaced input code.
- Checksums authenticate neither publisher nor maliciously rewritten local
  bundles. Hash checks precede core loading, but the later dot-source reopens a
  path after the read stream closes. This is not a hostile-local-writer security
  boundary or a signed-code guarantee. No such guarantee should be added to the
  receipt.
- Fixed artifact names and restrictive path alphabet avoid manifest-selected
  arbitrary copy paths. Existing outputs are refused and writes use `CreateNew`.
- Preparation creates its marker before copying artifacts, writes the manifest
  last and removes the marker only after successful writes. The current launcher
  refuses a present marker before loading the core. An error creating the marker
  can leave an empty directory, but not a newly completed launchable bundle from
  this code path. These are source observations, not fault-injection results.
- Preparation checks the old command/port binding, fixed target 8766, one
  loopback TCP publication and manifest-resource bindings before changing the
  two selected-port fields. It preserves other decoded Compose fields rather
  than reconstructing a weaker security contract. Full structural validation of
  hostile self-checksummed Compose input is not established by these checks.
- One explicit canonical loopback probe is called; no scan, fallback or automatic
  launch appears in the helper. Availability is not leased; launch rechecks it.
- Derived input is deliberately refused. A second recovery after a later port
  conflict must start from the preserved original bundle, not the derived bundle.
  This limitation should remain explicit to avoid claiming arbitrary repeatable
  recovery.

## Suggested bounded offline cases — NOT RUN

1. R1 aliases above, asserting a blocked result and exact source-tree nonmutation.
2. R2 accepted-Compose-image case, distinct from the two historical core IDs.
3. Inject failure on an intermediate artifact copy and on final manifest write:
   verify marker retention, no source changes and marker-based launcher refusal.
4. Mismatched manifest/command/published port; extra publication; nonloopback
   host; altered file hash; previously derived input: fail before probe/write.
5. Dot-source preparation/core with a selected port other than 8765 and verify
   selected port survives parameter defaults; no Docker/browser/token hooks run.
6. Occupied chosen port: one probe, blocked, no output, no alternate-port attempt.

Earliest causes: R1 filesystem-name canonicalization; R2 adapter policy mismatch.
Neither is evidence of a held desktop/native environment defect. Critical
native/copy-failure gates remain pending; no broad install acceptance or efficiency
claim. Active/wait/token/provider cost unavailable. Parent should repair only
the affected boundaries, replay targeted native controls, and re-pin the changed
source before requesting closure.
