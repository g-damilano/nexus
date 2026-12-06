# Admin-only password access — first functional-interface testing

Base `fff95646fb929b931c20f93c2210cce493485a76`. Latest author direction:
**only administrator password access now**, with every other identity/role feature
deferred until after the first functional-interface testing.

## Current scope

Set the administrator password once, sign in normally in the browser, optionally
remember this device, survive management restarts, sign out and revoke other
devices. Local administrator recovery is exceptional; routine SSH/token retrieval
is not the password login flow. Google/Apple login, User roles/elevation,
personalised routing, 2FA and HTTPS implementation remain deferred. Their recorded
future requirements are not implemented or prerequisites here.

The existing explicitly authorized LAN HTTP exception remains plaintext:
passwords and remembered capabilities can be intercepted on that network.
Remember this device is opt-in and defaults unchecked.

## Implementation and invariants

- New `admin_auth.py` stores a salted fixed-parameter scrypt password verifier,
  never the password. Persistent sessions store only hashed random capabilities,
  private CSRF values and absolute expiry. Ordinary sessions last8h and use
  browser sessionStorage; explicit remembered devices last30 days and use
  origin-scoped localStorage. Both survive management restart until expiry.
- An explicit private `admin-password-required` marker is committed before the
  credential file. Missing/corrupt/unsupported credentials or marker fail closed,
  never silently restore bootstrap login. State is private, bounded and written
  through exclusive temporary files, fsync and atomic replacement.
- Password shape/byte limits, exact boolean Remember and existing throttling
  precede scrypt. At most two hash jobs are admitted; cancelling a request keeps
  its admission charged until the actual worker finishes.
- Sign-in does not revoke other valid devices. Logout durably revokes the current
  capability; authenticated/CSRF-protected Sign out other devices preserves this
  device. Capacity64 never silently evicts another device.
- Local password setup/recovery holds the canonical instance lock and requires
  correct OS ownership/stopped management. Initial deployment uses `--create-only`
  **inside** that lock; it cannot overwrite an existing administrator. Explicit
  local recovery resets the password and revokes all sessions without rotating
  the instance identity, encryption key or routing configuration.
- Configured instances do not issue bootstrap tokens on start. Legacy
  unconfigured-instance bootstrap remains for existing qualified creation flows,
  not as a fallback from password-state failure.
- The existing Host/Origin/CSRF, duplicate-header, cookie-isolation, query,
  forwarded-header and LAN peer/interface boundaries are retained. No VPN,
  routing, shared-tunnel or credential-encryption behavior changes.

Actual application HTML starts neutral while discovering sign-in mode; configured
mode shows Administrator password, Remember this device and no token/restart
instructions. Existing design tokens/components and endpoint/control/status
hierarchy are preserved. All five changed module/asset pairs have matching
normalized bytes under `src/nexus/` and the historical `nexus/` mirror.

## Replayed evidence and retained corrections

Supported local Python, `safe_pytest`, packaged `src/nexus` imports:

- Fresh baseline123 pass/1 skipped/2.80s, guard[].
- Initial candidate141 pass/1 skipped/5.74s, guard[].
- Independent source review catches cancelled-request hash admission and stale
  configured-mode guidance. Correct the worker lifetime, neutral HTML and native
  startup wording; add a cancellation counterexample and strengthen the shell
  mode-discovery oracle.
- Intermediate replay24 failed/118 passed/1 skipped/6.33s, guard[]: overlapping
  class-level JSON mocks in the **new concurrent test fixture** leak after
  cancellation and contaminate existing security cases. Replace that fixture
  with per-request real body bytes; production JSON parsing and all existing
  security oracles remain. Add a Request.json identity isolation assertion.
- Corrected142 pass/1 skipped/5.80s. Add the create-only setup refusal case.
- Final **143 pass/1 skipped/5.94s**, guard[]. Existing POSIX-on-Windows skip,
  pytest-asyncio fixture-scope and aiohttp NotAppKey warnings retained.
- Separate existing visual/workspace/browser-harness contract population initially
  reports1 failed/107 passed/0.61s: its old literal requires an unconditional
  `sessionStorage.setItem` call shape. Update that static oracle for the requested
  opt-in persistence, strengthening it to require the password-mode/checkbox
  guard, conditional storage, both-store cleanup and an unchecked checkbox.
  Application source remains frozen; actual DOM storage evidence above is
  independent of that string check. Corrected **108 pass/0.51s**, guard[].

Actual frozen isolated headless Chrome DOM replay passes password-mode rendering,
unchecked Remember/current-password autocomplete/no restart help, real ordinary
password submission and sessionStorage-only storage, real logout clearing both
stores, explicit remembered sign-in/localStorage-only storage, actual owned
management-process restart and authenticated page reload, visible revocation
control and final DOM logout. Zero foreign request blocks, production requests or
VPN actions. The real1440x900 login and empty workspace screenshots use synthetic
state/password, not production account evidence. This does not clear the older
visible-browser handoff HOLD or claim human/full accessibility/responsive review.

## Frozen native candidate and transition boundary

Final candidate archive SHA256:
`3c87d3304954d40b014a8e41196bfb8624b844d0532f54c0a7582fbaa28a054f`.
Full canonical96-file application plus two isolated root-owned entry scripts,
using the retained installed interpreter/dependencies. Earlier36f195 candidate
and its successful native temporary-state preflight remain retained, not
overwritten. New candidate adds the reviewed create-only CLI guard; no APT,
dependency upgrade or wheel-custody allowlist relaxation.

Independent transition review requires terminal credential-writer completion,
create-only provisioning under the instance lock, and fresh exact override
ownership/content checks before replacement/restoration. A started writer with
unknown completion is a HOLD, never permission to start the old token-only app.
Once password state is committed, failure must preserve it and stop management
for recovery rather than silently downgrade authentication.

Real password selection uses a masked local human prompt and private pipes over
the existing strictly verified SSH connection. No password in chat, argv,
environment, source, persistent transport file or public result. Cancel before
confirmation makes no canonical service/account change. Whitelist nonsecret
result fields; an SSH exit0 with JSON HOLD is still failure.

Final native prerequisite replay passes96 exact application files/two launchers,
four native request cases, actual-platform scrypt verification, restart/session
revocation and CLI create-only refusal without changing an existing account.
Canonical service/state changes zero for this prerequisite stage.

The masked prompt's WinForms/interactive-session/parser prerequisites pass.
One earlier nested-shell quoting attempt fails before the parser/prompt executes;
the file-based invocation then passes without requesting any secret.

See [source replay](evidence/admin-password-v1/source-tests.json),
[isolated actual browser replay](evidence/admin-password-v1/isolated-browser.json),
[native prerequisites](evidence/admin-password-v1/native-prerequisites.json),
[synthetic login render](evidence/admin-password-v1/login-render.png) and
[synthetic empty workspace](evidence/admin-password-v1/workspace-render.png).
Actual account provisioning/transition and direct LAN password-mode acceptance
remain pending until the private password confirmation and verification complete.
Do not infer installed readiness from source tests or the isolated browser replay.

## Method and frontier

Use the recovered orchestration authority and existing native-method holds.
Parent performs coordinator/developer/validation roles; a separate agent reviews
source and transition/credential custody, not independent runtime replay.
VALIDATE_EXECUTION_APPROACH selects the requested minimal admin login over
OAuth/RBAC/TLS expansion; preflight changed hash/storage/browser/native families,
preserve original stops and fix originating layers. Active/wait/token/provider
cost UNKNOWN; no efficiency or complete-method certification claim.
G16 publication requires exact source readback and README-only default-branch
discovery. Integrated G17, human, full lifecycle/recovery/security/accessibility,
live VPN and the user's first functional-interface testing remain separate.
