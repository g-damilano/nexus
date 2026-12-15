# Nexus redeploy /status 401 diagnosis — single-SSH read-only transaction (2026-12-15)

Constraint honored: exactly ONE SSH connection to `root@192.168.1.16` (StrictHostKeyChecking=yes,
BatchMode=yes), Python stdin script, no wrapper/retry. The script gathered read-only facts first and
would perform the single authorized `systemctl start` + bounded polling + exact unauthenticated
`http.client` probes ONLY if every candidate gate passed. The gate FAILED, so nothing was started,
no probe was sent, no state was touched. No repo source/config/auth changes were made.

## Gate result: STOP — service NOT started

| Check | Result |
|---|---|
| dpkg `nexus-server` | `install ok installed`, version `0.1.0+candidate.b0d809e652e3` |
| Releases on host | exactly one: `/opt/nexus/releases/d5afdd1087c8ace6a8661e2d35316bcfdb4cc3b65c72bd03bb493676d83c3987` |
| `installation.json` wheel_sha256 | `d5afdd1087c8ace6a8661e2d35316bcfdb4cc3b65c72bd03bb493676d83c3987` (prefix `d5af` PASS; full hash recovered) |
| `wheel_source_commit` | `decee4ac32bb4596bd26e1b6044e80218da3b03c` == local HEAD (PASS) |
| Wheel bytes vs manifest SHA | PASS |
| Installed site-packages vs wheel ZIP members | ALL 10 files PASS (server.py `ee3d5e23…`, bootstrap.py `9b28dc54…`, status_projection.py `5655e536…`, app.js `7feede70…`, index.html `c2206d4d…`, style.css `0a7ec838…`, tokens.css `f8e6d736…`, components.css `9544e5b5…`, icons.svg `926cfacd…`, nexus-mark.svg `ea2e79bd…`) |
| Installed site-packages vs local committed blobs (decee4ac, LF) | ALL 10 files PASS |
| Package identity prefix `e777` | **FAIL — not found.** `installation.json` has no `package_sha256`/identity field. Not resolvable from local repo either. |
| Backup op dir `op-1797355080117` | **NOT FOUND** under `/var/backups/nexus-replace-*` — no such roots exist on the host. Private backup manifest location unresolved; state-vs-backup boolean comparison not performed. |
| Service state | `inactive` / `dead`, MainPID 0 |
| State dir | `/var/lib/nexus-management` exists, owned UID 983 (PASS) |
| Drop-in | `/etc/systemd/system/nexus-management.service.d/lan-http-v1.conf` present |
| Port 8766 | free (PASS) |
| Port 8765 | listening (unrelated record, untouched) |
| systemd User/Group | `nexus-management` / `nexus-management` |
| ExecStart (sanitized) | exe `/opt/nexus/releases/d5af…/venv/bin/python`; args include `--state-dir /var/lib/nexus-management --port 8766 --insecure-lan-address 192.168.1.16 --insecure-lan-network 192.168.1.0/24` |

Because the `e777` package-identity check could not be satisfied, the in-script gate refused the
controlled start (conservative STOP per directive: "if anything is unsafe or code hashes mismatch ⇒
STOP, don't start"). The service remains inactive, exactly as before.

## Root-cause evidence (diagnosis only)

1. **The running entrypoint is NOT the installed package's bootstrap module.** The unit's ExecStart
   executes `/opt/nexus-management-candidates/3c87d3304954d40b014a8e41196bfb8624b844d0532f54c0a7582fbaa28a054f/launch.py`
   (candidate bundle dir `3c87d330…`, outside `/opt/nexus/releases/`). The installed site-packages
   hashes prove the *release wheel* matches commit `decee4ac`, but they do NOT prove what `launch.py`
   imports/runs. If the candidate bundle vendors its own `nexus` tree or an older `server.py`, the
   served code differs from the verified candidate — the leading root-cause hypothesis for a 401 on
   `/status` despite "healthy" installed code. The candidate dir contents and the `e777` identity were
   not inspected (single-connection budget consumed; `3c87…` ≠ `e777`, so the identity likely lives in
   a manifest inside that directory).

2. **The verified installed code makes `/status` public.** `src/nexus/management/server.py` (blob
   `ee3d5e23…`, identical to installed and wheel): the shared gate treats
   `request.path in {"/", "/health", "/status", "/api/login", "/api/auth"}` as public (line ~800) and
   `/status` GET/HEAD as `status_read` with no session load (line ~806); the 401
   `"Local login required."` is raised only when `not public and session is None` (line ~808-809).
   Pre-gate failures produce 400 (duplicate headers, query params) or 403 (Host/Origin mismatch) —
   never 401. So a wire 401 on `/status` is impossible with this code unless a proxy rewrites the
   request (e.g. stripping Host/query behavior) or a different server binary answers.

3. **Proxy/urllib angle:** local probe harnesses (`tests/linux_server_package_current_replay.py`,
   `scripts/server-install-v1/nexus-server-status`) use `http.client.HTTPConnection("127.0.0.1", …)`
   directly — no proxy, no redirect following. A 401 observed via a *browser or proxy* path
   (`Ctx.http_get` with implicit urllib proxy handling, or a LAN/reverse-proxy in front of 8766) could
   hit a different backend or an auth layer outside this code. The unit binds LAN
   (`--insecure-lan-address 192.168.1.16`, network `192.168.1.0/24`), so any intervening proxy on the
   LAN path is a plausible 401 source distinct from the app itself.

4. **Last-run record:** ExecStart journal shows `start_time=[2026-12-15 17:18:08] stop_time=[17:18:09]
   code=exited status=0` — the most recent run exited cleanly (consistent with a controlled stop, not a
   crash).

## Not done / requires separate authorization

- Inspecting `/opt/nexus-management-candidates/3c87d330…/launch.py` and its manifest (resolve `e777`,
  determine whether it vendors server code) — needs a second read-only SSH allowance.
- Locating the private backup op dir `op-1797355080117` (not under `/var/backups`).
- The controlled start + wire probes remain unexecuted; they should be re-run only after the
  launch.py identity question is resolved and `e777` is verified (or the gate criteria are amended
  by the coordinator).

Raw machine readback: `single-ssh-readback.json` (same directory). Probe script: `probe-script.py`.