# UX remediation — recovered baseline and independent work lines

Receipt `NEXUS-UX-EXEC-20261203-00A`. Recovery checkpoint:
`1becb49c2b5b1259266e09a5772b172968476526`.
This is a recovery/regression increment, **not closure of stage 00 or delivery of
stages 01–09**. Actual installed UX reproduction and its case dispositions remain
separate obligations.

## Objective, scope and authority

Execute the [mandatory UX plan](design-system/UX-IMPLEMENTATION-PLAN-v1.md)
and [41-case register](design-system/UX-ACCEPTANCE-REGISTER-v1.json), preserving
all UX01–UX11 obligations and INV01–INV10 invariants. Continue authorized Docker
qualification independently. The author requested subagents with independently
owned lines that can be integrated later; see the
[bifurcation boundary](parallel-development-20261203.md).

The coordinator recovered the newer review/plan commits by fast-forward without
discarding staged Docker work or unrelated CI, evidence and log changes. UX and
Docker use separate worktrees/branches from the same recovered commit.
No runtime merge into main, release, real-server deployment or live VPN operation
is authorized.

An actual separate reviewer verified six immutable authority objects through
authenticated GitHub contents and blob APIs. The pinned orchestration v0.3
matches blob `d8754b550fbc6033d2319a2e126eec5a9d77d093` and SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
The coordinator read its sections 1–14.4 and the recovered CALR_ROUTE/RVR_CALR
originals. The [authority audit](evidence/ux-remediation/authority-recovery.json)
records source versions, conditions and applicability. Native current authority
and applicable constituent dependencies remain unresolved; G00/full native G17
remain HOLD. Actual substitutes are bounded structured-English requirements,
explicit ownership/dependency gates, baseline comparison, exact-byte replay and
independent counterexample review—not certified native execution.

## Fresh regression result

Exact raw-Git source replay, supported Python **3.12.10**, guarded Windows scope:

```text
201 frozen input SHA-256 identities match round 21
91 packaged/root mirror pairs match exact bytes
4 normative packaged/design assets match exact bytes
1872 selected tests across 81 files; 4 established capability deselections
1 failed, 1866 passed, 5 skipped, 4 deselected
89.08 seconds
Offline guard blocked events: []
Separate guard self-check: PASS
```

The sole failure remains
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
It was replayed, not skipped, waived or repaired outside this increment.
Three deferred failure simulations and the two existing platform-permission
skips remain unchanged. This is not a wholly passing regression or Linux/live
qualification.

Evidence:

- [Exact population, 201 inputs and dependency versions](evidence/ux-remediation/baseline-raw-lf-population.json)
- [Raw-LF full replay](evidence/ux-remediation/baseline-raw-lf-full.log)
- [Actual collection](evidence/ux-remediation/baseline-raw-lf-collection.log)
- [Guard self-check](evidence/ux-remediation/baseline-raw-lf-guard.log)
- [Mirrors and canonical assets](evidence/ux-remediation/baseline-source-mirrors.json)
- [Independent identity/materialization review](evidence/ux-remediation/baseline-identity-review.json)

Reproduction: materialize the immutable checkpoint with **both**
`git -c core.autocrlf=false -c core.eol=lf archive --format=zip <checkpoint>`.
Check the 201 hashes before execution. Use a fresh private G: test directory and
the existing supported interpreter with:

```text
python -P scripts/safe_pytest.py --check-guard
python -P scripts/safe_pytest.py tests -o addopts= --collect-only -q
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
```

The launcher enforces packaged-source imports and unchanged application
network/process restrictions. It is not an OS sandbox. Dependencies and exact
node IDs are retained in the population manifest.

## Retained negative evidence and originating layers

1. Strict historical node-name comparison failed. Exactly two unchanged
   parametrizations evaluate `time.time()` at collection. All other 1,870 IDs,
   the ordered 1,872-case population and file counts match. Original raw names
   remain in both manifests. Only those two timestamp fields are normalized
   when comparing identity; no test input, assertion, exclusion or execution
   oracle changed. See the
   [comparison](evidence/ux-remediation/baseline-collection-comparison.json).
2. The first archive omitted `core.eol=lf`. It materialized 198 CRLF-only
   mismatches and three exact inputs. That replay produced 1,866 passes and the
   same retained failure in 134.98 seconds, but **failed exact-byte custody**.
   Its [population](evidence/ux-remediation/baseline-population.json) and
   [full log](evidence/ux-remediation/baseline-full.log) remain unchanged.
   The correction is in materialization/replay, not application behavior.
   The fresh raw-LF run above supplies the required exact-byte replay.

The independent reviewer verified both diagnoses without modifying the source,
tests, population or original evidence. Its materialization HOLD described the
state before the subsequent successful raw-LF reconstruction; no earlier failed
result is retroactively relabelled PASS.

## Gates and next functional increment

- G01–G05: scoped recovery/ownership decisions and preserved obligations; not full
  product acceptance.
- G06/G08/G09: fresh baseline replay only, with the known failure retained.
- G10/G11/G12: explicit negative evidence, corrected originating layer and reuse
  of the existing guard/harness rather than a new runtime test framework.
- G07/G13/G14/G15: UX improvement, complete installation-to-service, full
  accessibility and human acceptance remain unqualified.
- G16: pending source/evidence commit, exact GitHub readback and README-only
  default-branch index at authorship.
- G17: this receipt provides the declared baseline reconstruction, but does not
  close native authority, actual installed UI or complete-product replay.

Next: independently reproduce and classify baseline UX findings on the installed
application, then qualify S01–S07 before executive card redesign. Continue Docker
management-only host-browser/persistence evidence in its own line. Freeze and
review each bounded source increment; integrate only the owned changes and
rebuild/replay the actual combined candidate. No stage closes while an applicable
critical case is untested or failing. Human review remains necessary for human
acceptance; automated traces cannot substitute for it.
