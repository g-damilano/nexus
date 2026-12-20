# LOCAL-DOCKER preview rebuild receipt (2026-12-20)

Bounded slice: rebuild of the owner-authorized local Docker preview image from
HEAD and container replacement on the `nexus-preview` lane, per the accepted
reconstruction plan (`preview-rebuild-plan-20261220\05-reconstruction-proposal.txt`,
sections (a)-(d)). Owner-authorized image-level `docker build/run` qualification
on this host (remaining-slice-ledger-20261209.md line 79, H14 lane). Local-only;
NOT an H14 closure claim; closes no HOLD gate.

## HEAD and grounding

- HEAD at build: `29f0a5b8ad3d9e42793ab1dc69648d2df618d2a1` (count-121).
  ND-08 commit `14792366` verified an ancestor either way.
- Preflight gates: `src/nexus`, `pyproject.toml`, `README.md` git-clean
  (porcelain EMPTY); stale tag and rename target names free; `nexus-state`
  volume present. Build from the current working tree at repo root — the
  Dockerfile COPYs only those three clean paths, so image content equals HEAD.

## Actions executed

1. Old image preserved: `docker tag nexus-management:development
   nexus-management:preview-stale-c5796335857b` — `sha256:c5796335857b...`
   Created 2026-12-10T10:15:43Z.
2. Build: `docker build -f docker/management.Dockerfile -t
   nexus-management:development .` from repo root — exit 0; new image
   `sha256:96c9be8c56215fcb835ae954873a4dd971e6b8b01af11094e6d38bf250d7823e`
   Created 2026-12-20T01:27:57Z.
3. Container replacement: `docker stop nexus-preview`; `docker rename
   nexus-preview nexus-preview-stale-20261220`; port 8765 released; then the
   exact reconstructed run line — `docker run -d --name nexus-preview --user
   10001:10001 --read-only --cap-drop=ALL --security-opt
   no-new-privileges:true --tmpfs /tmp:rw,noexec,nosuid,size=32m -p
   127.0.0.1:8765:8766 -v nexus-state:/var/lib/nexus --restart=no
   nexus-management:development --container-gateway` — new container
   `fc777e240479...`, Up, `127.0.0.1:8765->8766/tcp` (loopback-only).

## Result: PASS

Evidence: `H:\NexusQualification\local-docker-preview\preview-rebuild-exec-20261220\`
(9 files, 00-readme … 08-post-state), all read back and verified by the
orchestrator.

1. `/health` → HTTP 200 `{"management": "available"}` on the first poll.
2. `/status` → HTTP 200 **PUBLIC login-free** with the sanitized
   `nexus.status-projection/2` body (honest "unknown" component states, all
   qualification flags false, no secret content) — THE discriminator that the
   rebuild landed; the stale image gave 401. Source-grounded:
   `server.py:1004-1022` serves `project_public_status` memory-only with
   HTML/JSON content negotiation.
3. `/api/status` → HTTP 401 (authenticated by design); `/api/runtime-logs` →
   HTTP 401.
4. Boot log (06-logs.txt): readiness banner "Container listener ready; requires
   host publication 127.0.0.1:8765:8766." present; first-setup-not-asserted
   line present; zero error/traceback/exception/fatal matches.
5. Parity re-inspect (07-parity-inspect.txt): all protected fields MATCH —
   Cmd `["--container-gateway"]`, Entrypoint, User 10001:10001, ReadonlyRootfs,
   CapDrop ALL, no-new-privileges, tmpfs, PortBindings 127.0.0.1:8765, Binds
   `nexus-state:/var/lib/nexus`, RestartPolicy no, bridge, WorkingDir, Env.
   Deviations limited to Id/Created, image pin (the rebuild itself), compose
   labels absent (cosmetic — recorded), and Dns `[]`-vs-`null` representation.
6. Old artifacts intact (08-post-state.txt): `nexus-preview-stale-20261220`
   (`4e3fe5827e9c`) Exited (0) preserved; stale image tag present; audit lanes
   `nexus-audit-password-first-20261213` (18766) and `nexus-audit-945d80bc-manual`
   (18765) still Up 6 days, untouched; `nexus-state` volume CreatedAt unchanged
   (read-inspect only).

## Correlations recorded

- **Stale-image/401 correlation CONFIRMED** (no longer hypothesis): old image
  `c5796335857b` Created 2026-12-10T10:15:43Z strictly predates ND-08 commit
  `14792366` (2026-12-11T06:07:29+01:00, verified ancestor of HEAD). The
  bring-up `/status` 401 was pre-ND-08 behavior; only `/status` is public by
  design (`server.py:903-910`), and the rebuilt image serves it publicly.
- **ND-03/H14 lane reconciliation:** ledger line 79 assigns image-level
  `docker build/run` qualification to the H14 lane as owner-authorized on this
  host; the count-121 "pending ND-03 image-gate authorization" note conflated
  the ND-03 installer lane with this H14 image lane. The rebuild proceeded
  under the H14 lane; ND-03 installer-lane holds remain.
- **Compose-labels cosmetic deviation:** the sanctioned compose cannot reproduce
  the running container (wrong project-prefixed volume `docker_nexus-state`,
  different container name, `unless-stopped` restart), so the reconstruction
  used the exact `docker run` line; the new container therefore lacks compose
  labels. Recorded as cosmetic.
- **Rename-not-remove rationale:** the old container was renamed, not removed,
  for one-command rollback (`docker start nexus-preview-stale-20261220`).
  Rollback plan (e) was NOT executed — no failure.

## Scope boundaries

- No volume create/remove; no other container touched; no repo edits by the
  worker; no remote calls; no git mutations by the worker.
- Not an H14 closure claim; no HOLD gate closed by inference. D02 log-source
  seam probe (H11) and H4/H10/H14/H17 partial replays are subsequent bounded
  slices, now meaningful against current-HEAD bytes.