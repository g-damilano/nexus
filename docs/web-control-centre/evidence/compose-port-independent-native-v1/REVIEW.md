# Independent native witness — DEP-PORT, pre-repair

Date: 2026-12-05. **Changes requested, narrowed by actual native evidence.**
This report supersedes the initial static R1 prediction where they differ.
No production repair was made by this reviewer.

## Actual outcomes

Windows PowerShell **5.1.26100.9818**, CLR **4.0.30319.42000**, 64-bit.
Native invocations used `-NoProfile -NonInteractive -File`, with the working
directory and child TEMP/TMP under this fresh reviewer-owned G: root.

| Case | Actual preparation | Output exists after, literal spelling | `source\derived` after | Source tree changed |
|---|---|---:|---:|---:|
| Normal disjoint output | `PREPARED` | true | false | false |
| Intermediate trailing dot | `BLOCKED / port_destination_not_disjoint` | false | false | false |
| Intermediate trailing space | `BLOCKED / port_bundle_invalid` | false | **true** | **true** |
| R2 immutable outside-image control | `BLOCKED / port_bundle_plan_rejected` | false | false | false |

All source fixtures, outputs and partial directories are retained. No cleanup,
alias retry, production write, Docker operation, application startup, HTTP request,
browser or token operation was performed.

### R1: dot prediction rejected; space mutation confirmed, narrowly

Original dot witness:
`trailing-dot\source.\derived`.
Actual `[IO.Path]::GetFullPath` returned `trailing-dot\source\derived`.
The helper rejected the canonical child correctly. **The initial claim that this
dot witness bypasses containment is refuted on the actual qualified environment.**

Original space witness:
`trailing-space\source \derived`.
`GetFullPath` preserved the intermediate trailing space; the lexical child check
did not match. The helper returned `BLOCKED`, but the after snapshot and independent
directory read show a new **empty** directory:
`trailing-space\source\derived`.
Before snapshot has six original files; after has those same six file hashes and
that additional directory. No original file content changed. The literal
space-spelled destination tested absent both before and after.

**Confirmed defect:** preparation can mutate the original source tree despite
the disjoint-output/nonmutation contract. This is not a successful malicious
derived bundle, security-setting change or launch bypass. The newly created
empty directory has no incomplete marker, but is not launchable. Severity is
**medium for this observed failure**, rather than the broad high-severity static
prediction. The likely originating boundary is inconsistent path interpretation
between `GetFullPath`, PowerShell directory creation and .NET artifact writes.
No hidden exception cause is asserted beyond the captured public code/result.

Recommended bounded repair: reject noncanonical trailing-dot/space components
before filesystem operations, or establish a proven equivalent canonical path
boundary. Preserve the dot case as a passing negative control and the original
space spelling as the failing witness. No broad redesign is justified.

### R2: actual preparation disagreement confirmed

`r2-control-complete/source` is a fresh six-public-file fixture. Only its Compose
image, matching image label, manifest image and Compose checksum were altered.
Image: `sha256:` followed by 64 lowercase `a` characters.

Native observations in `r2-control-complete/RESULTS.json`:

- Immutable image syntax: **true**.
- All manifest artifact checksums: **true**.
- Compose/manifest image binding and label binding: **true / true**.
- Direct canonical core plan: `BLOCKED / image_not_qualified`.
- Control using the Compose wrapper's exact core-call/image-substitution policy:
  `PLAN_ONLY`, with the outside image retained.
- Actual preparation: `BLOCKED / port_bundle_plan_rejected`.
- Output absent; source tree unchanged.

The policy control executes only the same planner call/substitution as the
launcher; **the full Compose entry script was not sourced or executed**.
This validates the reported policy mismatch, not actual launch of an available
image or image trust. Preserve immutable binding; reconcile the helper and
current Compose policy explicitly rather than silently widening the core policy.

## Preserved first run and harness interruption

`WITNESS.ps1` and `RESULTS.json` are the unchanged first witness and first results.
The first invocation exited 1 **because of a harness scope error after capturing
the three path cases**, not because the native path rows were missing:
`Get-NexusLaunchPlan` was unavailable after the helper's function-local dot-source
returned. The initial R2 fixture/before snapshot is retained, but it has no
completed R2 result; no result is inferred for that interrupted control.

`R2-CONTROL.ps1` is a separate continuation, not an overwrite. It uses a fresh
`r2-control-complete` fixture and loads core definitions at the harness scope.
It completed with exit 0 and captured the R2 results above. The path witnesses
were **not** rerun. First-run harness failure remains visible in `RESULTS.json`.

For post-repair replay preserve `WITNESS.ps1` byte-for-byte; only its Root
parameter may relocate its fixture tree. Its old helper-hash pin deliberately
requires a separately declared candidate-identity adaptation before running a
repaired helper; do not silently overwrite the original witness. Likewise its
known final comparison-scope limitation remains part of the original evidence.
A repaired replay driver should reuse the exact space/dot inputs and oracles,
with candidate-hash adaptation recorded separately, rather than claim an
unchanged full-script pass.

## Scope, custody and guards

Parent reports frozen local commit `d8fa4778`; exact HEAD confirmation via
authorized `git rev-parse HEAD` was attempted once and refused by Git's dubious
ownership check for the external worktree metadata. No safe.directory exception
or other permission/configuration bypass was attempted. Commit identity therefore
remains parent-supplied; exact executed file hashes below are independently checked.

Input reads: only the six public descriptor/script files in
`G:/NexusQualification/compose-port-native-v1/input-bundle`.
Every mutation/execution used a fresh copied fixture under this report's root.
No producer bundle, owner source, private state/log, wheel, old lab, retained
resource or held desktop/UI-first-access path was modified or exercised.

Executed helper SHA-256:
`93f7b09d927d4a4ca10a7cf8553feef61ba9667c5d417c35c2f50f3c14c38325`.
Executed canonical core SHA-256:
`c7037772dbcebab5c134ced5a5caa9550c788aec8191d83ecb16689c2ef8e507`.
Both scripts check copied-file hashes before invocation. Per-fixture before/
after JSON includes all six public file hashes. Producer Compose launch script:
`5a2aeb002431374c200265570283633349607b2b0796997e14d4a96bc3a06f30`.

Witness script SHA-256:
`52eb48b534855ad7c67f134410dd0e601308279afb79d7c083c1c963cf92743c`.
R2 continuation SHA-256:
`ed7a6df5d15364b486fdce1450eca2476df9435eda03c31c8d14a7651074d083`.

Own IPv4 loopback ephemeral reservations were stopped in finally blocks before
preparation; they are port selection, not leases. First invocation recorded four
reservations (52566, 52567, 52568, 52569), all stopped=true. The fourth belonged to
the interrupted R2 control. Continuation reservation 59046 stopped=true.
No port was scanned or retried.

Process-local command breakpoints guarded Docker, application startup, browser,
HTTP and storage-check entry functions. Captured forbidden-command arrays are
empty. Fixed inspected source paths and the invoked functions show no application
or Docker startup on this path. **These are process-local guards, not an OS
sandbox, OS-wide process audit or proof about unrelated host activity.**

## Handoff

Repair eligibility: R1 space-path mutation and R2 planner-policy mismatch only.
Retain dot normalization as a successful rejection. Native results are bounded
artifact-preparation evidence, not a broad install, alternate-port Docker startup,
publisher authentication, protected first access, live VPN or release acceptance.
Prior desktop and private/native-method holds remain unchanged.

No old 18-case replay, subagents, push or owner edits. Actual cost/active/wait
telemetry unavailable. Earliest harness failure is separately attributed and
preserved; no weakened oracle or synthetic pass count replaces it.
