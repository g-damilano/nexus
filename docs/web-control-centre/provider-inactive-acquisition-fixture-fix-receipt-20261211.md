# Inactive acquisition — authorized integrated fixture correction

## Frozen test-only contract before edits

Recovered HEAD `9f34746036b008ef9d14bde51b9b76ee4c6af585`; existing independent
report/evidence changes are user work and remain untouched. Read independent
receipt phase2 and all five `test_independent_iac.py` controls before correction.

Independent diagnosis: **215 PASS /1 FAIL /216 collected /25.53s /native exit1 /
guard[]**. Original failing node changes its sample to exact131072 bytes while
the fixture verifier still compares against the original shorter `raw_sample`.
Correct fail-closed cleanup_unconfirmed is not a production source defect.
Independent exact-size/full-membership and original-deadline controls passed;
they do not turn the original red node green.

Integrator now authorizes ONE integrated test-only correction, not an ad hoc
retry of the sealed producer round. Boundary: only
`tests/test_provider_inactive_acquisition.py` plus this NEW receipt/evidence.
Keep the shared fixture and every other case/control unchanged. In the exact-size
sample branch, inject a verifier whose immutable expected reference is that
branch's exact padded bytes. Retain full equality (no prefix/truncation),
redacted context, sample-only call order and exact typed matching-attempt success
with confirmed cleanup. No production/source/limit/dependency/harness change,
new environment/framework, skip/xfail/deselection or held-out evidence edit.

One targeted original-node replay only, supported interpreter/canonical safe
harness. No fresh failing reproduction or211/216 repetition. Preserve sealed
baseline137, producer210/1 and independent215/1 histories. If this correction
still fails, STOP without expansion. Independent acceptance remains separately
gated after integrator commit. No all-IAC/installed/product acceptance claim.

Side effects unchanged: generated profile/certificate, temporary state/key,
owned fixture sample stream, in-process protected requests. Targeted node stops
at sample proof; no full acquisition/activation/network/live credentials.

## Exact diff / targeted execution / source custody

Only the sample branch of `test_actual_positive_file_size_boundary` changes:
capture `setup` from the existing fixture tuple; replace that branch's verifier
with the same exact equality/redaction/sample-only/typed attempt and confirmed
cleanup contract, using its new padded `raw` reference. The common fixture,
README case and every other case/control remain unchanged. No full collection
or source change needed; independent full-membership observation is carried,
not newly replayed or substituted for this original node.

Exact test diff:

```diff
-    state, source, acq, transport, _, _, browser = fixture(tmp_path)
+    state, source, acq, transport, _, setup, browser = fixture(tmp_path)
@@ sample branch after envelope replacement
+        async def verifier(context):
+            assert context.profile == raw
+            assert USER not in repr(context) and PASSWORD not in repr(context)
+            assert [call[0] for call in transport.calls] == ["sample"]
+            return SampleResult(context.attempt_id, "success", True)
+        setup.verifier = verifier
```

Only execution in this correction round:

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin 'tests/test_provider_inactive_acquisition.py::test_actual_positive_file_size_boundary[sample]'
```

**1 collected /1 PASS /1.60s /native exit0 /guard[]**, packaged `src/nexus`.
Existing pytest-asyncio unset-loop-scope deprecation retained. No retries,
skips/xfails/deselections, new framework/environment or broad211/216 replay.
Original exact positive `sample_verified` assertion now passes; no later/new
full-membership or all-critical assertion inferred.

Raw test SHA256:

- Before: `0211c805452cb1fa6febb4acd7b81040d8f7c234871a42764ffdf4c60aca82af`
- After: `7a1a614676dab9d5162abfc03a799dc404dda29c20d005abbcb1025eabad4ab9`

All nine production/mirror/curator hashes match before/after and remain at
`9f347460`. Old producer receipt/result and independent report/five held-out
controls/result hashes also match before/after. Full identities and command:
[results.json](evidence/provider-inactive-acquisition-fixture-fix-20261211/results.json).
No sealed red result is edited or reclassified. Existing validator work preserved.

## Exit

**PASS_SCOPED_TEST_CORRECTION, LOCAL_ONLY**. Integrator owns commit/readback and
same-validator exact-candidate resume. Producer does not claim independent
acceptance, a fresh green211/216 population, all-critical IAC closure,
installed/update/rollback/full-onboarding or product acceptance.
All prior partial coverage and seven production UNKNOWNs remain. No production/
limit/default/activation/persistence change and no live/network/real credentials/
Docker/workers/occupancy, commits or pushes.

Lean integration decision: one independently diagnosed expected-reference
correction and one original-node replay, no recovery/recursive harness expansion.
Prior137/210-1/215-1 evidence remains sealed. Actual test time1.60s; active/wait/
token/provider costs UNKNOWN, no comparative efficiency or convergence claim.
