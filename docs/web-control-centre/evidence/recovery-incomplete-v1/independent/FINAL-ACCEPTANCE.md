# Final independent static evidence acceptance

Verdict: **ACCEPT_SCOPED_INSTALLED_INCOMPLETE_EVIDENCE**

Date: 2026-12-05. Original `FINAL-REVIEW.md` HOLD and its precision amendment remain preserved unchanged. This separate acceptance closes its sole receipt-wording blocker; no tests, controls, application execution or private-state inspection performed.

## Correction verified

Receipt now states:

- Line 49: wheel verified before; all95 installed files verified before and after.
- Lines 132–134: all95 package bytes verified before and after; wheel verified before execution only; loaded Nexus modules from retained installed target.

These statements match the pinned recipe. The public wheel SHA is its initially verified identity, not an asserted second measurement. No post-execution wheel check is claimed.

Corrected receipt `docs/web-control-centre/recovery-incomplete-v1.md` SHA-256:
`46fb1063669fb8f8cbd9fe6d22eeff179105a1dfc16efc50effe183ac618c9b7`.

## Unchanged execution pins and report-only amendment

SHA-256:

- Installed recipe: `86ccbb13ad1a5ea04eb1deca01a9aad37ed94f69448a96b26d3ae81fc6160bbb`
- Installed result: `dcdadb255b6b1e9cb82450d886222e5ac42aed0eb7f20919360a45967ca36070`
- Current guard control source: `f32788cc1dc4a512de413d4d641021afdfe81c9ece88244fb6193e1c09df34ae`
- Current guard result: `debdb0109235ba0fbd82e1a0d284e1510a4d8139661140e48ec5992cd5777939`

The guard source/report scope correction explicitly acknowledges reading recipe source, while denying actual child-process launch, network, tested write-open or installed invocation by those synthetic controls. Prior static reconstruction proved that replacing only this scope string recovers the earlier accepted whole-file control hash; guard functions, cases and outcomes are unchanged. The 22-case result is carried evidence, not a new run; initial19 overlap and historical reports remain preserved.

## Accepted scope

Accept the public evidence for three actual installed in-process main/argparse refusal cases: complete-marked startup, partial-marked startup, and marked-source recreation into absent destination. Exact diagnostics, exit1/empty stdout, fixture snapshot/marker preservation, exact-lock-only write-opens, native lock reacquisition, destination absence, installed95 before/after checks and target module origins are consistent with the accepted recipe and reported results. Reported audit outcomes remain blocked events [], token reads 0 and one local-metadata query without value export.

This is independent static evidence review, not independent execution observation or private-original comparison. Prior source/custody review and actual producer results retain their original provenance. Initial selection error, pre-execution guard HOLD, and first cold-import failure remain failures/holds, not erased or counted as successful refusal cases. No source change or rebuild qualified here.

No new execution authorized; both consumed roots remain untouched. Acceptance does not cover console-executable discovery, native host installer, successful restore, real power loss/fault injection, automatic repair/protected handoff, ordinary installation, desktop/viewer, services/VPN, OS-wide sandboxing, globally unchanged metadata, human/native-method or integrated security/accessibility/end-to-end acceptance. Existing holds remain separate.

Publication/readback is still pending with the coordinator: exact feature-owner evidence and README-only main documentation index, no runtime merge/release. This reviewer performed no commit, network, publication or remote readback. No measured efficiency/convergence claim.
