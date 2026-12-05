# Independent static re-review — fresh-v3 derived Compose startup

Verdict: **ACCEPT_SCOPED_RECIPE**.

Reviewed head: `f85820b7e116df62bcab6c889874f780c7d6161f`.
Date: 2026-12-05. Exact raw reviewed hashes: `SHA256SUMS-v3.txt`.
This accepts the bounded recipe's static composition, not actual daemon/image/
storage readiness, execution success, authorization, or whole-product acceptance.
Parent must independently check exact byte pins and explicitly release the one
fresh-v3 attempt. This review performs no resource release.

## Prior findings resolved for these exact bytes

**F1:** `fixture_lifecycle.ps1:14–16` now dot-sources the pinned unchanged core
and immediately initializes its own null file sink and fresh in-memory canonical
event list. The first subsequent Docker event therefore has a valid sink.
No original creation event file is opened for append or rewritten.

The new `Preflight` branch (lines17–24) invokes the unchanged canonical
`Write-NexusCandidateEvent`, checks exactly one expected event and false creation
approval, and exits before launch-result/provenance reads or any Docker invocation.
It remains behind the fixed fresh-v3 Root, PS5.1/x64, operation and core-hash guards.
It neither calls the launch routine nor creates product ownership authority.
Observe/Start/Stop retain the original provenance, binding and exact-ID transition
guards. Initialization fixes the actual shared event-sink dependency rather than
mocking the Docker/launch seam.

`replay.py:178–198` requires the actual positive preflight result, retains both
cold denials and records recipe/helper custody only after they succeed.
Output is now exclusively `compose-port-startup-private-v3`; the one-attempt lock,
prepared recipe/helper/bundle checks and previous uncertain-state cleanup guards
remain present. Prior v1/v2 roots are not read or rewritten by this path.

Public `preparation-v3-results.json` records PASS_PREPARATION_ONLY, positive sink
preflight true, two cold denials, four raw-Git sources, derived18898/no-consent2,
original tree unchanged, parent spawns9/connects0/blocked[], Docker calls0 and
resource gate CLOSED. These are reviewed public preparation facts, not independent
re-execution or direct verification of private artifacts. The positive branch's
source is consistent with its no-Docker claim.

**F2:** The normative receipt at lines43–48 and111–114 now distinguishes no new
parent process kill/retry from unchanged inherited Docker-client45s timeout/kill.
It explicitly refuses to infer daemon completion or stopped-container state from
client termination. Canonical production timeout behavior is not modified.

## Preserved bounded qualifications

The previously reviewed actual derived Start/Compose create/port flow, fixed
nonroot seven-path reader,19 Python proof HTTP responses (additional native health
probes separate), four running-only private reads, fixture Stop/Start/finalStop,
stable identity projection, mixed desired membership, persistent-byte equality,
auth rotation/consumption and response-secret exclusion remain present.

The new helper buffer holds canonical metadata events in helper process memory;
the secret reader still uses the separate parent memory-only stdout path.
No product manager authority/adoption, root/shell/stopped exec, live VPN,
resource deletion, image build/pull, forced cleanup retry or old-lab operation is
introduced. Final intended disposition remains stopped retained resources.
Uncertain identity/state still inhibits parent cleanup; a safe HTTP-stage failure
allows only a freshly reobserved exact-fixture stop.

No remaining concrete static release blocker was found in this bounded re-review.
This is not a claim of exhaustive security assurance. The parent Python audit
hook still does not instrument child activity at OS level. Current daemon,
image, storage and application readiness remain UNKNOWN/NOT_RUN until authorized
execution; inherited launcher failure paths and client timeout uncertainty remain.

## Review scope and handoff

Only public source/receipt reads, read-only Git head resolution and source hashing
were performed; only this independent report/hash record was written. No native
helper, Docker, HTTP, browser, application, private artifact/state/log, owner edit,
subagent or push operation occurred.

Original `REVIEW.md` HOLD and its hash record remain preserved. This re-review
supersedes that recipe HOLD only for the new exact v3 bytes. Private/native-method,
ordinary protected first access/installation, full security/accessibility/human,
live-service, G00/full G17 and whole-product holds remain unchanged. No runtime
test population or new product acceptance obligation is claimed closed by static
review. Actual reviewer time/cost UNKNOWN; no efficiency claim.
