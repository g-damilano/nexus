# Round 18 — durable diagnostic-history publication

Date: 2026-12-03. Feature branch; no live VPN or host-service changes.

- Source: `0525a2a824a491da714efdcd1f4ac27043687c9c`.
- Parent: `eac83897993c43f50f90fc05da8bac163f090589`.
- Published tree: `02c4726e76490b08eaed4524f27c057a6e4783ca`.
- Exact GitHub readback: **77 changed paths / 72 unique blobs PASS**;
  commit, parent, tree, branch head and all changed bytes matched.
  See `evidence/round18/source-readback.json`.
- Main index: `6fdb027b249d70018d4fcb1ba851b83eac8f44a1`.
  **README.md only**, exact readback PASS; SHA-256
  `6a992ba318be042e914df8c743809f3b77a5856135c3080bad99325c3f7a2a30`.
  Immutable links include actual authenticated restart UI evidence and the
  mobile restart-gap render. See `evidence/round18/main-index-readback.json`.

Independent custody separately matched all **967 remote archive entries**, **77
changed paths**, **190 manifest inputs**, **89 mirror pairs**, seven unchanged
inputs, all **24 PNG hashes** and seven UI asset hashes. It reconstructed all
three negative-input populations and verified the README-only main commit and
seven immutable file links. See `evidence/round18/independent-custody.json`.
This was read-only custody, not a repeat of execution or a promotion of synthetic
admission/executor results into live evidence. Its pending-publication field
describes the review file before this follow-up commit; the follow-up itself
requires exact readback. G16 source/index custody passes for this declared scope;
native, full replay, platform and product holds are not overridden.

## Functional increment

One fixed private management-state snapshot now retains bounded passive request/
incident metadata. Seven-day eligibility, count/byte limits, private atomic
replacement, OS locking and raw-byte CAS protect custody. Unknown/corrupt/missing/
concurrently replaced snapshots and uncommitted prior files are held, never
automatically reset or deleted.

Authenticated diagnostics recover historical samples without restoring current
availability. Restart records a coverage gap; prior open incidents lose coverage
instead of resolving. Source/target intent, profile evidence, configuration
revision and observer epochs isolate generations. A later current sample does
not resolve an old generation's incident. UI discloses before-restart/prior-
generation records, retention, storage failure and truncated gaps/history.
Default management without a bound live runtime remains unknown.

File custody is not continuous uptime, live VPN proof, or cryptographic signing
against the authorized filesystem owner. Eligibility pruning is lazy on load/
write/authenticated projection, including empty configurations; a stopped
application cannot promise physical deletion on an exact wall-clock deadline.
Capacity/write failure is disclosed without changing dispatch outcomes.

## Actual validation

Frozen raw-Git tree: `1877d1abd07ae322ee720e58156a6416d8725bb0`.
All **190 inputs** match frozen/Git identities; all **89 packaged files** match
root mirrors, wheel and isolated installed bytes. Seven unaffected shell/style/
brand/bootstrap inputs remain unchanged. Changed API/UI/storage paths are replayed.

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
1 failed, 1681 passed, 5 skipped, 4 deselected
Offline guard blocked events: []

Explicit 32-file frozen-guard installed-wheel replay:
1008 passed
Offline guard blocked events: []
Observed installed import: nexus\__init__.py
```

Sole retained failure:
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`
on Windows. See exact populations/environment in `final-population.json` and
`final-package.json`. The real built wheel passes integrity/staging/verification/
candidate selection; `applied=False`, not a host installation.

Installed Chromium: **7 scenarios / 12 responsive viewport-state captures /
24 PNGs**, zero overflow, unnamed controls, sub-44px interactive targets, page
errors, blocked page requests or guard events. Actual loopback server shutdown/
restart, fresh application/adapter/session objects, login revocation/re-login
and private persisted bytes are exercised. Admission/executor outcomes are
synthetic; this is **one Python process**, not process-kill or power-loss evidence.
Mobile restart-gap and desktop corrupt-history-hold renders were inspected.

There are **53 new cases: 19 parent and 34 independently authored**. Independent
owned replay passed all 34 on its recorded hashes; subsequent narrow capacity/
compatibility refinements received static review and final parent/installed replay.
The reviewer found no material production defect on its final tested hashes.

Negative evidence is retained, not erased: initial hardlink fixture placement
caused the existing bootstrap to correctly refuse linked root state; an obsolete
second-empty-store assumption conflicted with safer missing-snapshot protection;
and full regression exposed **143 real optional-adapter compatibility failures**
plus the known Windows failure (**144 failed / 1537 passed**). Nested optional
lookup repaired compatibility without weakening old authorization/account/control
tests; affected scoped replay passed 212. Exact original fixture, review contract
and 190-input failed full source reconstruct from published reverse patches.

## Qualification ceiling and safety

Native G00, full G17, Linux/POSIX/FIFO/directory-fsync, process-kill/power-loss,
high-traffic snapshot performance, user-guided backup/repair, normal installation,
actual zoom/full accessibility, live routing, human acceptance and whole-product
delivery remain HOLD. Do not interpret passing synthetic fixtures or file fsync
calls as acceptance on an untested platform.

No external/VPN probe, privileged helper, host service enable/start/reload,
deployment, release, repository setting change or runtime merge into main.
Only newly allocated guarded loopback/browser fixtures ran. Identity, credential
key, configuration, routing, qualification and shared-tunnel authority remain
canonical. Private source, credentials, keys, state and raw private logs were not
published; test-log derivatives contain only permitted synthetic evidence.
Unrelated local CI/probe/evidence/log work remains preserved and excluded.

Next required: qualify process/crash/platform custody and practical guided repair/
backup while continuing toward the authorized clean-install-to-service journey.
See [round 18](round-18-durable-history.md) for contracts, alternatives, authority,
replay and remaining product gates.
