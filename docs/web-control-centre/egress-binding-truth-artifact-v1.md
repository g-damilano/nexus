# A05 — early immutable diagnostic candidate

**LOCAL_ONLY; ready for exact scoped review before broad affected regression.**
Application/source commit `ef55842c75b401aedaf327fa194ca68d44ced0ff`;
[core contract/results](egress-binding-truth-core-v1.md),
[custody](evidence/egress-binding-truth-v1/candidate1-custody.json),
[artifact evidence](evidence/egress-binding-truth-v1/artifact-validation.json).

- Canonical source:
  `G:/NexusQualification/egress-binding-truth-runtime/candidate1-source-raw`
- Installed:
  `G:/NexusQualification/egress-binding-truth-runtime/candidate1-installed`
- Wheel:
  `G:/NexusQualification/egress-binding-truth-runtime/candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl`
- Wheel SHA256:
  `3ae7d561fe0415bb6f6ca6d88541e7240392d1a8ef1b2619a914e95f7d7b2ef8`
- Raw92-file package manifest SHA256:
  `d589dd01a403acacaca45c0a006ba49b0320e358bdfe5d3ace5713d7a4c2fc0c`
- Complete2,602-file raw-Git source proof SHA256:
  `24756cd4b25a7dbf6c8d3f3b2782aa7c3d9adfb1207d49f95e8f8a03b17d9cc2`

Both archive flags were used: `core.autocrlf=false`, `core.eol=lf`.
Every archived file's raw Git blob identity matched the exact source commit
before build; separate disposable build copy matched too. Source proof remains
at the declared G: path and reconstructs from exact Git source/declared command.
No existing candidate was normalized/overwritten to pass a check.

The source core **30 passed in8.40s**, and the installed own-core population
**30 passed in8.48s, exit0, zero guard events**. The latter uses the same frozen
tests, corrected supported-capability fixture and unchanged original external
counterexample, original safe launcher and installed-import seam only; it is
not the1194 suite. Before/after, all2,602 raw source blobs, all92 src/root/wheel/
installed pairs and all5 registrations match. Other90 package files, including
strict namespace paths/UI/assets, remain parent raw LF; working binary mirrors
are equal.

First installed core also passed30 in8.28s/exit0/zero guard, but **postflight
correctly rejected extra pytest cache files in the source snapshot**. Its
tracked2,602 file bytes, wheel and installed bytes remained unchanged. That
initial snapshot/cache/failure/log are retained at `candidate1-source`; none was
deleted and the verifier was not weakened to ignore extra files.

The canonical clean source was re-materialized from the **same** immutable raw
archive/commit into `candidate1-source-raw`. The identical wheel/install was
reused, and pytest cache was explicitly moved outside source to owned
`test-cache/installed-core`. The same30 ran again solely to establish clean
before/after source custody; this is not new functional coverage/convergence or
a new production candidate. The clean postflight preserves exact path population
as well as file bytes. Helpers are scoped development custody/replay capacity,
not packaged runtime or policy changes.

Next: only justified legacy executor/runtime/shared-lifecycle/strict-probe
regression on this candidate, retaining exact failures/populations and original
assertions. No browser/full1194/full2499/Docker/native114/old GUI replay.
Parent/reviewer own merge after Stage07 qualification, independent exact-candidate
evaluation and integration. No push/owner merge/rebase, operator state, actual
profile/credential/traffic/socket/probe/VPN, live authority, global dependency,
main runtime merge or release. Actual supported-host binding/Linux operational
proof, full-product/native/human/ordinary-install/live and publication remain HOLD.
