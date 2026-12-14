# Namespace worker DNS-state isolation receipt — 2026-12-14

Increment: canonical DNS-state contamination gap in the private namespace worker.
Branch: feature/web-control-centre-v01 working tree. HEAD at increment start and end:
`e7cfac5e` (no commit made for this increment; none authorized in the tasking).
Interpreter: Python 3.12.10. Runner: `python -P scripts/safe_pytest.py` (packaged SRC
imports enforced; offline guard active; **blocked events: []** in every run).

## 1. Defect (confirmed by direct source read)

`src/nexus/management/namespace_worker.py::_run` created a worker-owned private
bundle (`tempfile.TemporaryDirectory(prefix="nexus-probe-profiles-")`) and
constructed the canonical `ConnectionExecutor(credentials_store=store, dry_run=False,
ignore_redirect_gateway=False)` **without `state_path`**. The executor then resolved
`_dns_state_path` from inherited `NEXUS_DNS_STATE` or the shared global default
`tempfile.gettempdir()/nexus_dns_servers.json` (connection_executor.py:346–353).
A network namespace does not isolate the filesystem, so the worker could:

- **write** probe DNS metadata into a path shared with the main runtime or other
  workers (canonical-state contamination), and
- **read** inherited persisted DNS state (`_load_persisted_dns_servers`, line 354),
  importing another attempt's servers into the probe.

## 2. Fix (minimal; one constructor call site)

`src/nexus/management/namespace_worker.py` now binds the executor DNS state to the
attempt's private bundle:

```python
executor = ConnectionExecutor(credentials_store=store, dry_run=False,
                              ignore_redirect_gateway=False,
                              state_path=Path(bundle.name) / "dns-state.json")
```

- The inherited `NEXUS_DNS_STATE` / global default can never be read or written by
  the worker; the explicit path takes precedence (executor lines 346–347).
- `_persist_dns_servers` writes `{endpoint_id: [servers]}` via `.tmp` replace inside
  the bundle; the existing `finally` removes the file with the bundle
  (`bundle.cleanup()` after `await executor.shutdown()` on normal completion and
  cancellation).
- **Cleanup-policy preservation:** the existing finally sequence and its failure
  semantics are unchanged. When `executor.shutdown()` raises, `bundle.cleanup()` is
  skipped exactly as before; no new cleanup framework was introduced.
- Mirror `nexus/management/namespace_worker.py` is byte-equal
  (blob `2d19b5386bb9773bb8a35505412e07d3255db48c` for both paths).
- No other source file was modified (`git status`: only the two worker files,
  the new test, and this receipt/evidence are new). Parked work and other sessions'
  untracked files were not touched.

## 3. Authoritative behavior: RED → GREEN

New oracle: `tests/test_namespace_worker_dns_isolation.py` (blob
`c1595eb45c9b7f153177631f7936117c9c38f97a`). The executor stand-in performs the
**actual engine write** `ConnectionExecutor._persist_dns_servers(endpoint_id,
("192.0.2.53",))` against the worker-supplied path — the same call the canonical
runtime makes at connection DNS resolution — so assertions bind real engine state
IO, not constructor shape alone. Synthetic registry/inventory profiles use actual
`VPNRegistry`/`ProfileInventory` hashes; protocol stdin is a single synthetic
`close` message; `_isolated` is patched (namespace check itself is out of scope
and remains held).

| Scenario | Assertion focus |
|---|---|
| `test_worker_binds_dns_state_to_owned_bundle_and_leaves_canonical_untouched[Unclassified/Reserved]` | state_path parent owns the frozen profile (`is_relative_to`), prefix `nexus-probe-profiles-`, engine payload `{endpoint_id: ["192.0.2.53"]}` at the private path, `NEXUS_DNS_STATE` canary byte-identical and directory unchanged, global temp default neither created nor modified, shutdown-then-cleanup order, `ready`+`closed` receipts |
| `test_two_sample_profiles_use_distinct_private_dns_state` | both sample profiles bind distinct private bundles; canonical untouched |
| `test_worker_dns_state_private_when_global_env_absent` | no inherited env: global default path neither read-into nor created |
| `test_shutdown_exception_keeps_isolation_and_failure_visible` | failure propagates (`synthetic-shutdown-failure`), no false `closed` receipt, canonical untouched, private write bound; **bundle-removal NOT asserted** (see §5) |
| `test_cancellation_keeps_isolation_and_existing_cleanup_order` | cancel during connect: shutdown awaited, existing cleanup runs, private state removed, canonical untouched; bounded wait so pre-fix failure cannot hang the oracle |
| `test_canonical_executor_state_path_semantics_unchanged` | non-worker executor: explicit path binds and persists; env absence falls back to `gettempdir()/nexus_dns_servers.json` — canonical semantics unchanged |

**RED** (pre-fix HEAD worker restored via `git restore --source=HEAD`, blob
`ff736709`): `6 failed, 1 passed` — the two primary oracles fail on
`AssertionError: worker must pass an explicit private DNS state path` (observed
kwargs exactly `{credentials_store, dry_run, ignore_redirect_gateway}`), the
remaining four fail because the worker never reaches a private bind. Evidence:
`evidence/namespace-worker-dns-isolation-20261214/red-pre-fix-output.txt`.

**GREEN** (fix restored): `7 passed`, native exit 0, guard blocked `[]`. Evidence:
`green-post-fix-output.txt`.

**Dependency closure** (`test_namespace_worker_dns_isolation.py`,
`test_namespace_probe.py`, `test_namespace_probe_review.py`,
`test_probe_supervisor.py`, `test_credential_qualification_integration.py`):
`122 passed, 1 warning`, native exit 0, guard blocked `[]`. The warning is a
pre-existing aiohttp `NotAppKeyWarning` from `server.py:512`, unrelated to this
increment. Evidence: `dependency-closure-output.txt`.

Commands (exact):

```
python -P scripts/safe_pytest.py tests/test_namespace_worker_dns_isolation.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests/test_namespace_worker_dns_isolation.py tests/test_namespace_probe.py tests/test_namespace_probe_review.py tests/test_probe_supervisor.py tests/test_credential_qualification_integration.py -o addopts= -q -ra --tb=short
```

## 4. Capability claimed (precise)

- **Prevents** the namespace worker from inheriting, reading or writing canonical
 /shared DNS state via `NEXUS_DNS_STATE` or the global temp default; DNS metadata
  is written only inside the worker-owned private bundle on exercised paths, and
  the bundle teardown removes it on normal completion and cancellation.
- Canonical non-worker `ConnectionExecutor` `state_path`/env/default resolution
  is **unchanged** (verified, not modified).
- Test IO never touches real HOME or repository log files: `NEXUS_LOG_DIR` is
  redirected to a disposable temp directory before nexus import; all profiles,
  canaries and state files live under pytest `tmp_path` or the isolated runner
  tempdir. No provider, no credentials, no network, no subprocess (guard-verified).

**Not claimed:** proof against real providers; live cleanup on a real Linux netns;
permission-qualified isolation (root/POSIX semantics); any runtime behavior change
outside the worker constructor call site.

## 5. Holds and unqualified items

- **Workspace cleanup on shutdown exception:** the existing `finally` skips
  `bundle.cleanup()` when `executor.shutdown()` raises. This is **preserved, not
  fixed**; workspace cleanup on that path is recorded as unqualified. The oracle
  asserts isolation and visible failure there, never cleanup.
- **Runner contract:** NOT READY; the worker protocol/oracle changes nothing about
  it, and nothing here closes it.
- Installed Linux netns execution of `LinuxNamespaceProbe` remains unqualified
  (unchanged hold from prior receipts).
- Full suite, main-branch index, deployment, and merge: not run / not authorized /
  not performed. No commit was made; changes remain in the working tree for the
  parent session to disposition.

## 6. Evidence index

`docs/web-control-centre/evidence/namespace-worker-dns-isolation-20261214/`:
`red-pre-fix-output.txt`, `green-post-fix-output.txt`,
`dependency-closure-output.txt`, `minimal-diff.txt`, `source-hashes.txt`
(blob identities of sources, tests and every evidence file; interpreter and
runner versions; capture caveats including the killed first RED run and the
cmd `%ERRORLEVEL%` parse-time artifact corrected via delayed expansion).