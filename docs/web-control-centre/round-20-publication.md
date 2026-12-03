# Round 20 — encrypted archive custody publication

Date: 2026-12-03. Feature branch only; no live VPN or host-service changes.

- Source: `9d5e594f4778b508a53b1593ff5c580b36d92c4a`.
- Parent: `71ba9dda0655e141ebf93f9b48bb8a27143c62fd`.
- Published tree: `351244337e606fbf8121c44334b0efca779157a2`.
- Exact GitHub readback: **147 changed paths / 116 unique blobs PASS**.
  Commit, parent, tree, feature-branch head and all changed bytes match;
  see `evidence/round20/source-readback.json`.
- Main index: `90b0a8ef5f4200a440581dd83f2e848313be3ba9`,
  parent `9a46dc64c4ed25dfa8075bcd910362b5356bc02b`.
  **README.md only**, exact byte readback PASS, SHA-256
  `93762fe616bb1509a61cacb6820f75e9e963df5a514855aaf79946af6a18f592`.
  Eight immutable links: seven file links plus one source-commit link.
  See `evidence/round20/main-index-readback.json`.

Independent read-only checksum review found **no mismatches** across all 147
changed paths, 198 input identities, 91 mirror pairs, six unchanged inputs,
36 PNG hashes, seven UI assets, original/final source reconstruction and
independently authored test hashes. It separately checked the main README bytes,
parent, README-only diff and eight immutable links. See
`evidence/round20/independent-custody.json`. This is publication custody, not a
fresh functional/browser replay or wheel/installed inspection. Adopted reports
and this follow-up receipt require their own exact remote readback. G16 passes
for the declared source/index custody scope after that readback; native/full G17
and product/platform holds remain unchanged.

## Delivered increment

Authenticated diagnostics now list known preserved recovery archives and download
their exact encrypted evidence, without exporting raw corrupt bytes. To free
capacity, the operator acknowledges saving a copy, reviews the exact selected
archive and explicitly confirms permanent removal of only that local copy.
The server does **not** claim it verified the downloaded file was saved durably.
No automatic rotation, deletion, bulk removal or arbitrary path/file operation.

Five-minute export and 60-second removal capabilities are session/installation/
inventory bound and single-use. Post-authentication checks reject changed file
identities/bytes, changed peers, installation changes and expired time before
removal. Unknown/unsafe/tampered/foreign/oversized evidence holds custody.
Cancellation keeps local evidence; uncertain outcomes require fresh list/review,
never automatic replay. A freed slot allows the existing guided history repair
to continue. No history-memory/epoch/configuration/key/identity/runtime mutation
is part of archive removal.

## Actual execution evidence

Frozen raw-Git tree: `520c087c7cdd2174e827dbe5888c106606c70f00`.
All **198 manifest inputs**, **91 mirrored/wheel/installed files** and six
unchanged style/brand/bootstrap inputs match exact bytes. Actual wheel integrity,
staging, verification and candidate selection PASS with `applied=False`; not host
installation.

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
1 failed, 1819 passed, 5 skipped, 4 deselected
Offline guard blocked events: []

Explicit isolated installed-wheel population, 36 files:
1146 passed
Offline guard blocked events: []
Observed installed import: nexus\__init__.py
```

Sole retained Windows failure:
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
Exact environment/source/node IDs are in `final-population.json`; installed
population and wheel identity are in `final-package.json`.

Installed Chromium: **15 scenarios / 18 responsive captures / 36 PNGs**.
Eight prior history workflows plus seven archive/capacity workflows pass.
Actual encrypted browser downloads, saved-copy acknowledgement/native review,
keyboard cancellation/focus return, stale inode refusal, selected-only removal,
resumed history repair and lost-response list recovery run against installed
HTTP/crypto/file/UI code. No page overflow, unnamed controls, sub-44px targets,
page errors, blocked page requests or guard events. Final mobile confirmation
and desktop freed-capacity renders were inspected. Runtime admission/execution
remain synthetic, not live VPN proof. No service action or runtime start.

There are **82 new cases: 22 parent + 60 independently authored**.
Independent original replay found **3 failed / 57 passed** on its recorded old
source. Parent reproduced that exact result on the exact original production
bytes, then passed the unchanged assertions in scoped/frozen/installed replay
after correction. Reviewer continuation had a tool-level failure after producing
the negative artifacts; no final independent successful functional replay is
claimed. Repeated/overlapping populations are not convergence credit.

## Retained failures, qualification ceiling and next frontier

An identical-byte inode replacement during decryption and canonical identity/key
changes during decryption could previously be deleted under the old context.
All three corrected assertions require an out-of-band local writer bypassing the
cooperative lock; no unauthenticated HTTP exploit or syscall-level race freedom
is claimed. Original source reconstructs from the published reverse patch with
declared exact hashes. Initial Rust-method test-injection setup failure and the
later actual deletion failure are separately retained; assertions are not
weakened. Earlier passing package/browser evidence remains separate from the
final UI feedback refinement and full replay.

Native G00/full G17, actual Linux/POSIX/crash/power-loss, maximum-size/high-traffic
responsiveness, normal installation-to-service, full accessibility/actual zoom,
live routing, human acceptance and whole-product G13/G15 remain HOLD. A browser
download is neither durable external custody proof nor a whole-installation
backup; matched identity/key custody remains the operator's responsibility.

No private methodology source, keys, credentials, raw private logs or conversation
evidence was published. Synthetic failure-log derivative declares path redaction
and line-ending normalization. Unrelated CI/probe/evidence/log work remains
preserved and excluded. No runtime merge into main, release, deployment, host
service activation or settings changes.

Next bounded frontier: qualify real process-crash/restart custody using isolated
private state without live VPN, then extend actual platform/installation journey
qualification when an authorized suitable environment is available. Compare
process-exit/crash boundaries with current single-process restart and injected
file failures; do not call Windows process tests Linux/power-loss proof. Reuse
existing installed fixture and exact file/crypto contracts rather than adding a
parallel engine or broad restore authority. Full Linux/normal-install/live
acceptance remains separately required.
