"""Read-only Linux coexistence preflight collector (ND-02, source-only slice).

Consumes real procfs facts through the canonical evaluator in
``scripts/management_topology_preflight.py``. The evaluator stays pure and
byte-unchanged; this module is the thin injectable collector seam it was
designed for. It is not wired into the status endpoint, installer, engine or
defaults, and no readiness, launch, migration, routing, DNS-integration or
deployment authority is claimed anywhere.

Passive observations only, from fixed bounded kernel interfaces:

* socket occupancy  — ``net/tcp``/``net/tcp6`` (LISTEN rows only) and
  ``net/udp``/``net/udp6`` (every row counts as bound; UDP has no LISTEN
  state). Each file must open with its kernel SEQ_START_TOKEN header row
  (exact column labels at exact positions; the v6 files label the remote
  column ``remote_address``). Empty, headerless, duplicate or misplaced
  headers are malformed, never "no listeners".
* IPv4 default route — ``net/route`` (kernel layout verified against the
  frozen Linux v6.6 ``fib_route_seq_show`` emitter: 11 columns, header row
  first with exact known labels; data rows are ``%s\t%08X\t%08X\t%04X\t%d
  \t%u\t%d\t%08X\t%d\t%u\t%u`` padded by ``seq_setwidth(127)``/``seq_pad``
  to width 127, so rows carry trailing padding whitespace; every data row
  is validated for that exact syntax even when it is not a default row).
* IPv6 default route — ``net/ipv6_route`` (kernel layout verified against
  the frozen Linux v6.6 ``ipv6_route_native_seq_show`` emitter: 10
  whitespace-separated fields — ``%pi6``/``%02x`` lowercase hex addresses
  and prefix lengths plus ``%08x`` lowercase hex counters — and no header
  row). Both route families must read successfully; an empty readable IPv6
  table is a valid observation of no IPv6 routes, while an unavailable,
  racy or malformed IPv6 source degrades the whole ``default_route`` domain
  to UNKNOWN, so an IPv4-only fact can never silently grant the domain.
* init presence      — ``1/comm``: one ASCII, newline-terminated comm line of
  at most TASK_COMM_LEN-1 bytes, compared without normalization. Exactly
  ``systemd`` → present; any other valid readable init → unsupported-init
  fact, never an identity guess; padded, multiline, non-ASCII or incomplete
  content is malformed → UNKNOWN.

Default-route counting is per observed row with no dedupe: the frozen
evaluator maps >1 default rows to the conservative ``ambiguous_default_route``
conflict, so a dual-stack host (one IPv4 + one IPv6 default) is flagged for
qualified review rather than silently passed. Per-family disambiguation is out
of scope for this evaluator shape.

Everything the evaluator declares but this passive slice cannot observe stays
absent from the observation, so the canonical evaluator reports it UNKNOWN:
no empty-list success, no inferred presence, and no DNS/firewall/Pi-hole/
other-VPN qualification claim.

Hard limits:

* stdlib read-only file access only — no process, socket or network import,
  no mutation, no ``/proc/<pid>/cmdline|environ|fd`` scan, no path
  interpolation and no caller-supplied path anywhere in the production CLI
* bounded bytes and rows per file; oversize, malformed, racy, unavailable or
  unreadable sources fail closed to per-domain UNKNOWN with fixed codes
* per-file double reads give per-file stability only — procfs has no atomic
  cross-file snapshot, so mixed-family results are best-effort observations,
  not a globally consistent snapshot
* a bound management port is reported with ``process=None`` — the owner is
  UNATTRIBUTED. Process presence is never identity: no non-Nexus claim, no
  move/retire authorization and no synthetic owner is emitted
* CLI output carries only the bounded evaluation plus fixed provenance and
  unknown disclaimers: never raw observation files, PIDs, process names,
  addresses, paths, credentials or exception text
* CLI exit contract: usage/no-inspection paths exit 0; BLOCKED exits 2;
  CONFLICT exits 1; UNKNOWN exits 3; a hypothetical PASS_SCOPED would exit 0
  with no authority grant (currently unreachable while domains stay unobserved)
* no H01/H12/ND-08 closure and no complete-interoperability claim; actual
  host inspection remains separately authorized
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if __package__ in (None, ""):  # direct script execution needs the repo root
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.management_topology_preflight import (  # noqa: E402
    DOMAINS,
    MANAGEMENT_PORT,
    evaluate_topology,
)

CONTRACT = "nexus.management-topology-collector/1"

# Fixed, known kernel interfaces. Nothing here is ever built from caller input.
PROC_ROOT = "/proc"
SOCKET_FILES = ("net/tcp", "net/tcp6", "net/udp", "net/udp6")
TCP_STATE_LISTEN = 0x0A
RTF_UP = 0x0001
ROUTE_FILE = "net/route"
IPV6_ROUTE_FILE = "net/ipv6_route"
INIT_COMM_FILE = "1/comm"

# Bounds: a source that exceeds them is UNKNOWN, never silently truncated.
MAX_SOCKET_BYTES = 65536
MAX_ROUTE_BYTES = 65536
MAX_INIT_COMM_BYTES = 256
MAX_ROWS = 4096

# Kernel SEQ_START_TOKEN header rows, anchored to Linux v6.6:
# tcp4_seq_show/udp4_seq_show label the remote column "rem_address";
# tcp6_seq_show/IPV6_SEQ_DGRAM_HEADER label it "remote_address". The known
# 12 columns are validated at exact positions; the UDP-only tail columns
# (ref pointer drops) are neither required nor forbidden — no invented
# trailing-column strictness.
SOCKET_HEADER_LABELS = (
    "sl", "local_address", "st", "tx_queue", "rx_queue", "tr",
    "tm->when", "retrnsmt", "uid", "timeout", "inode",
)
SOCKET_REMOTE_LABEL_V4 = "rem_address"
SOCKET_REMOTE_LABEL_V6 = "remote_address"

# net/route header (fib_route_seq_show): exact labels at exact positions.
# An interface literally named "Iface" on a data row is therefore never
# dropped as a header token — only row 0 is ever treated as a header.
ROUTE_HEADER_LABELS = ("Iface", "Destination", "Gateway", "Flags", "RefCnt",
                       "Use", "Metric", "Mask", "MTU", "Window", "IRTT")

# Strict ASCII-hex and canonical-decimal syntax anchored to the frozen Linux
# v6.6 emitters. Case is per-family, never global: the socket files and the
# IPv4 route address columns are printed with uppercase %X conversions, while
# the IPv6 route file is printed with lowercase %x/%pi6 conversions. int(field,
# 16) alone would accept "+50", "-1", "0x50" and other forms the kernel never
# emits; the width- and case-anchored regexes reject them as malformed.
_HEX2 = re.compile(r"[0-9A-F]{2}")
_HEX4 = re.compile(r"[0-9A-F]{4}")
_HEX8 = re.compile(r"[0-9A-F]{8}")
_HEX32 = re.compile(r"[0-9A-F]{32}")
# fib_route_seq_show prints Flags with %04X: minimum 4 digits, up to 8 for a
# 32-bit value — never exactly 8 and never fewer than 4.
_HEX4TO8 = re.compile(r"[0-9A-F]{4,8}")
# ipv6_route_native_seq_show prints %pi6 (32 lowercase hex digits), %02x and
# %08x (lowercase).
_HEX2_L = re.compile(r"[0-9a-f]{2}")
_HEX8_L = re.compile(r"[0-9a-f]{8}")
_HEX32_L = re.compile(r"[0-9a-f]{32}")
# fib_route_seq_show prints RefCnt/Metric/MTU with %d and Use/Window/IRTT
# with %u: canonical decimal only — no plus sign, no 0x, no leading zeros,
# no non-decimal characters; the 32-bit ranges are checked after conversion.
_DEC_SIGNED = re.compile(r"0|-?[1-9][0-9]*")
_DEC_UNSIGNED = re.compile(r"0|[1-9][0-9]*")
_S32_MIN, _S32_MAX = -2147483648, 2147483647
_U32_MAX = 4294967295

# Domains this passive slice can actually observe. The remaining declared
# domains are left absent so the canonical evaluator reports them UNKNOWN.
OBSERVED_DOMAINS = ("listening_ports", "default_route", "systemd_presence")
UNOBSERVED_DOMAINS = tuple(d for d in DOMAINS if d not in OBSERVED_DOMAINS)

# Fixed provenance source labels per domain; never carries observed values.
NOTE_SOURCES = {
    "listening_ports": "socket",
    "default_route": "route",
    "systemd_presence": "init",
}

DISCLAIMERS = (
    "passive_read_only_collection_no_mutation",
    "unobserved_domains_remain_unknown",
    "no_dns_firewall_pihole_or_other_vpn_qualification",
    "no_readiness_launch_migration_or_routing_authority",
    "no_clean_host_interoperability_h01_h12_or_nd08_closure_claim",
    "actual_host_inspection_remains_separately_authorized",
)

# Settled CLI exit contract (F5): usage/no-inspection paths exit 0 without
# granting anything; BLOCKED exits 2; CONFLICT exits 1; UNKNOWN exits 3; a
# hypothetical PASS_SCOPED would exit 0 with no authority grant (currently
# unreachable while seven domains stay unobserved).
EXIT_CODES = {"CONFLICT": 1, "UNKNOWN": 3, "PASS_SCOPED": 0, "BLOCKED": 2}


class SourceError(Exception):
    """Fixed-code read failure. The code is constant; no host data attached."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class ProcReader:
    """Injectable read-only seam over one fixed procfs root.

    Production uses the default ``/proc`` root. A non-default root exists only
    so tests can supply an owned fake tree; the production CLI never accepts a
    path, so no caller-controlled interpolation is reachable. Stability is
    per file (two reads of the same file); procfs offers no atomic cross-file
    snapshot, so no global racy guarantee is claimed.
    """

    def __init__(self, root: str = PROC_ROOT) -> None:
        self._root = Path(root)

    def read_bounded(self, relative: str, limit: int) -> bytes:
        """Read one fixed relative path, bounded. Fixed-code SourceError only."""
        if relative not in (*SOCKET_FILES, ROUTE_FILE, IPV6_ROUTE_FILE, INIT_COMM_FILE):
            raise SourceError("source_not_declared")
        path = self._root / relative
        try:
            with open(path, "rb") as handle:
                data = handle.read(limit + 1)
        except OSError:
            raise SourceError("source_unavailable") from None
        if len(data) > limit:
            raise SourceError("source_too_large")
        return data

    def read_stable(self, relative: str, limit: int) -> bytes:
        """Read one file twice and require identical bytes; racy is UNKNOWN."""
        first = self.read_bounded(relative, limit)
        second = self.read_bounded(relative, limit)
        if first != second:
            raise SourceError("source_unstable")
        return first


def _domain(domain: str, status: str, notes=(), value=None):
    """One domain result: fixed status, fixed notes, normalized value or None."""
    return {"domain": domain, "status": status, "notes": list(notes), "value": value}


def _rows(data: bytes, limit: int):
    """Split bounded bytes into rows; a missing final newline is truncation."""
    try:
        text = data.decode("ascii", errors="strict")
    except UnicodeDecodeError:
        raise SourceError("source_malformed") from None
    rows = text.split("\n")
    if rows and rows[-1] == "":
        rows.pop()  # complete final line
    elif rows:
        raise SourceError("source_truncated")  # no trailing newline: incomplete read
    if len(rows) > limit:
        raise SourceError("source_row_limit_exceeded")
    return rows


def _hex(pattern, field: str) -> int:
    """Strict ASCII-hex field of the kernel's exact width and case.

    ``int(field, 16)`` alone accepts ``+``/``-``/``0x`` forms the kernel never
    emits; the compiled width- and case-anchored regex rejects them as
    malformed.
    """
    if not pattern.fullmatch(field):
        raise SourceError("source_malformed")
    return int(field, 16)


def _decimal(pattern, lo: int, hi: int, field: str) -> int:
    """Canonical signed/unsigned decimal field with a 32-bit range check.

    ``%d``/``%u`` never emit a plus sign, leading zeros, ``0x`` or
    non-decimal characters; the regex enforces that canonical shape and the
    range check rejects any value outside the kernel's 32-bit conversion.
    """
    if not pattern.fullmatch(field):
        raise SourceError("source_malformed")
    value = int(field)
    if not lo <= value <= hi:
        raise SourceError("source_malformed")  # overflow beyond the kernel width
    return value


def _socket_endpoint(field: str, address_width: int) -> int:
    """Validate one ``<address>:<port>`` endpoint field; return the port.

    A 4-hex port is always within 0..65535, so no extra range check: the
    kernel prints ``0000`` for the remote endpoint of a LISTEN socket and
    that is valid kernel syntax, not malformed data.
    """
    address, sep, port = field.partition(":")
    if not sep:
        raise SourceError("source_malformed")
    if address_width == 8:
        _hex(_HEX8, address)
    else:
        _hex(_HEX32, address)
    return _hex(_HEX4, port)


def _validate_socket_header(fields, remote_label: str) -> None:
    """Row 0 of every socket file must be its kernel header row.

    The known 12 columns are checked at exact positions; the UDP-only tail
    (``ref pointer drops``) is tolerated without being required. Empty,
    headerless, duplicate and misplaced headers never pass: callers reject any
    later row that carries header tokens.
    """
    if len(fields) < 12:
        raise SourceError("source_malformed")
    if fields[0] != "sl" or fields[1] != "local_address":
        raise SourceError("source_malformed")
    if fields[2] != remote_label:
        raise SourceError("source_malformed")
    # Known columns at exact positions (0,1 checked above; 2 is the family-specific
    # remote label); positions 3..11 are the stable tail. The UDP-only extra tail
    # (ref pointer drops) is tolerated without being required.
    if fields[3:12] != list(SOCKET_HEADER_LABELS[2:]):
        raise SourceError("source_malformed")


def collect_listening_ports(reader: ProcReader) -> dict:
    """TCP LISTEN rows plus every UDP row; no process identity is ever claimed."""
    ports: set[int] = set()
    try:
        for relative in SOCKET_FILES:
            data = reader.read_stable(relative, MAX_SOCKET_BYTES)
            udp = relative.rpartition("/")[2].startswith("udp")
            v6 = relative.endswith("6")
            rows = _rows(data, MAX_ROWS)
            if not rows:
                raise SourceError("source_malformed")  # empty file: no header row
            header_fields = rows[0].split()
            _validate_socket_header(header_fields,
                                    SOCKET_REMOTE_LABEL_V6 if v6
                                    else SOCKET_REMOTE_LABEL_V4)
            address_width = 32 if v6 else 8
            for row in rows[1:]:
                fields = row.split()
                # Data rows carry the same 12-token common kernel prefix the
                # header validator demands (sl..inode); the UDP-only tail
                # beyond that stays optional. A short row is malformed even
                # when its first 4 tokens look well-formed.
                if len(fields) < 12:
                    raise SourceError("source_malformed")
                if fields[0] == "sl" or fields[1] == "local_address":
                    raise SourceError("source_malformed")  # duplicate/misplaced header
                local_port = _socket_endpoint(fields[1], address_width)
                _socket_endpoint(fields[2], address_width)  # remote: validated, not consumed
                state = _hex(_HEX2, fields[3])  # kernel prints %02X state
                if not udp and state != TCP_STATE_LISTEN:
                    continue  # TCP: only listening sockets occupy a service port
                ports.add(local_port)
    except SourceError as error:
        return _domain("listening_ports", "UNKNOWN", (error.code,))

    observed = [{"port": port, "process": None} for port in sorted(ports)]
    notes = []
    if MANAGEMENT_PORT in ports:
        # Conservative canonical conflict with no identity claim about the owner.
        notes.append("management_port_owner_unattributed")
    return _domain("listening_ports", "OK", notes, observed)


def _ipv4_default_routes(rows) -> list:
    """Active IPv4 default rows from net/route (row-0 header, no dedupe).

    The frozen v6.6 ``fib_route_seq_show`` emitter prints every data row as
    ``%s\\t%08X\\t%08X\\t%04X\\t%d\\t%u\\t%d\\t%08X\\t%d\\t%u\\t%u`` and then
    ``seq_setwidth(127)``/``seq_pad`` pads the row with trailing spaces to
    width 127. An interface name can never contain whitespace, so a
    whitespace split maps the padded row safely onto the 11 kernel columns;
    the header row's own padding ("Gateway ", "Mask\\t\\t") is absorbed the
    same way. Every data row is validated for that exact syntax even when it
    is not a default row: a malformed row degrades the whole domain to
    UNKNOWN rather than being skipped.
    """
    routes = []
    if not rows:
        raise SourceError("source_malformed")  # empty file: no header row
    header_fields = rows[0].split()
    if header_fields != list(ROUTE_HEADER_LABELS):
        raise SourceError("source_malformed")
    for row in rows[1:]:
        fields = row.split()
        if len(fields) != 11:
            raise SourceError("source_malformed")
        interface = fields[0]
        if not interface:
            raise SourceError("source_malformed")
        destination = _hex(_HEX8, fields[1])   # Destination (%08X uppercase)
        _hex(_HEX8, fields[2])                 # Gateway (%08X uppercase)
        flags = _hex(_HEX4TO8, fields[3])      # Flags (%04X: 4..8 digits)
        _decimal(_DEC_SIGNED, _S32_MIN, _S32_MAX, fields[4])    # RefCnt (%d)
        _decimal(_DEC_UNSIGNED, 0, _U32_MAX, fields[5])         # Use (%u)
        _decimal(_DEC_SIGNED, _S32_MIN, _S32_MAX, fields[6])    # Metric (%d)
        mask = _hex(_HEX8, fields[7])          # Mask (%08X uppercase)
        _decimal(_DEC_SIGNED, _S32_MIN, _S32_MAX, fields[8])    # MTU (%d)
        _decimal(_DEC_UNSIGNED, 0, _U32_MAX, fields[9])         # Window (%u)
        _decimal(_DEC_UNSIGNED, 0, _U32_MAX, fields[10])        # IRTT (%u)
        if not 0 <= flags <= _U32_MAX:
            raise SourceError("source_malformed")  # kernel Flags is 32-bit
        if destination or mask:
            continue  # not the IPv4 default network
        if not flags & RTF_UP:
            continue  # inactive default rows are not observed routes
        routes.append({"interface": interface})
    return routes


def _ipv6_default_routes(rows) -> list:
    """Active IPv6 default rows from net/ipv6_route (no header, no dedupe).

    The frozen v6.6 ``ipv6_route_native_seq_show`` emitter prints
    ``%pi6 %02x`` dst/plen, ``%pi6 %02x`` src/plen, ``%pi6`` gateway and
    `` %08x %08x %08x %08x %8s`` metric/refcnt/use/flags/interface — all
    lowercase hex. The kernel schema is exact: 32-lowercase-hex dst, 2-hex
    prefix length (range 0..128), 32-hex src, 2-hex src length, 32-hex
    gateway, 8-hex metric, refcnt, use and flags, and an interface name.
    An empty readable table is a valid observation of no IPv6 routes — it is
    never an error and never, by itself, grants the domain from IPv4 facts
    alone.
    """
    routes = []
    for row in rows:
        fields = row.split()
        if len(fields) != 10:
            raise SourceError("source_malformed")
        destination = _hex(_HEX32_L, fields[0])
        dst_len = _hex(_HEX2_L, fields[1])
        if dst_len > 128:
            raise SourceError("source_malformed")  # IPv6 prefix length is 0..128
        _hex(_HEX32_L, fields[2])   # src
        src_len = _hex(_HEX2_L, fields[3])
        if src_len > 128:
            raise SourceError("source_malformed")
        _hex(_HEX32_L, fields[4])   # gw
        _hex(_HEX8_L, fields[5])    # metric
        _hex(_HEX8_L, fields[6])    # refcnt
        _hex(_HEX8_L, fields[7])    # use
        flags = _hex(_HEX8_L, fields[8])
        interface = fields[9]
        if not interface:
            raise SourceError("source_malformed")
        if destination or dst_len:
            continue  # not the IPv6 default prefix
        if not flags & RTF_UP:
            continue  # inactive default rows are not observed routes
        routes.append({"interface": interface})
    return routes


def collect_default_route(reader: ProcReader) -> dict:
    """Active IPv4 and IPv6 default rows; unreadable IPv6 never grants IPv4-only OK.

    Both families must read successfully (stable, bounded, syntactically
    valid). An empty readable IPv6 table observes no IPv6 routes and is valid;
    unavailable, racy, oversize or malformed IPv6 input degrades the whole
    domain to UNKNOWN, so IPv4 facts alone can never silently grant it.
    """
    try:
        route_rows = _rows(reader.read_stable(ROUTE_FILE, MAX_ROUTE_BYTES), MAX_ROWS)
        ipv6_rows = _rows(reader.read_stable(IPV6_ROUTE_FILE, MAX_ROUTE_BYTES), MAX_ROWS)
        routes = _ipv4_default_routes(route_rows) + _ipv6_default_routes(ipv6_rows)
    except SourceError as error:
        return _domain("default_route", "UNKNOWN", (error.code,))
    return _domain("default_route", "OK", (), {"routes": routes})


def collect_systemd_presence(reader: ProcReader) -> dict:
    """PID 1 comm: one ASCII newline-terminated line, never normalized.

    Exactly ``systemd`` → present; any other valid readable init → unsupported
    fact, never a guessed identity. Padded (leading/trailing whitespace),
    multiline, non-ASCII, incomplete (no final newline) or over-length comm
    content is malformed → UNKNOWN; the fixed code never erases already-
    collected facts of other domains. Internal characters are not restricted
    (a real comm can contain odd bytes); only kernel-impossible shapes are
    rejected.
    """
    try:
        data = reader.read_stable(INIT_COMM_FILE, MAX_INIT_COMM_BYTES)
    except SourceError as error:
        return _domain("systemd_presence", "UNKNOWN", (error.code,))
    if not data.endswith(b"\n"):
        return _domain("systemd_presence", "UNKNOWN", ("source_malformed",))
    body = data[:-1]
    if not body or len(body) > 15:  # TASK_COMM_LEN semantics: NUL + 15 chars
        return _domain("systemd_presence", "UNKNOWN", ("source_malformed",))
    if b"\n" in body:
        return _domain("systemd_presence", "UNKNOWN", ("source_malformed",))  # multiline
    if body.strip() != body:
        return _domain("systemd_presence", "UNKNOWN", ("source_malformed",))  # padded
    try:
        comm = body.decode("ascii", errors="strict")
    except UnicodeDecodeError:
        return _domain("systemd_presence", "UNKNOWN", ("source_malformed",))
    # present=True only for the exact comm; no strip, no alphabet invention.
    return _domain("systemd_presence", "OK", (), {"present": comm == "systemd"})


def collect_observation(reader: ProcReader) -> dict:
    """Collect the three passive domains; unobserved domains stay absent.

    Each domain fails closed independently with a fixed SourceError code, so
    one domain's decode failure can never erase another domain's already-known
    facts (for example a socket conflict) via the outer catch.
    """
    results = (
        collect_listening_ports(reader),
        collect_default_route(reader),
        collect_systemd_presence(reader),
    )
    observed: dict = {}
    provenance: dict = {}
    for result in results:
        domain = result["domain"]
        provenance[domain] = {
            "status": result["status"],
            "notes": result["notes"],
            "source": NOTE_SOURCES[domain],
        }
        if result["status"] == "OK" and result["value"] is not None:
            observed[domain] = result["value"]
    return {"observed": observed, "provenance": provenance}


def _reject(code: str) -> dict:
    """Fixed rejection with no inspection, no host data and no authority."""
    return {
        "contract": CONTRACT,
        "outcome": "BLOCKED",
        "code": code,
        "profile": None,
        "invocation": None,
        "collected": False,
        "observed_domains": [],
        "unobserved_domains": list(UNOBSERVED_DOMAINS),
        "disclaimers": list(DISCLAIMERS),
        "launch_authorized": False,
        "authentication_change_authorized": False,
        "migration_authorized": False,
        "management_ready": False,
        "routing_verified": False,
        "actual_host_inspection_authorized": False,
    }


def collect_preflight(profile, invocation, *, platform=None, reader=None) -> dict:
    """Explicit collect only. Returns a bounded report; never leaks host data."""
    if platform is None:
        platform = sys.platform
    if not isinstance(platform, str) or not platform.startswith("linux"):
        return _reject("non_linux_platform_unsupported")
    if (profile, invocation) not in (("DIRECT-SERVER", "direct"), ("LOCAL-DOCKER", "local")):
        return _reject("unsupported_profile_or_invocation")
    if reader is None:
        reader = ProcReader()
    try:
        collected = collect_observation(reader)
    except Exception:
        # Fixed code only: exception text, host paths and host data never leak.
        return _reject("collection_failed")

    observed = collected["observed"]
    result = evaluate_topology(observed, profile, invocation)
    domains = result.get("domains", {})
    # F3: unknown_domains is always derived from the canonical per-domain
    # statuses, even on CONFLICT where the frozen evaluator omits the key. The
    # evaluator itself stays byte-unchanged.
    unknown_domains = sorted(d for d, status in domains.items() if status == "UNKNOWN")
    return {
        "contract": CONTRACT,
        "evaluation_contract": result.get("contract"),
        "outcome": result["outcome"],
        "code": result["code"],
        "profile": profile,
        "invocation": invocation,
        "collected": True,
        "domains": domains,
        "conflicts": result.get("conflicts", []),
        "diagnostics": result.get("diagnostics", []),
        "unknown_domains": unknown_domains,
        "observed_domains": sorted(observed),
        "unobserved_domains": list(UNOBSERVED_DOMAINS),
        "domain_provenance": collected["provenance"],
        "disclaimers": list(DISCLAIMERS),
        "launch_authorized": False,
        "authentication_change_authorized": False,
        "migration_authorized": False,
        "management_ready": False,
        "routing_verified": False,
        "actual_host_inspection_authorized": False,
    }


def _parse_args(argv):
    """Minimal fixed-flag parser. Never echoes unknown or extra input."""
    parsed = {"--collect": False, "--profile": None, "--invocation": None,
              "--help": False, "unknown": []}
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("--help", "-h"):
            parsed["--help"] = True
        elif token == "--collect":
            parsed["--collect"] = True
        elif token in ("--profile", "--invocation"):
            if i + 1 >= len(argv):
                parsed["unknown"].append(token)  # missing value: fixed rejection
                i += 1
                continue
            parsed[token] = argv[i + 1]
            i += 2
            continue
        else:
            parsed["unknown"].append(token)
        i += 1
    return parsed


def main(argv=None) -> int:
    """CLI: no arguments or --help read nothing; collection needs explicit flags.

    Exit contract (settled, F5): usage/no-inspection paths exit 0; BLOCKED
    exits 2; CONFLICT exits 1; UNKNOWN exits 3; a hypothetical PASS_SCOPED
    would exit 0 without granting any authority.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    parsed = _parse_args(argv)

    if parsed["--help"] or not argv:
        print(__doc__.strip().splitlines()[0])
        print("usage: python -m scripts.management_topology_collector")
        print("       --collect --profile {DIRECT-SERVER|LOCAL-DOCKER}")
        print("       --invocation {direct|local}")
        print("Read-only Linux passive inspection. With no arguments nothing is read.")
        return 0

    if not parsed["--collect"]:
        # No inspection: an invocation without --collect reads nothing, even
        # when stray tokens are present. Fixed message, exit 0.
        print("collection requires the explicit --collect flag; nothing was read")
        return 0

    if parsed["unknown"]:
        return _emit(_reject("unsupported_argument"))

    report = collect_preflight(parsed["--profile"], parsed["--invocation"])
    return _emit(report)


def _emit(report: dict) -> int:
    """Print the bounded report only; fixed keys, no host data; settled exit code."""
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return EXIT_CODES.get(report.get("outcome"), 2)


if __name__ == "__main__":
    raise SystemExit(main())