# Release wheel member audit receipt (slice-13 preparation, evidence-only) — 2026-12-22

## Scope

- Read-only audit of the built live drill WHEEL's member set against the `pyproject.toml` `[tool.setuptools.package-data]` declarations.
- This is the slice-13 wheel member audit receipt, distinct from the slice-11 on-disk audit receipt. This receipt complements the slice-11 on-disk member audit receipt (docs/web-control-centre/release-member-audit-receipt-20261222.md), which remains the record for the slice-11 audit module and its tests.
- Evidence-only: this receipt records evidence; it does not enable the journey, change production code, or touch the host. Journey flags stay False.
- This is slice-13 preparation: it closes the evidence gap for `scripts/management_bootstrap_journey.py` MISSING_PIECES item (a) `release_build_context_allowlist_audit` as a data point, but that gap stays closed: False until the journey itself is authorized and executed.

## Wheel provenance

- Artifact: `nexus_router-0.1.0-py3-none-any.whl`, SHA-256 `f17e250303e2660aa1db7aec65cde7869add8982cb368083adfa43fc229c3e6d`.
- Built from HEAD `e2969494` via `git archive --format=zip HEAD` + `pip wheel --no-deps` (per the 2026-12-22 live upgrade drill receipt).
- Live on the host at `/opt/nexus/releases/f17e2503.../` (release directory named by the wheel SHA-256).
- Copied read-only to local temp and hash-verified before auditing: actual == expected, MATCH (re-verified in the audit re-run recorded below).

## Method

- Scratch audit code at `C:\Users\giaco\AppData\Local\Temp\opencode\slice13-wheel\wheel_member_audit.py` (temp; not committed), reusing `scripts/management_release_member_audit.py` matching semantics imported read-only unmodified:
  - setuptools glob translation,
  - name-exact VCS metadata exclusion applied for `member_undeclared` only,
  - fail-closed parsing.
- Wheel members under `nexus/` are the packaged tree; `*.dist-info` members are reported but not audited as package members (analogous to the module's treatment of files directly under `package_root`).
- The package-dir prefix is stripped so patterns match relative to the package dir, per module semantics.
- The audit re-run output below is the authoritative source for all counts; the original worker summary prose contained one miscount, corrected in Honest notes.

## Results (audit re-run 2026-12-22, verbatim findings)

- Member count: 123 files (directories excluded).
- Top-level layout: exactly `nexus/` and `nexus_router-0.1.0.dist-info/`.
- `catalog.json` PRESENT at `nexus/providers/catalog.json` — the historical 503 defect class is not present in this wheel.
- `member_undeclared`: none (empty).
- `declared_member_missing`: none.
- `declared_glob_unmatched`: exactly two findings, verbatim:
  - `{"code": "declared_glob_unmatched", "package": "nexus.providers", "path": "*/manifest.json", "matched": []}`
  - `{"code": "declared_glob_unmatched", "package": "nexus.providers", "path": "*/openvpn/*/*.ovpn", "matched": []}`
- `declared_glob_resolved` count: 0.
- Outcome: UNKNOWN / insufficient_context_input — matches the real-HEAD oracle shape (`tests/test_management_release_member_audit.py::test_real_head_packaging_context_no_undeclared_members`); the two unmatched globs are the forward-looking `.ovpn`-license-hold placeholders, identical to the on-disk oracle.

## Declared-pattern accounting (per the re-run output)

- 17 non-glob declared patterns, all resolving to present wheel members (`declared_member_present` count 17): nexus 1 (`nexus_config.sample.json`), nexus.providers 3 (`README.md`, `index.json`, `catalog.json`), nexus.management 13 (`service_assets/*` 6, `static/*` 7). 1 + 3 + 13 = 17.
- 2 globs unmatched (the two `nexus.providers` globs above); 0 globs resolved.

## Honest notes

- (a) The audit worker's original summary prose miscounted the nexus.providers non-glob patterns as 2 (total 16); the actual count is 3 (`README.md`, `index.json`, `catalog.json`), so 1 + 3 + 13 = 17. Corrected here from the re-run output; the re-run output is authoritative.
- (b) `nexus/database/` has `db_handler.py` but no `__init__.py`; it is a data subtree attributed to the nearest ancestor package `nexus`, not an orphan (confirmed: "members with no package owner" is empty).
- (c) The five `nexus_router-0.1.0.dist-info/` members (`METADATA`, `RECORD`, `WHEEL`, `entry_points.txt`, `top_level.txt`) are standard wheel metadata outside the `packages.find` package context.

## Statement

- This receipt records evidence only.
- `scripts/management_bootstrap_journey.py` MISSING_PIECES gap (a) `release_build_context_allowlist_audit` stays closed: False.
- ND-04 journey flags stay False / PENDING_AUTHORIZATION.
- No oracle weakened; no new production behavior; no host contact in this slice (the audit's read-only SSH copy happened earlier; no SSH was performed while writing this receipt).