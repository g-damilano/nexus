# Independent guided batch-import UI — requirements/oracle freeze v1

2026-12-04. **FREEZE ONLY; UI candidate inspection, adapter implementation, pytest and browser execution NOT_RUN.** Original backend review and first WinError32 collection HOLD remain unchanged. This is ordinary guided import review, not viewer/session review or a workaround for that HOLD.

## Authority, source identity and independence

Requirements source checkpoint: `g-damilano/nexus@3915b3f66fd714b344688093386cf8bb2d0864f4`. This is the parent-provided integrated backend/A01 base, not an inspected or accepted UI candidate. Parent reports combined482 passes/one unchanged POSIX skip; those results were not rerun or adopted as UI evidence. No author prototype, changing `work/bulk-profile-import-ui-v1` worktree, progress receipt, new implementation, candidate tests or author rationale was inspected.

Public immutable locators are `https://github.com/g-damilano/nexus/blob/3915b3f66fd714b344688093386cf8bb2d0864f4/<path>`. Hashes below are exact raw Git bytes obtained read-only from the authorized trusted G: source repository, verified against blob identities. No fresh independent remote readback. Git reported a commit-graph warning but object reads and byte verification succeeded.

| Path | Git blob | Raw SHA-256 |
| --- | --- | --- |
| AGENTS.md | 8792897c0849913f3a0fccaea46720e48cbf30f9 | d73a5ded374191aa930b8ee39288bf281d8ffc31da5a79c5d36f3c9ed49ab0d6 |
| docs/web-control-centre/OPENCODE-GOAL.txt | 1dc4c2236f74eee6d75bc7ffffbfae245bd28c7e | e3a248679604234dfcfe3f7675fd80ac089312c7b06c4edef748542808c3f6a3 |
| docs/web-control-centre/design-system/README.md | b9161690d00dc7d1ca62f6c8d7ab2b8983fc6583 | d0eb7057129b57becda66a862445bfe4674a2553c5fa84a35927b3152adeed45 |
| docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md | 16b4dff375ea5dcb2583a7a85fcbaa1aa24ed8f1 | 8eb3256f41ad3b318ad4a0d9d738a0bbf43e2e39eee70be285784bf4bc2e85b6 |
| docs/web-control-centre/design-system/UX-VERIFICATION-AUDIT-20261203.md | f83b2457dec340940ac4e23cd75f0f1c07e03edf | 1d7df1d0c395d1c859004e4ec1afd120fb64b56480937b7c2d845d36c23cc1d0 |
| docs/web-control-centre/round-07-profile-upload.md | a495ef32409a86c9f5890f0ac99eeb4b62e20791 | 77273d04b2d84fe3c7b4c85995ed1781c328324da72c284bf35967caa59d70e9 |

These blob identities equal the original backend requirements freeze. Raw SHA-256 differs from earlier local working-file hashes because that freeze explicitly hashed checkout bytes; this is not a requirement change.

Originating obligations: AGENTS protected canonical ownership/exact membership/credential secrecy; goal guided reusable configuration and no silent activation; design README sections2–4 contextual tasks, actual inventory evidence, semantic outcomes, unchanged draft/selection, keyboard/focus/44px/readable responsive UI; implementation plan INV01–INV10 and Stage06/L03 lines113–122; audit A08 lines67–68; original single-file round07 contract lines29–59. Parent's current bounded UI directive is additional scope authority, not acceptance evidence.

Backend boundary already independently reviewed on a14c621edae943ea5305a385434abf9e2618ccf7: POST /api/profiles/batch with strict files envelope and ordered index rows; canonical create-only importer; accepted/duplicate_existing/blocked/unsupported/unconfirmed/not_attempted; full preflight before imports;1–32 files,1MiB decoded/item,2MiB decoded total,3MiB raw request only on new route. HTTP200 means complete ledger, not universal success. No retry/reconciliation/rollback/whole-batch atomicity/exactly-once/interprocess/network-cancellation-stop guarantee. Parent integrated3915 is not presumed byte-equivalent without later custody checks. Do not repeat backend37/141/482/131 populations or logger qualification merely to freeze/review UI.

## Eight semantic task families and original oracles

All families initially **NOT_RUN**. Expected evidence combines actual visible task outcome, request trace coverage, response provenance, exact payload/ledger correspondence, owned filesystem/configuration bytes and draft/member state. Do not use screenshots, DOM counts or producer assertions alone as acceptance. Suggested grouping minimizes independent runs; adapters and exact node populations will freeze only after immutable UI artifact delivery.

### U01 — discover existing library; choose import deliberately

Task: enter library from Control and from an existing dirty service editor with an already-installed inventory; also empty inventory and inventory-fetch error. Compare use-existing, existing single-file fallback and explicit multi-file choice without inventing directory import.

Critical facts:
- Existing profiles/counts are actual inventory facts; discovery is distinct from selecting new files. Empty and retrieval failure are distinct, actionable states, never fabricated empty/success data.
- Operator can choose existing library or explicit multi-file import; normal task remains reachable without Advanced, CLI/JSON edits or a duplicate control plane. No archive/directory/sidecar upload or host scan.
- Opening/closing/back/return/navigation alone causes no mutation POST/PUT/DELETE, writer, account assignment, member change or activation; appropriate read-only requests are allowed.
- Originating service/draft identity, exact endpoint IDs, dirty field values and relevant selection/search context survive task entry/return. Retained Control/Stop behavior and A01 composition are not replaced by unaccepted viewer/A02 changes.

### U02 — review exact ordered files and per-file choices before one submission

Task: choose synthetic mixed-location files, including same basename in different locations, duplicate same target and long names; review/change per-file locations and explicit managed-auth opt-in; remove/cancel one before submission.

Critical facts:
- Review identifies exact file order/index, basename, per-file location and explicit managed choice. Changes apply only to intended row; no ordering or location ambiguity from duplicate basenames. Local file object/pointer/path never becomes a server path/target or displayed private path.
- Submit makes exactly ONE canonical batch POST for the reviewed remaining entries, with exact ordered files/region/filename/content_base64 and optional explicit credential_mode:"managed". No per-file client fan-out, second writer, target/hash/replacement/credential/dependency field or secret account assignment.
- UI may help with count/size budgets, but is not safety/eligibility authority. Boundary coverage must distinguish client-prevented submission from actual server400/413/415 rejection; both cannot be claimed from one blocked click. Review32 vs33,1MiB/2MiB decoded and3MiB raw server boundary feedback via existing narrow fixtures later, not another broad backend run.
- Pending state prevents duplicate submission. Import does not edit/save service config, auto-select new endpoints, create accounts, activate runtime or silently switch file mode; no overwrite.

### U03 — partial ledger, duplicate honesty and contextual return

Task: actual request with valid first file, canonical blocked/unsupported file, same-target duplicate with different bytes, then another valid file across locations.

Critical facts:
- Trusted response is correlated to the exact pending ordered request. Every input gets exactly one matching row with actual safe reason and accepted/blocked/unsupported/duplicate status; no all-green summary for HTTP200/partial success.
- Accepted prefix/later successes persist as exact canonical bytes. Duplicate-existing is not identical-content assurance or attribution to this request, and existing target bytes remain unchanged.
- Safe fixed projections and readable names/reasons provide actionable outcomes without raw profile/dependency/host-path/private-state dump. Static validity remains connectivity unverified; no account/VPN/live-readiness claim.
- Explicit return resumes exact originating draft/selection, including mixed members and dirty fields, without widening on inventory refresh or saving/activating merely to navigate. New inventory may make a prior full group partial, not expand selected IDs.

### U04 — unconfirmed, malformed ledger and lost-delivery fence

Task: valid server unconfirmed row after accepted prefix, with server not-attempted suffix; separately controlled lost response, truncated/invalid JSON and structurally invalid/missing/extra/reordered/mismatched ledger rows or projections.

Critical facts:
- On a valid complete ledger, accepted prefix stays accepted; unconfirmed remains possibly published; only the trusted not-attempted suffix is labelled not-attempted. Never continue client fan-out, automatic replay, rollback or infer content/causality from inventory IDs.
- On missing/invalid/truncated/mismatched response, do NOT trust unvalidated per-row acceptance or nonpublication claims. Fence all potentially attempted items as delivery/result uncertain, explain files may exist and prevent automatic resubmit. Never infer a definitely unattempted suffix solely from transport loss.
- HTTP success alone cannot validate a ledger. Reject missing/extra/index-associated-wrong rows and inconsistent projections against this request; don't silently zip, drop or re-sort misleading rows.
- New GET inventory/refresh may show existence but cannot reconcile causal success or enable safe replay. Navigation or cancellation is not promised to stop server work already running.
- Faults are controlled harness delivery/projection fixtures, not real network-loss/cancellation qualification. No session replacement/expiry/auth probes are included.

### U05 — explicit safe new intent; confirmed acceptance with refresh failure

Task: after a valid mixed ledger, explicitly review only definite nonpublications/not-attempted items for new intent; also confirmed acceptance followed by inventory GET failure and later explicit refresh recovery.

Critical facts:
- Never requeue accepted or unconfirmed entries, automatically or through a blanket Retry action. Duplicate-existing is not an instruction to replay. Only explicitly selected/reviewed definite nonwrites or trusted not-attempted inputs may form a new request, after correction/reselection as needed.
- Operator sees exact reviewed subset/order/location/managed choice for the NEW intent; no hidden reuse of an uncertain request, no unsafe implicit retry. A deliberate new file choice does not erase prior ambiguity.
- Confirmed accepted results remain accepted when subsequent inventory fetch fails. Feedback distinguishes refresh failure from import failure; explicit Refresh sends GET only, no import POST. Successful refresh clears stale refresh-failure guidance without changing draft/member state.
- Raw file contents need not persist to support recovery; reselecting files is acceptable when explicitly explained. No secret persistence to avoid a new deliberate selection.

### U06 — managed profile points to one explicit existing account workflow

Task: valid accepted managed row with required account metadata; open its contextual account action and return without assigning; if safe existing fixture supports it, explicitly review one endpoint and save a synthetic account.

Critical facts:
- Accepted managed profile is not credential assignment, account readiness or live verification. Next action identifies ONE exact endpoint, not whole batch/location/wildcard.
- Existing account workflow has explicit endpoint target review. Only a separately confirmed account intent can mutate account state, with exact chosen target; never auto-create/assign from import, navigation, refresh or mere opt-in.
- Account selection and service membership remain distinct; original draft exactness and credential-clearing behavior preserved. No secret echo in import results. If account-save fixture is unavailable, its actual-write subcase remains NOT_RUN, not source-inferred PASS.

### U07 — ordinary leave/clear, safe file handling and single-file compatibility

Task: choose files with fixed synthetic private canaries, return/close/back from import before and after outcomes, reopen and use the existing qualified single-file fallback.

Critical facts:
- New raw file contents/references/input selection clear on ordinary task leave; no secret content in DOM/text/HTML, URL, browser persistent storage, logs or exports. Necessary original profile basenames/safe metadata may be shown, not file bytes/inline key/cert material or local host paths.
- Clearing file contents does not silently discard unrelated nonsecret service draft, desired members or confirmed import history needed for honest feedback. Reopening must not invisibly retain/replay prior selected secret files.
- No upload during leave/rerender/reopen. Existing single-file path stays discoverable and uses its preserved one-file contract; fallback does not masquerade as batch fan-out, replacement, directory/archive/sidecar upload or new syntax.
- No UI shell/JSON editing path for ordinary operation. Only synthetic files in owned test storage; no operator picker files or clipboard.

### U08 — accessible real task and scope honesty

Task: keyboard and pointer navigation inside the actual app at320 and1440 widths, long filenames/locations, empty/error/partial/unconfirmed states and context return. Verify focus after opening, validation, results and return, plus control names and44px targets.

Critical facts:
- Order/identity/reasons and useful action remain readable with no page overflow, including long unbroken names; semantic status isn't colour-only. Pending/blocked reasons are discoverable; keyboard focus remains visible and returns to a meaningful origin.
- Existing tokens/components/icons/A01 hierarchy retained; no unrelated redesign or invented viewer/A02 acceptance. Preserve accessible names, keyboard operation, minimum actionable target sizing and draft context.
- Native browser keyboard/pointer interaction must actually execute to pass that subcase. Programmatic File input filling is not native OS picker evidence. Screenshots/DOM assertions alone are not complete accessibility/human task acceptance.
- Genuine200% zoom only via an actually working browser zoom mechanism; otherwise NOT_RUN, no CSS-transform substitute labelled genuine and no old timeout retry loop. Responsive320/1440 is not200% zoom.
- Socket-free/source/backend tests do not prove installed app UI, real HTTP transport, native picker, wire loss, ordinary installation, human acceptance or live VPN.

## Strict evaluator controls to freeze before eventual UI replay

Use one positive observed trace and small synthetic contradictory traces with the SAME evaluator. Each must reject the contradiction; evaluator qualification is not product acceptance. Do not create a new framework.

| Control | Must reject |
| --- | --- |
| C01 | Partial/blocked/unsupported/duplicate ledger presented as universal success from HTTP200. |
| C02 | Swapped/reordered file index, duplicate basename misassociation, wrong per-row location or managed flag despite correct aggregate counts. |
| C03 | Accepted or unconfirmed row included in any retry/new-intent POST, or automatic POST after delivery uncertainty. |
| C04 | Inventory existence used to assert request causality/content equality or clear uncertainty; lost response falsely labels suffix not-attempted. |
| C05 | Imported member auto-selected, implicit batch account assignment, runtime action or static/account result labelled live-ready. |
| C06 | Raw inline key/cert/profile canary, dependency/host path/private field in DOM/storage/URL/export or unsafe response dump. |
| C07 | More than one import POST/per-file hidden fan-out, second writer, overwrite or an account/service/runtime mutation absent explicit reviewed intent. |
| C08 | Navigation/return/reopen causes write/replay, leaves secret File/content retained, or loses/widens dirty draft/member context. |
| C09 | Confirmed accepted files become failed/retryable on inventory GET failure, or Refresh issues POST. |
| C10 | Missing/extra/truncated/mismatched ledger accepted, misleading per-row success retained from invalid envelope, or uncertainty suffix continues. |
| C11 | Claimed zero mutation/request count when HTTP instrumentation is absent, attached late, dropped events or cannot observe the tested route. |
| C12 | Simulated File selection/delivery/CSS scaling or backend result claimed as native picker/real wire loss/genuine200%/installed-human-live acceptance. |

HTTP observation must cover tested routes before the task, identify method/path/order/count and prove capture health with observed expected requests. Instrumentation cannot infer zero writes from an empty/missing trace. Pair HTTP observation with exact payload/actual server outcomes/owned filesystem and configuration snapshots. Keep evidence payloads private/redacted; publish only safe semantic facts.

## Minimal future replay plan and custody

WAIT for immutable UI candidate commit/artifact, source/mirror/asset hashes, backend equivalence, concrete task/driver adapters and approved existing fixture environment. No author-progress inspection. Requirements remain independent of implementation. After delivery and authorization:
1. Verify exact candidate/parent/raw artifact,93 mirrors/five entries as applicable and preserved A01; compare affected changes without importing viewer/A02. Review existing guarded Chrome/installed aiohttp drivers, all side effects and observer coverage before execution.
2. Bind these eight task families to the smallest shared synthetic scenario set and freeze exact evaluator/adapter/test population before candidate execution. Separate actual delivered/validated server ledgers from narrowly controlled response loss/malformed fixtures. Keep source/HTTP/render/task provenance explicit.
3. Qualify strict evaluator positive/negatives first; reuse existing guards and child-only teardown capacity only as applicable, without repeating backend37/141/482/131 or logger causal probes. No framework/dependency/global environment.
4. Replay actual app tasks using existing owned local installed/Chrome capacity only when supplied and safe; per-route authoritative HTTP and filesystem/config/draft assertions, focus/keyboard/pointer/readability and required widths. If only source/mock execution is available, label that scope and hold actual installed UI tasks. Never substitute a static page for the app.
5. Preserve exact commands, nodes/facts, before/after source/artifact/state comparisons, safe request counts, errors/controls, screenshots and scope. Stop at first critical counterexample or tooling/safety block; retain NOT_RUN suffix, no oracle weakening, product patch or alternate route. Genuine zoom/native picker unsupported stays NOT_RUN without retry loop.

Everything owned on G: under this review root or a separately provided owned immutable candidate; bytecode off, caches/temp outside immutable source, existing supported Python/dependencies. No new app/network operation now. Later existing local harness authority is not authorization for external endpoints or listener/security/permission probes. Do not publish raw private profiles, credentials, capabilities, state fingerprints, private method source/logs or host paths; synthetic canaries only.

## Handoff and holds

Only public requirement Git reads/hash checks and this additive owned freeze were performed. No implementation/progress inspection, pytest/browser calls, source edits, Git writes/push/main/index/feature mutation. Command-local safe.directory only for the trusted user-provided G: Nexus repository; no global change.

No session replacement, blocked viewer review, authentication/security probes, permission repair, Docker/native desktop/VPN/live/release/clipboard/operator-file activity. Routine preauthenticated synthetic app setup later is separate from those prohibited tasks.

Native-method authority/certification limits remain as original review: this is independent bounded requirements/contract review, not native procedure certification, human/full-product acceptance, convergence or G00/G17 closure. Original backend packet/collection HOLD immutable. Viewer HOLD unchanged. Eight families and all UI implementation/execution claims remain NOT_RUN. Await immutable UI artifact and adapters.
