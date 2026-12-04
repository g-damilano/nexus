# U07 stopped candidate — exact replay and artifact index

Status: **primary producer replay PASS_SCOPED; capacity adapter failure HOLD**.
See [qualification](qualification.json), [first failure](capacity-first-failure.json),
[primary](primary-replay.json), [affected tasks](affected-replay.json),
[source population](source-population.json), [custody](custody.json),
[literal commands/environment](replay-manifest.json), [production diff](production.diff)
and [original-image hashes](captures.json).

## Source and immutable artifacts

- Old owner0860f08ba57a5401f1d067457dbf6e5e09605c7b remains unchanged.
- Candidate package/raw/tests:760114b4 (full commit/tree in custody.json).
 3376 whole tracked Git-content files, not selected192 or a sealed environment.
- Supplemental driver:f6f3da06, path
 `scripts/management_batch_retention_browser.py`. Exact separate driver overlay
 hash/path in replay-manifest.json; no package bytes changed after760114b4.
- FIRST installed run used unchanged reviewer
 `review_driver.py` SHA256
 `78d9be4d659bc8e5434913b62afd9aa3d1056241877a1c3163bd3a20d5022216`,
 evaluatorSHA `72a513d042e77466098a5afe4a082368a240b4da738d44a5ff72557b1267acfa`.
 Original reviewer freeze/evaluator/12 controls are not modified/repeated.

`P = G:/NexusQualification/bu07-r1`; `A = P/artifact`.

| Scope | Exact retained locator |
|---|---|
| Whole raw source |`A/source.zip`, `A/raw`, `A/source-manifest.json` |
| Build input/wheel |`A/build`, `A/wheels/nexus_router-0.1.0-py3-none-any.whl` |
| Target install/metadata |`A/installed`, `A/install-manifest.json`; five actual `.dist-info/entry_points.txt` entries |
| Exact93 hashes/entries |`A/custody.json`; public custody.json repeats package93/entries5 and full source/install-manifest SHA locators |
| Unchanged primary driver/dependency |`A/review_driver.py`, `A/evaluator.py` |
| First primary outcome/commands |`P/primary-result.json`, `P/primary-command.json`, `P/primary-private.log` |
| Supplemental overlay |`A/retention-driver-f6f3da06.py` |
| Source exact nodes/XML/commands |`P/source-nodes.json`, `P/source.xml`, `P/source-{collection,execution}.log`, corresponding `.log.command.json` |
| Supplemental actual outcomes |`P/browser-{ordinary,uncertain}-result.json`, corresponding logs/`.log.command.json` |
| Failed capacity/log/command |`P/browser-capacity.log` and `.log.command.json`; partial facts at artifact below |

Browser artifacts (owned own synthetic state; no reuse of old labs):

- Primary `P/appdata/Temp/opencode/nexus-diagnostics-browser-5mnmxxqy`;
 original independent-progress.json, served-post.json and completed report.json.
- Ordinary `P/appdata/Temp/opencode/nexus-diagnostics-browser-n_ao4cdr`;
 retention-result.json/progress/report.json and320/1440 capture/layout JSON.
- Uncertain `P/appdata/Temp/opencode/nexus-diagnostics-browser-1klk5nqx`;
 same named successful evidence, controlled **after actual publication** exception.
- Capacity `P/appdata/Temp/opencode/nexus-diagnostics-browser-2bbjta4o`;
 retention-progress.json only, no successful final report/served-post/frame.

Safe method/path/status/actual ledgers are indexed, not raw HTTP headers or
capabilities. Full raw logs and fixture states remain private. Original independent
failed packet and all producer0860 artifacts remain untouched at prior locators.
Metadata manifests concern code/install contents, not private config/key/identity
fingerprints.93 package pairs/installed metadata rechecked after stopped run.

## Commands, environment and future recovery gate

Do not execute against or overwrite these original artifact/state/cache roots.
Do not replay capacity now: **parent validation-adapter gate required**. Its
preserved predicate is intentionally still failing/incorrectly polarized, not a
passing reproduction script. No source/model result is full auth/session review.

For separately authorized recovery, use fresh owned short G: root. Binary
`git -c core.autocrlf=false -c core.eol=lf archive --format=zip <exact760114b4>`
provides the raw tree; verify each `ls-tree -r -z` blob from the full manifest,
SHA1(`b"blob "+ASCII(length)+b"\0"+bytes`), not checkout text bytes.
Copy only README.md/pyproject.toml/src/nexus to fresh build input. Exact
`pip wheel --no-index --no-deps --no-build-isolation` / target-install argv/cwd/env
are in replay-manifest.json; existing offline build backend
`G:/NexusQualification/ux-runtime/venv/Lib/site-packages`. No new dependency
or global install. Verify93 mirror/source/wheel/install bytes, registrations5,
and served7 pre/post at actual named completed-task boundaries.

Recover original driver/evaluator from the immutable original packet, verify
both hashes, and place exact bytes at fresh artifact root beside `raw/installed`.
Do not edit its ROOT resolution or predicates. Literal original run command:
`F:/GitHub/nexus/.venv/Scripts/python.exe -B <fresh A>/review_driver.py --installed <fresh A>/installed --browser "C:/Program Files/Google/Chrome/Application/chrome.exe"`.
It must be FIRST installed run if another candidate is built; routine fixture
login only. Source parameters and all6 node IDs are literal in the manifest.

Supplemental driver comes from binary
`git show <exactf6f3da06>:scripts/management_batch_retention_browser.py` to a
separate fresh overlay, with `raw` on the scripts import path; runpy command
vectors in manifest. It uses the same unchanged guarded Chrome/CDP/installed
server runner. Change only owned root paths for reproduction; preserve actual
source/driver variants. Do not relabel a new adapter as unchanged f6f3da06.

Python is existing F:3.12.10 with `-B` and PYTHONDONTWRITEBYTECODE=1. TEMP/TMP,
LOCALAPPDATA/PIP/pytest caches are owned G:; runtime uses P/appdata. Full inherited
environment/transitive dependencies are not content-sealed. Guards are defensive
allowlists, not an OS sandbox. No original backend/full/70/37/141/482/131/1194,
auth/session/viewer/security, Docker/nativeDesktop/VPN/clipboard or genuine zoom
population ran. Programmatic Files/synthetic afterwrite fault are not OS-picker/
wire-loss evidence. Capacity seed explicitly supplies511 UI metadata rows in
<=32-row attempts, with zero seeded backend imports.

Original failed U07 and old facts stay historical. New source6, primary21,
ordinary19, uncertain19 and capacity6true/1false are separate actual populations,
not a single aggregate passing cohort. Capacity suffix and all remaining L03/
independent UI/human/full/native/live gates remain HOLD/NOT_RUN.
