# Container source-literal pin refresh — L21 BUILD (2026-12-09)

Date: 2026-12-09. Role: L21 BUILD subunit, single-agent work; no independent
review claimed. Nothing committed or pushed by this subunit; the orchestrator
integrates. No credential literal is reproduced anywhere in this receipt.

## Scope and pin

Branch `feature/web-control-centre-v01`, HEAD at execution:
`022e744fff5e6384c05539b7ddf699d7c8f724a6` (advanced from the L17 memo pin
`eb9e7fda`; the intervening commits are outside this subunit's scope and were
left untouched). This refresh executes L17 disposition memo
(`pin-drift-disposition-20261209.md`) Group 4 ruling (a) PIN-REFRESH-SAFE and
Overall recommendation item 1: refresh exactly one stale source-literal pin,
keep full assertion strength, re-run the file (expect 10 passed).

Write set, exclusively:
- `tests/test_management_container.py` — one line (the stale literal at line
  128). Diff verified: `1 file changed, 1 insertion(+), 1 deletion(-)` for this
  file; no skip, no xfail, no weakening; the other nine tests in the file are
  byte-unchanged.
- This receipt (new file).

Nothing else touched: no `src/`, no `nexus/` mirror (the test reads
`src/nexus/management/bootstrap.py` directly, so mirror equality is
unaffected), no other tests, no sealed evidence artifacts, no historical stage
population manifests.

## Before/after literal

Before (last touched by test-file commit `25a44319`, 2026-12-03):

    assert 'web.run_app(app, host="127.0.0.1"' in source

After:

    assert 'web.run_app(app, host=(["127.0.0.1", lan_address] if lan_address else "127.0.0.1")' in source

The surrounding assertions (`--container-gateway` argument declaration and
`if args.container_gateway:`) are unchanged. The refreshed literal preserves
FULL assertion strength against the LAN-aware form:

- **Gateway non-selection**: unchanged — the `--container-gateway` declaration
  and `if args.container_gateway:` branch literals are still asserted; in the
  current source the gateway branch returns via `container_transport.serve`
  before any `web.run_app` call.
- **Loopback always bound**: the refreshed literal asserts the exact
  LAN-aware binding `host=(["127.0.0.1", lan_address] if lan_address else
  "127.0.0.1")`, which pins loopback in BOTH branches — the LAN branch binds
  `["127.0.0.1", lan_address]` (loopback first, always present) and the
  non-LAN branch binds `"127.0.0.1"` only. The stale literal only covered the
  non-LAN spelling; the refresh is strictly stronger on this invariant, not
  weaker.

## Intent citations

- `83d78e8a3162b024313242d443c8e34a6608b97c` (2026-12-06) — "Activate explicit
  authenticated LAN HTTP mode and scope deferred HTTPS"; changed the
  `bootstrap.py` host line. Receipt: `docs/web-control-centre/lan-access-v1.md`
  (+ `evidence/lan-access-v1/`).
- `d1f6719f2aa46da82ced68ea17d72c71444b1fba` (2026-12-06) — "Implement
  single-admin password and persistent remembered sessions for interface
  testing"; co-touched the host line region. (Referenced by commit hash only;
  no credential literal reproduced.)
- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` §0 "Local Docker and
  direct-server deployment, access and interoperability — author refinement
  (2026-12-06)" (line 5) — mandates loopback-preserving, explicitly
  authenticated LAN binding (ND-01–09).
- L17 memo Group 4: the test's invariant is preserved by the current code;
  only the literal spelling is stale.

Static verification at HEAD (read-only check): the old literal
`web.run_app(app, host="127.0.0.1"` is NOT present in the current
`src/nexus/management/bootstrap.py`, and the new literal IS present — the
drift and the refresh are both confirmed against the live source text.

## Verification runs (exact commands, verbatim output)

Harness invocation as instructed (absolute path; relative node ids fail
through the harness). Python: `J:\GitHub\nexus\.venv\Scripts\python.exe`
(venv, `-B -P`), via `scripts/safe_pytest.py`.

### Run 1 — full file (authoritative)

    $env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin H:\nexus-wcc-v01\tests\test_management_container.py; Write-Output "EXIT=$LASTEXITCODE"

Verbatim output (summary/guard lines):

    ..........                                                               [100%]
    10 passed in 0.11s
    Offline guard blocked events: []
    EXIT=0

Expectation met: **10 passed**, guard line clean, exit 0.

### Run 2 — targeted node id (refreshed test only)

    $env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin "H:\nexus-wcc-v01\tests\test_management_container.py::test_gateway_never_selected_by_normal_management_startup"; Write-Output "EXIT=$LASTEXITCODE"

Verbatim output:

    .                                                                        [100%]
    1 passed in 0.09s
    Offline guard blocked events: []
    EXIT=0

### Pre-edit failure state

Not re-run by this subunit (the edit was applied before any run); the failure
is recorded verbatim in the L17 memo (line 128, pinned literal absent) and in
`regression-verification-20261209-v1.md` (same literal, same cause commits).

### Known harness artifact

The post-evidence tempdir-cleanup `PermissionError` forcing exit 1 did NOT
occur in either run; both exited 0 with the pytest summary authoritative.

## Deviations and limits (honest record)

- One mis-typed run occurred before Run 1 (typo `addres=` instead of
  `addopts=` in the instructed command): it printed
  `PytestConfigWarning: Unknown config option: addres`, showed `..........  [100%]`
  and `EXIT=0`, but was NOT the instructed command and is superseded by Run 1
  (recorded above with the correct `-o addopts=`). Recorded for completeness;
  it changed nothing.
- Concurrent external activity during the session (NOT this subunit's work,
  left untouched): `docker/Dockerfile.debian` modified and untracked
  `docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/`
  and `tests/test_docker_source_gaps.py` were present in `git status` BEFORE
  the edit; AFTER the runs, `git status` additionally showed
  ` M scripts/safe_pytest.py`, `?? docs/web-control-centre/docker-source-gaps-20261209.md`
  and `?? tests/test_safe_pytest_harness_remediation.py` — i.e. other lanes were
  active concurrently. The harness used in both runs is the version present at
  run time; the integrator replays independently, so this receipt's results are
  tied to the observed output above. My test-file blob hash was stable across
  the session (`f0003280...`), confirming the edit was not clobbered.
- A throwaway static-check script for the literal presence test was created in
  the pre-approved temp dir (`C:\Users\giaco\AppData\Local\Temp\opencode`) and
  deleted after use; no repo file outside the write set was created or modified.
- No live-runtime, deployment, Docker or browser qualification was performed;
  all evidence is static-file/test-level, per the L17 scope.

## Sealed custody note

Historical stage population manifests are sealed custody records and were NOT
edited by this subunit. The test-file hash recorded in those manifests becomes
stale as a consequence of this refresh; per the L17 memo, the next qualification
records the updated population rather than editing history. Updated file
identities for the next qualification:

- git blob: `f00032806878a3703a017582ceab8087e760dc98`
- sha256: `0FAAB7FC01C2E190CD7F4176EC26E8B7CA81A37F01288F2A2FDB06D0F71AA0EE`

No sealed evidence artifact (`a02-integration-v1/projection.json`,
`ui-i-composition-v1/projection.json`, the four runtime-log inventory-chain
artifacts, or any stage population manifest) was modified, regenerated or
"refreshed" by this subunit. Groups 1–3 remain HELD as AMBIGUOUS per the L17
memo; this BUILD touched only Group 4.