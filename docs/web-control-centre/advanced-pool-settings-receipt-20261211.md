# S1 — desired regional advanced pool settings

## Frozen contract (before source/test edits)

Base `c8b3a5494d83ea55d5ad001337d8d44eee5be29e`; preserve concurrent provider
and documentation work. Owned paths: configuration/server source plus exact root
mirrors, new `tests/test_management_advanced_pool_settings.py`, this receipt and
`evidence/advanced-pool-settings-20261211/`. No commit/push/index or UI authority.

Outcome: protected in-process HTTP GET/PUT `/api/advanced/pool-settings` consumes
the canonical ConfigurationStore, rather than an unconsumed helper. GET returns
whole-document byte revision, persisted-desired/not-applied labels and allowlisted
effective regional main/backup/discovery/rotation plus saved affected listener
port/service-ID rows. Default/inherited entries are explicitly read-only.
PUT accepts exactly `expected_revision`, `region`, and one or both of `main`,
`rotation_interval`; main is a positive JSON integer (not boolean), rotation is
a finite JSON number (not boolean; zero/negative retain legacy rotation-disable
meaning). Unknown fields, per-port overrides and backup/discovery edits fail.
Only already explicitly saved, unambiguous canonical regional keys are editable.
Canonical runtime parsing and defaults are reused, never changed. Existing
backup/discovery must remain exactly one. Reject malformed/ambiguous pool state
with fixed secret-free errors, without rewriting it.

Default-only/absent regional writes are held: adding a first region can cause the
legacy parser to synthesize wildcard main=1 instead of the built-in wildcard,
and would require a new materialization policy. This slice does not choose one.
Numeric saved entries remain numeric for main-only edits; a rotation edit expands
only that entry to its equivalent effective main plus explicit rotation. Mapping
entries retain all unknown fields and all untouched values.

Affected services use the existing region→wildcard lookup, not endpoint location.
Increment existing explicit services' desired revisions when their effective
settings change; preserve their applied claims and exact member lists. Never
invent service identities for legacy listeners. No-op requests leave exact bytes,
revision and rollback capability unchanged. Changed writes use existing CAS,
atomic replacement and store-local exact-byte rollback; credentials' opaque value
bytes and unknown data survive existing JSON serialization (format/encoding may
change, as in the existing store). No decrypt/re-encrypt/new persistence authority.
HTTP returns no rollback capability. Shared auth/session/Host/Origin/CSRF/security
headers remain the authority; this is desired-only, not a runtime control action.
No runtime apply/start/rebind, inventory/network/profile qualification or workers.

NO_CHANGE: advanced values remain available only to manual configuration, with no
secret-free management read/edit seam. Chosen candidate reuses one transaction
authority and parser, unlocking later explicitly disclosed UI work. Rejected:
per-port schema, new defaults/materialization rules, arbitrary JSON patch and UI
redesign. Native methods: pinned v0.3 recovered from authorized existing local
custody and SHA256 verified `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`;
native authority remains separately held per `method-authority-recovery.md`.
Substitute: structured contract comparison and source-grounded counterexamples,
not native method certification or independent review.

Oracle: file-only synthetic configuration tests, existing immutable configuration
dependency cohort, and new mocked aiohttp dispatch exercising actual middleware/
routes/store (no listening sockets). Inspect harness/tests before scoped baseline
and after runs using `J:\GitHub\nexus\.venv\Scripts\python.exe -B -P
scripts/safe_pytest.py`; packaged imports and offline audit guard required.
Capture verbose exact node population, exit/failures, guard outcomes and mirrors.
Independent validation follows coordinator source commit, not this build pass.
Stop affected scope for protected requirement conflicts or new persistence policy.

## Execution / residual gates

**BUILD PASS_SCOPED / LOCAL_ONLY, ready for coordinator commit then independent
validation.** Head advanced to documentation-only
`ea8e1047e311d6b5490a552569c5638c5faebfc1` during execution. No intervening source
was overwritten; provider accounts/test files belong to the other lane.
All four owned source/mirror files have exact byte equality in their pairs.

Commands (existing launcher explicitly loads `pytest_asyncio.plugin`, disables
plugin autoload, clears operator Nexus environment, isolates cwd/state and checks
packaged imports; no harness changes):

```powershell
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -v tests/test_management_configuration.py tests/test_management_configuration_review.py
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -o addopts= -vv tests/test_management_advanced_pool_settings.py tests/test_management_configuration.py tests/test_management_configuration_review.py
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -o addopts= -vv tests/test_management_advanced_pool_settings.py
```

| Phase | Exact population | Result | Guard | Elapsed pytest |
|---|---|---|---|---|
| Fresh pre-edit baseline | configuration51 + configuration_review5 | 56 passed | packaged source; blocked events `[]` | 0.58s |
| Initial candidate | new42 + same unchanged56 | 98 passed, shell exit0 | same | 1.38s |
| Final candidate | new43 (adds committed-candidate projection race) | 43 passed, shell exit0 | same | 0.90s |

Evidence: [manifest](evidence/advanced-pool-settings-20261211/manifest.json),
[baseline](evidence/advanced-pool-settings-20261211/baseline.txt),
[initial after](evidence/advanced-pool-settings-20261211/after-initial.txt),
[final after](evidence/advanced-pool-settings-20261211/after-final.txt).
Verbose after logs retain every node and outcome, including the exact unchanged
56-node baseline population. Python3.12.10 / pytest9.2.0 / pluggy1.7.0 on Windows.
Raw file hashes distinguish local CRLF from Git LF; normalized equality is
recorded separately. Logs contain synthetic test activity only, with repository
and interpreter roots replaced by placeholders.

Failure accounting: no assertion failures or blocked audit events. Initial
PowerShell `2>&1 | Tee-Object` invocation returned shell exit1 because the
existing pytest-asyncio unset-loop-scope warning arrived on stderr; pytest
reported 56 passed. Its numeric child exit was not separately captured. Retained
as an adapter failure, not silently promoted to a clean command. Subsequent
commands explicitly propagated `$LASTEXITCODE`; no warning suppression, harness,
oracle or product-default change. The unchanged56 dependency cohort passed in
that confirmed-exit0 run. No new baseline replay was needed.

Single-agent desk review found that a post-commit reread could misattribute a
later external writer's state to this save. Final code projects the candidate
inside the existing mutation, then attaches the committed revision; new43
includes the external-after-replace counterexample. Replayed only affected new
settings/HTTP cohort; no old transaction path changed in that repair. This is
producer review, not independent validation. The existing external-writer
check→replace OS race ceiling remains unchanged, as documented by the store.

No other-lane account tests, runtime workers, real credentials/configs, inventory
reads, sockets, subprocesses inside the test guard, Docker, deployment or live
qualification ran. In-process requests use the existing real-body parser helper
and stub control; no runtime command is invoked. Existing service endpoints,
backup/discovery constraints, parser/defaults, credential semantics, protected
HTTP middleware and rollback are unchanged. Regional writes advance affected
explicit desired revisions only and never create an applied/observed claim.

Required next: coordinator source/test/receipt commit, independent committed-source
validation and exact readback/index publication. Inherited/default-only write
policy remains held; a subsequent UI must surface read-only state, shared-region
impact and desired-not-applied status rather than imply per-service overrides.
No rendered editor, installed/live acceptance, native certification or G16/G17
closure claimed. G00 native-method and integrated product/deployment/security/
accessibility/human gates remain held. Active/wait time, tokens/provider cost and
comparative efficiency unknown; pytest elapsed above is not total work cost.
Functional settings read/save obligations are producer-qualified only. Next
frontier is independent validation and later advanced-disclosure consumer wiring,
not a new engine/schema or broad test redesign.
