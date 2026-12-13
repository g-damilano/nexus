# Current-Source Native Packaging — Independent Delta Review (helper-render v2delta-1), 2026-12-13

Reviewer: independent delta-review subagent. Scope: the password-first helper-rendering delta
recorded in the v2delta-1 section of
[current-source-native-packaging-receipt-20261213.md](current-source-native-packaging-receipt-20261213.md)
and `evidence/current-source-native-packaging-20261213/helper-render-evidence-v2delta.json`, at HEAD
`945d80bc0ffd80de34d186d5368508f900b0f433`. **Source-qualified verdict only. No stage, commit, push,
Docker, server, host, network, browser or live-credential action; no source/test/prior-record edits.**
Files owned by this review: this document and
`evidence/current-source-native-packaging-independent-delta-20261213/` only.

## Verdict: DONE — no material defect (source-qualified; no runtime/deployment qualification)

The delta adds only the exact single-marker helper render, 5 tests (68 total) and a replay
installed-candidate guard. All reviewed properties reproduce; findings D1–D3 are informational.

## Custody (pre and post review)

- The 3 delta files byte-match `delta_files_sha256` in the v2delta evidence
  (builder `4367b74d…`, tests `61cc26a6…`, replay `5b76e124…`); unchanged during this review.
- All 5 frozen v1 assets (`nexus-server-status` `482dbceb…`, preinst/postinst/prerm/postrm) match
  the evidence; `git diff --exit-code HEAD` clean for `scripts/server-install-v1/`, retained builder,
  compose bundle, v1 tests/replay, `service_packaging.py`, `pyproject.toml` — the byte-frozen v1
  surface is genuinely untouched.
- Unrelated uncommitted firsttimepassword/auth worktree edits preserved untouched.

## Render contract (verified in code + independent probes)

- `HELPER_TOKEN_PRINT` (the old human-token print) exists **only** as a builder-transform constant
  (`scripts/package_linux_server_current.py` lines 55, 248–250). Grep of `src/nexus` finds no
  user-facing token print; the only runtime hits are pre-existing internal `bootstrap-token` path
  references in `admin_auth.py`/`bootstrap.py`, outside delta scope.
- Frozen helper contains the marker **exactly once**; PORT count-check/replace runs first, then the
  token-print count-check/replace; the helper is read **once** per build (no double-read).
- Zero-marker and duplicate-marker asset variants (independent probes with a copied asset tree):
  both raise `management_helper_token_print_boundary_rejected`, **no output directory created**.
  Producer tests parametrize removed/duplicated; semantics covered, no extra held-out runs needed.
- Rendered package helper (probe on synthetic fixture, end-to-end `.deb` unpack): first-password
  guidance exactly once; `bootstrap-token`, expiry language and the old print all absent;
  `PORT = 8766` rendered; ready/systemd/loopback/`owned_listener` machinery intact; rendered bytes
  equal the frozen helper with exactly the two substitutions; manifest `files` hash binds the
  rendered helper SHA-256. No credential or private-file reads added.

## CLI smoke replication (synthetic fixture)

Deterministic across two fresh outputs; version `0.1.0+candidate.493a20de8758`, SHA-256
`5bab0d0a…`, 15,064 bytes — all **byte-match the v2delta evidence** (version change from the
pre-delta `342eb06b270c` is expected: version binds builder-file digests). Mismatched
`--source-commit` → exit 1 `source_commit_proof_mismatch`, no output.

## Manifest truthfulness

`runtime_target` verbatim: *"Password-first administrator setup (being qualified); status helper
renders first-use password guidance; the 945 human bootstrap-token runtime is not ready for user
deployment"*; `publisher_authenticated`/`vpn_started`/`upgrades_qualified` all false. The wording is
an honest disclaimer, **not** a runtime-qualification or installed-ready claim — and this review
makes none. Independently observed context: the auth source is frozen under preparation
(101 passed / 1 skipped on its own population); the eventual fresh wheel comes from the committed
auth work, **not** from 945. No wheel/candidate was rebuilt here.

## Tests (canonical harness, one population run)

`python scripts/safe_pytest.py tests/test_linux_server_package.py tests/test_linux_server_package_current.py -q --no-header`
→ collected **28 (retained v1) + 40 (current) = 68**; **exit 0**, no failures/errors, progress at
100%, `Offline guard blocked events: []`, one expected duplicate-member UserWarning. (Two further
invocations of the same command were output-capture retries only — same population, no broad
held-out repeats, no Docker.)

## Replay helper (code review only)

New installed-candidate guard verified in code: the extracted candidate helper must not contain the
`bootstrap-token` string (lines 177–178). `py_compile` + read-only import pass; **not executed** —
container authority is separate. Prior safety properties unchanged (uid-10001/`/.dockerenv` gate,
`dpkg-deb` extract-only, `/bin/sh -n`, offline `pip --no-index`, loopback-only probe, sanitized
reports, child terminated in `finally`).

## Findings (informational; none block the delta)

- **D1**: version digest still does not bind `proof_sha256` directly (inherited from prior full
  review F1). Here the helper-byte change is reflected via builder-file digests
  (`493a20de8758`), so nothing is silently misrepresented.
- **D2**: `runtime_target` is builder self-description only; treat it as a disclaimer, never as
  installed/runtime qualification.
- **D3**: the marker constant carrying the old token string is builder-internal only; runtime source
  and the rendered helper contain no user-facing code instructions.

## Gates unchanged

Installed container replay (separate authority); fresh wheel + fresh candidate after the auth
commit (945 candidate not deployable); deployment/target qualification; proof remains self-reported
custody with no publisher authentication.

## Evidence

`evidence/current-source-native-packaging-independent-delta-20261213/independent-delta-checks.json` —
command-level results, custody hashes, probe outputs, manifest verbatim, findings.