# Production record v1 — service-packaging integration checkpoint

Recorded 2026-12-08 under [Industrial Agentic Production](../../INDUSTRIAL-AGENTIC-PRODUCTION.md)
(Stage 03 E — checkpoint reconcile). Source: actual subagent execution, session
`ses_daa71f811ffdTZ4dqK2nzGt0Ke` ("Service packaging integration spine"), status
COMPLETED. The report below is persisted verbatim as a checkpoint artifact; its
line-number claims are the subagent's observations pending orchestrator
reconciliation against current source, not accepted fact.

Four sibling spines dispatched in the same group
(service control, next-slice scoping, qualification, runtime adapter) returned
model-availability errors ("This model is not ready") and produced no artifacts;
per Stage 03 H their capacity is reduced until eligible work and healthy
specialist models are confirmed.

---

## Service Packaging Integration Gap Report

### Evidence base

- `src/nexus/management/service_packaging.py` — 326 lines, fully read.
- `src/nexus/management/server.py` — imports (L19–31), route table (L889–921), handler signatures.
- `src/nexus/management/configuration.py` — revision APIs (L46, L164–170, L232–236, L282–287, L337–351, L403–417, L419–437).
- `src/nexus/management/bootstrap.py` — 331 lines, fully read (BootstrapState L152–162, prepare_state L183, main L257).
- `src/nexus/management/service_assets/` — 6 files confirmed present, matching `ASSET_NAMES` (L26–30).
- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` — ND-01–09 table (L108–116), packaging requirements (L27, L31, L39, L337, L344, L351, L145).
- `container_transport.py` and `service_control.py` — grep confirmed zero packaging references.

---

### 1. HTTP wiring gap (server.py)

`server.py` imports (L19–31) wire `bootstrap`, `admin_auth`, `accounts`, `configuration`, `profile_library`, `service_control`, `diagnostics`, `diagnostic_history`, `history_recovery`, `events`, and `provider_setup`. **`service_packaging` is absent** — consistent with the earlier grep confirming it is imported nowhere in `src/`.

The route table (L889–921) registers `/api/inventory`, `/api/configuration`, `/api/service-control`, `/api/services`, `/api/history/*`, etc. **No packaging routes exist**: there is no `/api/releases`, `/api/release-selection`, `/api/release-verify`, or `/api/package` endpoint. The `Management` class constructor (L52) takes `BootstrapState`, `port`, `control_factory`, `runtime_log_source` — no packaging manager or workspace field.

**Result:** candidate artifacts are offline-only. The control plane cannot stage, select, or verify releases through HTTP.

---

### 2. Bootstrap/deployment integration gap (bootstrap.py)

`BootstrapState` (L152–162) defines `identity_path`, `key_path`, `token_path`, `auth_path`, `config_path`, `profiles_path`. **No packaging workspace field.** `prepare_state` (L183) initializes the management state directory but has no candidate workspace. `main` (L257–327) CLI accepts `--container-gateway`, `--recreate-from`, `--insecure-lan-*` — **no packaging/release options**.

`container_transport.py` (L292 in bootstrap main) and `service_control.py` have zero packaging references. The deployment spec (L145) explicitly notes: *"no Compose manifest, graphical installer, platform service packaging or release workflow was identified in that tree."*

---

### 3. Configuration revision management mismatch

This is the sharpest integration gap. Two **disjoint revision systems** exist:

| | `configuration.py` | `service_packaging.py` |
|---|---|---|
| Revision type | String (content hash, `_revision` L46) | Integer (`revision` L292, `expected_revision` L302) |
| CAS mechanism | `_check_revision` (L232), `_replace` (L236), `_transact` (L282) | `instance_lock` (L304) + `os.replace` (L317) |
| Applied tracking | `desired_revision` / `applied_revision` (L164–166) | `applied=False` constant (L235, L294) |
| Rollback | `rollback` (L419) with rollback token | `previous` field in selection (L311–312) |

Packaging's integer `expected_revision` (L302–307) **does not interoperate** with ConfigurationStore's string revision. There is no shared lifecycle contract linking desired/applied/observed revisions, which the deployment spec (L39) requires: *"Store desired/applied/observed revisions separately, show last verified time and unknown/degraded conditions."*

Manifest fields (L234–238) carry `applied=False` but no operation transitions applied state. `selection` (L284–296) and `select_release` (L299–326) likewise never set `applied=True`.

---

### 4. Deployment specification compliance gaps

Checked against the spec (L27, L31, L39, L108–116, L337, L344, L351):

| Requirement | Spec line | Gap |
|---|---|---|
| Non-mutating preflight | L27, ND-02 (L109) | `verify_release` (L246) verifies a staged release but no preflight compares environment/existing install before apply |
| Idempotent retry | L27, ND-03 (L110) | `stage_release` (L218) has partial idempotency (L227–231 returns existing if directory exists) but checks only `source_commit` (L229), not full artifact integrity |
| Backup/rollback/recovery/data-preserving uninstall | L27, L337, L351 | `select_release` changes pointer only (L311–312); no host-state rollback, no uninstall, no backup before migration |
| Platform/arch + dependency lock/digest in manifest | L337 | Manifest (L234–238) has `version`, `release`, `source_commit`, `protocol_version`, `custody_schema`, `applied`, `files`, `install_map`, `install_directories`, `wheel_filename` — **no platform/arch field, no dependency lock/digest** |
| Reproducible release artifacts | L344 | `_wheel` (L129–216) validates a wheel but **nothing builds** `nexus_router-<version>-py3-none-any.whl` from source |
| Native systemd adapter | ND-06 (L113) | `install_map` (L71) declares `/usr/lib/systemd/system/` paths but no native install operation; docstring (L1–6) confirms "NOT a host installer" |
| Local Docker adapter / Compose | ND-03 (L110), L145 | No Compose manifest generation, no Docker adapter |
| Login-free status integration | ND-08 (L115) | `render_assets` (L64) renders `nexus-probe.service`/`nexus-probe.socket` but no status endpoint wiring |

---

### 5. Missing operations (specific list)

`service_packaging.py` provides 9 functions. The following operations are **absent**:

1. **`build_wheel`** — produces the `nexus_router-<version>-py3-none-any.whl` artifact. `_wheel` (L129) only validates an existing wheel.
2. **`preflight`** — non-mutating environment inspection (existing install, port collision, protected dependencies) per deploy spec L27 / ND-02.
3. **`apply_install`** — actual host install per `install_map` (L71) and `install_directories` (L89): systemd enable/reload, sysusers.d, `/opt/nexus/releases/` writes. Currently declarative-only.
4. **`rollback_release`** — host-state rollback with data preservation. `select_release` (L299) changes pointer only; no host rollback.
5. **`uninstall`** — data-preserving uninstall per spec L27 / L351.
6. **`backup`** — safe backup before migration per spec L337.
7. **Platform/arch + dependency lock fields** — manifest schema extension (L234–238) and `verify_release` schema check (L253–265).
8. **Revision interoperability** — shared lifecycle contract between packaging integer revision and configuration string revision (spec L39).
9. **HTTP routes** — packaging endpoints in `server.py` (currently zero wiring, L889–921).
10. **Docker adapter / Compose manifest** — ND-03 / L145.
11. **Native systemd adapter** — ND-06 / L113.
12. **Status/health integration** — ND-08 / L115; probe assets rendered but no status endpoint.

---

### 6. Bounded development slices

Per AGENTS.md ("execute the next bounded development slice"), the following bounded slices close the gaps without broad redesign:

**Slice 1 — HTTP wiring (bounded, preserves "not a host installer" invariant):**
Add `service_packaging` import to `server.py` (alongside L19–31 imports). Register routes `/api/releases` (GET/POST), `/api/release-selection` (POST with `expected_revision` CAS), `/api/release-verify` (GET). Wire a `PackagingManager` into the `Management` constructor (L52). No host install — candidate staging/selection/verification only. This closes the wiring gap while preserving the docstring invariant (L1–6).

**Slice 2 — Manifest schema extension (bounded):**
Add `platform_arch` and `dependency_lock` fields to manifest (L234–238) and extend `verify_release` schema check (L253–265). This closes the deploy spec L337 manifest requirement. Bounded: schema fields only, no install operation.

**Slice 3 — Revision interoperability contract (bounded):**
Define a shared lifecycle contract mapping packaging integer revision ↔ configuration string revision (spec L39). This is a contract definition, not a runtime change. Bounded: schema/contract definition only.

**Slice 4 — Preflight operation (bounded):**
Add a non-mutating `preflight` operation (ND-02, spec L27) that inspects existing install, port collision, and protected dependencies without mutation. Bounded: read-only inspection, no apply.

Each slice commits source/tests/receipt on the feature branch, verifies exact remote readback, and updates the default-branch documentation index only (per AGENTS.md step 5). No live deployment, release, or merge without separate authority (spec L171–172, L355).

---

### Summary

The core gap is that `service_packaging.py` is a **complete offline candidate artifact engine** (stage, verify, select) but has **zero integration** with the server HTTP control plane, bootstrap state, configuration revision management, or deployment adapters. The two revision systems (string vs integer) are disjoint. The manifest lacks platform/arch and dependency lock fields required by the deployment spec. And the spec's ND-03/ND-06/ND-09 require host install adapters (Docker, native systemd), rollback, backup, and data-preserving uninstall that are entirely absent. The four bounded slices above close the wiring and schema gaps without violating the "not a host installer" invariant or requiring separate deployment authority.
