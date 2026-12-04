# Bounded batch import — independent backend scope passes

**PASS_SCOPED:37 independent backend cases pass.**
L03 UI/installed/human/full-product acceptance remains separate. Viewer review
HOLD is unchanged; this review did not retry that task.

Owner source checkpoint:
`a14c621edae943ea5305a385434abf9e2618ccf7`;
documentation-only replay clarification:
`aef3c8bd961abe50a15a8c7697d2e0b97f6a2908`.
Parent integration source: `3915b3f66fd714b344688093386cf8bb2d0864f4`.
[API contract](bulk-profile-import-v1-backend-contract.md),
[producer handoff](bulk-profile-import-v1-backend-candidate.md),
[exact selected-source replay](evidence/bulk-profile-import-backend-v1/REPLAY.md).

## Independent evidence and retained failure

[Original requirements freeze](evidence/bulk-ir1-v2/FREEZE-v1.md),
[original held review](evidence/bulk-ir1-v2/REVIEW-v1.md),
[scoped follow-up](evidence/bulk-ir1-v2/REVIEW-v2.md),
[approved command adapter](evidence/bulk-ir1-v2/COMMAND-ADAPTER-v2.md),
[original manifest](evidence/bulk-ir1-v2/PACKET-FILES.json).
Manifest SHA256:
`83b57acb4ffcbba8d054641cefc7c18352f5896c28208fa660e7117935025b91`.
Parent verified/copied all10 payloads plus the original manifest byte-exactly.

| Cohort | Actual outcome |
|---|---|
| Evaluator |Positive/nine negative controls pass; capacity only|
| Original collection |37 collected, zero executed, exit1 on owned temporary log cleanup; retained HOLD|
| Approved-helper collection |Same37 ordered nodes, exit0, zero guard events; normal cleanup|
| Approved-helper execution |37 pass, zero fail/skip/NOT_RUN, exit0, zero guard events; normal cleanup|

The unchanged13-line child-only teardown plugin closes only its process's Nexus
Loguru sinks, then standard logging. Its helper/logger bytes match the earlier
qualified own-sink evidence; no manual file deletion, force unlock, permission
change, logger/guard patch or inference about the original exact lock holder.
The original orphaned temporary directory remains untouched.

The full3227-file independent artifact and all93 mirror pairs/five entrypoints
remain exact before/after. Existing warnings were retained. These are socket-free
requests through actual middleware/body parser/route and canonical filesystem
importer; payload transport is mocked, not an HTTP listener, browser or installed
delivery claim.

## Qualified contract and limits

`POST /api/profiles/batch` preflights the complete bounded envelope before any
import, then uses the existing create-only importer sequentially. Bounds:
1–32 files,1MiB decoded per item,2MiB total,3MiB raw only on the batch route.
Fixed ordered per-input outcomes preserve accepted prefix, distinguish
existing-target conflict without content/causality inference, and fence possible
postpublication failure as unconfirmed with a not-attempted suffix.

The independent cases cover normal/mixed/duplicate outcomes, byte/shape
boundaries, selected canonical parser/refusal parity, safe projections,
before/after-publication faults and unrelated state byte preservation. No seeded
account-record/full expert/single-file regression or live lifecycle claim.
Controlled delivery loss is after-handler fixture behavior, not actual wire loss.
No automatic retry, rollback, whole-batch atomicity, exactly-once, interprocess
ordering, network-cancellation-stop or inventory-as-causality promise.

Producer history remains separate:217P/1F first run,141 affected passes,
three additional boundary passes,79 retained unaffected passes; named223-case
union is not one223-case run. The original NaN reason failure and route-only
strict-constant repair remain; legacy JSON behavior defaults unchanged.
Producer195/192/192 selected materializations are not whole-repository archives.

## Integration and frontier

Parent source integration preserves the qualified A01 renderer and canonical
event backend; no viewer/A02 prototype is included. **482 passed, one skipped,
one retained warning, exit0; zero guard events** in one bounded combined source
replay. The skip is the unchanged POSIX-permission-only case on Windows.
[Exact execution/ten test files/command](evidence/bulk-combined-v1/execution.json),
[483-node population](evidence/bulk-combined-v1/population.json),
[output](evidence/bulk-combined-v1/result.log),
[replay](evidence/bulk-combined-v1/replay.py).
All3354 raw Git files and all93 mirrored package files match before/after; the
package is byte-exact to the reviewed owner candidate. Log SHA256:
`70ebd5e255e02fef5a632d6c41d854af8b05f7c543b555fec9ad0d46909e9830`.
No redundant full or installed replay is claimed. L01/L02 remain their qualified scopes;
L03 guided batch UI is a new isolated prototype, not closed by backend evidence.

Next: qualify actual guided multi-file outcomes and
retry fencing, then review installed/browser functionality independently.
Keep native-picker, real transport, ordinary installation/update/rollback,
genuine zoom/accessibility, runtime logs, viewer, native-method, human/live and
whole-product holds explicit. No runtime merge into main, release or live VPN.
G16 requires exact feature/default README readback; custody is not acceptance.
