# L73 receipt — no-cache WORKDIR cause + independent recomputation vs L65/L68

- **Lane:** L73 (VALIDATE) — orchestrator is sole committer; this lane made NO commits/pushes.
- **Date:** 2026-12-11.
- **Pin:** `210aac99e0b685a368a0c330bf26f38579e92e39` (feature-branch head at lane start; the
  lane-start pin `bd0ec57b…` was superseded because the branch advanced and no L73 artifacts had
  persisted — re-pin recorded in evidence file 01).
- **Isolation:** detached scratch worktree `H:\nexus-l73-wt` at the pin, clean status, removed at
  lane end. The live tree was never used as a build context. Build inputs (Dockerfile
  `bc0596c6…`, per-Dockerfile dockerignore `d6abeeb3…`, pyproject `ebf7829a…`, README `9949060b…`,
  src/nexus tree `94f5be6d…`) verified byte-identical at all four pins (L65 `3f4c643b`, L68
  `14792366`, `bd0ec57b`, `210aac99`) — recomputation comparability preserved (file 01).
- **Build:** `docker buildx build --no-cache --load -f docker/management.Dockerfile -t nexus-management:l73-nc .`
  — stronger isolation than L68's `docker build --no-cache` on the same builder. Exit 0,
  09:53:22 → 09:54:06 +01:00 (~43.8 s), zero build args (files 03, 05).

## Verdict

**DIFFERENCES RECORDED** for the independent-recomputation comparison vs L65/L68, with the
no-cache WORKDIR cause **established at source level** (hypothesis confirmed, not merely
observed). No H14/reproducibility closure claim; no live-deployment claim.

## Q1 — why is `#5 WORKDIR /build` CACHED under `--no-cache`?

**Answer (source-verified against BuildKit v0.35.1, the version bundled with Docker Desktop
29.10.1 on this host — file 02):**

BuildKit's `--no-cache` appends `llb.IgnoreCache` **only to RUN and COPY/ADD ops**:
- `dockerfile2llb/convert.go:1500-1501` (`dispatchRun`) → RUN gets IgnoreCache.
- `dockerfile2llb/convert_copy.go:334-336` → COPY/ADD get IgnoreCache.
- `solver/edge.go:199-205` (`probeCache`) → an IgnoreCache op never queries cache records.

The **WORKDIR op is an `llb.Mkdir` File op that never receives IgnoreCache**
(`convert.go:1597-1654` `dispatchWorkdir`), so it can still match an existing cache record when
its parent digests are unchanged:
- `#5 WORKDIR /build`: parent = base image state (`python:3.12.10-slim-bookworm@sha256:fd95fa22…1588db`,
  digest-stable across L65/L68/L73) + metadata-only ENV → stable cache key → record match → CACHED.
- `#10 WORKDIR /var/lib/nexus`: parent chain includes the forced re-runs (#6–#9), whose digests
  are new per build, and `solver/edge.go:641-650` prevents forced-rerun deps from exposing cache
  keys to consumers → no matchable record → fresh. This explains the L68 diagnostic clue that
  the two WORKDIR steps behaved differently.

Empirical confirmation on this host (file 03): exactly ONE cached step (#5), ZERO cached content
steps — the lane's stronger-isolation rule is satisfied, so the recomputation proceeded.
Consistent with upstream discussions: docker/buildx#2387, docker/buildx#2525, moby/buildkit#5644
("CACHED" can mean "did not need to run"), moby/buildkit#4437.

## Q2 — independent recomputation vs L65/L68 records (file 04)

| Item | L65 | L68 | L73 | Result |
|---|---|---|---|---|
| base image | fd95fa22…1588db | same | same (log #4) | MATCH |
| platform manifest | 15b4c824… | 52299d95… | be0f6506c2e9…ef0b2e | DIFFERS |
| config | 29c42e9d… | f284e4c0… | a539e1509081…bf04f | DIFFERS |
| wheel | e6c44e2e… | e466fefe… | 9d3111c563ae…a6dcb38 | DIFFERS (all size 318786) |
| attestation / manifest list | per-build | per-build | per-build | not verdict inputs |
| RootFS layers | 10; first ace34d1d…, last 5f70bf18… | not recorded | 10; first ace34d1d…, last 5f70bf18… | first/last MATCH L65; middle layers unverifiable (open) |

**Attribution (file 04):**
1. **Established (observed):** config `Created` timestamp differs per build (L65 05:25:58Z vs
   L73 08:53:48Z) → config digest differs regardless of layer content.
2. **Mechanism established:** installed-file mtimes. A controlled local probe (two `pip wheel`
   builds of the same source, 10 s apart) produced two different wheel digests at identical size;
   exactly 5 of 109 zip entries differ — the generated dist-info entries stamped with wheel-build
   time (contents identical). Inside the L73 image, ALL site-packages files (dist-info and
   `nexus/*.py`) carry mtime 08:53:41 UTC = this build's pip-install wall clock → pip does NOT
   preserve wheel zip timestamps → every fresh build's pip layer tar embeds different mtimes →
   different diff_id → different config/manifest.
3. **Observed:** first and last rootfs layers match L65's recorded digests exactly — the base
   image layers and the final step layer are deterministic; the divergence sits in the
   timestamp-carrying middle layers.
4. Wheel digest variance across the three lanes is consistent with (2) at the wheel level.

**Conclusion:** on this host/toolchain (Docker Desktop 29.10.1, BuildKit v0.35.1, pip 25.0.1,
no `SOURCE_DATE_EPOCH` in the Dockerfile), fresh `--no-cache` recomputation of this image is
**NOT digest-stable across builds**. This is a recorded difference with an established cause,
not a defect claim; it is exactly the residual the L65 lane flagged as untested.

## What remains OPEN

1. **Middle-layer attribution vs L65/L68:** L65/L68 recorded only layer count + first/last;
   their images are gone → per-layer diff impossible post-hoc. The mechanism is established for
   L73 but cross-build layer equality is unverified.
2. **`SOURCE_DATE_EPOCH` behavior:** whether setting it would stabilize wheel/layer digests was
   not tested (would require a Dockerfile change — out of this lane's scope).
3. **Cross-host reproducibility:** single host (Docker Desktop 29.10.1) only.
4. **BuildKit binary patch level:** source was verified at upstream tag v0.35.1; the bundled
   binary's exact patch level beyond the version string is not independently verified.
5. **Config.History / diff_ids:** `docker image inspect` (containerd store) did not expose them;
   no history-level comparison claimed (file 07/08 record what was retrievable).
6. **Raw attestation field-level diff:** not performed; treated as per-build element per L65.

## Cleanup verification (file 06)

- Removed: `nexus-management:l73-nc` tag + manifest list `211e38c3…` (the only image delta between
  file 09 and file 10; nothing added, no new dangling); worktree `H:\nexus-l73-wt` (dir gone,
  worktree list clean); local wheel-probe temp dir. No broad prune; no other images/tags touched.
- Zero l73 residue: images / ps / volumes / networks all clean; dangling count 0.
- Protected untouched: `nexus-management:development` (`c5796335857b`), `nexus-management:l60-v2`
  (`19d54e1969b1`); nexus-preview container `4e3fe5827e9c` still Up.
- Preview liveness (read-only): `GET http://127.0.0.1:8765/health` → **200** `{"management": "available"}`.

## Boundary confirmation

This lane wrote ONLY the receipt (this file) and the evidence directory
`docs/web-control-centre/evidence/nocache-cause-l73-20261211/` (files 01–11). No commits, no
pushes; no changes to live Nexus, `nexus-preview`, `nexus-state`, `development`, `l60-v2` or any
other image/tag; orchestrator remains sole committer.

## Credential scan status

Clean: 11 files scanned (this receipt + evidence files 01–10; scan file self-excluded),
**0 credential literals**; the single raw regex hit is the pattern word "credential" in this
receipt's own evidence-index line (false positive, reviewed in file 11).

## Evidence index

| File | Content |
|---|---|
| 01-precheck-worktree-isolation.txt | pins, blob identity across 4 pins, worktree isolation, host/builder state, planned command |
| 02-hypothesis.md | WORKDIR-CACHED cause: hypothesis + source verification at BuildKit v0.35.1 + upstream citations + limits |
| 03-build-log-buildx-nc.txt | full `buildx --no-cache --load` log (audit source; #5 CACHED, content steps fresh, digests) |
| 04-comparison-vs-L65-L68.txt | digest comparison table, attribution A1–A5, verdict derivation |
| 05-provenance.txt | inputs, toolchain versions, L73 digests, wheel probe facts, limits |
| 06-cleanup-verification.txt | removals, before/after delta, zero-residue sweep, protected checks, health 200 |
| 07-image-inspect-l73-nc.json | `docker image inspect` (Created, RootFS layers, RepoDigests) |
| 08-image-config-l73-nc.json | Config section as retrievable via inspect (History not exposed — recorded limitation) |
| 09-images-after-build.txt | `docker images -a` inventory post-build |
| 10-images-after-cleanup.txt | `docker images -a` inventory post-cleanup |
| 11-credential-scan.txt | credential scan over receipt + evidence files (scan file self-excluded) |