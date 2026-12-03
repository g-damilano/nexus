# Clipboard-free first access — early security checkpoint

2026-12-03. Owner base `fa00724cb81ea055ccc1dc876acd5e3b444b9799`.
Parent reports owned lifecycle publication/integration at
`2dabb3e4ea89715cd3fc1399bbf60dd4ecf81c98`, README-only main
`5a56f4af563721be51da18665dd9d2bfda069913`, independent native70+44,
and separate parent NTFS/Python replay. Those are parent-reported scopes, not
new execution in this increment. No edits to those checkpoints or stage05 work.

## Authorized increment and current ceiling

Implement a **clipboard-free**, current-user native first-access candidate.
No Copy feature/API, automatic login, session transport, reissue, implicit
restart, backend-auth-policy change, general installer or image upgrade.
The 43-character manual-entry burden remains. This is **not** ordinary first
access/installation completion, usability acceptance or a signed distribution.
Private-container-file expert fallback remains.

This receipt is an **early immutable security/source checkpoint**, before any
new Docker instance or actual token read. Full dialog/shortcut/timeout/focus/
render qualification and the one new actual instance remain NOT_RUN here.
Mocked browser seams do not establish browser acceptance. Actual default
browser opening and human login are not authorized for this qualification.
No native114 or unchanged full-suite rerun; existing lifecycle/shared files
and all application/root-mirror bytes are unchanged.

## Source contract

New files are under `scripts/first-access-v1/`; adjacent legacy lifecycle
files remain unchanged.

- `New-FirstAccessCandidate.ps1`: explicit fresh-launch consent, **new G:
  bundle and evidence**, pinned033, no adoption parameters or browser launch.
  Copies the existing lifecycle pair and this source/asset set into a flat
  candidate bundle. Only its successful fresh launch can emit a new authenticated
  `first-access.json`/MAC capsule. It does not re-sign an old manifest.
- Capsule: binds exact original ownership-manifest digest, nonce/ID, helper,
  native C#, launcher, fresh creator, lifecycle pair, canonical SVG and tokens.
  Uses the new launch's **metadata** HMAC key, never the app encryption key.
  Original manifest/source/host/user/provenance and live checks remain required.
- `LaunchFirstAccess.vbs` and a bundle-local `.lnk`: inspected, user-launched
  GUI entry. WSH sets only its child process TEMP/TMP/LOCALAPPDATA/module-cache
  paths to newly created private G: runtime directories before PowerShell
  startup. No Start Menu/Desktop/system placement, environment or policy change.
  The shortcut uses process-only execution-policy bypass for this unsigned
  candidate, not a global policy change. WSH availability is an unqualified
  prerequisite, not a reason to install/enable it silently.
- `FirstAccess.ps1`: interactive current-user/STA/input-desktop gate before
  secret access. Open shows no code; explicit Read is one-shot, including on
  failure. Fully authenticate source/manifest and exact live ID/image/nonce,
  volume/network/security/loopback/running/health before reading; repeat just
  before and after. Compare StartedAt/PID/restart count, not ID+running alone.
- `NativeFirstAccess.cs`: separate bounded anonymous-child-pipe reader. It
  does **not** call the logging Docker wrapper. Both streams are bounded while
  reading, with deadline, strict UTF-8/format/expiry/exit/error checks. Only
  fixed result codes escape; the result has no public token/payload property.
  No inherited/exposed console output, secret argv/environment, disk export,
  event, diagnostics, screenshot or application-key access.

The only secret command is static non-shell `container exec`, fixed local
desktop-linux context, saved64-hex ID and existing10001:10001 user. Isolated
Python flags, fixed bootstrap token/auth paths, no-follow/nonblocking bounded
regular-file reads, private permissions/link/owner checks, repeated file
readback, verifier relation and canonical expiry checks. Missing/consumed/
expired/malformed/racing data fails closed. No credential-test HTTP request.
The canonical server alone establishes authentication; file presence/health/
presentation do not. Post-read boot checks reject detected restarts; concurrent
consumption after the final check remains possible and must read as possibly
stale, not authenticated.

## UI and secrecy boundary

Initially masked readonly native code control; explicit Reveal/hide. No Copy,
shortcut transfer, context-menu transfer, drag/drop feature or simulated typing.
COPY/CUT/PASTE/CONTEXTMENU messages are intercepted before base handling;
Ctrl-based and Shift Insert/Delete/context-menu keyboard routes are blocked.
No native clipboard call is used to test a negative. Readonly/masking is not a
claim against a malicious same-user administrator or accessibility automation.

Close/cancel/60-second dialog lifetime clears/remasks controls and disposes
private buffers; failures do not reread/restart. Managed/native UI strings can
leave memory copies: **no forensic zeroization promise**. No desktop screenshot
or screenshot containing a real code is permitted.

Browser is a separate explicit action, with fresh authority/boot/health proof
and only a verified token-free URL. No browser invocation is qualified here.
The existing canonical browser form remains the only user login path.
Unavailable desktop/STA/WSH/browser/authority produces fixed secret-free
guidance and retains expert fallback; no console code reveal.

Native adaptation: existing #193B56 navy, #276B65 action, #398B83 mark teal,
#F6F8FA canvas, Segoe UI/system font and44px buttons. The mark is native vector
painting transcribed from the hash-bound canonical SVG's coordinates, radii,
strokes and colors; no new logo/raster/framework. Native controls adapt CSS
focus/DPI/scroll behavior; actual full-form rendering, keyboard/focus, contrast,
200% scaling and assistive/human qualification remain separate open tests.

## Evidence and continuity

Exact frozen input hashes and scoped results:
[`evidence/first-access-native-v1/security-freeze.json`](evidence/first-access-native-v1/security-freeze.json).
Frozen replay: real synthetic private pipes12/12; orchestration mocks15/15;
new capsule/source mocks10/10; guarded Python23/23 in0.11s with zero blocked
events. Owned hidden native control blocked4 transfer messages and7 key routes
before native/base handling, and passed readonly/mask/reveal/clear checks.
Post-process scan found zero synthetic sentinels in outputs/logs/errors/temp
and retained source/fixtures; unreadable files are failures, not exclusions.
This does not prove absence of every possible secret or clipboard operation
through an adversarial same-user OS.
Private replay inputs/logs/compiler temp:
`G:/NexusQualification/first-access-private-v1`.
Frozen raw inputs: `G:/NexusQualification/first-access-private-v1/raw-source-v1`,
2052 archived/overlaid files; this is the fa owner base, not a claim to have
materialized the parent's newer2277-file integration tree.
Raw-LF archive uses both core.autocrlf=false/core.eol=lf, plus staged overlays.
No new token/secret, clipboard, real browser or Docker workload at this checkpoint.

Retain early failures: first Python invocation lacked its G: guard-temp parent.
A scanner test inside pytest then correctly failed on a live locked capture
temp file. It was split into a post-process scan (no unreadable-file skipping)
and pure in-memory negative canaries. A subsequent scanner import failed under
the guarded launcher's path isolation; corrected to explicit source loading.
The private evidence exporter also needed BOM-aware reading for PowerShell's
different log versus Set-Content encodings; source/tests were not changed.
All test attempts/logs remain. These are validation setup defects, not leak evidence
or reasons to weaken the scanner.

Pinned directive was recovered from private local source and SHA-256 verified;
no private source is published. Native-method authority limits remain; this is
single-agent producer implementation/review, not independent-agent evidence.
G16 publication/readback is held for parent; owner commit only, no push.
G07/G13/G14/G15/G17 integrated/human/native-method closure is not inferred.

Next bounded work, **after this early checkpoint**: independent source review;
qualify new complete native dialog/graphical entry on synthetic code only;
then, only after applicable pure/UI gates pass, one new fresh033 management-only
instance on an independently checked unused port (not18765–18773/18780/18790).
Explicit qualifier consent permits only that instance's private read; canonical
HTTP authentication may be proved separately in private by the qualifier,
never by automatic GUI login. Used/expired/race controls, no retries/state calls,
final exact-owned stopped and all resources retained. No old labs/operator
state, VPN/app configuration actions, release/build/pull or latest-image claim.
Stage05 single-pin binding and any Copy proposal remain separate.
