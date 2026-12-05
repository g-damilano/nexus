# Independent SOURCE/SECURITY re-review

**ACCEPT_SCOPED_SOURCE** at `518760cbba42de9afb60b826919973ebc48231a1`.
This replaces neither the original candidate HOLD nor its retained witness.
Original candidate `a7737eb5e8dd289056d6427362cbc068f112e94d` stays failed.

## Closure predicate and exact delta

The witnessed ordinary `..` spelling must refuse before source lock, destination
creation or canonical-state mutation. The exact retained original test function
was executed FIRST, without editing its body/helpers; only its module ROOT was
bound to fresh owned resources. Its immutable module SHA-256 was checked before
execution: `4f25848d607b3a7a2e01c5ea40e77710ea0163a05c8ba0d0ae061e60c29d09ab`.
Result: 1 PASS, 7 deselected, 0.14s.

Source inspection confirms the explicit parent-component guard precedes
`_unlinked`, source probing, native locking and destination mkdir. Two additional
source/destination parent-component cases independently assert no lock call,
no destination and exact source-byte preservation. That ordering closes the
actual counterexample class, rather than compensating for it with unrelated passes.

Both raw link checks precede physical resolution. Two real fresh symlink cases
verify rejection before `Path.resolve` can execute. Physical resolve/containment
and samefile-to-destination-ancestor checks run before source mutation. Operational
paths are not replaced by resolved paths: canonical credential binding remains
unchanged except its intentional destination key-file metadata rebinding.

Git package diff from original candidate contains ONLY these two guard additions
in state_recreation.py and its historical mirror. Bootstrap and all other package
files are unchanged. Changed module raw Git SHA-256:
`e9a7fc9b2a71e4a2055a32d09d5b1a902f01d78abac7e19a4f56a08c78110301`.
Bootstrap unchanged SHA-256:
`0b123a27221feb8d8243084df69716ecfbe438aefe9cde817665df7cdc191d5c`.
Raw Git mirror equality and filtered checkout binding verified before each import.

## Remaining independent execution

Seven PASS, one deselected, 3.85s:
two parent-component controls; two link-order controls; real canonical managed
account recreation; failed-copy startup block; absent-recovery-option default CLI.
Managed case checks source bytes, identity/key equality, ciphertext-entry equality,
exact one-field JSON rebinding, changed configuration/account revisions, equal
account projections, real canonical decryption for two endpoints, no copied auth,
fresh capability, old-capability rejection and one-time consumption.
Failure case retains copied secret plus marker, rejects startup and issues no token.
Default case retains identity/key, uses environment-selected state and unchanged
loopback port8765 without calling recovery or opening a listener.

Total independent population: **8 unique PASS, 0 FAIL, 0 SKIP**.
Canonical safe_pytest guard blocked events **[]** in both runs. No unchanged
44/37/bootstrap/network cohort replay. Earlier five checks are carried as historical
unchanged-branch evidence, not added to this candidate's eight observed passes.
Parent's affected37 result is reported upstream, not independently replayed here.

First invocation's PowerShell wrapper reported exit1 while the retained pytest
output reports 1 PASS and guard[]; Git diagnostics were emitted on stderr and
rendered as PowerShell NativeCommandError. This is retained, not silently relabeled
as a zero process exit or retried. Remaining invocation used cmd redirection and
returned success. Existing pytest warnings and Git diagnostics retained privately.

## Custody / reproduction / limits

Use a NEW absent review directory, copy test_review.py and run_review.py there,
and use the supported existing interpreter:

```text
python -B -P run_review.py first
python -B -P run_review.py remaining
```

Runner requires exact checkpoint and hashes, imports canonical src and uses
unchanged scripts/safe_pytest.py, private fresh local/temp/DNS/profile/cache
isolation and stable private logging. Never rerun over retained resource names.
Public package excludes generated state, keys, ciphertext, capabilities, logs
and raw diagnostic paths. No owner/source edits, build, dependency install, global
configuration, actual HTTP/listener/network, Docker, VPN or deployment.

OS alias branches such as POSIX bind mounts, Windows alternate-volume spellings,
short-name and other filesystem-specific alias forms were NOT exercised:
their native qualification is UNKNOWN. Static guard inspection is not native
filesystem-alias proof. Privileged writers, filesystem races/crash atomicity are
outside the declared contract. No new critical gap was found in the reviewed
bounded trusted/quiescent native/expert path; this is not universal alias assurance.

Installed95-v2 facts have not yet been supplied or independently reviewed.
No installed-product acceptance inferred from source tests. Ordinary guided
installer/GUI recovery, Docker recreation, signed backup formats, atomic recovery,
full product/human/native-method acceptance remain held. Method-source authority
custody is inherited from parent, not re-recovered here. Full G00/G17 and G12 actual
cost remain held/UNKNOWN. Only pytest elapsed measured; no efficiency claim.
