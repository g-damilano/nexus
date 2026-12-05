# Independent SOURCE + OFFLINE + RECIPE review

Date: 2026-12-05. Independent reviewer, not the source author. No delegation.

## Verdict

- **ACCEPT_SCOPED_CAPSULE_ISSUANCE_SOURCE**
- **ACCEPT_SCOPED_CAPSULE_ISSUANCE_RECIPE**

No blocking finding in this bounded source/offline/static-recipe scope. Recipe acceptance is permission-scope/static readiness assessment, NOT a report of successful live execution or additional authorization.

## Exact custody

Repository: `G:/NexusQualification/integrate-ux-docker-v1`.
Resolved HEAD: `4717d56378a5d6df78d65d10f3015bdc39e3151c`.
Working-tree production diff: only eight added lines in `scripts/first-access-v1/New-FirstAccessCandidate.ps1`; untracked issuance evidence and new test are retained author work. No repository edits made by reviewer. Git required command-local `-c safe.directory=G:/NexusQualification/integrate-ux-docker-v1`; no global configuration change.

SHA-256:

- Creator: `9673ca948a534141257f54cb903300c7e5d8a20a0a8a115c7a203f5c7610c8f1`.
- Recipe: `d6619eb3311005e3a69b8883419cf175106c610e8ea88be0affc45830562e74e`.
- Test: `348a87420d94ba036e8b4cbb868ab1cdf2e894d6ff64839853a55d6109e5cf01`.
- Prior allocation helper: `9f48d6ce64db5147213631b0adf59f4d11a473c29b71519d42e0de692b4f728c`.

All eight source-pins match actual files; all three changed/new executable PowerShell files parse without errors. Exact identities and PowerShell version are retained in `static-evidence.json`.

## Observations

1. Creator writes capsule/MAC, dot-sources copied `FirstAccess.ps1`, invokes the actual consumer authority verifier and actual owned observation, and requires running=true before COM shortcut creation. The success property is added only after `Save()`. Exceptions retain resources and return UNKNOWN, without retry/adoption/cleanup.
2. `FirstAccess.ps1` direct-execution guard remains `InvocationName -ne '.'`; definition loading does not call Initialize/Show/private token reader. The unchanged consumer validates ownership MAC/schema/provenance, capsule MAC/binding and all eight source hashes. Owned observation validates current host Docker context/image/volume/network/container bindings and running-state type. Default033, explicit95 and subnet policy are unchanged.
3. Offline replay ran once, exit 0, **29 PASS**: 23 existing + six additions. New cases exercise the real three creator gate statements, real consumer verifier, and fake live observation, including bad MAC, stale source, stopped state and unavailable observation rejection before entry. This is not full creator/COM/runtime qualification.
4. Static recipe uses fresh-create-only isolated root, exact eight-file flat distribution, explicit95, distinct instance/volume/port/subnet, pinned AST-only Range/No-Overlap extraction and read-only host/Docker allocation checks. No default-pool change or existing resource adoption.
5. Recipe invokes the complete creator once in fixed system PowerShell with explicit approval and bounded child wait. It does not terminate/retry uncertain creation; it retains resources. Then it independently loads installed consumer definitions, verifies actual capsule/live binding, exact source hashes, private runtime ACLs and saved shortcut metadata. COM CreateShortcut is used for issuance by the creator and metadata loading by the recipe, not WSH execution.
6. Protected GET checks 401 with redirects disabled/timeouts and no response-body read. Real owned Stop must report one state call and stopped observation; capsule and owned observation are reread. No app-key/token read, login POST, entry launch, browser, GUI, image build, global pool change, VPN or deletion is in the recipe. Real ownership-key reads inside canonical MAC verification are expected, not application-token access.

## Replay evidence

Executed from the repository with fixed system Windows PowerShell:

```powershell
& C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -NonInteractive -File tests/first_access95_issuance_v1.ps1 -Creator scripts/first-access-v1/New-FirstAccessCandidate.ps1 -Core scripts/Start-NexusManagementCandidate.ps1 -Manager scripts/Manage-NexusManagementCandidate.ps1 -Helper scripts/first-access-v1/FirstAccess.ps1 -Root G:/NexusQualification/first-access95-issuance-independent-v1/offline
```

Results: `offline/results.json`, `offline/legacy/results.json`, `offline-stdout.json`. Reviewer Docker/network/live-recipe/COM/desktop/token operations: zero. Only synthetic random MAC keys and synthetic artifacts were used in the test. Reported producer Python25/initial failed structural test were not independently replayed or reconstructed here; this review neither replaces those records nor infers their success.

## Interpretation, limits and handoff

The source change closes a specific source-level gap: the emitted capsule is checked by its actual consumer before publishing its entry. The proposed actual fresh issuance/readback run is a useful next installed seam, not another prerequisite wrapper. Neither static readiness nor the offline harness establishes that the full creator, COM shortcut issuance, ACLs, protected HTTP or owned Stop actually succeed on this host. Those remain NOT_RUN by this reviewer and must be captured from the authorized single recipe attempt. Any COM/prerequisite/runtime uncertainty must HOLD; do not bypass desktop/WSH gates or substitute a synthetic success.

Pinned private directive and latest/native method authority were not accessed under this review's explicit no-private-authority scope. Independent safe review only: no native-method certification. G00/G17/latest-authority, human acceptance, GUI/private handoff, held viewer/desktop, ordinary normal-user installation and full clean-install-to-service product acceptance all remain HOLD/open. This does not authorize release, deployment, merge or documentation publication.

Approach trial: selected focused source/static review plus one existing offline29 replay over another broad regression or any held desktop path. Newly established obligations are independent exact-source/gate review, independent offline29 and static bounded-recipe readiness only. No measured efficiency or integrated-product credit. Active/wait/token/provider cost NOT_AVAILABLE. Next: coordinator may execute only the separately authorized exact pinned recipe, capture phase/atoms and retain any failure; changes to reviewed bytes reopen affected review.
