# Stage 01 independent-review remediation — local freeze

Receipt NEXUS-UX-20261203-S01-IR-REPAIR. **Stage 01 remains HOLD.**
Producer replay passes; independent replay of the repaired artifact and
coordinator publication remain pending. No stage 02 authorization or code.

## Preserved failure and bounded change

Local failed-source checkpoint:
`de4f820ab27554f2ae8f386034f8edbb4e0a2b2c`.
It contains the original implementation, all prior positives/negatives,
S01/S02 FAIL records, the copied unchanged independent review report, and an
exact-LF unchanged-review replay with **6 PASS / 3 FAIL**, exit 1.

Original reviewed b10f… working source normalizes exactly to that checkpoint's
LF SHA-256 `bcf143bddddf3d463d0e971e82330650406b2d59a4dd00d37d26c275dadab8e1`.
`../candidate3-line-endings.json` reconstructs the original b10f… bytes from
that committed LF source; actual byte-equality reconstruction passed. This was
newline normalization, not unreported intervening logic.

Only production repair, in `src/nexus/management/static/app.js` and exact mirror:
require existing **`bound`** and **`runtime_binding === "configured"`** in
`eventBound`. Thus the positive badge and unknown-reason qualification agree,
and missing/unconfigured authoritative integration cannot promote a retained
positive row. Historical/storage identity binding, desired configured-address
copy, canonical `controlBlocker`, plan/action permissions and valid retained
Stop are unchanged. No server/schema/engine/auth/CSS/canonical asset change.

UX-S01-IR1's optional top-level revision is explicitly fault-injected defensive
scope; canonical backend currently does not emit it. UX-S01-IR2 concerns a
recognized runtime authority field. Neither original case demonstrated an
unauthorized backend action. No new feature or broad redesign was introduced.

## Exact repaired artifact

- Source fixture: `G:/NexusQualification/ux-runtime/candidate5-source`.
- Installed target: `G:/NexusQualification/ux-runtime/candidate5/installed`.
- Wheel: `G:/NexusQualification/ux-runtime/candidate5/artifacts/nexus_router-0.1.0-py3-none-any.whl`.
- Wheel SHA-256:
  **`ca48de1abcac6ce9de2fcc26df197a897c614dc7ddc8a63881be9e2e77a70731`**.
- Packaged/root-mirror app.js exact LF SHA-256:
  **`699ef646b8ad47be510b8a004a81b26d31b4d94aa5b403365ba72de00df12126`**.
- `custody.json`: all **91** source/root-mirror/wheel/installed pairs exact,
  four canonical design assets exact, Python 3.12.10/dependencies recorded.
- `source-manifest-after.json`: exact frozen source/tool hashes and original
  reviewer-harness dependency identity.

The reviewer-owned original script and report were read and left **unmodified
and unstaged** by this line. Unchanged harness SHA-256:
`8f30701f01c67197cd43db5927957cd58c3d966ac6cafd16a75349cfa68c263f`.
The coordinator retains ownership of their publication. A copied public original
report and the before/after actual expected/observed derivatives are preserved.

## Actual producer execution

All use the existing owned-process/numeric-loopback audit and unchanged CDP
Fetch guard, real installed application/HTTP, synthetic fixture evidence only.
No VPN, host service, operator state, private logs or credentials are published.

| Population | Actual result | Evidence |
| --- | --- | --- |
| Unchanged reviewer cases before repair, exact-LF failed candidate4 | **6 PASS / 3 FAIL**, expected exit 1 | `failed-lf-independent-counterexamples.json` |
| Same unchanged reviewer cases on repaired candidate5 | **9 PASS**, exit 0, zero runtime mutations | `unchanged-review-cases-after.json`, `unchanged-review-report-after.json` |
| Unchanged author projection | **17 PASS / 9 captures** | `projection-after.json` |
| Unchanged author canonical actions | **29 PASS / 6 captures** | `action-after.json` |
| Unchanged author empty/unavailable | **3 PASS / 6 captures** | `empty-after.json` |
| Unchanged history restart | **7 PASS / 12 captures** | `history-after.json` |
| Unchanged archive/recovery | **15 PASS / 18 captures** | `archive-after.json` |
| Affected unchanged tests plus existing ten result-gate tests | **180 passed**, 10.42 s | `targeted.log` |
| Exact historical installed population, 38 files | **1193 passed**, 78.92 s | `installed-tests.log` |
| New bounded 320px long-label baseline and repaired candidate | **4 PASS / 2 captures each** | `narrow-before/`, `narrow-after/` |

All completed runs report zero audit events; all browser reports record zero
blocked page requests/page errors and passing capture heuristics. The new
320×800 actual installed render uses the same long stable service ID and
prefilled exact endpoint in both original NO_CHANGE and repaired candidate;
no page overflow, lost identity or runtime mutation. Native keyboard/layout
target heuristics are not full accessibility, real zoom or human acceptance.
No CSS or oracle was weakened. The 320px full renders were actually inspected.

Replays: use the same isolated Python/LOCALAPPDATA/TEMP/TMP/PYTHONPATH settings
and commands in the parent stage01 receipt, replacing installed/source arguments
with candidate5. Additionally:

```text
scripts/management_ux_stage01_review_browser.py --installed <candidate5/installed> --browser <chrome.exe>
scripts/management_ux_narrow_browser.py --installed <installed> --browser <chrome.exe>
```

The first command is producer execution of independently authored tests,
**not** an independent repaired-artifact review. All original failing
assertions remain unchanged.

## Current gate disposition and handoff

The register retains all 41 cases. S01/S02 are now **HOLD** with history:
original PASS_SCOPED → expanded independent FAIL → repaired producer
PASS_SCOPED → pending independent repaired-artifact replay. Other seven scoped
records and all 32 future NOT_RUN cases cannot compensate for the holds.

G00 native applicability, G13/G15 whole product, G16 remote/default-index custody
and full G17 remain HOLD. The earlier Windows failure/full baseline exclusions
remain preserved; this line did not replace coordinator's full integration
replay with the narrower installed population.

Coordinator: freeze exact candidate5/hash manifest, ask the same independent
reviewer to rerun the unchanged nine cases and assess retained history/Stop,
then integrate and publish only if the applicable critical gates pass.
No push, merge or stage 02 implementation was performed here.
