# Stage05 narrow repair — observe the final replacement CAS read

Parent `73ec6d5974832dcd9fd9c31f40b375db53c7c707`.
Status: **LOCAL_ONLY; affected producer checks pass, independent/stage HOLD**.

## Original counterexample and scope

Coordinator's exact synthetic source and first log remain read-only at
`G:/NexusQualification/stage05-replace-observation-v1/test_replace_observation.py`
and `first-run.log`. The test function, including its final inequality assertion,
is copied unchanged into the owned producer test file; AST equality is verified.
Source/log hashes and an allowlisted failure derivative are in
[replace observation validation](producer/replace-observation-validation.json).
The original candidate4 source/wheel/installed artifacts remain unchanged.

The coordinator executed candidate4 source: **1 failed in1.06s**, zero audit
events. `_transact` read normal bytes; `_replace`'s direct final CAS read actually
observed injected changed bytes and rejected the write. Restoring exact original
bytes then resurrected the old token. This is an **observed** external write,
not the unobserved ABA hold. The later Windows debug-log cleanup PermissionError
is retained separately and is not the assertion's cause.

Owned replay before repair: **2 failed,1 passed,29 deselected in4.57s**.
The original mismatch case and an additional final-read-unreadable case failed;
unchanged-file `os.replace` I/O failure already preserved the proof correctly.
No earlier passing population is reclassified as a new candidate5 execution.

## Minimal repair and policy

Only mirrored `management/configuration.py` changes package bytes:
the actual final `_replace` CAS read now invalidates identity trust when it
observes bytes different from the trusted revision, or cannot read the file.
It still performs the original revision check and raises the original failure;
there is no retry or commit on mismatch.

No UUID mint or token-map rotation occurs during that failed transaction.
Later projection mints fresh proof from unknown trust; restoring an old digest
cannot resurrect old proof. Unreadability is conservatively unknown because
the final boundary could not establish unchanged bytes. This is deliberately
different from an `os.replace` failure **after a successful unchanged-file read**:
no contrary observation occurred, so existing trust/proof is retained and an
explicit retry remains possible. Failed unchanged-file validation/400/409
behavior remains covered by preserved tests.

No new schema, protocol, auth, credential, engine, UI or broader locking policy.
The server/browser assets match candidate4 exactly. R01–R07 remain HOLD pending
affected independent review and parent integration; unobserved byte-identical
external ABA and full interprocess/operator/instance continuity remain unproved.

## Immutable candidate5 and actual replay

[Candidate5 custody](candidate5-custody.json):

- Source: `G:/NexusQualification/ux-stage05-runtime/candidate5-source`.
- Installed: `G:/NexusQualification/ux-stage05-runtime/candidate5-installed`.
- Wheel: `G:/NexusQualification/ux-stage05-runtime/candidate5-artifacts/nexus_router-0.1.0-py3-none-any.whl`.
- SHA256 `4cbb57d4323fc25132ac5fdcf60507eec37ef7be8fcd1702ba3bf4ff38416a64`.
- Package manifest `1fd21357e0b608c8a6d6906362e367977ae60c7e00f0c4cecce8971252c8ec69`.
- All92 source/root/wheel/installed files and five console entries match.
  Binary mirrors and normalized working/staged package identities are checked.
  Only `nexus/management/configuration.py` differs from candidate4.

The existing supported F: Python, G: offline build backend, unchanged guards and
child-only G: state/temp/owned Chrome are reused. No dependency/global changes.

| Candidate5 execution | Result |
| --- | --- |
| Same scoped18 source files | **625 passed,91.64s**, zero audit events |
| Actual installed final-CAS mismatch/restored bytes | **7/7** |
| Actual installed unreadable final-CAS read/restored access | **7/7** |
| Actual installed unchanged-file replacement I/O failure/explicit retry | **8/8** |
| Normal native port/conflict/proof/CAS/persistence task | **12/12** |

Source625 preserves the old602+20 cases plus three additional cases. Every
candidate4 producer function/decorator is AST-identical; no old source
assertions/populations/guards are weakened or removed.

Actual HTTP fixtures call the canonical `_replace` and inject faults only at
the owned configuration file/final I/O boundary. They restore original bytes,
check no commit or automatic retry, sample unchanged token maps **inside** the
failed transaction, and exercise native Refresh. Mismatch/unreadability holds
original B/D and rejects an explicit fresh-CAS/old-proof HTTP probe with distinct
identity409 and unchanged bytes. Unchanged I/O failure retains proof, permits a
separate explicit native retry and actually persists port8002. The normal port
case verifies the unchanged mandatory protocol, exact body and reviewed CAS.
No activation/runtime plan/action; completed runs have zero audit/page/blocked
events. These are actual installed HTTP/store/browser tests, not Python JS models.

## Handoff and retained ceilings

Candidate4 **622/1194** and broad UI compatibility remain their historical cohort
in [metadata receipt](producer-metadata-receipt.md). Candidate5 installed1194 and
broad UI are **NOT_RUN**, intentionally not repeated before affected independent
review. Parent owns one final raw full/Docker/zoom qualification.

The original private method authority/native limitations remain unchanged.
No old owner/coordinator/original F: worktree edit, merge/rebase/reset, Docker,
live VPN, operator-state operation, release or push. Only R04 execution metadata
gets the narrow follow-up history/evidence; other R/P/E outcomes are untouched.
Next: independent affected replay on candidate5 and parent review of the local
coherent repair commit. No remote readback or stage closure claimed.
