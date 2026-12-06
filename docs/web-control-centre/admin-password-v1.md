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
At checkpoint d1f6719f, actual provisioning was pending. It has now completed:
**PASS_NATIVE_ADMIN_PASSWORD_ACTIVATED**. Actual private password login,
management restart preserving a remembered session, second-device revocation,
logout, protected401, absence of bootstrap credentials, nonroot identity and
exact owned listeners pass. Configuration/identity/encryption keys remain intact;
all38 observed unrelated service PIDs and stable observations across61 containers
are unchanged, with11 preexisting unstable records retained separately.

Eight actual direct LAN checks pass: password mode/health/login document200,
configuration/session401 and invalid Host/Origin/forwarding403. The direct client
does not read or submit the password. See
[actual installed results](evidence/admin-password-v1/installed-results.json).
The private desktop prompt was a temporary deployment adapter, **not** acceptance
of the intended first-run browser initialisation experience.

## Current bounded follow-up — browser-first password initialisation

Author correction: first authorised access must create/confirm the administrator
password in the web interface. Preserve the already configured password and
sessions on the current server. Other identity/role/TLS features stay deferred.

NO_CHANGE leaves the usable installed password login but requires external
provisioning for new instances; reject that as the normal first-run UX.
Select the smallest integrated web initialisation: reuse protected first-access
ownership, the canonical password writer and existing form/components. No public
first-visitor takeover, duplicate credential store, new engine or password reset.

Contract: owner-authorised browser setup only before an administrator exists;
confirmation/Remember choice; bounded cancellable hash admission and a durable
no-downgrade commit; reject concurrent/repeated setup and preserve configured
accounts; open the actual workspace and retain restart/session/revocation behavior.
Validate the fresh-instance DOM flow and unchanged configured-instance login in
one shared installed setup, plus affected API/security regressions. Carry
unchanged engine/package/provider evidence; no old held visible-browser retry.
One necessary fixture correction at most; otherwise retain the dependent HOLD.

### Implemented follow-up — browser initialisation and Settings

Base/source parent: `d1f6719f2aa46da82ced68ea17d72c71444b1fba`. Recovered
`work/integrate-ux-docker-v1` on H: after drive reassignment; Git's worktree
pointers repaired using `git worktree repair`, not a new checkout/reset.
Preserved all intervening changes and excluded unrelated installed-key-custody
drafts. Supported interpreter is now J: Python3.12.10. Read-only server checks
after recovery: health200, password mode200, unauthenticated configuration401.
No password read, requested, reset or guessed.

The normal fresh-owner browser journey now creates/confirms the password before
opening the workspace, using the canonical scrypt/marker/session writer and
existing login form. `POST /api/admin/initialise` requires a bootstrap-owner
session, same-origin/CSRF, confirmation and exact boolean Remember; anonymous
first visitors cannot claim the instance. Hash work is single-flight for setup
and remains charged on request cancellation. Before synchronous commit, recheck
connected transport, cancellation, unchanged unconfigured state and fresh
owner-session/CSRF authority. Reject concurrent/repeated setup and never
overwrite an existing administrator. Promote authentication authority before
marker/credential writes so uncertain writes fail closed. Lost response resolves
through ordinary mode discovery/password login, not automatic setup retry.
Bootstrap-authorised expert APIs remain available before setup; this is a normal
UI workflow gate, **not universal preconfiguration API isolation**.

A visible header **Settings** button opens a real named native dialog without
replacing Control/Service status or Advanced. It reuses actual profile-import,
encrypted endpoint-account and other-device-revocation workflows. Returning from
Settings tasks preserves the originating status mode; closing returns focus.
Editor-origin tasks retain the existing draft/editor return contract. Service
credentials are explicitly separate from the Nexus administrator password.
No duplicate account service, profile parser, state schema or engine is added.

Provider journey evidence: read-only inspection of the retired verified backup
finds332 nonfixture profiles in two location directories, repository-based
retrieval, port/location mapping and a separate credential-file reference.
No credential values exported, retired app started or VPN activated.
**The commercial provider is not identified reliably.** Automatic provider
retrieval is not implemented; Settings explicitly states this limitation.
Provider identity is the next consequential input before a vendor-specific
connector. Do not assume a vendor or website-login/service-credential equivalence.

#### Follow-up validation and retained failures

- New API counterexample first failed404 against the old route, then passed.
- Shared six-file affected population initially167 PASS/2 FAIL/1 SKIP:
  both failures detect a single CRLF/LF materialisation difference in mirrored JS,
  not different source semantics. Correct that line in both mirrors; do not weaken
  byte-equality oracles. Corrected169 PASS/1 SKIP/8.03s, guards[].
- Independent static review then required owner-session revalidation after hashing
  and refusal on vanished transport. Both corrected with logout-during-hash and
  None/closed-transport counterexamples alongside existing cancellation,
  concurrent setup, uncertain-write, lost-response and preservation cases.
- Corrected six-file population: **172 PASS/1 SKIP**. Recovery replay:
  **12.29s**, guards[], same existing POSIX-on-Windows skip and
  pytest-asyncio/aiohttp warnings. PowerShell `*>` warning-stream wrapper returned1
  despite pytest's passing summary; retain that wrapper observation, not a test
  failure or proof of a captured native process exit0.
- Old frozen3c87d330 actual headless baseline fails the intended fresh-owner UX:
  prompt absent, workspace visible, creation heading absent. Retain this negative.
- Frozen candidate
  `109c04f419a4d464165bf412877efe562b087f9a72b4ad775e74b28d15a0083f`
  passes actual isolated headless DOM: authorised web creation, Cancel/no commit,
  workspace gate, ordinary sessionStorage, normal password login,
  Remember/localStorage, logout, actual management-process restart/authenticated
  reload, Settings real import/account navigation, status-origin/focus return.
  Actual1440x900/360x800 setup and Settings renders captured;360px overflow checks
  pass. Zero production requests, runtime/VPN actions or foreign request blocks.
  These are synthetic temporary states, not a deployment, human acceptance,
  full keyboard/200%-zoom/accessibility review or the held headful handoff.
- Independent agent decision:
  **ACCEPT_SCOPED_WEB_INIT_AND_SETTINGS_SOURCE** after the two guard corrections;
  static review only, not independent execution. Final combined decision:
  **ACCEPT_SCOPED_WEB_INITIALISATION_SETTINGS_CHECKPOINT**; see the
  [sanitized independent review](evidence/admin-password-v1/web-initialisation-review.md).

See [follow-up source results](evidence/admin-password-v1/web-initialisation-source.json),
[negative browser baseline](evidence/admin-password-v1/web-initialisation-before.json),
[candidate browser results](evidence/admin-password-v1/web-initialisation-after.json)
and [frozen file manifest](evidence/admin-password-v1/web-initialisation-candidate.json).
Screenshots in the same directory are synthetic; no production profile/password
or session evidence is published.

#### Reproduction, scope and next frontier

Replay the six files listed below with:
`J:/GitHub/nexus/.venv/Scripts/python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`
followed by their `tests/` paths. The checkout's packaged `src/nexus` owns imports;
the historical mirror is retained and checked. Python>=3.11 and the existing
test dependencies remain as declared in `pyproject.toml`; no dependencies changed.

The existing headless driver, builder, frozen ZIP and original before/after
results are retained in approved operator-local custody under
`H:/NexusQualification/admin-password-v1/`; see the published custody manifest.
Browser replay command: supported Python `-B -P browser_trial.py --artifact
web-initialisation-candidate --output <fresh-output-directory> --initialise`
from that directory. Driver uses the existing `scripts/management_browser_smoke.py`
CDP implementation, installed Chrome and loopback-only synthetic state. This is
operator-local recovery, not portable public artifact availability.

No new candidate deployed in this follow-up. Installed3c87d330 password/sessions
remain untouched. Newly drafted native preparation/source-only upgrade actors
are **unreviewed and unexecuted**, not permission to mutate the server. No
release, APT, firewall, live VPN or runtime merge into main.

Approach decision: selected reusable browser setup plus genuine Settings over
NO_CHANGE/external provisioning or speculative OAuth/provider framework.
One combined source/security review and one before/after frozen browser family
share the existing driver; no retry of the held visible-browser family.
Necessary rework: mirror line-ending repair and two critical commit-boundary
guards. Source tests overlap deliberately for affected authentication/UI seams;
unchanged routing/engine/package results are carried, not freshly replayed.
Actual active/wait/token/provider costs UNKNOWN; no measured-efficiency claim.
Original CALR_ROUTE/RVR_CALR custody is reverified; limited structured
comparison/earliest-cause review only, not full native-method certification.

Gate ceiling: G01–G06/G08–G11 supported only for named source/API/headless facts;
G07/G14 remain partial, not human/full accessibility acceptance. G00 native-method,
G12 comparative cost, G13 complete installed product, G15 convergence and
integrated G17 remain HOLD. G16 requires feature exact readback and README-only
default-branch discovery. Next: obtain provider identity, implement its smallest
safe automatic retrieval/account seam; separately review and authorise any
preserving management upgrade. Full first-access handoff, installed lifecycle,
accessibility/human and live-routing gates remain distinct.

Publication freshness recovered two intervening, documentation-only author
commits on `feature/web-control-centre-v01`: `ec8345ed3f92d8c60f13279306e9db6f87376298`
and `3b30d6b542653d2b5d0322bc4cae949f700651fd`. Preserve both through a
non-destructive feature-branch merge. Their local-Docker/direct-native-server
distinction, ND-01–09 and future scoped local no-login/server roles/status
requirements remain intact. They expressly retain the current installed
single-admin milestone; this increment does not implement or disable login for
those future profiles. No source changed in that reconciliation, so the frozen
source/browser evidence remains version-bound. The local worktree branch name
is historical; publish to the continuing `feature/web-control-centre-v01`, not
over the older unrelated remote work-branch checkpoint.

Scoped fresh baseline before follow-up:
`test_admin_password_auth.py`, `test_management_server.py`,
`test_management_bootstrap.py`, `test_management_security_review.py`,
`test_management_visual_contract.py`, `test_management_workspace.py`:
**164 pass/1 skipped/6.16s**, guard[], same retained warnings.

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
