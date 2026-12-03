# Round 16 — verified offline service-packaging publication

Date: 2026-12-03. Feature branch only; no host-service deployment.

- Source: `e0c280e2d9acce221be492f27bf6af42ed4fba7e`.
- Parent: `7c4344428e551535e062b02940fa3831775f955b`.
- Published tree: `eea8258ed5e3d3ef576a065b95f860d3c427caae`.
- Exact GitHub readback: **63 changed paths / 55 unique blobs PASS**.
  Commit, parent, tree, branch head and changed bytes matched;
  see `evidence/round16/source-readback.json`.
- Main index: `94b7a91574b6a0ac162bfdab21268c6d3693e055`.
  **README.md only**, exact readback PASS; SHA-256
  `95dc9cabe5c3f5897711e47bae9758a726ce88e3ef14058d262025664a69768f`.
  Immutable links point to the feature source checkpoint, not main runtime.
  See `evidence/round16/main-index-readback.json`.

Independent custody separately matched all **63 changed paths**, the complete
**806-entry remote/local tree**, **182 executable/deployment identities**,
**87 mirror pairs** and **9 unchanged protected inputs**. It reconstructed the
original failed sources/review and both 182-input failed populations, and
verified the README-only main commit and six immutable source-file links.
See `evidence/round16/independent-custody.json`. Its LOCAL_ONLY qualifier describes
the review file before this follow-up commit; this publication does not turn
read-only custody into independent application/platform execution.

Delivered: static non-root management and optional restricted supervisor/socket
assets, independently expiring root policy, fixed-policy socket activation and
bounded signal drain. Complete bounded wheel metadata/CRC/RECORD/hash validation,
ABI/custody compatibility and versioned artifact selection retain existing
policy, configuration, key and dirty custody. Rollback checks the older release's
own assets. Candidate selection always reports **`applied=False`**.

Final raw-Git frozen regression: **1583 passed, 1 retained Windows
interface-binding failure, 5 skipped, 4 deselected**; selected population **1589**.
Explicit **28-file installed replay: 910 passed**. Zero guard events in both.
All **182** executable/deployment inputs match frozen Git bytes; all **87**
packaged files match the wheel, installed tree and root mirror. All **9**
UI/default-bootstrap/server files are unchanged; no new browser acceptance.
The actual final wheel passed integrity checks and real disposable candidate
staging/verification/selection. Root/kernel/systemd/namespace I/O is mocked,
not qualified by these results.

Retained failures include the independent **5 failed / 1 passed** review,
three malformed-version counterexamples, the stale public-versus-service
package allowlist assertion, and the real built wheel's legitimate README-sized
METADATA rejection. Exact source/review and failed full-tree reverse patches,
source identities and negative output remain recoverable. They are not erased
or counted as clean rounds. The final independent static metadata review found
no new material mismatch; it did not rerun applications/tests.

Process correction: future packaging changes must build and stage the real
candidate wheel before the expensive full regression, then run the frozen and
installed populations against the same inputs. Synthetic metadata alone missed
README size and cross-component allowlist coupling here. Reuse the existing
wheel validator, package manifest and narrow negative tests; no new build
framework is justified by this observation.

Commit creation used the existing checkpoint's public Git identity via
command-local flags after the local identity was missing. No global/repository
configuration changed. Diff whitespace checking identified only original
pytest-output whitespace in the retained negative log, not source whitespace.
Unrelated local CI/probe/evidence/log work remains excluded and preserved.

**Management-only defaults remain unchanged.** No unit was installed, enabled,
started or reloaded. No root account/socket/namespace was provisioned. No live
VPN/network probe, infrastructure startup, deployment, release, repository
setting change or runtime merge into main occurred. Private authority sources,
credentials, keys, state and raw private logs were not published.

Native authority G00, full G17 and whole-product acceptance remain HOLD.
G16 source/index custody passes for this offline increment; the follow-up
receipt itself requires its own exact readback, not a recursive self-hash.
Actual Linux/systemd/privilege separation, crash/power-loss behavior and
normal-user installation/upgrade/recovery remain unqualified. The complete
operational browser-to-service product is not yet delivered.
See [round 16](round-16-service-packaging.md) for contracts, replay,
failure history and the next platform/deployment qualification frontier.
