# Delta reconciliation — L58 floor vs L81 new floor (lane L81, 2026-12-11)

| Run | Pin | failed | passed | skipped | deselected | warnings |
|---|---|---|---|---|---|---|
| L58 (2026-12-11) | `3922ed75` | 7 | 3850 | 8 | 4 | 6 |
| **L81 (this run)** | `195ef60d` | 7 | **4008** | 8 | 4 | 6 |

- Δfailed = 0, Δskipped = 0, Δdeselected = 0, Δwarnings = 0, **Δpassed = +158**.
- Failure-name comparison: `failure-name-comparison.txt` — Compare-Object over the 7 L58 floor
  names vs the 7 L81 failed names → empty diff, **IDENTICAL-SET**, same order. Zero new failures;
  no floor member missing.

## Commit-by-commit attribution of Δpassed = +158

`git log --oneline 3922ed75..195ef60d` = 36 commits. Path-scoped log over
`src/ nexus/ scripts/ tests/` returns exactly 8 commits; the other 28 touch no code/test path
(docs-only). The 8 code-touching commits and their landed new-test counts (per commit subject /
integrator replays):

| Commit | Content | New tests |
|---|---|---|
| `838163b8` | fix(ui): favicon 401 root-cause — explicit icon link; visual contract extended | +1 |
| `14792366` | feat(status): ND-08 login-free /status route | +8 |
| `d1fa5461` | feat(lifecycle): ND-03 installer-transaction producer | +71 |
| `3f4c643b` | feat(contract): ND-04 no-login-posture contract | +42 |
| `4b50f056` | feat(topology): ND-05 Pi-hole/DNS coexistence vocabulary | +28 |
| `4568e8e2` | test(ND-03): retry/CONFLICT semantics pins | +3 |
| `cd02c16d` | test(ND-04): non-dict branch uniform fail-closed pins | +3 |
| `56c80890` | test(topology): contradiction-rule second mutation case + import oracle | +2 |

Sum = 1+8+71+42+28+3+3+2 = **+158 = Δpassed exactly. No residual.**

Note vs dispatch context: the dispatch named four test-bearing commits (`4568e8e2` +3,
`cd02c16d` +3, `56c80890` +2, `b7d01b27` docs-only). The replay range `3922ed75..195ef60d`
additionally contains the five earlier code/test landings above (`838163b8`, `14792366`,
`d1fa5461`, `3f4c643b`, `4b50f056`) — consistent with the L69 memo's "+71/+42/+28 landed"
staleness flags. All eight are attributed; the +158 delta is fully explained.

All 158 new tests passed (failed count unchanged at 7, names identical to the L58 floor).
