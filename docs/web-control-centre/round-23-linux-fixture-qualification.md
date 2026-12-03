# Round 23 — Linux fixture corrections, unchanged installed product

Producer base: `17559b5336e7d0a5127dc088768cb714136c6b84`.
Production package remains the exact raw-Git `d93fd7dd` artifact qualified in the
[previous receipt](round-23-raw-git-docker-qualification.md). No production file,
Docker default, offline audit guard, global umask, skip, deselection or xfail was
changed. The original five failures and their exact population remain preserved
in the previous receipt and `raw-git-*` evidence.

## Before/after oracle mapping

| Original contract and observed failure | Bounded correction | Preserved/strengthened oracle |
|---|---|---|
| Historical repair preserves an interrupted **private** file; ordinary `write_bytes` created mode 0644 on POSIX, correctly rejected by production | Positive fixture uses existing canonical `private_write(..., create_only=True)` | All original repair, encryption, historical-only, canonical-file and one-use assertions remain; assert identical pending bytes and explicit POSIX 0600 |
| The same private-file boundary must still reject 0644 | Add a separate POSIX 0644 counterexample, preserving its bytes and canonical history | Preview must reject, no archive may be produced, original/pending bytes must remain unchanged. On Windows the canonical DACL-protected writer is exercised instead of pretending POSIX bits prove DACLs; no new skip |
| Three unit tests consume platform metadata; stdlib collection invokes `uname -p`, blocked by the offline guard | Only these tests receive an explicit `platform.platform()` provider fixture | Original assertions remain; assert supplied metadata reaches snapshot/text/CLI JSON and provider called exactly once. Real installed collection is separately qualified below |
| Expert container-command test constructs Docker commands using a developer Dockerfile; installed package does not ship it | Explicit synthetic checkout with byte-identical canonical developer Dockerfile, explicit `--dockerfile`, fixture-only `ROOT_DIR` | Original success/two-command assertions remain; exact build/run argv now asserted, plus separate build/run failure propagation and missing-Dockerfile rejection before any command |

The developer CLI's installed default Dockerfile remains absent; this is not
represented as a supported installed container-builder path. No Docker command
was executed by any CLI test or actual diagnostic proof. The synthetic checkout
is a command-construction fixture, not a replacement working application.

Only `tests/test_history_recovery.py` and `tests/test_testing_cli.py` changed.
There are four additional cases: private-file permissions, missing Dockerfile,
and two command-return propagation cases.

## Exact-input replay and results

The development image extends the previous verified development image
`sha256:f4742746ed8fe4e95d1dd9145db3ae40d27b2ac3bf5a96f5a32fe760566fe7a1`,
without installing or changing dependencies. Its only pytest-fixture changes
are the two test files. The separate fixed diagnostic proof script and original
source hash manifest are outside the pytest fixture tree.

Final development image:
`sha256:1164ad5315898effadb5ff5556cb76e5b76b8a5a755dae754dba13d5c5dfd745`.

The modified test files and proof script were frozen from **binary Git-index
blobs**, with LF, before building. Working files had mixed line endings;
their distinct byte hashes are recorded, not misrepresented as equal.
Read-only extraction from the stopped actual test container proved all **1,393**
pytest fixture files: **1,391 unchanged raw-Git files plus exactly two frozen
test overrides**. The proof script's actual container bytes were also checked.
The unchanged production package's **92 installed files** were separately checked
against the original raw-Git manifest during the real diagnostic proof.

| Replay | Actual result |
|---|---|
| Two changed modules, Windows offline guard | **32 passed**, 7.90s; no blocked events |
| Complete installed Linux population, unchanged offline guard | **1,908 passed, 4 skipped, 4 deselected**, 21.48s; exit 0; no blocked events |
| Collection | **1,916 collected, 1,912 selected**, same 84 modules |
| Real installed diagnostics, separate fixed proof | PASS; real metadata, formatting and diagnostics CLI exit 0 |
| Real installed expert-container command | Expected exit 1; no Docker command started; default developer asset absent |

All old logical selected cases remain. The four existing deselections and four
existing skips are unchanged. Two test IDs in an **unchanged** integration test
embed `time.time()` values at collection; their exact before/after IDs and explicit
aliases are retained. No raw node-ID equality is fabricated and no assertion
uses this aliasing. Full raw selected IDs/outcomes remain available.

Evidence:
[source/population/hardening proof](evidence/round23/linux-fixture-source-and-population-proof.json),
[all selected node IDs](evidence/round23/linux-fixture-full-nodeids.json),
[Linux output](evidence/round23/linux-fixture-full-linux.log),
[Windows output](evidence/round23/linux-fixture-scoped-windows.log),
[image/input hashes](evidence/round23/linux-fixture-image.json).

The existing dependency versions remain pytest 9.2.0, pytest-asyncio 1.5.0,
Python 3.12.10 and the exact inherited distributions in
`raw-git-environment.json`. Full Linux still reports the existing aiohttp
BasicAuth warnings and pytest-asyncio fixture-scope deprecation warning.

## Real installed metadata proof, not a mocked application

`scripts/management_linux_fixture_qualify.py` is a fixed qualification operation,
**not a change to `safe_pytest.py`** or a general command runner. It refuses host,
non-Linux and root application execution. In a separately owned container it
verifies the installed package's 92 raw-Git file hashes, then invokes the real
unmocked metadata collector, formatter and diagnostics CLI and checks their
results against one another. It captures raw diagnostics in memory and prints
only non-sensitive result flags, never platform/kernel identifiers or paths.

The external container uses UID/GID 10001, network `none`, read-only root,
cap-drop ALL, no-new-privileges, resource limits and bounded `/tmp` tmpfs. Its
separate process guard permits **only** literal stdlib `uname -p` with no custom
cwd/environment and rejects every other subprocess and application network
operation. Actual execution observed exactly one such native metadata call.
This narrowly authorized container operation does not expand the offline pytest
guard, host subprocess authority or application's capabilities.

The first direct proof inherited `/qualification` as cwd, and logger setup
failed before metadata collection because it could not write there. That failed
attempt is retained. The identical image/script passed when invoked with
container `--workdir /tmp`, already the bounded writable tmpfs; no source,
permission or guard change was made to hide the failure.
See [initial failure](evidence/round23/linux-fixture-direct-initial-failure.json)
and [actual installed result](evidence/round23/linux-fixture-direct-installed.json).
Direct installed CLI use still requires a writable logging cwd, and the expert
developer container-builder default is not shipped by the installed package.

## Boundaries

All new test/build/log/temp data remain on the approved G-drive qualification
storage and existing relocated Docker storage. Only uniquely owned new images
and test containers were created; no existing preview on 18765/18766 was stopped,
restarted or modified. Earlier raw logs remain private; public outputs contain
no credentials, private-state digests, real platform identifiers or host paths.

This closes the five **fixture/environment-seam failures for this unchanged
production artifact** with preserved stronger unit assertions and separate actual
installed evidence. It does not certify a newer integrated UX artifact, ordinary
installer, installed developer-image builder, release, live routing, human
acceptance, native G00 or full G17. Publication/integration remain with the parent.
