# Consumed public status v2 — bounded BUILD

## Frozen execution contract before source edits

Input HEAD `a1f17bcd8e4840e2e763f7277eeaabc06fd43b5e`, initially clean.
Authority is exact `public-status-observation-contract-20261211.md` §§1–8.
Implement its historical/coarse request evidence and DNS-unknown v2 delta only.
Current public saved-intent/runtime/profile capture remains NOT_DELIVERED; no
cached trust or live availability promotion.

Write boundary: diagnostics mirrors; status_projection mirrors plus identical
script seam; server mirrors; route test literal v2 delta; new public observation
tests; this new receipt/evidence. Other source/tests/fixtures/sealed records and
UI remain read-only. No commits/push/indices or live/network/operational work.

NO_CHANGE keeps an unused canonical source and falsely asserts DNS unconfigured.
Chosen minimal consumed slice: defensive memory-only diagnostics view, one pure
currentness evaluator shared with unchanged-effect authenticated snapshot,
v2 fixed public projection and actual login-free handler use. No health-engine,
pure binding producer or observation framework.

Private parity is non-compensatory: retain exact TTL60, clock/current binding
rules, result schema/reasons, retention/persistence and sticky incident effects.
Public view must never call configuration/identity, adapter/binding/profile,
history retention/load/save/persist, observer/control/timer/task/probe functions.
Use copied eligibility filtering at existing seven-day policy; actual event time
only, minute precision, conservative ties, fixed previous incident metadata.
Overall/routing/request state always unknown. No IDs/counts/private DTO or
chronology, DNS inference, qualification promotion or new currentness hook.

Fresh baseline command:

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_management_status_projection.py tests/test_management_status_route.py tests/test_service_diagnostics.py tests/test_service_diagnostics_review.py tests/test_diagnostic_history.py tests/test_diagnostic_history_review.py
```

**137 PASS /10.40s /native0 /guard[]**, packaged source; existing pytest-asyncio
unset-loop-scope deprecation. Side effects reviewed: existing diagnostic tests
use synthetic mocked request execution, generated temp profiles/state/history;
review/storage cases use bounded temp files/locks and in-process threads.
No sockets/VPN/real credentials or acquisition/full-suite replay. Input hashes
captured before baseline; preserve test populations/results and failures.

## Implementation / qualification

First coherent candidate: **215 PASS, 2 FAIL /9.10s /native1 /guard[]**.
Exact output retained in `evidence/public-status-observation-20261211/candidate-first.txt`.
Both failures precede public GET: new redistribution fixture requests19081 while
the shared fixture only permits self-route19080. Canonical `_validate_service_route`
correctly refuses. Earliest cause: missing synthetic redistribution intent in the
NEW test, not a production bug. One bounded fixture-only correction: populate
proxy `_port_redistribution[19080]=(19081,)` before canonical begin/completion.
No production source, private behavior or assertion changed. Correction budget
used1/1; no other failure may be softened or corrected as fixture drift.

Independent validator is separately assigned; no independent acceptance,
rendered/installed/ND-08/product delivery inferred.

## Corrected coherent result and final handoff

Same command/population plus `tests/test_public_status_observation.py`:
**217 PASS /8.35s /native0 /guard[]**. Population: original137 retained,
new80. Exact output: `evidence/public-status-observation-20261211/candidate-corrected.txt`.
Same existing pytest-asyncio deprecation; no product warning suppressed.
No acquisition/full suite/installation/browser/live replay. Test-run elapsed
total27.85s (10.40+9.10+8.35); active/wait/provider cost UNKNOWN. No comparative
efficiency claim or acceptance-register closure.

Implemented only:

- Canonical memory-only `observation_view` with existing seven-day eligibility,
  actual latest-event minute, conservative equal-time classification, fixed
  previous-request-issue metadata and detached allowlist. Null currentness is
  explicit at every shared evaluator call. No new currentness provider/hook.
- One pure evaluator shared with authenticated snapshot. Existing saved-intent/
  full fresh binding checks remain in the authenticated caller; retention,
  persistence, private result/reason/TTL and sticky incident effects remain there.
- V2 projector and consumed public route, DNS None unknown, overall/routing/
  request health unknown. V1 projector and design-comparison behavior unchanged.
- `/status` GET/HEAD skips session lookup only **after** shared admission. This
  addresses the independent source-observed blocker without exempting Host/
  origin/query/duplicate/security-header checks or altering other API gates.

### Discriminating observed assertions

| Frozen obligations | Bounded BUILD proof in passing affected population |
| --- | --- |
| PSO01/05/11 consumed v2/DNS/no invented health | Literal empty-route body plus actual begin/completion source and redistribution GET/HEAD for200/503; null currentness spy; exact DNS None/False/True and invalid falsy cases; v1 originals unchanged. |
| PSO02/03 whole-route purity/detachment | Each seeded source/target/status case makes6 GET/HEAD reads (empty/expired/malformed supplied capability, also malformed Cookie); all poison mocks uncalled. Manager session/private admin load/session, config read/snapshot, private status, diagnostics effects/binding/observer, adapter/profile/route validation, history load/save and asyncio task helpers poisoned after evidence creation. Session maps, ordered evidence/binding identity, sequence/epoch/storage, synthetic files+mtime, existing store attribute identities and runtime controllers/admission preserved. Nested direct view mutation cannot affect later views. |
| PSO04/12 evaluator/private parity | Public evaluator receives context=None;15 matched private cases compare literal baseline algorithm output/exception class, complete bounded evidence state and retention/persist counts with public view inserted. Valid, expired, negative/nonfinite/malformed clocks/events, foreign intent/member/profile/controller, restored/historical and store/no-store cases included. Original private suites additionally replay stickiness/inflight and history/restore effects. |
| PSO06/07/08 bounds/time |128/64/32 overflows, malformed shapes/kind/outcome/epoch/incident, exact numeric rejection;59.999 vs60, negative/nonfinite/missing age, future/rollback clocks, zero event time, inclusive seven-day cutoff and memory-only exclusion; retained state unchanged. No clock/HTTP/saved_at/config-revision time substitution. |
| PSO09/10/13 ties/incidents/privacy | Conservative ties with reordered service identities and changed outcomes; fixed historical binding only when all tied candidates historical; open/resolved/coverage_lost and independently eligible previous-issue summary; canaries/unknown keys excluded by exact closed schema. |
| PSO14 admission/mirrors/consumers | Host/origin/query/cross-site/forwarded and mixed-case duplicate-header negatives retained for GET/HEAD; protected401 and non-GET403 still invoke resolver. Existing route method/body/privacy tests remain strict. Only `/status` handler changed, not `/health`, private APIs or UI. Final source mirror bytes and Git blobs checked. |

These are single-BUILD replay observations, **not** independent PSO acceptance.
Assertions prove their tested fixtures, not arbitrary live objects, wire/browser
HEAD framing, platform isolation or fault-detection timing. No complete native
method certification is inferred; prior orchestration/native recovery limits
carry. No real credentials/private source/logs copied.

### Artifact identity / scope

`candidate-hashes.json` records source/test/canonical harness and contract hashes
at corrected replay. Final byte hygiene found diagnostics mirrors differed only
in CRLF/LF mixture while normalized Git blobs matched. Both were normalized to
UTF-8/no-BOM LF, with **no semantic text/Git blob change**, after replay; no
additional test run for newline-only normalization. Final hashes are separately
recorded in `final-hashes.json`; do not mislabel earlier raw byte hashes as final.
Projection three-way and server two-way physical-byte hashes already matched.
`git diff --check` clean (only Git line-ending conversion warnings).

Final normalized Git source identities:

- diagnostics both: `6651af520316ef111c8d2175aca36c90174ac40f`
- projection three-way: `7307f0ee3ef6a21a59f59630f051a7a84ffbbb6c`
- server both: `6ad0f418fd621da423a7cb0cbb0f10b8dad9b965`
- route test: `10eb3fef609a13d6b7d87a0be6a6951246dc4d1b`
- new test: `59741b5eb6636df2b0f289774aa13cfe44a943f7`

All unrelated files, original five read-only affected tests, canonical harness,
frozen contract, indices/registers/sealed records remain unchanged. New receipt/
evidence are the only documentation writes by BUILD. Validator-owned contract/
evidence remain read-only and are not claimed as BUILD work.

**Ready for integrator freeze/publication and independently gated exact committed
candidate review, not acceptance.** No in-flight tests/source writers from this
BUILD at handoff. No commits/push performed. Current public saved-intent lineage
and runtime/route/profile pure captures remain **NOT_DELIVERED future prerequisites**;
independent ingress/egress/DNS health, monitor, installed/browser/all-ND-08/G17
acceptance likewise remain undelivered. Public output deliberately cannot turn
green from retained request success.
