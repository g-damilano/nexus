# Inventory-report CORE evidence — 2026-12-12

Sanitized summaries only. Raw pytest captures remain in the approved OpenCode
temp directory (not published): `inv-report-baseline.txt`,
`inv-report-new1.txt`, `inv-report-new2.txt`, `inv-report-new3.txt`,
`inv-report-candidate.txt`, `inv-report-collect.txt`,
`inv-report-collect2.txt`. No keys, private logs, credentials, live-library
paths or real profile content are published.

## Environment

- Interpreter: CPython 3.12.10 at
  `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
  (satisfies `requires-python >= 3.11`). No `.venv` in this checkout.
- Harness: original canonical `scripts/safe_pytest.py` from the repository,
  invoked with `-B -P`; packaged imports asserted at `<repo>/src/nexus`.
- pytest 9.2.0, pytest-asyncio 1.5.0 (existing unset-loop-scope deprecation
  remains; not introduced by this batch).
- Offline guard preflight (native exit 0): "Guard self-check: asyncio internal
  socketpair allowed; application bind/connect/DNS/process blocked before
  execution". Every run reported `Offline guard blocked events: []`.

## Runs (exact populations, native exits, guard)

| Phase | Population | Outcome | Guard |
| --- | --- | --- | --- |
| Fresh baseline | tests/test_profile_inventory.py (86) + tests/test_vpn_utils.py (12) = 98 | 98 PASS / 0 fail / 0 skip | [] |
| Candidate first | tests/test_inventory_report.py (38) | 29 PASS / 9 FAIL | [] |
| Candidate second | tests/test_inventory_report.py (38) | 37 PASS / 1 FAIL | [] |
| Candidate final | tests/test_inventory_report.py (38) | 38 PASS / 0 fail / 0 skip | [] |
| Focused regression | new 38 + baseline 98 = 136 | 136 PASS / 0 fail / 0 skip | [] |

The 9 first-run failures were test-expectation defects (unchanged rows listed
in `changes`, Windows newline translation in a fixture hash, blocked-row
`reasons` differing fields, a double-scan fixture that deleted its victim
twice, directory read in a side-effect snapshot) plus one real semantics
choice resolved in the module (unchanged ids counted, not listed). The single
second-run failure was a wrong unchanged-count expectation. No production
scanner source, existing test or oracle was modified to pass.

## File identities

| Artifact | SHA256 | Git blob |
| --- | --- | --- |
| src/nexus/management/inventory_report.py | 6909E7F71CA4F7F8EAB8FE62A8E260597ABAB11BC3F1515BBFB7AE19863D8B23 | 11ee135dab7784f85c6801475f932794a91c7044 |
| nexus/management/inventory_report.py (mirror) | identical to source | 11ee135dab7784f85c6801475f932794a91c7044 |
| tests/test_inventory_report.py | 6233BBFD47FC81CE7750B248D57CDAD75122256FB1B14402AF78E06D6C7CAD5F | 4f5406eba4c8ddf7d6dc66d669110851b066ee36 |

Mirror equality: both inventory_report.py copies are byte-identical
(SHA256 `6909E7F7…D8B23`, blob `11ee135dab7784f85c6801475f932794a91c7044`).