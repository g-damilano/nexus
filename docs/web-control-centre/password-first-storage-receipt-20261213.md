# Password-first candidate storage preflight — receipt (2026-12-13)

## Scope of this increment

Make the password-first Docker candidate launcher's storage preflight usable on
the observed host (Docker data on fixed **D:**) without relaxing the protected
storage checks and without modifying the legacy core
`scripts/Start-NexusManagementCandidate.ps1` (which historically qualified the
G: host). The old G: guard is a historical qualification-host limit, not product
policy: no G: workaround, no relocation, no drive hardcoding, no caller-edited
proof.

### Changed / added files (exact write scope)

| File | Change |
|---|---|
| `scripts/Start-NexusPasswordFirstCandidate.ps1` | Modified, **additive only**: git numstat **227 insertions / 0 deletions** vs HEAD. Adds a "Storage profile" overlay section (discovery + validation functions and a shadowed `Test-NexusCandidateStorage`) plus two testability seams, and a header paragraph. Parser reports 0 errors. |
| `tests/management_password_first_storage_offline.ps1` | **New** offline storage harness (25 cases). |
| `docs/web-control-centre/password-first-storage-receipt-20261213.md` | **New** (this receipt). |
| `docs/web-control-centre/evidence/password-first-storage-receipt-20261213/` | **New** evidence directory (4 files). |

Untouched (verified byte-identical to HEAD, `git diff --exit-code` = 0):
`scripts/Start-NexusManagementCandidate.ps1`, `tests/management_password_first_launch_offline.ps1`,
all compose files, pins, templates, `src/`, `nexus/`, other tests.

## Design

The overlay is defined **after** the guarded dot-source of the legacy core, so
its same-named `Test-NexusCandidateStorage` shadows the core's for this launcher
only. The unchanged 67-case harness deliberately clobbers the same function name
after dot-sourcing, so it needs no edit. Evidence freshness remains in the core
(`evidence_exists_refuse_resume` at prerequisites); the overlay checks the
evidence parent exists and has a non-reparse ancestor chain, matching core
behavior.

Discovery uses trusted OS sources only — never environment variables or caller
input:

- Roaming AppData via the Win32 `SHGetFolderPathW` known-folder API (CSIDL
  `0x1A`), Local AppData via CSIDL `0x1C`.
- Docker `settings-store.json`: strict JSON parse; only the selected
  `CustomWslDistroDir` field is read; the file is never dumped, logged or
  returned; other (potentially sensitive) fields are not read.
- HKCU `...\CurrentVersion\Lxss`: exactly one `docker-desktop` WSL2 entry
  (Version=2), with `\\?\`-prefixed local-drive BasePath safely normalized.
- Path safety: absolute local drive, non-UNC, no ADS/variables/wildcards,
  non-system FIXED drive; entire ancestor chain (files included) inspected for
  reparse points; observed regular non-reparse `root\disk\docker_data.vhdx`;
  legacy default-C VHD presence rejected (preserves no-C-fill).
- Free space: ≥ 10 GiB on the actual data drive; the evidence drive must be the
  same fixed non-system drive.
- **System-drive detection correction (found during this increment):** PowerShell
  5.1 runs on .NET Framework, whose `DriveInfo` does **not** expose `IsSystem`;
  the initial implementation's `-not $drive.IsSystem` guard was therefore a
  silent no-op on real hosts (offline mocks passed because fabricated objects
  carried the property). The drive seam now computes `IsSystem` from the
  OS-provided Windows-directory location (`GetFolderPath(SpecialFolder::Windows)`,
  fail-closed if unobservable) and returns a wrapper object. Verified on the real
  host: `C:\` → IsSystem=True, `D:\` → False, `H:\` (removable) → False.
- If the OS known folder or the observed layout cannot be proven, the check
  fails closed with a specific thrown code — no silent C: default, no guard
  bypass.

Two additive testability seams exist inside the overlay storage section:
`Get-NexusCurrentStorageKnownLocalFolder` and `Get-NexusCurrentStorageDrive`,
allowing offline tests to fabricate folder locations and drive metadata without
touching the real host.

## Offline tests (pure PowerShell mocks; no Docker/network/browser/resource writes)

`tests/management_password_first_storage_offline.ps1` — **25/25 passed**
(evidence: `offline-storage-25-cases.txt`). Dot-sources the launcher (main block
inert), replaces only the discovery seams (known-folder functions, drive
metadata, in-memory mock filesystem for fabricated drive letters, HKCU Lxss
registry interception with delegation of everything else to genuine cmdlets).
The real strict JSON parse, path-safety rules, reparse-chain walk, drive-root
extraction and free-space comparison are exercised. Every failure case asserts
zero resources created (mock state count unchanged; no evidence path exists).

- Positives (3): valid fixed non-system layout (D:), a different fabricated
  fixed letter (E:, proving no letter is hardcoded), BasePath without `\\?\`.
- Negatives (22): system drive, removable, <10 GiB free, ambiguous registry,
  registry mismatch, WSL1 entry, missing VHD, UNC/ADS/env-var paths, legacy
  default-C VHD, evidence on a different drive, legacy-only layout, missing and
  unparseable settings, absent distro field, secrets never printed (sentinel
  token absent from all output), evidence parent missing, reparse on data chain,
  reparse evidence parent, drive metadata unavailable, wildcard evidence path.

## Unchanged legacy harness

`tests/management_password_first_launch_offline.ps1` (67 cases) re-run against
the final launcher: **67/67 passed** (evidence: `offline-launch-67-cases.txt`).
The harness file itself is byte-identical to HEAD.

## Actual read-only preflight (no `-ApproveCreation`; nothing created)

Invocation pattern (evidence: `actual-preflight.txt`):

```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Start-NexusPasswordFirstCandidate.ps1 `
  -ImageId sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641 `
  -InstanceName nexus-preflight-check -StateVolume nexus-preflight-check-state `
  -Port <port> -EvidenceDirectory D:\Nexus-preflight-evidence-20261213 -CheckPrerequisites
```

Results with the final launcher:

- Proposed fresh evidence path `D:\Nexus-preflight-evidence-20261213` (parent
  exists; path itself absent before and after every run — unmutating readback
  confirmed).
- Ports 8765 and 28765: `outcome=PREREQUISITES_VERIFIED`, `exit_code=0`,
  native exit 0; `creation_authorized=false`, `resources_created=false`,
  `health_verified=false`. Storage phase passes via the **dynamic D: decision**
  from observed OS sources (see below).
- Port 18765: `outcome=BLOCKED`, `code=prerequisite_port_failed`, native exit 1
  — pre-existing listener on 127.0.0.1:18765 (PID 6740, observed read-only via
  netstat); preserved, not touched. No automatic port selection performed.

Read-only observed host layout (selected fields only, no secrets):

- Known Roaming AppData (Win32 API): `C:\Users\giaco\AppData\Roaming`
- `CustomWslDistroDir`: `D:\Docker\wsl\DockerDesktopWSL`
- Lxss: exactly 1 docker-desktop entry, `BasePath=\\?\D:\Docker\wsl\DockerDesktopWSL\main`, Version=2, State=1
- System location: `C:\`; D: is Fixed, non-system, 1,787,206,356,992 bytes free
- `docker_data.vhdx`: 4,437,573,632 bytes, not a reparse point
- Legacy C VHD: absent (no-C-fill preserved)

No Docker/WSL move, install, reconfiguration, admin-state inspection or actual
password access occurred. Local Docker metadata was read read-only for engine
correlation only.

## Source custody

From `source-custody.txt` (HEAD `b2f44a8e429a8150e77c98595c518e7e0ba65aeb`,
branch `feature/web-control-centre-v01`):

| File | SHA-256 |
|---|---|
| `scripts/Start-NexusPasswordFirstCandidate.ps1` | `6e3ab99f79ac4402dc94e92b3d2a532358050573c269568371ce44f190b0429f` |
| `scripts/Start-NexusManagementCandidate.ps1` | `245eeaa2f1fd935516aa8ac28b208b5b606210f0cf0a055988394bdf6445d6da` (git diff exit 0 — byte-identical to HEAD) |
| `tests/management_password_first_launch_offline.ps1` | `cf9fd2bac8026849b06689efcc811eb66fa49ef15f05af612dc53aed6a27a24b` (git diff exit 0 — unchanged) |
| `tests/management_password_first_storage_offline.ps1` | `8eb67dbd3d608a44a201e14eb65a306f379e3b1e12bfdbfc8b01cbd935bf0750` |

Launcher diff vs HEAD: **227 insertions, 0 deletions** (purely additive).

## Limitations (explicit)

1. **Legacy core offline preservation harness not run.** `tests/management_launch_candidate_offline.ps1`
   requires `-Root` on G: and the host has no G: drive; no junction trick or
   relocation was performed. Old-core preservation instead rests on: git
   byte-equality (diff exit 0, hash above) plus the green unchanged 67-case
   launcher harness.
2. **Storage-phase recovery text still names the legacy G: host.** The overlay
   intentionally did not override `Get-NexusPrerequisiteRecovery` (would be a
   second function outside the "storage function only" scope, and would break
   the unchanged harness). The thrown failure code carries the actual reason.
3. **Supported layout is current Docker Desktop only.** No claim is made for
   all Windows versions or other Docker backends.
4. **Not staged/committed/pushed** for this subagent increment, per task
   directive. Prior-session untracked artifacts
   (`docs/web-control-centre/password-first-launcher-committed-custody-20261213.md`
   and its evidence directory) are preserved untouched. The abandoned full-file
   rewrite remains in `git stash` (not popped) and at
   `C:\Users\giaco\AppData\Local\Temp\opencode\pwf-storage-probe\rewritten.ps1`.

## Acceptance status

- Offline storage tests: **25/25 green** on the final launcher.
- Unchanged 67-case harness: **67/67 green** on the final launcher.
- Actual read-only preflight: storage phase passes on the real host with the
  dynamic D: decision; native exits recorded; unmutating readback confirmed
  (no evidence path created, no resources, no port bind).
- Legacy core and 67-harness byte-identical to HEAD.

This is a preflight-storage qualification only. It does not authorize creation,
launch, port binding, deployment, or any live Docker/WSL operation; those remain
separately gated.