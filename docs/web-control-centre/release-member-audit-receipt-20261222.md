# Release build-context member audit receipt (Slice 11) - 2026-12-22

## Scope
Bootstrap-journey gap (a) `release_build_context_allowlist_audit`: a pure, oracle-first audit that cross-checks the declared release packaging context (pyproject.toml `[tool.setuptools.package-data]`) against the actual packaged member set on disk. Motivated by the 2026-12-22 live 503 defect class: `src/nexus/providers/catalog.json` existed on disk but was undeclared in package-data, so the wheel shipped without it and the management status route failed at runtime.

## Files
- `scripts/management_release_member_audit.py` (new): contract `nexus.management-release-member-audit/1`. Pure functions only (imports limited to os, re, tomllib); no CLI, subprocess, sockets, docker or build. Finding classes: `declared_member_missing` (CONFLICT), `declared_glob_unmatched` (UNKNOWN), `member_undeclared` (CONFLICT). All authority flags (`build_authorized`, `image_qualified`, `release_authorized`, `wheel_qualified`) are always False on every path. Malformed input fails closed to BLOCKED; unmatched declared globs are UNKNOWN, never OK. Package membership follows setuptools packages.find semantics (`__init__.py` rule; a directory without `__init__.py` is a data subtree). Glob `*` crosses separators; `?` matches one non-separator character; patterns are anchored. Name-exact VCS metadata exclusion: basenames `.gitattributes`/`.gitignore` are skipped in the `member_undeclared` check only (VCS metadata is not a release payload); other dotfiles such as `.env` are still flagged; declared-side checks are unaffected.
- `tests/test_management_release_member_audit.py` (new): 15 oracle-first tests, in-process under the offline guard. Includes synthetic reproduction of the catalog.json defect, declared-but-missing, glob-unmatched UNKNOWN, glob-crosses-separators, fail-closed input handling, narrow-exclusion proof (`.env` flagged while `.gitattributes` excluded), and a real-HEAD-context oracle.

## Real-HEAD audit result (pinned, not weakened)
Outcome UNKNOWN / `insufficient_context_input`; zero `member_undeclared` and zero `declared_member_missing` findings. Exactly two findings remain: `declared_glob_unmatched` for `*/manifest.json` and `*/openvpn/*/*.ovpn` under `nexus.providers` - forward-looking declarations for provider content that legitimately does not exist yet (no .ovpn bytes ship under the distribution-terms hold). Domains: declared_members_present=OK, declared_globs_resolved=UNKNOWN, on_disk_members_declared=OK.

## Test evidence
- New file: `15 passed` with `Offline guard blocked events: []`.
- Regression (`test_management_release_context_audit.py`, `test_management_bootstrap_journey.py`, `test_management_packaging.py`): `64 passed` with `Offline guard blocked events: []`.
- Independent validation (strata-validator, 7/7 PASS): both runs reproduced; scope containment (only the two new files plus the known dirt baseline); zero forbidden imports; HEAD intact pre-commit (`b46eb20b81e46ea0abda9b8fbbb9ea29029b0ece`); CURRENT-STATUS untouched by the slice; frozen files unmodified.

## Authority and holds
This audit grants NO build, image, release or wheel authority (all flags hard-False). It does not qualify a wheel, an image or a release. The bootstrap-journey module's fixed-data `closed: False` flag for gap (a) is deliberately untouched: journey closure qualification is a separate decision, not implied by this receipt. Distribution-terms holds, live-upgrade qualification (`upgrades_qualified: false`), and all other recorded holds are unchanged.

## Verification
Receipt and status entry committed on `feature/web-control-centre-v01` with exact-path staging; post-commit `git show --stat` must list exactly these four paths: the audit module, its test file, this receipt, and `docs/web-control-centre/CURRENT-STATUS.md`.
