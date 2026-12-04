# LOG-E v1 — frozen authenticated bounded snapshot download

Input `cb6066b9836d3af599552207ea867a5dae4a88ef`, isolated owner
`work/runtime-log-export-v1`. Parallel package write set only mirrored server.py,
new export tests, current exact94 closure plus new delta, contract/receipt/evidence.
No restart/canonical/current-status/index/main edits, push or subagents.

## Contract (before code/oracle)

GET `/api/runtime-logs/export` uses SAME runtime_logs handler and unchanged
protection middleware. Success returns EXACT same fixed snapshot64 JSON/body/
metadata as GET `/api/runtime-logs`, application/json, with fixed
`Content-Disposition: attachment; filename="nexus-runtime-retry-logs.json"`.
Only successful200 gets attachment header. No-source/ordinary snapshot failure
uses existing fixed503 unavailable response, no attachment or exception reflection.
Ordinary GET never gets Content-Disposition and retains exact body semantics.

No new projection/writer/export framework, disk/file access/export, raw logging,
HTTP filename/path/source/content-type selector, query/filter/search/cursor,
archive/history/persistence, autoattach or logging setting. Same qualified exact
source class/volatile256 ring/max64 copied snapshot, explicit attachment/coverage/
retention/eviction/truncation/not-health metadata. Not a durable audit, complete
history, viewer/full D02 or ordinary user handoff.
Only fixed export path selects fixed header AFTER successful snapshot response.
No middleware, API auth/session/CSRF/query/cookie/origin/proxy policy change.
No changes to LOG-R883aa..., Logger/producer/retry/control, default unavailable
behavior, borrowed attachment or LOG-O startup/cleanup ownership.

## Acceptance / scoped execution

Baseline before edits ONLY unconfigured API and actual borrowed retry/API cases.
New compact cases: actual canonical ConnectionExecutor controlled failure→success
through actual Logger/source→protected GET/export exact body/header/security/
closed fields and credential/capability exclusion;270 facade records qualify only
new export's actual64/truncated/evicted seam; detached empty honest attachment;
None and ordinary snapshot failure503 without attachment; representative auth401,
origin403, query400 and forwarded403 BEFORE source call. No old full policy matrix.
Reads/export produce no source/ring feedback or handle changes; existing borrowed
cleanup seam replayed directly. Browser is canonical in-process aiohttp dispatcher,
original offline guard, no sockets/browser/actual host operation.

Source population:9 new cases +1 old borrowed seam +1 current exact94 closure.
Preserve all old proof data; append new LOG-E delta parentcb606/previous LOG-O
delta hash and only server2b57...→new hash, other93 identical, exact paired94.
Freeze source/test/manifest hashes before execution. Unexpected critical product/
tool/safety failure STOP with actual prefix/NOT_RUN suffix; only routine fixture
locator correction preauthorized, no oracle/threshold/source repair loop.
Source/tests/receipt local commit FIRST, then one offline wheel/installed original
new export node through SHA-pinned LOG-A recipe with only closed binding changes.
No new environment/deps/build harness/image/host qualifier or full-suite replay.

Recovered AGENTS/handoff/goal and latest bounded LOG-R/A/O/H authority/evidence.
Pinned private directive8e0522... and original CALR_ROUTE83d9410.../RVR5bcc072...
rehashed read-only; content carries, no private source copied. Native/latest
G00/G17 unresolved; single-agent structured requirements/architecture/counterexample
substitute, not native/independent certification.
Selected minimal shared handler over NO_CHANGE (no download) or viewer/framework
(held/unnecessary). Prior scoped source/auth/lifecycle/host evidence carried;
no repeated setup/review cohorts. Cost/active/wait/tokens UNKNOWN; no efficiency/
convergence claim. Parent owns serial integration, independent review/publication/
remote readback/README index; viewer/handoff/native/human/live/full product held.
