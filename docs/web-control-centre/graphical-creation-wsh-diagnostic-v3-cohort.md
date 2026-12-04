# One diagnostic WSH v3 cohort — actual initial-state HOLD

Base `c526713fb246b29390ddf8c068cb013fd3b8b517`.
Exactly **one** fresh authorized diagnostic cohort ran; no retry.
**HOLD `initial_EDIT_state_unproved_no_close`**, observer exit1.

Frozen v3 entry `bf97491f…3eac2`, helper `ee98744f…73e29`, production13,
inspector and CLI v2 guard were unchanged. New outer v3 differs from outer v2
only by the entry filename; [exact diff](evidence/graphical-creation-wsh-diagnostic-v3-cohort/outer-v3.diff)
reverses to v2 bytes. Source/package/artifact identities frozen before launch;
production13, manifest, ZIP and all frozen sources match afterward.

## Recorded observations, not inferred causes

- Original WScript launcher guard and app discovery guard passed.
- First **and** last inspector snapshots: **MatchingWindows0**; all count
  fields0 and Boolean fields false. No canonical Form matched those samples.
  The default false fields do **not** identify a particular control defect.
- At the failure snapshot, app **HasExited=true** was readable; ExitCode was
  unreadable/null, with **no exit0 attestation**. Launcher **HasExited=false** was readable.
  The app's exit reason remains **UNKNOWN**.
- Both existing reader tasks were available, but both processes were not
  already terminal. Therefore **zero internal reader waits**, no diagnostic
  stream capture files, and **no internal EOF attestation**. Outer EOFs were
  observed; they do not substitute for internal EOF or app/launcher exit0.
- **Zero normal close or other UI actions**, no forced cleanup or post-HOLD
  UI reads. No Check/Create/Consent/Read/Handoff/token/Docker/browser/clipboard/
  live operation. Diagnostic observations did not upgrade the original HOLD.

One permitted read-only disposition snapshot later found the known launcher,
app and observer PIDs, and their direct children, absent. **No retained known
hosts** require disposition. Absence does not establish prior exit0/internal
EOF; no global or other-owner audit is claimed.

Outer observer stdout/stderr files are privately available; diagnostic internal
stdout/stderr captures are absent because their drain precondition was false.
Raw output was not inspected or published. All custody is private under
`G:/NexusQualification/creation-wsh-diagnostic-v3-cohort-private-v1/`.

[Immutable source identities, allowlisted view/exit/EOF fields and custody](evidence/graphical-creation-wsh-diagnostic-v3-cohort/qualification.json).
Original/v2/owner results and negative/positive history remain untouched.
No14-pure/Emergency/Affected761/core/full/old-UI replay or midrun source edit.

**Stopped after this cohort.** No further proposal or launch. Parent assesses
the recorded observations; viewer work remains independent. Actual creation
CLOSED; no ordinary installation, full-method or human acceptance. Owner branch
only; parent owns feature integration/main index.
