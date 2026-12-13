# Password-first launcher overlay — independent validation receipt (2026-12-13)

**Role:** independent validator of the password-first launcher increment
(`scripts/Start-NexusPasswordFirstCandidate.ps1` +
`tests/management_password_first_launch_offline.ps1`) at HEAD
`a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb` on `feature/web-control-centre-v01`.

**Verdict: DONE — qualified source/offline only.** All material checks pass.
No defects found in the overlay or harness. One minor evidence-precision
observation recorded against the producer's provenance statement (not a
launcher defect). Nothing here authorizes live deployment, container
first-setup completion, native-method claims, or any H9/H12 acceptance.

## Scope and constraints honored

- Files written by this validation: NEW this receipt + NEW
  `docs/web-control-centre/evidence/password-first-launcher-independent-20261213/`.
  No source, test, template, or old-record edits. The prior-session
  `CURRENT-STATUS.md` modification and all prior untracked docs were left
  untouched. No staging, no commit, no push, no merge, no deploy.
- Offline only. Docker use was strictly read-only: `docker image inspect`,
  `docker inspect --format`, `docker ps -a` / `volume ls` / `network ls`
  filters, and the image-installed package tree already `docker cp`'d in an
  earlier step. No container starts, no volume/network creation, no browser,
  no credential use, no G:-drive workarounds.
- Native wheel identity is **not** conflated with Docker image identity; each
  was verified on its own terms below. Native artifact proof remains
  self-reported, not cryptographic attestation.

## 1. Custody (independent, recomputed)

SHA-256 over raw bytes, computed in this session (`custody.json`). Cross-check
against the producer's `source-hashes.txt`: **5/5 match**.

| File | SHA-256 |
|---|---|
| `scripts/Start-NexusPasswordFirstCandidate.ps1` | `a44d2ff3d0075ca9e073ecef28b2edf611848ee57fdc0b2c7446a36795e73c1a` |
| `tests/management_password_first_launch_offline.ps1` | `cf9fd2bac8026849b06689efcc811eb66fa49ef15f05af612dc53aed6a27a24b` |
| `scripts/Start-NexusManagementCandidate.ps1` | `245eeaa2f1fd935516aa8ac28b208b5b606210f0cf0a055988394bdf6445d6da` |
| `scripts/Start-NexusComposeCandidate.ps1` | `1a2942b7175725e4c21a5504c28f955c4effcf4a26b8f90331121fbd1be0f699` |
| `tests/management_launch_candidate_offline.ps1` | `45c731df79ad34f90cae4cf3effbd13fff835f29afbc297b00ff5d9b632ef64a` |

`git diff --stat` on core/compose scripts is empty — byte-identical to HEAD.
`git status`: only the prior-session `CURRENT-STATUS.md` modification
(+91 lines, pre-existing) plus untracked docs; this validation changed no
tracked file.

## 2. Pin provenance chain (independently re-walked)

- `pin-provenance.json` names `proof.json` SHA-256
  `e19964bd6e6a940849c0c60cab5a44f539292af5799ddafa5b1fac4060442561`; the file
  at the named temp path hashes to exactly that value. 108 map entries;
  wheel SHA `26261d782f1891b870c86f9f22b8f9defdd166103b7c6849ea7986d08c50e65e`;
  source commit `a97f0b5f…` matches HEAD.
- Read-only `docker image inspect sha256:58c9d72d…641`: `Id` and `RepoDigests`
  match the pin (`nexus-audit@sha256:58c9…`), platform linux/amd64. The
  pre-existing audit container `nexus-audit-password-first-20261213` reports
  `.Image` exactly equal to the pin. That container was untouched.

## 3. Image-vs-source identity (three-way, raw bytes)

The image's installed `nexus` package tree was compared against the 108-entry
proof map and against raw git blobs at `a97f0b5f:src/nexus`
(`image-blob-comparison.txt`):

| Comparison | Raw matches | CRLF-normalized matches | Hard mismatches |
|---|---|---|---|
| installed ↔ proof map | 1 | 107 (→ 108 total) | 0 |
| git blob ↔ proof map | 108 | — | 0 |
| git blob ↔ installed | 1 | 107 (→ 108 total) | 0 |

Line endings: installed = 107 CRLF + 1 LF-only; repo blobs = 108 LF.
CRLF normalization is legitimate here (the packaging step and the Windows
checkout materialize CRLF; the proof map was computed over LF blobs), and the
raw blob↔map row (108/108 raw) independently pins the blobs themselves.

**Observation (producer record precision):** the producer's provenance note
states "12 raw mismatches are pure line-ending artifacts". The independent
raw-vs-raw counts are 107 (installed↔proof), 107 (blob↔installed), and 0
(blob↔proof); a worktree-vs-installed comparison would yield ≈1. No tested
pair yields 12, so that figure is not reproducible as stated. The substantive
claim — 108/108 identity after CRLF normalization, 0 hard mismatches — is
independently confirmed. This is an evidence-wording inaccuracy, not a defect
in the launcher, harness, or image.

## 4. Offline harness reproduction

Fresh root `…\Temp\opencode\pwf-independent-harness-run1`:

- Console: `offline_cases_passed: 67`; harness exit **0**.
- `offline-summary.json`: `total_cases=67`, `status=ALL_CASES_PASSED`.
- Per-case parity vs the producer's summary (`case-name-diff.txt`): 67/67 case
  names, identical order, **0** mismatches on every per-case field
  (outcome, code, volume/container creates, starts, stops, health checks,
  browser requests).
- Event order in the private evidence stream (case 13):
  `consent | stopped_binding_verified | management_health_verified | result` —
  matches the core's emission order; no token fields in any console/JSON
  surface.
- Real-daemon leak check after all runs: **0** `nexus-unit*` containers,
  volumes, or networks. The harness's counters are mock-internal; nothing
  reached the daemon.
- Known producer deviation reproduced faithfully: the committed template
  requires a `G:` root; the harness accepts any absolute fresh root. This is
  disclosed by the producer and does not weaken any case (all external
  surfaces are mocked; the single docker entry point forces the desktop-linux
  context and `DOCKER_HOST`-style overrides are not set by the overlay).

## 5. Static audit (overlay vs core)

- Single-pin ordinal compare against the one pinned digest; legacy pins and
  tags rejected (`image_not_qualified`).
- All 10 `Requested*` param captures present before the core dot-source.
- Create-tail rewrite inserts `--container-first-setup` at the exact ordinal
  position after `--container-gateway`, preserving the 4-arg tail shape.
- `Assert-NexusStoppedBinding` parity **proven programmatically**
  (`validator-parity2.txt`): the overlay function's normalized token stream is
  identical to the core's modulo the single documented change to the expected
  command literal (adds `--container-first-setup|`), so pre-start binding,
  hardening (cap-drop ALL, no-new-privileges, cap-add/devices empty), labels,
  and the port check are unchanged; the validator's tmpfs/pids/unbounded
  mutations remain rejected by the unchanged core checks.
- `token_file` / `token_handling` are stripped before any `ConvertTo-Json`
  emission; tokens go only to the private evidence file.
- No shell string concatenation anywhere in the overlay's docker path; all
  arguments are array elements.

## 6. Held-out probes (small, fresh, gap-closing only)

The committed 67-case harness dot-sources the adapter and calls the function
directly, so three invariants were unexercised. Fresh probes were written and
run; **all 27 pass** (21 + 6), exit 0:

**Main-block clobber path — `main-block-clobber-holdout.ps1`, 21/21:**
- A1: the clobber is real — after dot-sourcing the core with `-Port 18772`,
  the shared-scope `$Port` is the core default `8765`.
- A2–A10: all ten `Requested*` captures survive the clobber with the requested
  values (port, image, instance, volume, target, approve, nobrowser,
  checkprereq, subnet).
- A11: pin literal intact.
- B1: end-to-end main block in child processes — consent path exits 2 with
  `CONSENT_REQUIRED`, plan carries the *requested* image/port/url/container/
  subnet (proves Requested* flow; a clobber would diverge), and no token
  fields are emitted.
- B2–B8: `-Port 80` → `port_rejected` exit 1; `-StateTarget /wrong` →
  `state_destination_mismatch`; legacy pin → `image_not_qualified`; tag →
  `image_not_qualified`; `Nexus_Unit` → `instance_name_rejected`;
  `-CheckPrerequisites -ApproveCreation` → `preflight_creation_conflict`;
  empty image → `image_not_qualified`. All blocked before any docker call;
  zero real-daemon footprint.

**Create-argument rewrite invariants — `create-rewrite-holdout.ps1`, 6/6:**
- C1: with a core-shaped create call, the entire head (label, network, user,
  cap-drop, security-opt, pids-limit, tmpfs, publish, mount) is preserved
  byte-identical; the tail is exactly `PIN --container-gateway
  --container-first-setup --port PORT`; exactly one downstream call.
- C2: all 8 non-create call shapes (inspect/start/stop/volume create/network
  create/context inspect/version/image inspect) pass through byte-identical.
- C3: 7 malformed tails (legacy pin, tag, missing gateway, swapped order,
  2-digit port, port with `; calc` injection, trailing extra arg) are all
  refused **before** any downstream call (0 recorded calls each).
- C4: adversarial head content (`$(whoami)`, backticks, quotes) is recorded
  verbatim as a single array element — no evaluation, injection inert.

## 7. Not covered / explicitly unknown

- Container first-setup completion on port 18766: **UNKNOWN**. The audit
  container predates this increment and was not touched; no browser flow,
  login flow, or first-password completion was exercised or claimed.
- No native-method authority claims; no H9/H12 acceptance; no G0–G17 method
  certification implied.
- Live deployment, real VPN operation, and release publication remain
  separately unauthorized and unexercised.
- The native wheel's identity rests on the producer's self-reported replay
  artifacts; this validation verified the Docker image identity and the
  source-blob chain independently, and did not re-attest the native wheel.

## 8. Verdict

**DONE — qualified source/offline only.** The overlay and harness behave
exactly as the producer claims under independent reproduction (67/67, exit 0,
per-case parity, custody 5/5, provenance chain closed, image identity
confirmed), and the three invariants the committed harness leaves unexercised
(main-block clobber capture, create head/tail rewrite, malformed-tail refusal)
are now closed by fresh held-out probes, all passing. No defects found.
The sole observation is the producer's unreproducible "12 raw mismatches"
figure in the provenance note; the underlying identity claim holds.

Evidence: `docs/web-control-centre/evidence/password-first-launcher-independent-20261213/`
(custody.json, docker-inspect.json, image-blob-comparison.txt,
harness-run1-offline-summary.json, case-name-diff.txt, three probe scripts
with captured outputs, leak-check results).