# DEP-B independent review — PASS_SCOPED

**Outcome:** independent source/guard/Compose integration review and exact raw-Git-LF
native qualification PASS_SCOPED. No blocking product counterexample found in this
bounded change. This is not complete operational delivery or independent Docker replay.

Inputs: owner `4887e9899ac113a204bb5217ff953bf7f358bcab`; base/trusted parent
`c542e1443e19a7895eca1468b156312ff0ee39d8`; supplied guard-source commit
`f62cc0a46eeb0e985a11bd68139cf67f33e9d4c2`. Exact extracted inputs, including the
immutable base fixture and old guard, are in `source-custody.json`. Changes were
reviewed from base to owner, not from the mutable producer worktree.

## Custody: actual mixed-newline source, not hypothetical uniform CRLF

Independent binary reads of only the authorized actual bundle source and manifest:

- Actual tested core: SHA256 `dd37c10e55e78dc4e2efe5415478f7da753817d0333b0482e872015e967ff28e`;
  24736 bytes, 398 CRLF, 13 standalone LF, zero standalone CR.
- Actual candidate manifest: SHA256
  `8a830fe959c067c66f15eca4ca6c21101dca9e5f5941824a0021c1d922702fbc`;
  its core-file checksum exactly matches the actual file.
- Raw Git core: SHA256 `1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee`;
  24338 bytes, zero CR, 411 LF.
- **Complete binary content equality holds after replacing only CRLF bytes with LF
  in the actual file.** No trimming, decoding, whitespace or other normalization.
  `actual-source-comparison.json` retains the atoms; private manifest contents and
  actual Windows source bytes were not copied into this packet.

Previous stopped packet remains immutable:
`../depb-independent-v1/depb-independent-stop-v1.zip`, SHA256
`e4241fe4bac1a5723241e5d8a77e1fcc9ae577ec275cf004eac2a03cbdfe819c`.
That attempt executed zero native cases, with49 NOT_RUN; it is not retrospectively
PASS. Its uniform-CRLF reconstruction hash `99926202…` remains a mismatch, but
describes hypothetical bytes, not the tested file. The old assertion was a
**validation-custody assumption error**, not a product defect or contradiction
of the producer's newline-only statement. Parent explicitly authorized this
actual-source comparison and a fresh remaining native execution.

## Independent source review

1. **Canonical guard, lines204–229:** the sole runtime delta is the Binds predicate.
   The empty/null Binds path remains as before. Nonempty Binds must be an actual
   Array of count1 whose sole element is a string exactly equal to the selected
   canonical name plus `:/var/lib/nexus:rw`; name grammar is anchored with
   `\A...\z`. No host-path/socket/anonymous/foreign-volume/mode permission is
   introduced. Simultaneous non-null structured HostConfig.Mounts is refused.
   Raw inspect representation is never rewritten.
2. **Independent actual-mount proof remains conjunctive:** precisely one actual
   mount, Type=volume, selected Name, canonical Destination and strict boolean
   RW=true. Forged Type=bind, absent/extra/foreign/read-only/malformed observed
   mounts do not gain authority merely from a good Binds string. Absence refusal
   is source-grounded; no new absence-case execution is claimed.
3. **Security/identity preserved:** UID10001, readonly root, nonprivileged boolean,
   dropALL/no additions, no-new-privileges, Devices/DeviceRequests refusal,
   resource limits, canonical entry/Cmd/workdir/state env, image/session/exact-ID
   checks, expected strict boolean liveness, sole loopback management publication
   and dedicated network checks are unchanged. This is not a broad security audit.
4. **Generator:** validates explicit immutable image spelling, names/port/source
   identity and exact wheel hash; verifies93 package hashes and five console
   metadata entries before writing a fresh directory. Generated Compose selects
   sole named external state and network, management-only hardening, never-pull
   image, loopback mapping, no socket/devices/TUN/cap-add. Copies the shared core
   without source transformation. No application/schema/backend/default changes.
5. **Thin entry:** validates local checksums and shared serialized identity fields,
   saves consent/evidence/browser arguments before dot-sourcing. The replacement
   Get-NexusLaunchPlan uses the legacy qualified-ID validator for its unchanged
   name/target/port contract, then substitutes ONLY the manifest-matching image.
   This rebind is **not publisher or wheel-in-image authentication**. Mandatory
   production image inspection still checks exact local ID/Linux/amd64/config;
   stopped container binding independently checks image/session/security before
   Start. Thus the new ID is not allowed to skip actual runtime inspection.
   Image-to-qualified-wheel identity remains supported by producer installed proof
   for the named candidate, not established for arbitrary edited manifests.
6. **Creation/order:** only container-create becomes Compose create with no-build,
   pull never and no-recreate. The fresh nonce is passed by child environment and
   restored, not normalized out of observations. Existing volume/network creation
   adds image binding labels and checks them on inspection. Compose prerequisite,
   consent, fresh-name refusal and resource checks remain before stopped creation;
   full stopped binding remains before Start (core lines268–322). Health/browser/
   ownership-checked failure handling remain canonical. Consumer has no host
   Python, checkout or hand-written Docker argv requirement; producer does.
7. **Lifecycle ceiling:** manager still checks current core/manager hashes against
   ownership authority and calls the shared guard. New core bytes stale old
   manifests (`owned_source_authority_stale`); no adoption/migration, source-hash
   rewrite or old-instance operation is justified. Source-only authority excerpt
   and full-source hash are included; no protected state was read.

No material uncovered predicate gap requiring extra adversarial cases was found
in this scoped review. Existing tests and semantic oracles were unchanged; no
new testing framework, controls or added cases.

## Exact independent native execution

Supported existing Python orchestrator:
`F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/depb-independent-v2/run-native.py`.
No Python product tests were executed.

Native command (full exact argv in `native-execution-v1/command.json`):

```text
C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -NonInteractive -File tests/management_compose_binding_offline.ps1 -Adapter source/Start-NexusManagementCandidate.ps1 -OriginalAdapter dependencies/Start-NexusManagementCandidate.ps1 -FixtureSource dependencies/management_launch_candidate_offline.ps1 -Root native-execution-v1/results
```

Paths above abbreviate absolute argv rooted in this packet directory; cwd is
`G:/NexusQualification/depb-independent-v2`, not the checkout. Windows PowerShell
5.1.26100.9818. New result/temp/LOCALAPPDATA roots are all under this new G: root;
the older result/stop markers were not reused or overwritten. Dot-sourcing
defines functions without invoking the product workflow; fixture function and
mutation definitions are extracted by AST, not by running the old70-case runner.
External Docker/socket/port/storage/browser functions are never invoked.

**One run, exit0, 49/49 PASS, stderr empty**, marker
`CANONICAL_GUARD_49_OF_49_PASS_NO_EXTERNAL_CALLS`; process elapsed1.094s.
Exact ordered per-case expected/actual acceptance is retained in
`native-execution-v1/results/guard-results.json`:

| Population | Result |
|---|---|
| Actual-equivalent Binds rejected by immutable old guard |1/1 |
| Candidate empty/Compose representations × stopped/running |4/4 |
| New exact representation, actual mount and device negatives |18/18 |
| Invalid canonical volume grammar |4/4 |
| Existing direct identity/security/port/network/argument negatives |22/22 |

The18 include host path/socket, extra/null/scalar Binds, wrong name/target/mode,
missing mode, anonymous state, mixed structured mounts, forged actual Type,
foreign actual name/target, false/string RW, extra actual mount and DeviceRequests.
Legacy22 include added capabilities/TUN/root-security/publication/argument/env/
network/resource negatives. All actual outcomes equal original expected outcomes.
This deliberately repeats the producer49 for independent raw-LF evidence:
**zero new unique cases, not98 distinct cases**. No Python50/native2/old70/full/
layout/UI/batch/backend/build/browser/lifecycle population was rerun.

## Evidence attribution / holds

Independent: actual-source/manifest custody, raw-Git extraction verification,
changed source review, exact raw-LF native49.
Producer-carried only: corrected image `ef1bf377…`, wheel `19d8ad49…`,
installed93/entry5/no orphan/no package pyc/17 unchanged dependencies; fresh
source-free consent→stopped binding→Start→health200/API401→served7→token-free
headless browser/private-file form login→empty runtime-unapplied application,
and exact owned nonrunning teardown. These were read only from the immutable
public-safe producer qualification/receipt. No independent Docker replay claimed.
Original FROM build failure and original Binds-before-Start failure remain carried
and unaltered, not relabelled passes.

Self-checksums establish local custody, not publisher authentication. Expert
private-file token login does not close ordinary protected low-effort handoff.
Docker/image acquisition, publisher/release, GUI/other hosts, new-core actual
owned lifecycle, persistence/update/rollback/uninstall, human/accessibility,
live VPN and full coherent G13/G15/G17 acceptance remain separate/held.
**Complete operational delivery remains NO.**

No owner/parent code writes, pushes, subagents, global trust/permission changes,
Docker/socket/browser/network calls or old-resource operations. Exact private
directive/native methodology was not recovered here; G00/native certification
remains HOLD. Governing AGENTS/handoff/goal/unit/approach/deploy constraints were
read in v1 and carried, not reloaded as a new process population. Parent owns
coherent integration/publication/readback/index; no G16 publication claimed here.

Approach: selected changed-risk source review + missing raw-LF proof vs unnecessary
full workload replay. Newly closed bounded obligations: independent changed-source
review and raw-LF native execution only; no new end-to-end operational obligation.
One stopped preflight, one parent-authorized actual-source comparison, one native
run; no automatic repair/retry. Total active/wait time, tokens/provider/compute
cost unknown; native subprocess wall time alone is recorded. No measured
efficiency, usability, method certification or convergence claim.

Public-safe packet is explicit-allowlist only: public raw source/dependencies/diff,
producer public summaries, source-custody metadata, synthetic native results,
commands/review and SHA manifests. No private manifest/raw logs, host inventory,
tokens/sessions/CSRF/keys/protected-state fingerprints or browser profile exports.
