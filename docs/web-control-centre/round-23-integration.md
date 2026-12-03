# Round 23 — independent Docker line integrated with validation capacity

Scope: feature-branch development, isolated installed management and regression
qualification. No ordinary-user installer, release, full UX acceptance, live VPN
operation or runtime merge into main is claimed.

## Preserved bifurcation and source identity

Both independent lines start from `1becb49c2b5b1259266e09a5772b172968476526`.
UX remediation retains its separate worktree and gated stages; its interface
changes are **not part of this checkpoint**. Docker owns bootstrap/transport,
packaging, container tests and qualification evidence. The coordinator owns
integration, source custody and the independently reviewed actual-zoom capacity.

Docker owner branch: `work/docker-round23-v1`.
Its published head is `17559b5336e7d0a5127dc088768cb714136c6b84`, with predecessors
`d93fd7dd56b82c2c13d4f9f493ecc65d4aeec707` and
`bf6b0b748dc273842780725bf22c0a81cda7cfa5`.
All three commit/parent/tree identities and cumulative **37 paths / 35 unique
blobs** pass exact GitHub readback:
[owner-line record](evidence/round23/docker-owner-source-readback.json).

The coordinator integrated those commits without overwriting the original
workspace, using corresponding commits `25a44319`, `b029804d`, `1f0891d0` after
the separately published recovery `de5caeda`. The old workspace's staged Docker
draft, unrelated CI, evidence and modified logs remain preserved. The clean
integration worktree avoids destructive reset/stash/checkout operations.

Independent custody verified the source and integration equality, rehashed
1,393 raw archive inputs, checked 78 Python/92 package-file proof entries and
199 production/packaging/guard identities:
[independent Docker custody](evidence/round23/docker-independent-custody.json).
The [production-input comparison](evidence/round23/integration-production-input-comparison.json)
records no Git-byte difference in packaged source, root mirrors, Docker artifacts,
pyproject or the unchanged offline guard between the qualified raw source and the
integration head. Zoom tooling is developer-only, not a new runtime dependency.

## Delivered bounded behavior

The explicit container transport makes the **same** protected loopback
application reachable through a host-loopback-only Docker publication. Native
defaults, application Host/Origin/session/CSRF checks and configuration/runtime
authority remain unchanged. Actual Linux execution is non-root, read-only and
capability-free; no Docker socket, OpenVPN or TUN.

Actual host HTTP first access, authentication, synthetic desired profile/service
save, persistent key/identity/configuration/profile state, session revocation,
graceful restart, container recreation and idle SIGKILL replay pass. The new raw
runtime image matches **92/92 package files, including 78/78 Python files**, with
no newline normalization acceptance. See the
[raw-artifact receipt](round-23-raw-git-docker-qualification.md).

The [actual-zoom capacity](browser-zoom-qualification-20261203.md) separately
passes a final exact-reviewed-source run against that installed raw image:
authenticated Control/Status at real 100%/200%, same physical window, DPR 1→2,
CSS viewport halved, CSS/visual scale unchanged and no emulation commands.
All four independent falsification cases remain executable and unchanged; the
fixed **43-case** offline replay passes. Earlier false preference, guard-layer
fixture failure and source-review negatives remain in evidence. This is not
Q02/full accessibility or correction of the major UX findings.

## Fresh integrated Windows regression

The coordinator froze the integrated source/tests with both raw-LF Git archive
options and reran the unchanged guard, collection and full suite:

```text
1941 selected / 1945 collected; four unchanged capability deselections
1 failed, 1935 passed, 5 skipped, 4 deselected
82.27 seconds
Offline guard blocked events: []
Guard self-check: PASS
```

All **1,872 baseline cases** remain, with **69 additional cases**:
36 container/runner cases and 33 zoom/counterexample cases. Only the same two
collection-time timestamp fields normalize when comparing node identities;
actual raw node IDs remain recorded. Dependency versions match the recovered
baseline. No additional exclusion, xfail or weakened assertion was used.

The sole Windows failure is still
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
The five established skips remain.

- [Frozen source/tree and actual selected node IDs](evidence/round23/integration-raw-lf-population.json)
- [Full Windows output](evidence/round23/integration-raw-lf-windows.log)
- [Guard check](evidence/round23/integration-raw-lf-guard.log)
- [Collection](evidence/round23/integration-raw-lf-collection.log)
- [Baseline population/dependency comparison](evidence/round23/integration-baseline-comparison.json)

## Linux scope and open failures

Exact installed Docker/bootstrap/security scope: **73 passed, one Windows-only
skip**, with no blocked events.

Full installed Linux at the Docker owner source:
**1,899 passed, five failed, four skipped, four deselected**.
The three attempted stdlib `uname -p` calls were blocked before execution by the
unchanged audit guard. The other failures are the installed expert-CLI
checkout-relative Dockerfile assumption and a synthetic history file created at
0644, rejected by the existing private-file protection. The full scope remains
HOLD; the 73-case result cannot override it. No permission or guard is relaxed.
The previous nine incomplete-fixture collection errors and original 85-module
working bundle are distinguished from the final 84 tracked-module population.
See the raw receipt and logs for exact failures and their originating layers.

## Gates and next development

G16 requires this integration's feature-branch publication, exact cumulative
readback and current README-only main index; owner-branch custody alone does not
close integration publication. Existing recovery custody is
[separately verified](ux-remediation-recovery-publication-20261203.md).
Native G00/full G17 remain HOLD. Management transport/source/replay evidence is
not complete installation-to-service, Linux-native, live-routing, human usability
or whole-product acceptance.

Next primary line: finish installed UX baseline dispositions and qualify
S01–S07 before card redesign; continue stages 02–09 in dependency order.
Retain UX01–UX11 and INV01–INV10. Integrate the actual UX source only after its
bounded tests/review, then rebuild and replay the new combined artifact. Keep
the five Linux failures and normal installer/first-access, update/rollback,
full accessibility and live-operation holds explicit. No stage closes while an
applicable critical case is untested or failing.
