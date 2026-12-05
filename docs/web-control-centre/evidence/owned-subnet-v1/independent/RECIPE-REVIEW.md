# Independent fresh95 recipe re-review

**Verdict: ACCEPT_SCOPED_FRESH95_RECIPE**

Date: 2026-12-05. Static review only; no recipe, Docker, network, HTTP, desktop, token or live ownership execution. This supersedes the recipe HOLD in `REVIEW.md` for the exact repaired bytes below; original findings/evidence remain preserved. Implementation acceptance remains unchanged.

## Reviewed identities

Repository: `G:/NexusQualification/integrate-ux-docker-v1`.

- `docs/web-control-centre/evidence/owned-subnet-v1/live.ps1`
  - SHA-256: `9f48d6ce64db5147213631b0adf59f4d11a473c29b71519d42e0de692b4f728c`
- `docs/web-control-centre/evidence/owned-subnet-v1/live-pins.json`
  - SHA-256: `0b1dee66c9ec6beb4980bf856d46ad1fc990a9f2f1fc7f47f6a3b363482e6d96`

PowerShell AST parse: **zero errors**. All four pin values independently compared equal to current production working-tree bytes:

| Path | SHA-256 |
|---|---|
| `scripts/Start-NexusManagementCandidate.ps1` | `44a3c688ed8e65b49fa6fb3a66a3cccdc8f4a6bcbacf11ed22e3f044392c404d` |
| `scripts/Start-NexusComposeCandidate.ps1` | `dc7de5579f6a1f0ca666283affd9340a8fba8ab0cc9d8192dc793c568eee1e14` |
| `scripts/Manage-NexusManagementCandidate.ps1` | `711b6937a63a37ac46e719006e94dffb2054d68384842b01ec26a67b300ed72f` |
| `scripts/first-access-v1/New-FirstAccessCandidate.ps1` | `ec9fc86bf76ef86f748ffd14f226a1ba2b6926dae0e0baf0e7918b1cf893c0ec` |

## Finding closure

1. **Fresh-process event logging prerequisite: closed statically.** Lines 19–20 set the evidence sink to null and initialize a fresh `Collections.Generic.List[object]` immediately after manager import, before the first overlap-scan Docker call. The scan no longer relies on an ambient buffer or old private evidence sink. Canonical launch subsequently initializes its own buffer.
2. **HTTP redirect/oracle boundary: closed statically.** Lines 76–86 use a new HTTP request to the canonical authority's validated loopback URL plus `/api/configuration`, with proxy disabled, automatic redirects disabled, GET, and explicit 5000 ms request/read-write timeouts. No credentials, cookies or authorization headers are assigned. `GetResponse` does not download the response body. Only the requested endpoint's HTTP 401 exception response satisfies the oracle; successful responses and redirects cannot produce acceptance. Successful and accepted-401 responses are closed.

Nonblocking resource-hygiene note: a non-401 exception response is not explicitly closed before the recipe throws HOLD. This is a failed single-attempt path, not a redirect, authentication leak or acceptance bypass; closing it in a future cleanup of the request logic would be preferable. No automatic resource cleanup/retry should be added.

## Request, authority and guard boundaries

- Request remains captured independently of dot-source parameter defaults. Explicit approval is required. Fixed scope: fresh root `G:/NexusQualification/owned-subnet-v1/live`, image `sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14`, subnet `10.254.253.48/28`, port `18907`, instance `nexus-owned-subnet95-v1`, volume `nexus-owned-subnet95-v1-state`.
- Fresh root creation remains the single-attempt lock. Docker IPAM, nondefault IPv4 host routes and IPv4 address/prefix overlap checks precede resource creation. Enumeration/parsing/overlap failure stays HOLD. This is not a subnet reservation or protection from concurrent allocation.
- Docker calls retain the canonical fixed executable and `--context desktop-linux`. The explicit `DOCKER_HOST` refusal remains in canonical launch prerequisites, before resource mutation; the earlier read-only scan does not itself perform that refusal. Fixed explicit context prevents that scan from silently selecting the environment's host override. No production guard was weakened.
- Canonical Launch still enforces image/context/server/name-absence/port/storage prerequisites and fresh resource creation, with explicit subnet and `NoBrowser`. Ownership signing, authenticated source/host/consent readback and actual-network observation are reused unchanged.
- Protected GET has no application-auth material, no response-body logging and no source/authority/key disclosure in the public result. This is source-grounded scope, not an OS-wide trace or proof of every endpoint in the running image.
- Canonical approved, browser-disabled Stop must report exactly one state call and stopped observation. Final authority read, observation and source rehash remain required before PASS.
- No FirstAccess helper, capsule creation, shortcut/desktop execution, application-token reader, login, VPN, adoption, deletion, global pool change or rebuild is introduced. Failures remain HOLD without automatic retry or cleanup; post-launch failure may retain running management.

## Qualification ceiling and next action

This accepts only the repaired, source-pinned recipe for the separately user-authorized single fresh management qualification attempt. It is not an execution result or new authorization. Preserve exact recipe/pin/source custody before starting; changed bytes reopen affected review.

Actual daemon/IPAM/host conditions, successful fresh ownership issuance, protected 401 and final stopped state remain unproven until execution. Desktop/viewer, token/login, live VPN, ordinary installation, native-method/G00 and integrated G17 holds remain separate.

No repeated tests were necessary for this recipe-only static repair. Independent implementation evidence remains 41 owned controls and **35** Compose controls, not 18; producer-reported Python/legacy controls are not recounted as independent replay. No source edits, deployment or runtime attempt was made by this reviewer.
