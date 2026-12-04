# LOG-O v1 — explicit source-owner startup/cleanup contract

Frozen input `3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4`, owner
`work/runtime-log-owner-v1`; fresh worktree, ignored parent artifacts untouched.
Boundary: ONLY mirrored management/server.py production changes. Qualified
LOG-R/LOG-A, Logger, engine, auth, bootstrap/CLI/UI and remaining93 members carry
unchanged. No source/default logging activation or backend discovery.

## Owner interface and invariants (before code)

`create_app(..., runtime_log_source=None, runtime_log_backend=None)`.
Both non-None → fixed ValueError BEFORE Manager/state/lifecycle effects.
None backend preserves existing default/borrowed behavior and original cleanup
callback: default503; borrowed caller alone owns subscription.
Explicit backend → lazily construct one exact qualified RuntimeLogSource, pass
it through existing Management hook. Constructor does not attach. Embedder must
provide an already configured canonical Loguru backend; no readiness inspection,
Logger/get_logger/configuration/global removal. Invalid type fails at startup
with existing fixed TypeError, no untrusted value str/repr.

One aiohttp cleanup_ctx attaches on startup FIRST. Ordinary attach failure
explicitly attempts own close and reraises original exception unless close itself
fails. Framework does not register exit for a context failing before yield.
After yield: call same manager.control.shutdown EXACTLY ONCE, THEN own-source
close in finally, including shutdown error/cancellation. Final shutdown retry log
must remain observable. No duplicate separate manager cleanup callback in owned
mode. Repeated actual app.cleanup must not repeat shutdown/close. Subsequent
startup-handler failure requires standard app/runner cleanup; no claim that this
survives process kill, fatal interruption during attach, skipped owner cleanup or
external handler reconfiguration.

Owned before-startup source is honestly detached200 (normal server serves only
after startup). Reads/logout/auth rejects never change subscription. Existing API
closed schema/secret boundary unchanged; no service execution or real network.

## Acceptance and stop

Baseline two current API cases (unconfigured and real borrowed retry) BEFORE edits.
New approximately8–12 cases: construction no attach; actual configured backend/
controlled retry→startup→authenticated snapshot→shutdown final retry→detach and
other handlers survive; both args early; invalid backend no repr; ordinary attach
failure explicit close/original identity; downstream failure + standard cleanup;
shutdown exception and CancelledError identity with close; repeated cleanup;
reads/rejected reads/logout cannot detach; default/borrowed shutdown seam.
Existing Borrowed API case replay only as directly affected cleanup seam, not
full source/API/UI populations. Actual aiohttp freeze/startup/cleanup, no sockets.

Exact94 closure gets one new hash-pinned delta chaining immutable LOG-A proof,
only old-server→new-server, all other93 unchanged and exact paired inventory.
No proof rewrites/wildcards. Freeze source/test/proof before replay; unexpected
critical product/tool/safety failure STOP with actual atoms and NOT_RUN suffix.
Only routine fixture locators preauthorized; no oracle evolution.

Commit source/tests/receipt locally FIRST; then one fresh offline wheel/installed
owner case, rebind existing LOG-A recipe at exact candidate SHA using only closed
binding replacements. No new framework/rebuild of image/deps/browser.
Parent owns independent review, integration, push/readback/index/main.

Recovered AGENTS/handoff/goal, current LOG-A contract/receipt/status and relevant
source; known lean-unit/APPROACH rules carry. Pinned private directive rehashed
8e0522..., recovered-original CALR_ROUTE/RVR hashes separately verified.
Single-agent structured requirements/architecture/counterexample substitute;
latest/native G00/G17 HOLD. No private source copied. Selected explicit owner
over NO_CHANGE (missing lifecycle) or automatic global attach (violates defaults).
Cost/active/wait/tokens UNKNOWN; no efficiency claim. Viewer/auth/handoff/live/
human/security/whole-product acceptance remain separate holds.
