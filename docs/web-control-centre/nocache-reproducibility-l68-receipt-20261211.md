# Receipt — `--no-cache` recomputation reproducibility (lane L68, VALIDATE)

Date: 2026-12-11.
Branch: `feature/web-control-centre-v01`.
Scope: closes the exact gap L65 disclosed — its r2 build was **fully cached** (platform identity
was cache-reuse of r1's content-addressed layers, not independent recomputation), and L65 recorded
the `--no-cache` recomputation build as **NOT_RUN**. This slice attempted that build under
independent recomputation. Orchestrator is sole committer: **no commits, no pushes** by L68.

## Headline verdict (observed)

**Slice INVALIDATED.** The `--no-cache` build was executed and exited 0, but the log shows build
step `#5 [2/7] WORKDIR /build` as **CACHED** despite `--no-cache` (evidence 02, lines 19–20). Per
the lane directive ("every step must show NO CACHED marker for build steps — if any step is cached,
the slice is invalidated; record honestly and stop"), the reproducibility-verdict flow stopped at
that rule. **No PASS/FAIL verdict is asserted about recomputation determinism.** Cleanup was still
performed in full (mandatory zero-residue). L65's `--no-cache` NOT_RUN item **remains open**.

## Pin + worktree isolation record (evidence 00, 00b, 01)

- HEAD pin at lane start (`git rev-parse HEAD`): `3f4c643b81313735b494f647c27db13ede875c9f`.
  Dispatch expected `5cea65a2` or later docs-only; actual HEAD is `3f4c643b` (L64 ND-04 contract
  commit). Recorded honestly. `git diff --stat 14792366..3f4c643b` touches **only** `docs/`,
  `scripts/`, `tests/` — no build-context input changed.
- Build-context identity **verified byte-identical** between the lane-start pin and L65's pin
  `147923668f9ca32c94112780d7dec3f6349b0c1b`: `src/nexus` tree `94f5be6d…`, `pyproject.toml`
  `ebf7829a…` (== L65 record), `README.md` `9949060b…`, `docker/management.Dockerfile`
  `bc0596c6…` (== L65 record), `.dockerignore` `d6abeeb3…` (== L65 record). So building at the
  lane-start pin is an independent recomputation of the same content L65 built; comparison against
  L65 values would have been valid on content grounds.
- Scratch worktree: `H:\nexus-l68-wt`, detached at the pin; HEAD verified equal to the pin before
  building; `git status --porcelain` empty; blob hashes recomputed from the checked-out files match.
- Main tree had dirty files from concurrent lanes (L63/L64) and its HEAD advanced repeatedly during
  the lane (`3f4c643b` → `39a2c1e0` → `6a174d2e` → `4b50f056`); **no live-tree state entered the
  build**. Pre-existing worktrees untouched; `nexus-l67-wt` was removed by its own lane mid-campaign
  (noted in evidence 05 for transparency).

## Build command + no-CACHED verification (evidence 02)

- Exact command, run from `H:\nexus-l68-wt` with cmd redirection (L60/L65 technique to avoid the
  PowerShell stderr-wrapper artifact):
  `docker build --no-cache -f docker/management.Dockerfile -t nexus-management:l68-nc .`
  No build args, no secrets; Docker client/server 29.10.1, driver `desktop-linux`.
- Window: 2026-12-11T07:43:21.844 → 07:44:05.994 (+01:00), ~44.2s, **exit 0**. Context 1.14MB
  transferred (same size as L65's builds).
- **no-CACHED verification: FAILED.** Step `#5 [2/7] WORKDIR /build` shows `CACHED` despite
  `--no-cache`. All content-bearing steps were fresh: `#6` COPY pyproject/README (DONE 1.3s),
  `#7` COPY src/nexus (DONE 1.4s), `#8` pip install (DONE 13.5s — full dependency re-download,
  fresh wheel), `#9` useradd/groupadd (DONE 3.9s), `#10` WORKDIR /var/lib/nexus (DONE 1.4s).
- The cause of the daemon honoring `--no-cache` for every step except a `WORKDIR` metadata step is
  **not investigated here** (stop-rule); recorded as observed host behavior on docker 29.10.1 /
  Docker Desktop.

## Comparison vs L65 r1/r2 — RECORD ONLY, no verdict (evidence 03)

Because the slice was invalidated by the stop-rule, no reproducibility verdict is made. Observed
values, recorded for the orchestrator (L65 references from
`evidence/image-reproducibility-l65-20261211/04-reproducibility-comparison.txt`):

| Element | L65 r1/r2 | l68-nc (--no-cache attempt) | match |
|---|---|---|---|
| Base image | `python:3.12.10-slim-bookworm@sha256:fd95fa22…1588db` | same (full `fd95fa221297…1588db`, log #4) | YES |
| Platform manifest | `sha256:15b4c824…103f543` | `sha256:52299d95…428559c` | NO |
| Config | `sha256:29c42e9d…e1076` | `sha256:f284e4c0…daebc16d` | NO |
| Attestation manifest | `2d483059…` / `fbfee5fd…` | `dd6f109e…2f2da5a` | NO (per-build element) |
| Manifest list (image id) | `64e70d7b…` / `86558a9b…` | `13dd62d9…1f5a4f` | NO (per-build element) |
| Wheel (fresh in this build) | `e6c44e2e…` size 318786 | `e466fefe…` size 318786 | NO (same size, different bytes) |

Honest reading (labeled inference, not a claim): the recomputed wheel differs byte-wise from L65
r1's at identical size — consistent with L65's disclosed concern about embedded timestamps in
recomputation. But because step #5 was cache-reused, this build was **not** a fully independent
recomputation, so the digest differences cannot be attributed to recomputation nondeterminism
alone. A layer-by-layer rootFS diff was not performed (stopped by the rule; and L65 showed
local-only tags refuse `imagetools`/`manifest` inspect). Nothing is papered over: the slice
neither passes nor fails the recomputation question — it did not run.

## Provenance binding (evidence 04)

Worktree `H:\nexus-l68-wt` @ `3f4c643b…` (verified pre-build, clean); Dockerfile blob
`bc0596c6…`, dockerignore `d6abeeb3…`, pyproject `ebf7829a…`, README `9949060b…`, src tree
`94f5be6d…` — all == L65-pin blobs; zero build args; base digest `fd95fa22…1588db`; exported
manifest `52299d95…`, config `f284e4c0…`, attestation `dd6f109e…`, manifest list `13dd62d9…`;
in-container wheel `nexus_router-0.1.0-py3-none-any.whl` size 318786 sha256 `e466fefe…`. Binding
is to the local daemon's records only; nothing pushed. The pin→content binding is verified at the
source level, but the platform digest lineage includes one cache-reused step — do not treat this
record as closing the recomputation question.

## Cleanup verification (evidence 05)

- Worktree removed: `git worktree remove --force H:\nexus-l68-wt` exit 0; directory absent; no
  `nexus-l68` entry in `git worktree list`.
- Tag removed: `docker rmi nexus-management:l68-nc` exit 0 — "Untagged" + "Deleted:
  sha256:13dd62d9…1f5a4f". `nexus-management:development` (`c5796335857b`) and
  `nexus-management:l60-v2` (`19d54e1969b1`) verified unchanged; no other image touched.
- Dangling images: zero at baseline, zero post-build, zero post-rmi — the build created **no**
  dangling image, so none was removed; no prune run anywhere.
- Zero l68 residue: `docker images`, `docker ps -a`, `docker volume ls`, `docker network ls`
  filtered for `l68` → **0 matches** each (builds only; no containers/volumes/networks created).
- Preview continuity (read-only, one GET, no login): container `4e3fe5827e9c`
  (`nexus-management:development`, Up, `127.0.0.1:8765->8766/tcp`) unchanged;
  GET `/health` at 2026-12-11T07:56:33+01:00 → **200** `{"management": "available"}`.

## Non-claims (no overclaim)

- **No H14 closure.** Local build observations do not qualify the qualified-image chain; the
  qualified image `c5796335857b` was not rebuilt or re-bound here. No live deployment, no VPN, no
  runtime execution.
- **No reproducibility verdict from this slice** — the no-cache rule fired and the flow stopped;
  L65's NOT_RUN items (`--no-cache` recomputation determinism, raw attestation diff, cross-host
  reproducibility) all remain open.
- Register/status/ledger untouched: `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, ledger
  files, other lanes' receipts/evidence, `src/`, `nexus/`, `tests/`, `scripts/` not modified by
  this lane. Windows/Docker Desktop host (docker 29.10.1), not the ND-01–09 deployment targets.
- No registry publication; attestation behavior observed is BuildKit default-provenance on this host.

## Credential-scan status (evidence 06)

Pattern scan (password/secret/bearer/api-key/token, JWT-shaped, AWS-key, private-key blocks):
**no credential literals**. One `secret` match = the word inside the negative statement "no
--build-arg, no secrets" (false positive). 40 unique long alphanumeric runs classified: 28 sha256
digests + 7 git SHAs + 4 pre-existing docker volume/network name identifiers + 1 pip ephemeral
wheel-cache path hash from inside the build container.

## Evidence index

`docs/web-control-centre/evidence/nocache-reproducibility-l68-20261211/`:
`00-docker-baseline-before.txt`, `00b-postbuild-state.txt`, `01-precheck-worktree-isolation.txt`,
`02-build-log-nc.txt`, `03-comparison-vs-L65-record-only.txt`, `04-provenance-binding.txt`,
`05-cleanup-verification.txt`, `06-credential-scan.txt`.