L75 observed-behavior note — 2026-12-11 — pre-edit verification against the L71 receipt.

Source receipt: docs/web-control-centre/independent-review-l71-receipt-20261211.md
(advisory items section, verdicts on commit 4b50f056).

Lane HEAD pinned at start: 8c4176e5fb78cc18bb118fcc73f643974c979815
(branch feature/web-control-centre-v01). Module and test files read from the
working tree, verified identical to committed blobs (module hash-object matches
d222271499feb84f7ca225eed410a7a890816416, the id L71 recorded at 4b50f056).

## Observed behaviors (all match the L71 receipt claims — nothing to STOP on)

1. Contradictory-declaration rule (scripts/management_topology_preflight.py,
   `_dns_ownership`, lines 221-223 at the pin):

       if not server_present and occupants:
           return "UNKNOWN", None

   `dns_server_present=False` with a non-empty `port53_occupants` list returns
   (UNKNOWN, None). The check sits BEFORE the `if publishes:` conflict branch, so
   a contradictory declaration with `nexus_publishes_dns=True` and occupants fails
   closed to UNKNOWN rather than yielding `port_53_occupied_by_existing_listener`.
   L71 advisory item 1 confirmed: exactly one mutation case proves this rule —
   the final parametrize entry of `test_dns_ownership_unknown_or_contradictory_fails_closed`
   (`lambda o: o["dns_ownership"].update({"dns_server_present": False})`, line 320
   of the test file), applied to `clean_host()` which carries a single occupant
   `{"process": "router", "dns_owner": True}` with `nexus_publishes_dns=False`.

2. Module import set (scripts/management_topology_preflight.py, line 16 at the
   pin): the sole import statement is `import ipaddress`. No relative imports, no
   function-level imports, no I/O imports (no os/socket/subprocess/pathlib).
   L71 advisory item 2 confirmed: compliant today, but no test would fail if a
   future edit added an import.

3. Cosmetic item (L71 advisory item 3): `test_diagnostic_vocabulary_is_closed_and_covers_every_conflict_code`
   was the only new test not calling `read_only_flags` — confirmed at line 382 of
   the test file. Adding the one-line call is trivial and touches no
   parametrization structure, so it was included per lane instructions.

## What was pinned (new oracles, tests-only)

- `test_contradictory_dns_declaration_with_multiple_occupants_fails_closed`:
  second contradiction case with a DIFFERENT shape — two occupants with mixed
  `dns_owner` (True/False) and `nexus_publishes_dns=True`. Asserts UNKNOWN /
  insufficient_observation / dns_ownership in unknown_domains / no `conflicts`
  key / all read-only flags False. Discriminates rule deletion (would produce
  CONFLICT port_53_occupied_by_existing_listener) and proves the fail-closed rule
  is not single-case-specific (occupant count 2, mixed ownership, publication
  declared — unlike the original single-occupant, no-publication case).
- `test_module_imports_are_pinned_to_the_approved_stdlib_set`: static AST scan of
  the module source; asserts the imported top-level module set is exactly
  `{"ipaddress"}` and rejects relative imports. Any added import in a future
  edit fails this test unless the pin is deliberately updated.
- `read_only_flags(result)` appended to the vocabulary test (cosmetic item 3).

Post-edit test file blob: ecf410df29675612e71eecbeacfa3a8bae5b6ee6.
Suite result: 76 passed (74 + 2), exit clean, both guard lines verbatim.
Adjacent regression: tests/test_management_deployment_preflight.py — 49 passed,
clean, no collection noise from concurrent lanes.
