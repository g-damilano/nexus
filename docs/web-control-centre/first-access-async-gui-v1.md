# Async first-access GUI regression — scoped qualification

2026-12-03. Direct owner continuation of
`4f71cdbdae25c84a6d8b0a85e1870bf903de5a8e`. **No production source changes**,
integration, rebase or push. Actual-token/management-only-lab gate stays CLOSED
until the parent completes independent review and authorizes the next unit.
No stage05/changing parent source or parent lab/ports were inspected.

## Exact candidate and scope

Frozen source:
`G:/NexusQualification/first-access-async-gui-private-v1/raw-gui-source-v1`.
2065 immutable owner Git/overlay files, both archive options
core.autocrlf=false/core.eol=lf. Only overlay:
`tests/first_access_dialog.ps1`, adapted to the async seam.

Helper remains
`f0452651f612873cb7c2643a190f85ed5d8f1daa36857e8f2696d3c6302882d2`;
native remains
`190320706dd13fcb90d493a694ddf292f188ce7d3a57cc040651553b7982146e`.
Creator/VBS/core/manager/canonical assets and92 application/root mirror pairs
remain unchanged. Worker/helper bytes remain transitively bound by the existing
new-fresh-launch capsule; no old manifest/capsule was adopted or re-signed.
Old1c,392 and4f sources, cohorts, failures and captures remain immutable.

[`Exact source/test identities and case facts`](evidence/first-access-async-gui-v1/qualification.json).
Private inputs/logs/fixtures:
`G:/NexusQualification/first-access-async-gui-private-v1`.

The harness clones the **exact production runspace factory**, adding only
test-local authority/boot/private external seams inside its worker script.
It uses real owned Form/controls/handlers, MTA runspaces, opaque holder,
native bounded private-child pipe, UI completion, cancellation and cleanup.
Synthetic43-character NONAUTH values only; no production synthetic switch,
worker control updates, generic test command entry or runtime change.
The child fixture prints its synthetic value only into the private redirected
pipe, not inherited/public console/events/diagnostics/files.

## Original seven meanings, asynchronous path

**7/7 PASS**, preserving the original populations and timing oracles:

| Case | Actual facts |
|---|---|
| `read_close` | No initial read/job/value; explicit one-shot Read; masked result; explicit Reveal; own focus/Tab; explicit mocked browser preflight, no reread; Close clears/remasks/disposes |
| `cancel` | Cancel before consent; zero jobs/reads |
| `window_close` | Native Form Close before consent; zero jobs/reads |
| `failure` | One attempted synthetic read throws fixed failure; empty/masked, Reveal disabled, no reread; keyboard focus can reach Close; failure capture |
| `timeout` | Idle **after presentation/reveal**, actual shipped60-second timer: **60.08s**, clear/remask/dispose; original59..75s oracle |
| `busy_cancel` |100ms cancel scheduled after the actual two-second private child becomes active; delivered **131ms** (<500ms unchanged oracle); close/join **21ms**; child/worker/private result drained, no late presentation |
| `scaled_layout` | Same explicit read/reveal/focus/clear path and44px actions under own-form200% geometry scaling (88px action boxes); not actual192DPI/font-scaling acceptance |

Read/Reveal/Browser attempts while pending start no duplicate job and expose
no code. Read remains one-shot after completion or failure. Browser preflight
is a distinct real worker operation, but its final browser invocation is a
test-local counter only, at the synthetic verified token-free URL.
Read-close and scaled cases each have one Read worker and one Browser worker;
all other post-consent cases have one Read worker. No hidden retries.

Every completed case checks empty/remasked/disposed controls, completed worker
handles, cleanup confirmation, zero active private children and no retained
opaque private result. Synthetic SecretResult private-buffer disposal is checked
without printing contents. This does not promise forensic managed/native string
zeroization or arbitrary OS-resource tracing.

Four COPY/CUT/PASTE/context messages and seven command-key/context routes are
delivered only to the owned control and blocked before base/native handling.
No Clipboard API, actual user clipboard operation, uncontrolled SendKeys,
another application's controls or actual browser is used. These are native
owned-control tests, not an OS-wide API trace/human keyboard acceptance.

### Before/after and timeout-cohort integrity

The392 **2021ms** busy-cancel failure and original clipping failure/capture
remain failures, not renamed PASS. The adapted oracle still uses a100ms own
timer and <500ms delivery requirement; it starts once the actual private child
is active so cancellation is not credited merely for cancelling worker startup.
Its synthetic child still waits2000ms. No timeout was lengthened.

The new60.08s case exercises the distinct idle-visible-code path. The4f
**busy deadline** cohort (health wait, zero reads, actual60-second timer) is
inherited by exact helper/native/test hash, **not rerun or counted as an eighth
new GUI case**. No early12/15/10/25, worker9, native114 or full-suite repetition.

## Actual fresh graphical entry

Unchanged `tests/first_access_graphical_entry.ps1` ran against the frozen
candidate in a new G: fixture bundle:
actual `.lnk -> WSH -> STA PowerShell -> exact frozen helper -> owned Form`.
Shortcut generation statements are extracted from the unchanged creator and
target/args read back. The child's own timer cancels before Read.
TEMP/TMP/LOCALAPPDATA/module cache are inside that bundle's G: runtime.
No Start Menu/Desktop/system installation, global execution-policy/environment/
registry change or host provision.

The fixture manager explicitly appends **mock original-authority/live/health
functions**; its differing hash is retained, not confused with production86b.
Actual local capsule/native file/MAC/source checks accept matching helper/native
bytes and refuse a separately altered helper and a mock old-style authority
lacking the new capsule. Fresh synthetic metadata key is not an application key.
No actual owned launch, real host/container proof or old/operator authority was
read/adopted. All production helper/native/creator/VBS/assets bytes match4f.

## Fixed guidance and native capture limits

4f's exact-source actual MTA/no-desktop-seam and fixed visible UNCERTAIN
guidance cohort is inherited, not re-executed. Its helper/native/preflight-test
hashes match this candidate. Actual headless OS session was NOT_RUN; without a
desktop no visible GUI can be promised. No console/code/status-file fallback.
Startup fault injection belongs to the independent reviewer; not duplicated.

Actual owned-form DrawToBitmap captures, **synthetic NONAUTH only**:

- [Pending, empty code, cancellable controls](evidence/first-access-async-gui-v1/pending-synthetic.png)
- [Read failure, empty code](evidence/first-access-async-gui-v1/failure-synthetic.png)
- [Explicit synthetic reveal at96DPI](evidence/first-access-async-gui-v1/revealed-synthetic.png)
- [200% control geometry only](evidence/first-access-async-gui-v1/scaled-synthetic.png)

No whole-screen/operator-desktop capture or actual token screenshot.
Blank ownership-record basename in these form fixtures comes from the synthetic
no-parent path, not a real installation. The loopback address is a mocked value,
never contacted. Native disabled/system chrome/read-only-field rendering remains
platform-specific; original navy/teal/tokens/font/source-bound vector mark stay
unchanged.200% geometry does not enlarge fonts or qualify OS DPI, assistive
technology, touch targets beyond tested actions, human readability or usability.

## Gate disposition

**PASS_SCOPED_GUI_AND_SYNTHETIC_ENTRY**, producer execution only. No Docker,
token, canonical login, browser/profile, clipboard, VPN, old/parent lab, build,
pull, image switch or release operation. No actual service/account/profile
configuration. Ordinary installation/first access and43-character manual-entry
burden remain held; no human acceptance or full-product/native-method credit.
Independent4f worker/startup/private-process/late-presentation review remains
separate and is not inferred from these GUI passes. Parent quick review and
explicit actual-lab gate are still required. Owner local commit only; parent
owns source integration/publication/default-branch index/readback.
