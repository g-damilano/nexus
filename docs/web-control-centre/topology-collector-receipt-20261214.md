# Receipt — Read-only Linux coexistence preflight collector (source-only slice)

Date: 2026-12-14
Branch: `feature/web-control-centre-v01`
HEAD at slice time: `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320` (parent `cb701560`)
Interpreter: Python 3.12.10, tests via canonical `scripts/safe_pytest.py` offline guard.

This slice delivers ONE bounded increment: a source-only, stdlib read-only
collector that consumes real procfs facts through the canonical evaluator, plus
its focused test population. Nothing is wired into the status endpoint,
installer, engine or defaults. No live host was inspected. No merge, commit or
push happened in this slice.

## Deliverables

| Artifact | State |
| --- | --- |
| `scripts/management_topology_collector.py` | New, untracked, uncommitted |
| `tests/test_management_topology_collector.py` | New, untracked, uncommitted (33 tests) |
| `scripts/management_topology_preflight.py` | **Byte-unchanged** (canonical evaluator; `git diff --stat HEAD` empty) |
| `tests/test_management_topology_preflight.py` | **Byte-unchanged** (77-case population) |
| `docs/web-control-centre/topology-collector-20261214/` | Sanitized evidence (campaign log, file hashes) |
| This receipt | New, untracked |

Verbatim SHA-256 values are in `topology-collector-20261214/file-hashes.txt`
(generated from the filesystem, not transcribed).

## What the collector observes (and only this)

Passive, read-only, fixed known kernel interfaces; stdlib file reads only:

1. **Socket occupancy** — `net/tcp`/`net/tcp6` LISTEN rows (`st == 0A`) and
   every `net/udp`/`net/udp6` row (UDP has no LISTEN state; any row counts as
   bound). Kernel-documented `SEQ_START_TOKEN` header rows are skipped by the
   literal `local_address` token (`tcp4_seq_show`, `udp4_seq_show`,
   `udp6_seq_show`, `tcp6_seq_show` in Linux v6.6); data rows never carry it.
2. **IPv4 default route** — `net/route`, layout verified against
   `fib_route_seq_show` (Linux v6.6, `net/ipv4/fib_trie.c`): 11 tab-separated
   fields, **Mask at index 7**, header row present (`Iface\tDestination\t...`
   skipped by literal token), default = Destination `00000000` + Mask
   `00000000`, `RTF_UP` (0x0001) required for an active row.
3. **IPv6 default route** — `net/ipv6_route`, layout verified against
   `ipv6_route_native_seq_show` (Linux v6.6, `net/ipv6/ip6_fib.c`): 10 fields
   — dst(32 hex), dst_len(2 hex), src, src_len, gw, metric, refcnt, use,
   **flags (index 8)**, **ifname (index 9)**; no header row. Default = all-zero
   dst with plen `00`; `RTF_UP` required. `RTF_UP` provenance for netlink-added
   and router-advertisement defaults: `rtm_to_fib6_config` sets `fc_flags =
   RTF_UP`, `ip6_route_info_create` copies it into `fib6_flags`, and
   `rt6_add_dflt_router` installs RA defaults with `RTF_UP`.
4. **Init presence** — `1/comm` exactly `systemd` → `present: true`; any other
   readable init → `present: false` (unsupported-init fact, never an identity
   guess); unreadable/empty/oversize → UNKNOWN.

The remaining seven evaluator domains (interfaces/tunnels, DNS topology, DNS
ownership, firewall backends, Docker presence, VPN workloads, planned Docker
subnet) are **left absent from the observation**, so the canonical evaluator
reports them UNKNOWN. No empty lists, no inferred presence, no DNS/firewall/
Pi-hole/other-VPN qualification is invented.

## Conservative semantic decisions (kernel-backed, recorded for review)

- **IPv6 read is a mandatory gate.** `collect_default_route` reads
  `net/route` and `net/ipv6_route` in one try-block; any failure degrades the
  whole domain to UNKNOWN. An IPv4-only fact can never silently grant the
  domain.
- **No dedupe across families or within a family.** Both families' active
  default rows go into the single `routes` list the frozen evaluator expects
  (>1 → CONFLICT `ambiguous_default_route`). A dual-stack host therefore
  flags for qualified review rather than passing silently — honest against the
  frozen evaluator shape; per-family disambiguation would require changing the
  evaluator, which this slice must not do.
- **Occupied management port is UNATTRIBUTED.** Any listener on 8766 is
  reported with `process: None` plus the fixed collector note
  `management_port_owner_unattributed`; the evaluator's canonical conflict
  `management_port_occupied_by_other_listener` follows. No non-Nexus identity
  claim, no synthetic owner, no move/retire authorization. Process presence is
  never identity; no `/proc/<pid>/cmdline|environ|fd` scan exists anywhere.
- **Racy reads fail closed.** Every file is read twice and must be byte-identical
  (`source_unstable`), because procfs socket/route tables mutate concurrently.
- **Bounds, never truncation.** 64 KiB per socket/route file, 256 B for
  `1/comm`, 4096 rows per file; oversize/malformed/missing-final-newline/
  row-limit sources are UNKNOWN with fixed codes, never silently truncated.
- **No path interpolation.** `ProcReader` accepts only the fixed declared
  relative paths; anything else (including traversal attempts) raises
  `source_not_declared` before any filesystem access. The production CLI
  exposes no path argument at all; the injectable root exists solely for owned
  fake-proc trees in tests.

## CLI contract

- No arguments or `--help`/`-h`: fixed usage text, **nothing read**.
- Any invocation without `--collect`: fixed message, **nothing read** (even
  with stray tokens).
- Collection requires exactly `--collect --profile {DIRECT-SERVER|LOCAL-DOCKER}
  --invocation {direct|local}`. `ssh` is rejected (`unsupported_profile_or_
  invocation`) even though the evaluator's `PAIRS` admits it — the collector
  performs no remote inspection. Non-Linux platforms are rejected before any
  reader construction.
- Output is one bounded JSON report: contract/evaluation contract ids, outcome,
  fixed code, per-domain statuses, conflicts, fixed diagnostics, unknown/
  observed/unobserved domain lists, fixed provenance labels, fixed disclaimers,
  and all authority flags hardwired `false` (`launch_authorized`,
  `authentication_change_authorized`, `migration_authorized`,
  `management_ready`, `routing_verified`, `actual_host_inspection_authorized`).
- **Never emitted:** raw observation files or rows, PIDs, process names,
  addresses, interface names, paths, credentials, or exception text. Failure
  codes are fixed vocabulary only: `source_unavailable`, `source_too_large`,
  `source_malformed`, `source_unstable`, `source_truncated`,
  `source_row_limit_exceeded`, `source_not_declared`, `init_comm_unreadable`,
  `collection_failed`, `unsupported_argument`,
  `unsupported_profile_or_invocation`, `non_linux_platform_unsupported`.
  Unexpected exceptions collapse to `collection_failed` with no host data.

## Test campaign (one batch, recorded exactly)

- Pre-slice baseline, evaluator population alone: **77 passed**, guard `[]`.
- RED iteration (first batch run): 3 failures — one real collector defect
  (UDP detection `relative.startswith("udp")` never matches `"net/udp"`, so
  UDP rows were filtered through the TCP LISTEN-state check and silently
  dropped) and one test-fixture byte-budget miscalculation (16 B × 4097 rows =
  65,552 > 65,536, so `source_too_large` fired before the row budget). All 77
  evaluator tests passed in every run.
- GREEN final batch run, both files in one campaign:
  **110 passed in 0.32s** (33 collector + 77 unchanged evaluator cases),
  `Offline guard blocked events: []`, native exit 0.
- Coverage highlights: LISTEN vs ESTABLISHED occupancy; UDP any-state counting;
  8766 unattributed conflict end-to-end through the canonical evaluator;
  unavailable/malformed/racy/oversize/row-limit UNKNOWN paths; traversal
  rejection; single IPv4 default OK; dual-stack ambiguity CONFLICT; duplicate
  rows not deduped; IPv6 gate (IPv4-only never OK); IPv6 default discrimination
  (plen, dst, flags); inactive-row skip; PID1 systemd/unsupported/unreadable;
  all-unobserved → `UNKNOWN`/`insufficient_observation` with every domain
  UNKNOWN; non-Linux and ssh rejection without reader construction; fixed-code
  exception collapse with no host data; CLI no-read guarantees; and an output
  privacy check asserting secret fixture strings, tmp paths and inode-like
  values never appear in CLI output.

All fixture facts come from owned fake-proc trees under pytest `tmp_path` or
synthetic stub readers. No test reads the real `/proc`, spawns a subprocess,
opens a socket or touches the network (guard: `[]`).

## Holds and non-claims

- No actual-host inspection was performed; it remains a separately authorized
  obligation.
- No H01/H12/ND-08 closure claim; no clean-host or complete-interoperability
  claim; no readiness/launch/migration/routing authority.
- The evaluator stays byte-unchanged; its 77-case population still passes
  verbatim.
- Nothing was staged, committed, merged or pushed in this slice; pre-existing
  untracked artifacts (native-replace receipts/scripts/tests, option-b
  `probe-debug.js`) are preserved untouched.
- Independent review of this slice is required before any commit, wiring or
  further increment.

## Evidence index

- `docs/web-control-centre/topology-collector-20261214/batch-campaign.log` —
  command, interpreter, RED/GREEN record, guard output, exit code.
- `docs/web-control-centre/topology-collector-20261214/file-hashes.txt` —
  verbatim SHA-256 for the two new files and the two byte-unchanged files,
  plus repository state.

## Correction increment 2026-12-14 (independent review F1–F5)

This appendix records the bounded correction increment driven by
`topology-collector-independent-20261214.md` (PASS_SCOPED_SOURCE_ONLY;
F1/F2 MEDIUM, F3/F4/F5 LOW, F6 INFO). The original slice above is preserved
verbatim; nothing here rewrites it. Evaluator and its 77-case population
remain byte-unchanged (hashes re-verified after the campaign:
`4B63F535…`, `8A1CDF8E…`).

### What changed (collector + its tests only)

- **F1 — socket header strictness**: every socket file now requires its
  exact kernel v6.6 header row at row 0 (family-specific remote label:
  `rem_address` for v4, `remote_address` for v6; known 12 columns at exact
  positions; UDP-only tail `ref pointer drops` tolerated, not required).
  Empty, headerless, duplicate, misplaced and wrong-family headers are
  `source_malformed` → per-domain UNKNOWN. Numeric fields are strict
  ASCII-hex of the kernel's exact width (8-hex v4 / 32-hex v6 address,
  4-hex port, 2-hex state) via compiled width-anchored regexes — `int(f, 16)`
  alone would accept `+`/`-`/`0x` forms the kernel never emits. Probe
  coverage: zero-byte files (A1), wide state `0000000A` (B1), wide port
  `00050` (B2), short/extra-field rows (B3/B4/B6).
- **F4 — route parsing**: `net/route` header is validated as the *first* row
  with the exact 11 known labels (whitespace-split to absorb kernel padding);
  an interface literally named `Iface` on a data row is kept (probe B5),
  never treated as a header. All data rows — including non-default skipped
  ones — are syntax-validated for the 11-column kernel schema with 8-hex
  numerics and 32-bit flags; a malformed row degrades the whole domain.
  `net/ipv6_route` enforces the known 10-field schema: 32-hex dst/src/gw,
  2-hex prefix length with range 0..128 (`FF` rejected), 8-hex metric/refcnt/
  use/flags.
- **Init presence**: PID 1 comm must be one ASCII newline-terminated line,
  ≤15 bytes (TASK_COMM_LEN semantics), non-empty. Padded (`" systemd\n"`,
  probe B7), multiline, non-ASCII and unterminated comm are
  `source_malformed` → UNKNOWN; no strip, no normalization, no invented name
  alphabet — `" systemd"` can never become a false systemd presence.
- **Per-domain isolation**: each domain catches its own `SourceError`; an
  init/route decode failure can no longer erase a known socket conflict
  (regression: conflict survives, init UNKNOWN, provenance notes intact).
- **F3 — `unknown_domains`**: derived from the canonical per-domain statuses
  even when the outcome is CONFLICT (probe D1: the frozen evaluator omits
  `unknown_domains` on CONFLICT; the report now derives it from statuses and
  is never empty while domains are UNKNOWN). Evaluator untouched.
- **F5 — settled CLI exit contract**: usage/no-inspection 0; BLOCKED 2;
  CONFLICT 1; UNKNOWN 3; PASS_SCOPED 0 (mapping only — unreachable while
  seven domains stay unobserved, and it grants no authority). Explicitly
  disclosed expectation changes in the tests (contract changes, not weakened
  oracles): `--collect` alone 0→2; unsupported arguments 0→2; non-Linux 0→2;
  CONFLICT on 8766 0→1; all-OK-but-seven-unobserved 0→3. Every changed
  expectation is annotated in the test file.
- **F2 premise correction**: an empty but *readable* IPv6 table is a valid
  observation of no IPv6 routes; the single-IPv4-OK test keeps passing on
  that corrected premise (both families read successfully). Unavailable,
  racy, oversize or malformed IPv6 input still degrades the whole domain,
  so IPv4 facts alone can never silently grant OK.
- **Stability claim clarified**: stability is per-file double-read only;
  there is no global cross-file atomicity guarantee, and the receipt no
  longer implies one.

### Kernel anchor provenance

Layouts were verified against Linux v6.6 sources fetched and checked under
`C:\Users\giaco\AppData\Local\Temp\opencode\kernel-anchors-20261214\`
(outside the repository; not published here): `net/ipv4/proc.c`
(`tcp4_seq_show`/`udp4_seq_show`, `fib_route_seq_show`), `net/ipv6/proc.c`,
`include/net/transp_v6.h` (`IPV6_SEQ_DGRAM_HEADER`), `net/ipv6/datagram.c`
(`__ip6_dgram_sock_seq_show`). v6 remote endpoints print as 4×`%08X`
(32 hex) + `%04X` port; LISTEN rows legitimately carry remote `0000:0000`,
so the port range check was removed (a 4-hex port is always 0..65535).

### Row-budget note

Real kernel socket rows (30+ bytes) reach the 64 KiB byte budget before the
4096-row budget, so `source_row_limit_exceeded` is defense-in-depth; the
row-budget test uses synthetic sub-16-byte filler rows whose byte total stays
under the limit so the row budget fires first. The budget check inside
`_rows` precedes all header/row validation, so filler syntax is irrelevant
there.

### Correction campaign (canonical guard)

- Command: `python scripts\safe_pytest.py tests\test_management_topology_collector.py tests\test_management_topology_preflight.py -q -o addopts=`
  on Python 3.12.10 (`scripts\safe_pytest.py`, plugin autoload disabled).
- Intermediate RED runs (recorded, not rewritten): fix run 1 — three root
  causes in the fix itself (kernel header padding vs tab-split; meaningless
  filler assertion; `--collect`-alone grouped with usage paths); fix run 2 —
  7 fixture failures from 4-hex flags vs the kernel's `%08X` (fixtures
  corrected to kernel-exact 8-hex; parser untouched).
- GREEN final: **134 passed in 0.76s** (57 corrected collector cases +
  77 unchanged evaluator cases), no deselections, `Offline guard blocked
  events: []`, native exit 0.
- New hashes (canonical record in
  `topology-collector-20261214/correction-file-hashes-20261214.txt`):
  collector `095B393A…40A4D`, tests `B790D6E9…CAE6F`; evaluator pair
  byte-unchanged as above.
- Campaign log: `topology-collector-20261214/correction-campaign-20261214.log`.

### Holds after the correction

- No actual-host inspection; no H01/H12/ND-08 closure; no readiness/launch/
  migration/routing authority; all authority flags remain false.
- PASS_SCOPED is unreachable today (seven domains unobserved) and its exit-0
  mapping grants nothing.
- Nothing staged, committed, merged or pushed; HEAD remains
  `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320`; pre-existing untracked
  artifacts preserved untouched.
- **Delta review pending**: an independent re-review of this correction
  increment is required; the original review's findings history stands.

## Format-correction increment 2026-12-14 (authoritative kernel formats)

The independent review (`topology-collector-independent-20261214.md`)
REJECTED the F1–F5 delivery above: its fixture oracle encoded a wrong
kernel grammar (decimal columns as 8-hex, IPv6 as uppercase hex), so real
v6.6 emitter output would have been rejected and the green campaign was
misleading. This increment fixes the parser against the authoritative
public Linux v6.6 emitters and re-proves it with literal, independent
fixtures. The earlier **134-passed** campaign is recorded as a
fixture-oracle error — NOT qualified evidence — and is superseded by the
campaign below. The F1–F5 findings history stands.

### Frozen format sources (before any edit; cached public sources only)

No fetching and no real-host inspection were used. Both emitters were
frozen from cached public retrievals; freeze copies live in
`topology-collector-20261214/` and are byte-identical to the cached
sources (SHA-256 verified equal on both sides):

- `net/ipv4/fib_trie.c`, `fib_route_seq_show`, lines 2967–3027
  (canonical reference: torvalds/linux v6.6): data rows
  `%s\t%08X\t%08X\t%04X\t%d\t%u\t%d\t%08X\t%d\t%u\t%u`, then
  `seq_setwidth(127)`/`seq_pad` pads rows with trailing spaces to width
  127. Freeze: `freeze-fib-trie-c-20261214.txt`,
  SHA-256 `11A6EA0ABAB20164BD9948F627EAF1C72BBA98BE1EFE24A2B9FAD443445E918B`.
- `net/ipv6/ip6_fib.c`, `ipv6_route_native_seq_show`, lines 2528–2559
  (canonical reference: torvalds/linux v6.6): `%pi6 %02x` dst/plen,
  `%pi6 %02x` src/plen, `%pi6` gateway, ` %08x %08x %08x %08x %8s`
  metric/refcnt/use/flags/interface — all lowercase. Freeze:
  `freeze-ip6-fib-c-20261214.txt`,
  SHA-256 `C249811650381B93AC1A7E9B4AF609C31C6D010934B51C3C1B8444177F5B2574`.

No kernel claims beyond these two functions are made.

### What changed (collector + its tests only)

- IPv4 (`_ipv4_default_routes`): whitespace-split rows map safely onto the
  11 kernel columns (interface names cannot contain whitespace, so seq_pad
  trailing spaces are absorbed); dest/gateway/mask are 8-digit uppercase
  hex (`%08X`); Flags is `%04X` — 4 to 8 uppercase hex digits, never
  exactly 8 and never fewer than 4; RefCnt/Metric/MTU are `%d` canonical
  signed-32; Use/Window/IRTT are `%u` canonical unsigned-32. `+`, `0x`,
  leading zeros, non-decimal characters and 32-bit overflow are rejected;
  row-0 header remains exact; empty file remains malformed.
- IPv6 (`_ipv6_default_routes`): dedicated lowercase-hex regexes
  (`_HEX32_L`/`_HEX2_L`/`_HEX8_L`) for `%pi6`/`%02x`/`%08x`; prefix lengths
  limited to 0..128; 10 fields; no header; empty readable table remains a
  valid observation of no IPv6 routes.
- Case is per-family, never global: the socket parser and IPv4 address
  columns keep uppercase `%X` validation unchanged.
- Preserved: per-domain UNKNOWN isolation, per-file double-read, unobserved-
  domain authority; evaluator pair byte-unchanged (`4B63F535…` /
  `8A1CDF8E…`, 77 tests); CLI/exit contract unchanged.

### Fixture-oracle correction (explicit)

The `_route_row`/`_ipv6_route_row` helpers were replaced with exact
emitter formats: decimal RefCnt/Use/Metric/MTU/Window/IRTT plus
`seq_setwidth(127)`-style trailing padding for v4 rows; lowercase-hex
metric/refcnt/use/flags (`0000000a`…) and `0003`-style 4-digit flags for
the v4 flags field; lowercase IPv6 rows. The one 8-digit-flags fixture
(`00000003`, mask `FFFFFF00`) is retained because `%04X` allows 4–8
digits. This correction is the reason the previous green result cannot be
cited: it validated fabricated grammar, not kernel output.

### Literal independent fixtures and the RED→GREEN process

Seven literal-format tests use fixtures written directly from the frozen
emitters (not derived from the helpers): padded v4 default row (decimal
100, flags `0003`, padding to width 127); lowercase v6 row (fe80 gateway,
counters `a`/`b`/`c`); dual-default ambiguity (collector OK with two
routes, frozen evaluator CONFLICT `ambiguous_default_route`); rejects for
sign/`0x`/leading-zero decorations, 32-bit overflow, uppercase IPv6, and
the `%04X` flags-width floor.

- RED: run against the pre-fix parser state. The pre-fix bytes are
  unrecoverable (slice untracked; no git/stash/snapshot/cache copy —
  searched), so the parser was reconstructed by reverse-applying the five
  recorded edits; SHA-256
  `e559cb7ec286be4511399e83b8956503fa2dd609ecebf9cae60fb39b96d1096b` ≠
  recorded `095B393A…` (docstring wording lost), so
  the RED is qualified as a **behaviour-faithful reconstruction**, not
  byte identity (5 diff hunks confined to the recorded regions; no
  `_decimal`/`_HEX4TO8`/lowercase regexes; tab-split v4 rows). Result:
  **4 failed / 3 passed** — the four discriminating tests fail (padding,
  lowercase v6, dual-default, flags floor); the three reject tests pass
  non-discriminatively. Log: `format-red-20261214.log`.
- GREEN: the literal process caught two fixture defects before any parser
  change (v6 gateway fixture was 30 digits instead of `%pi6`'s 32; the
  dual-default test omitted the evaluator's `{"default_route": …}`
  wrapper). After both fixes: **7 passed, exit 0**. Log:
  `format-green-20261214.log`.

### Format-correction campaign (single shared focused run)

- Command: `python scripts\safe_pytest.py tests\test_management_topology_collector.py tests\test_management_topology_preflight.py -q -o addopts=`
  on Python 3.12.10. One shared run, both files; no full suite.
- Result: **141 passed in 0.54s** (64 collector + 77 frozen evaluator;
  population derived from the actual run), `Offline guard blocked events:
  []`, native exit 0. Log: `format-campaign-20261214.log`.
- Hashes (canonical record in `format-file-hashes-20261214.txt`):
  collector `2AB9C395B3F2169FBA3B9D6EF1349DAFAE0A0E14EA3F2956A5B90DE72C3EAD3F`,
  tests `420A239365A05AF3F10943B80272276CDF815E5BF36C6032A39A41A83EAB41EA`,
  evaluator pair byte-unchanged (`4B63F535…04435` / `8A1CDF8E…8CAD9`).

### Holds after the format correction

- No live deployment, host inspection, release publication or merge;
  nothing staged or committed; HEAD remains
  `c1f832ac3b0cfde1144fe31ae86d32f4dacf8320`.
- PASS_SCOPED remains unreachable (seven domains unobserved); authority
  flags remain false; legacy-engine and routing-scope invariants untouched.
- **Delta re-review**: now unblocked — the real formats are proven from
  the frozen sources above; an independent re-review of this increment is
  the next obligation. The original review's findings history stands.

## Socket-floor correction 2026-12-14 (independent delta-2 REJECT E4)

The independent delta-2 review confirmed the corrected v4/v6 header and
route grammar but REJECTED with finding E4 (reviewer probe S1): a proper
header plus the well-formed-looking row
`0: 0100007F:0050 00000000:0000 0A` falsely yielded domain OK because the
socket **data-row** floor was 4 tokens while the header validator demands
the 12-token kernel prefix.

### The fix (one code line + one test)

- `scripts/management_topology_collector.py`, socket data-row loop:
  `len(fields) < 4` → `len(fields) < 12` (with an explanatory comment).
  `>=` semantics retained — no strict tail, no UDP-only tail requirement;
  the common 12-token kernel prefix (sl..inode) is the floor for all four
  families. No schema, fields, features or CLI/exit changes; the socket
  validator itself was untouched.
- `tests/test_management_topology_collector.py`: one new discriminating
  test `test_socket_row_below_12_field_floor_is_unknown` using the
  reviewer's exact S1 fixture (valid `TCP_HEADER` + the 4-token row):
  expects UNKNOWN, notes `["source_malformed"]`, `value is None`. Pre-fix
  the row parsed (port 0x0050 → LISTEN → OK), so the test discriminates.
- No separate RED reconstruction and no pre-fix 141 re-run were performed:
  the reviewer's own S1 probe on the original code proves the defect.

### Campaign (single shared focused run, post-fix only)

- Command: `python scripts\safe_pytest.py tests\test_management_topology_collector.py tests\test_management_topology_preflight.py -q -o addopts=`
  on Python 3.12.10.
- Result: **142 passed in 0.49s** — population 142 = 65 collector (64
  prior + the 1 new S1 test) + 77 frozen evaluator (byte-unchanged pair);
  derived from the actual run. `Offline guard blocked events: []`,
  native exit 0, no deselections, no full suite.
- Log: `socket-floor-campaign-20261214.log`; canonical hash record:
  `socket-floor-file-hashes-20261214.txt`.

### Hashes (latest accepted candidate)

- collector `EDDD0D42FED982261058DAD0FBFA6FAF37C5CF8402A71EAF11F04880E4CC8157`
- tests `403A56AD9A92A82F15734C9CDD995EFFF7F261AA86C0EEF449A6852DCF6CCCB1`
- evaluator pair byte-unchanged: `4B63F535…04435` / `8A1CDF8E…8CAD9`

Prior captures, freeze hashes and the RED reconstruction limits
(behaviour-faithful, not byte-identity) are preserved unchanged; the
pre-fix slice hashes (`2AB9C395…`, `420A2393…`) are superseded by the
values above. The v4/v6 kernel format freeze remains verified-closed.

### Holds unchanged

No staging/commit/push/merge; HEAD remains
`c1f832ac3b0cfde1144fe31ae86d32f4dacf8320`. All other F1–F5 current
fixes, CLI/exit contract, privacy posture and UNKNOWN caps untouched. No
process, network, build, browser, Docker or SSH activity. PASS_SCOPED
remains unreachable; the next obligation is the reviewer's tiny delta
check against the frozen 141-test baseline.
## Erratum 2026-12-14 (integration-readiness fold): freeze copies moved out of the repo

The two public Linux v6.6 freeze copies named above are no longer repo files: moved, SHA-256 identical
before/after (11A6EA0ABAB20164BD9948F627EAF1C72BBA98BE1EFE24A2B9FAD443445E918B 75,132 B;
C249811650381B93AC1A7E9B4AF609C31C6D010934B51C3C1B8444177F5B2574 65,197 B) to the private temp dir
...\opencode\topology-collector-kernel-freeze-20261214\; references/records above historical, unchanged.
Public sources (GPL-2.0, not private code): raw.githubusercontent.com/torvalds/linux/v6.6
net/ipv4/fib_trie.c (fib_route_seq_show 2967–3027), net/ipv6/ip6_fib.c (ipv6_route_native_seq_show 2528–2559).
## Erratum 2026-12-14 (pre-commit): raw-capture trailing-whitespace fidelity exception
`git diff --cached --check` exit 2: 24 trailing-whitespace warnings, all inherent 0x20 console-wrap lines in 4 verbatim producer captures, zero other warnings:
format-campaign-20261214.log L28,35-38 (5, SHA-256 b7e7369327ef31828ff34ccb46e4825a2df16c46c3415e673ce5f33726aafe0f); format-green-20261214.log L31,38-41 (5, 85f2bd0e2bd00d2293e7464c9e214fdc46876e3818927835263b033bb3dc5fc1);
format-red-20261214.log L56,63-66,89,111,133,167 (9, fcc43882cf6400ca9e748222cb11188dcf1e62fd1fb248b75d37960dd51e6222); socket-floor-campaign-20261214.log L11,18-21 (5, af9c1bb8af1212e7cd589d98be282de9ec37189e56332bb894672e5c9558bf4d); raw bytes/SHA preserved.
