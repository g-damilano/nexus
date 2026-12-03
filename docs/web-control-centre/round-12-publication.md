# Round 12 — verified publication

Date: 2026-12-03. Source custody and offline execution, not live qualification.

- Feature source: `cff45d819d70e4a0fe4017ce1216eed74b9ceb14`.
- Parent: `15cc6102de90dc57b9043448e2ad8871ea10376e`.
- Tree: `c497d8804b265b26c729549ecd054fe87429b9a2`.
- Exact GitHub readback: **78 changed paths PASS**, 69 unique blobs; commit,
  parent, tree and feature head matched. See `evidence/round12/source-readback.json`.
- Pre-commit checks matched **157** executable manifest inputs and **73**
  packaged/root mirror pairs. Raw Git, frozen, wheel and installed package
  bytes matched exactly under command-local LF archive settings.
- Main index: `28fc33595a274231747bd8666cbceaeb045654ac`.
  Changed path: **README.md only**, verified by metadata and exact byte readback.
  README SHA-256:
  `e4a2d97dcc1bd5f670ce1c31d7f8ba0a8c451f68a11cd812c98e0f3532f41049`.
  See `evidence/round12/main-index-readback.json`.

Independent custody review also matched **78 paths / 69 unique remote blobs**,
**157/157** executable manifest identities, all **9 changed mirror pairs** and
**16/16** final browser-asset hashes against raw Git bytes. It independently
confirmed the README-only main commit and immutable source link. Pilot assets
were correctly excluded from final-source claims. Asset URL normalization and
an unavailable local main object required verification-harness corrections;
main was checked remotely. No content mismatch was found. This custody pass
did not execute application tests.

This completes the source increment's G16 custody obligation. Native method
authority, complete G17 and whole-product acceptance are not upgraded.

Delivered: explicit managed import for one bare `auth-user-pass` directive,
without credential-file access, unsafe directive relaxation or implicit selection;
guided encrypted account setup; typed trusted per-endpoint acquisition
orchestration with current authorization/input/route/freshness checks, verified
cleanup and proof publication. Certificate-only evidence remains compatible.

Two independent negative controls proved quarantining a probe alone did not
prevent a peer's cached proof from admitting Start. A canonical activation fence
now blocks Start/Reconnect until acquisition resources settle, while preserving
Stop. The two original assertions pass unchanged; the failed manager source is
reconstructable from the checked reverse patch and hashes.

Final frozen regression: **1284 passed, 1 retained Windows interface-binding
failure, 5 skipped, 4 existing capability deselections**, zero guard events.
Selected population: **1290**. Installed wheel: **608 passed**, zero guard events,
verified package bytes and installed imports. Installed browser: **5 managed
onboarding**, **7 account**, **16 control** scenarios passed. Twelve responsive
captures plus prior twenty import/editor render checks passed scoped heuristics;
installation identity/key and old recovery behavior were preserved. Populations
overlap; do not sum them. The outer orchestration timeout and bounded recovery
are recorded, not presented as a target assertion failure or extra coverage.

**No concrete platform probe driver is implemented in this increment**, and
OS isolation is unqualified.
Adapter declarations and positive test observations are trusted/fake fixtures,
not acquired live authentication/tunnel/DNS/traffic evidence. Default bootstrap
remains management-only. Legacy default-route fallback is not qualifying evidence.

Actual isolated driver/service qualification, supported installation/recovery,
verified availability/history and full accessibility remain open. No live VPN,
release, deployment, infrastructure start, repository setting change or runtime
merge into main occurred. Unrelated CI/probe files and local tracked logs remain
preserved unstaged. Private state, keys, logs and browser profiles were excluded.

See [round 12](round-12-onboarding-acquisition.md) for exact reproduction,
negative-control history, source/package/browser manifests and next frontier.
