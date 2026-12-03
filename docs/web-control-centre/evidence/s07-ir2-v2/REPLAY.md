# Stage07 canonical2 independent replay freeze v2

This is a **source-custody handoff**, not a new execution. The exact approved
review is `evidence/review.json` (SHA256
`62b5f5e0e580c91446a7e945728accbf0b14d348b59803d0e0f527a290d8a734`).
No tests, browser, backend, Docker, ports, creation or live operations ran while
freezing. No push/index change. Reviewer directory was inspected and is NOT a Git
repository; this is the expressly permitted local hash-bound freeze, not a commit.
It is not a signature or an OS-enforced immutability/distribution claim.

## Exact content and roles

`PACKET-FILES.json` identifies every file and original byte hash.
`sources/` is the runnable layout. The seven qualified common script dependencies,
native visibility helper, baseline common imported module and all final selected
sampler/driver/evaluator/test sources are exact bytes, not edited for packaging.
`historical/` preserves first-failure/superseded sources and the original collector.
**Do not run the historical finalizer on a new replay:** it is tied to archived
run IDs. `COHORTS.json` maps actual historical source hashes, outcomes and original
restricted-log coverage. A repeated checker label never relabels a new run as an
old cohort. Original four baseline controls and 18 baseline facts are preserved
historically, not additional newly executed candidate proofs.

`references/` has public pinned requirements, app/index/contracts and custody.
`evidence/` has exact approved public review and allowlisted observations/runner
reports, not private raw state. No original private baseline review, protected
key/config/instance/history fingerprint values, downloads/ciphertexts, session/
preview capabilities, tokens, browser profile, personal/raw host logs or private
application logs are included. Source/package/static hashes remain public.

## Existing reproduction dependencies — no installation/rebuild authorized

Use the already qualified Windows host and existing:

* `G:\NexusQualification\ux-runtime\venv\Scripts\python.exe`
  (supported Python3.12 environment, its existing aiohttp/cryptography/runtime
  dependencies). The six checker cases use stdlib unittest; no new framework.
* `C:\Program Files\Google\Chrome\Application\chrome.exe`, qualified
  Chrome158.0.8127.89. Fresh owned profiles, original process/Fetch/numeric-loopback
  guards; never the user's browser profile.
* Canonical2 source, separate disposable build copy and installed package:
  `G:\NexusQualification\ux-stage07-runtime\candidate2-source`,
  `candidate2-build-source`, `candidate2-installed`.
* Canonical wheel `candidate2-artifacts\nexus_router-0.1.0-py3-none-any.whl`,
  SHA256 `fdbcc1546440a78d846b463f6671e6bc934fae8f17ce2f457897db2a035fac5c`;
  raw92 manifest `dc43dbe89ed662025d6571f374a5b192d8b395943ba965cb1b49340b94981de9`.
* Existing Git object store at `G:\NexusQualification\ux-stage07-v1`, containing
  `4681c5fb735d1074554402190245174887d58490`,
  `c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4`,
  `62ac9dd0ca4f1592d4c81f39f87004e248ba83cb`,
  `12ce3e89b28d4df3687388fe1bed7c3845852523`.
  Read exact objects only; no checkout/fetch/progress polling or Git writes.
* Full2537 source proof SHA256
  `98a586b79f76d4416211baf41923b5e8e1228a3213ac600333a46458a1c82786`.
  All2537 source blobs, all92 root/source/wheel/install/all5 and seven actual
  served assets must still match. No CRLF normalization or candidate1 fallback.
  The disposable post-build copy has exactly the three recorded regenerated
  egg-info outputs; do not assert all2537 post-build files are untouched inputs.

These paths are deliberately unchanged in the exact sources. If dependencies
are missing/moved/different, STOP and request a separately qualified relocation
or artifact; do not silently rewrite paths, install/upgrade, rebuild or relax
guards. No ordinary-install/release/new-OS-crash/human/live qualification follows.

## Future replay recipe — only after separate execution authority

Nothing below was executed by this freeze. Materialize **only `sources/`** into
a fresh nonexistent G: reviewer run directory (for example
`G:\NexusQualification\ux-stage07-independent-v1\rp-<new-id>`), preserving its
relative layout. Refuse existing output paths; do not overwrite historical data.
Do not copy `evidence/` or historical output indexes into the fresh run layout.
Set child-only TEMP/TMP/LOCALAPPDATA and PYTHONDONTWRITEBYTECODE to that fresh
G: root before invoking Python. Existing `run-case.ps1` sets these for each task.
No global settings/dependency/permission changes.

Before the first command, explicitly create the fresh child temp directory
`<fresh-run>\candidate2\temp` (it must not already contain prior runtime data).
For example, after copying `sources/` into the new `$run`:

```powershell
New-Item -ItemType Directory -Path "$run\candidate2\temp" -ErrorAction Stop
$env:TEMP="$run\candidate2\temp"
$env:TMP=$env:TEMP
$env:LOCALAPPDATA="$run\candidate2"
$env:PYTHONDONTWRITEBYTECODE='1'
```

This is a directory/environment setup precondition for the exact unmodified
driver and custody commands, not an extra task or a changed safety guard.
Do not use global environment/policy changes. No setup command was executed by
this freeze. Version1 is preserved byte-for-byte; version2 changes this recipe
clarification only, not the sampler, tests, evidence, oracles or dependencies.


From the fresh layout, using the existing interpreter:

1. `python -P candidate2\custody.py before`
2. `python -P candidate2\full_custody.py before`
3. Invoke the **exact** `candidate2\run-case.ps1` for these pairs, serially:

   | Case | RunId (checker interface label) |
   |---|---|
   | status | first |
   | expiry | first |
   | cleanup | first |
   | boundaries | class-contract |
   | capacity | append-only |
   | foreign-restart | startup-diagnostic |
   | age-gap | first |

   Example: `& .\candidate2\run-case.ps1 -Case status -RunId first`.
   Each starts a new private fixture/Chrome and writes new output/source-hash
   indexes. Every new failed attempt must remain under a new label/source cohort.
   Do not rerun failed attempts in place. New run IDs are not archived evidence.

4. `python -P candidate2\test_capacity.py` — exact six strict controls.
5. `python -P candidate2\inheritance.py` — source binding only, NOT process/old15
   execution. No new forced process termination.
6. `python -P candidate2\custody.py after-final` and
   `python -P candidate2\full_custody.py after-final`.

Use the explicit interpreter path above, not an inferred shell `python`. The
command examples use the short name only for readability. Capture new source
hashes/log locators/outcomes append-only; never replace the approved review.
The final evaluator must reject missing/false/NOT_RUN/integer facts and an
earlier false overwritten by later true. No hidden-submit rescue/private draft
write, copied private fingerprint, or fixed contract/oracle modification.

The baseline `sources/sampler.py` is **imported common code only**. Do not invoke
its old baseline CLI or rerun original18/4/full suites. Do not run historical
source versions as the approved final matrix. They exist for explicitly
authorized counterexample reconstruction, not automatic retry/navigation.

## Scope/gates

D01 freshness/generation/age/gap/timer; D02 normal/Advanced and honest unavailable
logs; D03 encrypted repair/archive bindings; D04 capacity/uncertainty/return use
the original IDs. Full logs/A07 is still unimplemented HOLD, independent of D02
disclosure PASS. Actual server/runtime-object restart is not a newly executed
OS-process crash. Protected earlier process/old15 populations retain their
authorship/cohorts, not new executions. Management-only mocked admission/result/
lifecycle evidence is not live VPN/probe/route proof.

Q01 full populations, Q02 genuine responsive/zoom/accessibility, Q03 paired human
review, native/G00/G17, ordinary installation and whole-product/live/release
remain separate. No creation/firstaccess/clipboard/Docker/broker/old-lab work.
Parent owns integration, final full/Docker/zoom/currentness/publication/index.
