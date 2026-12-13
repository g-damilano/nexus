# Inventory-report CORE — independent focused review + replay, 2026-12-12

**Status label: UNCOMMITTED VALIDATION ONLY.** This is a working-tree replay at
HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` with untracked candidate files
in place. It is NOT an exact-commit replay (the candidate is uncommitted), and
it is NOT product acceptance. No staging/commit/push/merge, no live/network/
browser/credential action. Only two NEW artifacts were written by this review
(this receipt + `docs/web-control-centre/evidence/inventory-report-core-independent-20261212/`);
no existing file, test, harness or contract was modified.

## 1. Pre-state verification (exact)

- HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` confirmed before any run.
- `git status --porcelain` pre-run: modified tracked
  `docs/web-control-centre/CURRENT-STATUS.md` (foreign, untouched), untracked
  account-change-review files (foreign, untouched), untracked contract
  `inventory-change-report-contract-20261212.md` (v3.1), untracked producer
  receipt + `evidence/inventory-report-core-20261212/`, untracked candidate
  `src/nexus/management/inventory_report.py`, `nexus/management/inventory_report.py`,
  `tests/test_inventory_report.py`.
- Custody hashes pre-run match the v2 remediation receipt exactly:
  - both mirrors `ADD4C0D85753FDDCF7FD66CD124DE1C720852D5909AEBA942657433374F4B9B9`,
    git blob `b35345e26c911167075919ba6ac8959b2581b469` (byte-identical pair);
  - test file `414ACE03DD8C8BA59DCC9F873D0664F42B57B08FF9B37D9AE581916887A014E5`,
    git blob `6c329782e8140c3c416343e94a941150a7818b97`.
- `profile_inventory.py`, `vpn_registry.py`, `server.py` and all existing
  tests: clean in `git status` (no worktree drift from committed blobs).

## 2. Static core review against the contract core subset

Independent read of the full new module (600 lines) and test file (42 tests)
against contract v3.1 core sections (§3–§5, §8.1 item 1). Findings:

**Confirmed against committed sources:**

- `unsupported_directive` determinate: confirmed at committed blob line 333
  (`profile_inventory.py:333` in `fa80de9c`). Held-out source-scan test proves
  `DETERMINATE_ROW_REASONS ∪ SCAN_REJECT_ROW_REASONS` exactly partitions the
  committed parser vocabulary (29 `_Blocked` reasons + `inspect` conversions
  `profile_missing`/`profile_unreadable` = 31 total; 26 determinate + 5
  reject, zero overlap, zero unclassified).
- Five indeterminate reject codes exact (`inventory_report.py:63–69`);
  `dependency_missing` determinate (`:82`); unknown reason → whole-scan reject
  (`:301–302`); `endpoint_missing` (parser line 112) is correctly absent — it
  arises only from `snapshot(previous=...)`, never from `inspect`.
- Native glob parity: walk uses `fnmatch(name, "*.ovpn")` (`:384`), which
  applies `os.path.normcase` like committed `region_dir.glob("*.ovpn")`
  (`vpn_registry.py:174`). ID rule `f"{region}:{stem}"` and hostname
  `stem.replace("-", ".")` match `vpn_registry.py:175/180` literally.
- Nonenumerating adapter: `InventoryRootAdapter` exposes only `regions_dir`
  (`__slots__`, `:139`); module contains no `VPNRegistry(` construction
  (held-out assertion); `inspect` is the only content reader (§4.3 seam).
- Caps: all entries counted during scandir before any sort/read (`:352–408`);
  caps inclusive, first overflow → `scan_incomplete_cap_reached` with no
  partial rows (`:410–411`). Ignored files, empty region dirs and stray files
  counted (held-out exact-cap test: 5 entries exact → complete; 6 → overflow).
- Empty vs missing: empty root → complete, 0 rows, capture succeeds; missing
  root → `regions_dir_missing`, capture/report raise fixed
  `ControlError(409, inventory_scan_incomplete)` — never an empty diff
  (held-out: baseline over a root that later vanishes raises, baseline
  preserved).
- Policy gate: scanner-constant pair + mode + byte limit only
  (`:174–177`, `:576–578`), never per-row derived policy; tampered constant,
  mismatched mode and mismatched limit each raise fixed
  `inventory_scan_policy_changed` (held-out confirms all three, plus the
  credential-toggle-is-a-diff case).
- Precedence §3.4: hash → status → dependencies → reasons/credential; every
  differing field sorted into `changed_fields`; same-hash status+dependency
  combined case classified `changed_status` with `dependencies`+`reasons`+
  `status` listed (held-out reproduces independently). Set equality, not
  counts. `checked_at`/`evidence_sha256` excluded.
- Reason-only change (held-out, tampered baseline row): `changed_reasons`,
  sole field listed.
- Zero side effects: bytes + mtime snapshot around capture/report/scan
  (held-out re-verification); frozen dataclasses; report never advances the
  baseline.
- Root race: vanish between first `lstat` and link check → fixed
  `entry_vanished`, never a raw exception (`:327–334`); inner-region vanish →
  `entry_vanished` (`:396–399`, held-out). Trailing `lstat` in
  `_is_link`/`_is_link_path` guarded (`:262–265`, `:594–597`).
- Privacy: fixed reason codes only; no paths/contents/exception text in
  module error surfaces; baseline rows carry only ids/relative dep paths.

**Documentation nits (non-material, recorded not fixed):**

1. Producer receipt (Defect 1 and evidence README-v2) says the pin freezes
   "all 25 determinate parser reasons"; the actual frozen sets contain 26
   entries (both `DETERMINATE_ROW_REASONS` and the test's
   `KNOWN_DETERMINATE_PARSER_REASONS`). Miscount only; the coverage claim is
   correct and independently proven by the held-out partition test.
2. Dead branch: a region-only field difference would classify as
   `changed_reasons` (`_classify` else-arm, `:506`) rather than having no
   primary class. Unreachable in practice because `endpoint_id` embeds the
   literal region, so an ID match implies an identical region. Contract §3.4
   acknowledges region-only diffs imply missing+added. No behavioral risk.

## 3. Independent replay (canonical harness, unchanged)

Interpreter: CPython 3.12.10 (system `python`, `>=3.11`). Harness
`scripts/safe_pytest.py` UNMODIFIED, invoked `-B -P`. Guard preflight
`--check-guard`: exit 0, "asyncio internal socketpair allowed; application
bind/connect/DNS/process blocked before execution".

| Phase | Population | Outcome | Exit | Guard |
| --- | --- | --- | --- | --- |
| Population pin `--collect-only` | inventory_report + profile_inventory + vpn_utils | `test_inventory_report.py: 42`, `test_profile_inventory.py: 86`, `test_vpn_utils.py: 12` | 0 | — |
| Focused regression | 42 + 86 + 12 = 140 | 140 PASS / 0 fail / 0 skip | **0** | `[]` |
| Held-out discriminating suite (temp dir, outside repo) | 15 new tests | 15 PASS | **0** | `[]` |

Packaged imports `<repo>/src/nexus` confirmed in every run (harness
ImportCheck). Pre-existing pytest-asyncio unset-loop-scope deprecation
warning observed (pre-existing, unchanged). Raw captures in the approved
OpenCode temp: `inv-indep-collect.txt`, `inv-indep-regression.txt`,
`inv-indep-holdout-run2.txt` (first holdout attempt `inv-indep-holdout-run.txt`
had 2 failures that were **held-out test authoring defects** — a relative
source path resolved against the harness's isolated cwd, and a missing content
rewrite in the credential-toggle test; both fixed in the temp file, never in
repo source; recorded here rather than hidden).

**Held-out suite coverage (15 tests, temp dir only):** parser-reason
partition/coverage pin; `unsupported_directive` determinate via real parse;
glob parity extended to dot-prefixed, bracket-containing and
directory-named `.ovpn` entries vs registry vs native glob; entries/endpoint
caps exact-vs-overflow with ignored entries counted; empty-vs-missing root;
incomplete-scan diff rejection preserving baseline; policy-gate tampered
constant + limit boundary; credential toggle as diff not policy mismatch;
reason-only precedence; same-hash status+dependency combined case; root
vanish at link-check seam → fixed code; inner-region vanish; no
`VPNRegistry(` construction + adapter surface; zero side effects bytes+mtime
and id-only row content.

## 4. Native race qualification (producer caveat re-verified)

The producer's Defect-4 caveat is accurate for this host: on nt,
`Path.is_junction()`/`is_symlink()` swallow `OSError` internally, so the
trailing `os.lstat` in `_is_link`/`_is_link_path` is unreachable natively and
the raw-exception seam is not reproducible on Windows. The producer's native
race pin (scandir FileNotFoundError after the first real lstat) exercises the
natively reachable seam; my held-out suite additionally forces the link-check
seam itself (`Path.is_junction` raising `FileNotFoundError`) and confirms
`bounded_scan` maps it to fixed `entry_vanished` with no raw exception
escape — this is a **portable synthetic** discrimination of the POSIX-shaped
hardening, not a native race reproduction. Both are recorded separately;
neither is claimed as a live-host race proof.

## 5. Historical exit honesty

Per the producer receipt's own correction, the first-build red-phase exits
(Candidate first/second) were a **capture gap** — never measured. This review
does not reproduce them (reproduction would require altering source, which is
out of scope) and invents no historic values. The remediation-phase exits
(red 1 / green 0 / regression 0) remain producer-recorded claims; my
independent observations cover only the green phases above (all exit 0,
guard `[]`), which match the producer's final claims exactly.

## 6. Post-state verification (exact)

- HEAD unchanged `e4a4843e93d16652d09dbe288951b9ab9ddf3e05`;
  `git status --porcelain` post-run identical to pre-run except the two NEW
  artifacts of this review (this file + evidence dir).
- All three custody hashes re-verified post-run, unchanged and
  mirror-equal (`ADD4C0D8…` pair; `414ACE03…` test).
- Harness, contract, producer receipt, existing tests, server/accounts/config/
  scanner/registry sources: untouched.

One observation: the harness reported "isolated tempdir cleanup incomplete
(PermissionError)" on the second holdout run. This is the harness's
best-effort cleanup note (`safe_pytest.py:57–64`), which by design never
affects the exit code; the pytest result (0, guard `[]`) is authoritative.
No repo state was affected.

## 7. Core limitations (remaining, not defects)

- Core-only slice: no HTTP routes, no session-digest slot store/capacity 8,
  no purge hooks, no expected-id CAS, no saved-impact (§7), no response schema
  with truncation flags. Those are next-batch obligations per the producer
  receipt; this review does not treat them as missing.
- Walk/registry parity proven on synthetic libraries only (contract §8.2);
  no live-host parity claim.
- Purge-hook coverage obligation remains future (no store yet).
- Adapter coupling is an implicit `__init__` contract; pinned by tests only.
- Per-file consistency only (`per_file_only`); no cross-file/external-writer
  detection claims (§4.4).

## 8. Verdict

No material defect found in the core subset. Custody hashes, mirror equality,
HEAD, imports and populations all verified; the 140-test focused regression
reproduces green (exit 0, guard `[]`) on the unchanged canonical harness with
the supported interpreter, and 15 additional held-out discriminating tests
pass independently. The two documentation nits (§2) and the dead-branch
observation are recorded for the integrator; nothing here constitutes product
acceptance, and no commit/merge/live authority is implied.
