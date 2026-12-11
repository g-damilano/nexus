# Receipt — Image build reproducibility + provenance binding (lane L65, VALIDATE)

Date: 2026-12-11.
Branch: `feature/web-control-centre-v01`.
Scope: closes the smallest named build-side gap — h14 receipt
(`docs/web-control-centre/h14-image-qualification-l47-receipt-20261211.md`) scope item 5
(**build qualification NOT_RUN**) and the L59 memo's "rebuild-and-compare slice is the smallest
candidate". This is a **local build observation only**; it is not H14 closure (see Non-claims).
Orchestrator is sole committer: **no commits, no pushes** by L65.

## Pin + worktree isolation record

- HEAD pin at lane start (`git rev-parse HEAD`): `147923668f9ca32c94112780d7dec3f6349b0c1b`
  (evidence 01). The main tree had dirty files from concurrent lanes and its HEAD advanced to
  `2b687921` **during** the lane; L65 built exclusively from two **detached worktrees** created at
  the recorded pin, so no live-tree state entered any build:
  - A: `H:\nexus-l65-wt-a` → tag `nexus-management:l65-r1`
  - B: `H:\nexus-l65-wt-b` → tag `nexus-management:l65-r2`
- Both worktree HEADs verified equal to the pin before building; build-context blob hashes
  identical across A, B and the repo HEAD blob (evidence 01): `docker/management.Dockerfile`
  `bc0596c6…`, `docker/management.Dockerfile.dockerignore` `d6abeeb3…`, `pyproject.toml`
  `ebf7829a…` — the Dockerfile/dockerignore hashes match the L60 receipt (unchanged since
  e17721d8).
- Pre-existing worktrees (baseline-l41, campaign, fullsuite-l44, fullsuite, and l66 appearing
  mid-lane) and all pre-existing docker images/containers were untouched.

## Build recipe reference

Identical to the L60 build recipe (evidence `upgrade-rollback-h02-l60-20261211/02-build-v2.txt`):
`docker build -f docker/management.Dockerfile -t nexus-management:<tag> .` with context = detached
worktree at the pinned commit. **No build args**, no secrets. Docker client/server 29.10.1
(Windows, Docker Desktop — approximation disclosed below). Logs captured via cmd redirection to
avoid the PowerShell stderr-wrapper artifact L60 documented (evidence 02, 03; both exit 0).

## Reproducibility verdict (observed)

| Element | r1 (from A) | r2 (from B) | Match |
|---|---|---|---|
| Base image | `python:3.12.10-slim-bookworm@sha256:fd95fa22…1588db` | same | YES |
| Platform manifest | `sha256:15b4c824838e29bdd63303ea56ed526284a22e5d3f2e492ca2a06be2b103f543` | same | **YES** |
| Config | `sha256:29c42e9dc77950405e6efa60e0a5a13b8bd3469907fa53e7f405248968ce1076` | same | **YES** |
| Attestation manifest | `sha256:2d483059a6d89e64bdabbb037f2148f2d4f00678368d6afb971f3d06efb81167` | `sha256:fbfee5fd6d860372d46f4f8aa66c32aa5e780475f95d24b8f44587d802032761` | **NO** |
| Manifest list (= image ID) | `sha256:64e70d7ba7c366399c3d52d8be8953342eea81aebca1ed2b654e0b373b9bf576` | `sha256:86558a9beaa095e25f5651b7075b79a5002affabd73d17b5eb776c1385a9e86b` | **NO** |
| RootFS layers (inspect) | 10 layers, `ace34d1d…` → `5f70bf18…` | identical list | YES |
| Config fields / Created | USER 10001:10001, entrypoint `nexus-management --container-gateway`; Created `2026-12-11T05:25:58.998340184Z` | identical | YES |
| Local build record | Ref `y3asz9e0fuys0n8wr0pucb4jm` @ 05:26:09.757Z | Ref `wvyjxq9e9qr13b7r1uyr5eol7` @ 05:32:27.202Z | NO (distinct invocations) |

**Verdict (observed, honest):**
1. **Platform content reproducibility: PASS (observed)** — two independent worktree builds of the
   same commit produced identical platform manifest and config digests (**config matches →
   content equivalence**) and identical layer lists.
2. **Manifest-list reproducibility: NOT observed** — the manifest-list digests differ, and the
   only differing exported element is the **per-build attestation/provenance manifest**. Inferred
   (not field-verified): BuildKit's default provenance attestation embeds per-build invocation
   metadata. Raw attestation content could not be retrieved: `docker buildx imagetools inspect
   --raw` and `docker manifest inspect` refuse local-only (never-pushed) tags
   ("pull access denied / insufficient_scope") — recorded as a limitation.
3. **Cache disclosure (material caveat):** r2 was a **fully cached** build (all six Dockerfile
   steps CACHED); its platform identity derives from r1's cached, content-addressed layers — not
   from independent recomputation. r1 itself hit cache on two steps (`WORKDIR`, `COPY pyproject/README`)
   from the earlier L60 build (unchanged content); `COPY src/nexus` + pip install ran fresh in r1
   (wheel `nexus_router-0.1.0…whl` sha256 `e6c44e2e…`, size 318786 — differs from L60's `1327341f…`
   because source changed between e17721d8 and this pin; both L65 builds agree with each other).
   A `--no-cache` recomputation build was **not** run in this slice, so byte-level determinism of
   recomputation (e.g., embedded wheel timestamps) is **not established** here.

## Provenance binding (evidence 05)

| Binding field | r1 | r2 |
|---|---|---|
| Worktree / HEAD verified | `H:\nexus-l65-wt-a` @ `14792366…b0c1b` | `H:\nexus-l65-wt-b` @ `14792366…b0c1b` |
| Dockerfile blob | `bc0596c6011f04c1bb79dbd3ffd5f6b6d2c2d5fd` | same |
| Dockerfile.dockerignore blob | `d6abeeb35e61263c440d3d069a00f4d49e17c412` | same |
| pyproject.toml blob | `ebf7829ab9023eba257754ed3af471801482f5b2` | same |
| Build args | none | none |
| Base digest | `sha256:fd95fa22…1588db` | same |
| Build window (+01:00) | 06:25:34.094 → 06:26:12, exit 0 | 06:32:21.479 → 06:32:29, exit 0 |
| Image → commit binding | platform+config digests above bound to the pin via verified worktree HEAD + blob hashes at build time | same |

Binding is to the **local daemon's records**; nothing was pushed to a registry, so no externally
verifiable attestation exists for these tags.

## Cleanup verification (evidence 06)

- Both worktrees removed (`git worktree remove --force`, exit 0); directories absent; no
  nexus-l65 entries in `git worktree list`.
- Both tags removed (`docker rmi nexus-management:l65-r1 nexus-management:l65-r2`, exit 0,
  "Deleted" lines for both manifest-list digests); `l60-v2` (`19d54e1969b1`) and `development`
  (`c5796335857b`) verified **unchanged**; zero `l65` image matches; no dangling images; no prune run.
- No nexus-l65 containers/volumes/networks (none were created — builds only, no ports touched).
- Preview continuity: `4e3fe5827e9c`, `Up 5 hours`, `127.0.0.1:8765->8766/tcp`, GET `/health` →
  200 `{"management": "available"}` at 2026-12-11T07:04:24+01:00 (read-only; one GET, no login).

## Non-claims (no overclaim)

- **No H14 closure.** Local build reproducibility observed at platform level does **not** qualify
  the qualified-image chain: the qualified image `c5796335857b` was not rebuilt or re-bound here,
  and its image→commit correspondence remains as L47c recorded (assumed era-based, not hash-proven).
  H14 item 5's full build-side qualification (including recomputation determinism and target-host
  builds) remains open.
- **Register/status/ledger untouched:** `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`,
  ledger files, `src/`, `nexus/`, `tests/` not modified by this lane.
- **Host approximation disclosed:** Windows + Docker Desktop (docker 29.10.1), not the deployment
  targets (qualified Linux native / Docker-Compose per ND-01–09). No live deployment, no VPN, no
  runtime execution in this slice.
- No registry publication; attestation behavior observed is BuildKit default-provenance behavior on
  this host only.

## NOT_RUN list (honest)

- `--no-cache` recomputation build (true rebuild determinism, e.g., wheel timestamps) — not run.
- Raw attestation content diff (local-only tags refused by imagetools/manifest inspect).
- Cross-host / cross-daemon reproducibility (single host, single daemon).
- Re-binding or rebuilding of the qualified image `c5796335857b`.
- Any registry push/publish or externally verifiable provenance.

## Credential-scan status

Pattern scan over the evidence directory (assignment patterns password/secret/bearer/api-key/
token, JWT-shaped strings, long base64/hex runs): **no credential literals**. 53 long alphanumeric
runs = 52 hex digests (git/image/wheel sha256) + 1 pip ephemeral wheel-cache path from inside the
build container. No bootstrap tokens printed, persisted, or referenced (evidence 06 §5).

## Evidence index

`docs/web-control-centre/evidence/image-reproducibility-l65-20261211/`:
`01-precheck-worktree-isolation.txt`, `02-build-log-r1.txt`, `03-build-log-r2.txt`,
`04-reproducibility-comparison.txt`, `05-provenance-binding.txt`, `06-cleanup-verification.txt`.
