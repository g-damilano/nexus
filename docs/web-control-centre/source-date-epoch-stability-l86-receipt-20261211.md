# SOURCE_DATE_EPOCH image-rebuild stability — Lane L86 receipt (2026-12-11)

Status: VALIDATE lane complete. Deliverable is this receipt + evidence directory,
untracked in the working tree. **No commits, no pushes by this lane** (orchestrator
is sole committer). Repo source untouched; `docker/management.Dockerfile` never edited.

## 1. Purpose and origin

L73 (no-cache cause lane) left an open item: whether injecting
`ENV SOURCE_DATE_EPOCH=<fixed>` into the management Dockerfile makes
`--no-cache --load` rebuilds digest-stable ("SOURCE_DATE_EPOCH behavior ... not
tested"). This lane answers that question empirically and feeds H14.

**Verdict: STILL-DIVERGENT.** A fixed `SOURCE_DATE_EPOCH=1700000000` (2023-11-14T22:13:20Z)
is honored by the pip/PEP-517 wheel **build** path (two epoch builds are byte-identical
wheels), but the final images still diverge: four of ten layers differ (mtime-only
carriers), and the image config `Created`/History stamps are wall-clock. The epoch
does not reach BuildKit COPY directory mtimes, pip install-time stamping, or image
metadata.

## 2. Method and boundary

- Boundary honored exactly: receipt file, evidence dir
  `docs/web-control-centre/evidence/source-date-epoch-stability-l86-20261211/`, and one
  detached worktree `H:\nexus-l86-wt` (removed at teardown, verified absent).
  `docker/management.Dockerfile` and all repo source: read-only. Dockerfile copy lives
  inside the evidence dir only.
- The evidence-dir Dockerfile copy differs from the pinned original by exactly one added
  line, `ENV SOURCE_DATE_EPOCH=1700000000`, placed before the pip RUN (evidence 01,
  blob `7211e2cf` vs original `bc0596c6`). A byte-identical copy of
  `docker/management.Dockerfile.dockerignore` sits next to it so BuildKit applies the
  same allowlist ignore semantics as the original build location.
- No container restart/recreate, no app run, nexus-preview/nexus-state untouched,
  other lanes' worktrees never entered. No broad prune.

## 3. Input identity and comparability

Builds ran from detached worktree at pin
`e582fcb7ba8823716cf40078efa19c86c50b2a2a` (the L73 receipt commit). All build inputs
verified byte-identical to L73's recorded hashes at that pin:
Dockerfile `bc0596c6`, pyproject `ebf7829a`, README `9949060b`, src/nexus tree `94f5be6d`,
dockerignore `d6abeeb3`. Comparability basis with L73 holds.

Note: the feature-branch head advanced during this lane window (orchestrator/parallel
lanes committing; observed `914a6667`, later `e0dc01f3`). Builds used the detached pin
worktree, so advancing head does not affect this lane's results.

## 4. Toolchain and timings

| item | value |
|---|---|
| Docker | 29.10.1 (client and server) |
| buildx | v0.39.0, desktop-linux instance, docker driver |
| storage | overlayfs snapshotter, `io.containerd.snapshotter.v1` (containerd image store, per L73 notes) |
| base image | `python:3.12.10-slim-bookworm@sha256:fd95fa22…1588db` (same as L73) |
| host Python / pip | 3.12.10 / pip 25.0.1 (wheel probe) |
| in-image pip/setuptools versions | not individually captured in build logs (not claimed) |

Build invocations: `docker buildx build --no-cache --load` with `-f` pointing at the
evidence-dir Dockerfile copy, context `H:\nexus-l86-wt` @ e582fcb7, tags
`nexus-management:l86-epoch-a` / `l86-epoch-b` (per session record; logs preserved
verbatim in evidence 02/03).

| build | start (+01:00) | end (+01:00) | duration | image id | config Created (UTC) |
|---|---|---|---|---|---|
| A (epoch-a) | 2026-12-11T11:17:56.48 | 11:18:39.17 | 42.69 s | `sha256:c25fa1e089fceb748a1800...` | 2026-12-11T10:18:22.210634087Z |
| B (epoch-b) | 2026-12-11T11:18:49.18 | 11:19:30.68 | 41.49 s | `sha256:ecf4113ec10d6a20664...` | 2026-12-11T10:19:14.214728045Z |

~10 s cadence between builds. Cache isolation: each log contains exactly ONE `CACHED`
line (`#5` WORKDIR /build — same step L73 observed); **zero cached content steps**, a
stronger isolation than L73 had. `SOURCE_DATE_EPOCH=1700000000` is present in the
`Env` of both image configs, proving the injection reached the pip RUN.

## 5. Results

### 5.1 Layer comparison (evidence 04)

`docker image inspect` exposed RootFS.Layers (10 diff_ids); cross-checked against
config blobs extracted via `docker save` (docker-archive). Layers 0–4 and 9 **MATCH**
between A and B; layers 5–8 (COPY pyproject/README, COPY src/nexus, RUN pip install,
RUN useradd) **DIFFER**. First layer `ace34d1d784c…` and last layer `5f70bf18a086…`
match L73's recorded values — divergence is confined to the middle content layers,
the same locus L73 identified.

### 5.2 Residual carriers (evidence 07)

Byte-level tar comparison of the differing layers (gzip-decompressed blobs, per-entry
header fields + content SHA-256):

| layer | uncompressed size (a=b) | entries (a=b) | differing entries | differing fields |
|---|---|---|---|---|
| 5 COPY pyproject/README | 61,440 | 3 | 1 | mtime only (`build` dir) |
| 6 COPY src/nexus | 1,169,408 | 122 | 2 | mtime only (2 dirs) |
| 7 RUN pip install | 38,217,728 | 1,140 | 1,032 | mtime only in all sampled entries |
| 8 RUN useradd/mkdir | — | 16 | 9 | mtime only (dir entries) |

All divergent mtimes are wall-clock (e.g. 1796984281 = 2026-12-11T10:18:01Z vs
1796984333 = 10:18:53Z); **none equals the epoch**. site-packages dist-info entries
sit at install wall-clock — reproducing L73's finding that pip install stamps
install-time mtimes and does not preserve wheel zip timestamps.

Config-level carriers (independent of layers, evidence 05): config blob digests differ;
`Created` stamps are wall-clock (~52 s apart); every non-cached History entry carries
wall-clock timestamps; the epoch value appears nowhere in History. Even with fully
normalized layer bytes, the config alone would keep digests divergent.

**Residual carriers R1–R4:** (R1) BuildKit COPY directory mtimes; (R2) pip
install-time mtimes on extracted files; (R3) config `Created` + History stamps;
(R4) useradd/mkdir step directory mtimes. None is neutralized by
`SOURCE_DATE_EPOCH` on this toolchain.

### 5.3 Wheel probe — direct answer (evidence 06)

Host probe (pip 25.0.1, Python 3.12.10, setuptools PEP-517 backend), worktree source,
`pip wheel --no-cache-dir --no-deps`, two epoch builds ~10 s apart plus no-epoch control:

- epoch W1 == epoch W2 **byte-for-byte**: `sha256 b63b002be873…`, size 318,983; 0 of
  109 zip entries differ (timestamp or content).
- no-epoch control differs: `sha256 7e274ea106aca8…`; all 109 entries differ.
- epoch wheels stamp **every** entry `2023-11-14T22:13:20Z` = 1700000000 exactly;
  no-epoch wheels stamp generated (dist-info) entries at wall-clock.

**Answer: YES — on this toolchain, pip/PEP-517 honors `SOURCE_DATE_EPOCH` at wheel
build time.** The image-level divergence therefore originates *downstream* of the
wheel: in pip install stamping (R2) and BuildKit/config metadata (R1, R3, R4), not in
the wheel build itself. Contrast with L73's no-epoch probe (5 of 109 entries differing):
the epoch fully neutralizes wheel-level stamp divergence.

## 6. Comparison vs L73 (evidence 08)

| item | L73 (no epoch) | L86-A/B (epoch) |
|---|---|---|
| image id | `211e38c3…` | `c25fa1e0…` / `ecf4113e…` |
| first / last layer | `ace34d1d…` / `5f70bf18…` | both MATCH |
| cached steps | 1 (WORKDIR) | 1 (WORKDIR) in both builds |
| wheel probe | 109 entries, 5 differ | 109 entries, 0 differ (epoch) |
| site-packages mtimes | install wall-clock | install wall-clock (unchanged) |
| reproducibility | single build | A-vs-B: layers 5–8 + config DIFFER |

L73's attribution is refined, not contradicted: wall-clock stamping is real, but the
epoch fixes the wheel-build component and leaves the install/metadata components.

## 7. Cleanup verification (evidence 09)

- `docker rmi` both l86 tags → exit 0, both image IDs deleted; no manifest lists were
  produced (plain docker driver builds).
- Inventory before/after (Compare-Object): post-cleanup delta vs pre-build is EMPTY
  except `nexus-management:l88-v1` (`eecd83436ebd`), which appeared during the lane
  window from a **parallel lane** (corroborated by the `H:/nexus-l88-wt` worktree, since
  removed). Not an L86 artifact; left untouched. Zero l86 residue; dangling count 0.
- Protected images intact: `nexus-management:development` = `sha256:c5796335857b…`,
  `nexus-management:l60-v2` = `sha256:19d54e1969b1…` (both match pre-lane records).
- nexus-preview container `4e3fe5827e9c` "Up 10 hours" throughout (running on
  `nexus-management:development`; no restart/recreate performed); health endpoint
  `http://127.0.0.1:8765/health` → 200 `{"management": "available"}`.
- Worktree `H:\nexus-l86-wt` removed (clean status first); `git worktree list` confirms
  absence; all `%TEMP%\l86-*` artifacts deleted.

## 8. Credential scan

Regex scan (password/passwd/secret/token/api-key/credential/private-key/PEM headers/
AKIA/ghp_/github_pat_/sk-/xox-/Bearer) over all 14 lane-written files (13 evidence +
this receipt): **non-self hits = one**, `management.Dockerfile.dockerignore:15` →
`!src/nexus/management/static/tokens.css` — a CSS filename in the allowlist, **not a
credential**. This receipt's own section-8 heading/body matches the pattern names as
scan meta-text (self-reference, no literals). No credential literals written anywhere
in this lane's outputs.

## 9. Non-claims and limitations

1. **No H14 closure.** This lane answers the SOURCE_DATE_EPOCH question only; H14
   (reproducible-build hypothesis) remains open. Neutralizing R1–R4 would require
   mechanisms outside the tested scope (e.g. tar mtime clamping at export, image
   metadata normalization) — untested here, not claimed.
2. **Cross-host untested.** Single Windows host, Docker 29.10.1, containerd image
   store. Behavior on other Docker versions/storage drivers/hosts is unknown.
3. **Middle-layer diff vs L65/L68 impossible** — those images are gone (L73 receipt).
4. **In-image wheel stamping inferred, not directly observed**: the images were cleaned
   up before an in-image wheel could be extracted; the wheel-level honoring result is
   from the host probe (same Python/pip generation) plus L73's in-image methodology.
5. **Capture truncations disclosed**: b-side full digests for layers 6–8 and the
   complete field tally for layers 7–8 were truncated in console output before
   teardown; MATCH/DIFFER determinations rest on exact element-wise string comparison
   (authoritative), and identical uncompressed sizes + entry counts bound content
   divergence. The verdict does not depend on the unsampled tails.
6. An earlier session note recorded build B's id prefix as `ecf14d49`; the two direct
   captures (`docker images`, `docker rmi`) both read `ecf4113ec10d...`, used here.

## 10. Evidence index

| file | content |
|---|---|
| `management.Dockerfile` | evidence-dir copy, one injected ENV line (blob `7211e2cf`) |
| `management.Dockerfile.dockerignore` | byte-identical allowlist copy (blob `d6abeeb3`) |
| `01-dockerfile-diff.txt` | `git diff --no-index` vs pinned original: exactly one `+` line |
| `02-build-log-epoch-a.txt` | build A log verbatim (42.69 s, one CACHED step) |
| `03-build-log-epoch-b.txt` | build B log verbatim (41.49 s, one CACHED step) |
| `04-layer-diffid-comparison-a-vs-b.txt` | per-layer diff_ids, MATCH/DIFFER, L73 first/last cross-check |
| `05-config-history-analysis.txt` | config blobs, Created/Env/History, image ids, log corroboration |
| `06-wheel-probe-epoch-honoring.txt` | wheel probe: epoch honored at build; digests + zip stamps |
| `07-residual-carrier-analysis.txt` | byte-level carrier decomposition R1–R4 |
| `08-comparison-vs-L73.txt` | input identity + comparison table vs L73 |
| `09-cleanup-verification.txt` | tag removal, inventory delta, protected images, worktree removal |
| `11-images-after-build.txt` | inventory after builds (34 lines incl. l88-v1, parallel lane) |
| `12-images-after-cleanup.txt` | inventory after cleanup (32 lines, zero l86 residue) |

## 11. Handoff note for the orchestrator

- Deliverables are untracked working-tree files; no commits/pushes made by this lane.
- Open question resolved: `ENV SOURCE_DATE_EPOCH` in the management Dockerfile does
  **not** yield digest-stable `--no-cache --load` rebuilds on this toolchain (verdict
  STILL-DIVERGENT; carriers R1–R4). The wheel-build component **is** reproducible under
  the epoch — relevant to any future reproducible-build design for H14.
- The parallel-lane image `nexus-management:l88-v1` remains in the local inventory
  (not this lane's to remove).