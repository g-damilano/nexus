# Independent SOURCE + RECIPE review — first-access preflight v1

Date: 2026-12-05. Reviewer: separately delegated reviewer session; no implementation edits or further delegation.

## Decisions

- **ACCEPT_SCOPED_FIRST_ACCESS_PREFLIGHT**
- **ACCEPT_SCOPED_SOURCE_FREE_PREFLIGHT_RECIPE**

These decisions accept the inspected source change and the six-case recipe for the stated bounded qualification. They do not report recipe execution, installed positive creation, protected first access, ordinary installation, desktop accessibility, publisher authenticity, or whole-product acceptance.

## Custody and scope

Local HEAD independently resolved to `68d9c16949205663f6d598f04d6a724771d2e9fa`. Initial status showed only the creator production modification, the untracked preflight test, and the untracked recipe directory. Final status additionally showed concurrent coordinator documentation/index and tests/.gitattributes changes; these were not edited by this reviewer or included in source acceptance. The historical handoff is superseded by the current status/receipts, not treated as the current implementation checkpoint. Git used command-local safe.directory only; no global configuration was changed. The reported prior publication/main readback was not independently accessed: network was prohibited. Candidate custody is LOCAL_ONLY in this review.

Read the handoff, current status, deployment/design/UX directives, approach-validation receipt, source diff, creator, relevant manager/core paths, native test, and **replay.py plus source-pins.json before any test execution**. Recovered the approved local orchestration v0.3 attachment and verified SHA-256 `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`. No private source is reproduced here. Native method authority was not newly recovered; this is bounded structured source review and offline regression, not native method execution or certification. G00/G17/latest/full-native authority holds remain.

Independently hashed all eight pinned files: all match source-pins.json; all eight flat basenames are unique and match the resolver's exact ordered population.

Additional SHA-256 identities:

| Artifact | SHA-256 |
| --- | --- |
| Creator | `86bfb892bde488511a67df3f6eccc5b88880f542abae927c981a09326322ee9b` |
| replay.py | `35002944ca3983978f7d233c2999130eb6102deda8fbf0053f478a89ec970834` |
| source-pins.json | `830a336ed8b33158635858d5b5568a805fa88facba47ed1adae255756fd05b14` |
| first_access_preflight_v1.ps1 | `d12ba314df9f436280c915598a823d4688dbbd99457ec09c64af98680eda47cb` |

## Source findings

1. **No intent-capture defect found.** Creator lines 9–11 capture Check, approval, selected image/subnet and descriptors before dot-sourcing manager/core parameter blocks. Dispatch reads the saved request, not the subsequently reset CLI variables. The exact033 default and exact95 opt-in gate are unchanged.
2. **No early bundle/evidence/authority write found on the new preflight path.** Check dispatch precedes consent/creation. Check+Approve refuses before plan/storage/source/core work inside the helper. Plan, fresh destination, and all source paths are validated before canonical readiness. The core call supplies false creation consent, true NoBrowser, true CheckPrerequisites and the saved selected inputs.
3. **Approved source refusal is earlier, not a new creation authority.** Both modes use the same destination validator and resolver; the approved path resolves the complete map before its first New-Item/File.Copy. Missing NativeFirstAccess therefore refuses before bundle creation and before owned launch/key/MAC/COM/shortcut work.
4. **Mapping preserved.** Four entry/native files resolve beside the creator; manager/core resolve beside the selected manager; tokens/mark prefer local assets and otherwise use the existing checkout design-system fallback. Owned-path checks reject reparse ancestry; File.Exists additionally rejects a directory masquerading as a source file. The copy loop uses this exact map and rechecks owned paths. No FirstAccess/native GUI code is loaded by this resolver.
5. **Canonical readiness remains non-creation.** Core prerequisite calls perform storage checks, exact local Docker context/version/image/resource inspection and a temporary loopback port bind; they do not create Docker resources, issue ownership, read a token, check management health or launch a browser. Source/manager/core/app/image policy and the later signing/shortcut sequence are otherwise unchanged by the diff.

### Explicit limitations / nonblocking observations

- Manager/core bootstrap dot-sourcing remains **outside** the creator's try/catch and precedes the helper's conflict check. Missing manager/core in a full CLI distribution can fail with a raw bootstrap error rather than normalized source/conflict JSON. The recipe deliberately removes NativeFirstAccess, not bootstrap files; it does not qualify this omitted CLI failure family. The eight missing-source helper tests are not eight full CLI tests.
- Existence/type/path checks are not publisher authentication, signature validation, version compatibility, readability assurance, atomic snapshots, or protection from concurrent same-user source replacement. Approved copies can still fail after the new directory exists; retention semantics remain. Source pins bind this qualification recipe's bytes, not a general production trust root.
- The helper's unexpected exception fallback retains phase `sources` while invoking canonical readiness; ordinary readiness failures are correctly returned by the core. This is not a claim of perfect unexpected-failure attribution.
- A readiness result reserves nothing and grants no launch or protected-first-access authority.

## Offline replay actually performed

After inspecting side effects, ran Windows PowerShell 5.1 via the fixed system executable:

```powershell
& 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -NoProfile -NonInteractive -File 'G:\NexusQualification\integrate-ux-docker-v1\tests\first_access_preflight_v1.ps1' -Creator 'G:\NexusQualification\integrate-ux-docker-v1\scripts\first-access-v1\New-FirstAccessCandidate.ps1' -Manager 'G:\NexusQualification\integrate-ux-docker-v1\scripts\Manage-NexusManagementCandidate.ps1' -Root 'G:\NexusQualification\first-access-preflight-independent-v1\offline-test'
```

Exit 0; **23/23 PASS**, zero reported external calls. Fresh results: `offline-test/results.json` beside this report. Population: capture/order AST2; exact-image forwarding2; approval conflict1; canonical refusal passthrough1; plan refusals3; destination/storage refusals2; checkout/flat maps2; missing eight files8; directory-as-file1; missing-source/no-core1. These are independently rerun producer tests, not a separately authored 23-case suite. Real helper/path/plan execution; canonical storage and readiness mocked. No full creator invocation, Docker, network, token, native GUI, COM or desktop execution occurred.

The producer's Python25 baseline/candidate and older native23 are historical inputs, not rerun or newly accepted as broad regression here.

## Recipe review (NOT EXECUTED)

The fixed fresh root is `G:/NexusQualification/first-access-preflight-v1/installed`; independently observed absent during this review. Recipe requires Windows, no bytecode, safe_path and no DOCKER_HOST. It verifies current eight source pins before copying exact bytes into a flat distribution plus a separate seven-file incomplete fixture. This tests source-checkout-free entry from copied scripts/assets, not a source-free signed installer.

The only six authorized PowerShell entries are: conflicting flags; ready check; occupied-port check; existing-bundle check; missing NativeFirstAccess check; and approved missing NativeFirstAccess early refusal. Image95, explicit private /28, names, port and absent bundle/evidence paths are fixed. All five checks reach no creation path; the single approved entry is structurally blocked before its first bundle write. No valid approved creation is included.

The parent opens only the fixed occupied-port fixture listener and permits only the six exact expected Popen calls. The actual child readiness uses canonical local Docker inspection and its own temporary port bind. The Python audit hook is **parent-only**, not an OS-wide child trace or sandbox; Add-Type/compiler/temp/cache effects of canonical storage checks must not be misrepresented as globally zero filesystem/process effects. The recipe only asserts absence of the designated bundle/evidence paths and unchanged flat/source bytes.

The recipe checks expected JSON code/exit/stderr and false creation/resources/health for check entries; ready additionally checks protected-first-access false and exact image/subnet. It retains stdout/stderr per case and stops on any failed assertion. Timeout/launch uncertainty writes an uncertain-child marker and raises; it does not demonstrate child termination or authorize retries. Fixed report token_reads/desktop_calls zeros are source-path scope declarations, not OS-wide observed counters.

No blocking source/recipe defect found for these exact cases. Actual Docker readiness and installed outcomes remain NOT_RUN by this reviewer and must be independently evaluated from resulting evidence after authorized execution.

## Frontier, gates and process

Selected this bounded static/offline review over the credible alternative of immediately executing the installed recipe, because the latter was explicitly prohibited before source/recipe acceptance. No new infrastructure or weakened oracle. New knowledge: independently confirmed request capture, complete-before-write mapping, exact pins and 23 offline outcomes. Dependency unlocked: coordinator can assess separately authorized execution of these exact six cases; this report itself grants no new operational permission.

G06/G09/G10 support is scoped to the inspected change and offline population only. G12 actual active time/provider cost unavailable; no measured efficiency claim. G13/G14/G15 full delivery/accessibility/convergence remain open. G16 remote persistence/readback NOT_RUN here; coordinator owns publication and README-only default-branch indexing. G17 integrated replay and G00 native/latest authority remain HOLD. Existing desktop/viewer restrictions, human acceptance, positive creator/capsule issuance, normal installer, live VPN and full product holds are unchanged.

Reopen review if any pinned source, recipe, selected image, test oracle or permitted execution scope changes. Required next step is the affected authorized installed-path qualification, then independent evidence review and exact publication/readback—not a bypass of protected handoff or native gates.
