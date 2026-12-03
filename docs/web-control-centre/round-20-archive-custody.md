# Round 20 — guided encrypted archive custody and capacity recovery

Receipt NEXUS-DEV-20261203-20. Parent:
`71ba9dda0655e141ebf93f9b48bb8a27143c62fd`. Feature branch only.

## Recovery, human objective and bounded choice

Recovered AGENTS, handoff, goal, protected deployment/design requirements and
round 19 source/publication. Preserve intervening work: round 19 is complete for
its declared increment, not a whole-product or live qualification. Pinned private
v0.3 directive SHA-256:
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`;
separate native recovery index:
`e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Private source remains outside public Git. Native authority remains incomplete;
actual substitute is bounded role-based development, executable counterexamples,
installed integration and exact custody, not native-method execution/certification.

Explicit next request: authenticated guided encrypted archive export and explicit
capacity recovery without automatic evidence deletion; replay installed browser
workflow and publish exact GitHub readback. Round 19 intentionally held repair at
three retained archives. NO_CHANGE preserves evidence but leaves normal operators
at that dead end. Automatic rotation loses evidence without consent. Generic
filesystem browsing/removal adds unnecessary authority. Selected fixed-purpose
encrypted export → saved-copy acknowledgement → review → explicit removal of one
selected local archive. No bulk delete, background rotation, arbitrary path,
shell, runtime action, key rotation or configuration restore.

Reuse the canonical HistoryRecovery instance, existing evidence cipher/private
file reader/OS lock, instance identity/key, authentication/CSRF, native dialogs,
design tokens/components and guarded installed browser runner. New ArchiveCustody
owns only one bounded transient review capability; it is not a second
configuration/runtime authority. No new third-party dependency or daemon.

Fresh four-file baseline: **109 passed**, zero offline guard events.
Parent performed coordinator/product/architecture/UX/developer roles sequentially.
An independent reviewer authored 60 separate executable cases and negative
evidence. Parent replay after correction is not independent final replay.

## Fixed contracts and operator consequences

- Four fixed authenticated POST operations:
  `/api/history/archives/{list,export,preview,confirm}`. Existing loopback/Host/
  Origin/session/CSRF/query/no-store rules apply before parsing. Ordinary 16 KiB
  request bound remains; this slice adds no upload/body-limit exception.
- Archive IDs are exactly 32 lowercase hex characters. The server constructs the
  fixed filename under private diagnostic-history storage. Caller paths, file
  names, configuration contents and runtime controls are not accepted.
- Listing returns archive ID, preserved time, ciphertext size/digest and explicit
  capacity. It authenticates the bounded private ciphertext without returning
  decrypted main/pending/memory data. Unknown schema/kind/instance, malformed
  names, tampered/foreign/purpose-mismatched ciphertext, unsafe/linked/oversized
  files and over-capacity inventories hold custody, never erase evidence.
- Export returns exact unchanged authenticated ciphertext in a distinct
  `encrypted-preserved-evidence` JSON envelope, downloaded as `.nxevidence`.
  It is **not** an importable history backup; history upload rejects both this
  envelope and its ciphertext under the separate backup purpose. The separate
  session-bound export token is not written into the downloaded file.
- A five-minute monotonic export capability binds the exact installation and
  complete bounded archive inventory: names, identities, sizes and SHA-256 bytes.
  Literal boolean saved-copy acknowledgement is required for removal preview.
  There is no honest server proof that a browser download was saved durably:
  API returns `downloaded_copy_verified=False`, and UI says so. The operator
  must retain the encrypted file with the matching installation identity/key.
- Preview is read-only, shows exact archive identity, size, preserved time and
  SHA-256, describes permanent **local** removal, and issues a fresh 60-second
  one-use confirmation. Safe default focus is Keep local archive; Escape keeps
  evidence and returns focus to archive review. Export/list/preview never delete.
- Confirmation consumes its capability before work, acquires the cooperative
  private OS lock, rechecks inventory/installation, authenticates selected
  ciphertext, then rechecks inventory/installation/time **after authentication**
  immediately before unlink. It removes only the selected fixed local archive
  and fsyncs the directory where supported. Identity/key/configuration, main/
  pending diagnostic history, diagnostic memory/epoch and runtime remain unchanged.
- Session/token/phase mismatch, expiry, clock rollback/nonfinite monotonic time,
  cancellation/login/logout, changed selected/peer archive or installation hold
  confirmation. A failed acknowledgement or confirmation consumes the attempt.
  Removal errors/lost responses are uncertain: no retry, automatic rollback,
  collateral deletion or claim that the archive survived. Review the list again.
- Existing history repair is unchanged: its new archive can use an explicitly
  freed slot, but a downloaded archive never grants live availability/probe/
  activation authority. No normal operator JSON/CLI editing is introduced.
- Existing schema-1 archive format and purpose key remain canonical. No migration
  or new cryptographic format for on-disk evidence. Other/unknown historical
  formats require qualified manual custody, not blind export/deletion.
- Filesystem ownership remains a trust boundary. Cooperative locking plus
  identity/hash checks do not provide syscall-level exclusion against an
  authorized out-of-band writer between the final check and unlink.
  High-traffic/maximum-size UI responsiveness and actual POSIX/power-loss custody
  are not inferred from bounded Windows tests.

## Experiment and correction ledger

Initial five-file parent integration: **106 passed**, zero guard events.
Initial installed browser workflow completed: actual history backup/repair replay
plus full-capacity export, saved-copy review, cancellation, stale-identity
refusal, selected removal, resumed repair and uncertain-response recovery.
Final frozen replay below supersedes this earlier package, not its retained data.

Parent counterexample exposed a post-read authentication race: replacing the
selected inode with identical bytes during decryption still deleted that new
file. Initial test injection itself failed because the Rust Fernet instance's
`decrypt` method is read-only; this setup failure remains in
`identity-fixture-before.log`. A delegating cipher wrapper corrected only the
test injection. The unchanged deletion assertion then reproduced **1 real
failure** (`identity-before.log`).

Independent review retained **3 failed / 57 passed**, zero guard events:
the same inode race and canonical identity/key changes during authentication.
All require an out-of-band local writer bypassing the OS lock; no unauthenticated
HTTP exploit is claimed. Parent replayed those exact unchanged 60 assertions on
the exact original production snapshot and reproduced **3 failed / 57 passed**
(`review-before.log`). The precise old source reconstructs from
`identity-before.reverse.patch`, including its expected hashes.

Correction revalidates the bound inventory and installation after authentication,
then rechecks the removal lease before unlink. Strict archive-envelope checks
also hold unknown outer fields/types without interpreting preserved corruption.
Corrected six-file integration: **167 passed**, zero guard events, including all
22 parent and 60 independently authored cases. Reviewer completion encountered a
tool-level failure after writing its source/test/result artifacts; no fresh
independent successful final replay is claimed. Available negative artifacts
were recovered; no test assertion was weakened or discarded.

The first complete frozen/installed/browser replay also passed its declared
scope, but rendered review showed an obsolete capacity-full message lingering
after archive-list recovery. Starting archive review now hides that prior
history-action feedback; a browser assertion checks it after successful removal.
Earlier complete results and renders remain under `pre-feedback-*` and
`browser-pre-feedback/`. Final replay uses the refined installed UI, not an
inference from the earlier wheel.

## Reproduction and qualification

```text
python -P scripts/safe_pytest.py tests/test_archive_custody.py tests/test_archive_custody_review.py tests/test_history_recovery.py tests/test_history_recovery_review.py tests/test_management_server.py tests/test_management_visual_contract.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m scripts.management_archive_custody_browser --installed <isolated-wheel-install> --browser <owned-Chromium>
```

With `-P`, supply the repository root explicitly for harness imports; the runner
selects installed Nexus before application imports. State/download/browser
profile are new approved private-temp fixtures. Actual HTTP/authentication/
filesystem/crypto/UI run, while runtime admission/execution remain synthetic.
Guarded exact owned browser execution and numeric loopback only; this is not
an OS sandbox. No live VPN or privileged helper.

## Final frozen execution

Frozen raw-Git tree: `520c087c7cdd2174e827dbe5888c106606c70f00`.
All **198 manifest inputs**, **91 mirror/wheel/installed file pairs** and six
unchanged style/brand/bootstrap inputs match exact bytes. Actual built wheel
integrity, staging, verification and candidate selection pass; `applied=False`,
not host installation.

Full regression: **1819 passed, 1 failed, 5 skipped, 4 deselected**, zero guard
events. Sole retained Windows failure:
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
Explicit isolated installed-wheel replay: **36 files / 1146 passed**, zero guard
events and confirmed installed import ownership. Exact node IDs, package versions,
source blobs/hashes, wheel hash and file population are in `final-population.json`
and `final-package.json`. New cases: **22 parent + 60 independently authored**;
overlapping/repeated populations are not convergence credit.

Installed Chromium: **15 scenarios / 18 responsive captures / 36 PNGs** at
360x800, 768x1024 and 1440x900. This replays the eight prior history scenarios
plus seven archive/capacity scenarios: full-capacity hold, actual encrypted
evidence download without deletion, explicit cancellation/focus return,
identical-byte inode replacement refusal, only selected local removal,
successful guided history repair using the freed slot, and uncertain-response
refresh without replay. No page overflow, unnamed controls, sub-44px targets,
page errors, blocked page requests or guard events. Final mobile removal review
and desktop freed-capacity renders were inspected; obsolete full-capacity
feedback is absent. The harness asserts unchanged canonical key/identity/config,
no service-control action, no runtime start and unchanged synthetic service
membership. Runtime admission/execution remain synthetic; no live proof follows.

G01–G05: bounded explicit request and canonical ownership. G06/G08/G09:
record exact functional/integrated/regression populations, not only a successful
build. G10: retain negative source, fixture failure and assertions. G07/G14:
actual installed render/keyboard/modal/responsive evidence, not human acceptance
or complete accessibility. G11: evidence preservation, uncertain outcomes and
explicit user custody remain distinct. G12: reuse guarded integration and
fixed-purpose crypto/file components. G16 awaits exact source/index/readback.
Native G00, full G17, actual Linux/crash/power-loss, normal installation-to-service,
full accessibility/actual zoom, live routing and whole-product G13/G15 remain HOLD.

No runtime merge into main, release, deployment, live VPN, host service activation
or settings changes. Unrelated local CI/probe/evidence/log work remains excluded
and preserved. No private authority source, keys, credentials, raw private logs
or conversation evidence are published. The public failure log is a synthetic
derivative with private test-path redaction and declared source hash.
