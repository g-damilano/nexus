# Fresh management launch candidate — bounded integration

Increment `NEXUS-DEPLOY-LAUNCH-INTEGRATED-20261203`.
Owner `d1b4565e46e0d68b5de11f040c386fc8529f2f88`, integrated unchanged as
`248dd8cf9efdad924e2d46c5488eb423041b31b9` after qualified stage03.
This is a real fresh-state Windows launch adapter, **not a released ordinary
installer or current stage03-image launch qualification**.

Read the [owner receipt](management-launch-candidate-v1.md) and its
[actual evidence](evidence/management-launch-candidate-v1/qualification.json).
The standalone PowerShell5.1 file needs no host Python, checkout imports or
hand-written Docker command. It requires explicit creation consent and fresh
named state, verifies the stopped container's exact state/security/publication
before start, verifies actual health before requesting a token-free browser URL,
and refuses existing resources or uncertain operations without adoption/retry/
reset/deletion. Health is not authenticated access or persistence.

## Current qualification and important boundaries

Owner's one actual isolated launch reached protected management; canonical API
returned401 before private-file login and authenticated empty configuration
afterward. Missing state, wrong destination and absent consent created nothing.
Repeat launch refused while preserving the original instance/session/state.
54 native mocked PowerShell cases and46 guarded Python cases passed.
One container was stopped; its named volume and bridge remain retained on G:.
No prior preview, operator state, image build/pull or live VPN was touched.

The exact supported image remains
`sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f`:
stage02 runtime/UI lineage, **not** the newer stage03 image608e51c9. The
integrated application sources remain stage03, unchanged by this adapter.
Do not describe these separate executions as a complete latest-image installer
journey. Versioned image acquisition and latest-product adapter qualification
remain requirements.

The adapter deliberately does not read or transfer the token. It reports the
existing private-container-file fallback only. Simplified protected first access
is still incomplete. Browser behavior is mocked; actual qualification suppressed
opening with `-NoBrowser`. Fresh launch only: general lifecycle, persistence,
adoption/update/rollback/uninstall and real uncertain-daemon fault recovery remain
held. It does not ban anonymous volumes or alter expert bootstrap behavior.

## Coordinator integration replay

Recovered exact raw-LF source248dd8cf with both newline archive options. Verified
all **2202 archived Git blob identities** and **92 package/root mirror pairs**.
No packaged source changed relative to09b7d0fe. The five new static/canonical
contract cases were freshly executed from that exact integrated raw tree:

```text
python -P scripts/safe_pytest.py tests/test_management_launch_candidate_contract.py -o addopts= -q -ra --tb=short
```

**5 passed,0.05s; zero offline guard events**, no skips/deselections.
This is not an independent native/Docker execution or a replacement for the
native assertions/actual workload. Existing41 tests and the unchanged full suite
were not redundantly rerun. Exact raw source, command/result/log and manifest:
`G:/NexusQualification/launch-integration-caa0206f2a68`; log SHA-256
`c764842ecf611cda22811ef3945eb51cbc099a2b3234b3107e29a663c8650829`.
All five additions must enter the next integrated full population; stage03's
2335-pass result remains a historical result for its exact earlier source.

Coordinator source/evidence review found no material contradiction in this
declared boundary. Independent review of the frozen script and native mocked
counterexamples was requested separately; its result is not claimed here.
No reviewer changes or additional workload on live Docker are authorized by that
review. Stage04 author/reviewer files remain disjoint.

## Gates and next frontier

G06/G08/G09/G10 have only the stated source/mock/actual-fresh-launch evidence.
G16 awaits exact owner/feature readback and README-only main index.
Native authority/full G00/G17, ordinary install-to-service, simplified protected
first access, actual browser display, adapter lifecycle/persistence, current
stage03-image launch, live VPN/release, human acceptance and G13/G15 remain held.
An adapter success code does not close these requirements.

Next: independent frozen-adapter review, then choose the smallest protected
first-access or owned-instance lifecycle increment without weakening auth,
adopting unknown state, adding host privileges or changing application defaults.
Keep the separately running stage04 selection work independent. No runtime merge
into main, host provisioning, release or live VPN operation.
