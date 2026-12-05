# Independent static review — prerequisite/health execution recipe

**Verdict: ACCEPT_SCOPED_PREFLIGHT_EXECUTION_RECIPE**

Accepts the exact recipe and reduced qualification contract identified below.
This is **not a resource-gate release or an actual execution result**.
Fresh read-only allocation evidence for `10.254.253.32/28`, exact prepared-input
pin/freshness checks, and the parent's committed one-attempt release are still
required before actual execution. No allocation or private prepared tree was
inspected by this reviewer.

## Custody

Frozen source commit: `5a1f6af9e098864c21323ac9d77b080209634656`.

| Input | SHA-256 |
|---|---|
| Public `evidence/installation-preflight-v1/replay.py` | `be9291d6e90f71ff233abf049a2ec3ec8413e164c150d2cbba14ad75e80369ca` |
| Effective inherited Python | `fd64f653fc648c9a2abadcddccc73eb3eebb113e88539bafb7dd272221f60352` |
| Effective native fixture helper | `a46509afa35aed88b22133fa950cd7d6aef00f529939da3d9c6b43193e39ec37` |
| Public prepared-inputs record | `113a098ad90d18ad01466de4df44ab102db49aa48fe47887dc58240e0bd8dd18` |
| Public preparation result | `93fd4c879fd327bb97a718ab4711798fb14c34febda07b06c3f2743b03b099a7` |

Exact raw-Git source pins:

- Core: `da78060a4059e83b271e31e734cb97da14440705caed0ff956a6603daa30463e`.
- Compose adapter: `78a1002413097e369b9d04c2a8cb5539aaf4fcb357730517fe7a2060db5bad75`.
- Producer: `341e7ffb23cecf29f6fbb1fdfad2b3acf139ead4f0cc771840b30ae70be84e0b`.
- Unchanged port helper: `2d3f172ea1c2f32b7a1cde24cde2c98e8647b4c6ec15f1295158e5dd1cd3c4ab`.

The first three equal the prior independently accepted worktree source after
CRLF-to-LF normalization only. Public wrapper reconstruction verifies every
upstream hash and count-once substitution. Original image95 wrapper
`5e95b714...` reconstructs its expected `01f0826e...` Python and `e3ae81f2...`
helper before the new bindings are applied. No private wheel/proof is opened
during review. Qualified image remains
`sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14`;
wheel pin remains
`302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`.

Public input copies: `recipe-inputs/`.
Reviewer script/results hashes: `recipe-artifact-hashes.json`.

## Source-grounded observations

1. Import/reconstruction runs under non-main names. The inherited original
   19-request/auth/persistence `run` remains present but is not selected:
   the new CLI instantiates `PreflightJourney`, whose explicit `run` replaces it.
   Normal invocation requires exactly `--run-reviewed-preflight-and-health`;
   preparation and binding inspection are separate modes.
2. Inherited `load` checks recipe/helper/source/input identities and both bundle
   trees, then exclusively creates the one-attempt lock. This qualifier writes
   its lock/logs; “no operations” for conflicting preflight means no application
   prerequisite/Docker/resource actions, not zero qualifier or OS writes.
3. The actual source-free preflight calls are conflict, ready, and occupied-port.
   They check expected process exit and exact result code/outcome, strict false
   authority/resource/health facts, snapshot protected-access false and exact
   image/port/subnet. Creation evidence must remain absent for each case.
   The accepted canonical source supplies the nonmutating behavior; the recipe
   does not add a separate Docker-wide nonmutation observer.
4. The sole new bind allowance requires the exact live `occupied_probe` object,
   exact `127.0.0.1:18898`, and a zero-before/one-after bind budget. The fixture
   sets exclusive-address use, binds/listens only on IPv4 loopback, clears the
   reference in `finally`, and closes via the context manager before launch.
   Wrong objects, wrong addresses/port, a cleared reference and a second bind
   are denied. Parent connection budget is tightened from 19 to 2, not broadened.
   This is a Python parent audit guard, **not an OS/native-child sandbox**.
5. Only after the fixture closes, inherited `launch` invokes canonical approved
   Compose creation, reexecuting shared prerequisites. It verifies exact local
   context, canonical create/start events, expected fresh names/labels/subnet,
   no build/pull/recreate/removal, actual running identity and stable bindings.
6. New run performs only GET `/health` expected200 and unauthenticated GET
   `/api/configuration` expected401. It does not log in, call a private reader,
   upload profiles, save accounts/services, or activate routing. Canonical
   startup already verifies the health body through its existing health check.
7. Inherited fixture Stop verifies exact fresh-lab provenance, nonce, image,
   resource bindings and container ID before stopping that ID, then verifies
   nonrunning binding. Normal completion requires one fixture state call,
   zero private-reader calls, exactly two HTTP assertions, stable stopped
   metadata and unchanged original/derived bundles. Reported one Start/one Stop
   is grounded in the inherited launch event sequence and fixture-call count.
8. Exception cleanup is unchanged: absent ID, uncertain state/proof, or an
   already stopped lab means no additional state call; otherwise guarded
   Observe/Stop is attempted once and uncertainty is retained without retry.
   Recipe does not confer product ownership or retained-instance adoption.
9. Fresh run resets the process sequence, but its labels differ from preparation:
   001-conflict/002-ready/003-occupied versus 001–004-raw-git, followed by distinct
   launch/fixture/metadata labels. Actual `with_suffix`-derived command/stdout/
   stderr paths do not collide with the nine preparation process outputs.

No blocking recipe defect found within the reviewed contract.

## Pure independent controls

**25 PASS / 0.35 s / exit0 / offline guard blocked events `[]`.**
Python3.12.10, `-B -P`, reviewed `safe_pytest.py`, no unchanged broad suite rerun.

- Reconstruction/pin checks and consistency of the two public preparation records.
- Isolated audit-function positive and negative bind/connect controls, without
  adding an audit hook or opening sockets.
- `check_case` false-readiness, identity and evidence-existence counterexamples,
  using fake process output and review-owned temporary paths.
- New `run` executed only with fake socket/process/native/metadata/file seams:
  exact reduced sequence and release-before-launch; occupied-case exception
  closes the fake probe and prevents launch.
- Four inherited cleanup-hold controls; explicit-main/helper-boundary checks.
- Preparation/fresh-run log-path intersection check.

Script: `test_recipe_review.py`
SHA-256: `43838459c12d92ff686a3817f53c94917f8d6acefe4fffacc7b97d7d72d0124a`.
Outputs: `recipe-pytest-output-v2.txt`, `recipe-pytest-results-v2.xml`.

Retained initial attempt: **11 passed / 8 failed / 0.72 s / guard[]**.
The eight expected-rejection witnesses incorrectly expected `AssertionError`,
while the inherited pinned `require` raises `Hold`. The actual recipe rejected
all eight as intended. Reviewer oracle repaired to expect the precise inherited
`Hold` type and respective mismatch code; no recipe/product edit or weakened
expected outcome. Initial script/output/XML retained as
`test_recipe_review-initial.py`, `recipe-pytest-output.txt`,
`recipe-pytest-results.xml`. Six additional probe-failure/cleanup/main controls
were added for the final25 population. Counts are overlapping offline controls,
not new product or actual-CLI coverage.

Command from the owner checkout, with `LOCALAPPDATA` set to the review root and
`TEMP`/`TMP` set to its existing `Temp/opencode` (synthetic tests only):

```powershell
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B -P scripts/safe_pytest.py G:/NexusQualification/installation-preflight-independent-v1/test_recipe_review.py -q -o addopts= -p no:cacheprovider -p loguru -p scripts.egress_diagnostic_test_cleanup --junitxml=G:/NexusQualification/installation-preflight-independent-v1/recipe-pytest-results-v2.xml
```

## Execution ceiling / handoff

All reviewer writes are confined to
`G:/NexusQualification/installation-preflight-independent-v1`.
No real Journey construction, Docker/native subprocess, host prerequisite check,
socket bind/connect, private artifact/state/token read, desktop action, owner edit
or subagent occurred. Public preparation9-spawn results are consistency-reviewed
producer evidence, not independently executed preparation.

Eligible next action is the separately released **one fresh** reduced-scope
qualification on reviewed `.32/28`, after current allocation and exact private
input/freshness verification by the authorized parent. This review neither
reserves network space nor authorizes reuse/retry of a consumed or uncertain lab.
Actual CLI/HTTP/container outcomes remain NOT_RUN here.

This is canonical current-Compose prerequisite consolidation, not Nexus's first
prerequisite check or complete ordinary installation/protected handoff.
Earlier qualified95 19-request/auth/persistence evidence retains its original
scope and oracles; the new recipe does not claim to reproduce or replace it.
Held GUI-child preflight/source capsule, desktop `b6f...`, viewer restrictions,
publisher trust, native G00/full G17, full installation/security/accessibility/
human/live-service gates remain unchanged. No native-method certification.

Approach: focused changed-recipe semantic/custody controls rather than another
unchanged broad regression or held-desktop attempt. Active/wait/provider/token/
compute costs unavailable; no measured-efficiency claim. Next dependency unlocked
is recipe acceptance only; allocation and committed one-attempt release remain
the parent's independent obligations.
