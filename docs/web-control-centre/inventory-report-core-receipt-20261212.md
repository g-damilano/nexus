# Inventory-report CORE BUILD — 2026-12-12

Head `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (ACR checkpoint) verified as
current branch head before any change; working tree held only the untracked
v3.1 contract document. Contract
`docs/web-control-centre/inventory-change-report-contract-20261212.md` v3.1
read in full, together with the pinned scanner sources at committed blobs:
`profile_inventory.py` (`359ee8b7…` lineage, worktree copy read line-exact),
`vpn_registry.py` (`47f792c5…`), `service_control.py` (`ControlError`), and
`tests/test_profile_inventory.py` conventions. Only ONE new production module,
its byte-equal mirror, ONE new test file and this NEW receipt/evidence were
written. server/accounts/configuration/profile_inventory/vpn_registry/
existing tests/docs/contract/status/register untouched (verified by
`git status --porcelain`: only the four intended additions plus the
pre-existing untracked contract doc). No commit/staging/push performed.

Release authority: the explicit integrator test-first release granted after
the ACR checkpoint (contract §9 E5). No acceptance proof was required
pre-build; the proof list below is post-implementation, pre-acceptance only.

## Scope honored (core only, no HTTP wiring)

NEW `src/nexus/management/inventory_report.py` (+ byte-equal
`nexus/management/inventory_report.py`):

- `InventoryRootAdapter` — minimal nonenumerating root adapter exposing only
  `regions_dir`; `ProfileInventory(adapter, allow_managed_auth=True)` is
  constructed against it. No `VPNRegistry` construction anywhere in the
  module (§4.3 seam honored; registry used in tests only).
- `bounded_scan` — single bounded `os.scandir` walk, errors surfaced: missing
  root (`regions_dir_missing`), non-real-directory root
  (`regions_dir_not_directory`, lstat, no link following), top-level
  unlistable (`regions_dir_unreadable`), symlink/junction region entries
  (`linked_region_entry`), region vanish/unreadable (`entry_vanished`/
  `region_unreadable`), cap overflow (`scan_incomplete_cap_reached`). ALL
  entries counted during the walk (ignored files, empty region dirs and
  non-`.ovpn` files included) BEFORE any sorting or file reads; caps 4096
  entries / 256 regions / 1024 endpoints are inclusive, overflow fails closed
  with no partial rows (§4.2, §5).
- Per-candidate `EndpointInfo` built with the identical committed
  `region:stem` ID rule (and `stem.replace("-", ".")` hostname); the committed
  `ProfileInventory.inspect` is the only content reader (§4.3).
- `capture_baseline` — explicit caller-supplied opaque id (≤64 ASCII,
  validated, fixed 400 `inventory_baseline_id_invalid`), stores enumerated
  present profiles only including determinate static `blocked` rows; no
  synthetic missing rows; id never generated/advanced/rewritten by the core
  (§3.1). Incomplete or indeterminate scans raise fixed
  `ControlError(409, "inventory_scan_incomplete", reasons=fixed codes)` —
  no diff, baseline preserved (§2.5, §3.3).
- Row-evidence rejection: rows carrying `profile_missing`, `linked_path`,
  `profile_unreadable`, `file_changed_during_read`, `dependency_unreadable`
  or ANY reason not fixed by the committed parser (`unknown_row_reason`)
  reject the ENTIRE scan; `dependency_missing` is determinate and keeps a
  present blocked row (§3.3, E2).
- `report_changes`/`diff_baselines` — timestamp-neutral deterministic diff.
  Policy gate (§3.5, E4) compares the stored scanner-constant pair
  (`_POLICY`/`_MANAGED_AUTH_POLICY` read from the committed module) +
  `allow_managed_auth` mode + `max_file_bytes` limit, never the per-row
  derived policy; mismatch → fixed
  `ControlError(409, "inventory_scan_policy_changed")`, no classification.
  Content toggles compare as ordinary `credential_requirement` diffs.
  Shared-ID precedence (§3.4/E3): profile_sha256 → status → dependencies →
  reasons/credential_requirement → unchanged; EVERY differing field is
  always listed sorted in `changed_fields`; the same-hash status+dependency
  case is classified `changed_status` with `changed_dependencies` fully
  listed (future-discriminator note kept). Set equality, not counts:
  same-count swap ⇒ `missing` + `added`. Absence-only labels only;
  `still_missing`/`reappeared`/`present_unattributed` not implemented
  (deferred, E1). Complete-empty scan vs non-empty baseline ⇒ all ids
  `missing`, never an empty diff. `checked_at`/`evidence_sha256` excluded.
  `changes` lists only added/missing/changed rows; unchanged ids are counted.
  Report never advances or rewrites the baseline.
- Failures use the existing `ControlError` (service_control.py) with fixed
  reason codes only; no paths, contents, exception text or credential echoes.
- No generic framework, no new persistent state, no config/route/session
  changes. `consistency="per_file_only"` declared on the report (§4.4).

NEW `tests/test_inventory_report.py` (38 tests, synthetic tmp fixtures only):
exact-cap vs overflow for all three caps (module constants patched within
the test), ignored/empty-dir counting, empty vs absent root, real-directory
root check, capture-then-add, complete-empty-vs-nonempty all-missing,
same-count swap, precedence cases (hash, dependency-only, blocked→valid
listing all fields, credential toggle, same-hash status+dependency combined
case), determinate blocked row persistence, exact reject-reason set +
unknown-reason rejection, deterministic vanish-mid-scan (real inspect,
scoped scandir wrapper), unreadable region, symlinked region rejected not
traversed, symlinked profile file rejected via `linked_path`, policy-gate
mode/limit/constant mismatch, per-row-policy immunity, timestamp/capture-time
neutrality, frozen immutability, zero side effects (bytes+mtime), adapter
surface and adapter/inspect coupling pin (§8.2), and walk-vs-`VPNRegistry`
identity parity on synthetic libraries (multi-region, case/alias-collapsing
region names, empty library) — registry used in tests only.

NEW receipt + `docs/web-control-centre/evidence/inventory-report-core-20261212/`
sanitized summaries (README.md, results.json). Raw pytest captures stay in
the approved OpenCode temp, not Git.

## Execution and results (exact)

Supported interpreter: CPython 3.12.10 (system, `>=3.11` satisfied; no .venv
in this checkout). Canonical unmodified `scripts/safe_pytest.py`, `-B -P`.
Guard preflight native exit 0: internal asyncio socketpair allowed,
application bind/connect/DNS/process blocked before execution.

| Phase | Population | Outcome | Native / guard |
| --- | --- | --- | --- |
| Fresh baseline | test_profile_inventory (86) + test_vpn_utils (12) = 98 | 98 PASS | 0 / [] |
| Candidate first | test_inventory_report (38) | 29 PASS / 9 FAIL | 0 / [] |
| Candidate second | test_inventory_report (38) | 37 PASS / 1 FAIL | 0 / [] |
| Candidate final | test_inventory_report (38) | 38 PASS | 0 / [] |
| Focused regression | 38 + 98 = 136 | 136 PASS / 0 skip | 0 / [] |

**Correction (integrator review, defect 3):** the "0" recorded for the red
phases (Candidate first/second) was a CAPTURE GAP, not an observed status:
those runs redirected stdout+stderr but never echoed the exit code, so no
native status was ever recorded for them. Inspection of the canonical harness
(`scripts/safe_pytest.py` lines 177–179, unmodified) shows it returns
`pytest.main(...)`'s integer result verbatim (and 1 if any guard event was
blocked) — the wrapper does NOT swallow status. Therefore the true status of
those red runs was 1, and the recorded 0 is qualified as unverified/wrong for
red phases only; the guard `[]` observation stands (printed by the harness
itself). Remediation runs below capture `$LASTEXITCODE` explicitly: red
phase exit **1**, green phases exit **0**. Harness untouched.

Failures preserved in the record, not hidden: the first-run 9 failures were
test expectation defects (unchanged rows listed in `changes`, Windows
newline translation in a fixture hash, blocked-row `reasons` differing) plus
one deliberate module decision (unchanged ids counted, not listed); the
second-run 1 failure was a wrong unchanged-count expectation. No production
scanner source, existing test, oracle or contract was modified to pass.
Existing pytest-asyncio unset-loop-scope deprecation remains (pre-existing).
Both runs report packaged imports `<repo>/src/nexus`.

## Custody

| Artifact | SHA256 | Git blob |
| --- | --- | --- |
| both inventory_report mirrors | `6909E7F71CA4F7F8EAB8FE62A8E260597ABAB11BC3F1515BBFB7AE19863D8B23` | `11ee135dab7784f85c6801475f932794a91c7044` |
| NEW test file | `6233BBFD47FC81CE7750B248D57CDAD75122256FB1B14402AF78E06D6C7CAD5F` | `4f5406eba4c8ddf7d6dc66d669110851b066ee36` |

Mirror equality: byte-identical (same raw SHA256 and blob). Untouched:
server/accounts/config/scanner/registry mirrors, existing tests, inventory
contract/status/register, assets. `GET /api/inventory` and all routes
unchanged (no server edits at all).

## Remaining obligations (explicitly NOT claimed)

- Saved-service impact (§7), session-digest slots/capacity 8, purge hooks,
  expected-id protocol at both check points (§2.2/§2.3/§2.4), HTTP routes,
  response schema with `impact_truncated`/`detail_truncated` (64 rows/64 KiB)
  and the Management-owned session store: next bounded batch. This core is
  reusable by that store but is NOT a complete consumer; no route exists.
- Walk/registry parity proven on synthetic libraries only; no live-host parity
  claim (§8.2). Purge-hook coverage obligation remains future (no store yet).
- No commits/staging/push/merge/deploy; no live VPN, credentials, network or
  browser action. H12/Q01/G17 and viewer STOP remain absolute.

Core BUILD complete within the granted release; independent acceptance and
the integrator's next-batch release remain pending.

---

# INTEGRATOR REMEDIATION — 2026-12-12 (same batch, original owned files only)

Head re-verified `e4a4843e…` (unchanged). Intervening foreign work observed
and PRESERVED untouched: modified tracked `docs/web-control-centre/CURRENT-STATUS.md`
and untracked `account-change-review-independent-replay-20261212.md` +
`evidence/account-change-review-independent-20261212/` (not mine; not touched).
Only the four original owned artifacts were edited/extended. No commits,
staging, push, server/routes/session/saved-impact work, network or live action.

## Defect 1 — `unsupported_directive` omitted from determinate allowlist

Red first: `test_unsupported_directive_keeps_determinate_blocked_row` wrote a
profile with the unknown option `x-nexus-unknown 1`; the committed parser
raises `unsupported_directive` (profile_inventory.py:333, confirmed by read).
Before the fix the row was classified `unknown_row_reason` and the ENTIRE scan
was invalidated — violating §3.3 (determinate blocked rows are retained).
Fix: added `"unsupported_directive"` to `DETERMINATE_ROW_REASONS` (exact
allowlist change only). New pin `test_known_parser_reasons_are_determinate_and_
reject_set_unweakened` freezes all 25 determinate parser reasons and re-asserts
the five-reason indeterminate reject set plus unknown-reason rejection — the
reject set is NOT weakened. Red result: the determinate-row test and the pin
both failed pre-fix; both pass post-fix (blocked row retained, scan complete).

## Defect 2 — literal `.ovpn` suffix check diverges from native glob

Red first: `test_walk_parity_native_glob_case_suffixes` created `UPPER.OVPN`
and `Mixed.OvpN` beside `one.ovpn`; the test derives native glob semantics
from the committed `region_dir.glob("*.ovpn")` itself (vpn_registry.py:174)
with the real `VPNRegistry` in TEST ONLY. Pre-fix failure on this native
Windows host: registry and native glob matched all three (case-insensitive);
the walk's `endswith(".ovpn")` matched only one → parity red, exit 1.
Fix: replaced the suffix check with `fnmatch(name, "*.ovpn")` — fnmatch applies
`os.path.normcase`, reproducing native glob case semantics exactly (nt:
case-insensitive; POSIX: case-sensitive). Literal `region:stem` identity and
`stem.replace("-", ".")` hostname preserved. Post-fix: walk == registry ==
native-glob-derived id set; case-branch assertion passes (host is
case-insensitive: `normcase("A") == "a"`). No production registry construction.

## Defect 3 — native exit status vs recorded "0"

Investigated without modifying the harness. `scripts/safe_pytest.py` line 177
captures `int(pytest.main(args, ...))` and line 179 returns it verbatim
(or 1 if a guard event was blocked); `raise SystemExit(main())` at line 187.
The wrapper does NOT swallow pytest status. The historical table's "0" for the
red phases was a capture gap (exit codes were never echoed in those runs), so
it is qualified above as unverified; true red-phase status is 1. Remediation
runs captured `$LASTEXITCODE` explicitly:
- Red phase (4 new tests failing pre-fix, 42-test file): harness exit **1**,
  guard `[]`.
- Green phase (42-test file post-fix): harness exit **0**, guard `[]`.
- Focused regression (42 + 86 + 12 = 140): harness exit **0**, guard `[]`,
  140 pass dots, 0 fail/skip. Population pin: `--collect-only` reports
  `tests/test_inventory_report.py: 42`.

## Defect 4 — unguarded second lstat in `_is_link_path`/`_is_link`

Fix within the module: both helpers now guard the trailing `os.lstat` —
`FileNotFoundError` re-raises (caller maps to a fixed code), other `OSError`
fails closed as a link. `bounded_scan` wraps the root link check:
vanish → `entry_vanished`, other error → `regions_dir_unreadable`; a raw
exception can no longer escape.

Native reachability caveat (evidence, not excuse): an empirical probe on this
Windows host shows `Path.is_symlink()`/`Path.is_junction()` both swallow
OSError internally and `hasattr(path, "is_junction")` is always True on nt,
so the trailing lstat is UNREACHABLE on Windows — the raw-exception exposure
exists on POSIX-shaped hosts only. The deterministic native race test
(`test_root_race_between_lstat_and_link_check_is_fixed_code`) therefore
injects the vanish at the natively reachable seam immediately after the real
first lstat (scandir raises FileNotFoundError) and asserts incomplete +
fixed `entry_vanished` + fixed `ControlError(409, inventory_scan_incomplete)`,
never a raw exception. That pin is green pre- and post-fix on this host (the
walk already guarded scandir); the helper hardening closes the POSIX-shaped
gap. Recorded honestly: the raw-exception seam is NOT reproducible natively
on Windows — flagged per the BLOCKED-if-unprovable rule rather than redesigned.

## Remediation custody (revised hashes; historical hashes superseded, kept above)

| Artifact | SHA256 | Git blob |
| --- | --- | --- |
| both inventory_report mirrors | `ADD4C0D85753FDDCF7FD66CD124DE1C720852D5909AEBA942657433374F4B9B9` | `b35345e26c911167075919ba6ac8959b2581b469` |
| tests/test_inventory_report.py (42 tests) | `414ACE03DD8C8BA59DCC9F873D0664F42B57B08FF9B37D9AE581916887A014E5` | `6c329782e8140c3c416343e94a941150a7818b97` |

Mirror byte-equality re-verified post-edit (identical raw SHA256 and blob).
Historical first-build hashes remain in the table above and in
`evidence/inventory-report-core-20261212/` v1 files; v2 evidence appended in
the same directory. Untouched: server/routes/session, accounts, config,
profile_inventory.py, vpn_registry.py, existing tests, contract, register,
harness. No independent-acceptance claim is made.