# Recoverable development index

Owner repository: `g-damilano/nexus`. Runtime owner branch:
`feature/web-control-centre-v01`. Main receives documentation index changes
only. Never infer deployment or release from remote source custody.

Read [AGENTS](../../AGENTS.md), [goal](OPENCODE-GOAL.txt),
[handoff](OPENCODE-HANDOFF.md), [deployment specification](DEPLOYMENT-SPECIFICATION.md)
and [method authority](method-authority-recovery.md).

| Component / semantic owner | Exact source checkpoint and packaged path | Interface, replay and qualification |
| --- | --- | --- |
| Service endpoint boundary / existing runtime and controllers | `c7ef2f7403f4618550dab9db5db4ac8bac0f7e0e`; `src/nexus/runtime.py`, `proxy/`, `controllers/connection_controller.py`, `runtime_config.py` | Optional saved service membership; all engine candidate paths scoped. [Round 03](round-03-service-routing.md), [offline replay](evidence/baseline-20261202/round03-final-regression.log). 227 passed, one baseline Windows failure, three skipped, four deselected. Explicit CONNECT held/fails closed; shared lifecycle not qualified. |
| Static qualification / inventory service | `f37f5c3ae23f0f4ab4aca7fbcee753b2a31c5626`; `src/nexus/utilities/profile_inventory.py`, blob `eb68589c6c4562c58255922498387a5c55afc2f1` | `ProfileInventory`; SHA-256 `2ea3620134ecc17da28a192a8413cab45255f935cf6eeff22f391632a1581f9b`. [Round 04](round-04-static-inventory.md), 101 passing offline tests. Static only; live connectivity always unverified. |
| Desired configuration / canonical management editor | `42f69f369cc571b22401e462b7bab4324bcef03b`; `src/nexus/management/configuration.py`, blob `9a4ce9f1a6a4ce7ab03c835ce867a29929fbecc0` | `ConfigurationStore`; SHA-256 `ebcd5f9b8132f8698ab75c344dbdb30f1ebc022ec8f68de1376cd8ec3bc0d973`. [Round 05](round-05-configuration-store.md), 89 passing offline tests. Desired-only persistence; no atomic live apply or restart-durable rollback. |
| Protected bootstrap and guided browser management / same application | `07d4cdc087276bb9280c861c2167a08e36278cc7`; `src/nexus/management/bootstrap.py`, `server.py`, `static/` and `pyproject.toml` | [Round 06](round-06-bootstrap-work.md), [202 passing offline tests, one platform skip](evidence/round06-current-corrected-management.log), installed canonical developer-wheel DOM-handler replay and responsive captures in `evidence/round06-qualified-render/`. Management-only saved configuration; clean installation, runtime apply, full accessibility and release qualification remain HOLD. |
| Single-profile library and authenticated guided import / same management application | `45c9285a6e8d4e5269d145b45b2935ec4029d8c1`; `src/nexus/management/profile_library.py`, `server.py`, `static/` | [Round 07](round-07-profile-upload.md), [verified publication](round-07-publication.md); create-only bounded import, existing inventory validator, no automatic membership or configuration mutation. Publication-source replay and installed browser evidence: `evidence/round07/publication-*`. Account setup, profile replacement and live qualification remain held. |
| Shared endpoint ownership, stop-safe queues and controller/runtime lifecycle | `f9825ce2816b689428d3844fa0a546c70a6d6511`; `src/nexus/executors/connection_executor.py`, `utils/async_tools.py`, `controllers/`, `proxy/`, `runtime.py` | [Round 08](round-08-shared-lifecycle.md), [verified publication](round-08-publication.md); opaque generations, claims/pins, deferred cleanup, scoped recovery, shared redistribution controller and startup rollback. `evidence/round08/publication-*` binds frozen and installed synthetic replay. No management runtime controls enabled; live tunnel/CONNECT and complete delivery remain unqualified. |
| Guarded managed service-control backend / canonical runtime adapter | `c9dfbc0c4ed4aad555002122fd8b36c0875f1e57`; `src/nexus/management/service_control.py`, `runtime_adapter.py`, `server.py`, `runtime.py`, `proxy/proxy_controller.py` | [Round 09](round-09-managed-control.md), [verified publication](round-09-publication.md); authenticated plan/action/state, exact qualification/context/runtime-file binding, exclusive authority, scoped stop and physical reconnect guards. `evidence/round09/final-*` plus the explicit test-only HTTP acceptance supplement. Default runtime remains disabled; real evidence/account acquisition, browser controls, live operation and supported deployment remain unqualified. |
| Guarded browser control / retained cleanup workflow | `81006800a5111ec8fdf9aa7c38f0e810c66e089c`; `src/nexus/management/static/`, `scripts/management_control_browser.py` | [Round 10](round-10-browser-control.md), [verified publication](round-10-publication.md); canonical plan/action integration, exact disruption review, stale-state labeling, no uncertain retries, and retained Stop independent of editable-configuration retrieval. Installed synthetic browser and regression evidence under `evidence/round10/`. Default runtime remains disabled; actual account/proof acquisition, verified availability, supported deployment/recovery and full accessibility remain unqualified. |
| Canonical encrypted accounts / trusted runtime binding | `48cf5cc946dfb9ec10222896965469f560eba8da`; `src/nexus/management/accounts.py`, `integration.py`, `server.py`, `static/`, `runtime.py`, `runtime_config.py` | [Round 11](round-11-accounts-integration.md), [verified publication](round-11-publication.md); instance-key encrypted exact-endpoint credentials in the same configuration, safe browser metadata/editing, canonical nonstarted runtime/settings/library/credential binding and process-local proof custody. Offline synthetic and installed replay under `evidence/round11/`. Default bootstrap remains management-only; actual authentication/proof acquisition, supported installation/recovery and full accessibility remain unqualified. |
| Managed credential-profile onboarding / trusted acquisition orchestration | `cff45d819d70e4a0fe4017ce1216eed74b9ceb14`; `src/nexus/utilities/profile_inventory.py`, `management/profile_library.py`, `qualification.py`, `service_control.py`, `integration.py`, `server.py`, `static/` | [Round 12](round-12-onboarding-acquisition.md), [verified publication](round-12-publication.md); explicit bare-auth managed import, syntax/account/connectivity separation, typed per-endpoint observation acquisition, verified cleanup and cross-authority activation fencing. Offline negative controls and installed evidence under `evidence/round12/`. No concrete platform probe driver or OS-isolation qualification; default bootstrap remains management-only and actual live service/deployment/accessibility remain unqualified. |
| Concrete Linux namespace probe candidate | `8884513fec4e727dbab322d272702a7be6be509f`; `src/nexus/management/namespace_probe.py`, `namespace_worker.py` and matching root mirrors | [Round 13](round-13-namespace-probe.md), [verified publication](round-13-publication.md); opt-in trusted existing-namespace transport, kernel identity/target-bound permits, canonical OpenVPN executor, immutable profile bundle, device-bound DNS/TLS and verified cleanup custody. Offline counterexamples under `evidence/round13/`; actual Linux execution/isolation, privilege separation and operational qualification remain HOLD. No automatic bootstrap wiring or live operations. |

Round 06 source is `07d4cdc087276bb9280c861c2167a08e36278cc7`; see the
[publication receipt](round-06-publication.md) for exact source and README-only
main readback, frozen replay, preserved work and current qualification ceiling.

The first three published source increments were verified by exact GitHub byte
readback, with independent README-only main index commits recorded in subsequent
receipts. Root `nexus/` mirrors remain alongside packaged `src/nexus`; do not
delete them without a separate import/deployment qualification.

Dependencies and replay: [exact environment](evidence/baseline-20261202/environment.json),
`scripts/safe_pytest.py` for reviewed offline tests, and
`scripts/verify_github_checkpoint.py` for immutable remote custody. The guard is
not an OS sandbox. Reinspect new tests; do not silently enable live tests.

Custody is VERIFIED_REMOTE for the three published source increments. Execution
is PASS_SCOPED only for their declared test populations, not whole-product
acceptance. Full native authority, live VPN, human usability, clean deployment
and convergence remain HOLD. The next executor must recover the branch head,
preserve later changes, and reassess the fastest verified route to usable
software from this frontier.
