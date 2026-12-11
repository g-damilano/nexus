# Receipt — H14 image-level qualification record + D02 log-source probe (lane L47 completed by L47c, VALIDATE)

Date: 2026-12-11.
Branch: `feature/web-control-centre-v01`.
HEAD pin at L47c lane start (verified with `git rev-parse HEAD`): `f5ddc4f784544bcc1c8a5b7d12d97abb83ac98b2`.
Note: the dispatch prompt's HEAD sentence was garbled; this pin was established independently at lane start and is the operative one.

## Lane-interruption context

- **L47** (VALIDATE, dispatched 2026-12-10) was **cancelled mid-flight** by a session interruption. It left 7 evidence files in `docs/web-control-centre/evidence/h14-image-qualification-l47-20261210/` but wrote **no receipt**.
- **L47c** (this lane) **completed** L47's scope: assessed all 7 evidence files for completeness, independently verified the cleanup claim, re-ran only probes whose evidence was missing or truncated (**none were**), and wrote this receipt.
- L47 executed at git pin `62b8b9fbfc785438cd3b8659d434108c813ffab1` (recorded in evidence file 01). That pin is a verified ancestor of the current HEAD; 5 docs-only commits landed between (`git merge-base --is-ancestor` exit 0). No source/test changes intervened, so the runtime-behavior evidence remains applicable to the current tree; the image itself was built 2026-12-10 and was not rebuilt by either lane.
- Orchestrator is sole committer: **no commits, no pushes** by L47c. Register/status/ledger/`src/`/`nexus/`/`tests/` untouched.

## Evidence completeness assessment

All 7 files read in full. **None are truncated or corrupted.** The `[truncated]` markers in files 03/04 are the probe's intentional body-prefix elisions (design), not damage. One ambiguity: file 06's `nexus-l46-case1` section header has empty output; whether the command produced empty output or the section was cut is not determinable from the file. L47c independently confirmed **no `nexus-l46-*` resources exist now**, so the outcome either way is consistent with "stopped/absent, not touched". Because evidence is complete, **no probes were re-run**; L47c created zero docker resources (port 18769 reserved, never bound).

## What each evidence file proves (observed)

| File | Proves |
|---|---|
| `01-precheck-host-state.txt` | Pre-run host state at pin `62b8b9fb`: preview running (`4e3fe5827e9c`, 127.0.0.1:8765), no pre-existing `nexus-l47` volume, port 18766 free, and full image record for `sha256:c5796335857b5c7a…` (entrypoint `nexus-management --container-gateway`, USER 10001:10001, `NEXUS_STATE_DIR=/var/lib/nexus`, created 2026-12-10T10:15:43Z). |
| `02-isolated-run.txt` | Isolated container `nexus-l47-preview` started from the qualified image with hardening (`--read-only`, `--cap-drop ALL`, `no-new-privileges`, non-root 10001:10001, tmpfs /tmp, loopback publication 18766→8766); container ran, app logged readiness without printing token values, inspect confirms `STATUS=running RESTARTS=0`. |
| `03-isolated-probe.txt` | Unauthenticated HTTP surface of the isolated container: pass 1 (default Host) → 403 "Use the configured management address." on all 7 paths (Host pinning active); pass 2 (declared `Host: 127.0.0.1:8765`) → `/` 200, `/health` 200, `/api/auth` 200 bootstrap mode, session-gated APIs 401, POST without CSRF 401, static assets (`components.css`, `style.css`, `app.js`, `nexus-mark.svg`, `icons.svg`) all 200. |
| `04-d02-preview-probe.txt` | D02 probe against the **preview** (read-only, unauthenticated, no session login — H11 hold respected): same surface behavior; **finding: the login-free surface exposes no log endpoints** — `/api/runtime-logs`, `/api/runtime-logs/export`, `/api/events` all 401. Full D02 log-source qualification requires an authenticated session and remains behind the H11 hold. |
| `05-run-runtime-execution.txt` | In-container `run-runtime.sh` scoped execution: guard-failure demo (no config → message + exit 1); scoped dry-run execution (runtime started, ProxyListener/controller lifecycle, clean shutdown sequence, `EXIT=130` via KeyboardInterrupt from the scoped harness stop); log files produced (`nexus_info.log`/`nexus_debug.log`, hashed); fidelity issue (PowerShell stdin re-encoding, 678 vs 676 bytes) **resolved** by byte-exact base64 transfer (container SHA = host SHA `17786ceb…`, 676 bytes) and a byte-exact re-run reproducing the same lifecycle. |
| `06-cleanup-and-continuity.txt` | Cleanup claim: `nexus-l47-preview` removed, volume `nexus-l47-state` removed, no remaining `nexus-l47` resources, port 18766 free, preview continuity re-checked (baseline ID/started/restarts unchanged). |
| `scoped-runtime-config.json` | The exact dry-run config used (`dry_run: true`, single scoped port_map entry) — no real routing config was used. |

## L47c independent verification (observed, evidence file 07)

- `docker ps -a --filter name=nexus-l47` → **empty**; `docker volume ls --filter name=nexus-l47` → **empty**. Cleanup claim of file 06 **verified**.
- `docker ps -a --filter name=nexus-l47c` → empty (L47c created nothing); ports 18766 and 18769 free.
- Qualified image `nexus-management:development c5796335857b` retained (short ID matches file 01's full sha256 prefix). No rebuild.
- Preview continuity: `nexus-preview` ID `4e3fe5827e9c` unchanged, `Up 14 hours`, restarts 0; read-only `GET /health` → 200 `{"management": "available"}` at 2026-12-11T00:39:49Z. Preview untouched beyond this GET.
- Repo `docker/run-runtime.sh` still 676 bytes, SHA `17786ceb…` — matches file 05's host hash.

## Scope-item dispositions

| # | Scope item | Disposition | Basis |
|---|---|---|---|
| 1 | Image identity/provenance record (qualified image `c5796335857b`) | **PASS (observed)** | File 01 full image record; image still present, ID unchanged |
| 2 | Isolated hardened run of the qualified image (non-root, read-only rootfs, caps dropped, loopback-only) | **PASS (observed)** | File 02 run + inspect; no restarts |
| 3 | Unauthenticated HTTP surface behavior in isolation (Host pinning, bootstrap/auth split, asset serving, CSRF rejection) | **PASS (observed)** | File 03 both passes + asset samples |
| 4 | In-container `run-runtime.sh` inspection/execution where safe (guard, scoped dry-run, byte-exact transfer, log production) | **PASS (observed, scoped)** | File 05; dry-run only, no NET_ADMIN/VPN; see exit-code caveat below |
| 5 | Image **build** qualification (docker build of a new image) | **NOT_RUN** | Out of dispatch scope: no rebuild; existing qualified image only. Build-side qualification (reproducibility, provenance binding to a source commit) is not established by this lane |
| 6 | D02 log-source probe vs preview (unauthenticated, read-only) | **PASS (observed, probe complete)** | File 04; finding recorded: no log endpoints on login-free surface, all session-gated |
| 7 | D02 full log-source qualification (authenticated bounded redacted logs/filter/export) | **NOT_RUN (HOLD — H11)** | Requires session login; H11 hold respected; register D02 remains HOLD, untouched |

## Observed vs inferred (discipline)

**Observed:** everything in files 01–07 and the L47c re-check above.

**Inferred / not established (honest notes):**
- `EXIT=130` (KeyboardInterrupt) in file 05 is attributed to the scoped harness stopping the runtime; the graceful shutdown log lines (`Controller shutdown complete`, `Nexus runtime stopped`) precede it. That the harness *intended* this stop and that 130 is the expected harness-stop code is **inferred** — the evidence does not state an expected exit code, and the traceback surfaces as unhandled. Whether a production stop path exits 0 is not established here.
- The Host-pinning root cause note in file 03 ("gateway does not rewrite Host, per container_transport.py") is a source-reading claim recorded by L47; the 403/200 behavior itself is observed.
- The image was **not** bound by hash to a specific source commit in this evidence; correspondence between image content and the current tree is assumed from the era (built 2026-12-10, evidence pin `62b8b9fb`), not proven.
- That an authenticated session would expose the log endpoints is **not observed** (no login performed); only the 401 gating is observed.
- File 06's empty `nexus-l46-case1` section: outcome ambiguity noted above; current absence independently confirmed.

## What remains gated for H14 closure (no overclaim)

This receipt is a **local run-surface qualification record only**. It does **not** close H14:
- Build-side qualification (reproducible build, provenance binding image→commit) was not performed (item 5 NOT_RUN).
- Native/Linux-host execution of the image was not attempted (Windows + Docker Desktop host only).
- Real (non-dry-run) runtime configuration, VPN operation, and NET_ADMIN behavior were not exercised.
- Human-owner acceptance and register/ledger integration remain with the orchestrator; register files were not modified and **no H14 closure is claimed in the register**. Per ledger §2a and CURRENT-STATUS (2026-12-10), the preview and local lanes are explicitly not H14 closure claims, and no HOLD gate closes by inference.
- D02: the probe is complete, but register D02 stays **HOLD** — full authenticated bounded redacted log/filter/export delivery, assistive/keyboard/zoom and independent final qualification remain unmet (register `current_disposition`, unchanged).

## NOT_RUN list (honest)

- Image build qualification / rebuild (out of scope; existing image only).
- Authenticated-session log probes (H11 hold; no login against preview or isolated container).
- Real routing config execution; VPN startup; NET_ADMIN-dependent paths.
- Runtime exit-code semantics for a production stop (only harness-stop 130 observed).
- Host-pinning behavior under non-loopback/production publication topologies.
- `nexus-l46-case1` state at L47 time (06 section empty; current absence verified instead).

## Credential-scan status

Credential-pattern scan (password/secret/bearer/api-key assignments, JWT-shaped and long-base64 strings) over the evidence directory: **no credential literals found**. All long-string hits are container IDs, git/image SHA256 hashes, and a hexdump of the `run-runtime.sh` script source. The bootstrap token is referenced only as a file path (`/var/lib/nexus/bootstrap-token`); its value was never printed by the app or by any probe, and none was persisted into these artifacts. This receipt and file 07 contain no credential literals.

## Cleanup verification

Verified independently by L47c at 2026-12-11T02:01:59+01:00 (evidence file 07): no `nexus-l47-*` containers (including exited) or volumes; no `nexus-l47c-*` resources (none created); ports 18766/18769 free; qualified image retained; preview unchanged and healthy.

## Boundary confirmation

Writes limited exactly to: this receipt (`docs/web-control-centre/h14-image-qualification-l47-receipt-20261211.md`) and the append-only evidence file `07-l47c-verification-recheck.txt` in the existing evidence directory. Files 01–06 and `scoped-runtime-config.json` were not modified. No edits to `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, ledger files, `src/`, `nexus/`, or `tests/`. No commits, no pushes, no docker resource creation, preview touched only via one read-only GET.
