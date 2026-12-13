# Password-first launcher overlay — receipt (2026-12-13)

**Scope:** additive, additive-only increment on `feature/web-control-centre-v01` at
HEAD `a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb`. **No source/test/old-record edits to
existing files, no staging, no commit, no push, no deploy, no live container
creation, no Docker write operations, no browser, no credential use.** Files
written by this increment:

- NEW `scripts/Start-NexusPasswordFirstCandidate.ps1` (overlay launcher)
- NEW `tests/management_password_first_launch_offline.ps1` (offline harness)
- NEW this receipt + `evidence/password-first-launcher-20261213/`
- Append-only index entry in `CURRENT-STATUS.md` (prior-session modification
  preserved untouched)

Pre-existing untracked docs from the prior session
(`current-native-installed-replay-20261213.md`, its evidence dir,
`password-first-committed-replay-20261213.md` + evidence) are untouched.
`git diff --stat` on `scripts/Start-NexusManagementCandidate.ps1`,
`scripts/Start-NexusComposeCandidate.ps1` and
`tests/management_launch_candidate_offline.ps1` is empty — the core, the compose
precedent and the committed offline template are byte-identical to HEAD.

## Verdict: DONE — offline-qualified launcher overlay; no live launch, no
## first-setup completion claim

## 1. What the overlay does

`scripts/Start-NexusPasswordFirstCandidate.ps1` dot-sources the core
`scripts/Start-NexusManagementCandidate.ps1` under a guarded main-block guard
(`$MyInvocation.InvocationName -ne '.'`), captures the requested values into
`$script:Requested*` BEFORE sourcing (the core's `param()` block rebinds its
defaults into the shared scope — same capture-first pattern as the compose
precedent), then redefines three primitives as strict overlays:

1. **`Get-NexusLaunchPlan`** — pins exactly one image digest:
   `sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641`.
   All other inputs (the three legacy qualified pins, any tag, any other
   digest, empty) return `BLOCKED` / `image_not_qualified` with zero Docker
   calls. All other plan rules (state name/instance/port/subnet declarations)
   are byte-identical to the core.
2. **`Invoke-NexusDocker`** — for `container create` only, verifies the exact
   tail `<pinned digest> --container-gateway --port <PORT>` (4–5 digit port),
   then inserts `--container-first-setup` between the gateway flag and the port
   flag: final command is strictly
   `--container-gateway --container-first-setup --port <PORT>`, matching
   `src/nexus/management/bootstrap.py` (`--container-first-setup` requires
   `--container-gateway`). Any other tail is refused
   (`create_command_contract_missing` / `create_command_contract_mismatch`);
   volume/network creates pass through untouched.
3. **`Assert-NexusStoppedBinding`** — every core invariant check preserved with
   identical error codes (identity, image+session label, running type, user
   10001:10001, entrypoint, workdir, single effective state env, readonly
   rootfs, non-privileged, CapDrop ALL with no CapAdd, no-new-privileges, no
   devices/devices requests, named-volume bind only, `/tmp` tmpfs, resource
   limits, exactly one `8766/tcp` publication on 127.0.0.1, observed mount,
   network mode + single network membership); the command check now requires
   `--container-gateway|--container-first-setup|--port|<plan port>` exactly.

Public output is health-only: `Invoke-NexusPasswordFirstCandidate` strips
`token_file` and `token_handling` from the result object before any printing.
No password-created, token or bootstrap disclosure is made. The private event
log retains the core's event stream (unchanged core behavior).

Preserved core invariants (all exercised offline): remote-context refusal,
server/engine/image identity refusal, loopback-only publication, resource
ownership checks, no-adoption refusal, no blind retry on create uncertainty,
evidence-dir is never resume authority, `-CheckPrerequisites`/`-ApproveCreation`
conflict refusal, browser only after verified health (suppressible via
`-NoBrowser`), browser failure keeps the verified URL.

## 2. Pin provenance (prerequisite for pinning)

- Digest `sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641`
  verified read-only via `docker image inspect` (Id/RepoDigests, linux/amd64).
- Installed package files matched the 108-entry `package_sha256` map in
  `proof.json` (SHA-256 `e19964bd6e6a940849c0c60cab5a44f539292af5799ddafa…`,
  full value recorded in evidence `pin-provenance.json`)
  **after CRLF normalization** — container files carry CRLF while the raw
  worktree blobs/proof entries are LF; 12 raw mismatches are pure line-ending
  artifacts, 108/108 match normalized.
- Chain: source commit `a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb` → wheel
  `nexus_router-0.1.0-py3-none-any.whl` SHA-256
  `26261d782f1891b870c86f9f22b8f9defdd166103b7c6849ea7986d08c50e65e` →
  committed replay PASS in the Debian bookworm image on 2026-12-13.
- The pin is held ONLY in the new overlay; the core is unmodified and its
  three legacy pins remain reachable only through the legacy launchers.

## 3. Tests

NEW `tests/management_password_first_launch_offline.ps1` (Windows PowerShell
5.1, `-File` invocation). All Docker CLI access is mocked at the captured
`$script:OriginalDocker` seam (the strict overlay runs for real; only the final
docker call is mocked). No network, no browser, no real Docker CLI, no writes
outside the test root.

- **Result: 67/67 cases passed, native exit 0** (run at
  `%TEMP%\opencode\pwf-offline-run2`; summary copied to evidence).
- Case families: plan acceptance of the exact pin; rejection of all three
  legacy pins, four tag forms, a foreign digest and empty image; core
  declaration-rule preservation; consent gate zero-call; positive path with
  health-only result (token fields absent from object and from serialized
  JSON) and event-order `consent|stopped_binding_verified|
  management_health_verified|result`; 28 validator falsification mutations
  (missing first-setup, legacy order, extra cmd arg, wrong port, id, image,
  running type, cap add/drop, privileged, readonly-root, rw type, shadow
  mount, host exposure 0.0.0.0, wrong port, extra port, docker.sock bind,
  /var/run/docker.sock device, state env, duplicate state env, tmpfs shadow,
  unlimited pids, extra network, wrong network mode, root user, entrypoint,
  workdir) plus validator acceptance; refuse-before-start modes (wrong
  binding, wrong target, root user, readonly state, state env, foreign,
  inspect-unknown); no-retry on volume/network/container create uncertainty;
  no-adoption of existing container/volume/network; prerequisite failures
  (storage, remote context, wrong server, wrong arch, wrong image, port busy,
  network inspect unknown, inexact absence, absence uncertain) with zero
  resource creation; evidence-resume refusal; browser failure keeps verified
  URL; health failure never claims ready and never opens the browser.
- Direct CLI smoke (no Docker write, no creation): tag `nexus:latest` →
  `BLOCKED`/`image_not_qualified`, exit 1; exact pin without
  `-ApproveCreation` → `CONSENT_REQUIRED` with plan-only JSON, exit 2.
  Both runs created nothing.
- **Deviation from committed template:** the committed offline template
  requires the test root on `G:`; no `G:` drive exists on this host, so the
  harness accepts any absolute fresh root and was run under the approved
  OpenCode temp root. The template itself was NOT edited.

## 4. Holds and non-claims

- **No live launch** of the password-first flow was performed in this
  increment; the audit container
  `nexus-audit-password-first-20261213` (port 18766) predates this work and
  was untouched.
- First-setup completion status is **UNKNOWN** — no claim either way.
- No qualified-browser, no H9/H12, no native-method conformance claim.
- No commit/staging/push; working tree keeps the prior-session untracked docs.

## 5. Evidence

`evidence/password-first-launcher-20261213/`:

| File | Content |
|---|---|
| `source-hashes.txt` | SHA-256 of new launcher/test + core + compose precedent + committed template (unmodified proof) |
| `offline-summary.json` | Full 67-case summary from the passing run |
| `pin-provenance.json` | Digest, proof.json SHA, source commit, wheel SHA, normalization note |
| `git-state.txt` | Porcelain before/after this increment |
| `direct-cli-smoke.txt` | Direct CLI outputs (tag rejection, consent gate) |