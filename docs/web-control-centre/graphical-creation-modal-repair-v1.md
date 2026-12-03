# Modal-return repair candidate — qualification HOLD

2026-12-03. Base `c44e122b54a198db9e854ddb7402b91f0a71c188`.
**Minimal approved source repair implemented; CA-GUI-01 NOT CLOSED.**
Second material adapter finding **CA-PREFLIGHT-02** reproduced; separate repair
proposal below. Actual creation gate stays closed.

## Production delta and frozen custody

`scripts/creation-v1/CreateNexus.ps1` makes **one** `ShowDialog()` call. If it
returns with `$state.Job` or native registry custody, throw fixed
`creation_modal_custody_unavailable`; existing finally stops/disposes primary
callbacks and existing top-level wrapper owns emergency presentation.
No new loop, child termination/release policy, core, timeout, auth, source
authority, consent or schema change. Minimize does not normally return modal
and is not itself treated as failure. No emergency lifecycle change.

[`Exact source/test/package facts`](evidence/graphical-creation-modal-repair-v1/qualification.json).
Create source SHA-256:
`c2a0b5e1386186691dabe01a2d030403cac79c33eb72593e7d39efe88487cdb7`.
Source-only ZIP:
`5340522f6bbb303f9db30f73dfa4bcd07f5910a0f727e2cd54ea7b60a61b5723`.
All13 payloads have exact Git blob/SHA custody; only Create differs from c44.
Three immutable test freezes remain under
`G:/NexusQualification/creation-modal-repair-private-v1`.
Later freezes changed only test scope/diagnostics; package bytes stayed identical.
Every new run used its already-frozen source. No binary publication or
publisher-authentication claim.

## First emergency replay and retained harness failures

The original owned-Form-disposal fault and original custody assertions remain;
additional checks require a genuinely pending real Process, same registry
reference, visible emergency Form, responsive pending Close/Escape, stopped
primary callbacks, no VERIFY/HANDOFF, and historical UNKNOWN after release.
Emergency is selected **first**, separately from the remaining affected cases.
No private job state is forged.

**The fault was not reached.** New real desktop gate passed and actual primary
Form rendered, but the prerequisite button reported blocked before any fixture
child stage. First attempt did not return; exact host identity/creation/CLI
was recorded. Inspection found the blocked pre-consent Form and zero direct
children. One normal WM_CLOSE was posted to that exact Form, only after its
blocked state and identity were proved; original FormClosing remained in force.
Host exited1 with zero native custody. No process kill or predicate bypass.

Two scope-adjusted test freezes also failed before the fixture. They extract
the original Show/main try-catch AST in the mock scope and declare factories
at script scope, preserving the fault/assertions/security gates. Input observer
recorded populated root/port, **zero mock factory calls**, and zero native
custody at failure/return. Both hosts returned exit1, no forced cleanup.
Direct pure Get-CreationInput on the same populated values passed.
Exact swallowed event exception/function-resolution cause is **unresolved**;
scope diagnosis is a hypothesis, not a repaired product claim. Stop this branch
for review; do not turn failed fixture admission into emergency PASS.
Per-case persistence and fixed failure diagnostics were added without changing
expected outcomes. All original failures and snapshots remain.

Thus pending emergency Close/Escape, real late completion, callback teardown
and emergency historical UNKNOWN remain **NOT_RUN on this repair candidate**.
No subsequent affected GUI, WSH or handoff cohort was run. No claim that source
inspection alone closes CA-GUI-01.

## CA-PREFLIGHT-02 — imported request parameters are overwritten

Original c44 mocked preflight stopped after3 mocked checked queries, with
zero name/port checks and one deny. Its guard was correct: no weakening or
permission for real Docker/socket calls was added.

New `tests/creation_checks_request_shadow.ps1` directly dot-sources the same
unchanged manager/core import, without invoking either CLI entry. Observed:
requested `nexus-` +32 hex name becomes empty; requested port25435 becomes8765.
Resulting inspected container name would be `-management`. No Docker/socket/
HTTP/token/browser/clipboard operation was performed.

`CreationChecks.ps1` validates its arguments **before** dot-sourcing the manager,
then uses the overwritten variables in preflight and fresh verification.
The imported CLI param blocks supply their defaults. This is an adapter
functional defect, not a mock's need to accept malformed resource names.
Manager/core already preserve their own CLI request; the outer adapter does not.
No real-lab failure is claimed.

**Separate minimal proposal:** preserve Stage/root/name/port in a private
request object before any CLI import, validate it, and use that object after
manager/FirstAccess imports for preflight, ownership comparisons, URL and handoff.
No manager/core changes, new authority, timeout, URL capability or Docker writer.
Retain the exact mock name guard and expected3 query/3 name/1 mock-port nominal
population. Freeze and run only the affected pure/mocked checks after approval.
**NOT IMPLEMENTED** under the modal-only source authorization.

## Termination correction and inherited proof

Parent's `creation-broader-private-v1/parent-host-cleanup.json` states exact
old PID43764 identity/creation and zero direct children were proved; parent
issued one forced Stop for **that synthetic host only**, retained immediate
unconfirmed readback, then bounded exit/absence proof without a second kill.
The earlier background -1 is therefore **known parent test-host cleanup**,
not unknown cause and not product Release success. Original c44 no-visible-Form/
120s/nonreturn evidence and other failures remain unchanged.

Native/manifest18 and independent two native custody faults are inherited,
not replayed: native type, release predicates and those source boundaries
are unchanged. No old HTTP12/native114/full suite/actual-IO lab replay.
All compiler/runtime/cache files stayed on G:. No actual Docker, new port
binding, token, login, browser, clipboard, old-lab or other-owner source work.
No push/rebase/integration. Independent review, both named findings, ordinary
shipping/distribution/human/DPI/installation/native-method/full-product gates
remain separate. Parent owns publication and next source/qualification authority.
