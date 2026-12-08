# Provider-specific Settings setup state machine

Base `69b1cec123c3e75c275ad788cee4259834e06faa`. Bounded outcome: actual
Settings/API state transitions with synthetic libraries and a trusted injected
sample verifier; full-setup handoff cannot occur before successful, current
sample verification. No PIA rehosting or real VPN operation.

Contract: session-owned independent provider drafts; canonical instance-key
encryption for transient credentials; finite admission/expiry; explicit sample
consent; opaque attempt binding; typed result and cleanup confirmation; fresh
library/account/session authority; cancel/late-result refusal; no client-supplied
proof or automatic full setup. A lost response requires status reconciliation,
not hidden retry. Exceptions and metadata must not disclose credentials.

The shipped catalogue remains empty and has no qualified verifier/completion
binding. Synthetic adapters are trusted Python-only test injection, not HTTP
flags or live connectivity. Persistent multi-provider accounts, downloads,
updates and actual isolated login qualification remain separate integrations.
Preserve existing authentication, canonical account/import services, endpoint
membership, shared-tunnel safety, design tokens and current native installation.

Reuse the existing preflight/validation/source-custody approach and pinned v0.3
authority from the preceding receipt. Do not repeat closed library/rights
research, revive ND-02 or imply native-method/human/product acceptance.

## Implementation and qualification ledger

Implemented one reusable `management/provider_setup.py` service, authenticated
`GET/POST /api/provider-setup`, catalogue summaries and provider-specific controls
inside the existing Settings dialog. Existing manual import/accounts remain.
The canonical `AccountStore` instance key encrypts bounded, expiring in-memory
drafts; no second persistent credential authority or configuration write.
Completion is **synthetic handoff**, not full-library installation. The shipped
catalogue stays empty and the default service is unavailable.

The service binds typed sample results to an opaque attempt, current manifest
and sample hash, account configuration revision, owner/session authority and
expiring proof. Full continuation requires a separate explicit action. Bad or
uncertain cleanup blocks new tests; uncertain completion holds that provider
against retries through cancellation or another session. Cancel, logout, expiry
and late-result fences do not create success. Library counts/static validity
never mean authentication, DNS, routing or all-endpoint qualification.

Fresh replay with supported Python3.12.10 at
`J:/GitHub/nexus/.venv/Scripts/python.exe`, packaged imports and existing offline
guard; `-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`:

| Population | Result |
| --- | --- |
| Baseline: admin-password auth, management server, visual contract, workspace, provider library | 182 PASS / 28.72s / exit0 / guard[] |
| First provider setup + library replay | 73 PASS / 19.34s / exit0 / guard[] |
| Final combined: baseline five files + provider setup + service-control HTTP | 311 PASS / 29.16s / exit0 / guard[] |

File populations are `tests/test_admin_password_auth.py`,
`tests/test_management_server.py`, `tests/test_management_visual_contract.py`,
`tests/test_management_workspace.py`, `tests/test_provider_library.py`,
`tests/test_provider_setup.py`, `tests/test_management_service_control_http.py`.
The baseline uses only the first five; the first scoped replay uses library and
setup. Existing pytest-asyncio configuration deprecation and one aiohttp
`NotAppKeyWarning` are retained; no new skips or softened oracles.

Independent source review:
**ACCEPT_SCOPED_PROVIDER_SETUP_STATE_MACHINE**. Initial static acceptance was
followed by independent review of the final source and reported311/55/17 evidence.
The reviewer did not execute tests or browsers. Its acceptance does not stand
for independent execution, installed-product or human qualification.

### Actual headless source-candidate replay — retained stops

`scripts/provider_setup_browser_trial.py` uses a frozen copy of packaged source
and owned synthetic adapter, fresh loopback state, existing isolated Chromium/CDP
transport and actual Settings DOM handlers. It is **not** a wheel installation,
the held visible-browser family, deployed management, real VPN or human testing.

Run1 captured12 true atoms: default empty/unavailable catalogue, simulation
disclosure, initial test/completion gates, cleared secret inputs, rejected-login
gate, independent provider state, retained failure, success-only sample gate,
dirty-edit invalidation and no overflow at360/768/1440 widths. It stopped before
keyboard completion; no success or later checks inferred.

Run2 adds before/after atoms: Continue has focus, enabled, no dirty fields, no
pending operation, sample_verified; after Enter it remains unchanged. Four
preceding provider mutations returned200, but **no completion request was sent**.
No refusal/error text appeared. This narrows the earliest observed stop to
keyboard activation/adapter, not backend completion. It does not yet distinguish
an application interaction defect from missing CDP character dispatch.
Two stops trigger bounded process/reviewer diagnosis before another attempt.
Production source is unchanged. Both outcomes and source hashes remain retained.

### Qualified source-candidate continuation

After independent bounded process review, run3 restores real headless page focus
with `Page.bringToFront` only when `document.hasFocus()` is false and supplies
the Enter character with the CDP key event. Before activation, page focus is
true, Continue has focus/enabled, proof is current and no request is pending.
All **17 atoms PASS**, native exit0, including actual keyboard continuation to
`setup_simulated`, cancellation/credential clearing, originating Service status
and focus return, unchanged configuration bytes and zero foreign requests.
Run3 observes missing page focus before repair. Because focus and character
delivery changed together, it does not isolate character delivery as the sole
cause of runs1–2. No DOM-click substitution, production change or weakened oracle.

The actual screenshots retain shared tokens/components and explicit simulation
labels. Narrow Settings scrolls vertically; no horizontal overflow at tested
360/768/1440 widths. This is bounded automated render/keyboard evidence, not a
complete accessibility or subjective usability evaluation.
Replay hygiene follow-up: route the script's logger to its isolated temporary
directory before Nexus imports. Remove only the six identified synthetic lines
the three runs appended to the tracked legacy log; its prior content is intact.
This is an output-location-only harness change, not new product behavior.

Five additional catalogue controls cover detached metadata-only projection,
changed-manifest rejection, empty shipped catalogue and malformed/untrusted rows.
Library-only replay: **55 PASS / 4.00s / native exit0 / guard[]**. This is a
separate population after test-only additions, not a claimed fresh316-case run.
Production bytes match the311-case combined replay, frozen browser candidate and
independent source hashes; all five affected historical mirrors are byte-equal.
Whole-tree audit:101 files are raw-byte equal; unchanged `management/bootstrap.py`
has an existing one-byte newline-encoding difference. Both committed blobs are
identical (SHA256 `f47515aa075490b1d9a3aea1123ab4c57bb73b962d436041cf935f31c90c8e3b`)
and both workspace files equal that blob after CRLF normalization. Preserve this
unrelated checkout detail; do not silently rewrite it as part of provider work.
Evidence: [results](evidence/provider-setup-state-v1/results.json),
[retained browser1](evidence/provider-setup-state-v1/browser-1.json),
[diagnostic browser2](evidence/provider-setup-state-v1/browser-2.json),
[qualified browser3](evidence/provider-setup-state-v1/browser-3.json),
[independent source review](evidence/provider-setup-state-v1/review.md).

Reproduce the source-candidate replay by copying `src/nexus/` into an isolated
candidate's `nexus/` directory, excluding caches/bytecode; copy
`tests/provider_setup_fixtures.py` as `synthetic_adapters.py`. Run supported Python
with `-B scripts/provider_setup_browser_trial.py --candidate <absolute-directory>
--output <new-evidence-directory>`. It needs the recorded dependencies and Chrome
at the explicit Windows path in the script. Candidate hashes are in each browser
report. This procedure does not bypass the separately held wheel build.

## Authority, economics and frontier

Current HEAD reconciled with base `69b1cec1`; unrelated untracked installed-key
custody work is excluded and preserved. The pinned private v0.3 blob/hash was
freshly retrieved and verified; recovered CALR_ROUTE and RVR_CALR originals were
separately hash-verified outside the public repository. No private text is
published. Latest/native method authority remains partial as in
[method recovery](method-authority-recovery.md). Actual substitute: structured
English contract, bounded source review, non-compensatory state/HTTP oracles and
earliest-layer diagnosis; no full native execution or method certification.

Selected frontier: setup gating/Settings integration, which is independent of
held PIA redistribution. Alternative: downloader/persistent account integration;
deferred until this prerequisite is qualified, rather than introduce untested
live behavior. Reuse existing account authority, library reader, request harness
and CDP transport; no new engine/framework. Test elapsed times above are observed
cost proxies only. Active/wait time, token/provider cost and comparative savings
are unavailable; no measured-efficiency or clean-convergence claim.

New scoped obligations: default-unavailable admission; distinct typed sample
failures; proof freshness/forgery resistance; owner/provider isolation;
cancellation/late response fencing; uncertain-cleanup/completion holds; actual
protected HTTP integration; actual source-candidate completion/cancellation/focus
checks now qualify under explicit synthetic scope. Installed artifact, full
accessibility/200% zoom/human acceptance, native methods, real verifier, durable
provider binding, downloader/update lifecycle, PIA rights/35CRLs/compatibility and
application-wheel holds stay separate. No deployment, live routing or release.

Gates: G01–G05 scoped contract/source review; G06/G08/G09 scoped synthetic tests;
G07/G14 partial actual headless source-candidate evidence only; G10/G11 retained
failures and current dependency/evidence binding. G00 native authority, G12
comparative cost, G13 installed end-to-end delivery, G15 product sufficiency and
integrated G17 remain HOLD. G16 PASS_SCOPED resolved: exact feature readback and
README-only discovery at remote 892ccddb. This bounded foundation is not
operational provider onboarding or a clean convergence round.
