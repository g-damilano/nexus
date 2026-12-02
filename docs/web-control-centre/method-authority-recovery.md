# Method authority recovery — bounded receipt

Date: 2026-12-02. Scope: authenticated, read-only source recovery; no native method execution, application tests, live operations, commit, push or acceptance. Private source bytes are retained outside this repository in the operator-approved temporary storage. This receipt contains locators, integrity results and qualification limits only.

## Nexus checkpoint

Branch: `feature/web-control-centre-v01`; HEAD: `9bd23a3b4f4193addc0e338b766bab8eac82d426`. The only commit after handoff implementation baseline `82b429cf8e5f6e7122e9309170499543b99c739c` is the handoff/goal commit. Worktree was clean at initial inspection. Git required a command-local `safe.directory` exception; no global Git configuration was changed.

## Retrieval and verification

Used Python 3.12, `subprocess.run(["gh", "api", ...], capture_output=True)`, JSON parsing, Base64 decoding and binary file writes. SHA-256 was calculated over decoded bytes, not PowerShell-decoded or redirected text. Commit/path membership was checked against GitHub contents/tree metadata. No local documentation checkout was treated as current authority.

Live canonical documentation checkpoint: `g-damilano/documentation@0751b9a8d77c5f451dbce1db213f47f1c71e828f` (recursive tree not truncated).

Routing evidence at that checkpoint:

- `methodologies/INDEX.yaml`, blob `6c5cf8cda9947ade7ea6eb899a0d2aa0c89048c0`.
- `human-ai-interaction-memory/location-memory/INDEX.yaml`, blob `c097d5db8a0614a7312c44312061f1fa469712f9`; its graph, blob `7a46890aad597c85e275ab6a60104da343cbeafd`.
- `repository-index/INDEX.yaml`, blob `6f032e1f67f5b65540bc134623dbf28c6f08d019`.
- `agentic-orchestration-library/README.md`, blob `02d99e5b1f6ddcb22c7497515897569833ba929c`, routes to recovery checkpoint `77ef8f1e0573bff5c442692518de0171d0cca980`.
- Recovery checkpoint `agentic-orchestration-library/SOURCE_INDEX.yaml`, blob `dcc9f0f6ca602f9d99673d026b812085a97a3119`, SHA-256 `e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.

## Exact recovered objects

Locators below are immutable `repository@commit:path` identities. Access remains subject to the source repository's permissions.

### Orchestration v0.3 — exact pinned directive

`g-damilano/Kairos@afbfb5a8ea6921713491b47f15e93b3f2329bccd:docs/orchestration/adaptive-role-gated-v03.md`

- Blob: `d8754b550fbc6033d2319a2e126eec5a9d77d093`.
- SHA-256: `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
- Downloaded attachment `adaptive-role-gated-v03 (1).md`: same SHA-256 and direct byte equality PASS.
- Nexus applicability remains sections 1–14.4; Kairos-specific section 14.5 is not a Nexus requirement.

### CALR_ROUTE — unversioned recovered original

`g-damilano/documentation@77ef8f1e0573bff5c442692518de0171d0cca980:agentic-orchestration-library/authority/recovered/CALR_ROUTE-original.txt`

- Blob: `fb51e3418ac0eca7481a96264c7b7b1811264753`.
- SHA-256: `83d9410b32d72007ebfbebbfc4a6c2522b4e7a8668571167f543f5ede375e356`.
- Matches recovery index. Original custody recovered; latest authority and separate standalone CALR remain unresolved.

### RVR_CALR — unversioned recovered original

`g-damilano/documentation@77ef8f1e0573bff5c442692518de0171d0cca980:agentic-orchestration-library/authority/recovered/RVR_CALR-original.txt`

- Blob: `4eeaff49c79389fc15cccc3f100e63b0e550631e`.
- SHA-256: `5bcc07269c9c5b47d654d14c553de8ad4ceae1fd7f4e93b0b5086a828e3172eb`.
- Matches recovery index. Original custody recovered; latest authority remains unresolved.

### KICE — integrated candidate based on v0.2

`g-damilano/FigureInfrastructure@887b304b5fe7a22bb1a746a8ffd43bc335fcb6be:originals/methods/KICE_INTEGRATED_PDL.md`

- Blob: `b63c507405a38c73a68d2b983bd4d70590bd9040`.
- SHA-256: `1ac44a1d874a4498b2f81fdfcd6cd7a11fa82c2d57aa0798eee3deb3740a391d`.
- Index-routed integrated proposal, not a recovered certified standalone KICE method. Scoped PDL use only; local/synthetic or historical validation does not qualify Nexus execution.

### INTERPRET — v1.2 source-level candidate, not activated

`g-damilano/documentation@0751b9a8d77c5f451dbce1db213f47f1c71e828f:methodologies/scientific-articles/proposals/2026-11-10-narrative-fidelity/INTERPRET_v1.2.md`

- Blob: `464a1fb50e4ad708c1b5bc0d4b17cdfe8e0bca5e`.
- SHA-256: `7a17022fc58c7fe5799780ffd40a8b089f927862d22ce5d858d437c5af3caa79`.
- Scientific/narrative harness candidate with additional dependencies; not established as the current general-purpose native INTERPRET authority for Nexus. Recovery does not activate that harness.

## Execution limits and remaining holds

- Standalone CALR, AKSA, standalone DoE and standalone INCREMENTAL were not recovered in this bounded discovery. They are explicitly unresolved in the canonical recovery index; absence from inspected sources does not establish nonexistence.
- INTERPRET candidate custody is recovered, but general native authority/applicability is not resolved. KICE candidate custody is not standalone/native certification.
- Orchestration project gates G00–G17 and the original RVR procedure's differently scoped gate labels must not be conflated.
- Source recovery earns no discovery, representation, target-validation or product convergence rounds. Historical replay results were not rerun or adopted as current evidence.
- G00 remains HOLD for unresolved applicable method authority; G17 remains HOLD for integrated source recovery/replay. Independent safely scoped development may proceed with an explicitly identified substitute and unchanged assurance ceiling.
- This is one delegated source-recovery pass, not independent product/UX review, human acceptance, or proof of native execution. No private source, raw conversation, credentials or private logs are included here.
- No commit was made, as requested. G16 remote persistence/readback for this new receipt is NOT_RUN.
