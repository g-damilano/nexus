# L71 (VALIDATE) per-question findings — independent review of ND-05 coexistence commit `4b50f056`

Reviewer: lane L71 (single-agent independent review; advisory to the orchestrator).
Pin: `4b50f056f01a9e1b319e650401fca0ab51432269` (was HEAD at lane start; HEAD moved to
`4aef29ab` mid-review — all evidence below read from committed blobs at the pin via
`git show 4b50f056:<path>` / `git diff 4b50f056^..4b50f056`). Line citations refer to
the committed blob at the pin unless stated.

Method: full read of both changed code blobs' diffs, the receipt, all six evidence files,
spec lines, plus a detached-worktree replay of the topology suite (see
test-capture-l71.txt, worktree-record-l71.txt).

---

## Q1 — ORACLE STRENGTH: **SOUND** (one minor caveat on 1c)

**(a) Would removing/downgrading a CONFLICT rule fail a test? YES — every rule is discriminated:**

- Port-53 occupant vs publication → CONFLICT:
  `test_port_53_conflict_when_planned_publication_meets_existing_occupant`
  (tests file, committed lines ~271–284; parametrized `dns_owner ∈ {True, False}`, 2 cases)
  asserts `result["outcome"] == "CONFLICT"`, `"port_53_occupied_by_existing_listener" in
  result["conflicts"]`, and exact `diagnostics` equality. If the rule were deleted or
  downgraded to UNKNOWN/OK, the overall outcome would become PASS_SCOPED or UNKNOWN and
  the test fails. Both parameterizations fail independently (the rule ignores `dns_owner`,
  so both arms discriminate — the `False` arm additionally proves the conflict does not
  depend on the occupant being a DNS owner).
- Existing Pi-hole vs competing publication → CONFLICT:
  `test_competing_dns_publication_with_existing_pihole_conflicts` (lines ~286–300) asserts
  outcome CONFLICT + conflict membership + exact diagnostic. Deletion/downgrade → fail.
- Contradictory declaration (`dns_server_present=False` + non-empty occupants) → UNKNOWN:
  covered by exactly ONE mutation — the 17th lambda of
  `test_dns_ownership_unknown_or_contradictory_fails_closed` (line ~322:
  `o["dns_ownership"].update({"dns_server_present": False})`, with the base fixture's
  non-empty occupants). Removing the rule falls through to OK → outcome PASS_SCOPED → test
  fails; downgrading to CONFLICT → outcome CONFLICT → test fails. Single-point coverage
  (one case), but discriminating. Note the other 16 mutations mostly fail at earlier
  validation gates, so this mutation is the sole proof of the contradiction rule — adequate,
  not redundant.
- Positive rules (ownership retained without publication → OK; absent DNS → OK) are covered
  by `test_existing_port_53_owner_retained_without_publication_is_not_a_conflict`
  (asserts `"conflicts" not in result`) and `test_absent_dns_ownership_passes_scoped`,
  plus the pihole-retained pass test — so an over-eager "everything with occupants is a
  conflict" regression would also be caught.

**(b) Fail-closed UNKNOWN default proven, not shape-asserted: YES.**
The 17-mutation parametrize (lines ~305–330) asserts per case: `outcome == "UNKNOWN"`,
`code == "insufficient_observation"`, `domains["dns_ownership"] == "UNKNOWN"`, and
`"dns_ownership" in result["unknown_domains"]`. Coverage spans: missing key, `None`,
wrong type (string), empty dict, each of the three bool fields missing / string / `None` /
int `1` (the int case proves strict-bool rejection, closing the receipt's disclosed
defect #1), occupants wrong type, occupant missing `process`, occupant missing `dns_owner`,
non-str `process`, non-bool `dns_owner`, and the contradiction case. All assert exact
UNKNOWN outcomes, not merely shape.

**(c) "Nothing probed" — structural or prose? Both, with a gap.**
- Structural (source-level, verified by me): the committed module's only import is
  `ipaddress` (`git show 4b50f056:scripts/management_topology_preflight.py` — import scan
  returns exactly one `import ipaddress`; no os/socket/subprocess/pathlib anywhere in the
  blob). The evaluator consumes a pre-built dict; no I/O call site exists. This is
  statically checkable and currently true.
- Runtime: the `safe_pytest` offline guard was active in my replay and recorded
  `Offline guard blocked events: []` (test-capture-l71.txt), matching the L63 evidence files.
- Gap (minor): NO test in the file statically inspects the module source, so a future edit
  adding an I/O import would not fail any oracle by itself — enforcement is source review
  plus the harness guard, and the guard lines are recorded in evidence rather than asserted
  inside test code. Advisory only; current state is compliant.

**Tautology / shape-only scan:** No tautological tests found.
- `test_diagnostic_vocabulary_is_closed_and_covers_every_conflict_code` (lines ~346–382)
  pins the full 12-entry `DIAGNOSTICS` map against literal strings — external pin, not
  self-comparison; then asserts `set(result["conflicts"]) <= set(DIAGNOSTICS)` and
  diagnostics alignment on a multi-conflict fixture.
- The no-echo test (lines ~333–343) uses a real canary (`PRIVATE_TOKEN` as occupant process
  and as decoy `password` key) and asserts non-propagation through `str(result)` — genuine.
  Its `diagnostics == [DIAGNOSTICS[...]]` comparison is self-consistent (imports the map),
  but the closed-vocabulary test's literal pin removes any drift concern.
- Cosmetic gap: the closed-vocabulary test is the only one of the 9 new tests that does not
  call `read_only_flags(result)` — immaterial because flags are source-literal (Q3), noted
  for completeness only.

---

## Q2 — CONTRACT STABILITY: **SOUND**

- Contract id: `CONTRACT = "nexus.deployment-topology-preflight/1"` identical at
  `4b50f056^` and `4b50f056` (verified by grep on both blobs). `required_gates` tuple
  unchanged (`"authorized_host_inspection", "conflict_resolution_qualified",
  "dns_firewall_vpn_coexistence"`), asserted unchanged by the baseline declaration test.
- The diff is strictly additive to the public surface: `DOMAINS` gains `dns_ownership`
  (9th, inserted after `dns_topology`); contract output gains `dns_port=53` and
  `dns_ownership_declaration_required=True`; CONFLICT results gain a `diagnostics` list.
  No existing domain check function was modified (diff hunks touch only the module docstring,
  constants, `topology_contract` output keys, new `_dns_ownership`, the `_DOMAIN_CHECKS`
  registration, and the CONFLICT return).
- No silent baseline breakage: baseline tests assert per-key values and membership
  (e.g., declaration test lines ~55–73; conflict test lines ~125–131 uses
  `code in result["conflicts"]`), never whole-dict equality — so the added `dns_port` /
  `dns_ownership_declaration_required` / `diagnostics` fields cannot silently invalidate
  any baseline assertion. All 46 baseline tests pass in my replay.
- Baseline subject matter: the ONLY change to existing test code besides imports is the
  `clean_host()` fixture gaining a `dns_ownership` entry (router occupant, no publication →
  OK, evaluated by the new domain). This is disclosed in the L63 receipt §5 and preserves
  the baseline assertion intent (`all(status == "OK" ...)` still holds — the new domain
  evaluates OK on the clean fixture). Not a silent change; no baseline test body altered
  (diff hunks: import line, fixture block, EOF newline only).
- Consumers: no in-repo consumer of the contract output was changed; the L63 mirror-parity
  evidence (0 references under `nexus/` or `src/nexus/`) is consistent with what I can see
  in the commit's file list (only the two code files + receipt + evidence touched).

---

## Q3 — FLAG DISCIPLINE: **SOUND**

- All six authority/readiness flags are hardcoded `False` literals in the `evaluate_topology`
  result base at the pin (`launch_authorized`, `authentication_change_authorized`,
  `migration_authorized`, `management_ready`, `routing_verified`,
  `actual_host_inspection_authorized`); `topology_contract` returns the same literal set.
  No code path anywhere in the module mutates or derives these flags.
- 8 of the 9 new tests call `read_only_flags(result)` (asserts each flag `is False`); the
  ninth (closed-vocabulary test) does not, but asserts no authority semantics either.
- The extension cannot read as enabling a gate: `DIAGNOSTICS` strings only name human
  actions ("...authorize_any_nexus_dns_publication_explicitly", "...before_authorized_install")
  — they are fixed advisory strings, never conditions; no automatic repair path exists
  (consistent with spec line 43's "Never turn off firewall or override global default route
  as an automatic repair" posture). `inspection` remains
  `"read_only_collector_required_separately_authorized"`. **No H5 closure path exists in
  the code** — nothing in the module grants DNS-integration or traffic authority, and the
  docstring explicitly gates H5 qualification behind authority.

---

## Q4 — SPEC FIDELITY: **SOUND** (one trivial citation nit)

- Spec refs verified against `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` at the
  pin: line 42 is the Pi-hole compatibility bullet ("detect DNS ownership and port 53
  conflicts ... Never replace Pi-hole, modify its upstream/blocklists or publish competing
  DNS services without approval"); line 43 the existing-VPN/firewall conflict bullet;
  line 44 the verification bullet; line 112 the ND-05 row ("Selected traffic scope and
  policy, safe ingress/egress, Pi-hole and existing VPN/firewall coexistence, actionable
  diagnostics/rollback"). The receipt's quotes match substantively (ellipses used honestly).
  Nit: the receipt renders line 42's "authorised" as "authorized" inside a quotation —
  trivial, not material.
- Coverage plausibility without overclaim: the vocabulary models exactly "existing DNS
  ownership + safe port-53 handling" at fixture level — declared inputs
  (`dns_server_present`, `pihole_present`, `port53_occupants`, `nexus_publishes_dns`),
  conflict consequences with fixed actionable diagnostics, and fail-closed unknowns. The
  "competing publication → CONFLICT" rule is the faithful modelling of line 42's "never
  publish competing DNS services without approval" given that the fixture model carries no
  approval flag (all authority False).
- What the fixture does NOT cover (and the receipt does not claim): DNS path modelling for
  host/Nexus/clients/tunnel, loops/leaks/bypass, local-name/local-record preservation,
  resolver outage/recovery, fault matrix, real-traffic qualification. The receipt §8
  non-claims explicitly reserve these to authority-gated qualification (spec line 44 /
  ND-05 G-gates). The receipt's scoping sentence — "this slice delivers the fixture-model
  half of 'coexistence + actionable diagnostics'" — is accurate and not overclaiming.
- Minor observation (not a defect): the diagnostics are single-action strings; "actionable"
  in the ND-05 row is satisfied minimally at vocabulary level (each names the required
  human action), fuller remediation tooling remains out of scope here.

---

## Q5 — RECEIPT ACCURACY: **SOUND** (adjacent-82 number consistent but not re-run by me)

- Test-count arithmetic independently verified by static count of the committed test blob:
  baseline = 3 (declaration) + 12 (unknown pairs) + 3 (clean-host) + 7 (concrete conflicts)
  + 1 + 1 + 1 (docker/systemd) + 14 (malformed observations) + 1 + 1 + 1 + 1 = **46** ✓.
  New = 3 (declaration, PAIRS) + 1 (pihole-retained pass) + 1 (absent) + 1 (retained-no-publication)
  + 2 (port-53 conflict, dns_owner param) + 1 (competing pihole) + 17 (fail-closed mutations)
  + 1 (no-echo) + 1 (closed vocabulary) = **28** ✓. Total **74** ✓, matching my replay's
  "74 passed" exactly. The receipt §5 breakdown enumerates all nine groups correctly.
- Blob custody: receipt's post-edit blob ids match the committed blobs at the pin exactly
  (`d2222714...`, `f8b2edce...` — re-verified with `git rev-parse 4b50f056:<path>`).
  Pre-edit blobs `cd59892a` / `a3e2a0ab` match the diff index lines.
- `diff-l63.patch` in evidence is exactly 390 lines (as claimed) and scoped to the two
  code files. Evidence suite files record 46/74/82 passed with both guard lines verbatim.
- Adjacent 82 (49 + 33): the two adjacent test files are NOT touched by this commit
  (`test_management_deployment_preflight.py` is 126 lines at both parent and commit;
  `test_management_routing_scope.py` untouched in the diff), so no regression vector exists
  in the commit; I did not re-run those suites (outside my mandated scope) — recorded as
  consistent-with-evidence, not independently replayed by me.
- No overclaim found: §8 non-claims (no H5 closure, no Pi-hole interop acceptance, no
  authority, register untouched, no commits) are all consistent with what the committed
  diff contains. The receipt's disclosed iteration defects (§3) are plausible and consistent
  with the final code (strict-bool `pihole_present`, `/16` fixture subnet landed).

---

## Q6 — OPTIONAL REPLAY: **74 passed, exit 0**

Detached worktree `H:\nexus-l71-wt` at `4b50f056` (pristine, verified), exact harness,
workdir inside the worktree: **74 passed in 0.10s, exit 0**, with guard lines verbatim:
`Packaged imports: <repo>/src/nexus; offline guard active` and
`Offline guard blocked events: []`. Pre-existing pytest-asyncio deprecation warning present
(disclosed in the L63 receipt). Full verbatim capture: test-capture-l71.txt. Worktree
removed (`git worktree remove --force`); teardown recorded in worktree-record-l71.txt.

---

## Credential scan (this lane)

Scanned the full commit diff (`git diff 4b50f056^..4b50f056`) and the committed blobs for
credential-shaped literals (`password|secret|token|api key|private key|credential|bearer`,
case-insensitive). All hits: docstring prose ("echoes secret values"), the intentional
`PRIVATE_TOKEN` test canary (sentinel, non-propagation assertion), and receipt prose about
the scan itself. **No credential literals found or written by this lane.**

## Summary verdicts

| Q | Area | Verdict |
|---|------|---------|
| 1 | Oracle strength | SOUND (caveat: no static source-scan test for "nothing probed"; contradiction rule has single-mutation coverage) |
| 2 | Contract stability | SOUND |
| 3 | Flag discipline | SOUND (no H5 closure path in code) |
| 4 | Spec fidelity | SOUND (trivial "authorised/authorized" quote nit) |
| 5 | Receipt numbers | SOUND (46/28/74 verified; adjacent 82 consistent, not re-run by reviewer) |
| 6 | Replay | 74 passed, exit 0, guards clean |

Overall: the commit's claims are supported by its committed tests and code. No blocking
defects found. Advisory items for the orchestrator (non-blocking): (i) consider a static
source-scan test asserting the module's import set stays I/O-free; (ii) the contradiction
rule rests on one mutation case — a second mutation (e.g., occupants valid + server absent +
pihole absent) would harden it; (iii) one new test omits `read_only_flags`.

## Non-claims

- Single-reviewer review of ONE commit (`4b50f056`); not a full-suite replay (only the
  topology-preflight suite was re-run).
- No register change (`UX-ACCEPTANCE-REGISTER-v1.json` untouched by this lane).
- No H5/H14 closure implied or claimed.
- Findings are advisory to the orchestrator; the orchestrator remains sole committer.
- HEAD moved mid-review (`4aef29ab`); this review's verdicts apply to `4b50f056` only and
  do not cover any subsequent landing.