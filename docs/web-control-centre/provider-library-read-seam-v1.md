# Provider-library authenticated read seam

Base HEAD `eaecd4bb4f4cee95e708568ec70e487075194456` on `feature/web-control-centre-v01`
(advanced from the `7439b31c` ND-02 checkpoint by the ND-03 integrator commits `70b4083d`
and `eaecd4bb`; `7439b31c` is an ancestor). Bounded outcome: one server-side
authenticated read route for the existing provider-library catalogue plus a fresh
full-population HTTP replay. No engine calls, no new state, no writes, no config
change, no PIA data, no live operation.

Contract: authenticated `GET /api/provider-library` returns the validated
`catalogue()` rows plus `library_version` with the exact top-level field set
`{"providers", "library_version"}` and per-row field set
`{"id", "name", "version", "profile_count"}`. Missing or forged session yields
401 like sibling routes; GET is exempt from CSRF/origin checks by the existing
non-GET-only rule. Every library failure mode (invalid index JSON, wrong field
set, missing `library_version`, changed manifest bytes, bad version/provider
identifiers, manifest hash mismatch) is wrapped by `catalogue()` as
`ProviderLibraryError` and mapped by the existing protect wrapper to the fixed
503 body `{"error": "Provider library unavailable.",
"reason": "provider_library_unavailable"}`. No new error shapes; the handler
re-reads `index.json` only through the public `library.root` seam with a 64 KB
cap for the version field. Responses carry the existing global
`Cache-Control: no-store` and `X-Content-Type-Options: nosniff` headers.

## Implementation ledger

Modified exactly two source files (byte-equal mirrors) and added exactly two new
files; nothing else in the tree is touched:

| File | State | Blob |
| --- | --- | --- |
| `src/nexus/management/server.py` | modified: handler `provider_library` + route registration | `74fef880c62f729888448be9dc61d72f93d39767` |
| `nexus/management/server.py` | mirror, byte-equal to src (proved by `git hash-object`) | `74fef880c62f729888448be9dc61d72f93d39767` |
| `tests/test_provider_library_read.py` | new: 8 HTTP-boundary cases | `739dfb21e7551524e2a718cc635b7a1cc288b74a` |
| `docs/web-control-centre/provider-library-read-seam-v1.md` | new: this receipt | (self-hash not embeddable; recorded in the increment report) |

The library instance comes from the existing `provider_setup_factory` injection;
tests build synthetic filesystem-backed libraries inside the test file only
(no PIA data, no shipped-collection edits). The shipped catalogue remains the
empty `2026.12.06.1` collection and stays untouched. No new imports were needed
in `server.py`.

Fresh replay with supported Python 3.12.10 at `J:/GitHub/nexus/.venv/Scripts/python.exe`
(python 3.12.10, aiohttp 3.14.5, pytest 9.2.0, pytest-asyncio 1.5.0), packaged
imports and existing offline guard; `-B -P scripts/safe_pytest.py -q -o addopts=
-p pytest_asyncio.plugin`:

| Population | Result |
| --- | --- |
| New file alone: `tests/test_provider_library_read.py` | **8 passed** in 0.70s / exit 0 / guard[] |
| Seven-file population together (names below) | **316 passed**, 1 warning / 11.92s / exit 0 / guard[] |

Verbatim summaries:

```text
Packaged imports: <repo>/src/nexus; offline guard active
........                                                                 [100%]
8 passed in 0.70s
Offline guard blocked events: []
```

```text
Packaged imports: <repo>/src/nexus; offline guard active
........................................................................ [ 22%]
........................................................................ [ 45%]
........................................................................ [ 68%]
........................................................................ [ 91%]
............................                                             [100%]
============================== warnings summary ===============================
tests/test_management_server.py::test_real_inventory_and_guided_create_edit_revision_conflict
  H:\nexus-wcc-v01\src\nexus\management\server.py:315: NotAppKeyWarning: It is recommended to use web.RequestKey instances for keys.
    request["management_event"] = event
316 passed, 1 warning in 11.92s
Offline guard blocked events: []
```

Population files: `tests/test_admin_password_auth.py`,
`tests/test_management_server.py`, `tests/test_management_visual_contract.py`,
`tests/test_management_workspace.py`, `tests/test_provider_library.py`,
`tests/test_provider_setup.py`, `tests/test_management_service_control_http.py`.
The new read-seam file is reported separately and is not part of this
population. Historical context: the 311-case figure in
[provider setup state](provider-setup-state-v1.md) predates five catalogue-control
tests added by earlier in-population work; the current source collects 316 for
exactly the same seven files, and this slice adds 8 further cases on top.
Retained warnings: the pytest-asyncio `asyncio_default_fixture_loop_scope`
deprecation (present in both runs) and one aiohttp `NotAppKeyWarning` from
`test_management_server.py`. No new skips and no softened oracles.

Interpreter note: plain `Python312 -m pytest` cannot run these HTTP tests (no
aiohttp/pytest-asyncio installed, and without `scripts/safe_pytest.py` imports
resolve to the root mirror instead of `src/nexus`). The first attempt failed at
collection with `ModuleNotFoundError: No module named 'aiohttp'`; the replay
then used the sibling-receipt interpreter above. This is an environment
substitution, not a test-scope change.

## Eight new cases

1. 401 for anonymous and forged-session requests (auth required).
2. Shipped catalogue: empty rows, exact top-level field set, src/mirror index version equality.
3. Populated catalogue: exact row field set and values from a synthetic manifest.
4. Invalid index JSON → exact fixed 503 body.
5. Missing `library_version` → exact fixed 503 body.
6. Changed manifest bytes → exact fixed 503 body.
7. No side effects: config/index/manifest bytes unchanged, `control.act`/`plan`/`snapshot` not called, repeat requests identical.
8. `Cache-Control: no-store` and `X-Content-Type-Options: nosniff` present.

## Gates, holds and process note

Gates G01–G05: **scoped contract/source review only** in this receipt. No
independent-agent execution, no reviewer re-run, no human acceptance. The
author of the slice also authored its review; independence is not claimed.
G06/G08/G09 coverage is the fresh replay above under existing synthetic scope.

Holds retained unchanged: PIA redistribution data and rights, real sample
verifier, durable provider accounts, downloader/update lifecycle, application
wheel, installed/live deployment and operation. Nothing here converts the
empty shipped catalogue into qualified providers.

Approach validation per [APPROACH-VALIDATION-20261204.md](APPROACH-VALIDATION-20261204.md),
compact record for this increment: frontier action = authenticated read seam on
already-qualified library/service code (independent of held PIA work);
preflight = interpreter/environment qualification for the HTTP family (one
recorded retry, environment layer only, resolved via sibling-receipt precedent
before any product change); atoms = 8/8 standalone, 316/316 population, exit0,
guard empty both runs; earliest stop observed = environment (plain interpreter
lacking aiohttp), not product; rerun vs reuse = full fresh replay, nothing
reused across HEADs; cost proxy = 0.70s and 11.92s observed elapsed; active/wait
time, token/provider cost and comparative savings unavailable → G12 HOLD; no
measured-efficiency claim; no speculative infrastructure; critical gates and
independent review preserved as non-compensatory.

This slice did **not** commit and did **not** push. The working tree holds the
four slice files for the integrator lane; `CURRENT-STATUS.md` is untouched.
Final verification: `git status --porcelain` shows exactly the two modified
mirrors, the new test file and this receipt, plus **one reported deviation**:
`docs/web-control-centre/regression-verification-20261209-v1.md`, an
untracked receipt created in parallel by the L3 regression-verifier subunit
(2026-12-09 13:43:54 local) outside this slice. It is preserved untouched and
is not claimed as slice output. The two deployment-lifecycle files that were
untracked at the checkpoint are now committed on HEAD (`70b4083d`), so no
deviation remains from them. Final `git hash-object` evidence for the two
server mirrors and the new test file is recorded in the table above.