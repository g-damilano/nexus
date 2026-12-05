# Final static evidence review

Verdict: **HOLD — receipt wording only; installed refusal evidence otherwise acceptable within scope.**

Date: 2026-12-05. No application, tests, controls or private-state inspection performed in this final review. Existing reviews preserved.

## One publication blocker; no rerun requested

`docs/web-control-centre/recovery-incomplete-v1.md:49` says “Verify all95 files/wheel before and after”; lines 132–133 say “All95 package bytes and wheel unchanged.”

The pinned recipe hashes the wheel once before fixture creation (`replay.py:27–28`) and rechecks installed package hashes after the calls (`:136`). It does **not** rehash the wheel after execution. The public result serializes its wheel identity from custody, not a second wheel measurement.

Correct only the receipt to distinguish **wheel verified before execution** from **all 95 installed package files verified before and after**. No application change, recipe change, new oracle, rebuild, private-state access or rerun is needed or requested. Re-review the corrected receipt statically; publication remains pending.

## Evidence consistency verified

- Public installed result SHA-256 exactly `dcdadb255b6b1e9cb82450d886222e5ac42aed0eb7f20919360a45967ca36070`.
- Current recipe remains accepted dependency-review pin `86ccbb13ad1a5ea04eb1deca01a9aad37ed94f69448a96b26d3ae81fc6160bbb`.
- Current synthetic control remains accepted pin `2fa36c6864c187b78ea4434be42fbc87c6342d756635cbd8ce7d19f82bde7839`.
- Three result rows, each exit 1, exact diagnostic flag, empty stdout, unchanged fixture-state flag, retained marker, exact-lock-only write-open flag and native lock-reacquisition flag. Case names match complete-marked startup, partial-marked startup, and marked-source recreation.
- Result has package count 95, expected wheel identity `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`, blocked events [], token reads 0, local hostname query count 1 with no hostname value.
- Recipe's pass-producing assertions additionally require absent destination, package before/after equality, and retained-target origins for all loaded Nexus modules. Public JSON is a summarized execution report, not a raw independent trace.
- Published INITIAL-HOLD.md, RECIPE-REVIEW.md and DEPENDENCY-REVIEW.md are byte-identical to this reviewer's original artifacts.
- Initial held recipe and first-execution recipe/failure hashes match preserved prior pins; no erased failure or extra successful case.
- Public source summary carries 2 passed / 35 deselected / 3.07 s / exit 0 / guard []; initial selection exit 4 / zero tests retained. No source test rerun claimed.
- Public final guard summary is 22 cases, including initial 19; not 41 independent cases. No guard rerun performed in this final review.

## Additional exact hashes (SHA-256)

- Reviewed receipt: `b4ecd6be2ca8d2d852dbbca786c6b4378302606efa33160c6f3a91dc41300286`
- Working `src/nexus/management/bootstrap.py`: `f5dd06231729a3cb456035ed3ac240296fc2e2db592a2167fa54cdd38e500509` (unchanged prior pin).
- Working `src/nexus/management/state_recreation.py`: `e9a7fc9b2a71e4a2055a32d09d5b1a902f01d78abac7e19a4f56a08c78110301` (unchanged prior pin).
- Public installed custody: `6a2d82f503a3a7debf1af967f5df62266561eb70c047959fd3975bbd9f8965e4` (unchanged prior pin).
- Final guard result: `9e81d11e8fdc946d32b050e2eae67db2ec27f8a5d13eca055b83692a9fa21542`
- Public source summary: `cf0a104560582f1ce0d9d351830db736df71cf4051a991274ef7aa2d26d2d376`

## Acceptance ceiling and handoff

This reviewer statically verified public file bytes, counts and consistency with the accepted recipe and prior review; did not independently observe application execution or compare public JSON with the private original. Exit 0 and actual observations are producer execution evidence, consistent with the pinned recipe. Prior independent package/custody proof is reused, not rerun.

Scope remains actual installed in-process CLI entry function/parser/native locks; not console-executable discovery, native host installation, desktop or live service. Controlled marker fixtures represent incomplete recreation, not power loss, successful restore or automatic repair. No globally unchanged metadata or OS-sandbox claim. No raw fixture key/token/identity hashes appear in the reviewed public result.

Both consumed roots remain untouched; no additional attempt authorized. Native-method, human, viewer/desktop, protected normal installation/handoff, actual fault recovery, publisher trust, Linux-server, integrated security/accessibility/end-to-end and publication gates remain separate. Production base is supplied unchanged; unchanged hashes of the two relevant source files are verified, not a whole-repository Git audit.

Next action: narrowly correct receipt wording, obtain static acceptance, then exact feature-owner publication/readback and README-only main index update under coordinator authority. No production merge/release. No commit, network, publication or remote readback by this reviewer. Time/provider cost unknown; no efficiency or convergence claim.
