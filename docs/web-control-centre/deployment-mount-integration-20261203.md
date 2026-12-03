# Deployment mount observation — bounded integration

Increment `NEXUS-DEPLOY-MOUNT-INTEGRATED-20261203`.
Owner commit `91a764608f7241fdeceee7f8c0d13b26901a0f08`, integrated without
source changes as `4391bb0b86f6ece7a0ca7238e6d715b35b0089d1`, after the
separately published stage-03 zoom capacity. Product UI remains at the qualified
stage-02 checkpoint; stage-03 implementation continues on its separate branch.

Read the [owner receipt](deployment-mount-preflight-v1.md) and
[actual qualification](evidence/deployment-mount-preflight-v1/qualification.json).
An independent coordinator source/evidence review found no material contradiction
in the bounded mount observations or pure preflight claims. This is not an
independent repeat of the actual Docker workload.

## Observed behavior and distinction

On the already-qualified immutable image, no declared state mount and a named
mount at the wrong destination both allow authenticated management startup.
Docker injects canonical anonymous state. Recreation selects another anonymous
volume/identity/key; the old volume remains retained. The wrong-target named
volume stays empty. This proves neither deletion nor a normal-installer
data-loss defect. Health/authentication do not prove that operator-selected state
is bound. Existing application defaults and anonymous-volume behavior are not
changed.

The new pure preflight detects missing/wrong declarations and mismatched
observations; even positive declaration/binding results expressly do not
authorize launch or establish readiness/persistence. It is not installed
enforcement. The expert Docker harness observes raw behavior before applying
that seam, uses only fresh isolated state, retains failed evidence and all new
volumes, and stops only exact owned containers.

## Fresh integration validation

Recovered exact Git source with both `core.autocrlf=false` and `core.eol=lf`.
Verified all **2028 archived files** against Git blob identities and all **92
package/root mirror pairs**. From that raw tree, supported Python executed:

```text
python -P scripts/safe_pytest.py tests/test_management_container_mount_qualify.py tests/test_management_deployment_preflight.py -o addopts= -q -ra --tb=short
```

**50 passed, 0.14s; zero offline guard events**, no skips/deselections.
These are the 50 new cases in the owner's exact 71-case population; the other
21 preexisting wrapper/entry cases were not redundantly rerun. Frozen test
sources and exact owner population remain at
`evidence/deployment-mount-preflight-v1/raw-scoped-v2-final-population.json`.
Raw integration proof, complete source manifest and log remain at
`G:/NexusQualification/mount-integration-8a3595efb6fe`; log SHA-256
`c8a978de507c58338599d342acb8515ed93126b6bb84436acfa0df4c570e2079`.
No unchanged full regression, image build, Docker workload or browser replay
was repeated by the coordinator.

Separately read all three completed private case metadata records: all five
console registrations equal source pyproject and all 92 installed package
hashes equal the public manifest. No private key/config/token or protected-state
fingerprint was exported. The actual workload's four nonrunning containers,
six retained volumes and two bridges remain untouched; port 18771 is reported
free by its owner. All Docker/qualification storage stays on G:.

## Next frontier and gates

The coordinator approved the next bounded **fresh-state launch-adapter
development**: retain explicit state intent, inspect exact binding before start,
reject mismatches and qualify actual protected management access. No existing
instance adoption, data deletion, host provisioning, runtime default change,
release or live VPN authority is added. A disconnected preflight alone cannot
satisfy ordinary installation. The independent deployment owner continues this
work while stage-03 author/reviewer retain their separate scopes.

G06/G08/G09/G10 pass only for the named capacity/integration tests and actual
owner observations. Ordinary installation/enforcement, upgrades/rollback,
platform/live service, human acceptance and whole-product G13/G15/G17 remain
held. Native-method authority limitations are unchanged. G16 awaits owner and
feature exact remote readback plus a README-only main index. No stage-03
acceptance is inferred from deployment evidence.
