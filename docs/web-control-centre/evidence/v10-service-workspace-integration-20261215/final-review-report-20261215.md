# Independent Final-Review Report — LF/CRLF Custody Repair (2026-12-15)

**Verdict: PASS_OWN_CUSTODY_PORTABILITY**

Scope: test-only LF/CRLF custody repair in `tests/test_public_status_style.py` and
`tests/test_management_v10_service_workspace.py` against RAW git index/HEAD blobs and
disk copies. Repo was READ-ONLY throughout; all writes are in this TEMP directory.
This report is ADDITIVE: the prior probe evidence (`FINAL_EVIDENCE.json`,
`probe_evidence.json`, `oracle_probe_evidence.json`) was NOT modified. The earlier
`FAIL_LITERAL_EOL_PORTABILITY` finding against the old single-geometry pins stands as
historical record; this report validates the replacement dual-contract fix.

## 1. Basis of every claim

- All hashes/lengths below were computed programmatically from raw bytes
  (`git cat-file -p` for index/HEAD blobs, direct file reads for disk). No hand-typed
  values. Evidence: `verify_final_evidence.json`, `state_pre.json`, `state_post.json`,
  `runner_evidence.json`, `pytest_raw_stdout.bin` (SHA-256 recorded).
- Native exit codes captured BEFORE any pipeline. UTF-8 decode verified.

## 2. Repo state (unchanged before/after)

- HEAD: `7eb1eadc6a587286d71006159ca22cb26327d64b` — unchanged pre and post.
- Staged population: exactly 17 index entries differing from HEAD
  (`git diff --cached --name-only`), all blob IDs, modes, content SHA-256 and lengths
  identical BEFORE and AFTER (`state_compare.json`: all true).
- Disk hashes identical pre/post:
  - `src/nexus/management/static/style.css`: SHA-256 `19d8ad91910f441fdcc0d825a5d1a16129036aee22c0b200bc166b39b6047ccf`, 19362 B
  - `nexus/management/static/style.css`: byte-identical mirror (same hash)
  - `src/nexus/management/static/app.js`: SHA-256 `b187f341a5c6c846be39f31472428c1d86003c215e42bd2377bcbe39b658c114`, 234197 B
  - `nexus/management/static/app.js`: byte-identical mirror (same hash)
- No source mutation: repo state is identical before and after all probes/tests.

## 3. Full pinmap — derived from RAW binaries vs declared literals (all MATCH)

Every literal in `CUSTODY_LF`, `CUSTODY_CRLF` and `HEAD_CONTRACTS` was independently
re-derived from the actual binaries and compared; 68/68 checks passed, 0 failures.

### LF custody contract (raw index blob `3c9b625c...`, pure LF, 0 CR bytes)
| Field | Derived | Declared | Match |
|---|---|---|---|
| total_len | 19127 | 19127 | ✓ |
| total_sha256 | `891de166a32ac5a8ac2624ac5e448d39cc7a8c6bfd0ad0970bc0b54f81bf2ac4` | same | ✓ |
| prefix_len | 6207 | 6207 | ✓ |
| prefix_sha256 | `ff1a791fad685212915f8e549cbc977a98e45622820fff630a7f48c591007423` | same | ✓ |
| hist_prefix_len | 6205 | 6205 | ✓ |
| hist_prefix_sha256 | `dbf12f486529223245cf81e53995b61ce451a6378ee45b9838485ba8824d4b68` | same | ✓ |
| public_segment_end | 17398 | 17398 | ✓ |
| public_segment_sha256 | `62afb55fc8a0bad276547967cf77dbcbf1b06af44423195727df27a32535b21f` | same | ✓ |
| head_sha256 | `6c549b9252085a52881155268e03216919bcd4b01e8e92c20831e1bbbbf9a9fc` | same | ✓ |
| tail_len | 1729 | 1729 | ✓ |
| tail_sha256 | `d6edb52e2123d060d3e86d4229174a78b93dbf11e1ef78b90a7ac7f9634286d9` | same | ✓ |

### CRLF custody contract (raw disk bytes, pure CRLF, CR count == CRLF count)
| Field | Derived | Declared | Match |
|---|---|---|---|
| total_len | 19362 | 19362 | ✓ |
| total_sha256 | `19d8ad91910f441fdcc0d825a5d1a16129036aee22c0b200bc166b39b6047ccf` | same | ✓ |
| prefix_len | 6289 | 6289 | ✓ |
| prefix_sha256 | `54056d820c79c566de4e5e981d520a6fd7e3b2bcb2a8551b2d917773b8aebe6c` | same | ✓ |
| hist_prefix_len | 6287 | 6287 | ✓ |
| hist_prefix_sha256 | `6df676ba8966764ec82588e2f0976122f58da6c710866f524504269f23c89d53` | same | ✓ |
| public_segment_end | 17616 | 17616 | ✓ |
| public_segment_sha256 | `6a03e5bb9e2382bc2b1303c170e8dd0db83c96c6a213ee8c95aed82c98919241` | same | ✓ |
| head_sha256 | `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` | same | ✓ |
| tail_len | 1746 | 1746 | ✓ |
| tail_sha256 | `241e71b7da8976f241d477bd99a9df3c4a419ea9217ee2244c1675a1b22d5bf5` | same | ✓ |

### HEAD contracts (workspace test)
- LF head: 17398 B, `6c549b92...` — matches raw `HEAD:src/nexus/management/static/style.css` bytes ✓
- CRLF head: 17616 B, `7537bb38...` — matches disk `[:17616]` bytes ✓

### Raw representation proofs (byte-exact, no normalize-to-pass)
- index blob == disk bytes with CRLF→LF, byte-exact ✓
- HEAD blob is an exact prefix of the index blob (17398 of 19127) ✓
- disk `[:17616]` minus CR == HEAD blob ✓
- disk is pure CRLF (every CR pairs with LF); index/HEAD are pure LF (zero CR) ✓

## 4. Oracle behavior on RAW bytes (actual updated test modules loaded)

- `_custody_spec` selects CUSTODY_LF for the raw index blob; `_validate_custody` accepts ✓
- `_custody_spec` selects CUSTODY_CRLF for the raw disk bytes; accepts ✓
- Workspace `_head_contract` selects LF for index bytes, CRLF for disk bytes ✓
- Hash/length checked BEFORE decode in both modules (verified by source inspection and by
  negative cases passing only with raw-byte rejection) ✓
- `_segment` is an exact slice (starts at the mark, excludes the workspace tail) on both
  representations; segment text equal modulo EOL (11183 LF chars vs 11319 CRLF chars) ✓

## 5. Negative cases (all correctly REJECTED)

- Cross-contract, both directions (LF bytes under CRLF contract; CRLF bytes under LF
  contract): CustodyError ✓
- Single-byte mutations at byte 0 of prefix and at segment start in public region, in
  BOTH representations: rejected ✓
- Mixed forms: one LF line inside CRLF file; one CRLF line inside LF file — rejected by
  BOTH `_custody_spec` and workspace `_head_contract` ✓
- Bare CR inside CRLF file: rejected by both oracles ✓
- Wrong-geometry rejection: LF head slice fails CRLF geometry hash and vice versa ✓
- Mode selection rejects bare CR and mixed forms with no fallback to a passing hash
  (no normalize-to-pass path exists in the oracle code) ✓

## 6. Legacy assertions and additive fixtures

- Public status test: 0 removed test functions; exactly 4 added
  (`test_custody_contracts_accept_both_exact_representations`,
  `test_custody_contracts_reject_mixed_and_bare_cr_eol`,
  `test_custody_contracts_reject_single_byte_mutations`,
  `test_custody_contracts_reject_the_other_representation`) ✓
- Workspace test: 0 removed; exactly 1 added (`test_head_custody_accepts_both_exact_representations`) ✓
- 15 public semantic assertions intact; strict `.nx .nx-v10-service-` namespace tail,
  44px control-height checks (`min-height:var(--nx-control)`) and WCAG contrast math
  (`_wcag_contrast` / `_wcag_ratio`) all present and unweakened ✓
- Diff inspection: all removed lines are single-geometry pin literals replaced by
  contract-based lookups; no semantic assertion dropped ✓

## 7. Canonical pytest run (single, independent)

Command: `py -3.12 scripts/safe_pytest.py tests/test_public_status_style.py tests/test_management_v10_service_workspace.py tests/test_management_visual_contract.py -rs`

- Native exit: 0 (captured before pipeline)
- Result line: `52 passed in 0.19s`, 0 failed
- Offline guard: `Offline guard blocked events: []` (empty)
- UTF-8 decode clean; raw stdout preserved at `pytest_raw_stdout.bin`
  (193 B, SHA-256 `e0ed4acb57eeb8404cef2590e64c47855568b37188814860b74aee1be8141063`)
- Packaged imports confirmed: `<repo>/src/nexus` (not root mirror)
- The producer's "52 passed" claim is NOT relied on — this is my own run of the same
  population with the same result.

## 8. Worktree test file hashes (match receipt §11.5 claims)

- `tests/test_public_status_style.py`: `550a7ff9897c8a27baae739c7b3323ec97866e078d9eac58e4cda91b35fb156b` ✓
- `tests/test_management_v10_service_workspace.py`: `ce65361df6f8bf715d81653846b380e8f3256b6511d9b31dde8b714e81223b54` ✓
- Neither test source contains raw CR bytes (LF-only test sources) ✓

## 9. Limitations

- This is text-only/static verification: no DOM engine, no browser, no rendered visual
  acceptance, no Linux runtime qualification, no deployment, no live VPN operation.
- The restaging of the 3 reviewed files remains with the coordinator; nothing here
  authorizes stage/commit/merge.
- Linux/CRLF portability of the actual service on Linux is NOT qualified by this report.

## 10. Verdict

**PASS_OWN_CUSTODY_PORTABILITY** — the dual-custody-contract fix is correct: every
literal matches the raw binaries in both representations, mode selection rejects bare CR
and mixed forms before hashing, all 68 verification checks pass, the canonical run passes
52/52 with the offline guard empty, and repo state is provably unchanged (17 index blobs
and all disk hashes identical before/after).
