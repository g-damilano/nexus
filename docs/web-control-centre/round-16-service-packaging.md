# Round 16 — least-privilege service packaging candidate

Receipt NEXUS-DEV-20261203-16. Parent:
`7c4344428e551535e062b02940fa3831775f955b`. Feature branch only.

## Recovery, authority and bounded choice

Recovered AGENTS, handoff, goal, deployment specification, visual-design baseline,
component frontier and round 15 source/publication receipts. Authenticated feature
head matched the parent above. Preserve intervening work beyond the historical
handoff checkpoint; unrelated CI/probe/evidence/log work remains excluded.

Pinned private v0.3 directive SHA-256 matched
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Separate native recovery index matched
`e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
No private source was published. Native/latest-owner limits remain as in
[method recovery](method-authority-recovery.md); G00 and complete G17 remain HOLD.
Actual substitute is bounded architecture/code review, offline counterexamples
and an independent reviewer, not native-method certification.

Fresh five-file baseline: **133 passed**, zero guard events (`baseline.log`).
No systemd/service assets existed in the recovered owner tree.

Human request: implement/offline-test least-privilege supervisor service
packaging, secure socket activation, persistent custody and upgrade/rollback
preservation without installing/enabling services or running Linux/live probes.
NO_CHANGE has no service package/entry point. A generic root installer, automatic
socket enablement or manual deletion of crash state would exceed current scope.
Selected concrete packaged units, restricted launcher and fresh offline candidate
workspace/selection tooling, reusing canonical state, supervisor and lock.
This is an architecture comparison, not measured deployment/UX superiority.

## Interfaces and protected obligations

R16-01: Package a non-root `nexus-management.service` using the existing
management-only bootstrap. Empty capability/ambient sets, no TUN access, private
persistent `StateDirectory=nexus-management`, loopback application defaults.
No dependency starts the optional probe socket/helper.

R16-02: Optional root helper uses only the bounded capabilities required by the
current namespace driver: NET_ADMIN, NET_RAW, SYS_ADMIN and DAC_READ_SEARCH
(read the canonical non-root user's 0700/0600 state without write bypass).
NoNewPrivileges, strict system/home/kernel/cgroup protection, bounded address
families/namespaces, closed device policy with TUN only, private scratch, private
logs and persistent `StateDirectory=nexus-probe`. The helper is not a root web app
or general privileged control socket. Capability adequacy/minimality is NOT_RUN
on a real kernel.

R16-03: Root-owned 0660 Unix socket, management group connection access, root-owned
0755 nonwritable parent traversal, named single descriptor, no per-connection
helper processes. No unit has an Install section/preset/auto-enable hook.
No script starts, reloads or enables a host service. The sysusers artifact names
a persistent non-root account; it is not executed during staging.

R16-04: Fixed root-private `/etc/nexus/probe-policy.json`, disabled by default.
An enabled approval identifies namespace/kernel identity, actual named management
UID, environment, exact service/configuration/account/endpoint fingerprints and
explicit numeric DNS/TLS destinations. Root-issued validity is at most 300s.
Reject duplicates, nonfinite values, unknown fields, unsafe paths and truthy
booleans. Re-read approval for supervisor/broker/driver grants; live binding
changes deny rather than silently reconfigure. No environment/RPC supplies a
policy path, command, credential or permission.

R16-05: Activation requires exact LISTEN_PID, one FD, expected descriptor name
and inherited FD3 duplicated with independent ownership. Validate protected path,
Unix stream family/name/listening state before altering the borrowed FD flag.
Install signal drain before admission; a pending stop cannot start serving.
One total 120s shutdown budget fits below the candidate 135s stop envelope.
Control-group termination includes namespace workers in separate process groups.
Forced termination still leaves custody held; no clean inference from process exit.

R16-06: Default launcher never auto-recovers dirty custody. Explicit
`--recover-only` and independent fresh recovery permission are both necessary;
it never adopts a listener or probes. Existing namespace/workspace checks and
durable journal remain authoritative. No configuration, key, custody or profile
schema is migrated or reset by packaging.

R16-07: New `service_packaging.py` writes only under a freshly created marked
offline workspace. Content-addressed immutable candidate releases, exact file/
wheel hashes, bounded ZIP/member counts, metadata/RECORD/CRC/SHA-256 validation,
strict ABI/custody contract and private CAS selection. Selection reports
`applied=False`: it does NOT install units, construct a venv, update a host,
quiesce a service, migrate data or qualify deployment.

R16-08: Persistent management, key, policy and custody paths are outside release
directories. Install mapping explicitly preserves an existing approved policy
and supplies root-private policy-parent permissions and a valid pip wheel
basename (the staged `nexus.whl` is a payload alias). Root host paths in mapping
are declarations, never write targets of this tool.
Rollback verifies the selected older release's own hashed assets rather than
current template text; ABI compatibility remains strict. Stale revision/ABA,
tampering, unexpected files and incompatible schemas fail before pointer change.
There is no artifact authenticity/signing or host-installer acceptance claim:
trusted source/origin verification remains required before any real installation.

## Functional evidence and corrective work

Packaged source: `probe_service.py`, `service_packaging.py`, six explicit
`service_assets/` entries (three units, sysusers, disabled policy and ABI contract),
matching root mirrors and exact pyproject package-data allowlist. No UI/default
bootstrap/HTTP server/runtime-engine behavior changed.

Independent reviewer and parent replay reproduced **5 failed, 1 passed**, zero
guard events (`review-before.log`):

1. Shutdown was awaited twice, allowing 240s against the unit's 135s envelope.
2. Signal drain was installed after listener admission.
3. Executable-member CRC corruption was accepted.
4. Archives without wheel metadata were accepted.
5. Rejected activation changed original FD3's inheritance flag.

Corrections: single shutdown attempt including error-finally paths; early signal
registration/removal and no serving after stop; full bounded member/RECORD/CRC/
hash validation and wheel metadata; borrowed-FD mutation only after validation.
Corrected independent population **7 passed**, adding shutdown-exception cleanup.
The five original counterexample assertions remain; wheel fixtures now contain
valid metadata/RECORD and fake signal cleanup is explicit.

Source/test originals reconstruct exactly from `source-before.reverse.patch`,
`review-before.reverse.patch` and associated metadata. Prior intermediate source
reconstruction is retained separately; it is not additional product acceptance.
Apply reverse diffs only in disposable storage with command-local LF settings and
`--unidiff-zero`, never revert the active branch to failed code.

Parent progression: **55 passed** initially (`parent-scoped.log`); expanded
integration **114 passed** (`integrated-scoped.log`, `final-scoped.log`); final
scope **115 passed**, zero guard events (`final-reviewed-scoped.log`).
Populations overlap and changed fixtures/contracts; do not sum them.

The first full regression replay then found **2 failed, 1578 passed, 5 skipped,
4 deselected**, zero guard events (`pre-repair-regression.log`): the retained
Windows binding failure plus an existing packaging test which assumed every
packaged management asset was web-public. The correction preserves the original
exact public UI set, adds a separate exact six-file service allowlist and proves
the service names are absent from HTTP ASSETS. The Docker context likewise
explicitly includes just those six non-secret files; no wildcard/private inputs,
device, capability, entry point or default network authority changed.

The review's later static version finding was converted to three executed
counterexamples: `1..0`, `1.0..1` and `1.0.0+` were accepted as wheel basenames.
Parent retained **3 failed**, zero guard events (`version-before.log`).
Correction: bounded supported PEP 440 release/pre/post/dev/local subset and
agreement between distribution directory, metadata and filename. Unknown
version forms are rejected rather than guessed. Original failed full-tree input
identities and the version-specific source hash are retained. After repair the
six-file integration replay passed **121 tests**, zero guard events
(`repaired-integration.log`). No result from the failed population was erased.

Real built-wheel validation found another functional counterexample after that
source/installed replay: its METADATA was **57,232 bytes**, legitimately including
the project README, and the original 16 KiB metadata bound rejected it
(`real-wheel-before.json`). The successful **1582-pass source / 909-pass installed**
logs for that input are retained separately; they did not establish that the
actual candidate wheel could pass its own package validator.
Correction: a bounded 1 MiB METADATA description budget with explicit header
parsing, supported core-metadata versions, unchanged complete CRC/RECORD/hash
checking, and an explicit long-description regression. The exact previously
rejected wheel then passed the repaired verifier (`real-wheel-repair.json`).

## Final frozen and installed replay

Frozen raw-Git tree: `6fa3a6136244eb6552e7ef4da7834bc853f9521d`.
All **182 executable/deployment inputs** match frozen bytes and indexed Git
blobs; all **87 packaged files** match root mirrors, built wheel and isolated
installed bytes without newline conversion (`final-population.json`,
`final-package.json`). All **9 UI/default-bootstrap/server inputs** remain
unchanged from round 15; no additional browser acceptance credit.

- Full guarded regression: **1583 passed, 1 failed, 5 skipped, 4 deselected**;
  selected population **1589**. The retained failure is exactly
  `test_probe_egress_identity_binds_interface` on this Windows environment.
  Zero guard events; see `final-regression.log`.
- Explicit **28-file installed replay: 910 passed**, zero guard events, with
  observed imports from the isolated installed wheel (`final-installed.log`).
- The actual final built wheel passes complete member CRC/RECORD/SHA-256,
  metadata and asset/ABI checks; its real bytes were staged, verified and
  selected in disposable storage. Selection remains **`applied=False`**
  (`real-wheel-validation.json`). Parent-checkpoint source metadata is a label,
  not a claim that the uncommitted candidate existed in the parent; exact
  tested inputs are identified by the frozen tree and blob manifest.

The final bounded independent static review found no new material mismatch in
metadata-description parsing. This is not an additional independent test run.
Negative-source and full failed-tree reverse patches reconstruct exact earlier
inputs from this final candidate; historical intermediate patches remain
versioned rather than silently replaced. Restricted authority remained local
and hash-verified; native authority, platform operation and whole-product
delivery are still HOLD.

Upgrade/rollback tests preserve synthetic identity/key/configuration/policy/
custody bytes. Integration with the actual supervisor confirms that a dirty
journal remains recovery-required after both candidate selections; no proof is
created. Another test changes previous unit text and verifies rollback recovers
that version's own assets, not a copy of current templates.

## Qualification ceiling, reproduction and frontier

This is offline service packaging and executable bootstrap code, NOT a supported
Linux installation. Systemd parsing/activation, unit permissions/capabilities,
socket/cgroup behavior, crash/power-loss durability, dependency installation and
normal-user install/upgrade/rollback/uninstall are NOT_RUN. No namespace, service
account, root process, socket or host directory is created by the validation.
Actual private candidate/test bytes and existing local lock helpers are tested;
Linux/kernel/privilege/service behavior is replaced.

Default policy is disabled and units are static. A separately authorized
installer must verify artifact origin, provision users/protected paths, install
the versioned environment and explicitly select startup policy. It must drain
the existing helper, preserve keys/configuration/approvals/custody, refuse unsafe
state compatibility and qualify rollback before applying anything. Do not copy
the disabled-policy template over an existing approval during an update.
These prerequisites are not inferred from `applied=False` candidate selection.

Offline replay:

```text
python -P scripts/safe_pytest.py tests/test_probe_service.py tests/test_service_packaging.py tests/test_service_packaging_review.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
git -c core.autocrlf=false -c core.eol=lf archive --format=zip <frozen-tree>
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <raw-Git-frozen-source>
python -m pip install --no-deps --target <isolated-install-outside-checkout> <wheel>
```

Use the frozen guard with SRC at the isolated installation and ROOT at frozen
tests for the explicit `final-package.json` installed population. Verify module
paths, Git/package/wheel hashes and candidate manifests. Trusted offline code may
call create_workspace/stage_release/select_release in fresh disposable storage;
never point them at a live installation or interpret selection as activation.
Do not execute sysusers, systemctl, service entry points or root recovery on this
host as part of replay. Guards are defensive allowlists, not OS sandboxes.

Coordinator/product/architecture/developer roles were sequential in the parent.
A real independent reviewer produced owned negative tests and custody checks;
no separate UX/human/platform acceptance is invented. G01–G05 have scoped
traceability above; G06/G08/G09 rely on exact populations, not whole-suite green.
G10 preserves failures/source versions, G11 separates artifact selection from
host activation, and G12 reuses canonical capabilities rather than a root command
framework. G07/G14 have no new visual claim. Native G00, full G17 and G13/G15
product delivery remain HOLD; G16 awaits exact publication/readback/index.

Next required: separately authorized isolated Linux packaging validation,
systemd verification, first install/browser handoff, real supervisor/security/
recovery and approved live evidence. Verified service availability/history,
full accessibility/actual zoom and complete native authority remain separate.
No live VPN/network probe, infrastructure startup, release, deployment,
repository-setting change or runtime merge is authorized.
