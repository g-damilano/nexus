# Namespace worker DNS-state isolation — independent verification — 2026-12-14

Verifier: independent subagent session (VALIDATE role), spawned from the parent
session. Scope: source-only verification of the DNS-state isolation increment
described in `namespace-worker-dns-isolation-receipt-20261214.md`. No source,
test, old record, status or register was edited by this verification; no commit
was made or authorized.

**Verdict: PASS_SCOPEDSOURCEONLY.** HEAD confirmed `e7cfac5edb118a348240513f60cae25d47765c14`
(unchanged; increment remains uncommitted in the working tree). H9 and H12
remain open; the runner contract remains NOT READY; this is not a full-product
completion claim.

## 1. What was verified (direct reads, not receipt trust)

### Fix shape and mirror equality
- `git diff --numstat`: exactly two modified source files, 7 insertions / 2
  deletions each: `src/nexus/management/namespace_worker.py` and the mirror
  `nexus/management/namespace_worker.py`. No other package file modified;
  no package file added or removed (package file counts unchanged).
- Both worktree worker files hash to blob
  `2d19b5386bb9773bb8a35505412e07d3255db48c` — byte-equal mirror confirmed.
- Pre-fix HEAD blob for both paths: `ff736709ed18c2731535ec21b2f72246f48bd0`.
- The change is a single constructor call site (worker `_run`, lines 251–253):
  `ConnectionExecutor(credentials_store=store, dry_run=False,
  ignore_redirect_gateway=False, state_path=Path(bundle.name) / "dns-state.json")`,
  plus an explanatory comment. `Path` is imported at line 18. The `finally`
  block and everything after it are byte-unchanged.

### Private path precedes the engine constructor's load
- Worker line 238 creates `bundle = tempfile.TemporaryDirectory(prefix=
  "nexus-probe-profiles-")` **before** the constructor call at lines 251–253.
- Canonical engine (`src/nexus/executors/connection_executor.py`, unmodified,
  blob `3e0a2995748c9bd6964756beff3c15a4f82188bd` in both mirrors):
  lines 346–347 give an explicit `state_path` precedence over `NEXUS_DNS_STATE`
  (349–351) and the global default `gettempdir()/nexus_dns_servers.json`
  (353); line 354 `_load_persisted_dns_servers()` therefore reads only the
  worker's private bundle path (nonexistent at construction → early return at
  544–545). No env read and no canonical fallback can occur for the worker.
- `_persist_dns_servers` (567–593) writes `{endpoint_id: [servers]}` via
  `.tmp` + replace inside the bundle; parent dir mkdir is inside the bundle.
- Canonical executor defaults/state_path/env resolution are **unchanged**
  (file not modified; both mirrors identical).

### Finally order and failure semantics (preserved, unchanged)
- Worker lines 281–285: `if executor is not None: await executor.shutdown()`
  **then** `bundle.cleanup()`; the `closed` receipt is emitted only after the
  finally completes. If shutdown raises, cleanup is skipped and no false
  `closed` is emitted — existing behavior, preserved, not "fixed".
- Cancellation: the finally awaits shutdown, then runs bundle cleanup; this is
  synthetic-owned-resource semantics in the oracle, **not** a live-cleanup
  claim. Workspace cleanup on the shutdown-failure path remains unqualified.

### Test oracle authenticity (`tests/test_namespace_worker_dns_isolation.py`,
blob `c1595eb45c9b7f153177631f7936117c9c38f97a`, 7 cases)
- The stand-in is not a kwargs-only capture: `_CapturingExecutor.__init__`
  delegates to the **real** `ConnectionExecutor.__init__` (dry_run=True) bound
  to the worker-supplied path, and `connect` invokes the **real**
  `engine._persist_dns_servers(endpoint_id, ("192.0.2.53",))`; assertions read
  the actual file bytes at the private path and check `engine._dns_state_path`
  identity plus `CANARY_ENDPOINT` absence from persisted state.
- The real engine construction has no socket/subprocess effects under
  dry_run; the runner's offline guard confirms `blocked events: []` in every
  run (mandatory guard verified, not assumed).
- Coverage matches the tasking: owned-bundle binding with `NEXUS_DNS_STATE`
  canary byte-identical and directory unchanged, global default neither created
  nor modified, both with env present and env absent (synthetic tempdirs only;
  `NEXUS_LOG_DIR` redirected before nexus import); two distinct sample profiles
  bind distinct private bundles; shutdown failure keeps isolation, propagates
  visibly, emits no false `closed`, and does **not** assert bundle removal;
  cancellation asserts shutdown-then-cleanup with a bounded `wait_for(10)` so a
  pre-fix worker fails fast instead of hanging; canonical executor
  state_path/env/default semantics asserted unchanged.
- H12-gated existing oracles (`test_namespace_probe.py`,
  `test_namespace_probe_review.py`, `test_probe_supervisor.py`,
  `test_credential_qualification_integration.py`) are unmodified in git status.

### RED capture inspection (producer files not restored by this verifier)
- `red-pre-fix-output.txt` (blob `944731905bdb783ce8364e730f010da35d4d1971`):
  `6 failed, 1 passed in 10.68s`, guard `[]`; all six failures carry
  `AssertionError: worker must pass an explicit private DNS state path` with
  observed kwargs exactly `{credentials_store, dry_run, ignore_redirect_gateway}`.
- Traceback line cross-check: the RED traceback cites
  `namespace_worker.py:247 executor = ConnectionExecutor(credentials_store=store,
  dry_run=False,` — line 247 of the **HEAD blob** is exactly that call (verified
  via `git show HEAD:...`); line 247 in the fixed worktree file is a comment
  line. The capture is consistent with actual pre-patch HEAD source.
- Independent in-memory reproduction of the RED premise (private script under
  `%TEMP%\opencode`, no repo writes): AST parse of the HEAD blob shows exactly
  one `ConnectionExecutor` call whose kwargs lack `state_path`, and the HEAD
  finally order is shutdown-before-cleanup. Output:
  `verify-red-premise-ast.txt`.
- Honest caveats recorded by the producer and confirmed present in
  `source-hashes.txt` (lines 20–25): the **first** RED run was killed because
  the cancellation oracle awaited an event the pre-fix worker never reaches;
  the fixture was then made fail-fast (bounded wait + explicit AssertionError)
  and RED re-captured. No retry expansion beyond that bounded correction. The
  cmd `%ERRORLEVEL%` parse-time artifact is documented and was corrected via
  delayed expansion.

## 2. Fresh runs by this verifier (supported interpreter/runner)

Python 3.12.10, `python -P scripts/safe_pytest.py` (packaged SRC imports
enforced; offline guard active):

| Run | Result | Guard | Native exit |
|---|---|---|---|
| `tests/test_namespace_worker_dns_isolation.py` alone | **7 passed** in 0.61s | `[]` | 0 |
| 5-file closure (isolation, namespace_probe, namespace_probe_review, probe_supervisor, credential_qualification_integration) | **122 passed, 1 warning** in 2.60s | `[]` | 0 |

The single warning is the pre-existing aiohttp `NotAppKeyWarning`
(`server.py:512`), unrelated to this increment. Counts match the producer's
evidence exactly. No full suite, no campaign, no probe-host command run.

## 3. Blob identities (recomputed by this verifier)

- Worker (both paths, worktree): `2d19b5386bb9773bb8a35505412e07d3255db48c`
- Worker (both paths, HEAD): `ff736709ed18c2731535ec21b2f72246f48bd0`
- New test: `c1595eb45c9b7f153177631f7936117c9c38f97a`
- `connection_executor.py` (both paths, unmodified): `3e0a2995748c9bd6964756beff3c15a4f82188bd`
- Producer evidence: `red-pre-fix-output.txt` `944731905bdb783ce8364e730f010da35d4d1971`;
  `green-post-fix-output.txt` `ffb26490cf56b1440c9b685fa4a51749967f16a9`;
  `dependency-closure-output.txt` `90b170f44ff307cf99a93b77ae80bde3abae9167`;
  `minimal-diff.txt` `8424973233a7d5d95655e28a16650f8d2824c230` — all match
  `source-hashes.txt`.

## 4. Residual observations and holds

- `minimal-diff.txt` is UTF-16LE (PowerShell redirection artifact); content is
  correct and matches the actual two-file diff, but the encoding is atypical
  for evidence. Non-blocking; noted for future capture hygiene.
- Preserved-unqualified items (unchanged by this increment): workspace cleanup
  on the shutdown-failure path; installed Linux netns execution of
  `LinuxNamespaceProbe`; runner contract NOT READY; H9 (UI-chain STOP) and H12
  (seven AMBIGUOUS failures, sealed-evidence re-freeze) remain open.
- No deployment, live VPN, Docker/SSH, credentials, browser or host-path
  activity occurred in this verification. Untracked files from other sessions
  were not touched. The increment remains uncommitted for the parent session.

## 5. Evidence index

`docs/web-control-centre/evidence/namespace-worker-dns-isolation-independent-20261214/`:
`verify-new-oracle-output.txt`, `verify-dependency-closure-output.txt`,
`verify-hashes-and-diff.txt`, `verify-red-premise-ast.txt`.
