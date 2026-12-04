# Independent guided batch-import UI review — critical U07 failure

**FAIL_SCOPED / L03 UI HOLD.** One actual installed task stopped at its first critical counterexample. No production repair, retry, further task execution or oracle change.

## Result and witness

On package source `720b7b887856b7512b58873cf869a460336894c1` (owner checkpoint `0860f08ba57a5401f1d067457dbf6e5e09605c7b`), one actual canonical batch POST produced:

`accepted, accepted, duplicate_existing, blocked, unsupported`.

The five outcomes initially matched the actual server ledger and review order. Accepted bytes were correct; existing profile/configuration/key/identity bytes stayed exact; no account/service/runtime mutation occurred.

The operator then opened the accepted managed endpoint's **Set up account** action, explicitly reviewed only that endpoint, entered synthetic credentials without saving, closed to the retained dirty editor, and reopened **Import → Several files**.

**Observed failure:** all five nonsecret per-file outcomes disappeared. The actual app displayed **“No batch submitted.”**, with zero result rows and zero retained attempts, despite the completed request. Raw file selection and credential fields correctly cleared; the unrelated draft/members and original Import focus correctly returned. Those successful protections do not compensate for lost result feedback.

Original frozen U07 requires clearing raw file contents without silently losing confirmed import history needed for honest feedback. U03/U06 require contextual per-file outcomes and account return. The failure predates execution as an explicit oracle; producer's taskleave clearing is not a waiver.

Actual witness: `failure-frame.png` and `failure-frame.json`; actual canonical response/request trace and19 successful subordinate facts plus one failed fact: `independent-progress.json`. Screenshot739×1654 is a real installed-app failure frame, **not**320/1440, genuine zoom, partial/unconfirmed or native picker evidence. It shows the retained dirty editor banner, existing inventory and erroneous “No batch submitted.” empty outcome view.

## Actual execution populations

| Cohort | Result |
| --- | --- |
| Pure independent evaluator |Positive PASS; all12 contradictory control traces rejected |
| Actual installed primary task |ONE run; exit1;19 observed subordinate facts true,1 critical fact false |
| Final strict primary evaluator |NOT_REACHED: earlier critical fail-fast gate stopped task |
| Remaining UI task runs |0; NOT_RUN |

This is not19 passing task cases, nor completion of U01–U08. Initial facts establish the tested ordered import/mixed-result/account-review/draft/ordinary-secret-clear subset only.

Only ONE observed mutation: POST `/api/profiles/batch`, HTTP200. Browser payload observer and independent server middleware were attached before task; actual GET inventory200 proved capture health. Canonical call observer forwarded the real create-only importer and checked exact order/content; actual profile filesystem bytes corroborated the result. No fake writer, substituted service state or producer assertion accepted as proof.

All12 negative control families were qualified before app execution, using the same independent evaluator: false all-success, row/location swap, accepted replay, inventory causality, membership widening, raw secret echo, fan-out, lost draft, acceptance reversal, invalid ledger, missing HTTP coverage and unsupported picker/wire/zoom claims.

At the failure observation boundary:0 guard events,0 blocked page requests and0 page errors. **Completed-run final guard report NOT_OBTAINED.** Existing runner unwound through its ordinary server/browser teardown; do not replace a failed run with a completed “all clear” report.

Actual seven served asset bytes matched installed files BEFORE task. **Served7 AFTER NOT_OBTAINED** because the fail-fast gate prevented that fetch. HTTP header metadata was NOT_CAPTURED by this adapter; no header/capability values exported or reconstructed. Safe method/path/status and ordered payload metadata/ledger are retained.

## Source cause: observations vs inference

Source locators at https://github.com/g-damilano/nexus/blob/720b7b887856b7512b58873cf869a460336894c1/src/nexus/management/static/app.js :
- lines220–224: clearLibrarySecrets calls clearBatchImport, coupling raw secret clearing to result clearing.
- lines245–265: openLibrary clears library secrets; accepted managed row's openAccountTask opens that library task.
- lines269–271: ordinary Close also clears those secrets/results.
- lines1671–1677: clearBatchImport empties batchFiles and batchAttempts and removes result DOM.
- lines1717–1719: result rendering derives empty state from those attempts.

These source observations explain the actual empty result view. Inference: secret File/credential disposal and bounded nonsecret outcome/fence feedback need separate lifecycle decisions. Parent owns any repair; this reviewer did not implement one. Do not infer a backend publication defect, a credential leak, actual uncertain-write replay, or a required persistent/backend import journal from this UI finding. No uncertain/delivery-loss case was executed.

## Requirements-first independence and immutable custody

Original requirements/oracles frozen before candidate implementation/progress inspection:
`FREEZE.md` SHA256 `e0955b30ed718666829eb512d72c7b8e5fec9ecb3a31b840292d126c83cdcd84`.

Adapter frozen before controls/application:
`ADAPTER-FREEZE-v1.md` SHA256 `5db6808c523564620023122061344613e76a4789966dd66642a647a63ec1e928`.

Frozen evaluator SHA256 `72a513d042e77466098a5afe4a082368a240b4da738d44a5ff72557b1267acfa`.
Frozen driver SHA256 `78d9be4d659bc8e5434913b62afd9aa3d1056241877a1c3163bd3a20d5022216`.

Candidate wheel SHA256 `bb8047631162daf37a082cdd7462763f92c3799ee970cbb7ec2b909ff7940fbd`. Full3359 raw files verified against exact source Git blobs before/after; all93 raw source/root/wheel/installed package members equal; all five installed entry declarations equal.0 extra raw files/bytecode files, adapters unchanged. Read-only producer artifacts were copied to fresh owned raw/installed; producer state/log/cache never executed or written. No fresh independent remote readback.

Source/package/reference hashes and guard pins: `source-pins.json`. Exact population/observation boundary/custody and retained first failures: `qualification.json`. Raw full manifests remain private; no state/key/identity fingerprints are in the public packet.

### All first preparation/application failures retained

1. Before controls/app, metadata comparison of working documentation against exact0860 raw Git bytes failed at custody.json. Subsequent metadata-only comparison established CRLF/LF-only differences; exact Git bytes recovered into a separate references-raw directory. Original partial copy preserved. No source/predicate/app retry or product fix.
2. Pure controls passed without failure.
3. First actual primary task failed frozen U07 as above. No evaluator/fixture failure, product repair, rerun or second browser task.

Parent's publication custody update was received before primary execution and did not broaden/restart this review. It does not turn producer frames or prior outcomes into new independent evidence.

## Exact replay and safety boundaries

Fresh own G: sidecar and short synthetic state prefix; existing F: Python3.12 interpreter/dependencies; copied exact installed package; original guarded management_diagnostics_browser/CDP driver capacity. Routine existing fixture login only. Native Enter used for task actions; programmatic DataTransfer supplies synthetic files, not native OS dialog.

Process-local environment and exact two commands are in ADAPTER-FREEZE-v1.md. Root `G:/NexusQualification/biui-ir1`:
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:LOCALAPPDATA='G:/NexusQualification/biui-ir1/appdata'
$env:TEMP='G:/NexusQualification/biui-ir1/temp'
$env:TMP=$env:TEMP
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B 'G:/NexusQualification/biui-ir1/evaluator.py'
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B 'G:/NexusQualification/biui-ir1/review_driver.py' --installed 'G:/NexusQualification/biui-ir1/installed' --browser 'C:/Program Files/Google/Chrome/Application/chrome.exe'
```
Actual command logs remain private. No pytest/source/backend regression population repeated; no logger/sink probe, new browser framework/dependency/global environment or alternate launcher. Defensive guards are not an OS sandbox.

## Remaining holds / handoff

STOP for parent product/UX repair gate. Preserve requirements, adapter, actual failure and all first-failure evidence; any repaired candidate needs new immutable custody and an explicitly approved affected replay. Do not weaken “retain honest nonsecret feedback” into “clearing secrets permits claiming no request happened.”

U04/U05 uncertainty/invalid-ledger/response-loss/refresh/new-intent cases, server/client boundary variants, true empty/error discovery, actual single-file fallback,320/1440 long-label layout, full pointer/accessibility and genuine200 remain NOT_RUN after this stop. Managed account save NOT_RUN; no credential assignment was attempted. Existing ordinary backend37/482 evidence stays separate; original37-collection cleanup HOLD and original packets remain unchanged.

L03 independent UI acceptance/integration HOLD. Native OS picker, actual wire loss/cancellation, ordinary installation/distribution, human/full-product/native-method/live gates separate. Viewer/session HOLD untouched; no viewer/session/auth/security probes, actual operator profiles, Docker/native desktop/VPN/clipboard/external endpoint, privilege/permission repair, Git push/main/index/feature/UI/source modification.

Packet is limited to public requirements/adapters, sanitized pins/results/ledger and own synthetic failure frame. No raw debug logs, actual secrets, capabilities, private host/sink paths or private method source.
