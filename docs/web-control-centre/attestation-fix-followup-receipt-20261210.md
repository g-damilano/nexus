# Attestation fix follow-up receipt (L43)

## Slice identity

- **Slice:** L43 — bounded BUILD-lane follow-up to the L41 receipt §5.4 / §11.1: the single
  test-side ND-05 fence leak in `tests/test_managed_service_control_integration.py`.
- **Method:** oracle-first RED→GREEN. No commit, no push by this lane; the integrator lands
  the files.
- **Task pin:** `9e2c559a` (L41 receipt commit). At run time the branch HEAD was
  `26bebe3f92f71fa670b7055d574be09618f2c6b1` ("Status fold: L41 landed at 9e2c559a …"), a direct
  descendant of the task pin. `git diff 9e2c559a HEAD` restricted to
  `src/nexus/management/qualification_fence.py`, `src/nexus/management/server.py` and
  `tests/test_managed_service_control_integration.py` is **empty** — the in-scope files are
  byte-identical between the two commits, so all RED/GREEN evidence below is valid against both.
  Recorded as a pin discrepancy, not resolved by assumption.

## Environment and invocation

- Platform: win32. Supported interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe`.
- Every run used `scripts/safe_pytest.py` with `-q -o addopts= -p pytest_asyncio.plugin` and an
  explicit target path/node. `PYTHONIOENCODING=utf-8` was set per run. `$LASTEXITCODE` was
  captured explicitly to files. No bare root pytest was run at any point.

## RED evidence (pre-fix)

- Target node: `tests/test_managed_service_control_integration.py::test_authenticated_commands_preserve_shared_runtime_and_configuration`
- Exit code: **1** (`red_node_exitcode.txt`)
- Exact failure captured in `red_node_output.txt`:

  ```
  status, plan = await command("a", "start", "plan")
  >       assert status == 200 and plan["allowed"]
  E       assert (403 == 200)

  H:\nexus-wcc-v01\tests\test_managed_service_control_integration.py:123: AssertionError
  ```

- The 403 is the ND-05 fence refusal on the first fenced POST (`/api/service-control/plan`).
  Precision note: pytest does not echo the response body, so the refusal reason
  `routing_scope_attestation_missing` is established by the fence contract (no
  `X-Nexus-Routing-Scope-Attestation` header sent → `REASON_MISSING` in
  `qualification_fence.py::evaluate_attestation`), not by a literal string in the captured
  output. This matches the leak description in the L41 receipt §5.4.

## Fenced-endpoint identification (read-only)

From `src/nexus/management/qualification_fence.py` (read-only), the fenced operation set is:

| Method | Path |
|---|---|
| POST | `/api/services` |
| PUT | `/api/services` |
| POST | `/api/service-control/plan` |
| POST | `/api/service-control/action` |

Server ordering confirmed in `src/nexus/management/server.py` `protect()` (~lines 299–316):
401 session check → CSRF 403 → fence. Within the target test file, the **only** requests that
hit fenced endpoints are the POSTs issued by the local `command()` helper, which posts to
`/api/service-control/{route}` with `route` ∈ {`plan`, `action`} — both fenced. The file never
requests `POST/PUT /api/services`. The unfenced requests (`GET /api/service-control` ×3 and
`POST /api/login`) were left without the attestation header, per the bounded-slice instruction
to add the header to fenced-targeting requests only.

## Exact change made

Single source file edited: `tests/test_managed_service_control_integration.py` (10 insertions,
5 deletions). Pattern matched to the cohort reference
`tests/test_management_service_control_http.py` (imports the fence constants and sends
`ATTESTATION_HEADER: FENCE_CONTRACT`), scoped to the fenced calls only:

The following is the verbatim `git diff` output, sealed as `source_diff.txt` in the evidence
directory:

```diff
diff --git a/tests/test_managed_service_control_integration.py b/tests/test_managed_service_control_integration.py
index 0e4ce24d..b80a1368 100644
--- a/tests/test_managed_service_control_integration.py
+++ b/tests/test_managed_service_control_integration.py
@@ -11,6 +11,7 @@ from aiohttp.test_utils import make_mocked_request
 import pytest
 
 from nexus.management.bootstrap import prepare_state
+from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
 from nexus.management.runtime_adapter import RuntimeServiceAdapter
 from nexus.management.server import create_app
 from nexus.management.service_control import (
@@ -88,15 +89,16 @@ async def test_authenticated_commands_preserve_shared_runtime_and_configuration(
     app.freeze()
     session, csrf = "", ""
 
-    async def request(method, path, body=None):
+    async def request(method, path, body=None, extra_headers=None):
         raw = json.dumps(body).encode()
         payload = Mock()
         payload.readany = AsyncMock(side_effect=[raw, b""])
+        headers = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
+                   "Content-Type": "application/json", "X-Nexus-Session": session,
+                   "X-Nexus-CSRF": csrf}
+        headers.update(extra_headers or {})
         incoming = make_mocked_request(
-            method, path, app=app, payload=payload,
-            headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
-                     "Content-Type": "application/json", "X-Nexus-Session": session,
-                     "X-Nexus-CSRF": csrf},
+            method, path, app=app, payload=payload, headers=headers,
         )
         response = await app._handle(incoming)
         try:
@@ -117,6 +119,9 @@ async def test_authenticated_commands_preserve_shared_runtime_and_configuration(
             "service_id": name, "action": action,
             "expected_control_revision": snapshot["control_revision"],
             "expected_configuration_revision": snapshot["configuration_revision"],
+        }, extra_headers={
+            # ND-05 routing-scope attestation; plan/action are fenced operations.
+            ATTESTATION_HEADER: FENCE_CONTRACT,
         })
 
     status, plan = await command("a", "start", "plan")
```

No assertion was changed, no expected status that is not 403-due-to-fence was changed, and no test
semantics were altered. The fence contract value used is exactly `nexus.routing-scope/1` via the
imported `FENCE_CONTRACT` constant; the string `"0"` note in the task brief concerns
`expected_configuration_revision` in the fence lane's sealed set and is not applicable to this
file (this test reads the revision from the live snapshot, unchanged).

## GREEN evidence (post-fix)

1. **Single node** — `tests/test_managed_service_control_integration.py::test_authenticated_commands_preserve_shared_runtime_and_configuration`
   - Exit code: **0** (`green_node_exitcode.txt`)
   - `green_node_output.txt`: `1 passed, 1 warning in 0.50s`
2. **Full file** — explicit path `H:\nexus-wcc-v01\tests\test_managed_service_control_integration.py` (the file contains exactly **1** test)
   - Exit code: **0** (`green_fullfile_exitcode.txt`)
   - `green_fullfile_output.txt`: `1 passed, 1 warning in 0.53s`

Full-file test counts: **1 collected, 1 passed, 0 failed** in both the single-node and full-file
runs (identical population; the node is the whole file).

Observation (recorded, not a deviation): the 1 warning in the GREEN runs is an aiohttp
`NotAppKeyWarning` at `src/nexus/management/server.py:327` (`request["management_event"] = event`).
It is inherent to the server's instrumented-path for any successfully attested fenced operation
and does not occur in RED because the fence refusal precedes line 327. It is pre-existing
server-side behavior surfaced by the fix, not a test-side regression; it was not silenced or
otherwise altered.

## Guard-line verification

All three runs (RED node, GREEN node, GREEN full file) printed both guard lines; extraction in
`guard_lines.txt`:

- `Packaged imports: <repo>/src/nexus; offline guard active`
- `Offline guard blocked events: []`

**Discrepancy recorded (not faked):** the task brief expected the literal path
`H:/nexus-wcc-v01/src/nexus` in the first guard line. `scripts/safe_pytest.py` (line 171) emits
the fixed placeholder `<repo>/src/nexus` regardless of the checkout location. The guard was
active in every run and the blocked-event list was empty in every run; only the path rendering
differs from the brief's expectation. The script was read only, never modified.

## Credential scan

All evidence files were scanned before writing the receipt for secret-like patterns
(password/passwd/secret/api[_-]?key/token assignments/Bearer/PEM blocks/AKIA/ghp_/sk- prefixes):
**no matches**. The only credential-adjacent literal in the captured outputs is the synthetic
fixture line `runtime.credentials_store.set_credentials("east:alpha", "synthetic", "synthetic")`
echoed by the pytest traceback from the test's own source; it contains no real secret material and
was preserved verbatim for evidence fidelity. No credential literals of any kind appear in this
receipt.

## Boundary attestation

Files touched by this slice (complete list, verified with `git status --porcelain` and
`git diff --stat`):

1. `tests/test_managed_service_control_integration.py` — modified (the only source edit; 10 insertions, 5 deletions).
2. `docs/web-control-centre/attestation-fix-followup-receipt-20261210.md` — new (this receipt).
3. `docs/web-control-centre/evidence/attestation-fix-followup-20261210/` — new evidence directory:
   `red_node_output.txt`, `red_node_exitcode.txt`, `green_node_output.txt`,
   `green_node_exitcode.txt`, `green_fullfile_output.txt`, `green_fullfile_exitcode.txt`,
   `guard_lines.txt`, `source_diff.txt`, `hash_manifest_sha256.txt`.

No changes under `src/nexus/`, no changes under the `nexus/` mirror (this slice has no mirror
obligation — the change is test-side only), no fence files touched, no other tests touched, no
other documentation touched.

## Fence non-modification statement

`src/nexus/management/qualification_fence.py` and `src/nexus/management/server.py` were **not
modified** — they were read only, to identify the four fenced routes and the refusal ordering.
`git status --porcelain` shows no modifications under `src/` at any point. The fence was not
weakened, and no test assertion was weakened. The test-side fix sends the real attestation header
value `nexus.routing-scope/1` on fenced requests only.

## Deviations

1. Task-pin discrepancy: run-time HEAD `26bebe3f` vs task pin `9e2c559a` (ancestor relationship
   verified; in-scope files byte-identical between the two — evidence valid against both).
2. Guard-line path rendering: `<repo>/src/nexus` placeholder instead of the literal absolute path
   expected in the brief (script behavior; recorded, not faked).
3. Refusal-reason precision: the captured RED output shows status 403 but not the reason string;
   the reason `routing_scope_attestation_missing` is derived from the fence contract, as stated.
