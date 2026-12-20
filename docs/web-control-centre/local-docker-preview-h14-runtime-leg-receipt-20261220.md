# LOCAL-DOCKER preview H14 runtime-leg guard qualification receipt (2026-12-20)

Bounded slice: in-container guard-leg qualification of `docker/run-runtime.sh`
in the real Debian runtime image built from `docker/Dockerfile.debian`.
Owner-authorized per the 2026-12-10 scope revision
(remaining-slice-ledger-20261209.md line 79): image-level docker build/run
and in-container run-runtime.sh execution are authorized on this host.
Records guard-leg evidence only; NOT an H14 closure; closes no HOLD gate.

## Scope and constraints

- Build target: `docker/Dockerfile.debian` (full runtime image; installs
  `docker/run-runtime.sh` via `install -m 755` as
  `/usr/local/bin/nexus-run-runtime`, Dockerfile line 54). Tag
  `nexus-runtime:development`. ONE build attempt; no retry needed.
- Guard-only legs: both guard paths exit BEFORE
  `exec python -m nexus.runtime_service`, so no VPN runtime ever starts.
  - Leg A — missing-config guard: default `NEXUS_CONFIG=/etc/nexus/config.json`
    absent in the fresh image -> expect exit 1 + exact stderr message.
  - Leg B — regions-dir guard: dummy config `/tmp/cfg.json` (contents `{}`,
    inside the throwaway `--rm` container only) +
    `NEXUS_REGIONS_DIR=/nonexistent-dir` -> expect exit 1 + exact stderr.
- NOT in scope: config-present runtime leg (would attempt VPN); any H14
  closure claim; any git operation; any volume operation; any port exposure;
  touching other containers.
- Zero VPN/network/volume side effects: both legs exit before runtime;
  every `docker run` used `--rm` with no `-v`/`--mount`/`-p` flags.

## Actions executed

1. Preflight (01-preflight.txt): Docker 29.10.1; `nexus-runtime:development`
   confirmed ABSENT prior to build; protected containers recorded
   (`nexus-preview` fc777e240479 Up, `nexus-audit-password-first-20261213`
   75989ba86672 Up, `nexus-audit-945d80bc-manual` 80319c6d07d5 Up);
   build inputs verified (Dockerfile.debian 1857 bytes, run-runtime.sh
   676 bytes, .dockerignore present).
2. Build (02-build.txt + 02-build-raw.log): `docker build -f
   docker/Dockerfile.debian -t nexus-runtime:development .` — ONE attempt,
   02:49:50 -> 02:56:01 +01:00 = 370s (6m10s), exit 0. Image ID
   `sha256:ebd90549716b532286187521c39f202d62c95e0e06246f694fd1ee4c505ae43b`,
   1.17GB.
3. Leg A (03-leg-a-missing-config.txt + leg-a.stdout/stderr.txt):
   `docker run --rm --entrypoint /usr/local/bin/nexus-run-runtime
   nexus-runtime:development` -> stdout EMPTY, stderr
   `[nexus-run-runtime] Configuration file not found: /etc/nexus/config.json`,
   exit code 1. PASS. Guard fired before `mkdir -p` and before
   `exec python -m nexus.runtime_service`.
4. Leg B (04-leg-b-regions-dir.txt + leg-b.stdout/stderr.txt):
   `docker run --rm --entrypoint /bin/bash nexus-runtime:development -c
   "echo '{}' > /tmp/cfg.json; NEXUS_CONFIG=/tmp/cfg.json
   NEXUS_REGIONS_DIR=/nonexistent-dir nexus-run-runtime; echo EXIT=$?"`
   -> guard exit code 1 (captured in-container as `EXIT=1`), stderr
   `[nexus-run-runtime] Regions directory not found: /nonexistent-dir`.
   PASS. The `docker run` wrapper exit 0 is an artifact of the
   tasking-specified trailing `echo EXIT=$?` (always exits 0); the guard's
   actual exit status (1) is the value captured in stdout. Recorded honestly.
   Dummy config `/tmp/cfg.json` died with the `--rm` container.
5. Postflight (05-postflight.txt): `docker ps -a --filter
   ancestor=nexus-runtime:development` EMPTY (both --rm runs auto-removed;
   no residue). Volume count pre 83 -> post 84 (the +1 is a concurrent
   actor's, NOT this slice — no -v/--mount anywhere in this slice's command
   inventory). Audit containers UNCHANGED (both Up 6 days, same IDs).
   `nexus-preview` state changed during the build window — NOT by this slice
   (same ID fc777e240479, exited cleanly 0 at 02:55:04 +01:00; successor
   `nexus-preview-h17` 7415b7229f63 created 4s later by the concurrent H17
   lane; full attribution in 05-postflight.txt). Flagged to parent.

## Result: guard legs PASS as observed

- `docker/run-runtime.sh` ships in the real Debian runtime image and is
  executable in-container (Dockerfile line 54 `install -m 755` works).
- Leg A (missing-config guard): PASS — exit 1 + exact expected stderr.
- Leg B (regions-dir guard): PASS — guard exit 1 + exact expected stderr.
- Zero VPN/runtime side effects: both legs exit BEFORE
  `exec python -m nexus.runtime_service`; no runtime_service, tunnel,
  interface, route, port, or volume touched by this slice.

## Scope boundaries

- H14 guard-leg evidence ONLY. NOT an H14 closure claim. No gate closed.
- The config-present runtime leg (actual `nexus.runtime_service` execution)
  REMAINS GATED — it would attempt VPN operation and was explicitly out of
  scope; it was not run.
- No VPN attempted anywhere in this slice. No volume, port, git, or lifecycle
  operation performed by this slice on any container.
- Per AGENTS.md: no method certification or human acceptance by inference;
  deployment/live and native-method holds remain separate and unaffected.
- No source change; docs-only increment. No push, no merge, no release.

## Evidence

`H:\NexusQualification\local-docker-preview\preview-h14-runtime-leg-20261220\`
(7 files + 4 raw sub-files): 00-readme.md, 01-preflight.txt, 02-build.txt,
02-build-raw.log, 03-leg-a-missing-config.txt, leg-a.stdout.txt,
leg-a.stderr.txt, 04-leg-b-regions-dir.txt, leg-b.stdout.txt,
leg-b.stderr.txt, 05-postflight.txt, 06-conclusion.md.