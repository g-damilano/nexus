# Round 17 — runtime diagnostics publication

Date: 2026-12-03. Feature branch; passive/offline qualification scope.

- Source: `b94b285e3d9d9941c756531eb2b953bd7dd8a09e`.
- Parent: `acff7e9bfa3549485b50de4968c8dc0898cf1bed`.
- Source tree: `ab823c098117d80c334c642f3333eab6de5a3074`.
- Exact GitHub readback: **98 changed paths / 75 unique blobs PASS**;
  commit, parent, tree, branch head and changed bytes matched.
  See `evidence/round17/source-readback.json`.
- Main index: `0f4ddd579d89a0ad149f57a7fe5816e4ee661b22`.
  **README.md only**, exact readback PASS; SHA-256
  `ae37f2a8a927894422f7180c5739f804e5d53e0bfa82a5d9812d1949289e19d5`.
  Immutable links include source, receipt, test logs, actual UI replay and
  mobile recovery render. See `evidence/round17/main-index-readback.json`.

Independent custody additionally verified exact remote bytes for all **98
changed paths**, **186 manifest inputs**, **88 mirror pairs**, **7 unchanged
inputs**, the original negative candidate and pre-notice reconstruction. It
matched all **18 final PNG hashes**, seven browser asset hashes, the published
test records and README-only main index with seven immutable feature-file links.
See `evidence/round17/independent-custody.json`. This separate pass did not execute
applications/tests/browser or turn synthetic executor claims into live evidence.
Its pending-publication qualifier describes the file before this follow-up
commit, which itself requires exact readback. G16 source/index custody passes for
this declared increment; full native/source/product gates are not overridden.

## Delivered and observed

Canonical proxy dispatch now passively feeds a bounded process-local service
journal through the trusted runtime adapter. Fresh correctly scoped live-path
request results can show last-request availability; terminal request failures
or 5xx produce degraded request incidents. A later successful same-generation
request can resolve an incident; stale/gapped evidence never invents recovery.
Saved intent, runtime lifecycle, request availability and endpoint qualification
remain separate. No observation becomes permission to start a VPN.

Default management still reports unknown when unbound or unobserved. Dry-run,
missing provenance, unselected endpoints, profile/configuration changes,
stop/restart generations and invalid clocks fail closed. Both executive and
diagnostic views use the projection, retain actual samples and expire visible
badges without Refresh. History is bounded and **process lifetime only**; no
continuous uptime, complete endpoint health or durable history is claimed.

Final frozen input tree: `22f074057487d0016da8f56e4bcd4b837205e026`.
All **186 executable/deployment inputs** match raw Git/frozen bytes. All **88
packaged files** match wheel, installed bytes and root mirror. Seven unaffected
shell/style/brand/bootstrap files are unchanged. The actual changed UI/server/
adapter/observer paths were replayed rather than assigned unchanged-UI credit.

Final commands and actual outcomes:

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
1 failed, 1628 passed, 5 skipped, 4 deselected
Offline guard blocked events: []

Explicit 30-file frozen-guard installed-wheel replay:
955 passed
Offline guard blocked events: []
Observed installed import: nexus\__init__.py
```

The sole regression failure remains
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`
on Windows. The exact populations and environment are in `final-population.json`
and `final-package.json`. The real built wheel passes complete integrity checks
and disposable candidate staging/selection (`applied=False`).

Installed Chromium: **8 scenarios, 9 responsive captures, 18 PNGs**, zero overflow,
unnamed controls, sub-44px interactive targets, page errors, blocked page requests
or guard events. Captures cover degraded, available/recovered and stale-history
states at 360×800, 768×1024 and 1440×900. Keyboard navigation and actual installed
expiry timers are exercised; timer time was advanced with CDP virtual time.
The observer/journal/API/UI are real installed code, while admission and terminal
executor results are synthetic. This is not live VPN or OS routing evidence.

The independent reviewer reproduced a finite-wall-clock defect (**1 failed /
24 passed**, zero guard events), then independently replayed all **25 unchanged
owned tests PASS** after correction. Parent integration has 20 new cases. Both
populations and prior evidence are retained; no additive convergence claim.
Original failed source reconstructs exactly. A later actual-render correction
removed the old “all connectivity unverified” Refresh notice; prior source/
installed/render bytes remain under the explicit pre-notice evidence mapping.
All final source, installed and rendered checks were replayed after that change.

## Remaining qualification and safety

Native G00/full G17, actual Linux/systemd/normal installation, durable incident
custody, live service/route qualification, actual 200% zoom, comprehensive
accessibility, human acceptance and whole-product delivery remain HOLD.
This is a functional diagnostic increment, not a complete operational product.

No external traffic/probe, live VPN operation, privileged helper, infrastructure startup,
host service installation/activation, deployment, release or runtime merge into
main occurred. The only browser server/process was a new guarded disposable
loopback fixture. No global/repository settings changed. Unrelated local CI,
probe, evidence and log work remains excluded and preserved; private source,
keys, credentials, state and raw private logs were not published.

Next required: qualify durable observation retention/restart boundaries, then
separately authorized real platform/install/service evidence without promoting
passive request samples into continuous uptime or activation permission.
See [round 17](round-17-runtime-diagnostics.md) for contracts, alternatives,
authority, replay instructions, negative findings and gate limitations.
