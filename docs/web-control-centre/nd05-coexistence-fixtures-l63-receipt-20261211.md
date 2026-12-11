# L63 receipt — ND-05 Pi-hole/DNS coexistence fixtures on the topology-preflight seam (2026-12-11)

Lane L63 (BUILD). Extends the landed ND-02 topology-preflight seam
(`scripts/management_topology_preflight.py`) with the ND-05 DNS-ownership and
port-53 conflict vocabulary: existing-DNS-ownership detection inputs and
port-53 conflict modelling with actionable, fixed diagnostics. Fixture-only;
declaration + pure evaluation; no probes, no live behavior, no commits (this
lane does not commit — the orchestrator is sole committer).

## 1. Pins and custody

All pin values below were read directly from `git rev-parse` / `git log` output in this lane and re-verified after each intervening landing. The machine-generated mirror-parity evidence file (`evidence/.../mirror-parity-output-l63.txt`) independently records the same lane-start pin and blob identities.

- **Lane-start pin:** `4ff95bae1bcf765eb5fedd6dd3a7ad6a33d51433` ("docs(L58): post-L54 full-suite replay…"), verified at lane start.
- **HEAD moved five times during the lane** (concurrent lane landings, none touching this slice's files):
  `2b687921` (fold of L57/L60/L61/L62 landings) → `5cea65a2` (L65 docs fold) → `d8cafba7` (status fold) → `3f4c643b` (L64 ND-04 no-login-posture landing) → `39a2c1e0` (status fold of L64; HEAD at receipt-writing time).
- **Blob custody:** both changed files' blobs were byte-identical at the lane-start pin and at the latest HEAD — `cd59892a488594713102186e6b811af462ade953` (module) and `a3e2a0abb0eac99f2f9ba33f763c262c23c31d24` (tests) — re-checked at `39a2c1e0`. No intervening commit touched this slice; no intervening work was lost or disturbed.
- **Post-edit identity (working tree, uncommitted):** module blob `d222271499feb84f7ca225eed410a7a890816416`, SHA-256 `4B63F53513CFD207FA33C108686BE3FE13AF159016B3A111686500ACD2E04435`, 17766 bytes; tests blob `f8b2edced95f4739d474164412a1b1dd43c9047b`, SHA-256 `F2AB8938135B1193CD1156CC712AD78AC6C06FEA700DDE5E636BFB7BFF03BFF9`, 17652 bytes. (SHA-256 values as computed by the mirror-parity tool at HEAD `3f4c643b`; the files were not edited afterwards.)
- **Line endings:** both changed files are pure LF in the working tree, matching their pre-edit state; `core.autocrlf=true` and git's "LF will be replaced by CRLF" warning are pre-existing repo configuration, not introduced by this slice. Untouched siblings show mixed LF/CRLF, confirming the repo's heterogeneous working-tree state predates this lane.

## 2. Spec basis

- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` line 42: "Pi-hole on the host or another container/device; detect DNS ownership and port 53 conflicts; preserve intended filtering, local names, split DNS… Never replace Pi-hole, modify its upstream/blocklists, or publish competing DNS services without approval."
- Line 43: "Existing VPN/WireGuard/reverse proxy, firewall… detect conflicts, distinguish compatible configuration from unsupported interactions, propose isolated allocations or explicit alternatives…"
- Line 44: "…verify authorized ingress to actual egress, blocked out-of-scope ingress, DNS behavior…" (qualification remains authority-gated — see §8 non-claims).
- Line 112 (ND-05 row): "Selected traffic scope and policy, safe ingress/egress, Pi-hole and existing VPN/firewall coexistence, actionable diagnostics/rollback" — this slice delivers the fixture-model half of "coexistence + actionable diagnostics".
- Slice definition: `docs/web-control-centre/nd-compliance-reconciliation-l59-20261211.md` §1 (ND-05 row = GAP-AUTHORITY, "No Pi-hole/DNS coexistence fixture family landed") and §3 item 4.

## 3. Design notes

**New observation domain `dns_ownership`** (inserted in `DOMAINS` after `dns_topology`; now 9 domains). Declaration inputs only; nothing is probed:

```
{"dns_server_present": bool,          # declared existing DNS resolver
 "pihole_present": bool,              # strict bool; undeclared/None fails closed
 "port53_occupants": [{"process": str|None, "dns_owner": bool}, ...],
 "nexus_publishes_dns": bool}         # planned competing resolver?
```

**Evaluator rules (`_dns_ownership`, pure):**

| Condition | Result |
|---|---|
| Missing key / non-dict / any non-bool required field / malformed occupant | UNKNOWN (fail closed) |
| `dns_server_present=False` with non-empty occupants (self-contradictory declaration) | UNKNOWN (fail closed) |
| `nexus_publishes_dns=True` + non-empty occupants | CONFLICT `port_53_occupied_by_existing_listener` |
| `nexus_publishes_dns=True` + `pihole_present=True` | CONFLICT `competing_dns_publication_with_existing_pihole` |
| Existing DNS ownership present, no planned publication | OK (ownership preserved) |

The fixture model never carries DNS-publication approval (all six authority flags remain hardcoded False), so any planned competing publication against declared ownership is a CONFLICT — this is the modelling embodiment of spec line 42's "never publish competing DNS services without approval".

**Declaration additions:** `DNS_PORT = 53` constant; contract output gains `dns_port=53` and `dns_ownership_declaration_required=True`. Contract id `nexus.deployment-topology-preflight/1` unchanged; `pihole_coexistence_required=True` was already present.

**Diagnostics:** new closed `DIAGNOSTICS` map — 12 fixed action strings covering every conflict code the module can emit (10 existing + 2 new: `port_53_occupied_by_existing_listener`, `competing_dns_publication_with_existing_pihole`). CONFLICT results now carry a `diagnostics` list aligned with the sorted conflict list. Diagnostic strings are fixed vocabulary only; **observed values are never echoed**, so caller text (including secret-like fixtures) can never travel into results — asserted by test.

**Iteration honesty (defects found and fixed inside this slice, before any test run):**
1. A first draft allowed `pihole_present=None` with a dead `is None` branch; removed — `pihole_present` is now a strict bool and undeclared values fail closed to UNKNOWN ("unknown never becomes OK").
2. An accidental fixture subnet drift (`/24` → `/16`) was introduced and reverted before any run; the landed fixture is byte-identical to the baseline except the intentional `dns_ownership` addition.
3. A helper keyword mismatch (`publishes` vs `nexus_publishes_dns`) was fixed before the first run.
4. The evidence tooling script had a `HEAD`/`head` name bug on first execution; fixed and re-run (evidence tooling only, never production code).

## 4. Before / after

- Before: blob `cd59892a488594713102186e6b811af462ade953` (module) and `a3e2a0abb0eac99f2f9ba33f763c262c23c31d24` (tests) — identical at lane-start pin and every intervening HEAD.
- After: working-tree blobs `d222271499…` (module, +98 lines) and `f8b2edced9…` (tests, +191 lines). Full diff preserved verbatim: `evidence/.../diff-l63.patch`.
- Untouched: `scripts/management_routing_scope.py` (sibling ND-05 seam, `nexus.routing-scope/1`), all ND-08/status-projection files (L61), all lifecycle-contract files (L62), `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, other lanes' receipts/evidence. `git status` during the lane showed only my two files as modified by this lane (plus other lanes' own files, left alone).

## 5. Test results (exact harness only)

Harness: `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <target>`

1. **Baseline replay** — isolated detached worktree at the lane-start pin (created under the approved temp dir, verified pristine — clean status, blob-identical — then removed): **46 passed, exit 0**. Guard lines verbatim in `evidence/.../baseline-replay-46-at-lane-start-pin-l63.txt`:
   - `Packaged imports: <repo>/src/nexus; offline guard active`
   - `Offline guard blocked events: []`
2. **Post-edit suite** (`tests/test_management_topology_preflight.py`): **74 passed, exit 0**. Same two guard lines verbatim in `evidence/.../post-edit-suite-74-l63.txt`.
3. **Adjacent suites** (`tests/test_management_deployment_preflight.py` + `tests/test_management_routing_scope.py`): **82 passed, exit 0** (49 + 33), same guard lines in `evidence/.../adjacent-suites-82-l63.txt` — no regression in neighboring ND-02/ND-05 vocabulary consumers.

**Delta attribution vs 46-test baseline:** +28 new tests, 0 removed, 0 modified existing assertions, 0 regressions. The only changes to existing test code are the import line (adds `DIAGNOSTICS`, `DNS_PORT`) and the intentional `clean_host()` fixture extension (adds a `dns_ownership` entry: router occupant, no publication → OK); all 46 baseline test bodies are byte-unchanged. New-test breakdown: 3 declaration tests (parametrized over the 3 PAIRS) + 1 Pi-hole-retained pass + 1 absent-ownership pass + 1 occupant-retained-no-publication pass + 2 port-53 conflict (parametrized over `dns_owner` True/False) + 1 competing-Pi-hole-publication conflict + 17 fail-closed/contradictory-input mutations + 1 diagnostics-no-echo + 1 closed-vocabulary test = 28. 46 + 28 = 74. ✓

**Pre-existing warning (documented, not fixed):** pytest-asyncio `asyncio_default_fixture_loop_scope` deprecation warning appears on every harness run in this repo; it is unrelated to this slice and was present at the baseline replay too.

## 6. Mirror parity verification

Both changed files exist **only at repo root**. There is no counterpart under `nexus/` or `src/nexus/` (`nexus/scripts`, `src/nexus/scripts`, `nexus/tests`, `src/nexus/tests` do not exist), and **zero** packaged `.py` files reference the module by name. The `src/nexus` ↔ `nexus/` mirror pair is untouched by this slice, so the mirror byte-equality obligation is **vacuously satisfied** (nothing to mirror) — stated honestly, not claimed as a mirrored-pair equality. Verified by the read-only script `evidence/.../verify-mirror-parity-l63.py` (exit 0, verdict PASS; output `evidence/.../mirror-parity-output-l63.txt`, re-run at final HEAD `3f4c643b`).

## 7. Credential scan

Scanned both changed files and every evidence file for credential-shaped literals (`password`, `secret`, `token`, `api key`, `private key`, `credential`, `Bearer`). All hits are either docstring prose or the intentional `PRIVATE_TOKEN` sentinel canary used by tests to assert non-propagation. **No credential literals were written.**

## 8. Non-claims

- **No H5 closure.** Live traffic/DNS behavior, negative-exposure and the G-gate qualification remain authority-gated; this slice is declaration + fixture evaluation only.
- **No Pi-hole interoperability acceptance claim.** No real Pi-hole, dnsmasq, systemd-resolved or DNS traffic was touched; the fixture model only encodes declared ownership inputs and their conflict consequences.
- **No readiness/launch/migration/routing/DNS-integration authority claimed.** All six authority flags remain hardcoded False; `PASS_SCOPED` semantics unchanged (no `conflicts`/`diagnostics` keys on pass).
- **Register untouched.** `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, ledger files and other lanes' receipts/evidence were not modified.
- **No commits.** Changes sit uncommitted in the working tree for the orchestrator to land.
- The evaluator remains pure and read-only: no socket, no subprocess, no host inspection; the offline guard blocked nothing and permitted nothing new (`Offline guard blocked events: []` on every run).

## 9. Evidence directory

`docs/web-control-centre/evidence/nd05-coexistence-fixtures-l63-20261211/`:
- `diff-l63.patch` — full scoped diff (390 lines)
- `baseline-replay-46-at-lane-start-pin-l63.txt` — verbatim 46-test baseline replay output + guard lines
- `post-edit-suite-74-l63.txt` — verbatim post-edit 74-test output + guard lines
- `adjacent-suites-82-l63.txt` — verbatim adjacent-suite output + guard lines
- `verify-mirror-parity-l63.py` — read-only mirror-parity verification tool
- `mirror-parity-output-l63.txt` — its output (verdict PASS, pins, blob identity, SHA-256)
