# Stage05 candidate4 — observed replacement race HOLD

Owner `73ec6d5974832dcd9fd9c31f40b375db53c7c707`, integrated unchanged
as `d828abb0` after `4d8db5b5`.
[Producer metadata contract and cohort results](evidence/ux-remediation/stage05/producer-metadata-receipt.md).
**R01–R07 acceptance remains HOLD.**

Candidate4 implements the approved opt-in canonical same-store/process incarnation
protocol and corrected effective comparison-base presentation. Producer source
622 and installed1194 pass, with old compatibility populations retained. Those
are producer results, not new coordinator full/installed results. Candidate3
counterexamples and all earlier candidates remain historical, not relabelled.

## New actual coordinator counterexample

On immutable candidate4 packaged source, the
[exact synthetic file-only test](evidence/ux-remediation/stage05/coordinator-replace-observation/test_replace_observation.py)
failed: **1 failed in1.06s, zero offline guard events**.

1. Create a managed service and obtain its management incarnation.
2. Let the transaction's initial read observe original bytes.
3. Immediately before `_replace`'s final CAS read, inject different bytes into
   that test's own config path. The actual final CAS observes the difference
   and correctly rejects the write with RevisionConflict.
4. Restore exact original bytes; management projection returns the old proof.
5. Expected a fresh proof because this store actually observed external change.

Origin: `_replace` reads directly with `self.path.read_bytes()` before
`_check_revision`, bypassing `_read`'s continuity invalidation. This is **observed**
external change, not the explicitly unprovable unobserved byte-identical ABA case.
CAS/no-write behavior remains correct; proof resurrection after restoration is
the narrower defect. No exploit, runtime activation or credential change claimed.

Exact source:
`G:/NexusQualification/ux-stage05-runtime/candidate4-source`.
Command:

```text
python -P scripts/safe_pytest.py G:/NexusQualification/stage05-replace-observation-v1/test_replace_observation.py -o addopts= -q -ra --tb=short
```

Restricted original log:
`G:/NexusQualification/stage05-replace-observation-v1/first-run.log`.
After the assertion/test summary and zero audit events, safe launcher's cleanup
also raised Windows32 PermissionError on its own still-open `nexus_debug.log`.
This separate cleanup failure is retained, not mistaken for the assertion's cause
or silently omitted. Existing pytest-asyncio loop-scope warning remains.
No retry, new browser, Docker, token/clipboard access or live VPN operation.

## Bounded correction and gates

Parent routed the defect to ConfigurationStore. Approved repair: final replacement
observations must invalidate trust on observed mismatch/unreadability; no new
tokens minted during failed transactions. Genuine unchanged-file failures retain
their established semantics. Later authoritative projection mints fresh proof
after lost continuity. Preserve default/legacy protocol shapes, credential fields,
CAS, one canonical store, root mirror and all previous cases.
No schema/history/locking/auth redesign or claim of general external-writer safety.

Independent reviewer may finish unaffected candidate4 cases with exact source
cohorts, but cannot close this scope. New immutable candidate5 and affected
replacement/proof replay are required before final integrated full/Docker/zoom.
Do not waste unchanged622/1194 or full native regressions to reproduce a known
minimal file-only failure. R04/G06 affected scope FAIL/HOLD; G10 retains evidence.
G16 documentation custody requires exact owner/feature readback and README-only
index. G00/native, G17 integrated/method, whole-product/human/live holds remain.
