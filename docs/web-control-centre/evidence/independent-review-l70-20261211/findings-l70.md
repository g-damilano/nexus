# Lane L70 (VALIDATE) — per-question findings, independent review of 3f4c643b

All citations are to committed blobs at `3f4c643b` (via `git show`), never the
working tree. Module = `scripts/management_no_login_posture.py` (blob
bb2d0747), Tests = `tests/test_management_no_login_posture.py` (blob 01cb0ce1),
Receipt = `docs/web-control-centre/nd04-no-login-contract-l64-receipt-20261211.md`
(blob d99c9dfa), Preflight = `scripts/management_deployment_preflight.py` (blob
c51168e3, unmodified by the commit), Spec = `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md`.

## Q1 — Oracle strength: SOUND

**Denial-only (never emits a permissive verdict):**
- `evaluate_access_attempt` (Module:277-305) has exactly six return paths:
  non-dict input (:288-289), malformed fields (:293-295), cross-origin (:297-298),
  non/unknown binding (:299-300), remote-or-ambiguous origin (:301-303), and
  qualified-loopback `NOT_NEGATIVE_CASE` (:304-305). Every path is exercised by a
  committed test: Tests:276-281 (malformed/non-dict), :251-254 (cross-origin),
  :257-266 (non-loopback + unknown class `lan_wide`), :244-248 (remote origin),
  :269-273 (ambiguous `verified_loopback:"yes"`), :284-289 (qualified case).
- The two key anti-permissive assertions are real: Tests:286-289 asserts the
  qualified case outcome is exactly `NOT_NEGATIVE_CASE` and that the serialized
  result contains no `gate_not_required`; Tests:292-303 asserts outcome membership
  in `{BLOCKED, NOT_NEGATIVE_CASE}` across five negative inputs plus `{}`, with the
  same serialized-absence check. Tests:458-461 pins `OUTCOMES` to exactly the four
  declared values, so adding a fifth outcome constant fails the suite.
- **Empirical confirmation (mutation probe 1, scratch worktree):** replacing the
  qualified-case outcome with `"GATE_NOT_REQUIRED"` produced `1 failed, 41 passed`,
  exit 1 — the oracle catches a permissive verdict. See mutation-probes-l70.txt.

**FLAGS all-false (asserted, not assumed):**
- `_assert_denied_authority` (Tests:102-108) asserts contract id, `host_qualification`,
  `pending_gates`, `live_posture_changed is False`, and every flag in `FLAGS` with
  identity `is False`. It is applied to results from all four evaluators
  (Tests:433-443) and to the combined projections (Tests:354-361, :366-369, :372-377).
  `len(FLAGS) == 9` is pinned at Tests:463. `transition_authorized` is asserted both
  top-level and in-flag (Tests:360-361; Module:130, :95).
- **Empirical confirmation (mutation probe 2):** forcing `no_login_ready = True` on
  the fully-satisfied path produced `3 failed, 39 passed`, exit 1 — the invariant is
  test-enforced.
- Minor note (not weakening): the flag loop iterates the module's own `FLAGS` tuple.
  A projection that added a *new* True flag key outside `FLAGS` would not be seen by
  `_assert_denied_authority`. Currently impossible: Module:132 builds `flags` strictly
  from the `FLAGS` comprehension, and Tests:463 pins the tuple length.

**Fail-closed / "never zero" defaults:**
- Tested directly: ambiguous bool-as-string `"yes"` for binding verification
  (Tests:148-152 -> `invalid_declaration`) and for origin verification
  (Tests:269-273 -> `remote_origin_denied`); unknown binding class (Tests:263-266);
  unknown disclosure mode (Tests:333-337); non-dict inputs (Tests:208-211, :276-281,
  :346-349); missing fields (Tests:155-160, :170-175, :200-205); unsupported pair
  (Tests:214-217). The module uses identity checks (`is True`, `is not True`,
  `isinstance(x, bool)`) at Module:163, :173, :184, :301, so truthy non-bools
  (`1`, `"yes"`) cannot slip through — and the tests prove it.
- Minor gap: `project_disclosure_binding`'s non-dict `observed` branch
  (Module:319-322) is never exercised — every disclosure test passes a dict
  (e.g. Tests:346-349 passes `{"disclosure": "expert"}`, hitting Module:329-332
  instead). The branch is present and fail-closed, but unpinned by the oracle.
  Similarly, `origin={"class":"loopback"}` with `verified_loopback` missing is not
  directly tested, though it shares the tested `is not True` path (Module:301).

**Tautology / shape-only scan:**
- No tautological tests found: nothing asserts a constant against itself. The two
  vocabulary tests (Tests:422-428, :446-465) are shape-pinning by design — they
  detect vocabulary drift (contract id, gate set, outcome set, flag count), which is
  a real oracle function, and the behavioral tests carry the semantics.
- Sanitization tests are semantic, not shape-only: nine hostile canaries
  (Tests:55-65) are asserted absent from JSON-serialized results across
  precondition/attempt/profile paths (Tests:72-75, :388-419), including a
  credential-shaped URL and internal-hostname payloads injected into inputs.

## Q2 — Consumption discipline: SOUND

- Import: `from scripts.management_deployment_preflight import deployment_profile_contract`
  (Module:39) — identical pattern to `scripts/management_deployment_lifecycle.py` and
  `scripts/management_bootstrap_journey.py` at the pin (verified by grep of both blobs),
  matching the receipt claim (Receipt:51-52).
- Read-only consumption: the resolver is called once (Module:249) and its
  `outcome` / `target_access` / `required_gates` are read (Module:250-254); the
  returned dict is never mutated, wrapped or re-decided. Server-pair gating is
  *derived from resolver output*, not locally re-adjudicated: for DIRECT-SERVER pairs
  the frozen resolver returns `target_access="authenticated_admin_user"` with no
  `local_no_login` gate (Preflight:47, :55-59), so `trusted_target` is False and the
  module returns `PROTECTED_PATH_GATE_REQUIRED` (Module:255-258) — exactly the
  spec's "unchanged protected server path". LOCAL-DOCKER/local gets
  `qualified_single_owner_loopback` + `local_no_login` (Preflight:47, :56).
- Non-modification verified at the pin by blob-hash identity across
  `3f4c643b^ -> 3f4c643b`: preflight c51168e3..., lifecycle 035a567c..., register
  6b812c13... (all identical both sides). The commit's diff touches 10 files, all
  additions (see pins-l70.txt); no pre-existing file modified.
- Minor notes (safe-direction, disclosed):
  - Module:46-47 mirrors the resolver's pair set locally instead of importing it.
    The comment (Module:44-45) discloses this as "mirrored ... never re-decided".
    Drift is fail-closed in both directions: a pair missing from the mirror is
    rejected before the resolver (BLOCKED); a pair the resolver rejects yields
    PROTECTED_PATH_GATE_REQUIRED. Only duplicated frozen vocabulary in the module.
  - `TRUSTED_LOCAL_PAIR` (Module:51) is unused in module logic — the trusted-target
    decision flows through resolver output; the constant is documentation, referenced
    only by Tests:448. Harmless, but a reader could mistake it for the gate.

## Q3 — Spec fidelity: SOUND

Line refs spot-checked against the spec blob at the pin:
- **Spec line 69** — "without routine Nexus account selection, password entry or
  bootstrap-token retrieval in the qualified single-owner loopback mode ... host
  ownership and loopback/origin/CSRF protection as the access boundary; test
  unauthorized LAN/remote and cross-origin requests, including malicious websites
  accessing localhost. No login-free remote admin." Module vocabulary mirrors this
  exactly: `BINDING_CLASSES`/`ORIGIN_PROTECTION_FIELDS=("host","origin","csrf")`
  (Module:54-56), `NEGATIVE_CASES` remote_origin/cross_origin (Module:61-62), and the
  evaluator docstring names malicious websites (Module:280-281). Test docstring cites
  the same lines (Tests:5-9). Match, no overstatement.
- **Spec line 71** — "An Expert toggle alone grants neither system privileges nor
  permission for destructive operations." `privileges_granted` is hardcoded `False`
  in all six return paths of `project_disclosure_binding` (Module:321, :327, :331,
  :337, :344, :347), and Tests:315-323 asserts it with an explicit line-71 citation.
  Expert is projected only on `explicit_request is True` (Module:335). Exact match.
- **Spec line 108** — ND-01 gate "no unintended login removal". Module carries it as
  the basis for `PENDING_AUTHORIZATION` and `transition_authorized False`
  (Module:16-18, :359); CURRENT-STATUS.md lines 21-22 at the pin read "Target local
  no-login is not a current auth switch" — receipt quote (Receipt:29-30) verified.
- **Spec line 111** — ND-04 row: "G06/G07/G09/G13/G14; actual browser and host
  reboot, negative remote/origin tests, unchanged protected server path".
  `PENDING_GATES = ("G06","G07","G09","G13","G14")` (Module:107) matches exactly;
  `REMAINING_OBLIGATIONS` (Module:110-116) lists negative remote/origin exposure,
  host reboot/stable launch and unchanged protected server path as *remaining* —
  understated relative to nothing, overstated relative to nothing: the module
  explicitly disclaims them ("not readiness, not an auth switch, and not acceptance",
  Module:36-37). Spec line 118's "compare actual task flows, not only static
  screenshots" is honored by the receipt's deferral (Receipt:94-96).
- Receipt spec basis (Receipt:23-32) matches the module docstring basis
  (Module:7-21). No claim in either doc exceeds what the code implements.

## Q4 — Non-claim consistency: SOUND

- **No auth switch:** the module is pure — no server, route, session, socket, file or
  env imports (Module:39 is the only import); all authority flags hardcoded False via
  `_base_result` (Module:119-133); docstring and tests assert live posture untouched
  (Module:29-37; Tests:14-19, :102-108). Held.
- **No H4 closure:** `HOST_QUALIFICATION = "PENDING_AUTHORIZATION"` (Module:104),
  gates open (Module:107), receipt non-claims (Receipt:92-93). Held.
- **Register untouched:** UX-ACCEPTANCE-REGISTER-v1.json blob 6b812c13... identical
  across the commit (pins-l70.txt); receipt claim Receipt:97 verified. Held.
- **42 tests:** function count at pin = 42; section split 14/3/8/6/4/4/3 matches
  Receipt:39 exactly; replay reproduced 42 passed exit 0 with both guard lines
  (test-replay-l70.txt). Held.
- **Post-first-run corrections disclosed (Receipt:68-75)** are consistent with the
  committed artifacts: (a) the expert-without-explicit-request fallback now matches
  `nexus.local-journey/1` semantics — verified against `scripts/management_local_journey.py`
  at the pin (same `mode=="expert"` + `explicit_request is True` gate, simple-default
  fallback; Module:339-345 mirrors it, Tests:326-330 pins it); (b) the duplicate-name
  fix is visible: both `test_declared_non_loopback_binding_denied` (Tests:134) and
  `test_non_loopback_binding_denied` (Tests:257) exist as distinct functions, so
  collection is 42. Held.
- **Regression counts (Receipt:76-81):** corroborated but NOT replayed by this lane:
  `tests/test_management_local_journey.py` has 30 test functions at the pin (matches
  "30 passed"); preflight suite has 15 functions + 8 parametrize markers and package
  suite 11 + 4 (consistent with 49/28 collected; not re-run here).
- **Wording note (dispatch-side, not a receipt defect):** the review dispatch mentions
  "project_disclosure_transition/project_no_login_transition"; only
  `project_no_login_transition` exists (Module:351). The receipt itself claims only a
  "combined transition projection" (Receipt:38) — accurate; no overclaim.

## Verdicts

| Question | Verdict |
|---|---|
| Q1 Oracle strength | SOUND (minor unpinned branch: Module:319-322 non-dict `observed`; theoretical out-of-FLAGS flag gap) |
| Q2 Consumption discipline | SOUND (PAIRS mirror + unused TRUSTED_LOCAL_PAIR noted, both fail-closed/disclosed) |
| Q3 Spec fidelity | SOUND (lines 69/71/108/111 all match; CURRENT-STATUS quote verified) |
| Q4 Non-claim consistency | SOUND (all non-claims hold at the pin; regression counts corroborated, not replayed) |
