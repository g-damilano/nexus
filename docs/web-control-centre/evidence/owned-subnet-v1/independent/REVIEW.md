# Independent owned-subnet source/offline review

**Verdict: ACCEPT_SCOPED_OWNED_SUBNET**

Date: 2026-12-05. Reviewed uncommitted candidate against HEAD/base `01e1e2e3161b9f1bb5c17edfb4eb0b32b1c5f1b9` in `G:/NexusQualification/integrate-ux-docker-v1`. HEAD matches the requested base; the handoff's earlier checkpoints are historical. This is an independent reviewer session, not producer self-review.

No blocking defect found in the bounded optional-subnet integration. Acceptance is for the inspected source and offline controls only. It removes this independent source-review prerequisite to the separately user-authorized fresh95 management ownership issuance; it neither performs issuance nor grants additional permissions.

## Findings

- Core's appended optional parameter leaves existing positional arguments and omitted-subnet plan shape unchanged. The repaired plan returns after optional field insertion. The shared validator accepts only canonical aligned RFC1918 IPv4 `/28` strings; no automatic pool selection or silent new default was introduced.
- Network construction adds exactly one explicit `--subnet VALUE` before the final network name. Post-create inspection checks bridge, disabled IPv6, default IPAM, one configuration, exact subnet and deterministic first-address gateway before container creation.
- Manager captures CLI intent and bound keys before dot-sourcing core. Creator captures `Image` and `Subnet` in its request before either manager import; the imports do not overwrite that request. Existing defaults remain unchanged.
- Optional `network_subnet` is included in the authenticated ownership bytes without changing legacy schema/version or omitted-field shape. Reading reconstructs the canonical plan, requires consent-plan field-presence parity, and checks exact value equality. Empty/public/malformed attested values fail validation. Existing manifests remain source-hash-bound: this is not authority to adopt or migrate old instances using modified scripts.
- Every manager observation reaches the shared subnet gate after network identity/session checks and before container inspection. Existing repeated pre-action and post-action observations retain that gate. Status/Start/Stop reject a bound subnet override.
- Compose reuses the same validator and actual-IPAM binding. Its canonical core plan now owns the field and argument construction; its Docker wrapper verifies rather than reinserts the subnet. Default commands remain unchanged. Changed validation errors now originate from the shared candidate validator; the public Compose entry still sanitizes failures to its existing generic result.

## Independently replayed evidence

Windows PowerShell `5.1.26100.9818`; no Docker, network, token, GUI, desktop or live ownership operations.

1. `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/owned_subnet_v1.ps1 -Creator <repo>/scripts/first-access-v1/New-FirstAccessCandidate.ps1 -Core <repo>/scripts/Start-NexusManagementCandidate.ps1 -Manager <repo>/scripts/Manage-NexusManagementCandidate.ps1 -Helper <repo>/scripts/first-access-v1/FirstAccess.ps1 -Root G:/NexusQualification/owned-subnet-independent-tests-v1/owned`
   - **41/41 PASS**, including the 23 legacy controls. Real MAC/schema code; synthetic host, storage, artifact and launch seams. This creates synthetic test fixtures only, not live first-access authority.
   - Result: `G:/NexusQualification/owned-subnet-independent-tests-v1/owned/results.json`.
2. `powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests/compose_subnet_native_v1.ps1 -Adapter <repo>/scripts/Start-NexusComposeCandidate.ps1 -Core <repo>/scripts/Start-NexusManagementCandidate.ps1 -Root G:/NexusQualification/owned-subnet-independent-tests-v1/compose`
   - **35/35 PASS_SCOPED**, using the actual core plan and synthetic external Docker seam. The population is 35 cases, not 18.
   - Result: `G:/NexusQualification/owned-subnet-independent-tests-v1/compose/public-results.json`.
3. Six additional shell-session assertions passed:
   - Actual manager dot-source with explicit approved Launch inputs preserves subnet, port and approval in `NexusOwnedRequest` even though core's parameter defaults overwrite the ambient subnet variable.
   - Status, Start and Stop each reject a bound subnet override.
   - Actual `Get-NexusOwnedObservation` with synthetic context/server/image/volume/network seams reaches the synthetic container seam with the matching subnet.
   - Mutating that same synthetic network subnet causes `candidate_subnet_binding_mismatch` before any container read. No external command implementation was called in these observation controls.

The producer's earlier 71-test Python baseline/candidate reports were not independently replayed or counted here. No Python application source changed in this diff. The original return-placement failure remains preserved in the candidate's evidence directory; current passing replay does not erase it.

## Exact reviewed bytes (SHA-256)

Paths relative to the repository; hashes cover working-tree file bytes, not Git's normalized blobs.

| Path | SHA-256 |
|---|---|
| `scripts/Start-NexusManagementCandidate.ps1` | `44a3c688ed8e65b49fa6fb3a66a3cccdc8f4a6bcbacf11ed22e3f044392c404d` |
| `scripts/Manage-NexusManagementCandidate.ps1` | `711b6937a63a37ac46e719006e94dffb2054d68384842b01ec26a67b300ed72f` |
| `scripts/Start-NexusComposeCandidate.ps1` | `dc7de5579f6a1f0ca666283affd9340a8fba8ab0cc9d8192dc793c568eee1e14` |
| `scripts/first-access-v1/New-FirstAccessCandidate.ps1` | `ec9fc86bf76ef86f748ffd14f226a1ba2b6926dae0e0baf0e7918b1cf893c0ec` |
| `tests/owned_subnet_v1.ps1` | `e07d7cc2da2412ec9bd5e18768e4eabc44ed47d11645c278193f7e16d17622d2` |
| `tests/compose_subnet_native_v1.ps1` | `d196d4d6b46ee7b3bf91c2db713f6305f6f3c1c03103a2eedbdd6fc2b951bc73` |
| `tests/first_access95_binding_v1.ps1` (unchanged dependency) | `a6bdc7d4fcb49d210a79db0d1f72f2766dbc49ca1f14a272e9e407dc12d8fffe` |
| `scripts/first-access-v1/FirstAccess.ps1` (unchanged dependency) | `c25a9a2df11a073fc941b14f4065988aa6aead9fc9f0422d8751c877d5ff65b4` |

## Limits and handoff

- Offline validation does not establish current Docker availability, address-space availability, actual daemon IPAM, real ACL/host provenance, fresh95 management health, or successful ownership issuance. Those remain fresh execution obligations. No subnet overlap bypass, alternate pool, automatic cleanup, adoption, retry or global network modification is authorized by this review.
- No desktop launcher/capsule execution, private application-token read, browser login, live VPN, deployment/release or native-method certification was performed. Desktop/viewer restrictions remain held independently.
- Read AGENTS, handoff, deployment/design directives, execution-approach validation and method-recovery receipt. Private pinned method source was not independently recovered in this narrow offline review. Substitute: explicit source tracing, adversarial controls and independently replayed pure tests. G00/native-method and integrated G17 holds remain; this verdict is not method or full-product acceptance.
- Selected bounded source/offline validation over a live replay because it is the requested prerequisite and preserves the live/desktop separation. Active time/provider cost not measured; no efficiency claim. Commit/remote-readback gates are not executed by this read-only reviewer.
- No repository source edits or global Git configuration changes. Git commands used a command-local safe-directory exception. Final repository status retained the original modified/untracked population. Only this review and fresh isolated synthetic test outputs were written.
- Next: producer verifies these exact hashes against the intended issuance bundle, preserves baseline/test receipts, and performs only the separately authorized fresh95 management issuance. Any changed source or mismatched artifact reopens affected review; live failures retain resources and evidence without adoption or cleanup.

## Additional static live-recipe review — HOLD before execution

Reviewed `docs/web-control-centre/evidence/owned-subnet-v1/live.ps1` and `live-pins.json` without executing either. This **recipe HOLD** is separate from, and does not revoke, `ACCEPT_SCOPED_OWNED_SUBNET` for the implementation above.

Reviewed recipe SHA-256: `46a1f1359f89a4a5d431bfc1aeaa2d9912f73ac8e0dc78c6b5f9e6d160fd6f67`.
Pins SHA-256: `0b1dee66c9ec6beb4980bf856d46ad1fc990a9f2f1fc7f47f6a3b363482e6d96`.
PowerShell AST parse: zero errors. The four listed source pins match the source reviewed above.

### Blocking findings

1. **Overlap scan uses an uninitialized core logging prerequisite.** Recipe lines 40–44 call `Invoke-NexusCheckedDocker` before `Invoke-NexusOwnedEntry`/`Invoke-NexusManagementCandidate`. Core `Invoke-NexusDocker` calls `Write-NexusCandidateEvent` (line 145); with no evidence sink, that function calls `$script:NexusEventBuffer.Add(...)` (line 102). Dot-sourcing only defines these functions: initialization occurs inside the later launch function (lines 359–360). A clean process therefore encounters a null event buffer after the first read-only Docker command and records HOLD rather than reaching the intended scan. An ambient buffer from another invocation must not be the prerequisite.
   - Repair the recipe's fresh-process initialization before its first wrapper call, using a fresh local event buffer and null evidence sink, or another explicitly bounded canonical read-only seam. Do not silently reuse an old private evidence sink. Put the explicit `DOCKER_HOST` refusal before this scan as well; current launch prerequisites refuse it only later. Preserve sanitized failure handling and private-only raw evidence.
2. **Protected-endpoint oracle follows redirects and does unnecessary body retrieval.** Recipe lines 74–83 use `WebClient.DownloadString`; its HTTP implementation follows redirects by default. Thus a redirect from the requested loopback endpoint to a different path, port or host returning 401 satisfies the current oracle. This both weakens proof of the exact `/api/configuration` boundary and permits an out-of-scope HTTP GET. `Proxy=$null` does not disable redirects.
   - Use an explicitly scoped HTTP request with redirects disabled, proxy disabled, no credentials/cookies/auth header, explicit finite connect/request and read/write timeouts, and GET to the exact validated authority URL plus `/api/configuration`. Require that response's own status to be 401; reject redirects. Inspect status without downloading the response body, close/dispose success and error responses, and do not log response bodies or raw exceptions. A finite default framework timeout is not a declared bounded qualification timeout or total-response-body bound.

### Other inspected boundaries

- Fixed fresh root creation is an attempt lock; existing-root failure precedes resource creation. Fixed exact95 image, subnet, port, instance/volume names and captured `$script:Lab` survive manager/core parameter imports.
- Overlap logic compares the requested IPv4 range against existing Docker IPAM, all nondefault IPv4 routes and IPv4 interface address/prefix ranges before mutation. IPv6 IPAM is excluded explicitly. This is a snapshot, not an address reservation or race-free allocation guarantee. Failed enumeration/conversion must remain HOLD.
- Fresh Launch passes explicit approval, canonical state target, explicit subnet and `NoBrowser`; it has no existing-manifest adoption input. Canonical launch prerequisites still validate context/server/image/name absence/port before mutation.
- Manager hash/host/MAC/consent checks and actual observation are reused, rather than replacing them with name-only checks. Stop is canonical, approved, browser-disabled, and requires exactly one state call plus stopped observation. No first-access helper, capsule creator, shortcut writer or token reader is loaded by this recipe.
- Public output contains allowlisted result facts rather than raw authority/key/token/HTTP bodies. The fixed unauthenticated GET contains no application authentication material; this is source-level inspection, not an OS-wide trace or proof of the running image's complete HTTP surface.
- Failure retains resources and issues no cleanup/adoption/retry. If failure occurs after launch but before Stop, management may remain running; that is explicitly a HOLD, not authorization to add automatic cleanup.
- Final source rehash is useful custody evidence, not protection against a malicious same-user administrator or concurrent source replacement during execution. The recipe and pin file themselves also need exact review-to-execution custody.

**Next decision:** repair the two recipe findings, preserve this original hash/finding, and obtain focused static re-review before the separately authorized fresh management attempt. No Docker/live/HTTP call was made by this reviewer. The producer's newly reported 71-test Python replay is producer evidence only, not an additional independent replay here.
