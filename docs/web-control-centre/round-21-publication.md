# Round 21 — process-crash custody publication

Date: 2026-12-03. Feature branch only; no live VPN or host-service changes.

- Source: `3fe0b37e2cb482a501f7b6a01c8183a280e9b772`.
- Parent: `0a4f07fcfc379b0fe2c5dad8f8689706cc72f22e`.
- Published tree: `b47070c411b00ed4e9e736d12da126aca33dca7b`.
- Exact GitHub readback: **152 changed paths / 123 unique blobs PASS**.
  Commit, parent, tree, feature-branch head and changed bytes match;
  see `evidence/round21/source-readback.json`.
- Main index: `dd81dcaaf3e37fb18b264b3852fddc173177359e`,
  parent `90b0a8ef5f4200a440581dd83f2e848313be3ba9`.
  **README.md only**, exact byte readback PASS, SHA-256
  `068648010597c1ee8b3ef5f1263e9399cdffdc18ffc100d545ff71db58265fd5`.
  Eight immutable links: seven file links plus one source-commit link.
  See `evidence/round21/main-index-readback.json`.

Independent read-only custody found **no material mismatches** across all 152
changed files, 201 input identities, 91 mirrors, eight unchanged inputs, 36 PNG
hashes and seven UI assets. It checked original production/harness/unit and
pre-strengthening reconstructions, final process-record consistency and the
README-only index and immutable links. See
`evidence/round21/independent-custody.json`. This is not fresh process/browser/
product execution or independent wheel inspection. Its pending-publication field
describes the report before this follow-up; the adopted reports and this receipt
require their own exact readback. G16 passes for the declared source/index custody
scope after that readback, without overriding native/full G17 or product holds.

## Delivered increment and actual process evidence

An owned standalone qualification harness launches actual separate Python
processes against installed Nexus with newly allocated private state. It binds
the exact direct interpreter/argv/cwd/environment, copies immutable worker source,
checks source/dependency import origins and worker hashes, verifies handle/
executing PID equality, and prohibits worker network/child launch. Existing
offline pytest process/network protections are unchanged. No listener or runtime
factory starts.

Final replay: **10 cases, 47 workers, 9 forced terminations**, PASS, zero guard
events. Instrumented boundaries cover partial/pending snapshot writes,
replacement, encrypted archive completion, restore scratch completion, pending/
archive removal, lost review/session memory and a separate-writer CAS race.
Restart remains historical only: unknown availability, before-restart samples,
nonempty unresolved coverage-lost incidents when history survives and restart
gaps. Exact displaced-byte digests authenticate from preserved archives in fresh
processes. Canonical configuration/identity/key bytes remain unchanged.
See `evidence/round21/process-final.json`.

Actual termination after a restore scratch write reproduced a product dead end.
Explicit guided repair now preserves at most one canonical-shape scratch
candidate plus one history pending file before replacement/removal. It never
adopts scratch contents; malformed/multiple/unsafe/oversized/stale candidates
still hold. Existing archive format/limits, authentication, control authority
and all UI assets remain unchanged.

## Frozen and installed validation

Frozen raw-Git tree: `71d87e1d62444535f0a4c12e73e68fad6e442866`.
All **201 inputs**, **91 mirror/wheel/installed pairs** and eight unchanged
static/bootstrap inputs match exact bytes. Actual wheel integrity, staging,
verification and candidate selection pass with `applied=False`; not host install.

```text
Full regression:
1 failed, 1866 passed, 5 skipped, 4 deselected
Offline guard blocked events: []

Explicit installed-wheel population, 38 files:
1193 passed
Offline guard blocked events: []
```

Sole retained Windows failure:
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
Exact source/dependency identities and node IDs are in `final-population.json`;
installed population and wheel hash are in `final-package.json`.
New cases: **18 parent + 29 independently authored**. Independent unchanged
29-case replay passes at its recorded hashes; final harness acceptance refinements
received static review and producer replay, not independent process execution.

Unchanged installed HTTP/browser regression: **15 scenarios / 18 responsive
captures / 36 PNGs**, zero overflow, unnamed controls, sub-44px targets, page
errors, blocked page requests or guard events. This is separate from the process
harness; no browser/server surviving the forced kills is claimed. Observations/
bindings are synthetic; no live endpoint or full routing proof.

## Retained failures and qualification ceiling

Initial Windows audit-command adaptation, venv-wrapper PID mismatch and mutable
worker-source fixture attempts are separately retained, not promoted into
process-crash qualification. A frozen old installed replay reproduced the real
scratch failure after five actual terminations. Parent unit **1 failed / 17
passed** and independent **8 failed / 21 passed** are preserved; originals
reconstruct from published reverse patches with hashes. No deletion assertion
was weakened. The first complete positive replay remains separately labelled
before final nonempty-incident/valid-PID-metric refinements.

Actual forced Windows Python-process termination at instrumented persistence
boundaries is **not power loss, kernel/OS crash, Linux/POSIX/filesystem
certification, normal installation-to-service, complete accessibility, live
routing or human acceptance**. Compound repeated crashes producing multiple
abandoned candidates and worst-case archive capacity remain qualified-custody
holds. Native G00/full G17 and complete-product G13/G15 remain HOLD.

No private method source, key, state, capability, raw application log or
conversation evidence was published. Synthetic worker-error derivative declares
path redaction and newline normalization. Unrelated CI/probe/evidence/log work
remains preserved and excluded. No runtime merge into main, deployment, release,
host service activation or settings changes.

Next required: actual suitable Linux/filesystem and clean-install qualification,
plus compound-crash/maximum-capacity recovery. Check environment and permission
before any infrastructure or live operation; do not substitute another mock for
the missing operational acceptance.
