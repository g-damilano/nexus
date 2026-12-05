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

## Installed seam freeze

Reuse the accepted offline LOG-A shipping recipe at `cb6066b9`, raw
SHA256 `ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc`.
[Closed binding wrapper](evidence/security-header-ambiguity-v1/installed-replay.py)
changes exactly five count-one bindings: candidate874a65cf, parent93980c2e,
expected raw server hashcc671c70, existing test filename and selected login5 node.
No guard/build/import-owner/94-member/wheel/entry5 oracle change. Fresh shipping
source materializes exact Git bytes, avoiding the canonical checkout's retained
ignored bytecode; no removal of that file or relaxed package closure.

One offline wheel, target-only no-index/no-deps/no-compile/no-cache install,
existing read-only build backend; no new environment/image/global installation.
Run selected five real in-process login/token-preservation cases against installed
source via the existing SRC binding. This necessary overlap is installed
qualification, not five new unique product cases. No real listening socket,
desktop/browser/normal handoff or VPN.

## Installed seam actual result

Frozen wrapper SHA256
`c51a78c7eb79ede88c7967a5eaabf8b5047d6a58ff4d7b95d5e6814c8b55aa6f`.
Command, same fresh G: environment as source replay:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P docs/web-control-centre/evidence/security-header-ambiguity-v1/installed-replay.py --source G:/NexusQualification/integrate-ux-docker-v1 --output G:/NexusQualification/security-header-ambiguity-v1/shipping
```

**5 passed**, exit0, guard blocked-events[]; existing pytest-asyncio warning.
[Custody](evidence/security-header-ambiguity-v1/installed-custody.json) and
[result](evidence/security-header-ambiguity-v1/installed-results.json).
Wheel SHA256 `fc61d1c351d0aa973c048e4f4b382d211d2592a31b64b04fbfc54a605b9c1517`.
Actual94-member wheel/target bytes, other93 unchanged and all5 entries verified.
After replay, exact94 target population and every file hash rechecked: no cache
artifacts. Canonical launcher's SRC target binding and collection-time import
ownership enforced; literal src/nexus banner is stale, not actual source import.
No source/fixture/oracle correction or failed installed attempt. Independent
source review pending; installed result will be evidence-reviewed, not a second
artifact build or repeated installed experiment.

Coordinator also compared actual checkout test and launcher ASTs to their
candidate Git blobs: exact semantic equality; raw Git pins recorded in installed
results. Server mirrors exact and only paired server.py changes across packaged
source. This checks actual replay inputs without accepting CRLF-normalized helper
authority or copying unchanged app sources into another evidence bundle.

## Independent acceptance and final bounds

[Independent review](evidence/security-header-ambiguity-independent-v1/REVIEW.md):
**ACCEPT_SCOPED_SOURCE + INSTALLED_EVIDENCE_REVIEW**.
Packet SHA256 `0435a71399c599cd3401317ca651c03d15d03c4ba952ca580bd7cf39d2592e66`;
15 payload hashes verified before extraction.

Independent8 held-out tests pass, guard[]: reverse ordering, mixed-case triples,
comma-valued single fields under the original comparisons, non-entry spies,
token/session preservation and normal/unrelated-header compatibility. No repeated46
or independent artifact rebuild. Installed recipe/custody/result were independently
read from immutable `a0c85ebf...`, full94 map checked against exact Git source.
Producer installed5 is evidence-reviewed, not independently installed-replayed.

Reviewer's initial7FAIL/1PASS is retained with original test and output: missing
JSON Content-Type in the review fixture yielded415 on ordinary login. A constructor
header correction preserved all semantic assertions; final8 passed. This is fixture
rework, not a new product defect or a compensated gate failure.

Protected requirements preserved: one application/control plane, legacy engine,
exact membership, credential persistence/key handling, lifecycle and UI assets.
Only paired server middleware production changes. No retained labs, bytecode,
operator state, credentials or Docker authority modified. Publication includes
original baseline/source/installed and independent failed-prefix history.

Newly qualified obligation is SEC-H early unambiguous management authority-header
handling in source and installed in-process application. No application listener,
real wire-parser, browser/human/ordinary handoff or whole-product security claim.
Method authority remains the recovered pinned v0.3 and original-source locators
in the handoff/method receipt; unresolved latest native methods are not certified.
G00/full G17, G12 comparative cost and final installation/security/accessibility/
human/live gates remain HOLD. Active/wait/tokens/provider/compute cost UNKNOWN;
test elapsed is not savings. Next concrete frontier remains ordinary protected
handoff/acquisition/recreation/recovery or distinct integrated acceptance when
their prerequisites are available, without repeating closed restart/compatibility
labs or bypassing viewer/desktop holds.

Exact owner/feature remote readback and main README-only index are the final
publication operations; no runtime main merge, release or VPN operation.

### Publication custody completed

Exact feature/integration readback at
`b801fcfcab667c9bb95381f49cd96d33a4565945`:35 path records/31 unique exact
blobs; owner `a0c85ebf0212fa39fa03c55bae6935655a969c2b`.
Main `0ffb4544271611794ec0b6f81b5e216db62a63cc` changes README only, exact
bytes verified. Fresh actual wire qualification is a separate
[SEC-H-HTTP increment](security-header-http-v1.md), not a repeated source suite.
