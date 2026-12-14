# Independent review — read-only Linux coexistence preflight collector slice

Review ID: NEXUS-OC-INDEPENDENT-TOPOLOGY-COLLECTOR-20261214
Role: independent reviewer (same configured local environment; no human/model diversity claim)
Scope: source-only functional review + focused validation of the untracked slice artifacts.
Date: 2026-12-14

## Verdict

**PASS_SCOPED_SOURCE_ONLY**, with two MEDIUM actionable findings (F-1, F-2) that must be resolved by the producer **before any wiring into a status endpoint, installer, engine or defaults**, and four LOW findings for hardening/documentation. No source edits were made by this review; the canonical evaluator and its test population are byte-unchanged.

Scope ceiling of this verdict:

- Source-only qualification of `scripts/management_topology_collector.py` + `tests/test_management_topology_collector.py` at the stated HEAD.
- **Not** a claim of live-host inspection, clean-host interoperability (H01/H12/ND-08), readiness/launch/migration/routing authority, DNS/firewall/Pi-hole/other-VPN qualification, or deployment qualification. Actual host inspection remains a separately authorized obligation.
- The seven evaluator domains the collector does not observe (interfaces/tunnels, dns_topology, dns_ownership, firewall_backends, docker_presence, vpn_workloads, planned_docker_subnet-on-DIRECT-SERVER) remain UNKNOWN by design; this review confirms no invented presence and no empty-list success for those domains.

## 1. Identity and custody verification (all confirmed)

| Item | Expected | Observed |
| --- | --- | --- |
| HEAD | `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320` | `git rev-parse HEAD` = `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320`; parent `cb701560` ("feat(provider): classify sample rejection outcomes") |
| `scripts/management_topology_collector.py` SHA-256 | `ED62EB8B…4E308` (receipt `file-hashes.txt`) | matches verbatim |
| `tests/test_management_topology_collector.py` SHA-256 | `49A8936E…B3F9D` | matches verbatim |
| `scripts/management_topology_preflight.py` SHA-256 | `4B63F535…435` | matches; `git diff --stat HEAD` and `git status --porcelain` empty for both canonical files → **byte-unchanged** |
| `tests/test_management_topology_preflight.py` SHA-256 | `8A1CDF8A…8CAD9` | matches; byte-unchanged |
| Evidence custody path | `docs/web-control-centre/topology-collector-20261214/` (NOT under `docs/web-control-centre/evidence/`) | directory contains exactly `batch-campaign.log` (2323 B) and `file-hashes.txt` (1051 B); receipt's own index matches this path. Path difference from the `evidence/` convention is noted (F-6), not a custody violation within this slice. |
| Pre-existing untracked artifacts | native-replace-*, option-b `probe-debug.js` preserved | `git status --porcelain` identical before and after this review; no new repo writes by this review (probe script lives in the approved temp dir) |

## 2. Replay of the producer campaign (exact command, canonical guard)

Command (verbatim from the receipt, run from repo root):

```
python.exe scripts\safe_pytest.py tests\test_management_topology_collector.py tests\test_management_topology_preflight.py -q --tb=line -o addopts=
```

Interpreter: Python 3.12.10 (`C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`, the machine default and the interpreter recorded in the receipt).

Result: **110 passed in 0.35s**, `Offline guard blocked events: []`, native exit 0, `Packaged imports: <repo>/src/nexus; offline guard active`. Producer recorded 0.32s; identical counts, timing variance only.

Node-split verification (collect-only runs under the same guard):

- `tests/test_management_topology_collector.py`: **33 collected** (33 test functions; no parametrization) — matches the receipt's "33 collector tests".
- `tests/test_management_topology_preflight.py`: **77 collected** (24 test functions, several parametrized) — matches the receipt; all 77 evaluator nodes pass in the combined run, confirming the unchanged population still passes verbatim.
- RED-iteration claims (3 failures: UDP `startswith("udp")` defect + fixture byte-budget defect) are consistent with the source: the shipped code uses the fixed `relative.rpartition("/")[2].startswith("udp")` detection, and the row-limit fixture in the test file is 14 bytes/row with an explicit budget assertion (`len(row) * (MAX_ROWS + 1) <= MAX_SOCKET_BYTES`). The RED log itself is not independently re-derivable (first-run state not preserved), but the GREEN replay is exact and the named defects are visible as fixed in current source.

## 3. Static functional review (real adapter, not test plumbing)

- **Imports**: collector imports only `json`, `sys`, `pathlib` and the canonical evaluator. No `os`, `subprocess`, `socket`, no `/proc/<pid>/cmdline|environ|fd` access anywhere (grep-confirmed; those strings appear only in docstring prohibitions and in a test's intentional exception-text fixture).
- **Read surface**: `ProcReader.read_bounded` accepts only the fixed declared relative paths (`net/tcp`, `net/tcp6`, `net/udp`, `net/udp6`, `net/route`, `net/ipv6_route`, `1/comm`); anything else raises `source_not_declared` before any filesystem access. The production CLI exposes no path argument; the injectable root exists solely for owned fake trees.
- **CLI gates**: no-args/`--help` print fixed usage and read nothing; any invocation without `--collect` reads nothing; unknown tokens → fixed `unsupported_argument`; platform gate (`sys.platform` startswith `linux`) and profile/invocation gate (`DIRECT-SERVER|direct`, `LOCAL-DOCKER|local`; `ssh` rejected although the evaluator's `PAIRS` admits it) both run before reader construction. Verified by probe D3/D4 (win32 host: rejection without reader use) and by the producer's throwing-`ProcReader` tests.
- **Kernel layout fidelity** (checked against the cited Linux v6.6 sources): `net/route` 11 tab-separated fields with Mask at index 7 and `Iface` SEQ_START_TOKEN header; `net/ipv6_route` 10 fields, flags index 8, ifname index 9, no header; socket files with `local_address` header token and `st == 0A` LISTEN filter for TCP, every row counted for UDP. Fixture rows in the tests mirror these layouts. Parsing indices are correct.
- **Evaluator passthrough**: conflict codes emitted by the collector path are a subset of the evaluator's fixed `DIAGNOSTICS` vocabulary (probe D1); the unattributed management-port owner keeps the canonical conflict name `management_port_occupied_by_other_listener` with `process: None` and the fixed note `management_port_owner_unattributed` — no synthetic owner, no identity claim, no move/retire authorization (probes D1/D5).
- **Privacy**: probe D1 with secret-like fixture values (interface name `SECRETIF-eth0`, comm `SECRETINIT`, inode-like `123456`, repo path) found **no leaks** in the JSON report; authority flags hardwired `false` in both the collected report and `_reject`; `domain_provenance` carries fixed source labels and fixed codes only.
- **Bounds**: 64 KiB per socket/route file, 256 B for `1/comm`, 4096 rows; oversize/row-limit/truncated (missing final newline)/malformed/unstable all map to fixed codes with per-domain UNKNOWN. Confirmed by producer tests and probes (oversize, row-limit, racy, missing-file paths).

## 4. Independent bounded probes (fake proc trees only; never real `/proc`, no real CLI collect)

Probe script: `C:\Users\giaco\AppData\Local\Temp\opencode\topology-collector-independent-probe-20261214.py` (outside the repo; no repo writes). 18 probes, one batch:

| Probe | Observation | Judgment |
| --- | --- | --- |
| A1 zero-byte socket files (all four) | `listening_ports` = **OK with empty list** | Degenerate, non-kernel source (kernel always emits the header row) accepted as "no listeners" — **F-1** |
| A2 zero-byte `net/route` + zero-byte `net/ipv6_route` | collector OK `routes=[]`; evaluator → `default_route` **UNKNOWN** | Evaluator's empty-list→UNKNOWN mitigates; no false grant |
| A3 empty (readable) `net/ipv6_route` + valid IPv4 default | **OK from IPv4 alone** (`routes=[{eth0}]`) | Mandatory gate fails only on unavailable/unstable/oversize/malformed, not on empty content — **F-2** |
| A4 missing `net/ipv6_route` + valid IPv4 default | UNKNOWN `source_unavailable` | Fail-closed as documented |
| B1 TCP state field `0000000A` (8 hex digits) | accepted as LISTEN | State width unchecked (kernel emits 2 digits) — **F-4** |
| B2 port field `00050` (5 hex digits) | accepted as port 80 | Port width unchecked (kernel emits 4 digits) — **F-4** |
| B3 socket row with only the 4 consumed fields | accepted | Positional parse tolerates non-kernel short rows — **F-4** |
| B4 `net/route` row with exactly 8 fields | accepted as default route | Kernel emits 11 fields; short row tolerated — **F-4** |
| B5 interface literally named `Iface` carrying a default row | row dropped as header token | Theoretical collision; `Iface` is a legal interface name — **F-4** |
| B6 ipv6 row with 11 fields | accepted | Extra trailing fields tolerated — **F-4** |
| B7 `1/comm` = `" systemd\n"` (padded) | `present: True` | `strip()` accepts non-kernel padding — **F-4** |
| C1 racy `net/ipv6_route` (two differing reads) | UNKNOWN `source_unstable` | Mandatory gate holds under race |
| C2 missing `net/udp6` | UNKNOWN `source_unavailable` | All four socket files required; no partial-domain success |
| D1 full CONFLICT report shape | `outcome=CONFLICT`; `unknown_domains=[]` while `domains` shows **6 UNKNOWN** entries; `observed_domains` = 3 observed; conflicts ⊆ DIAGNOSTICS; privacy leaks = none; all authority flags false | Report-shape footgun — **F-3** |
| D2 `_reject` shape | `collected=False`, all six authority flags false, 6 unobserved domains listed | No inspection, no host data, no authority |
| D3 CLI non-reading paths | `main([])` → 0 + usage; `main(["--collect","--bogus"])` → 0 + `unsupported_argument` JSON | No `ProcReader` constructed on these paths |
| D4 platform gate | win32 → `non_linux_platform_unsupported`, `collected=False`, exploding reader never invoked | Gate precedes any read |
| D5 canonical conflict naming | `management_port_occupied_by_other_listener` + fixed diagnostic; no synthetic owner | Evaluator semantics preserved |

## 5. Findings

**F-1 (MEDIUM, actionable — must fix before wiring).** Zero-byte socket files yield `listening_ports` OK with an empty list (probe A1). The kernel always emits the `local_address` header row for `net/tcp`/`net/tcp6` and the UDP variants, so a zero-byte socket file is a degenerate/fabricated source, yet it is treated as "no listeners" instead of malformed/UNKNOWN. This contradicts the slice's own posture ("unavailable … never empty OK", reflected in the producer's test name `test_unavailable_socket_file_is_unknown_not_empty_ok`) and is the one domain where the evaluator provides no backstop (an empty list is a valid observation for `listening_ports`, unlike `default_route`). Unreachable on a real Linux host, but the fix is cheap: treat zero-byte socket/route files as `source_malformed` (or document the acceptance explicitly) and add a test. Not a REJECT trigger for source-only scope because no real-host path reaches it and the evaluator remains authoritative; it becomes blocking the moment the collector is wired.

**F-2 (MEDIUM, actionable — resolve or document before wiring).** The "IPv6 mandatory gate" fails only on unavailable/unstable/oversize/malformed sources; an **empty but readable** `net/ipv6_route` silently grants the domain from the IPv4 default alone (probe A3). The docstring claim "an IPv4-only fact can never silently grant the domain" is therefore overstated for the empty-file case. An empty `ipv6_route` is plausible on a real host (IPv6 enabled with no FIB entries), where "no IPv6 default" is arguably a valid observation — but then the docstring/receipt should say so, or the collector should treat zero-byte IPv6 route files as malformed. Producer decision required; either resolution is acceptable, the current docstring is not.

**F-3 (LOW).** On a CONFLICT outcome the report carries `unknown_domains: []` (the evaluator omits the key on CONFLICT; the collector defaults it) while `domains` shows 6 UNKNOWN entries (probe D1). A consumer reading only `unknown_domains` could conclude nothing is unknown. The domains map and `unobserved_domains` remain honest, so this is not false all-known data, but the receipt's CLI-contract line ("unknown/observed/unobserved domain lists") should either note that `unknown_domains` is populated only on `insufficient_observation`, or the collector should derive it from `domains` on CONFLICT. Collector-side fix only; evaluator stays frozen.

**F-4 (LOW).** Field-width and row-shape leniency: TCP state and port hex widths unchecked (B1/B2), minimum field counts accept non-kernel short rows (B3/B4/B6), `1/comm` padding stripped (B7), and a default route on an interface literally named `Iface` is dropped as the header token (B5). All are fail-open only for inputs the real kernel never emits; none misrepresents real-host facts. Optional hardening (strict widths, header-token position bound to row 0, exact comm equality without strip) if the producer wants defense-in-depth; not blocking.

**F-5 (LOW).** `_emit` always returns exit 0, including BLOCKED/CONFLICT/UNKNOWN reports (codified by the producer's own tests). The packet specifies no exit contract, so this is not a defect, but "exit 0 = report emitted, not preflight passed" should be documented in the receipt, or automation consumers will misread exit status. Differentiated exit codes are an alternative if a contract is later specified.

**F-6 (INFO).** Slice evidence lives at `docs/web-control-centre/topology-collector-20261214/`, not under the `docs/web-control-centre/evidence/` convention used by neighbouring slices. The receipt's own index is consistent with this path, so there is no internal custody break; noted for the coordinator's documentation-index coherence only.

**Non-findings confirmed:** cross-file reads are per-file double-read stability checks, not atomic snapshots across files — the receipt does not claim atomicity, and mixed-snapshot risk is inherent to procfs; no overclaim detected. `1/comm` UnicodeDecodeError collapses to fixed `source_malformed`/UNKNOWN per domain (no whole-collect abort, no `collection_failed` conflation); malformed init content yields `present: False` only for genuinely different readable comm, and `systemd_required_but_absent` is a fixed canonical conflict, not an identity guess.

## 6. Evidence of this review

- Replay output: `110 passed in 0.35s`, guard `[]`, exit 0 (command and interpreter as in §2).
- Hash verification: §1 table, verbatim SHA-256 from `Get-FileHash`.
- Probe batch: 18 probes as tabulated in §4; script preserved at the approved temp path (no repo writes).
- Static checks: grep over collector/test imports and forbidden-surface strings (§3).
- This review wrote exactly one repository file: `docs/web-control-centre/topology-collector-independent-20261214.md`. Pre-existing untracked artifacts untouched; nothing staged, committed, merged or pushed.

## 7. Holds preserved

- G00 native-method authority, G17 integrated replay and the integrated product/UX gates remain HOLD; this slice claims none of them.
- No H01/H12/ND-08 closure, no clean-host or complete-interoperability claim, no readiness/launch/migration/routing authority.
- Actual-host inspection, deployment, and any wiring of the collector into the status endpoint/installer/engine remain separately authorized obligations.
- The evaluator's 77-case population passes verbatim at this HEAD; it stays byte-unchanged.

---

# Delta review (second pass, 2026-12-14) — corrected source under coordinator STOP directive

This section **supersedes the §Verdict above for the corrected artifacts only**. The original PASS_SCOPED_SOURCE_ONLY applied to the first-pass hashes; the producer has since delivered corrected source and tests, and this delta reviews those corrected files. Scope ceiling is unchanged: source-only, no live-host inspection, no deployment, no authority grants.

## D1. Identity and custody of the corrected artifacts

| Item | Observed |
| --- | --- |
| HEAD | `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320` (unchanged; parent `cb701560`) |
| `scripts/management_topology_collector.py` SHA-256 | `095B393A0E4CC9382BBBDC842D0CECD918F9B11DA66B4F8942A65E7151140A4D` (518 lines) — **new hash; differs from the receipt's `file-hashes.txt` entry** |
| `tests/test_management_topology_collector.py` SHA-256 | `B790D6E9A88B62242136A2AD4EECCFBA861C83F5CBE0C0796424851E031CAE6F` (877 lines) — **new hash; differs from the receipt** |
| Evaluator pair | `scripts/management_topology_preflight.py` `4B63F535…435` and `tests/test_management_topology_preflight.py` `8A1CDF8A…CAD9` — hashes verbatim-identical to §1; `git diff --stat HEAD` empty for both → **evaluator and its 77-node population remain byte-unchanged and preserved** |
| Repo state | `git status --porcelain` identical to §1 apart from this file; both slice files remain untracked; pre-existing native-replace-*/option-b artifacts untouched; nothing staged, committed, merged or pushed |

**Custody drift to note:** the producer receipt `docs/web-control-centre/topology-collector-receipt-20261214.md` + `topology-collector-20261214/file-hashes.txt` still record the **first-pass** hashes. The corrected artifacts no longer match the receipt, and the receipt's replay result (110 passed) was produced against the old bytes. The receipt must be re-issued with new hashes and a fresh campaign replay once the producer freezes the real format (see D5). The previously replayed 110-pass result is **not** evidence for these corrected hashes; no full 134-node replay was run in this delta, per the coordinator's STOP directive.

## D2. Corrected read of first-pass findings F-1…F-5

Corrected read performed against the current source; the following are addressed in the corrected code and are **not** claimed to remain open as-is:

- **F-1 (empty socket file):** fixed — zero-byte socket file now raises `source_malformed` (collector lines 279, 288, 290); empty `net/route` likewise malformed (line 317). Probe A1's degenerate OK-with-empty-list path no longer exists in this shape.
- **F-2 (empty readable IPv6 table):** resolved by decision, not by failure — docstring (lines 24–27, 356–358, 393–395) now states an empty readable `ipv6_route` is a valid observation of no IPv6 routes, and the mandatory-gate wording was narrowed accordingly. The overclaim is corrected.
- **F-3 (`unknown_domains` on CONFLICT):** fixed — derived from the per-domain statuses on every outcome including CONFLICT (lines 504–507, 519); evaluator untouched.
- **F-4 (field widths / header token):** addressed — strict fixed-width hex regexes, exact header-label list validated at row 0 only (lines 321–323), exact field counts (lines 326–327, 363–364), `1/comm` exact equality without strip (lines 427–429).
- **F-5 (exit contract):** documented — fixed `EXIT_CODES` map CONFLICT 1 / BLOCKED 2 / UNKNOWN 3 / PASS_SCOPED 0 (lines 148–152, 592). F-6 (evidence path) is a documentation-index coherence note only; unchanged.

**However, the corrections introduced a new blocking regression that blocks admission: the corrected parsers demand a kernel row format that the real Linux kernel never emits.** This is the ground of the delta verdict.

## D3. Exact static defect (REJECT ground)

**Defect: the corrected route parsers validate against a fabricated kernel format; every real `/proc/net/route` and `/proc/net/ipv6_route` data row is rejected as `source_malformed`, so `default_route` is permanently UNKNOWN on any real Linux host.**

1. **Uppercase-only, fixed-width hex regexes** (collector lines 122–125): `_HEX2/_HEX4/_HEX8/_HEX32` are `[0-9A-F]` — uppercase only. The comment at lines 119–121 claims "the kernel prints uppercase %X fields only"; that is **false for `ipv6_route`**, which prints lowercase (`%pi6` and `%08x`, see D4).

2. **IPv4 `net/route` validation (lines 331–340):** the parser demands `_HEX8` (`[0-9A-F]{8}`) for Fields[3..6] and [8..10] — Flags, RefCnt, Use, Metric, MTU, Window, IRTT — while the kernel emits Flags as `%04X` (**4 hex digits**, e.g. `0003`) and RefCnt/Use/Metric/MTU/Window/IRTT as **decimal `%d`/`%u`** (unpadded, e.g. `0`, `100`). Only Dest/Gateway/Mask (`%08X`) match `_HEX8`. A real row therefore fails at line 333 (`_hex(_HEX8, fields[3])`, 4-char Flags) → `source_malformed` → domain UNKNOWN, unconditionally, on every real host. The line-341 32-bit range check is unreachable for real rows.

3. **IPv6 `net/ipv6_route` validation (lines 365–377):** dst/gw demand `_HEX32` **uppercase**; the kernel prints them via `%pi6`, which expands to **contiguous lowercase** 32-hex (`ip6_string` uses `hex_byte_pack` → `hex_asc_lo`, vsprintf.c lines 1441–1455, 1419–1427; dispatch comment lines 2434–2443: `%pi6` → `000102...0f`, lowercase). metric/refcnt/use/flags demand `_HEX8` uppercase; the kernel prints `" %08x %08x %08x %08x %8s\n"` — **lowercase**. Every real IPv6 row fails at line 365 (lowercase dst) or line 374–377 (lowercase metric/flags) → `source_malformed`.

Net effect: both route families are syntactically validated against a shape no kernel produces. The strictness introduced to fix F-4 was applied to the wrong grammar — width/case enforcement is correct in spirit but the enforced grammar is fabricated, so the fail-closed direction now masks the defect as permanent UNKNOWN instead of admitting real rows.

## D4. The two real kernel shapes (provenance: retained public Linux v6.6 sources)

**Shape 1 — IPv4 `/proc/net/route`** (`net/ipv4/fib_trie.c`, `fib_route_seq_show`; retained excerpt `tool_274460d6d001aSpWdngpYAabNi`, lines 2967–3027):

- Header (lines 2976–2978): `Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT` (`%-127s`).
- Data row (lines 3005–3015): `"%s\t%08X\t%08X\t%04X\t%d\t%u\t%d\t%08X\t%d\t%u\t%u"` with Iface = dev name or `"*"` (lines 3008, 3017–3021), `seq_setwidth(seq, 127)` + `seq_pad(seq, '\n')` (lines 2996, 3023).
- Real default-route row, exactly: `eth0\t00000000\t00000000\t0003\t0\t0\t100\t00000000\t0\t0\t0` (Flags `0003` = `%04X`; Metric `100` decimal unpadded; six decimal columns unpadded).

**Shape 2 — IPv6 `/proc/net/ipv6_route`** (`net/ipv6/ip6_fib.c`, `ipv6_route_native_seq_show`; retained excerpt `tool_27446de9d001bgRQ5oXishKG15`, lines 2528–2559):

- dst/plen: `"%pi6 %02x "` (line 2539); src: `"%pi6 %02x "` under `CONFIG_IPV6_SUBTREES` (line 2542), else literal `"00000000000000000000000000000000 00 "` (line 2544).
- Gateway: `"%pi6"` (line 2548) or literal 32 zeros (line 2550); then `" %08x %08x %08x %08x %8s\n"` — metric, refcnt, 0, flags, ifname (lines 2554–2556).
- `%pi6` expands lowercase contiguous (vsprintf.c, retained excerpt `tool_2744923f4001rRf8amb2fGbWfG`: `ip6_string` lines 1441–1455 via `hex_byte_pack`/`hex_asc_lo` lines 1419–1427; `case 'i'` dispatch lines 2434–2443).
- Real default row, exactly: `00000000000000000000000000000000 00 00000000000000000000000000000000 00 fe800000000000000000000000000001 00000300 00000001 00000000 00000103     eth0` (lowercase, contiguous `%pi6`, lowercase `%08x` tail, `%8s` ifname).

## D5. Bounded confirmation probe (the one permitted batch)

Script: `C:\Users\giaco\AppData\Local\Temp\opencode\topology-collector-delta-probe-20261214.py` (fake proc trees under the approved temp dir only; no real `/proc`, no network, no CLI collect, no repo writes). Four probes:

| Probe | Input | Result |
| --- | --- | --- |
| R1 | Real v6.6 `net/route` default row (unpadded) + empty `ipv6_route` | `default_route` **UNKNOWN**, note `source_malformed` |
| R2 | Same real row padded to kernel width 127 (`seq_setwidth`/`seq_pad`) | **UNKNOWN**, `source_malformed` |
| R3 | Real v6.6 `ipv6_route` rows (lowercase `%pi6` dst/gw, lowercase `%08x` tail) + header-only `net/route` | **UNKNOWN**, `source_malformed` |
| R4 | Fabricated all-8-uppercase-hex fixture row (the only shape the suite uses) | **OK**, `routes=[{eth0}]` |

The corrected parser accepts only the fabricated shape (R4) and rejects every real kernel shape (R1–R3). REJECT confirmed by static reading and probe.

## D6. Fixture-oracle weakening / drift

- The canonical evaluator (`scripts/management_topology_preflight.py` + its 77-node test file) is **byte-unchanged and its population preserved** (D1). No oracle was weakened at the evaluator.
- However, the corrected **suite's fixture helpers were changed to an invalid kernel format**: `_route_row` (tests lines 87–90) carries the comment "Kernel emits every numeric column as 8 hex digits (%08X)" — contradicted by the public source (Flags `%04X`; RefCnt/Use/Metric/MTU/Window/IRTT decimal) — and fabricates `00000003`-style 8-digit Flags plus eight `_HEX8` numeric columns; `_ipv6_route_row` (tests lines 93–96) fabricates uppercase 32-hex dst/gw and 8-hex fields where the kernel emits lowercase. The 134-node suite therefore passes **only against fabricated rows**: for the property "parser accepts real kernel format" the suite is now a weakened oracle — green no longer evidences fidelity, and the fabricated comment actively misleads future maintainers. This is fixture drift, not evaluator drift.
- The first-pass replay (110 passed) applied to the old artifacts and **must not be cited for these hashes**. No full replay was run here (STOP directive); the producer must re-run and re-record the campaign after freezing the real format.

## D7. Delta verdict

**REJECT** — `scripts/management_topology_collector.py` @ `095B393A…A4D` and `tests/test_management_topology_collector.py` @ `B790D6E9…CAE6F` are not admissible for wiring, on the ground that both route parsers validate a fabricated kernel grammar (D3) and reject every real v6.6 `net/route`/`ipv6_route` row (D4, D5), making `default_route` permanently UNKNOWN on real hosts while the suite's fabricated fixtures mask it (D6).

Condition for re-admission (no blind loop): the producer first **freezes the real kernel row format** against the cited public v6.6 sources, then rewrites the parsers to the actual grammar (IPv4: Flags `%04X`, six decimal columns, `%08X` for Dest/Gw/Mask; IPv6: lowercase contiguous `%pi6`-style 32-hex dst/gw, `%02x` plen, lowercase `%08x` metric/refcnt/use/flags, `%8s` ifname), fixes `_route_row`/`_ipv6_route_row` and their comment to the real format, and re-issues the receipt with new hashes and a fresh full campaign replay. F-1/F-2/F-3/F-5 corrections are accepted as made; this verdict does not reopen them.

## D7a. Holds preserved (delta)

- All §7 holds stand: G00 native-method authority, G17 integrated replay, product/UX gates HOLD; no H01/H12/ND-08, clean-host, readiness/launch/migration/routing, or deployment claims.
- No real `/proc` reads, no network probes, no actual-host actions, no commits/staging/merge by this review; the delta probe ran entirely in the approved temp directory against fake proc trees.
- The evaluator's 77-case population remains byte-unchanged at this HEAD; the slice files remain untracked pending producer freeze and re-admission.

---

# Delta review 2 (format-correction increment, 2026-12-14) — verdict: REJECT

Reviews the format-correction increment at collector `2AB9C395B3F2169FBA3B9D6EF1349DAFAE0A0E14EA3F2956A5B90DE72C3EAD3F` / tests `420A239365A05AF3F10943B80272276CDF815E5BF36C6032A39A41A83EAB41EA`, HEAD `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320`. Scope ceiling unchanged: source-only; no live-host, deployment, or authority claims; no actual-Linux-6.6-host or other-kernel acceptance claim. Test counts are not progress and the RED reconstruction is not regression qualification (E3).

## E1. Identity and custody

| Item | Observed |
| --- | --- |
| Collector SHA-256 | `2AB9C395…EAD3F` — matches the receipt's format-increment record verbatim |
| Tests SHA-256 | `420A2393…41EA` — matches verbatim |
| Evaluator pair | `4B63F535…04435` / `8A1CDF8E…8CAD9` — byte-unchanged; `git diff --stat HEAD` empty; 77-node population preserved |
| HEAD / repo state | `c1f832ac…`; `git status` unchanged apart from this file; nothing staged, committed, merged |
| Frozen format sources | Receipt §"Frozen format sources": `freeze-fib-trie-c-20261214.txt` (`11A6EA0A…18B`) and `freeze-ip6-fib-c-20261214.txt` (`C2498116…574`), cached public v6.6 only, no fetching, no real-host inspection — consistent with the emitters this review independently read (D4) |

## E2. Grammar validation against the frozen v6.6 emitters (independent facts)

Read independently of the producer's helpers, from the same frozen public v6.6 functions cited in D4:

- **IPv4 `net/route`** (`fib_route_seq_show`, fib_trie.c 2967–3027): data row `"%s\t%08X\t%08X\t%04X\t%d\t%u\t%d\t%08X\t%d\t%u\t%u"`, then `seq_setwidth(seq,127)`/`seq_pad` trailing-space padding. Corrected parser (collector lines 346–389) now matches: dest/gateway/mask `_HEX8` uppercase (`%08X`); Flags `_HEX4TO8` = `[0-9A-F]{4,8}` (`%04X`: 4–8 digits, floor 4, ceiling 32-bit at line 382); RefCnt/Metric/MTU `_DEC_SIGNED` + s32 range (`%d`); Use/Window/IRTT `_DEC_UNSIGNED` + u32 range (`%u`); canonical decimal regexes reject `+`/`0x`/leading zeros; whitespace split absorbs seq_pad trailing spaces (interface names cannot contain whitespace); exact 11 columns; row-0 header exact; empty file malformed. **Consistent.**
- **IPv6 `net/ipv6_route`** (`ipv6_route_native_seq_show`, ip6_fib.c 2528–2559): `%pi6` = contiguous **lowercase** 32-hex (vsprintf.c `ip6_string`/`hex_byte_pack`→`hex_asc_lo`), `%02x` plen, `%08x` lowercase metric/refcnt/use/flags, `%8s` ifname. Corrected parser (lines 392–431) now uses dedicated lowercase regexes `_HEX32_L`/`_HEX2_L`/`_HEX8_L`, plen 0..128, exact 10 fields, empty readable table a valid observation. **Consistent.** The false "uppercase %X fields only" claim of the rejected increment is removed; case is per-family (socket/IPv4-address uppercase kept, lines 123–128).
- **Literal fixtures cross-check**: `LITERAL_V4_ROW` (tests 1074) = `eth0\t00000000\t00000000\t0003\t0\t0\t100\t00000000\t1500\t15000\t30` padded to 127; `LITERAL_V6_ROW` (1079–1084) = lowercase dst/src zeros, 32-digit lowercase `fe80…` gateway (the earlier 30-digit fixture is fixed to 32), lowercase `0000000a/b/c` counters, `00000003` flags, `%8s`-aligned ifname. These match the independently derived D4 shapes exactly — the producer's literals and this review's independent facts agree, and the literal tests are written from the format strings, not the helpers (tests 1059–1072). The dual-default test uses the `{"default_route": …}` evaluator wrapper (1131–1134). Helper `_route_row`/`_ipv6_route_row` (105–117) now emit the real grammar (decimal columns, seq_pad, lowercase v6).

## E3. RED provenance — not accepted as original regression custody

The format-red log (`format-red-20261214.log`) is honest: the pre-fix bytes are unrecoverable (untracked, no snapshot/cache copy), so the parser was reconstructed by reverse-applying the five recorded edits; reconstruction hash `e559cb7e…96d1096b` ≠ recorded `095B393A…40A4D` (docstring wording unrecoverable) → **no byte identity**. The log itself labels it a "functionally faithful reconstruction," 4 failed / 3 passed on the 7 literal tests. Per the coordinator's directive this is **not** the original regression capture of `095B…`; the authentic original-failure custody remains this review's own D3–D6 probe batch (R1–R4), which ran against the real `095B…` bytes and is preserved in the section above. The reconstruction adds no independent custody; test counts (141P) are not progress or qualification. No full 141 replay was run in this delta (see E5).

## E4. Remaining blocker — socket data-row minimum width (REJECT ground)

**Static defect (collector lines 323–334):** `collect_listening_ports` rejects only `len(fields) < 4` and then consumes exactly fields[0..3] (sl token unchecked, local endpoint, remote endpoint, 2-hex state), **ignoring every field after the state**. The kernel's socket rows always carry, after the state, the `tx_queue:rx_queue`, `tr:tm->when`, `retrnsmt`, `uid`, `timeout` and `inode` columns (the parser's own row-0 header validator demands 12 fields with those exact labels, lines 286–304). A proper header plus a single 4-field row `0: <valid local> <valid remote> 0A` is therefore not kernel output, yet it is accepted as a valid observation.

**Named critical probe** (fake proc trees, approved temp dir; script `topology-collector-delta2-probe-20261214.py`; no real `/proc`, no network, no CLI collect):

| Probe | Input | Result |
| --- | --- | --- |
| S1 | v4 header (12 fields) + truncated 4-field LISTEN row, local port `0050` | `listening_ports` **OK**, `value=[{'port': 80, 'process': None}]` — **false OK on a row the kernel never emits** |
| S2 | Same file with the full kernel-shaped 17-field row | OK, port 80 (correct baseline) |
| S3 | 3-field row | UNKNOWN `source_malformed` (below the current floor) |

S1 is decisive: a malformed/truncated socket source grants a valid domain observation. This contradicts the admission principle this review endorsed for F-1 in D2 (degenerate sources the kernel never emits → `source_malformed`, never OK): the empty-file case was fixed, but the truncated-row case of the same class remains fail-open. It is the residual of original F-4 (partial-row tolerance), and per the coordinator's directive it is **not** swept under "source-only, not wiring" — it blocks admission.

**Coherent bounded repair (small min-common-prefix, no strict version tail):** raise the data-row floor from 4 to the 12-field prefix every kernel socket file always emits (the same prefix the row-0 header occupies: `sl local_address rem/remote_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode`), i.e. `len(fields) < 12` → `source_malformed`, keeping `>=` (not `==`) so added columns in any kernel version stay tolerated, and keeping the UDP-only tail (`ref pointer drops`) neither required nor forbidden, exactly as the header validator already does (lines 104–109, 289–304). Add one discriminating test: a 4–11-field row (including S1's exact row) must yield UNKNOWN `source_malformed`, while the full-shape row still yields OK. No new grammar is invented; the fix aligns the data-row floor with the parser's own existing header grammar.

## E5. Verdict and replay disposition

**REJECT** — collector `2AB9C395…EAD3F` / tests `420A2393…41EA` are not admissible for wiring: the socket parser grants OK on a 4-field truncated row (E4, probe S1), contradicting the F-1 admission principle. Per the coordinator's directive, the full 141-node focused replay was **not** run in this delta: a green 141 against a known-malformed-accepted source would misrepresent qualification, and test counts are not progress. The replay (one shared focused run, canonical `safe_pytest.py`, Python 3.12.10, guard `[]`) is deferred to the post-repair campaign together with the discriminating test above.

**Static invariants confirmed at the current hashes** (source read, not replayed): evaluator pair byte-unchanged with the 77-node population preserved; privacy — `_reject`/report carry fixed codes and fixed labels only, no host data, all authority flags hardwired false (lines 509–575); default-no-inspection — CLI without `--collect` reads nothing, platform/profile gates precede reader construction (lines 530–539, 613–625); per-domain UNKNOWN mapping with fixed codes (lines 335–336, 446–447, 464–465); settled exit contract CONFLICT 1 / BLOCKED 2 / UNKNOWN 3 / PASS_SCOPED 0 (lines 174, 637); PASS_SCOPED unreachable while seven domains stay unobserved; management-port owner capped at the canonical unattributed conflict with `process: None` (lines 340–342); per-domain decode isolation so one domain's failure never erases another's facts (lines 483–506).

## E6. Holds preserved (delta 2)

- All prior holds stand: G00 native-method authority, G17 integrated replay, product/UX gates; no H01/H12/ND-08, clean-host, readiness/launch/migration/routing, DNS/firewall/Pi-hole/other-VPN, or deployment claims; no actual-Linux-6.6-host or other-kernel acceptance.
- No real `/proc` reads, no subprocess/socket/network/live actions, no build/browser/Docker/SSH, no commits/stashes, no touches to the parked native-replace artifacts; the delta-2 probe ran entirely in the approved temp directory against fake proc trees.
- History preserved in this file only; no new receipt framework, no new evidence directory (probe script and output preserved inline above and in the temp dir). The evaluator's 77-case population remains byte-unchanged at this HEAD.

---

# Delta review 3 (socket-floor correction, 2026-12-14) — verdict: PASS_SCOPED_SOURCE_ONLY

Reviews the socket-floor correction increment at collector `EDDD0D42FED982261058DAD0FBFA6FAF37C5CF8402A71EAF11F04880E4CC8157` / tests `403A56AD9A92A82F15734C9CDD995EFFF7F261AA86C0EEF449A6852DCF6CCCB1`, HEAD `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320`. This closes the bounded unit-validation slice only — not the whole goal, and not any host/deployment/authority claim.

## F1. Identity and delta scope

- Hashes match the producer's `socket-floor-file-hashes-20261214.txt` verbatim; evaluator pair byte-unchanged (`4B63F535…04435` / `8A1CDF8E…8CAD9`); `git diff --stat HEAD` empty; HEAD unchanged; working tree unchanged apart from the untracked slice files and this review file; nothing staged, committed, merged; parked native-replace artifacts untouched.
- The source delta vs `2AB9C395…` is exactly the bounded repair: one code line (`len(fields) < 4` → `len(fields) < 12`, collector line 329) plus a 4-line explanatory comment (lines 325–328); collector 641 → 645 lines. The `>=` semantics are retained — no strict version tail, UDP-only tail (`ref pointer drops`) still neither required nor forbidden, matching the E4 bounded-repair condition exactly. The duplicate/misplaced-header guard (lines 331–332), endpoint validation, and the manager-port owner cap are untouched. The test delta vs `420A2393…` is exactly one new test, `test_socket_row_below_12_field_floor_is_unknown` (tests lines 394–410, +19 lines): the reviewer's exact S1 fixture (valid `TCP_HEADER` + the 4-token row `0: 0100007F:0050 00000000:0000 0A`) asserting UNKNOWN / `["source_malformed"]` / `value is None`. No other production changes; no schema, CLI, or exit changes.

## F2. Independent combined replay (this review's own run)

One shared focused run, canonical guard, Python 3.12.10:

```
python scripts\safe_pytest.py tests\test_management_topology_collector.py tests\test_management_topology_preflight.py -q -o addopts=
→ 142 passed in 0.40s; Offline guard blocked events: []; native exit 0
```

Node split verified from an independent `--collect-only` run: **65 collector + 77 frozen evaluator = 142** — the 77-node evaluator population is exact and byte-unchanged. (The prior delta's 141 replay was correctly skipped while the E4 blocker stood; this is the first replay of this slice with no known-malformed-accepted source.)

## F3. Independent probe (fake proc trees, approved temp dir only)

New bounded probe `topology-collector-delta3-probe-20261214.py` with literals written independently from the frozen emitters (no producer helpers, no rerun of the old 18-case script against the changed contract):

| Probe | Input | Result |
| --- | --- | --- |
| S1 | v4 header + truncated 4-field LISTEN row | **UNKNOWN `source_malformed`** — the E4 counterexample now degrades correctly |
| S2 | Full kernel-shaped row | OK, port 80 (`process: None`) — control preserved |
| S4 | Empty socket file | UNKNOWN `source_malformed` — no false OK on empty |
| P1 | Literal padded v4 default row (`%08X`/`%04X` flags `0003`, seq_pad-127, decimal columns) | OK, `{'routes': [{'interface': 'eth0'}]}` |
| P2 | Literal v6 default row (lowercase, 32-hex `fe80…` gateway, `0000000a/b/c`, `00000003` flags, `%8s` ifname) | OK, default route observed |
| P3 | Malformed v4 row (`ZZ` destination) | UNKNOWN `source_malformed` — whole-domain degradation, not skipped |

All six results match the corrected contract. The earlier real-format probe results (R1–R4 on `095B…`) and the D3–D6 batch remain the authentic original-failure custody; the reconstruction (`e559cb7e…`) remains qualified as behaviour-faithful only, never byte-identity.

## F4. Preserved invariants (source read at current hashes)

Default-no-inspection (CLI without `--collect` reads nothing; platform gate precedes reader construction), per-domain UNKNOWN degradation, privacy (no host data in values/notes; `process: None` everywhere), owner cap at the canonical unattributed conflict, per-source decode isolation, settled exit codes (CONFLICT 1 / BLOCKED 2 / UNKNOWN 3), and PASS_SCOPED unreachable while domains remain unobserved. UNKNOWN caps and byte limits unchanged.

## F5. Hygiene limits and holds

- No real `/proc` reads, no subprocess beyond the two canonical pytest runs, no socket/network/live access, no build/browser/Docker/SSH, no commits/stashes/pushes, no register/STATUS edits, no parked-artifact touches. Probe ran entirely against fake trees in the approved temp dir.
- No actual-Linux-6.6-host, other-kernel, clean-host (H01/H12/ND-08), readiness/launch/migration/routing, DNS/firewall/Pi-hole, or interop claims. G00 native-method authority and G17 integrated replay holds stand. Test counts are not progress or qualification.
- Writes by this review: this file (appended only) and the minimal machine JSON at `docs/web-control-centre/evidence/topology-collector-independent-20261214/delta3-review-20261214.json`.

**Verdict: PASS_SCOPED_SOURCE_ONLY** — collector `EDDD0D42…8157` / tests `403A56AD…CCCB1` are admissible for wiring at source scope with no remaining required repair in this bounded slice. History of the prior REJECTs (`095B…` delta 1, `2AB9…` delta 2, and the 134/141 captures) is preserved above and unaltered.
