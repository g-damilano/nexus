# SEC-H — reject ambiguous management authority headers

## Frozen bounded contract

Base published feature `93980c2ee37b0d61de0a90d98d6ad2336edb4335`.
Outcome: one shared management middleware rejects repeated authority/security
headers before session lookup, login token consumption or any handler.
Reject duplicate Host, Origin, Sec-Fetch-Site, X-Nexus-Session and X-Nexus-CSRF,
case-insensitively, including identical repeated values. Do not select first/last,
normalize or concatenate credentials. Fixed400 response, existing no-store/CSP
and other response protection retained.

Baseline hypothesis: current headers.get selects first and accepts duplicates.
Capture before repairing; route a demonstrated failure to server middleware.
Tests cover each protected name, identical/case-variant/conflicting repetitions,
preserved session and unchanged canonical state. Ordinary single-valued requests
and absent optional headers remain compatible; repeated unrelated headers remain
allowed. Authentication/CSRF/loopback/Host/Origin rules and ordering of all
non-ambiguous requests otherwise unchanged. No cookie transport or proxy support.

Write set: paired management/server.py, existing security review test helper and
focused cases, receipt/frontier. No engine, state/schema/default/persistence/UI/
installer/image or retained lab change. Synthetic fresh G: files only; source
tests in-process, no socket/process/VPN. Installed seam separately required for
delivery; no ordinary handoff or whole-product security claim.

Select minimal shared guard over per-route patches or duplicate-header
canonicalization. The latter preserve parser disagreement or multiply authority.
Reuse existing source tests/harness; no frontend/framework or broad unchanged
cohort replay. Run supported safe_pytest baseline and affected replay, retain
failures and exact populations, independent review and exact GitHub readback,
README-only main index. Actual cost unknown, G12/native/full G00/G17 holds
unchanged; apply existing pinned directive and bounded approach, not native
method certification.

Routine test fixture locator corrections may be versioned without weakening
semantic assertions. Stop on permission/safety failure. No external authority
required for this source-only security correction.

## Baseline observed before production repair

[Exact result/command/pins](evidence/security-header-ambiguity-v1/baseline.json):
15 new cases FAILED, existing8 passed, exit1, guard blocked-events[].
All fifteen ambiguous requests returned200 instead of400. Later preservation
assertions were NOT_RUN in those failing cases. No permission/environment failure
or evaluator defect: actual shared middleware selected first values and allowed
logout. Preserve this frozen test/source baseline in Git before repair.

## Minimal production repair and affected replay

Baseline preserved at `e1c9211f` before production repair. Shared middleware
uses case-insensitive multidict.getall cardinality, not value comparison or
first/last selection, for exactly five protected names. Rejects before session
lookup, operation-event creation and handler; all errors retain security headers.
Paired server sources remain identical; no other package source changes.

[Affected replay](evidence/security-header-ambiguity-v1/source-results.json):
**46 passed**, exit0, guard blocked-events[]. Includes original15 regressions,
five no-login-token-consumption cases, two compatibility controls, existing8
security and16 server tests. Existing warnings retained. This is in-process source
evidence, not wire-parser or installed browser proof. Source/static review by
parent is single-agent; separate independent review and installed qualification
are pending before closure/publication.
