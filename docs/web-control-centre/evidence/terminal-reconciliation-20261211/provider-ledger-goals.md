# Provider/ledger/goal reconciliation — 2026-12-11

Integrator transcription of returned EXPLORE findings. Audited source base:
`8ff4ae67`; implementation unchanged from requested `efdb84f8`.
Read-only source/git audit, no tests or operational actions.

## Clause-to-evidence-to-action

Paths below are relative to repository root.

| Governing clause | Immutable evidence / implementation | Reconciled disposition |
|---|---|---|
| remaining-slice-ledger-20261209.md:97–111, R1 | `b3b7f657`: src/nexus/management/provider_settings_integration.py; evidence/provider-settings-integration-20261210/run-log.md:26–44 under docs/web-control-centre | Pure decision composition landed; only discovered importer is its test. Shipping Settings/projection reconciliation remains VALIDATE work, not delivered UI proof. |
| Ledger:113–126, R2 | `9eae1371`: tests/test_provider_setup_obligations.py; provider-obligations evidence run-log:13–42 | 23-case oracle, zero production changes. Not six newly delivered capabilities. |
| Ledger:128–138, R3 | `c336981b`: tests/test_provider_setup_http_integration.py; provider-setup-http green transcript | Six synthetic harness cases; not operational or installed-provider acceptance. |
| Ledger:140–155, R4 | `31c81aed`: scripts/management_bootstrap_native_producer.py:199–383 | Producer assets/plans, not established consumer integration. Deployment lane owns detailed reconciliation. |
| Ledger:157–167, R5 | `1ac15390`, `dcc7571f`, `75439153`: Dockerfile, provisioning helper and erratum | Conditional remediation consumed; ambiguous pin-drift acceptance remains separate. |
| provider-libraries-v1.md:17–18,30–44,134–136; provider-setup-state-v1.md:160–163 | accounts.py:166–212 at audited HEAD; `d7825bd4`: provider_setup.py:137–159,249–271 | Existing encrypted endpoint accounts do not provide canonical provider/library/version binding; durable accounts explicitly false. **Runnable BUILD**, subject to preserving existing persistence policy. |
| Provider libraries:30–33,48–53,134–136 | src/nexus/providers/library.py:45–171 at audited HEAD | Reader is not downloader. Safe synthetic/injected acquisition with identity/hash/path/size checks remains source work; real downloads not authorized. |
| Provider libraries:48–58,134–136 | Existing reader; `24f072f7`: tests/test_sl2_update_preservation_contract.py | Metadata/preservation controls are not an updater. Staged activation/recovery preserving last-good state is runnable source work, dependent on binding/acquisition contract. |
| Provider libraries:30–39 | `d7825bd4`: provider_setup.py:72–78,205–247 | Real verifier requires operational authority/private credentials. Synthetic dormant adapter work is not automatically prohibited by that live gate. |
| Provider libraries:7–11,69–80,168–172 | src/nexus/providers/index.json:1–5; `69b1cec1`: provider-libraries-v1 results | Empty catalogue protects rights boundary, not onboarding delivery. PIA shipment held; generic synthetic source work remains distinct. |
| Provider libraries:110–116; provider setup:129–135,160–163 | Historical missing build-backend receipt | Packaging prerequisites at current HEAD **UNKNOWN**, not established authority prohibition. Read current offline dependencies before any build. |
| Provider setup:156–171 | `d7825bd4`: provider-setup-state-v1 results:19–57 | Historical 311/55/17 evidence is scoped. Durable binding, actual verifier, installed/human/integrated acceptance remain separate. |

## Execution and coverage limits

OPENCODE-GOAL.txt:3–9,15–17 requires useful integrated delivery, canonical
harness reuse and preservation of independent acceptance gates.
DEVELOPMENT-UNITS.md:36–45,75–100 requires frozen contracts/oracles; its
decomposition at 104–146 is not proof of acceptance.

Lane grouped denominator: 31 obligations (8 goal/process, 6 development-unit,
5 ledger, 12 provider groups). This is not atomic-clause completeness.
Still unresolved: atomic coverage, installed-artifact equivalence, shipping
Settings wiring, current packaging prerequisites and publication currentness.

**Conclusion:** consumed R1–R5 does not exhaust product work. Durable binding,
synthetic acquisition and activation have no named source-authority blocker
merely because PIA rights, live verification and final acceptance remain held.
This contradicts the prior all-blocked assessment; no terminal condition is
established.

## Selected next outcome

Canonical durable provider binding BUILD launched with legacy encryption,
CAS/restart/failure preservation and synthetic multi-provider isolation.
Separate VALIDATE prepares independent contract oracles; no replay of
in-flight files. Acquisition/activation queued behind storage contract.
No real credentials, downloads, live operations, deployment or push authorized.
