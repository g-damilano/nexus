# Independent pre-run recipe re-review — DEP-REC-H v2

Verdict: **ACCEPT_SCOPED_RECIPE**

No remaining concrete pre-run blocker found for H1/H2 in the frozen recipe below.
Acceptance is static recipe acceptance only, not successful execution, independent
live replay, installed-artifact certification or publication acceptance.

## Exact input and scope

- Owner HEAD observed:
  `0de2fc0c83755fa2c7a3aea08641a1734fd5392d`.
- Reviewed uncommitted changes only to
  `docs/web-control-centre/evidence/recovery-cli-http-v1/replay.py`, compared with
  that HEAD and the preserved original HOLD.
- Frozen recipe SHA-256 (actual file bytes):
  `1304e5bb4f4dc70a1eba2316a815567d04aef26f1cde1818a3155f2620ea988a`.
- Prior review remains intact as `REVIEW.md` in this external packet and as
  owner public `evidence/recovery-cli-http-v1/recipe-review-hold.md`.
- Read public files and Git only. No recipe/test execution, Nexus import, native
  operation, HTTP/server, private resource inspection, owner edit or subagent.
  Reported preflight PASS13 guard/PASS5 observer/PASS5 revision and exact95
  custody are owner reports, not independently rerun here.

## H1 — resolved in this recipe

`verify_revisions` (lines 142–151) now checks actual configuration API revision
and accounts configuration revision against SHA-256 of destination file bytes;
it separately requires that digest differ from the final source-file digest.
The account revision is checked against canonical sorted compact JSON of the
destination credentials section, and must differ from its source equivalent.
This matches the public canonical digest definitions reviewed previously.

The call at lines 435–439 uses the final source bytes captured after the service
write and the unmodified destination bytes, before the JSON key-path comparison
normalizes an in-memory document. This avoids both the earlier stale source
baseline and hashing a comparison-normalized document.

Preflight source includes one positive and four negative controls for stale
configuration, stale accounts configuration, stale account revision and unchanged
source/destination (lines 220–238). Their presence and expected logic were
statically reviewed; their execution was not independently witnessed.

## H2 — resolved in this recipe

Parent facts initialize stop-written/drained, stdin closure, child exit/liveness,
child-facts availability, cleanup errors and original failure (lines 337–339).
The journey captures original phase/class before cleanup (lines 452–454).

Client close, fixed-stop write/drain, stdin close and bounded process wait have
their own error capture. Stop atoms update immediately; stdin closure is attempted
even if write/drain fails. After waiting, observed returncode is retained and a
missing returncode is explicitly `live_at_last_observation`, not inferred exit.
Available child public facts are read inside cleanup, including on journey
failure; unavailable facts remain explicitly labeled with an exception class.

Success still requires child PASS_SCOPED/exit0, observed exit, stop-written/drained,
stdin closing, client/reservation closure and no cleanup errors (lines 494–497).
The final source-byte recheck and target closure are retained (lines 498–500).
All prior child loop/listener/task/thread/fixed-stop success predicates remain.

`stdin_closed` observes the transport's `is_closing()`, not a separate completed
pipe-close wait. It is not used alone as proof of child shutdown: actual child
exit and the child-side lifecycle assertions remain required.

The stop reader still begins only at readiness. A startup that stalls before
readiness is therefore not guaranteed terminable by the fixed stdin command.
The repaired recipe records an unresolved/live owned child on bounded wait
failure instead of claiming cleanup. This is consistent with the held failure
policy: no force kill, OS-wide signal, automatic retry or inferred termination.
Any such result requires stopping the affected qualification and explicit owner
follow-up, not another automatic attempt.

## Unchanged safety and next gate

Diff inspection found no change to bootstrap invocation, installed binding,
Windows Popen matcher, socket guards, observer, ten destination HTTP requests,
capability checks, ciphertext/data preservation or canonical decryption check.
Only revision oracles/controls, cleanup capture and final source recheck changed.

The owner may proceed with the separately authorized single fresh-resource
attempt using this exact recipe hash. Freeze and recheck that hash before use;
any further edit reopens this review's affected scope.

Return public-safe result atoms and child facts for independent evidence review.
No success or publication claim follows from this packet alone. Retain the prior
HOLD history and all earlier test populations. Native/full G00/G17, ordinary
installation/human/live-service gates and exact remote publication remain separate.
No private methodology recovery or native-method certification was attempted.
Cost/active-time telemetry unavailable; G12 remains UNKNOWN.
