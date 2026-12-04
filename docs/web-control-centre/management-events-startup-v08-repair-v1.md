# V08 startup restoration — bounded producer repair

Disposition: **scoped producer PASS; independent acceptance and integration HOLD**.
A02 remains paused at `9775aeb7`; no rebase or feature/main/index work.

## Source and responsible-origin repair

Requirements frozen before product edit at `0bba1c3a`. Immutable candidate5
product source: `f66af72c2272eb9e995739d8bc6c408ad2a0845a`. Test-only readiness/
source-boundary correction: `a17a98878955d559cace9d6c516d1fabe74d7a3f`.
See [requirements freeze](management-events-startup-v08-freeze-v1.md) and
[allowlisted exact results](evidence/management-events-startup-v08-v1/candidate5-functional.json).

Capture the startup request owner before calling `/api/session`. Both successful
and failed startup callbacks check that owner before publishing CSRF/workspace/
message changes. Startup alone passes the same predicate through `openWorkspace`
and its read-only `refresh`: check before entry and after the five awaited reads,
before assigning any projection. Existing ordinary callers retain their bodies
and behavior. Shared API/current-owner401 revocation, uncertain writes, mutation
fences, native plan/action confirmation and backend remain unchanged.

Exactly one of 93 package paths changes: mirrored `management/static/app.js`.
The other 92 paths, backend90 and five entrypoints remain exact. Existing16
source pins remain immutable: 14 spans raw-exact; two default bodies exact after
removing only the literal startup plumbing. Whole-app candidate4 hash likewise
normalizes only the five authorized literal changes. Negative controls reject
missing success/error/await gates. No assertion removed or passing claim borrowed
from the old whole-app proof.

## Actual replay, in execution order

1. Build offline wheel from a separate build copy of raw-LF Git candidate5;
   verify raw2952/source-root-wheel-install93/entry5 before browser execution.
2. Execute the original independent `sampler-v2.py` unchanged **first** against
   the installed candidate. Exact original V08 now passes: **22 PASS / 0 FAIL /
   18 NOT_RUN**, B CSRF preserved, actual next native plan200, no action.
   Historical candidate4 remains **21 PASS / 1 critical FAIL / 18 NOT_RUN**.
   Original eight evaluator controls were not repeated; their prior PASS is
   historical, not new evidence or independent acceptance.
3. Bounded actual current restore200/current restore401 cleanup, late real
   startup A401→B, and real startup configuration-await→B save/new draft all
   pass. Native B plans valid; no runtime action or write replay. All seven
   served assets unchanged before/after each task.
4. Unchanged original UI12 carry-forward passes all12 tasks, including shared
   current-B401 cleanup and late-A401 protection; guard events/blocked requests/
   page errors all zero. Three bounded producer runs likewise report zero.
5. Scoped source population: three files, final **20 PASS / 0 FAIL**. Exact
   command and fresh outside-source G: cache recorded in JSON. No broad suite.
   Repeat raw2952/package93/entry5 custody after original and after scoped replay;
   all three custody outputs byte-identical. Immutable source remains untouched.

### Retained negative attempts, not erased or counted as passes

- Current-session first attempt: Chrome owned-profile `DevToolsActivePort`
  PermissionError before exercise.
- Current-session retry1: real current200 restoration/plan passed; next reload
  readiness evaluation raced script initialization, then stopped. Versioned
  test-only correction waits for the actual startup response before reading
  session. Retry2 passes both current200 and current401.
- Scoped source v1: **18 PASS / 2 FAIL** because source-boundary strings still
  named pre-repair signatures. Versioned boundary-only correction retains all
  assertions; scoped v2 passes20. Both logs/populations remain private G:-owned.

## Reproduction and custody

Private artifacts remain under
`G:/NexusQualification/management-events-ui-runtime/`: candidate5 raw source,
separate build source, wheel, installed package, source blob proof, pre/post
custody logs, original reviewer packet recovery, every execution log/exit and
owned browser profile/state. Public JSON contains only facts/counts/source and
asset identities, never session/CSRF/token/config/key/history/incarnation values.

Use `PYTHONDONTWRITEBYTECODE=1`, the existing F: Python/dependencies, G:-owned
LOCALAPPDATA/TEMP/TMP and a fresh outside-source pytest cache. Original replay:
unchanged recovered `sampler-v2.py --installed <candidate5-installed>
--browser <Chrome>`. Bounded driver: `scripts/management_startup_v08_browser.py
--packet <unchanged-recovered-packet> --installed <candidate5-installed>
--browser <Chrome> --case current|late401|refresh-await`. UI12:
unchanged candidate5 `scripts/management_events_ui_browser.py --source
<candidate5-source> --installed <candidate5-installed> --browser <Chrome>`.

Only viewer-owner publication is authorized; exact remote readback is separate
custody, not acceptance. Parent owns integration/main/index. Pending event-read
B-availability remains separately NOT_RUN, not an asserted bug or repaired
claim. No full/core227/369/210/1194, Docker, collector or native replay. D02/A07
runtime-source, live/install, human/native/G00/G17 holds remain unchanged.
