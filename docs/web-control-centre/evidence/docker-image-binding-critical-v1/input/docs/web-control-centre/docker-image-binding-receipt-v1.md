# Exact Docker image binding v1 — source/native PASS; Docker HOLD

Input `b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3`, owner
`work/docker-image-binding-v1`. [Frozen contract](docker-image-binding-contract-v1.md).
No push/integration/index/main/current-status writes. Parent independent review
and eventual single coherent publication/readback remain pending.

## Delivered production scope

Only the core plan's image predicate and matching header changed. It accepts
exact lowercase old033 and EF digests, **strings only**, with no parameter to
waive checks. Arrays cannot exploit PowerShell comparison/filter semantics.
Unknown digests, tags, prefixes, trailing data, uppercase and other types remain
`BLOCKED/image_not_qualified`. Existing validation priority/defaults remain.

Frozen raw-Git-LF source:

- Core `f8ca6b5406d3c32d845239b8dadcbe14cef757bf0b0aac698b6f452e1f898846`,
  24484 bytes.
- Manager **unchanged**
  `86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691`,
  24668 bytes.
- Final focused native test
  `991b3a74a7b1ba9909c81253abdddff9e9e443f54aa7ee9ebb2cca751edff8bf`.

Driver proves the entire core equals original bytes plus exactly the two frozen
replacements, and manager equals its original blob. Native AST comparison
separately proves **all12 other core function source extents identical**, same
function population. No package/mirror/application/Compose/image change; app93
EF is not the newer app94 artifact.

Source pinning intentionally makes original-core authority stale. No migration,
automatic refresh, rehash, re-signing retained authority or bundle replacement.
New image eligibility is used by the **same unchanged** manager Launch and
manifest reconstruction; no injected plan/function or qualifier bypass.

## Exact native executions

All runs: F: Python **3.12.10 -B -P**, System32 **PS5.1 x64**
`-NoProfile -NonInteractive -File`, no execution-policy override/elevation/global
settings. Raw Git bytes read in binary, frozen to new G: bundle and hash-readback
before native process. TEMP/TMP/LOCALAPPDATA/native compiler/module cache/private
fixtures/logs all child-owned G:. No Python pure-test population or package/UI
suite run: only the native production-script dependency closure changed.

| Execution | Actual result |
|---|---|
| Original source, **before edit** |2 observations PASS: old plan eligible; actual owned EF Launch without consent `BLOCKED/image_not_qualified`, zero buffered Docker events/evidence directory |
| Initial candidate native |Exit1, fixture access-denied while trying to edit the real writer's read-only synthetic authority; full summary absent, **not PASS** |
| Corrected separate-negative-fixture candidate |32/32 PASS, exit0, stderr empty |
| Final frozen harness with AST equality + both actual owned no-consent entry assertions |32/32 PASS, exit0, stderr empty; 12 unaffected function extents identical |

The fixture failure was an **evaluator construction error**, not a product
permission defect. Corrected at that layer: negative authorities are separately
constructed *before their first write*, with fresh synthetic keys; original
writer-issued fixtures remain unchanged. No permission change, repeated blocked
write, altered product oracle or environment repair. Native artifact writer,
owner-only ACL/read-only access checks, handle reader, HMAC, actual host identity,
actual source hashes, launch-evidence digest/provenance and manifest schema are
all the unchanged production implementations. Existing core/owned harness
definitions replace Docker/storage/network/health/browser seams only.

Final32 population:

- 2 exact-image plan positives, each also actual owned Launch consent refusal
  before any Docker callback/evidence creation.
- 16 image-negative controls: unknown digest, tag, repository digest, prefix,
  trailing space/LF, uppercase, short, empty/null/number/bool, single/both/mixed
  arrays, object.
- 6 unchanged-priority controls: missing/bad state, wrong destination, invalid
  instance, below/above allowed port range.
- 2 newly issued/read-back native authority fixtures (old and EF), each mock
  exact-owned Stop/Start, unchanged authority bytes, health true and adapter
  auth/persistence flags false.
- 6 refusal controls: bad MAC, edited image with original MAC, correctly signed
  unknown image, signed **old core source pin**, different host and changed launch
  evidence. Each returns its exact expected UNKNOWN code **before state calls**,
  leaves fixture bytes unchanged and never refreshes old-source authority.

**Zero actual Docker CLI calls, HTTP, socket/port operations, Docker resources,
GUI/browser, VPN, image inspection/build/pull/tag or actual lifecycle operations.**
Per-case Start/Stop counters in evidence are **mock callbacks**, never Docker.
Real native file/ACL/HMAC fixtures do not constitute live restart acceptance.

## Evidence / reproducibility

[Final32 exact results](evidence/docker-image-binding-v1/candidate-final-results.json)
and [source/test manifest](evidence/docker-image-binding-v1/candidate-final-manifest.json).
Sibling baseline, initial-failure and repaired-pass manifests/results retain
actual histories rather than replacing their outcomes. Public files contain
only source pins/fixed cases/codes/counters; no host IDs, MAC/key, actual Docker
IDs, state values/fingerprints, tokens or credentials. Private source snapshots,
native logs and synthetic authorities stay in the uniquely named G:
`docker-image-binding-native-baseline-v1` and `...candidate-v1/v2/v3` directories.

Replay from the committed candidate after staging its exact source/test bytes,
using a **new absent output** (the driver fails if already present):

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P
  docs/web-control-centre/evidence/docker-image-binding-v1/native_replay.py
  --output G:/NexusQualification/docker-image-binding-native-NEW
```

Add `--baseline` for the original immutable source's two prerequisite
observations, not a new Docker attempt. Driver validates complete permitted byte
delta and materializes source from Git, never checkout CRLF reconstruction.
Exact baseline/final manifests additionally bind reused core/owned fixture
sources; there is no cloned generic harness.

Prior [owned70/44 integration](management-owned-integration-20261203.md) and
[raw-LF49 blocker dependency](docker-restart-receipt-v1.md) remain valid only in
their original named scopes. Reuse rests on unchanged manager bytes and all
unaffected core function extents; changed image-plan obligations are reopened
and covered above. These are **not** fresh70/44/49 full-suite passes, nor does the
candidate inherit old-image actual lifecycle acceptance for EF.

## Live suffix / review / approach holds

Parent has **not released the Docker resource gate**. No daemon/context/image/
storage/ACL/port prereq has been queried, and no lab was created. Requested fresh
`G:/NexusQualification/docker-image-binding-private-v1` remains unused by this
unit. Actual new-EF Launch/HTTP mixed-state seed/owned Stop→Start/persistence/
auth rotation/final Stop are **NOT_RUN**. Complete executable actual recipe
must be source-pinned and reviewed before live work; this native driver cannot
perform that suffix. Gate release alone does not substitute for recipe review.
Original bcb/b004 image-binding refusal remains a permanent historical HOLD,
not retroactively converted to a restart pass.

Selected independent bounded production repair/native reconstruction over a
doomed live attempt, waiting/polling on the Windows lane, or broad unchanged
regression. One fixture-origin correction and final harness-custody replay are
explicit rework, not hidden savings. Outer elapsed seconds: baseline1.093,
failed3.547, corrected2.890, final3.094; **not active/wait/cost measurements**.
Actual active/wait/tokens/provider/compute UNKNOWN; G12 efficiency HOLD.
Single-agent implementation/self-review only; parent independent source/native/
evidence review pending, no duplicate Docker lab. No own subagents.

Pinned directive8e0522... and separately recovered original-method authority
carry from published custody, no private source copied or fresh native
certification inferred. G00/latest-native/G17, remote G16, full product,
ordinary installer/first access, UI/viewer/human/live VPN, recreation/update/
rollback and app94-image obligations remain separate and unclosed.
