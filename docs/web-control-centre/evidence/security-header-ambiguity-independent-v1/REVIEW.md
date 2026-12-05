# SEC-H independent bounded review

**Verdict: ACCEPT_SCOPED_SOURCE + INSTALLED_EVIDENCE_REVIEW.** No critical source finding.

Candidate `874a65cf4d95d517832e08b14ebee98293654dec` against
`93980c2ee37b0d61de0a90d98d6ad2336edb4335`.
Raw Git server SHA256:
`cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f`.

## Source/custody

- Exact diff: six added lines in each equal server mirror. Only one of 94 package
  files changes; other 93 remain unchanged. Independent Git/working-source
  comparison and dependency pins: `custody.json`, reproducible with `custody.py`.
- Case-insensitive `getall` cardinality checks exactly five names, including
  identical duplicates. No normalization, first/last choice or concatenation.
  Absent optional headers unchanged; Host still required by existing comparison.
- Guard follows existing remote/proxy rejection and precedes query/authority
  comparison, session lookup, operation-event creation and handler/token use.
  Fixed 400 passes through existing no-store/CSP/other protections.
- Original fifteen regression oracles at baseline `e1c9211f` remain byte-for-byte
  present. Parent baseline 15 failures + existing8 passes and affected46 passes
  are retained historical evidence, not independently replayed here.
- No engine, Docker manager, state/schema/default, persistence or UI change.
  Broader unchanged runtime/platform scopes are not reopened.

## Independent execution

Command (fresh reviewer directory):
`F:/GitHub/nexus/.venv/Scripts/python.exe -B -P run_review.py`

Unchanged owner `safe_pytest.py`, packaged-src priority/import checks, fresh private
G: LOCALAPPDATA/TEMP/cache, existing Loguru/cleanup plugins.
**8 passed, 4.79s pytest-reported, exit0; blocked-events[]** (`results.txt`).
No application sockets, HTTP listener, subprocess, VPN or browser under test.
The existing guard permits only Windows asyncio's internal wakeup socketpair;
this is not a claim of zero OS socket activity.

Named controls:

| Control | Observation |
|---|---|
| ORDER-5 | All five names: invalid-first/valid-second, valid-first/invalid-second, and mixed-case triples return fixed400 on real login and logout dispatch; login capability bytes preserved; authenticated session survives rejected logout. |
| COMMA | One comma-valued field remains one field: Host/Origin/fetch reject403 at public login without consumption; session/CSRF comma values remain ignored at public login. Protected logout preserves original comparison failures (403/403/403/401/403), no invented duplicate policy. |
| EARLY | Direct shared middleware: session lookup, token consumer and handler spies never enter for ambiguous login/mutation; no operation event. Fixed error does not echo synthetic secret values. Existing proxy403 wins over duplicates. |
| COMPAT | Absent optional headers/unrelated mixed-case repeats work; missing Host rejects; ordinary login, protected session, logout and post-logout401 work. Response protections retained. |

Initial attempt retained: **7 failed, 1 passed, 4.86s, guard[]** in
`results-initial-fixture.txt`; original fixture in
`test_independent_headers-initial.txt`. Failure was missing JSON Content-Type in
reviewer's request constructor: expected normal login200 received415.
`server.py:724–726` rejects before body parse and `consume_login` at line343.
All fifteen preauth duplicate/triple checks and their preservation assertions
had already passed before those five normal-login stops. Only constructor now
adds Content-Type; all semantic assertions unchanged. This was one fixture
correction/retry, not a repaired product defect or suppressed failure.

## Installed evidence: static independent review only

`installed-evidence-review.json` pins the public snapshots and existing LOG-A
recipe `cb6066b9836d3af599552207ea867a5dae4a88ef`, SHA256
`ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc`.
Wrapper SHA256
`c51a78c7eb79ede88c7967a5eaabf8b5047d6a58ff4d7b95d5e6814c8b55aa6f`
has exactly five guarded substitutions (candidate/base/server/test/node), no
guard or oracle edit. Bound recipe statically compiles. It builds one wheel,
offline installs to an owned target, checks exact94 wheel/target bytes and five
entries, and binds canonical safe_pytest.SRC/import-origin enforcement to target.
Legacy literal src banner is not import evidence.

Public custody's full94 map independently equals pinned Git. Parent reports
five selected login-preservation cases passing, 4.95s, exit0, guard[], and
post-replay exact94 closure. These are repeated source cases, not five new
unique cases. Wheel SHA256
`fc61d1c351d0aa973c048e4f4b382d211d2592a31b64b04fbfc54a605b9c1517`.
Reviewer did not rebuild/install/replay or inspect private shipping targets,
states, keys or logs. Static evidence consistency is accepted; independent
artifact execution/real-wire behavior is not claimed.
Public evidence snapshots verified directly from immutable
`a0c85ebf0212fa39fa03c55bae6935655a969c2b`, not just working files.
Source test/launcher raw Git hashes independently match parent's stated
`ad4a76da87c17dcaf487fdfb198634160177713fd2b0a0a5355c20bbf1171526`
and `7ae07b2f53bb6a2e5c73723cc38ae8eb75a1afca2ca5e1c1c99c0c625caadae0`.

## Authority, limits and next action

AGENTS/handoff/goal/frozen SEC-H contract and bounded approach read. Pinned private
orchestration authority SHA256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`
is carried from parent, not independently recovered/latest-certified.
Native G00/G17 and G12 cost holds remain. No native method certification,
whole-product security acceptance, installed-browser/ordinary handoff,
native-wire, final UX/human or live qualification.

Selected held-out review rather than repeat46: resolves order/cardinality/early
entry uncertainty without rebuilding unchanged delivery scope. One fixture retry
is recorded; active time/provider cost/tokens/throughput savings UNKNOWN.
Actual functional validation completed above, not merely planned.

Next parent action: integrate this packet with separately produced installed5
facts, then serial feature checkpoint/readback and README-only default index;
continue the next authorized concrete functional slice. Wire/native installation,
ordinary handoff, final UX/human and live holds remain separate and require their
own authority/evidence. No commit/push/main/index/global-config or owner writes
were performed by this reviewer. Packet contains only public-safe evidence;
private synthetic states/logs are excluded.
