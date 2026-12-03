# Clipboard-free first access — early security integration

Increment `NEXUS-FIRST-ACCESS-SECURITY-20261203`. **Not completed first access.**
Owner `1ccef1d3ec42240ecc2e017841fa05ec1c8d6ab4`, parent `fa00724c`,
integrated unchanged as `2698375ba23fb6bf28b5da3f7817d70cdb9ba64a`.
Read [candidate contract](first-access-native-v1.md),
[producer freeze](evidence/first-access-native-v1/security-freeze.json) and
[independent review](evidence/first-access-integration-v1/review.json).

## Functional source and qualification

A fresh candidate-only bundle adds a native masked first-access dialog, explicit
Read/Reveal consent, clipboard-transfer guards and a graphical shortcut confined
to that new G: bundle. Existing browser login remains manual and authoritative.
No token in URL/argv/environment/log/export; private bounded child pipes are used
instead of the existing Docker logging wrapper. Read is one-shot, exact-owned-ID,
non-root and read-only; authenticated source/host/resource and boot/health checks
precede and follow it. No token reissue, automatic login, implicit restart or
old-manifest adoption. New capsule binds helper/control/launcher/canonical assets
to the original fresh launch authority. Existing core/manager bytes are unchanged.

| Actual role / scope | Result |
|---|---|
| Producer synthetic private pipes |12/12 |
| Producer mocked orchestration / authority |15/15 and10/10 |
| Producer Python source/pure-file reader controls |23 passed |
| Independent same frozen pipe/orchestration/authority |12/12 +15/15 +10/10 |
| Independent hidden own native control |4 message +7 keyboard transfer routes blocked before base handling |
| Independent added expiry/disposal presentation cases |2/2 |
| Independent synthetic sentinel scan |44 own files,0 findings |
| Coordinator integrated Python controls |23 passed in0.12s, zero guard events |

Independent review established no material defect in that subset, not absence
of all defects. Actual Linux file/token reader, real concurrent consumption and
restart injection, complete graphical event loop/shortcut/focus/render and
browser login remain **NOT_RUN**. Hidden-control calls are not human keyboard,
screen-reader or DPI acceptance. No real Docker/token/browser/clipboard access
occurred in these executions. Sentinel scan is not general leak proof.
Managed strings/native buffers cannot promise forensic zeroization.
Health/read/presentation do not prove authentication; expiry or consumption
can still occur after observation. Manual43-character entry remains a burden.

Coordinator recovered **2321 raw-LF Git blobs**, verified all92 package/root pairs,
all declared new-source hashes and no application-source changes since `548cdc3d`.
Exact safe command:

```text
python -P scripts/safe_pytest.py tests/test_first_access_contract.py -o addopts= -q -ra --tb=short
```

Actual packaged import `src/nexus`; existing pytest-asyncio loop-scope warning
retained. [Proof](evidence/first-access-integration-v1/coordinator-proof.json),
exact source/manifest/log: `G:/NexusQualification/first-access-integration-ebc45320569f`.
Independent source manifest and added probe are retained beside the review.
The supplied pre-commit raw snapshot lacked two receipt files; reviewer recovered
them from exact Git objects before testing. No missing evidence was waived.
No unchanged full suite, native114 or old Docker lab was replayed by coordinator.
New cases join the next integrated full population, not stage04's old totals.

## Decision and remaining gates

NO_CHANGE retains expert token retrieval. A clipboard-free native candidate
avoids broader credential/session transport while enabling bounded inspection of
the GUI route. Copy, simulated typing, browser-specific auto-login, broker server,
credential files and backend auth changes remain out of scope. Native design
adaptation and ordinary installation are not accepted from security tests.
The image pin remains stage02 `0337463...`, not current UI or release provenance.

Next bounded unit is complete synthetic dialog/graphical-entry qualification,
then parent gate review before one separately scoped fresh management-only lab.
No use of existing labs, operator clipboard, default browser or live VPN.
No Start Menu/Desktop/system installation, global configuration or deployment.
Existing qualified bundles/manifests remain unchanged.

Pinned v0.3 and native-authority ceiling remain as in
[method recovery](method-authority-recovery.md). Actual substitute is
requirement-first source review plus strict synthetic native counterexamples;
no method certification, convergence or human acceptance.
G06/G08/G09/G10 pass only for named subsets; G07/G14 incomplete.
G00/native, G17 full integrated replay, G13/G15 and ordinary installer/first-access
completion remain HOLD. G16 requires owner/feature exact remote readback and
README-only main index. Stage05 identity/second-race work remains independent.
