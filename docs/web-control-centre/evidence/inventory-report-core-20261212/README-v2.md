# Inventory-report CORE evidence v2 — integrator remediation, 2026-12-12

Supersedes nothing: v1 files (`README.md`, `results.json`) remain intact as
the first-build record. This v2 pair records the four-defect remediation with
explicit native exit codes. Sanitized summaries only; raw pytest captures stay
in the approved OpenCode temp directory (names listed in
`remediation-results-v2.json`), never published.

## Fixes (original owned files only)

1. **Determinate allowlist**: `unsupported_directive` (canonical parser
   fall-through, `profile_inventory.py:333`) added to `DETERMINATE_ROW_REASONS`.
   Unknown-option profiles now retain a determinate `blocked` row instead of
   invalidating the whole scan (§3.3). New pin freezes all 25 determinate
   parser reasons and re-asserts the five-reason indeterminate reject set —
   the reject set is unchanged.
2. **Native glob parity**: `endswith(".ovpn")` replaced with
   `fnmatch(name, "*.ovpn")`, which applies `os.path.normcase` and matches the
   committed `region_dir.glob("*.ovpn")` case semantics exactly (nt
   case-insensitive, POSIX case-sensitive). Verified against the real
   `VPNRegistry` and the native glob itself in a TEST-only parity case with
   `UPPER.OVPN` / `Mixed.OvpN`. Literal `region:stem` identity preserved; no
   production registry construction.
3. **Exit-status honesty**: harness inspected, NOT modified —
   `safe_pytest.py:177/179` returns `pytest.main`'s result verbatim, so red
   runs exit 1. Historical "0" for red phases was a capture gap (exit codes
   never echoed); qualified in the receipt. Remediation runs echo
   `$LASTEXITCODE` explicitly: red 1, green 0, regression 0.
4. **Link-check hardening**: trailing `os.lstat` in `_is_link_path`/`_is_link`
   guarded (FileNotFoundError re-raised for fixed-code mapping; other OSError
   fails closed as link); `bounded_scan` maps a root vanish at the link check
   to `entry_vanished`, never a raw exception. Native caveat recorded with
   probe evidence: on nt the trailing lstat is unreachable (is_junction early
   return swallows vanish), so the raw-exception seam is POSIX-shaped only;
   the deterministic native race pin is green pre/post-fix and the hardening
   is applied for POSIX rather than redesigned around an unreproducible seam.

## Runs (exact)

| Phase | Population | Outcome | Harness exit | Guard |
| --- | --- | --- | --- | --- |
| Remediation red | test_inventory_report (42) | 38 PASS / 4 FAIL | **1** | [] |
| Remediation green | test_inventory_report (42) | 42 PASS | **0** | [] |
| Focused regression | 42 + 86 + 12 = 140 | 140 PASS / 0 skip | **0** | [] |

Population pin: `--collect-only` reports `tests/test_inventory_report.py: 42`.

## Revised custody

| Artifact | SHA256 | Git blob |
| --- | --- | --- |
| both inventory_report mirrors | `ADD4C0D85753FDDCF7FD66CD124DE1C720852D5909AEBA942657433374F4B9B9` | `b35345e26c911167075919ba6ac8959b2581b469` |
| tests/test_inventory_report.py | `414ACE03DD8C8BA59DCC9F873D0664F42B57B08FF9B37D9AE581916887A014E5` | `6c329782e8140c3c416343e94a941150a7818b97` |

Mirror byte-equality re-verified post-edit. Foreign intervening work
(`CURRENT-STATUS.md` modification, account-change-review files) observed and
preserved untouched. No commits/staging/push; no server/routes/session work;
no independent-acceptance claim.