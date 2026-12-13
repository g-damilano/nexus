# Password-first storage overlay — independent source/offline validation (2026-12-13)

**Role:** independent read-only validation of the uncommitted password-first storage
overlay at HEAD `b2f44a8e429a8150e77c98595c518e7e0ba65aeb` (branch
`feature/web-control-centre-v01`), against the producer receipt
`password-first-storage-receipt-20261213.md`. No source/test/old-record edits,
no staging, no commit, no push, no stash pop/drop/edit, no SSH, no browser, no
Docker writes, no server provisioning.

**Verdict: SOURCE-QUALIFIED ONLY.** The overlay's design claims and the
producer's evidence reproduce on this host. No material defect found. This is
**not** an all-drives/all-layouts claim, not a G-gate acceptance, not a live
first-launch qualification, and confers no deployment or merge authority.

## 1. Exact counts and native exits (fresh runs, private temp roots)

| Run | Result | Native exit |
|---|---|---|
| `tests/management_password_first_storage_offline.ps1` (25 cases) | **25/25 passed** | 0 |
| `tests/management_password_first_launch_offline.ps1` (67 cases, unchanged file) | **67/67 passed** | 0 |
| Independent held-out counterexamples (9 cases, private temp, not in repo) | **9/9 passed** | 0 |

Held-out cases (beyond the producer's 25): numeric-typed distro field →
`docker_settings_distro_field_invalid`; settings JSON array → field missing;
UNC BasePath without `\\?\` drive prefix → `docker_storage_registry_basepath_unsafe`;
evidence parent existing as a *file* → `evidence_parent_missing`; distro dir as a
*file* → `docker_data_root_missing`; pre-existing evidence directory (overlay
passes — freshness is the core's `evidence_exists_refuse_resume` job, unchanged);
legacy `Docker\wsl` directory without any VHD → passes; BasePath with trailing
separator → passes; lowercase distro letter → **fails closed**
(`docker_storage_registry_mismatch`, see §3).

## 2. Critical claims verified independently

- **`.NET Framework` `DriveInfo` has no `IsSystem`** — measured: property absent
  on PS 5.1.26100.10248. The overlay's `GetFolderPath(SpecialFolder::Windows)`
  derivation with fail-closed fallback is therefore a real correction, not
  cosmetic; the old `-not $drive.IsSystem` guard would indeed have been a silent
  no-op on this host.
- **Trusted OS sources only** — Roaming `C:\Users\giaco\AppData\Roaming` and
  Local via `SHGetFolderPathW` (0x1A/0x1C), never `%APPDATA%`/`%LOCALAPPDATA%`;
  `settings-store.json` parsed strictly with only the `CustomWslDistroDir`
  string field read (`D:\Docker\wsl\DockerDesktopWSL`); HKCU Lxss exactly one
  `docker-desktop` Version=2 entry, `BasePath=\\?\D:\Docker\wsl\DockerDesktopWSL\main`
  normalized safely; no caller input or env override can select or relax a source.
- **System drive / fixed / free space** — `C:\` → IsSystem=True (rejected),
  `D:\` → Fixed, non-system, 1,787,206,365,184 bytes free (≥10 GiB), `H:\` →
  Removable (rejected by DriveType). `docker_data.vhdx` observed as a regular
  non-reparse file (4,437,573,632 bytes); ancestor chains walked; legacy
  LocalAppData `Docker\wsl` exists but contains no VHD (no-C-fill preserved).
- **Evidence directory rules** — parent must exist, be non-reparse, and be on
  the same drive as the discovered data root; proposed fresh path verified
  absent before and after every preflight run.
- **Mocks are not the whole story** — the offline harness replaces only the two
  discovery seams plus a mock filesystem/registry, but the real strict-JSON
  parse, path-safety rules, reparse walk, drive-root extraction and free-space
  comparison run for real; and the real seams were exercised directly on this
  host read-only (outputs in evidence), plus the full preflight ran against the
  real Docker metadata.

## 3. Findings (non-blocking, documented)

1. **Case-sensitive comparisons fail closed.** The IsSystem comparison and the
   registry/settings `-ceq` comparisons are case-sensitive. A lowercase drive
   letter can make the seam-level IsSystem gate report False; containment was
   demonstrated live: evidence under `c:\...` still ends in
   `evidence_drive_mismatch` because the data-root comparison is `-ieq` against
   the discovered (uppercase) root. A settings/Lxss letter-case mismatch rejects
   rather than passes. Docker writes both sources from one setting, so no
   fail-open path was demonstrated; this is a robustness note, not a defect.
2. **Evidence freshness is split by design.** The overlay does not check that
   the evidence directory is absent; the unchanged core check
   `evidence_exists_refuse_resume` does (verified by code read and by held-out
   case H6). Consistent with the receipt.
3. **Storage-phase recovery text still names G:** — disclosed limitation #2 of
   the producer receipt; the thrown failure code carries the real reason. No
   override was attempted (would touch the unchanged harness/core boundary).
4. Producer receipt limitations #1 (G:-rooted legacy harness not runnable here)
   stands; old-core preservation rests on byte equality (diff exit 0) + the
   green unchanged 67-harness, as the receipt states.

## 4. Actual preflight (read-only; no `-ApproveCreation`)

- Port 8765 (free): `PREREQUISITES_VERIFIED`, exit_code 0, native exit **0**,
  `creation_authorized=false`, `resources_created=false`, `health_verified=false`.
- Port 18765 (pre-existing listener, PID 6740): `BLOCKED`,
  `prerequisite_port_failed`, phase=port, native exit **1**; listener preserved.
- Port binds recorded faithfully: the port phase performs a **temporary
  loopback `TcpListener` bind** (Start→immediate Stop, 127.0.0.1 only) per the
  unchanged core `Test-NexusLoopbackPort`. No other network side effects.
- Docker metadata was read read-only (context/version/image inspect over the
  local npipe). No Docker volume/network/container creation: all three
  `nexus-preflight-indep-*` names verified absent after the runs.

## 5. Host-unmutated and scope preservation

- Evidence path `D:\Nexus-preflight-evidence-independent-20261213` absent
  before and after both preflight runs; listeners on 18765/18766 unchanged
  (same PID 6740) before and after.
- Pre/post worktree hashes identical for all four custody files; launcher diff
  remains exactly **227 insertions / 0 deletions**; core and 67-harness remain
  byte-identical to HEAD (diff exit 0). The five legacy custody hashes match
  the committed-custody record (launcher@HEAD `a44d2ff3…73c1a`, harness
  `cf9fd2ba…a24b`, core `245eeaa2…5d6da`, compose `1a2942b7…0f699`, template
  `45c731df…ef64a`).
- `git status` after validation contains exactly the producer's pre-existing
  modifications/untracked paths plus this record's own new files; nothing else
  was touched.

## 6. Stash clarification (metadata only; nothing popped/dropped/edited)

- Exactly one stash entry: `stash@{0}` = commit `b65b6e51…81a358`, base
  `b2f44a8e…65aeb`, dated 2026-12-13 20:13:53 +0100, touching **only**
  `scripts/Start-NexusPasswordFirstCandidate.ps1` (+206/−22).
- The cited abandoned-rewrite probe file exists at
  `C:\Users\giaco\AppData\Local\Temp\opencode\pwf-storage-probe\rewritten.ps1`
  (46,246 bytes) — the receipt's path citation is accurate.
- The candidate work is therefore preserved in two places (stash + probe file)
  and no unowned/hidden source exists outside them. **Authorship and
  authorization of the stash contents remain UNKNOWN** (producer claim; not
  independently attributed, not repaired, not published).

## 7. Limitations (explicit)

1. Source-qualified only: no claim about all Windows versions, all drives, or
   other Docker backends; current Docker Desktop WSL2 layout only.
2. No G00–G17 method certification, no acceptance by inference, no runtime/UI
   qualification, no deployment or merge authority conferred.
3. Offline mocks cannot prove behavior on hosts with different registry/known-
   folder states; the live host checks here cover this machine only.
4. The temporary loopback bind is recorded, not eliminated; it is bounded to
   127.0.0.1 with immediate release.

## Evidence

`docs/web-control-centre/evidence/password-first-storage-independent-20261213/`
- `custody-and-stash.txt` — pre/post hashes, five legacy custody values, diff
  numstat, git status, stash metadata, probe-file existence.
- `offline-test-runs.txt` — full captured output of the 25-case, 67-case and
  9 held-out runs with native exits.
- `host-seam-and-preflight.txt` — real seam outputs, DriveInfo.IsSystem probe,
  containment probe, listener state, both preflight JSON results with native
  exits, post-run unmutation readback, bind note.