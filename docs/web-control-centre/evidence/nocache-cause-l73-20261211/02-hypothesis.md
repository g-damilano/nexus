L73 HYPOTHESIS NOTE — why `WORKDIR` shows CACHED under `--no-cache` on this host
Lane: L73 (VALIDATE). Date: 2026-12-11. Host: Docker Desktop 29.10.1, buildx v0.39.0,
BuildKit v0.35.1 (docker driver "desktop-linux", containerd snapshotter).

== OBSERVED PHENOMENON (the question L73 was dispatched to answer) ==
L68's `docker build --no-cache` log showed step #5 [2/7] WORKDIR /build as CACHED while all
content steps (COPY x2, pip install, useradd) ran fresh, and #10 WORKDIR /var/lib/nexus ran
fresh. L68 stopped at its rule with the cause uninvestigated. L73 reproduced the identical
pattern under the stronger isolation attempt `docker buildx build --no-cache --load`
(file 03, lines 19-20: #5 CACHED; #6-#10 all fresh DONE).

== HYPOTHESIS (formed from upstream sources, then source-verified at the exact bundled version) ==
H1: BuildKit's `--no-cache` does not mark ALL Dockerfile-generated ops ignore-cache. In
BuildKit v0.35.1 the `llb.IgnoreCache` flag is applied only to RUN ops and COPY/ADD ops;
the WORKDIR op (an `llb.Mkdir` File op) does NOT receive it. An op without IgnoreCache can
still match an existing cache record when its input digests are unchanged, so WORKDIR steps
whose parent chain is stable (here: the base image digest) remain CACHED under --no-cache.
Steps whose parent chain includes a forced re-run (new digest) cannot match and run fresh.

H2: "CACHED" in BuildKit does not necessarily mean byte-cache reuse of a prior identical
result; per moby/buildkit#5644 (tonistiigi) it can mean "this step did not need to run".
For the WORKDIR mkdir op here, a cache RECORD match occurs (result loaded), so the semantic
distinction is secondary — the step simply is not re-executed.

== SOURCE VERIFICATION (moby/buildkit tag v0.35.1 — the version bundled with this Docker Desktop) ==
Fetched from raw.githubusercontent.com/moby/buildkit/v0.35.1 (2026-12-11):

1. frontend/dockerfile/dockerfile2llb/convert.go
   - line 512-514: per-stage `ds.ignoreCache = dctx.opt.Client.IsNoCache(st.Name)`
     (frontend/dockerui/config.go: no-cache option with empty value => ignoreCache=[] means
     ALL stages; IsNoCache returns true when ignoreCache != nil and empty).
   - line 1500-1501 (inside `dispatchRun`): `if d.ignoreCache { opt = append(opt, llb.IgnoreCache) }`
     => RUN ops get IgnoreCache.
   - lines 1597-1654 (`dispatchWorkdir`): when commit=true and wd != "/", emits
     `d.state.File(llb.Mkdir(wd, 0755, mkdirOpt...), ...)` with mkdirOpt = WithParents(true)
     [+WithUser if set] [+WithCreatedTime if epoch set]. NO llb.IgnoreCache is appended —
     WORKDIR ops are never marked ignore-cache, at any BuildKit version checked (master too).

2. frontend/dockerfile/dockerfile2llb/convert_copy.go
   - lines 334-336: `if d.ignoreCache { fileOpt = append(fileOpt, llb.IgnoreCache) }`
     => COPY/ADD ops get IgnoreCache.

3. solver/edge.go (cache-match mechanics)
   - lines 199-205 (`probeCache`): `if e.op.IgnoreCache() { return false }` — an op marked
     IgnoreCache never queries cache records. Ops WITHOUT the flag do query and can match.
   - line 588: root edges with IgnoreCache skip cache queries entirely.
   - lines 641-650 (`processExecReq`): after execution, cache keys are NOT exposed to
     consumers when `e.op.IgnoreCache()` — comment verbatim: "Skipped on cache load where the
     loaded record's key is in e.keys already, and for ignore-cache so that consumers cannot
     match cache records through a dependency that was itself forced to re-run."

=> Mechanism chain for this Dockerfile (7 steps: FROM, WORKDIR /build, COPY, COPY, RUN pip,
   RUN useradd, WORKDIR /var/lib/nexus; ENV is metadata-only, no op, no step):
   - #5 WORKDIR /build: parent = base image state (python:3.12.10-slim-bookworm@sha256:fd95fa22...1588db,
     digest-stable across all builds) + metadata-only ENV. Mkdir op WITHOUT IgnoreCache =>
     cache key stable => matches records left by earlier builds (L60/L65/L68 all hit this same
     record) => CACHED, result reused, step not re-executed.
   - #6/#7 COPY: IgnoreCache set => never match => fresh (observed).
   - #8 RUN pip: IgnoreCache set => fresh (observed; full dependency re-download).
   - #9 RUN useradd: IgnoreCache set => fresh (observed).
   - #10 WORKDIR /var/lib/nexus: parent chain now includes the forced re-runs (#6-#9) whose
     digests are new per build, and per edge.go:648 forced-rerun deps do not expose keys to
     consumers => no matchable record => fresh (observed). This explains the L68 diagnostic
     clue that the two WORKDIR steps behaved differently.

== CONSISTENCY WITH UPSTREAM DISCUSSIONS (recorded earlier in the lane) ==
- docker/buildx#2387 (locked): users report --no-cache not fully effective; thaJeztah
  (2023-07-31): BuildKit skips cache for some steps (e.g. RUN) but may still use cache for
  others after re-verifying checksums; `DOCKER_BUILDKIT=0` suggested as workaround.
- docker/buildx#2525: main tracking issue referenced by #2387.
- moby/buildkit#5644 (tonistiigi): "CACHED" in BuildKit can mean "this step did not need to
  run", not necessarily cache reuse.
- moby/buildkit#4437: --no-cache always invalidates COPY/ADD (different angle; consistent
  with convert_copy.go above).
- BuildKit master `convert.go` `dispatchWorkdir` behaves the same as v0.35.1 (Mkdir File op,
  no IgnoreCache) — the behavior is not version-specific to old releases.

== EMPIRICAL CONFIRMATION ON THIS HOST (file 03) ==
`docker buildx build --no-cache --load` produced exactly ONE CACHED step (#5 WORKDIR /build)
and zero cached CONTENT steps (COPY x2, RUN x2 all fresh, full pip re-download, fresh wheel).
This matches H1 precisely: only the non-IgnoreCache op type (WORKDIR, with stable parent
digest) cached; every IgnoreCache-marked op type re-ran.

== LIMITS OF THE HYPOTHESIS STATEMENT ==
- The exact cache RECORD that #5 matched was not enumerated (build cache internals are not
  exposed via the CLI without debug tooling); the match is inferred from the code path plus
  the observed CACHED result and stable parent digest.
- Whether the reused mkdir result contributes a byte-identical rootfs layer in the final image
  was not directly verifiable (L65 recorded only first/last layer digests; middle layers of
  L65/L68 images are no longer available). The mkdir layer content (directory entry /build,
  mode 0755) is deterministic by construction.
- No claim is made about Docker Desktop's internal wiring beyond the observed builder
  (docker driver => daemon BuildKit v0.35.1) and the source-level behavior at that version tag.