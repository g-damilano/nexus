# Final independent V4 delta review

## ACCEPT_SCOPED_OFFLINE_IMAGE95_RECIPE

Accepted **only** the frozen V4 recipe for the explicitly authorized one offline
derivative build and two fixed non-management installed readers, after the
parent's required commit/release checkpoint. No further recipe blocker found.
This supersedes `current-verdict.json` and the withdrawn V3 execution acceptance;
the original `RECIPE-REVIEW.md` and earlier evidence remain unmodified.

### Exact accepted bindings

| Public input | SHA256 |
|---|---|
| replay.py | `b627b31ab70eeee2f168d9829ae4321eec9a346456f5c33f35715dab4d3e8fa4` |
| prepared-v4-inputs.json | `9834c33916e1ed32b454f5470feea3286513dfba8c0c028a2c81f8584f629cec` |
| preparation-v4-public.json | `fcab8b710c0c23780e719f23a0925f9fa322bf8875afc15c3f7679bbb61d09e0` |

Reader/verifier hashes are unchanged and independently bound in
`normalized-v4-results.json`. Retained V3 source hashes exactly to
`3e5b177ded5cfeefd74cb07c8d2d4b1b48b98eb3999ddb274286d4ed986bb33b`.

Read the entire current driver and compared it to that retained V3 source:
only fresh V4 LAB, two mode-log initialization lines, the log-prefix destination,
and explicit reader `--pull never` changed. Audit authorization, cwd, archive
flags, one-build barrier and installed/config/layer oracles remain unchanged.
The no-index diff exits 1 because these expected differences exist, not because
the source comparison failed.

### Changed-family checks

`test_v4_delta.py`: **5 passed / 0.07s / exit0 / guard[]**, supported
`F:/GitHub/nexus/.venv/Scripts/python.exe -B -P`, reviewed safe_pytest launcher,
owned G: temp/cache, no Docker or private inputs.

- Executed the exact AST-selected log initialization against synthetic owned
  directories: preparation/actual sinks differ; both refuse reuse; retained
  sentinel evidence is unchanged after refusal.
- Verified every call prefix uses `self.logs`; child cwd remains LAB.
- Verified reader create includes explicit `--pull never`.
- Executed actual `run()` on a synthetic consumed attempt: `attempt_consumed`
  refuses before host/Docker or any private artifact read. Static single-build
  call and driver-pin checks remain.
- Bound current source/reader/verifier to public V4 prepared hashes, verified
  preserved source/base/old manifest/four unchanged context-file hashes, and
  reconstructed the exact nonce-dependent Dockerfile hash. Public V4 preparation
  is PASS_PREPARATION_ONLY/95, with zero mutations/builds/readers/startups and
  empty guard; five child calls are parent-produced preparation facts.

An initial reviewer-only AST selector selected a nested inspect list instead of
the create list: 2 passed/1 failed, retained in `v4-delta-output.txt`. Corrected
the selector to require the second literal `create`, without changing owner
code or weakening an oracle. Intermediate 3-control replay passed; final
5-control output is `v4-final-output.txt`. These are overlapping populations,
not additive acceptance counts. The unchanged 14 reader/verifier controls and
broader cohorts were not repeated.

### Scope and remaining gates

The custody collision is closed for this exact source: fresh fail-if-existing
mode sinks precede child calls, so actual mode cannot overwrite preparation
logs and repeated actual invocation cannot reopen its existing sink. No further
preparation replay is requested on unchanged frozen inputs. The parent must
preserve exact commit/readback and runtime freshness/context checks.

Acceptance does not attest actual installed-image results: the one build and
two readers are not run by this reviewer. Stop on failure/timeout, preserve
uncertainty/resources and do not retry or clean up blindly. Independent final
installed-evidence review and exact publication remain required before any
separately authorized management startup. No application imports, HTTP, VPN,
persistent state, live deployment, release or ordinary-installation acceptance.
Native G00/G17 and other previously held gates remain separate.

Reviewer Docker calls/private artifact reads/production edits: **0/0/0**.
Only owned review-directory files written. Total active/wait/provider/token
cost UNKNOWN; test duration is not total review cost or efficiency evidence.
