# Independent bootstrap source and refusal-recipe review

Decision: **ACCEPT_SCOPED_BOOTSTRAP_CONTAINMENT_SOURCE**

Decision: **ACCEPT_SCOPED_BOOTSTRAP_REFUSAL_RECIPE**

Scope: static pre-execution review only, independent of the producing session. No actual failure replay or usable bootstrap was run. These decisions do not accept an installed application, image, publisher trust, desktop interaction, protected access, or end-to-end installation.

## Reviewed identity and checks

- Repository: `G:/NexusQualification/integrate-ux-docker-v1`.
- Local HEAD readback: `6c16bd1d9507d070dbb1bb22a24c5c55e57fb476`.
- Candidate creator SHA-256: `7f61da21ce72f5e0c71c7633ec2920b7094ebcc6b63f0346c454cf86dd168769`.
- Manager SHA-256: `711b6937a63a37ac46e719006e94dffb2054d68384842b01ec26a67b300ed72f`.
- Baseline creator bytes obtained by read-only `git show`; SHA-256: `9e748d1934b79556b789c01daffeecae22f89834dde3c5ddc4507a4f26895c3e`.
- Offline Python 3.12 `-B -P` check: recipe AST parses; both source pins match; normalized candidate bytes equal baseline with only the original dot-source removed and the nested bootstrap try/catch inserted. No import or execution of the recipe.
- Worktree status showed the modified creator and untracked bootstrap evidence directory. No unrelated work was modified. No remote readback was performed by this reviewer.

## Source assessment

The creator captures original CLI intent before loading dependencies. Source/manager location selection and defaults are unchanged. Moving the load past three function declarations executes no function body. Their helper references are resolved when called; no new initialization prerequisite or hidden creator action is introduced.

The first statement of the new inner try is the original `. $manager`. The real manager captures its own request, then dot-sources its core before defining later helpers. Missing manager/core, a terminating controlled manager error, or a core parse error therefore reaches the new catch before creator mode dispatch. The catch depends on no manager helpers, emits fixed JSON with `BLOCKED`, bootstrap phase, exit code 1 and four false authority/resource/verification flags, and exits immediately. It does not serialize `$_` or continue with partial definitions.

The manager's final dispatch remains guarded against dot-sourcing. The original captured creator request is still used after successful loading. Mode handling, consent, image choices/defaults, source lookup, key/capsule logic, later bundle reload, live gates and desktop paths are untouched. Acceptance is for containment of these early terminating dependency failures, not arbitrary manager execution or a guarantee about all pre-try/parameter-binding failures. A malicious or usable manager can execute code; this patch is not a trust boundary or sandbox.

## Recipe assessment

Reviewed `docs/web-control-centre/evidence/first-access-bootstrap-v1/replay.py` and its `source-pins.json`.

- Creates only the fresh `G:/NexusQualification/first-access-bootstrap-v1/entries` tree; an existing root refuses rather than reusing evidence.
- Baseline comes from exact historical Git bytes before the parent audit hook, without rewriting tracked files.
- The case matrix contains exactly two baseline missing-manager cases and eight candidate cases: missing manager, missing core with the real manager, controlled throwing manager, and malformed core with the real manager; each uses check and approve CLI modes.
- Every fixture lacks a usable manager/core pair. The fallback manager location in each case is also unpopulated by this recipe. The real manager fails at its core load; the malformed core cannot execute. No fixture can reach Docker, metadata, authority/key creation, COM, token handling or desktop dispatch through the inspected source.
- Parent audit allows the exact current PowerShell command, executable, cwd and environment for at most ten children; socket/system/other subprocess attempts in that parent are refused. This is not child-process or OS-wide confinement.
- Fresh bundle/evidence outputs must remain absent. Baseline requires exit 1, empty stdout and canary-bearing stderr. Candidate requires exit 1, empty stderr, canary-free parseable JSON, exact key set, fixed outcome/code/phase and false flags. Recovery text is fixed in reviewed source; the recipe checks its presence, not exact equality.
- Child stdout/stderr are retained locally, while public results contain normalized case facts rather than raw stderr. This review did not inspect private evidence or qualify filesystem ACLs.
- Timeout/start failure writes an uncertainty marker and raises; no retry or kill is requested. A timed-out child may remain alive: stop the affected scope and reconcile separately, without treating the case as passed.
- Before/after source pins and the exact-ten count guard successful completion. No existing instance or prior positive image replay acquires authority from a changed creator hash.

These observations support one bounded actual negative-entry replay at the reviewed identities, not a full valid approved creation. Acceptance must be reopened for recipe/source changes or usable dependency fixtures. Actual Windows PowerShell behavior and output remain to be demonstrated by that replay.

## Protected limits and process

Read the project handoff, deployment specification, design baseline and bounded approach-validation directive. Exact private methodology/native authority was not independently recovered in this deliberately source-only review; no native-method certification is asserted. Earlier reported 25/95/23 test populations were not replayed or adopted as this review's results. G00/G17, publisher trust, human/GUI, installed/full end-to-end and live-operation holds remain unchanged. The held desktop scope is neither exercised nor bypassed.

Selected action: independently review a concrete early private-path/stack disclosure repair and its negative-only recipe. Alternative: repeat unchanged positive creator/image tests; not selected because it would expand authorized execution and would not directly discriminate the bootstrap gap. Cost evidence: one offline Python parse/pin/delta check plus source/document reads; active time, tokens and monetary cost not measured. No efficiency or product-convergence claim.

Only this external review file was written. No production edits, agents, recipe execution, Docker, COM, network, token/key access, desktop operation, commits or publication were performed.
