# Round 08 — verified publication

Date: 2026-12-03. Source custody, not live operational acceptance.

- Repository/branch: `g-damilano/nexus:feature/web-control-centre-v01`.
- Source commit: `f9825ce2816b689428d3844fa0a546c70a6d6511`.
- Parent: `62d0d6ab8dfdf6752d80a4a77ff4869dd55d435c`.
- Source tree: `184298da14a2d5e67118b134c9cda8326d40891b`.
- `python scripts/verify_github_checkpoint.py`: commit, parent, tree, branch head
  and every changed file matched GitHub readback: **37 paths PASS**, 29 unique
  blobs. Pre-commit checks matched the frozen executable source manifest and
  all **68** packaged/root mirror pairs.
- Main index commit: `e99d63980654494d4f60736436a567648e7dec1c`.
  Changed path: **README.md only**. Exact readback SHA-256:
  `cdfda6531fb4d60003c59062645c69a0f2fcdf13ec10206d3c59322029dbec18`.
  Metadata confirmed no other changed path. Immutable source/receipt/index/test
  links are discoverable from the README.

This completes the source increment's G16 custody obligation previously marked
pending in [round 08](round-08-shared-lifecycle.md). It does not upgrade native
authority, live execution or whole-product gates.

Publication-source replay: **680 passed, 1 retained Windows interface-binding
failure, 5 skipped, 4 reviewed capability deselections**, zero guard events.
Exact 686 selected test IDs, dependency versions and source Git blobs:
`evidence/round08/publication-population.json`. Installed-wheel lifecycle replay:
**151 passed**, zero guard events, observed imports from `installed/nexus/`.
The package bytes were compared with the wheel before replay. These populations
overlap; do not sum them or infer live VPN qualification.

Shared claims, active pins, deferred cleanup, stop/restart fencing, scoped
recovery, canonical redistributed controllers and partial-start rollback are
integrated under the declared fake-process/request tests. No management runtime
controls are enabled. Selected CONNECT remains fail-closed; legacy transport,
Linux interfaces, account setup, actual live service, supported installation/
recovery and full accessibility remain unqualified.

Unrelated CI/probe files and superseded local evidence were preserved. No
infrastructure was started, no repository settings changed, and no runtime code
was merged into main. Next: canonical managed service-control integration with
qualification/impact guards, using this same engine and state model.
