# Final independent scoped wheel-preflight review

**Verdict: ACCEPT_SCOPED_WHEEL_PREFLIGHT.**

Accepted source binding:

- Worktree SHA256: `cfda0704ef2436e103c307c412669c001e3d52729efe8cef5c557a29beaaeb81`.
- Exact LF source SHA256: `0fc91513f9785d0a7f863f658fe927efb6c265962bb7f5b2dee2ef9e163dee67`.
- Existing 44-test source SHA256: `a88435aa2914ce5e8aebfacac50ff4e06aeb6080fafc63b23fc2ac2e3b5e88b4`.
- Unchanged original 11-counterexample source SHA256: `ffa5718a6366a9f4e1831463cc41be087651f8a7d9e2023c229fa442f906c5ba`.

## Independently verified repair and replay

Compared public frozen initial and repaired snapshots. The producer's only semantic changes are `import io` and replacing `ZipFile(wheel)` with `ZipFile(io.BytesIO(wheel_bytes))`. Hashing and archive inspection now use one captured immutable byte snapshot. A path replacement cannot inject different archive contents under that snapshot's hash. External changes after capture do not invalidate the statement about the captured bytes.

The original counterexample source is byte-identical to the retained reviewer witness and the parent's imported regression test. The existing 44-test source is also byte-identical. No oracle or fixture was weakened.

Executed **the same 11 counterexamples first, then the 44 affected tests** in one fresh process against the repaired snapshot:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/compose-wheel-independent-v1/repaired-v2/run_review.py candidate
55 passed in 0.47s
exit 0; collected 55; blocked events []
```

This includes the previously failing custody witness, which now rejects the mismatched replacement proof while inspecting the original captured bytes. Argparse refusals, 95-image rejection before template/output access, no-write inspection, package/entry checks and unchanged93 generation all pass. Results are scoped synthetic pin-monkeypatch tests, not actual retained-wheel/image/install tests.

Exact nodes, per-test outcomes, elapsed harness time, interpreter identity and hashes: `candidate-results.json`. Source comparison assertions and normalized public hashes: `verify_custody.py` and `source-custody.json`. Owned temp/cache/logs only; same defensive no-socket/process/outside-write audit policy. No blocked event or setup retry occurred in this repaired replay.

Initial HOLD and original failure/setup results remain unchanged in the parent review directory. This final review supersedes only the identified custody-snapshot hold for the exact repaired source, not the historical observations.

## Static review of retained-wheel replay drivers

Read frozen `replay.py` SHA256 `4cdf91b1c84c8d429116e4489e6009757da3df54ce9d4403924e589947038e31` and `replay-v2.py` SHA256 `ae888f6237a796b779f965ecde2a872df0bc1ff54067826ad9f66ce5cc50fb49`. Did not execute either driver or read their private inputs.

- V2 first requires the exact frozen driver hash; requires each old pin to appear exactly once; substitutes only the two exact producer pins; executes the same driver under its original file location.
- The retained driver permits only the exact known worktree/LF source hashes. Its additional CRLF-to-LF assertion does not expand that finite allowlist to arbitrary normalized bytes.
- The previously reviewed first driver variant was `29eec927183e07a8caf2e20bbcd2fc369042f43b453fc07ec61bd71a54ab56de`. The retained variant adds the exact LF pin, normalized-equality check and reporting of the actual executed hash. It is a different source version, not silently treated as the original executed bytes.
- Frozen source execution, required `-B -P`, mutation/socket/process refusal, actual93/95 CLI checks, input before/after hashes, actual95 plus historical EF-image rejection, absent-output check and custody-only scope remain intact. No image/install/protected-handoff oracle is added or inferred.

Parent-reported actual retained-wheel passes remain **producer-attributed**. Static approval of replay source is not independent execution of those actual inputs.

## Scope and remaining holds

Acceptance is only reusable read-only custody preflight/prebuild capacity for the exact93 and95 wheel pins, preservation of the existing93 generator contract, and fail-before-output blocking of95 bundle generation pending Docker image qualification. The image allowlist is unchanged; no existing93 evidence is relabeled95.

**Not accepted or executed:** next95 image build/run, Docker/VM, browser/desktop, private inputs, protected token/login handoff, ordinary installation, live state/network/VPN, release/deployment/publication or full integrated/accessibility/human acceptance. Latest native authority/G00/G17 and other previously open gates remain open. The private directive was not recovered in this prohibited-private-access review; no native-method certification is asserted.

Independent reviewer, not producer self-review. No owner-worktree edits or subagents. This bounded retest directly resolves the discovered earliest cause without rerunning unrelated populations. Initial32 baseline evidence remains retained, not replayed redundantly. Actual provider cost/token telemetry and comparative efficiency are unknown; no measured efficiency claim.
