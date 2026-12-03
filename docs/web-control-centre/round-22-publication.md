# Round 22 — environment blocker publication

Date: 2026-12-03. Documentation/evidence only; requested Linux execution blocked.

- Receipt: `a1e78215c5e476bc391c824a0ca95c19d1b81d43`.
- Parent: `ee37328e61081fcd68f2e27c0b5ca50d7de0ca46`.
- Exact GitHub readback: **4 changed paths / 4 unique blobs PASS**;
  see `evidence/round22/source-readback.json`.
- Main README-only index: `1ecc922c2642a723bfcdaaf680b6c0aded7085b7`,
  parent `dd81dcaaf3e37fb18b264b3852fddc173177359e`.
  Exact byte readback PASS, SHA-256
  `154b501b2d25b0a2c6659cd120702bbe08c050306b1df44a98ba5f49206bd9bc`.
  Four immutable file links; see `evidence/round22/main-index-readback.json`.

Read-only checks: Docker CLI not on PATH; Podman 6.1.1 has one stopped WSL
machine; no running WSL distribution. Existing machine/distribution inventory
and SSH connection details remain private. No engine endpoint, remote SSH host,
image/container, machine or service was started or modified.

Fresh Windows packaging/bootstrap replay: **50 passed / 1 skipped**, zero guard
events. The skip preserves permission-scope limits. This is not Linux
installation, browser or persistent-restart acceptance. No runtime/test/installer/
UI/source-mirror change, functional-development or convergence credit.

Required user decision: authorize creation/start of a dedicated Nexus-only
Podman/WSL test machine, or supply an already-running authorized isolated Linux
target. Do not start unrelated stopped workloads by inference. The requested
Linux journey is NOT_RUN; existing native/full G17/platform/product holds remain.

Source/index readback is single-agent custody, not independent review or human
acceptance. This follow-up and adopted reports require exact readback separately.
G16 may pass for the blocker record only, not its blocked execution. No merge,
deployment, release, host/VPN/settings changes or unrelated-work deletion.
