# FA-WORKER-IR-01 — exception-safe startup ownership

2026-12-03. Base GUI commit
`18ccf34854d9a663810f9de0b1d4ced21e4e592b`, parent4f. Local owner branch only;
no integration/rebase/push. **Actual-token lab remains CLOSED** pending parent/
independent review of this exact repair.

## Independent finding retained

Read authorized independent `review.json` and exact
`startup-allocation-fault.ps1`, SHA-256
`653539bf3a620cfa491c9f7176bb364a5afd4242db57e252e6aaa4f75bb67d5a`.
Its4f counterexamples showed:

- Runspace allocation failure left an already-created permit checkable.
- PowerShell allocation failure also left its earlier runspace openable.
- The in-try, unscheduled BeginInvoke failure positive control was clean.

Original **two failures/one good control**, original script/log/exit and
reviewer's earlier parser/setup failure remain unchanged in the independent G:
root. No observed token leak/auth bypass/orphan child was established.
This repair does not relabel the old findings PASS or replace their oracle with
an author-only test. No resource exhaustion was induced.

## Narrow source change

Only production file changed: `scripts/first-access-v1/FirstAccess.ps1`.
Native C#, core/manager, creator/VBS, canonical assets and application are not
changed. No other owner/application/stage05 source inspection or lab access.

1. Initialize ownership slots to null; place permit creation, runspace creation,
   apartment/thread properties, PowerShell creation, Open, runspace assignment,
   script/arguments and BeginInvoke inside the owned try.
2. Failure cancels the captured permit first. Confirmed unstarted/terminal SDK
   objects are finished and deterministically disposed with null-aware cleanup.
   Permit is no longer checkable. Clean failure throws a fixed allowlisted code.
3. If a pipeline may be running, a runspace is partially opening, child custody
   is unproved or disposal fails, return explicit **StartupUncertain custody**
   of every captured object and any async handle. Do not lose allocations,
   report null success, call Stop or Dispose an unfinished pipeline.
4. A start may throw after scheduling without returning an async handle.
   Bounded close observes only owned SDK terminal states, retaining the3000ms
   join budget; it does not infer completion from a null handle. Unproved work
   stays UNCERTAIN. Historical uncertainty is not cleared by later completion.
5. The real UI retains uncertain custody, disables Read/Reveal/Browser, displays
   fixed UNCERTAIN guidance, and suppresses completion/presentation. Close still
   cancels, invalidates generation and clears before bounded cleanup. One-shot
   Read and original same-UI permit/background identity rules stay unchanged.

No new framework/DoEvents/pump/broker/privilege, token transport/storage,
clipboard/API, restart/reissue/retry, auth-policy or source-authority migration.
Worker/helper hashes remain covered by the new-fresh-launch capsule.
Native stays
`190320706dd13fcb90d493a694ddf292f188ce7d3a57cc040651553b7982146e`.

## Frozen replay and actual outcomes

Frozen selected native source/test bundle:
`G:/NexusQualification/first-access-startup-private-v1/raw-startup-source-v1`.
18 Git/overlay files, both LF archive options; deliberately **not a full app
tree**. No app source was inspected to produce this repair.

[`Exact hashes and observations`](evidence/first-access-startup-repair-v1/qualification.json).
Helper SHA-256:
`1d86c49ea85bf3bd246cf4b0cf8fca30ba8d367fa9737c33e2549cd76abd8a2f`.

| Frozen population | Observed result |
|---|---|
| **Unchanged independent653 oracle** |3/3 expected controls pass: both failures reclaimed; real permits cancelled/finished/uncheckable; captured runspace no longer openable; positive-control PowerShell disposed |
| Added property/Open controls |5/5: apartment, thread property, before Open, after actual Open, after actual runspace assignment |
| Added partially scheduled controls |2/2: actual nonsecret400ms/4200ms pipelines scheduled then throw without returned handle; explicit custody, no blocking unfinished disposal, expected UNCERTAIN preserved |
| Actual owned startup-uncertainty Form | PASS expected UNCERTAIN; one attempt, pending actions disabled, queued completion never presents/re-enables, Close clear/remask/dispose |
| Affected worker cancellation subset |5/5: pre-authority, private child, post-read, queued completion, uncooperative join |
| Current-helper normal UI smoke | Read/Reveal/mocked browser/Close PASS; one private synthetic read, no reread, exact child/result/worker drained |

The independent script's **all assertions and positive-control fields** were
checked, not merely exit0. Its byte hash was checked before/after; retained
copy is byte-identical. Added tests observe real native Operation/Runspace/
PowerShell allocations, replacing only named fault expressions/properties and,
for two scheduled cases, a bounded nonsecret worker body. Not simulated
resource-object mocks or a physical host-failure test.

The uncooperative case's first close returns false/UNCERTAIN without waiting
through its entire4.2s fixture or disposing a live pipeline. The test then
boundedly waits for its own fixture and disposes completed resources; that
later test cleanup is not attributed to an earlier successful join.
No private child, token or Docker work runs in the allocation/startup faults.
The cancellation subset's private child is synthetic and exact-owned.

## GUI cohort separation and remaining holds

Before changing startup source, completed and committed the disjoint async
seven-case/shortcut unit at18cc:
[GUI receipt](first-access-async-gui-v1.md). Its **7/7** (131ms busy100ms cancel,
21ms close/join,60.08s idle timeout), four NONAUTH own-form captures and fresh
G: shortcut PASS remain exact **4f-helper** evidence, not promoted to a full
seven-case replay of this repaired helper. Its capsule fixture explicitly mocks
original authority/live health. All392/1c/4f cohorts/snapshots remain unchanged.

Changed startup/close/UI-custody paths justify the named new fault controls,
five cancellation cases and one nominal UI smoke. No unchanged12/15/10/25,
whole worker9, busy/idle60-second replay, native114, full suite or old Docker
matrix. No duplicate reviewer setup/parser replay; original evidence retained.

All native compile/temp/cache/evidence/fixtures stay G:. Messages target only
owned Form controls; no Clipboard API, SendKeys, actual browser/profile,
application token, HTTP login, Docker/container or parent18791/old lab access.
No build/pull/release/installation/global policy or environment changes.
Fixed error fields only; no raw exception/worker stream/payload export or
forensic zeroization promise.

Producer **PASS_SCOPED_STARTUP_OWNERSHIP_REPAIR**, not independent acceptance.
Pending: parent's unchanged-oracle/source review/readback, any additional
startup edge counterexamples, actual IO/stall/token/consume/restart gate,
complete repaired-source GUI qualification as required by parent, native DPI/
human accessibility/43-character burden, ordinary installation and whole-product/
native-method/live/release gates. No new actual-lab permission is inferred.
