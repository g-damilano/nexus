# Combined Windows installed qualification

Source checkpoint: **5250a5c53fec7f2e333ac658fac0ff61c6a4ef67**.
Outcome: **PASS_SCOPED producer qualification only**. No coordinator case
closure, independent-review credit, G16/publication or stage 02 authorization.

## Exact artifact and custody

All task artifacts are under:
`G:/NexusQualification/ux-runtime/combined-stage01-5250a5c5/`.

- Pristine source: `source/`; built from an explicit Git archive with both
  `core.autocrlf=false` and `core.eol=lf`, not the integration working tree.
- Separate build copy: `build-source/`; pristine source is not used for builds.
- Installed target: `installed/`.
- Wheel: `artifacts/nexus_router-0.1.0-py3-none-any.whl`.
- Wheel SHA-256:
  **5daacf4a22f1862fcd4d71af681fc14738f459756e97240cf934a9810f18d155**.
- app.js SHA-256:
  **699ef646b8ad47be510b8a004a81b26d31b4d94aa5b403365ba72de00df12126**.

`source-custody.json` binds all **92** packaged files to exact raw Git,
pristine source, root mirror, wheel and installed bytes. All four canonical
design assets match; actual wheel CRC/RECORD hashes and sizes were checked.
It records Python/dependency versions, 14 raw-checkpoint tool hashes, the
external unchanged reviewer-harness hash, and all 38 historical test-file hashes.
All **1750** tracked archive inputs and all 92 installed source files were
rehashed after execution: no drift.

The reviewer harness was invoked read-only from
`G:/NexusQualification/ux-remediation-v1/scripts/management_ux_stage01_review_browser.py`,
SHA-256 `8f30701f01c67197cd43db5927957cd58c3d966ac6cafd16a75349cfa68c263f`.
Its imports used the raw combined source tools and the combined installed
application, not the author worktree's Nexus package. This is producer execution
of independent test source, not a new independent review.

## Actual results

| Population | Actual result |
| --- | --- |
| Unchanged offline guard self-check | PASS |
| Exact historical installed population, unchanged 38 files | **1193 passed**, 71.06 s; zero guard events, no skips/deselections |
| Projection | **17 PASS / 9 captures** |
| Canonical action/control | **29 PASS / 6 captures** |
| Empty/unavailable configuration | **3 PASS / 6 captures** |
| Unchanged reviewer binding cases | **9 PASS** |
| Diagnostics | **8 PASS / 9 captures** |
| History restart | **7 PASS / 12 captures** |
| Archive/recovery | **15 PASS / 18 captures** |
| Actual 320px long-label rendering | **4 PASS / 2 captures** |

Every completed browser replay reports zero audit events, blocked page requests
and page errors; all reported overflow/name/44px-target heuristics pass.
These are actual installed HTTP/UI fixtures with synthetic trusted admission
and request outcomes. No VPN, container invocation, live service or ordinary
host-installation acceptance is inferred. The audit guard is not an OS sandbox.

`results.json` and the per-population JSON derivatives bind the actual outcomes
to the source commit, wheel, installed target and executed tool hashes.
Full original reports, screenshots, layout facts and private fixture state
remain at the approved G: locators in `raw-artifact-locators.json`.
Only two representative PNGs are copied here:

- `narrow-320-editor-full.png`: actual long-label, exact prefilled endpoint
  editor at 320px; no overflow. Not a zoom or complete accessibility trial.
- `retained-cleanup-360-full.png`: retained cleanup with desired/inventory/status
  retrieval failures; allowed Stop remains visible. Keyboard cancel/focus return
  is separately asserted in the unchanged action population.

No wholesale duplicate PNG matrix, raw private application logs, downloaded
encrypted archives, instance keys, tokens, profile directories or credentials
are copied into this evidence directory.

## Retained incomplete attempts

`interrupted-attempts.json` keeps these separate from passing executions:

1. The first installed-population process reached the shell's 120-second
   deadline (exit 143), without a completion/guard result. Its log reached 96%;
   **no passing test count is claimed**. No matching owned Python child remained.
   The unchanged population passed with a 600-second shell budget; no test,
   guard, exclusion or oracle changed.
2. Initial concurrent action, empty and reviewer browser launches encountered
   Windows `PermissionError` reading `DevToolsActivePort`, before CDP,
   authentication or assertions. One unchanged serialized replay of each passed.
   No failed product assertion was waived or converted into a pass.

Raw shell logs have a UTF-16 BOM. Their raw G: locations/hashes are retained;
public log derivatives are explicitly decoded to UTF-8/LF without content
redaction. An evidence-compiler schema/encoding assumption was corrected to
match the existing integer blocked-request counter and BOM; no replay or
product oracle was changed.

## Replay and boundaries

Use the existing isolated compatible interpreter:
`G:/NexusQualification/ux-runtime/venv/Scripts/python.exe`, with `-P`.
Child-only environment:

```text
LOCALAPPDATA=G:/NexusQualification/ux-runtime/combined-stage01-5250a5c5
TEMP=TMP=<same>/tmp
PYTHONPATH=<same>/source
PYTHONDONTWRITEBYTECODE=1
```

Run the unchanged `<source>/scripts/management_ux_installed_tests.py` with
`--source <source> --installed <installed>`. Browser tools use
`--installed <installed> --browser "C:/Program Files/Google/Chrome/Application/chrome.exe"`;
their exact paths and hashes are recorded per population.

No production, register, index, harness or Git edits were made. This line wrote
only this new evidence directory in the integration worktree plus fresh
qualification artifacts under G:. No stage/commit/push/merge was performed.

Coordinator owns full Windows regression, actual Docker first-access/workflow
qualification, real zoom, current case closure and source/index publication.
This line did not duplicate those tasks. The historical Windows
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`
failure and baseline skips/deselections remain separate; they are not erased by
this narrower unchanged installed population.

Stages 02-09, native/full G17, full accessibility and human acceptance, supported
deployment and live routing remain pending. These results do not change the
acceptance register.

## Later test-input follow-up

The test-only fixture checkpoint
`c74c543ee9200582b2ff2d1b6a5c1245f13f3a55` preserves all 92 packaged Nexus
Git blobs exactly. The same wheel/installed target above was reused without
rebuilding or rerunning browsers. The unchanged 38-file installed population,
with one added history permission-contract case, collected **1194** and passed
**1194** in **155.49 seconds**, zero guard events. See
[the separate fixture receipt](fixture-followup/README.md).
Original 1193 reports, logs, screenshots and outcome remain untouched;
`fixture-followup/prior-evidence-preservation.json` records this receipt's exact
original prefix before this authorized append. No new convergence round,
POSIX acceptance, stage closure or register change is claimed.
