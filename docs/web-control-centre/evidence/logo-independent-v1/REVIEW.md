# LOG-O independent review — RECOMMEND ACCEPT_SCOPED

**Independently qualified source plus producer-installed shipping independently
evidence-reviewed, NOT independently replayed shipping.**
Source `8057b732e923cee7fc2ea3dab1f26024e53ceefb`;
shipping evidence `48530d7cd92c4a04652966ed3e6370e3048bce96`;
exact base `3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4`.
This is explicit trusted Python ownership, not default activation or viewer work.

## Independent execution

**6 passed/4.08s, exit0, guard[]**, one first-attempt execution. Outer elapsed
4.937s is not active time/cost. Outer Loguru error headers0/closed-stream markers0.
Outer stderr nonempty: existing pytest-asyncio unset fixture-loop-scope
deprecation warning retained. Private raw logs and synthetic values are excluded.

Unchanged selected nodes from `tests/test_runtime_log_owner.py`:

1. `test_owned_startup_retry_api_shutdown_and_idempotent_cleanup`
2. `test_ordinary_attach_failure_closes_partial_handle_and_preserves_identity`
3. `test_downstream_startup_failure_standard_cleanup_detaches`
4. `test_shutdown_failure_or_cancellation_always_detaches_original_identity[False]`
5. Same node `[True]`
6. `test_both_arguments_rejected_before_manager_or_state_effects`

Actual app freeze/startup/cleanup and aiohttp dispatch, no listening socket.
Real controlled executor retry preserves result/calls, API privacy and source
snapshot. Control shutdown observes attached source, emits final retry, then own
close leaves detached retained sequences1,2. Repeat cleanup adds neither shutdown
nor close; unrelated handler still receives a later record. Ordinary failure
after real attachment closes its handle and preserves exception identity.
Downstream startup failure leaves attachment until explicit cleanup, which shuts
down once and detaches. Shutdown RuntimeError and CancelledError preserve original
identity and still detach; repeat cleanup does not repeat control. Ambiguous
arguments reject before manager/state effects.

Inputs and selection frozen before replay. `replay-plan.json` contains exact
absolute nodes, flags, cwd, environment and frozen-input hash; `execution.json`
contains sanitized counts/results. Reproduction from owned root:

```powershell
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logo-independent-v1/recover.py
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logo-independent-v1/run.py
```

Original safe_pytest/import-owner check, `-p loguru` and original cleanup plugin;
fresh external G-owned LOCALAPPDATA/Temp/opencode,TEMP/TMP/cache, bytecode off
before imports. Launcher creates synthetic library/state/log cwd. No capsys
fixture, logger reconfiguration override, new fixture/framework, dependency
installation, oracle weakening, repair/retry or safety-block workaround.

## Source/custody and ownership assessment

- Paired server SHA256:
  `2b570d97272cb54d2824d27f679884306a13dc1629fb34f2dc5eba58e2f71915`
- Owner tests:
  `9c600ed05fc1287c2aeaa9ac8eb71be9bc6ea28e35c20e4e6a078e6859575f06`
- Current closed inventory delta:
  `1160a6f423c7289acc3ec4d08f393c66ceaffa63dad766c5fd1fc56987a4b7b3`
- Unchanged qualified LOG-R:
  `883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230`

Binary LF immutable Git recovery, command-local exact parent trust and
core.commitGraph=false. `custody.json` proves exact94 source/root blob equality,
only server changed versus base, other93 unchanged, unchanged Management,
protection middleware, API runtime-read handler and original cleanup function.
Shipping commit adds only wrapper/results and appends receipt; source/tests
identical to independently replayed source commit. No source changes after freeze.
Old UI-I/LOG-R/LOG-A proofs are not rewritten; current executable closure adds
only the hash-pinned server replacement chained to the prior immutable delta.

Constructor rejects simultaneous source/backend before manager construction,
otherwise preserves port checks. New backend opt-in lazily constructs the exact
qualified source without attaching; Management retains its existing strict type
check. No backend discovery/readiness probing or Logger configuration.
Startup attach validates canonical exact backend through unchanged LOG-R.

Default/borrowed branch retains original on_cleanup callback and no owned-source
close. New mode registers only cleanup_ctx, avoiding duplicate control shutdown:
ordinary attach Exception explicitly closes and reraises before yield; after
yield, same control shutdown runs before source close in finally. No API read,
logout or rejection owns subscription. Invalid backend/no-reflection,
default/borrowed and auth/logout invariants were source-reviewed and carried
producer cases, not all independently rerun. No engine/producer/retry/API/auth/
bootstrap/CLI/UI/config/env defaults changed.

Actual pinned aiohttp3.14.5 web_app.py:593–601 registers an exit only after
successful __aenter__, explaining explicit pre-yield close. Lines603–614 collect
ordinary errors and cancellation and reraise a sole original object; exhausted
async-generator context does not repeat shutdown. Application.cleanup:474–483
also handles registered contexts after an unfrozen/failed startup.
AppRunner source:415–425 starts app before freeze and delegates cleanup to app;
BaseRunner.cleanup:324–331 calls app cleanup even when setup failed, PROVIDED
the caller invokes runner.cleanup. No AppRunner execution was needed for the
named scope, and no omitted-cleanup automatic guarantee is inferred.
Dependency file hashes are recorded; this is pinned-version evidence.

Ordinary close failure itself can supersede an attach/shutdown exception; no
universal multiple-failure identity guarantee is claimed. Kill/fatal attach
interruption, omitted standard cleanup and external backend reconfiguration
remain unqualified. Before-startup API state may truthfully be detached200;
normal server serves only after startup. Only owned cleanup idempotence is
qualified; original default/borrowed callback behavior is not relabeled globally
idempotent. Ordinary Loguru import initialization is not universal import purity.

## Installed shipping evidence review

Wrapper SHA256:
`f672b7d380dd7a61d0f94ed78048d0d6cfddc97599416f2dde59bb51d78a84a3`.
It retrieves immutable base LOG-A recipe, verifies raw SHA256
`ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc`,
and enforces one occurrence for each of exactly five bindings: source commit,
parent, expected server hash, test filename and node. Static binding review
confirms no guard/import/test/inventory changes. Recovered recipe was NOT run.

Carried recipe builds exact Git package bytes, verifies94 identical paths and
only-server delta, offline installs fresh target, verifies wheel/target sets and
member bytes plus five entries. It sets canonical safe_pytest module.SRC to
installed target before Nexus imports; guard and collection ImportCheck use that
variable. Literal src/nexus banner is stale, NOT proof of import ownership.
Trusted fresh --source checkout supplies unchanged test/launcher files.

Producer wheel SHA256:
`b71c34849dfd54c955d6b43bc2257519aa244a1af8384597acf3120821a64ae8`.
Reported installed original owned node:1 pass/3.99s, exit0,guard[], outer logging/
closed-stream0. Exact94/other93/five-entry assertions and full original owned
startup/final-retry/API/idempotence assertions are carried producer shipping
evidence reviewed here, NOT an independent wheel/target hash or installed replay.
No universal empty-stderr claim. Shipping evidence is sufficient for the bounded
installed owner seam without another build or addendum cycle.

## Carried populations, holds and frontier

Producer baseline2 pass/4.22s and affected12 pass/4.81s are separate overlapping
populations (10 new owner +1 borrowed seam +1 closure). Independent6 are a subset;
installed1 repeats an owner case. Do not sum these as unique new coverage.
Prior LOG-R14/API6, source privacy/auth and evidence-reviewed installed scopes
carry unchanged. No47/38/213/369/full/component replay. Previous ignored-bytecode
custody failure remains preserved elsewhere; no operator artifact was deleted,
quarantined or excluded. Fresh owner worktree custody is not an oracle repair.

AGENTS/handoff/goal/lean-unit/approach recovered. Owner's private directive/native
recovery remains carried; no new independent private authority access or native
certification. Structured bounded review only; G00/G17/latest native/full D02
remain HOLD. Selected six changed lifecycle seams over full cohort or a redundant
runner case. Actual active/wait/tokens/provider/compute UNKNOWN; no efficiency
claim or product convergence inference.

Recommend parent integrate/publish this explicit opt-in source-owner scope.
No default CLI/source activation, viewer/handoff/auth expansion, actual network,
VPN, real profiles, Docker/browser/GUI, live/human/security/ordinary deployment
or whole-product acceptance. No subagents, owner/canonical edits, push or
publication by reviewer. Parent retains coherent integration/remote/index gates.
