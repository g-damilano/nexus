# A07 UI candidate2 — retained-filter oracle correction

First actual Chrome cohort on immutable `72879e86175626f507af3016155a5a8574f8a1da`
did not complete: assertion in `UTC-service-filter` expected128 rows after
clearing service, despite intentionally retained Info/time filters. Actual
product correctly clears only Service, not silently widening other filters.
This is a test-oracle originating error, not permission to change product policy.
First log/private output/failure phase remains retained; no pass inferred from
partial progress. Candidate1 source/wheel/package remain immutable.

Only browser fixture changes: require retained Severity/Since and exact2 Info
rows after explicit All services. Strengthen late-export control: clear other
filters explicitly, require actual fetched export JSON matches reviewed page
before delaying it, then hide context and require no download. This ensures
epoch fencing, not incidental payload mismatch, is the discriminating oracle.
Retain safe partial facts on any subsequent failure. No production, backend or
original status-workspace test changes; no secret/timer/readiness assertions
relaxed, skipped or hidden. Revised test source freezes as a new cohort before
browser replay. Same raw93 package; all A01/core pins and five entries preserved.

Historical unavailable-feature assertion really failed first on frozen candidate1:
**1 failed in0.14s, zero guard events**, exact original test body/hash retained.
Affected candidate1 API/custody **25 passed in9.96s, zero guard events**, one
existing request-storage warning. This is not completed browser qualification.
Source baselines and all earlier backend205/227 cohorts remain separately scoped.

Use new source/build/wheel/install/proof names for candidate2, both LF archive
flags, fresh outside-source caches and no bytecode. No broad validation, UI
integration, backend/owner mutation, push/main, live/native/installation work.
Full D02/A07 and actual200%/human/runtime-log scope remain held.
