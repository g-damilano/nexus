# L71 receipt — independent review of ND-05 coexistence commit `4b50f056` (2026-12-11)

Lane L71 (VALIDATE). Single-agent independent review of the landed ND-05 Pi-hole/DNS
coexistence vocabulary commit, supplied because the originating lane's receipt is
single-agent with no independent review claimed. Advisory to the orchestrator; no commits,
no pushes, no source/test/doc modification outside this lane's write boundary, no docker,
no app runs.

## 1. Pin and custody

- **Commit under review:** `4b50f056f01a9e1b319e650401fca0ab51432269` ("feat(topology):
  ND-05 Pi-hole/DNS coexistence vocabulary ..."). It was HEAD at lane start
  (`git rev-parse HEAD` verified).
- **HEAD moved mid-review** to `4aef29ab` (concurrent orchestrator/lane landing). All
  evidence was read from committed blobs at the fixed pin via `git show 4b50f056:<path>`
  and `git diff 4b50f056^..4b50f056`; nothing in this review depends on the moved HEAD.
- **Blob identities re-verified at the pin:** module `d222271499feb84f7ca225eed410a7a890816416`,
  tests `f8b2edced95f4739d474164412a1b1dd43c9047b` — exactly matching the L63 receipt's
  post-edit claims.
- **Isolation:** concurrent lanes' untracked evidence dirs (L67, L68, L45c) and the other
  lane's working-tree modification of `tests/test_management_deployment_transaction.py`
  were left untouched.

## 2. Per-question verdicts (detail with blob/line citations in the evidence dir)

| # | Question | Verdict |
|---|----------|---------|
| 1 | Oracle strength | **SOUND** — each CONFLICT rule has ≥1 discriminating test that fails on deletion or downgrade to UNKNOWN; fail-closed UNKNOWN proven by 17 exact-outcome mutations (incl. strict-bool int rejection and the contradiction case); no tautologies found |
| 2 | Contract stability | **SOUND** — contract id `nexus.deployment-topology-preflight/1` unchanged at parent and commit; diff strictly additive; baseline tests assert per-key/membership only, so no silent invalidation; the sole baseline subject-matter change (clean_host fixture gains a dns_ownership entry evaluating OK) is disclosed in the L63 receipt |
| 3 | Flag discipline | **SOUND** — all six authority/readiness flags hardcoded `False` literals; no code path enables any gate; diagnostics strings are advisory fixed vocabulary; **no H5 closure path exists in the module** |
| 4 | Spec fidelity | **SOUND** — spec lines 42–44 and 112 verified at the pin; receipt quotes faithful (one trivial "authorised/authorized" spelling nit); fixture scope honestly bounded to "coexistence + actionable diagnostics", no overclaim of DNS-path/leak/outage/fault-matrix coverage |
| 5 | Receipt accuracy | **SOUND** — 46 baseline + 28 new = 74 independently re-counted from the committed blob (3+12+3+7+1+1+1+14+1+1+1+1 = 46; 3+1+1+1+2+1+17+1+1 = 28); blob ids, 390-line diff patch, and guard lines all match; adjacent 82 (49+33) is consistent (adjacent test files untouched by the commit) but was not re-run by this reviewer |
| 6 | Replay (optional) | **74 passed, exit 0** in a detached scratch worktree at the pin, exact harness, both guard lines verbatim (`Packaged imports: <repo>/src/nexus; offline guard active`; `Offline guard blocked events: []`) |

## 3. Advisory items (non-blocking, for the orchestrator)

1. **Contradiction-rule coverage is single-point:** the rule "`dns_server_present=False`
   with non-empty occupants → UNKNOWN" is proven by exactly one of the 17 mutations
   (`tests/test_management_topology_preflight.py` ~line 322); the other 16 fail at earlier
   validation gates. Adequate and discriminating, but a second mutation would harden it.
2. **"Nothing probed" is enforced structurally (module imports only `ipaddress`) and at
   runtime (offline guard, blocked events empty), but no test would fail if a future edit
   added an I/O import.** Current state compliant; consider a static import-set assertion.
3. Cosmetic: the closed-vocabulary test is the only new test not calling `read_only_flags`
   (immaterial — flags are source literals).

## 4. Credential scan

Full commit diff and both committed blobs scanned for credential-shaped literals
(password/secret/token/api key/private key/credential/Bearer). Only hits: docstring prose,
the intentional `PRIVATE_TOKEN` test canary, and receipt prose. **No credential literals
written by this lane.**

## 5. Worktree disposition

Detached scratch worktree `H:\nexus-l71-wt` created at `4b50f056` (pristine verified),
used for the single suite replay, then **removed** with `git worktree remove --force`
(confirmed absent from `git worktree list`). Transient capture file deleted; verbatim
content preserved in the evidence dir. Full record:
`evidence/independent-review-l71-20261211/worktree-record-l71.txt`.

## 6. Non-claims

- Single-reviewer review of one commit; not a full-suite replay (only
  `tests/test_management_topology_preflight.py` re-run; adjacent suites relied on the
  committed evidence files + untouched-file verification).
- No register change; `UX-ACCEPTANCE-REGISTER-v1.json` and `CURRENT-STATUS.md` untouched.
- No H5/H14 closure implied or claimed; live DNS/Pi-hole interoperability remains
  authority-gated.
- Findings are advisory to the orchestrator, who remains sole committer; verdicts apply to
  `4b50f056` only and do not cover subsequent landings.

## 7. Evidence directory

`docs/web-control-centre/evidence/independent-review-l71-20261211/`:
- `findings-l71.md` — per-question findings with blob/line citations and advisory items
- `test-capture-l71.txt` — verbatim replay capture (74 passed, exit 0, guard lines)
- `worktree-record-l71.txt` — pin, HEAD movement, worktree creation/teardown, isolation record