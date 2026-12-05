# Independent repaired-source/native and final-evidence review

Date: 2026-12-05.

**Verdict: ACCEPT_SCOPED_PORT_RECOVERY** for helper SHA-256
`2d3f172ea1c2f32b7a1cde24cde2c98e8647b4c6ec15f1295158e5dd1cd3c4ab`.
Both demonstrated defects are resolved within the explicitly bounded local
Compose artifact-preparation scope. No owner source change was made by reviewer.

## Independent native verification

Windows PowerShell **5.1.26100.9818**, CLR **4.0.30319.42000**, 64-bit.
Both invocations used the fixed System32 interpreter with
`-NoProfile -NonInteractive -File`, no policy override.

First, ran the parent adapter only after verifying its exact custody hash:
`e9445ea240adef1838b3188cff85ae3d6ae2685e27bd5501c435bc6742bf1191`.
The adapter read the original witness pinned to
`52eb48b534855ad7c67f134410dd0e601308279afb79d7c083c1c963cf92743c`.
It made exactly one input-bundle binding and one helper-pin binding, explicitly
omitted the known scope-broken R2 row, and relocated Root via the parameter.
Original normal/dot/space case bodies and full-tree observations were retained.
Adapted witness SHA-256:
`0a82187277a96b79ca9bfe2a74f2e3b7d6388dd49bc41d30aa3b244478d31a40`.
This is **not an unchanged original full-script pass**.

| Independent case | Actual result | Source tree unchanged |
|---|---|---|
| Original normal/disjoint output | `PREPARED`, selected port 64939 | true |
| Original intermediate trailing dot | `BLOCKED / port_path_rejected` | true |
| Original intermediate trailing space | `BLOCKED / port_path_rejected` | true |
| Original R2 outside-image fixture, new oracle | `PREPARED`, selected port 51360 | true |
| Heldout source trailing-space spelling | `BLOCKED / port_path_rejected` | true |
| Heldout reserved device with extension `CON.txt` | `BLOCKED / port_path_rejected` | true |

Dot/space outputs and canonical source children were absent before and after.
Before/after snapshots include directories, including empty ones, not just files.
The adapter completed exit0 with three rows, no failure and empty forbidden array.

Then ran reviewer-authored `VERIFY-R2-AND-CUSTODY.ps1`. It adapted the original
R2 continuation pinned to
`ed7a6df5d15364b486fdce1450eca2476df9435eda03c31c8d14a7651074d083`
with exactly one new input-bundle replacement and one helper-pin replacement;
Root relocation was the existing parameter. No R2 case body was dropped.
The wrapper imposes the **new explicit oracle**, rather than reusing the old
expected rejection:

- Actual preparation `PREPARED / exit0`, output exists.
- Actual Compose image, image label and manifest image remain the outside
  immutable image `sha256:` plus 64 lowercase `a` characters.
- Input checksums and bindings valid; raw canonical planner still returns
  `BLOCKED / image_not_qualified`; Compose descriptor control is `PLAN_ONLY`.
- Source tree unchanged, all three port bindings exact.
- Every other Compose field and manifest field exact after reversing only the
  declared port, Compose digest and derivation changes.
- Copied scripts/README byte-identical; parent digests/previous port exact.
- Launch authorization/health/persistence remain false in captured preparation.

The R2 verifier completed exit0. Its complete source/test/oracle/evidence custody
is `independent-results-and-custody.json`. It also records both heldout results.
Four own loopback ephemeral reservations (64939,64940,64941,51360) were stopped
before preparation and recorded stopped=true. No scan, retry or leased-port
assumption. Original/failed resources in earlier roots were not altered.

## Repaired source review

`Assert-NexusPortPath` now rejects requested component trailing dots/spaces and
reserved device basenames before `GetFullPath`, before directory creation.
Checks apply to input and output paths and retain the reparse/containment checks.
The original observed space mutation is prevented at its earliest boundary.

Preparation uses the same accepted-image planner call as the existing Compose
wrapper solely for descriptor name/port validation. It never replaces the actual
manifest/Compose image. The core source and two-image gate are unchanged:
`c7037772dbcebab5c134ced5a5caa9550c788aec8191d83ecb16689c2ef8e507`.
Compose launcher is unchanged:
`5a2aeb002431374c200265570283633349607b2b0796997e14d4a96bc3a06f30`.
Generator remains unchanged at
`80d2bcb1c693609f2a2352f7625f67bdf173f357c40e1b8d717800d57381f560`.
PREPARED remains artifact preparation, not image availability, trust or startup
authorization. No new policy layer or application behavior was added.

Marker ordering, fixed artifact names, CreateNew writes and canonical one-port
probe remain. Current launcher refuses a marker before descriptor/core loading.
Local hashes are custody, not publisher authentication; hostile concurrent local
writers are not an established security boundary.

## Final parent driver/evidence review — producer-attributed

Independently checked all eight `source_files`, six public input files and four
output hashes/byte lengths against `repaired-custody.json`.
Custody hash:
`885d235fd8b58dc1b0d94a61b8291393e2b4bee28fdb609232c47e4e75424092`.
All comparisons passed. No private stdout/stderr, wheels, app state or retained
runtime resources were opened.

Reviewed native28 driver: full-tree oracle includes directory records, with an
explicit empty-directory sensitivity negative control; actual source-space fix
is not accepted via a file-only oracle. The producer results report 28 passing
rows and original unchanged. Injected manifest-write failure is clearly a test
writer replacement, restored afterward; not an unmodified successful copy.
Zero Docker/start/token/browser fields are source/harness declarations, not
instrumented OS-wide counters.

Reviewed CLI driver hash:
`92d2270e5b765c65e846e4b121eebc158d633f8ba083a2b3f606fd49ea9cd0cd`.
Its three fixed call sites use Prepare, derived Start without ApproveCreation,
and a complete valid copied bundle plus marker. Audit hook admits only the
currently declared command, exact interpreter/argv, cwd, environment object and
at most three parent Popen events. It refuses listed parent network/process
events after the owned selection reservation closes. Child exit/outcome and
chosen URL/port are checked; complete Compose and manifest preservation and
original tree nonmutation are checked.

Producer CLI facts report exactly:
`PREPARED/0`, `CONSENT_REQUIRED/2`, `BLOCKED/1`, three exited children, guard[].
The complete marker fixture avoids a missing-manifest false positive. Reviewed
fixed core branches return before Docker on no-consent and before core loading
on marker rejection. The audit hook is **not inherited child instrumentation or
an OS-wide audit**. No broader zero-operation proof is inferred.

The producer's original18, repaired27, final28, generator13 and actual CLI3
results are **not independent reviewer executions**. No all28 or CLI-child
replay was performed here. Their overlapping populations are not summed as
unique product cases. Existing93 wheel metadata provenance, current95-source
nonchange and no rebuild are producer-attributed; reviewer read no wheel/private
provenance and assigns no new application acceptance.

## Preserved history and qualification ceiling

The initial static dot prediction remains **refuted** for the original native
spelling/environment. The initial trailing-space case remains a **confirmed**
blocked-result empty-source-child mutation, with unchanged original file hashes;
not a successful launch/security-setting bypass. The first witness's exit1 scope
bug remains a harness failure, not relabeled pass; separate original R2
continuation remains the pre-repair mismatch evidence. Those artifacts were not
overwritten or cleaned.

Freeze `5e9b54da` is parent-attributed; no Git metadata command was needed in this
review. Acceptance binds to the exact source/test/input/evidence byte hashes,
not an independently verified commit or future edits. Serial publication and
exact remote readback are the parent's still-separate obligations.

Fresh writes were only under this reviewer-owned root. Input bundle was read
only for its six public files and copied before mutations. Process-local
breakpoints in original path/R2 bodies observed empty forbidden arrays; heldouts
use inspected early path-rejection branches without those breakpoint guards.
These are not an OS sandbox or an OS-wide activity proof. No Docker, HTTP,
browser, token, management startup, owner edit, push, subagent or permission/policy
bypass was requested or performed.

This accepts bounded explicit source-free port recovery and its failure
nonmutation/consent seam only. Full install, image acquisition/publisher trust,
protected first access, alternate-port Docker/app startup, live service,
accessibility/human acceptance, native methodology and prior desktop gates remain
separate holds. Actual cost/active/wait telemetry unavailable; no efficiency claim.
