# LOCAL-DOCKER preview bring-up receipt (2026-12-20)

Bounded slice: minimal restart bring-up of the owner-authorized local Docker
preview (`nexus-preview`) with HTTP health/status probes and post-state
capture. **Restart only — no rebuild, no recreate, no volume operations, no
image change.** This is NOT an H14 closure claim and closes no HOLD gate
(owner directive, CURRENT-STATUS 2026-12-10 scope revision, lines 1599–1621:
the preview is explicitly not an H14 closure claim and no HOLD gate closes by
inference from it).

## HEAD

- Start: `cd3301a55d0a1120b4fe1cc59b11b6865e2ea47e` (count-120,
  feature/web-control-centre-v01).
- This lane performed no commits; the orchestrator commits the receipt and the
  docs increment. Stash verified untouched.

## Action executed

- `docker start nexus-preview` — minimal restart only. No image rebuild (the
  ND-03 image-level gate is held), no container recreate, no volume operation.

## Result: PASS

Evidence: `H:\NexusQualification\local-docker-preview\preview-bringup-20261220\`
(7 files, 01-start … 07-post-state), all read back and verified by the
orchestrator.

1. Container Up: `nexus-preview  Up  About a minute  127.0.0.1:8765->8766/tcp`
   (01-start.txt).
2. `/health` → HTTP 200 `{"management": "available"}` on the first poll
   (<2 s after start; 02-health-poll.txt poll at 02:11:25, 03-health.txt).
3. Clean boot (06-logs.txt): banner 2026-12-20T01:11:24Z — "Container listener
   ready; requires host publication 127.0.0.1:8765:8766. One-time login token
   file: /var/lib/nexus/bootstrap-token. Token values are never printed. …
   No VPN is started." Zero errors in this boot.
4. `/status` and `/api/status` → HTTP 401 `Local login required.`
   (04-status.txt, 05-api-status.txt) — login-gated on this preview image.
5. Post-state (07-post-state.txt): both `nexus-audit-*` lanes untouched
   (`nexus-audit-password-first-20261213` 18766 and
   `nexus-audit-945d80bc-manual` 18765, Up 6 days); repo HEAD `cd3301a5…`.

## Disclosures

- **Stale image.** The preview runs `nexus-management:development`
  `c5796335857b` (built 2026-12-10), which predates Slice A and the current
  HEAD. The ND-03 image-level build/run gate is held, so no rebuild from HEAD
  was performed; bring-up was restart-only. Image rebuild qualification
  remains a separate bounded slice pending authorization.
- **`/status` 401 vs the deployment spec.** The login-free sanitized status
  page (DEPLOYMENT-SPECIFICATION.md §0.6) is a DIRECT-SERVER requirement; the
  live host (rebuilt 2026-12-20 from HEAD) serves `/status` publicly. The
  preview's 401 predates the v10-public-status work and is hypothesized to
  reflect the stale image rather than a product regression. This correlation
  must be confirmed against actual image/source state before any D02/H10/H11
  replay is scoped against this preview.
- **Pre-existing log history.** 06-logs.txt contains 2026-12-11 `VPNRegistry
  WARNING | Region defined for port has no matching endpoints` lines from a
  prior session, not from this boot.
- **Evidence wrinkle.** 01-start.txt was rewritten once after an initial
  UTF-16 capture omitted the `docker start` command line; the final file
  records the command verbatim.
- **Historical repo state.** 07-post-state.txt records
  ` M docs/web-control-centre/CURRENT-STATUS.md` — the repo state at evidence
  capture time, during removal of an accidentally committed duplicate
  count-121 entry. Preserved verbatim as historical evidence; HEAD is
  `cd3301a5` (count-120) both before and after that removal.

## Scope boundaries

- No source, test, image, compose, volume, or container configuration change.
- No rebuild/recreate; no other container touched; no remote calls; no push.
- No closure claim: D02/H4/H10/H11/H14/H17 replays are subsequent bounded
  slices; nothing here qualifies them.