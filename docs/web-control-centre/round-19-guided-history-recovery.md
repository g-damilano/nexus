# Round 19 — authenticated guided history backup and repair

Receipt NEXUS-DEV-20261203-19. Parent:
`bc3439643eb044bc33ac81c8a30f890a4c39d90b`. Feature branch only.

## Recovery and bounded product choice

Recovered AGENTS, handoff, goal and round 18 source/publication receipts.
Local/authenticated feature head matched the parent, not the old handoff baseline.
Rechecked pinned private v0.3 directive and separate native recovery index:
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`
and `e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
No private authority source is published. Latest native authority/G00/full G17
remain held; actual substitute is bounded architecture, implementation,
counterexample testing and independent review, not native certification.

Human request: guided authenticated history backup/repair, validated previews,
preserved corrupt evidence, generation isolation and installed browser validation
without live VPN changes. NO_CHANGE only holds corrupt history. Automatic reset
would destroy evidence; a generic path/file upload/restore utility would create
unneeded authority. Selected a fixed-purpose, instance-bound encrypted backup,
read-only preview and explicit single-use confirmation inside existing diagnostics.
One disclosure panel plus a native modal preserves meaningful review without
adding another configuration wizard or allowing normal JSON editing.
Reuse canonical identity/key, history schema/retention, file protections/locks,
control-plane authentication, existing tokens/components and browser harness.

Fresh baseline: **69 passed**, zero guard events (`baseline.log`).
Parent roles were sequential coordinator/product/architecture/UX/developer;
an independent reviewer owned separate executable counterexamples. No separate
human or UX-agent acceptance is inferred.

## Contracts and limits

- Four fixed authenticated POST routes: `/api/history/backup`, `/preview`,
  `/confirm`, `/cancel`. Existing numeric-loopback, Host/Origin/session/CSRF,
  query rejection, no-store and redaction rules apply before body parsing.
  Only preview has a bounded 6 MiB transfer allowance; other routes retain
  the ordinary 16 KiB limit. No caller paths, commands, credentials or runtime
  permissions are accepted.
- Downloads contain only verified history metadata, encrypted with Fernet under
  an HKDF-derived per-instance backup key. Canonical credential key material
  never leaves the server. A distinct HKDF purpose encrypts preserved evidence;
  evidence archives are not importable history backups. Foreign/tampered/
  unknown backups fail closed. Matching instance identity AND key are needed;
  this is not a whole-installation/configuration/account backup.
- Decrypt, strict schema/instance/timestamp/count/byte validation and seven-day
  pruning precede preview. Review shows saved time, service identities, eligible
  samples/incidents, expired exclusions and preservation/archive capacity.
  Preview changes only a bounded process-local review capability, not history.
- One pending preview per manager, bound to the authenticated operator session,
  current configuration revision, diagnostic memory/epoch, exact main/pending
  file hashes AND identities and existing archive inventory. A 60-second
  monotonic lease, cancellation, login/logout, wrong token/session, new traffic,
  configuration changes or changed files invalidate confirmation. One confirm
  attempt consumes the capability, including failed/uncertain attempts.
- Confirmation preserves raw displaced main/pending bytes and prior in-memory
  metadata in a private encrypted archive, fsyncs it before replacement, then
  atomically installs strictly validated historical rows. Existing source bytes
  are not a raw web download and no corrupt fields enter a status projection.
  Three archive slots, each at most 24 MiB, bound preserved evidence. Capacity
  exhaustion is a visible hold; no automatic rotation/deletion of prior evidence.
  Archive export/rotation beyond this bounded repair workflow remains future work.
- Only the exact previewed bounded ordinary private pending file may be removed
  after preservation. Unsafe/linked/oversized/ambiguous pending evidence is held,
  not adopted. A prior uncommitted `.restore-*` also holds repair.
  Original canonical configuration, identity/key and runtime/tunnel ownership
  are not restored, migrated, stopped or started.
- Imported open incidents become coverage-lost, with an explicit history-restore
  gap. A fresh observer epoch fences pre-repair in-flight callbacks. Imported
  rows have no live binding/tick; restore cannot make current availability,
  qualification or an activation proof. Later actual correctly bound requests
  are separate new evidence. Configuration/route/profile generation hashes
  remain intact.
- File/OS failure may leave preserved archives and an uncertain repair outcome.
  Source bytes are not automatically rolled back/adopted or deleted to hide that
  uncertainty. UI clears the one-use token, shows a hold and requires fresh
  evidence/review, never automatic replay after response loss or re-login.
- New `history_restore` gap code extends the history schema-1 event vocabulary.
  Older readers may reject and preserve it; no automatic downgrade/reset or
  probe-protocol/custody-ABI change is claimed.
- As before, the private OS-user boundary and cooperative OS lock matter.
  Identity/hash checks harden races at commit/removal points; they are not a
  kernel-level exclusion guarantee against an authorized filesystem owner
  bypassing locks between syscalls. Linux/power-loss qualification is separate.

## Executable evidence and corrective review

Initial integrated replay: **99 passed**, zero guard events.
Independent review reproduced **2 failed, 34 passed**, zero guard events:
identical-byte replacement of a pending inode after snapshot could be deleted,
and identical-byte replacement of the main inode could be overwritten.
Both require an out-of-band writer bypassing the cooperative lock; no
unauthenticated HTTP exploit was demonstrated. These are custody-hardening
defects, not harmless fixture failures.

Correction rechecks the exact bound identity and bytes immediately before
replacement/removal, and configuration/memory/epoch before commit. The encrypted
evidence archive also records the custody fingerprint. Parent retained the
original negative source/test identities and redacted synthetic output.
The original review assertions remain unchanged. Corrected six-file replay:
**135 passed**, zero guard events (`corrected-scoped.log`). Independent owned
replay and exact final installed/frozen populations are recorded separately.
Do not sum overlapping populations or count repeated tests as convergence.

Actual installed-browser confirmation then exposed a timestamp preparation
defect: a restore gap used a later wall time than its enclosing snapshot.
The advancing-clock counterexample retained **1 failed**, zero guard events
(`timing-before.log`). A single preparation timestamp now covers both; the
corrected 54-case parent/reviewer replay passed and the installed browser
workflow completed. This is functional evidence from real clock progression,
not a dismissal of the failure as a harness issue.

Two further parent counterexamples retained **2 failed**, zero guard events
(`installation-before.log`): changing the canonical key or identity after
preview did not invalidate the old crypto context. Bounded private identity/key
reads and exact installation fingerprints now guard backup/preview/confirmation,
including before commit. No key is rotated or exported. Negative source versions
and unchanged executable assertions remain recoverable from the reverse patches.

Visual inspection of the first successful installed render found stale feedback:
an earlier invalid-upload warning remained visible behind a later valid preview.
The next guided action now hides obsolete feedback; singular sample/service/
incident labels are corrected. The browser asserts that a valid preview hides
the old result. Prior passing evidence remains under `browser-pre-feedback/`
and `pre-feedback-*`; final replay is not inferred from that earlier package.

The UI uses the existing status mode, explicit disclosure, actual file download/
selection and native keyboard-cancellable review. It displays server counts,
historical-only impact, capacity and stale/uncertain outcomes. Ciphertext/upload/
preview capabilities are not stored in local/session storage or URLs; logout
clears the upload/review. Only the established login capability remains in
origin-scoped session storage. Server logs do not collect backup bodies.

## Reproduction and qualification

```text
python -P scripts/safe_pytest.py tests/test_history_recovery.py tests/test_history_recovery_review.py tests/test_diagnostic_history.py tests/test_diagnostic_history_review.py tests/test_management_server.py tests/test_management_visual_contract.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m scripts.management_history_recovery_browser --installed <isolated-wheel-install> --browser <owned-Chromium>
```

With `-P`, supply an explicit repository import root for the browser harness,
then select installed Nexus before imports. Test state, downloads and browser
profile are newly allocated below the approved private temporary directory.
Only exact owned browser execution/numeric loopback requests are allowed;
CDP request filtering and Python audit checks are defensive allowlists, not
an OS sandbox. Actual application/crypto/file/API/UI code runs, while runtime
admission/executor outcomes are synthetic; no real VPN or privileged helper.

G01–G05 follow the bounded human request/contracts. G06/G08/G09 require exact
functional/integration/regression populations; G10 retains failed inputs and
corrections. G07/G14 require actual installed renders and keyboard flow, not
inferred usability/human acceptance. G11 preserves uncertainty and separates
historical restore from live state; G12 reuses one state/control plane and
guarded browser capacity. G16 awaits exact source/index/readback/custody.
Native G00, full G17, complete accessibility/actual zoom, actual Linux/crash/
power-loss, high-traffic behavior, normal installation and G13/G15 complete
operational product acceptance remain HOLD.

## Final frozen execution

Frozen raw-Git tree: `b7d416bc2dacaf0425de2b45c4004a39046008ef`.
All **194 manifest inputs**, **90 mirror/wheel/installed file pairs** and six
unchanged style/brand/bootstrap inputs match exact bytes. Real wheel integrity,
staging, verification and candidate selection pass with `applied=False`.

Full replay: **1737 passed, 1 failed, 5 skipped, 4 deselected**, zero guard events.
The only failure remains
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`
on Windows. The explicit installed-wheel population comprises **34 files /
1064 passed**, zero guard events and confirmed isolated installed imports.
There are **56 new assertions: 20 parent and 36 independently authored**.
Counts overlap; no convergence credit from replaying the same assertions.
See `final-population.json`, `final-package.json` and exact logs.

Final installed Chromium: **8 scenarios / 9 responsive state captures / 18 PNGs**
at 360x800, 768x1024 and 1440x900. No overflow, unnamed controls, sub-44px targets,
page errors, blocked page requests or guard events. Actual encrypted browser
download, file upload, invalid input rejection, keyboard cancellation/focus
return, stale configuration refusal, corruption preservation, historical-only
restore, lost success response and session expiry/re-login all ran. The harness
asserted unchanged canonical identity/key/configuration, no service-control
action, no runtime start and unchanged synthetic admitted service membership.
Final mobile review and desktop historical/uncertain renders were inspected;
obsolete invalid-upload feedback is absent. This is a guarded loopback installed
workflow with synthetic runtime admission/execution, not live VPN qualification
or a complete accessibility/user acceptance test.

No live VPN changes, host service activation, infrastructure startup, release,
deployment, settings change or runtime merge into main. Unrelated local work
and private authority/credentials/state/logs remain excluded. Next required:
qualify practical archive custody/rotation, real platform/crash behavior and the
complete authorized installation-to-browser-to-service journey.
