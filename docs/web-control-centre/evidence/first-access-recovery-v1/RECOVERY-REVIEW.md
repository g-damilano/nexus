# Independent recovery source/test/evidence review

## Pre-execution decision: HOLD_SHARED_ACTUAL_REPLAY

Production recovery source is acceptable on static inspection; the shared actual replay has one concrete prerequisite defect to correct before creating resources.

### R1 — first-access functions unavailable at the new step 2 (blocking)

`tests/creation95_integrated.ps1:99–101` calls `Get-NexusFirstAccessAuthority` and `Get-NexusFirstAccessBoot` before the harness loads their definitions. Its explicit dot-source of `FirstAccess.ps1` is at line 192, after `Show-CreationCandidate` returns. `CreationLibrary.ps1:74–81` dot-sources that file inside `Initialize-Creation`, so those ordinary function declarations are local to that invocation, not exported to the harness. `Manage-NexusManagementCandidate.ps1` dot-sources only its core, not FirstAccess. No prior caller-scope import is present in this harness.

Consequently, a fresh-process recovery run will create the actual instance, then fail at step 2 before recovery observations, browser login or owned Stop. Do not consume the planned fresh allocation with this known harness prerequisite missing.

Bounded correction: explicitly dot-source the already source-verified bundle's `FirstAccess.ps1` in harness script scope before starting the driver/recovery sequence. Preserve the later instance-bundle import for the actual instance reader. This requires no production change, new cohort, secret read, Docker/UI execution or changed oracle. Re-review that narrow correction in this same reviewer session before the shared actual run.

## Source assessment

- HEAD independently read: `03b336b92ddf0c3fddf5bc57557250252348581d`; branch `work/integrate-ux-docker-v1`. Used per-command `safe.directory`, not global Git configuration. Remote readback supplied by coordinator, not independently repeated here.
- Only production delta versus HEAD is `CreateNexus.ps1` HANDOFF_CLOSED handling. It now requires verified terminal proof, returns to VERIFIED, enables explicitly named same-instance Reopen, restores focus and states expiry/no automatic login/restart/reissue. It does not reset Committed, Attempts, InputData or Uncertain.
- The existing Handoff handler disables itself immediately, requires VERIFIED/no pending job/no uncertainty and reuses frozen InputData. Reopening routes through unchanged `Start-CreationChild` bundle verification and unchanged native child/CreationChecks authority, image, subnet, source, ownership, boot and health checks. Unknown outcomes remain fenced. No app/engine/image/secret-policy delta identified.
- All 13 packaged source SHA256 values independently match the package record; the other 12 blob identities match HEAD. ZIP SHA256 is `93199c5a3e0901982ab9d0878bb4a1fb50e2aca8cd3cf5d0062dfc8aab06b698`; manifest SHA256 is `f440f0de39f932855ab6e088744ec1eca330fd6a30b736f60e118ddfecf9c478`.

## Test and oracle assessment

Read the actual existing enhanced early/integrated harnesses, browser helper and reused CDP implementation, not only the coordinator summary.

- Preserved baseline failure JSON records `closed_dialog_recovery_unavailable` at step 4 after PREFLIGHT/CREATE/VERIFY/HANDOFF.
- Candidate early result records four groups, including retained input negatives, manifest mismatch, two real native fixture children, pending-close custody, one creation/attempt, two recovery offers, no automatic handoff, frozen input reuse and failed third recovery fencing. This is supplied execution evidence read independently, not a reviewer rerun.
- Planned actual cohort keeps fresh create/verify, PID+exact-title WM_CLOSE, untouched real idle timeout, explicit reopen, same boot checks, unauthenticated protected 401, actual login form and exact owned Stop. Default old cohort remains separate. Direct Form entry is not normal WSH-launcher qualification.
- Browser helper uses stdin for the secret, real DOM form requestSubmit and the canonical CDP origin filter. Reports collect request path/method/status, not credential bodies or response bodies. Exactly one POST /api/login 200 plus required successful workspace reads is required; no service mutation is scripted. Exceptions explicitly restore HOLD; subprocess failure cannot yield outer PASS. PASS requires final owned Stop and observation.
- Browser helper's persistent isolated profile is private runtime material, not publication evidence. Do not publish/archive its profile or raw process streams; normal application sessionStorage can contain session credentials. The helper clears sessionStorage on its successful path, but does not prove absence of residual browser-profile bytes. No zero-secret-on-disk claim is justified.
- On a failed actual replay, retain HOLD and the fresh resources; the script does not promise owned Stop on every failure. No deletion or cleanup expansion is authorized.

Reviewed test SHA256 pins:

| File | SHA256 |
| --- | --- |
| tests/creation95_integrated.ps1 | 8a2062547e8c6c930671a9f2ea340a6fdce48c0a447b0a2c3f3a6f754898157f |
| tests/creation_firstaccess_browser_trial.py | 5427de576cbc6d8a0213f51e83b9c4757e8a9195fbca29e26cc5c7de8df82508 |
| tests/creation_candidate_early.ps1 | b05e1617a3a77f833392bd9f5ba4304320f7c71606e2883ab5a723aac4d97ce0 |

## Scope, authority and remaining gates

Independent reviewer session; static source/evidence review only. No tests, application/browser/Docker execution, token/key/private-log reads, agents, production edits, commits, deployment or publication performed. Read handoff, goal, design baseline, deployment requirements, UX implementation plan and execution-approach directive. Private pinned method recovery was reported by coordinator but not independently recovered here; this is source-grounded desk review, not native-method certification. Baseline reruns belong to the execution owner; historical results are not reviewer executions.

No production blocker found in the scoped recovery delta. R1 blocks only the planned actual replay until corrected/reviewed. Actual replay, normal WSH launcher, human UX/accessibility, full native authority, broader integrated acceptance and exact final publication/readback remain separate gates. Preserve original launcher UIA HOLD, deferred key-custody drafts and prior evidence; no expanded per-case cohorts or viewer route changes.

Final batch evidence/publication review remains pending in this same session.

## Bounded correction re-review — ACCEPT_SCOPED_RECOVERY_SOURCE_AND_SHARED_ACTUAL_REPLAY

R1 is closed by static inspection, preserving the initial HOLD above. `tests/creation95_integrated.ps1:41–44` now explicitly dot-sources the verified source-free bundle's FirstAccess helper at harness script scope after bundle verification/initialization and before driver registration. Evidence sink/buffer reset follows that import. The new step-2 functions are consequently available without dependence on inherited session state. No production correction or new resource cohort is needed.

Re-read the browser helper and new pure oracle tests. `qualify_workspace` requires exactly one mutation (POST /api/login 200), all five named workspace GETs 200, and all four DOM/submission proof flags literally True. Its call precedes PASS assignment; the enclosing exception path restores HOLD, including errors in session clearing/browser close. The ten pure cases cover one valid report, four false proof flags and five missing/failed/extra-request variants. Ten-pass execution is coordinator-reported, not independently rerun by this static reviewer. The current helper's hash is the same as the earlier recorded hash; the earlier hash was captured after the prior content read, so this fresh content review, rather than that earlier read alone, establishes oracle-extraction review coverage.

Current reviewed SHA256:

- Integrated harness: `3131e3e569695fcda90039ee1c382f0fb8e9245b53617ab3cd987d6e70607bc6`.
- Browser helper: `5427de576cbc6d8a0213f51e83b9c4757e8a9195fbca29e26cc5c7de8df82508`.
- Pure oracle tests: `1ddf68c6ffbe9370222f16461f03066a3f1e61592dfeb6e46b4d8ac8e94dff96`.
- Batch receipt: `7c4501eda97a43532912031b17cbb7d9f60b6242580562f676c9814b0b308e03`.

Rechecked ZIP and manifest hashes: unchanged from the accepted source package above. Rechecked production diff: still only the previously reviewed HANDOFF_CLOSED delta.

Acceptance is permission to proceed with the one planned shared development replay in the receipt (fresh port 18916, subnet 10.254.253.128/28, existing overlap checks, actual Form entry/cancel/untouched timeout/reopen, private reader, real browser login, protected401 and original owned Stop). It is not an execution PASS, normal-WSH qualification, zero-secret-browser-disk claim, authorization expansion, live-VPN approval or publication acceptance. Do not export browser profiles or private streams. Existing failure preservation, resource retention on HOLD and no retry/tool-expansion constraints remain.

Read the new direct-Linux-server priority in the batch receipt: it is the next delivery frontier after bounded recovery, not an added acceptance demand or infrastructure-provisioning authorization for this replay. Final actual-evidence/publication review remains pending in this same reviewer session. No runtime/test/browser/Docker/secret action performed during this re-review.

## Final combined evidence review — ACCEPT_SCOPED_RECOVERY_DELIVERY_EVIDENCE

The delivered same-instance recovery capability is supported by the supplied actual replay evidence and the previously reviewed source/oracles. No concrete critical discrepancy found. Initial HOLD and bounded repair acceptance above remain preserved.

### Independently inspected and reconciled

- Actual public result is byte-hash identical to the local replay's `public-results.json`: SHA256 `11b08129ec4d34d10c50faf5444ef51c8f55b74c500970d0a6b0ea6ac442863c`.
- Actual browser metadata is byte-hash identical to the local browser result: SHA256 `1feb90a7019e9d4bf036cfa5dc91b956cf5e92d540d21373e32f01513913863d`.
- Parent Form image is byte-hash identical to the local capture: SHA256 `34cda6710a35d79cbedb854862fc4153cafa2429dd3d2e1f6fabec9b08b6b49d`. Visually inspected this specific image: frozen fresh-instance fields, loopback18916, current95, subnet10.254.253.128/28 and the same-instance Reopen action are visible. No token field, code, desktop or secret dialog is shown. Status is below the capture viewport and consent text is clipped; the receipt explicitly retains native layout/accessibility work rather than claiming full visual acceptance.
- Actual result reports two recovery offers, untouched idle timeout60.17s, preserved same boot, exact image/subnet binding, protected401, one canonical read, one browser login, released child custody, terminal step9 and final stopped. The reviewed driver makes these outcomes dependent on cancel/reopen/timeout/reopen, actual ownership observations and original authenticated Stop.
- Browser metadata independently contains exactly POST /api/login200 and five distinct required GET200 paths, initial login visible, token field cleared, authenticated workspace and no runtime action. These values satisfy the reviewed pure oracle. No credential/request/response body appears in this public metadata.
- All five current driver/test file SHA256 values match `test-custody.json`, including the corrected integrated harness and reviewed browser helper. Their `tests/.gitattributes` entries preserve raw executed bytes. Read the retained WSH driver: its failure remains correctly recorded as `nonsecret_edit_not_found`; publishing it as a held recovery recipe is not a passing qualification.
- All 13 candidate package source hashes match source custody, and all 13 recorded blob identities match the current Git index. The candidate package identity and production delta remain those accepted above.
- Read the public baseline failure, four-group synthetic after result, two-case synthetic dialog result, ten-case pure oracle summary, prior launcher HOLD, prior owned status and prior port18915 browser result. Their distinct populations and limits are retained; they are not substituted for the new actual port18916 run or summed into whole-product acceptance.
- Read the final batch receipt and deployment-specification diff. They accurately distinguish actual parent-Form entry from normal WSH, canonical read after parent closure from child Read/Reveal automation, synthetic dialog coverage from actual auth, and recovery delivery from the next unimplemented direct-server installer. One target-system install/start/health-check command ending at protected browser access is recorded as a requirement, not as shipped software.

### Accepted scope and remaining gates

Accept one bounded source/tests/evidence/receipt publication for explicit same-instance access recovery after cancel or idle timeout, with actual canonical-reader/browser sign-in and owned Stop evidence. Execution-once/exit0 is coordinator-reported and consistent with the inspected result and driver; this reviewer did not independently execute the runtime or tests.

Normal WSH creation automation remains HOLD. Actual child Read/Reveal UI automation, complete native layout/zoom/accessibility, human usability, direct Linux server installation, live VPN, native-method certification and whole-product G17 remain unqualified. Existing viewer hold is unchanged. No zero-secret-on-browser-disk, full autonomous normal-launcher or efficiency claim is accepted.

Feature commit/remote exact readback and default-branch README-only index remain pending execution-owner publication obligations (G16); this evidence acceptance does not claim they already occurred or authorize runtime merge/release. Exclude deferred installed-key-custody drafts, browser profiles, private streams, tokens and keys. No further case cohort or replay is requested by this review.

Independent static review only throughout this session: no retests, Docker/application/UI/browser actions, private token/key/log reads, new agents, runtime edits or publication performed. Ready for the coordinator's one coherent feature publication and documentation-only main index update.
