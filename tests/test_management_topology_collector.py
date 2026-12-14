"""Focused tests for the read-only Linux coexistence preflight collector.

Every socket/route/init fact here comes from owned fake-proc trees under
``tmp_path`` or from synthetic stub readers; nothing touches the real ``/proc``
and no test performs a subprocess, network access or mutation. The unchanged
population in ``tests/test_management_topology_preflight.py`` covers the
evaluator; this file covers only the collector adapter, its CLI gate and its
privacy contract.

Correction increment 2026-12-14 (independent review F1-F5): socket files now
require their exact kernel header row, all numeric fields are strict
ASCII-hex of the kernel's exact width, the route parser never treats a data
row as a header, PID 1 comm is never normalized, per-domain failures cannot
erase other domains' known facts, ``unknown_domains`` is derived from canonical
per-domain statuses even on CONFLICT, and the CLI exit contract is settled
(usage/no-inspection 0, BLOCKED 2, CONFLICT 1, UNKNOWN 3). The exit-code
expectation changes below are disclosed expectation changes for the settled
contract — they do not weaken any fact or privacy oracle.

Format-correction increment 2026-12-14 (post-review REJECT): the route
fixtures previously encoded a wrong oracle — every numeric column as 8 hex
digits and IPv6 as uppercase hex. The authoritative PUBLIC Linux v6.6
sources (fib_trie.c ``fib_route_seq_show`` lines 2967-3027; ip6_fib.c
``ipv6_route_native_seq_show`` lines 2528-2559, frozen under
docs/web-control-centre/topology-collector-20261214/) show Flags is ``%04X``
(4..8 digits), RefCnt/Metric/MTU are ``%d`` and Use/Window/IRTT ``%u``
canonical decimals, rows are padded to width 127, and the IPv6 family is
lowercase hex. Fixtures were corrected to the real emitter grammar; the
literal-format regressions below are written directly from the printf format
strings and are not derived from the shared helpers. The earlier 134-passed
result described a fixture oracle that did not match real kernel output and
is recorded as REJECTED source grammar, not as qualified evidence.
"""
import json
import sys

import pytest

# Retargeted 2026-12-14 to the canonical packaged module (installed-command
# slice); the scripts/ entry is now a compatibility reexport wrapper.
from nexus.management import topology_collector as collector
from nexus.management.topology_collector import (
    CONTRACT,
    EXIT_CODES,
    MAX_INIT_COMM_BYTES,
    MAX_ROUTE_BYTES,
    MAX_SOCKET_BYTES,
    ProcReader,
    SourceError,
    collect_default_route,
    collect_listening_ports,
    collect_preflight,
    collect_systemd_presence,
    main,
)
from nexus.management.topology_preflight import (
    DOMAINS,
    MANAGEMENT_PORT,
    evaluate_topology,
)

# Kernel v6.6 SEQ_START_TOKEN header rows, verbatim layout:
# tcp4_seq_show / udp4_seq_show label the remote column "rem_address";
# tcp6_seq_show / IPV6_SEQ_DGRAM_HEADER label it "remote_address".
TCP_HEADER = ("  sl  local_address rem_address   st tx_queue "
              "rx_queue tr tm->when retrnsmt   uid  timeout inode")
TCP6_HEADER = ("  sl  local_address "
               "remote_address                        "
               "st tx_queue rx_queue tr tm->when retrnsmt"
               "   uid  timeout inode")
UDP_HEADER = ("   sl  local_address rem_address   st tx_queue "
              "rx_queue tr tm->when retrnsmt   uid  timeout "
              "inode ref pointer drops")
UDP6_HEADER = ("  sl  local_address "
               "remote_address                        "
               "st tx_queue rx_queue tr tm->when retrnsmt"
               "   uid  timeout inode ref pointer drops")
# net/route header (fib_route_seq_show): "Gateway" and "Mask" carry the
# kernel's trailing padding; the parser validates the exact label list.
ROUTE_HEADER = ("Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\t"
                "Metric\tMask\t\tMTU\tWindow\tIRTT")

V6_ZERO_REMOTE = "0" * 32 + ":0000"  # kernel prints ::/0 endpoints in 4x%08X


def _tcp_row(local_hex: str, state_hex: str = "0A", remote: str = "00000000:0000"):
    return (f"   0: {local_hex} {remote} {state_hex} "
            "00000000:00000000 00:00000000 00000000 1000        0 "
            "123456 1 0000000000000 100 0 0 10 0")


def _udp_row(local_hex: str, state_hex: str = "07", remote: str = "00000000:0000"):
    return (f"   0: {local_hex} {remote} {state_hex} "
            "00000000:00000000 00:00000000 00000000 1000        0 "
            "123457 1 0 200020 1")


# net/route data rows (fib_route_seq_show): the emitter prints
# "%s\t%08X\t%08X\t%04X\t%d\t%u\t%d\t%08X\t%d\t%u\t%u" and then
# seq_setwidth(127)/seq_pad pads every row with trailing spaces to width 127.
# Flags is %04X (4..8 digits); RefCnt/Use/Metric/MTU/Window/IRTT are decimal.
def _route_row(destination: str, flags: str, mask: str, interface: str = "eth0") -> str:
    row = (f"{interface}\t{destination}\t00000000\t{flags}\t0\t0\t100\t"
           f"{mask}\t1500\t15000\t30")
    return row + " " * (127 - len(row))  # seq_pad to width 127


# net/ipv6_route data rows (ipv6_route_native_seq_show): the emitter prints
# "%pi6 %02x" dst/plen, "%pi6 %02x" src/plen, "%pi6" gateway, then
# " %08x %08x %08x %08x %8s" — all lowercase hex; %8s right-aligns the name.
def _ipv6_route_row(dst: str, dst_len: str, flags: str, interface: str = "eth0") -> str:
    return (f"{dst} {dst_len} "
            f"{'0' * 32} 00 "
            f"{'0' * 32} 0000000a 00000000 00000000 {flags} {interface:>8}")


def make_proc(tmp_path, **files) -> ProcReader:
    """Write owned fake-proc files and return a real ProcReader over them."""
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return ProcReader(str(tmp_path))


class StubReader:
    """Synthetic reader for error injection (race variants, row limits).

    Mirrors the real reader contract: ``read_stable`` reads twice and fails
    closed on differing bytes, so variants model genuinely racy sources.
    """

    def __init__(self, files, variants=None):
        self.files = dict(files)
        self.variants = variants or {}
        self.calls = {}

    def read_bounded(self, relative, limit):
        if relative not in self.files and relative not in self.variants:
            raise SourceError("source_unavailable")
        data = self.files.get(relative, b"")
        if relative in self.variants:
            index = self.calls.get(relative, 0) % len(self.variants[relative])
            data = self.variants[relative][index]
        self.calls[relative] = self.calls.get(relative, 0) + 1
        if len(data) > limit:
            raise SourceError("source_too_large")
        return data

    def read_stable(self, relative, limit):
        first = self.read_bounded(relative, limit)
        second = self.read_bounded(relative, limit)
        if first != second:
            raise SourceError("source_unstable")
        return first


# --------------------------------------------------------------------------
# socket occupancy: the real adapter reads owned proc files
# --------------------------------------------------------------------------

def test_tcp_listen_rows_and_udp_rows_occupy_ports_without_identity(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row("0100007F:0050") + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n"
                         + _tcp_row("00" * 15 + "01:01BB", remote=V6_ZERO_REMOTE) + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n" + _udp_row("00000000:0035") + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n"
                         + _udp_row("00" * 15 + "01:0035", remote=V6_ZERO_REMOTE) + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "OK"
    ports = [entry["port"] for entry in result["value"]]
    assert ports == sorted({0x50, 0x1BB, 53})
    for entry in result["value"]:
        assert entry["process"] is None  # never an identity guess


def test_tcp_non_listen_rows_do_not_occupy_service_ports(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row("0100007F:0050", "01") + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "OK"
    assert result["value"] == []  # ESTABLISHED is not a listening occupant


def test_udp_rows_count_as_bound_in_any_state(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n" + _udp_row("00000000:1F90", "07") + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n"
                         + _udp_row("00" * 15 + "01:0035", "01", remote=V6_ZERO_REMOTE) + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "OK"
    assert {entry["port"] for entry in result["value"]} == {0x1F90, 0x35}


def test_management_port_occupied_yields_unattributed_conflict(tmp_path):
    occupied = f"{MANAGEMENT_PORT:04X}"
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row("00000000:" + occupied) + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "OK"
    entry = next(e for e in result["value"] if e["port"] == MANAGEMENT_PORT)
    assert entry["process"] is None  # owner is UNATTRIBUTED, never synthetic
    assert result["notes"] == ["management_port_owner_unattributed"]

    observed = {"listening_ports": result["value"]}
    evaluation = evaluate_topology(observed, "DIRECT-SERVER", "direct")
    assert evaluation["outcome"] == "CONFLICT"
    # the legacy reason name is kept as-is; no synthetic owner is invented
    assert evaluation["conflicts"] == ["management_port_occupied_by_other_listener"]
    assert all(entry["process"] is None for entry in result["value"])


def test_unavailable_socket_file_is_unknown_not_empty_ok(tmp_path):
    reader = make_proc(tmp_path, **{"net/tcp": (TCP_HEADER + "\n").encode()})
    result = collect_listening_ports(reader)  # tcp6/udp/udp6 absent
    assert result["status"] == "UNKNOWN"
    assert result["value"] is None
    assert result["notes"] == ["source_unavailable"]


def test_malformed_socket_row_is_unknown(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + "   0: zzzz:0050 00000000:0000 0A x\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_racy_socket_read_is_unknown(tmp_path):
    reader = StubReader(
        {"net/tcp": (TCP_HEADER + "\n").encode(),
         "net/tcp6": (TCP6_HEADER + "\n").encode(),
         "net/udp": (UDP_HEADER + "\n").encode(),
         "net/udp6": (UDP6_HEADER + "\n").encode()},
        variants={"net/tcp": [b"a\n", b"b\n"]},
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_unstable"]


def test_oversize_and_row_limit_socket_sources_are_unknown(tmp_path):
    oversize = StubReader({"net/tcp": b"x" * (MAX_SOCKET_BYTES + 1)})
    result = collect_listening_ports(oversize)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_too_large"]

    # Row-budget probe: synthetic filler rows exercise the row budget
    # independently of the byte budget. The budget check inside _rows fires
    # before any header/row validation, so content syntax is irrelevant here;
    # real kernel rows are 30+ bytes and would hit the byte limit first.
    filler = b"0 0:50 0:0 0A\n"
    assert len(filler) * (collector.MAX_ROWS + 1) <= MAX_SOCKET_BYTES
    many = StubReader({"net/tcp": filler * (collector.MAX_ROWS + 1)})
    result = collect_listening_ports(many)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_row_limit_exceeded"]


def test_proc_reader_refuses_undeclared_and_traversal_paths(tmp_path):
    reader = ProcReader(str(tmp_path))
    for relative in ("1/self/environ", "../../etc/passwd", "net/route/../route"):
        with pytest.raises(SourceError) as excinfo:
            reader.read_bounded(relative, 256)
        assert excinfo.value.code == "source_not_declared"


# --------------------------------------------------------------------------
# F1 regressions: every socket file must open with its kernel header row
# --------------------------------------------------------------------------

def test_f1_empty_socket_file_is_unknown_not_empty_ok(tmp_path):
    # Probe A1: zero-byte files are malformed, never "no listeners".
    reader = make_proc(
        tmp_path,
        **{"net/tcp": b"", "net/tcp6": b"", "net/udp": b"", "net/udp6": b""},
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "UNKNOWN"
    assert result["value"] is None
    assert result["notes"] == ["source_malformed"]


def test_f1_headerless_socket_file_is_unknown(tmp_path):
    # A data row where the kernel header must be: malformed, not empty-OK.
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (_tcp_row("00000000:0050") + "\n").encode(),  # data, no header
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f1_duplicate_header_row_midfile_is_unknown(tmp_path):
    # Header tokens reappearing after data rows are duplicate/misplaced.
    body = (TCP_HEADER + "\n" + _tcp_row("00000000:0050") + "\n" + TCP_HEADER + "\n")
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": body.encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f1_wrong_family_header_label_is_unknown(tmp_path):
    # The remote-column label family is swapped between files: the v6 header
    # (remote_address) in a v4 file and the v4 header (rem_address) in a v6
    # file are both misplaced labels, not valid kernel syntax.
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP6_HEADER + "\n").encode(),  # v6 label in a v4 file
            "net/tcp6": (TCP_HEADER + "\n").encode(),  # v4 label in a v6 file
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f1_wide_state_and_port_fields_are_unknown(tmp_path):
    # Probes B1/B2: kernel prints %02X state and %04X port; wider fields
    # (state 0000000A, port 00050) are malformed, not tolerated values.
    wide_state = ("   0: 00000000:0050 00000000:0000 0000000A "
                  "00000000:00000000 00:00000000 00000000 1000        0 "
                  "123456 1 0 100 0 0 10 0")
    wide_port = ("   0: 00000000:00050 00000000:0000 0A "
                 "00000000:00000000 00:00000000 00000000 1000        0 "
                 "123456 1 0 100 0 0 10 0")
    for bad_row in (wide_state, wide_port):
        reader = make_proc(
            tmp_path,
            **{
                "net/tcp": (TCP_HEADER + "\n" + bad_row + "\n").encode(),
                "net/tcp6": (TCP6_HEADER + "\n").encode(),
                "net/udp": (UDP_HEADER + "\n").encode(),
                "net/udp6": (UDP6_HEADER + "\n").encode(),
            },
        )
        result = collect_listening_ports(reader)
        assert result["status"] == "UNKNOWN"
        assert result["notes"] == ["source_malformed"]


def test_socket_row_below_12_field_floor_is_unknown(tmp_path):
    # Reviewer S1: a well-formed header plus a 4-token row whose first four
    # tokens are valid kernel syntax must degrade to UNKNOWN, never OK —
    # every data row carries the 12-token common kernel prefix (sl..inode).
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + "0: 0100007F:0050 00000000:0000 0A\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
        },
    )
    result = collect_listening_ports(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]
    assert result["value"] is None


# --------------------------------------------------------------------------
# default route: IPv4 + IPv6, no IPv4-only domain grant
# --------------------------------------------------------------------------

def test_single_ipv4_default_route_is_ok(tmp_path):
    # F2 correction: an empty but READABLE IPv6 table is a valid observation
    # of no IPv6 routes — this OK comes from both families having read
    # successfully, not from IPv4 facts alone.
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000") + "\n"
                          + _route_row("0100A8C0", "00000003", "FFFFFF00", "wlan0") + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"routes": [{"interface": "eth0"}]}
    evaluation = evaluate_topology({"default_route": result["value"]}, "DIRECT-SERVER", "direct")
    assert evaluation["domains"]["default_route"] == "OK"


def test_dual_stack_defaults_are_ambiguous_not_silently_ok(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000") + "\n").encode(),
            "net/ipv6_route": (_ipv6_route_row("0" * 32, "00", "00000003") + "\n").encode(),
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert len(result["value"]["routes"]) == 2  # no dedupe across families
    evaluation = evaluate_topology({"default_route": result["value"]}, "DIRECT-SERVER", "direct")
    assert evaluation["outcome"] == "CONFLICT"
    assert "ambiguous_default_route" in evaluation["conflicts"]


def test_duplicate_ipv4_default_rows_are_not_deduped(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000", "eth0") + "\n"
                          + _route_row("00000000", "0003", "00000000", "eth0") + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert len(result["value"]["routes"]) == 2
    evaluation = evaluate_topology({"default_route": result["value"]}, "DIRECT-SERVER", "direct")
    assert "ambiguous_default_route" in evaluation["conflicts"]


def test_ipv6_route_unavailable_never_grants_ok_from_ipv4_alone(tmp_path):
    reader = make_proc(
        tmp_path,
        **{"net/route": (ROUTE_HEADER + "\n"
                         + _route_row("00000000", "0003", "00000000") + "\n").encode()},
    )  # net/ipv6_route absent: unreadable, unlike the empty-readable F2 case
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_unavailable"]
    assert result["value"] is None


def test_malformed_ipv6_route_is_unknown(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000") + "\n").encode(),
            "net/ipv6_route": ("0" * 32 + " 00 0\n").encode(),  # too few fields
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_ipv6_default_requires_zero_prefix_and_active_flags(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n").encode(),
            "net/ipv6_route": (
                _ipv6_route_row("0" * 32, "01", "00000003") + "\n"      # plen 1: not default
                + _ipv6_route_row("0" * 31 + "1", "00", "00000003") + "\n"  # non-zero dst
                + _ipv6_route_row("0" * 32, "00", "00000002") + "\n"    # no RTF_UP
                + _ipv6_route_row("0" * 32, "00", "00000003", "eth1") + "\n"  # the default
            ).encode(),
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"routes": [{"interface": "eth1"}]}


def test_inactive_ipv4_default_row_is_not_observed(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0002", "00000000") + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"routes": []}
    evaluation = evaluate_topology({"default_route": result["value"]}, "DIRECT-SERVER", "direct")
    assert evaluation["domains"]["default_route"] == "UNKNOWN"  # empty list is UNKNOWN


def test_racy_route_read_is_unknown(tmp_path):
    reader = StubReader(
        {"net/route": (ROUTE_HEADER + "\n").encode(),
         "net/ipv6_route": b""},
        variants={"net/route": [b"x\n", b"y\n"]},
    )
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_unstable"]


def test_oversize_route_source_is_unknown(tmp_path):
    reader = StubReader({"net/route": b"x" * (MAX_ROUTE_BYTES + 1)})
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_too_large"]


# --------------------------------------------------------------------------
# F4 regressions: header only at row 0, exact 11-column schema, strict hex
# --------------------------------------------------------------------------

def test_f4_interface_named_iface_on_data_row_is_kept(tmp_path):
    # Probe B5: an interface literally named "Iface" is data, never a header.
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000", "Iface") + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"routes": [{"interface": "Iface"}]}


def test_f4_route_without_header_row_is_unknown(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (_route_row("00000000", "0003", "00000000") + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f4_route_empty_file_is_unknown(tmp_path):
    # Unlike net/ipv6_route (headerless by design), net/route requires its
    # kernel header row; an empty file has none.
    reader = make_proc(
        tmp_path,
        **{"net/route": b"", "net/ipv6_route": b""},
    )
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f4_route_rows_with_wrong_column_counts_are_unknown(tmp_path):
    # Probes B3/B4/B6: 10 or 12 whitespace-separated columns instead of the
    # kernel's 11-column schema are malformed even when the values are
    # kernel-plausible decimals.
    short = "eth0\t00000000\t00000000\t0003\t0\t0\t100\t00000000\t1500\t15000"
    extra = ("eth0\t00000000\t00000000\t0003\t0\t0\t100\t00000000\t"
             "1500\t15000\t30\t0")
    for bad_row in (short, extra):
        reader = make_proc(
            tmp_path,
            **{
                "net/route": (ROUTE_HEADER + "\n" + bad_row + "\n").encode(),
                "net/ipv6_route": b"",
            },
        )
        result = collect_default_route(reader)
        assert result["status"] == "UNKNOWN"
        assert result["notes"] == ["source_malformed"]


def test_f4_non_default_route_rows_are_still_syntax_validated(tmp_path):
    # A non-default row with a malformed numeric column degrades the whole
    # domain; skipping it silently would hide corruption.
    bad = "eth0\t0000000G\t00000000\t0003\t0\t0\t100\tFFFFFFFF\t1500\t15000\t30"
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n" + bad + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f4_sign_and_prefix_hex_forms_are_rejected(tmp_path):
    # int(field, 16) alone would accept "+00000000", "-00000000" and
    # "0x00000000"; the strict ASCII-hex regex rejects all of them.
    for bad_dest in ("+00000000", "-00000000", "0x0000000"):
        reader = make_proc(
            tmp_path,
            **{
                "net/route": (ROUTE_HEADER + "\n"
                              + _route_row(bad_dest, "0003", "00000000") + "\n").encode(),
                "net/ipv6_route": b"",
            },
        )
        result = collect_default_route(reader)
        assert result["status"] == "UNKNOWN"
        assert result["notes"] == ["source_malformed"]


def test_f4_ipv6_prefix_length_out_of_range_is_unknown(tmp_path):
    # The kernel prints the IPv6 prefix length as %X (max 128); a value
    # above 128 is malformed even though it is syntactically hex.
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n").encode(),
            "net/ipv6_route": (_ipv6_route_row("0" * 32, "ff", "00000003") + "\n").encode(),
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


# --------------------------------------------------------------------------
# init presence
# --------------------------------------------------------------------------

def test_pid1_comm_systemd_is_present(tmp_path):
    reader = make_proc(tmp_path, **{"1/comm": b"systemd\n"})
    result = collect_systemd_presence(reader)
    assert result == {"domain": "systemd_presence", "status": "OK",
                      "notes": [], "value": {"present": True}}


def test_readable_non_systemd_init_is_absent_not_guessed(tmp_path):
    reader = make_proc(tmp_path, **{"1/comm": b"busybox init\n"})
    result = collect_systemd_presence(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"present": False}  # unsupported init, never guessed

    evaluation = evaluate_topology({"systemd_presence": result["value"]},
                                   "DIRECT-SERVER", "direct")
    assert "systemd_required_but_absent" in evaluation["conflicts"]


def test_unreadable_pid1_comm_is_unknown(tmp_path):
    reader = make_proc(tmp_path)  # 1/comm absent
    result = collect_systemd_presence(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_unavailable"]


def test_empty_pid1_comm_is_unknown(tmp_path):
    reader = make_proc(tmp_path, **{"1/comm": b"\n"})
    result = collect_systemd_presence(reader)
    assert result["status"] == "UNKNOWN"


def test_pid1_comm_beyond_limit_is_unknown(tmp_path):
    reader = make_proc(tmp_path, **{"1/comm": b"s" * (MAX_INIT_COMM_BYTES + 1)})
    result = collect_systemd_presence(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_too_large"]


# --------------------------------------------------------------------------
# F-init regressions: strict one-line ASCII comm, never normalized
# --------------------------------------------------------------------------

def test_f_init_padded_comm_is_unknown_not_normalized(tmp_path):
    # Probe B7: whitespace padding is malformed; " systemd" must never be
    # stripped to a false systemd presence.
    for padded in (b" systemd\n", b"systemd \n", b"\tsystemd\n"):
        reader = make_proc(tmp_path, **{"1/comm": padded})
        result = collect_systemd_presence(reader)
        assert result["status"] == "UNKNOWN"
        assert result["notes"] == ["source_malformed"]
        assert result["value"] is None


def test_f_init_multiline_comm_is_unknown(tmp_path):
    reader = make_proc(tmp_path, **{"1/comm": b"systemd\nextra\n"})
    result = collect_systemd_presence(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f_init_non_ascii_comm_is_unknown(tmp_path):
    reader = make_proc(tmp_path, **{"1/comm": b"syst\xe9m\n"})
    result = collect_systemd_presence(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f_init_unterminated_comm_is_unknown(tmp_path):
    # No final newline: an incomplete read is malformed, not a valid comm.
    reader = make_proc(tmp_path, **{"1/comm": b"systemd"})
    result = collect_systemd_presence(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


def test_f_init_overlong_body_is_unknown(tmp_path):
    # TASK_COMM_LEN semantics: NUL + 15 chars; 16 characters are malformed
    # even though the line is newline-terminated and within the byte budget.
    reader = make_proc(tmp_path, **{"1/comm": b"x" * 16 + b"\n"})
    result = collect_systemd_presence(reader)
    assert result["status"] == "UNKNOWN"
    assert result["notes"] == ["source_malformed"]


# --------------------------------------------------------------------------
# end-to-end collect_preflight through the canonical evaluator
# --------------------------------------------------------------------------

def test_collect_preflight_evaluates_collected_facts_and_leaves_rest_unknown(tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row(f"00000000:{MANAGEMENT_PORT:04X}") + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000") + "\n").encode(),
            "net/ipv6_route": b"",
            "1/comm": b"systemd\n",
        },
    )
    report = collect_preflight("DIRECT-SERVER", "direct", platform="linux", reader=reader)
    assert report["contract"] == CONTRACT
    assert report["collected"] is True
    assert report["domains"]["listening_ports"] == "CONFLICT"
    assert report["domains"]["default_route"] == "OK"
    assert report["domains"]["systemd_presence"] == "OK"
    # F3: the frozen evaluator omits unknown_domains on CONFLICT; the report
    # must still derive it from the canonical per-domain statuses.
    expected_unknown = sorted(d for d, status in report["domains"].items()
                              if status == "UNKNOWN")
    assert report["unknown_domains"] == expected_unknown
    assert expected_unknown  # non-empty: unobserved domains stay UNKNOWN on CONFLICT
    assert "listening_ports" not in report["unknown_domains"]  # it is CONFLICT, not UNKNOWN
    assert report["observed_domains"] == ["default_route", "listening_ports",
                                          "systemd_presence"]
    assert report["unobserved_domains"] == [
        d for d in DOMAINS if d not in ("listening_ports", "default_route", "systemd_presence")]
    for flag in ("launch_authorized", "authentication_change_authorized",
                 "migration_authorized", "management_ready", "routing_verified",
                 "actual_host_inspection_authorized"):
        assert report[flag] is False


def test_f3_unknown_domains_populated_even_on_conflict(tmp_path):
    # Probe D1: a known socket conflict must not hide the other domains'
    # UNKNOWN status behind an empty unknown_domains list.
    occupied = f"{MANAGEMENT_PORT:04X}"
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row(f"00000000:{occupied}") + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
            # route and init deliberately unreadable -> UNKNOWN domains remain
        },
    )
    report = collect_preflight("DIRECT-SERVER", "direct", platform="linux", reader=reader)
    assert report["outcome"] == "CONFLICT"
    assert report["domains"]["listening_ports"] == "CONFLICT"
    assert report["unknown_domains"] != []
    for domain in report["unknown_domains"]:
        assert report["domains"][domain] == "UNKNOWN"
    assert set(report["unknown_domains"]) >= {
        "default_route", "systemd_presence", "dns_topology", "firewall_backends"}


def test_collect_preflight_unknown_domains_are_absent_from_observation(tmp_path):
    reader = make_proc(tmp_path)  # nothing readable
    report = collect_preflight("LOCAL-DOCKER", "local", platform="linux", reader=reader)
    assert report["collected"] is True
    assert report["observed_domains"] == []
    assert report["outcome"] == "UNKNOWN"
    assert report["code"] == "insufficient_observation"
    # every unobserved domain must be UNKNOWN, never invented as empty/success
    for domain in DOMAINS:
        assert report["domains"][domain] == "UNKNOWN"


def test_decode_failure_does_not_erase_known_socket_conflict(tmp_path):
    # The outer catch must not swallow a per-domain SourceError: a malformed
    # init source yields UNKNOWN for init while the socket conflict survives.
    occupied = f"{MANAGEMENT_PORT:04X}"
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row(f"00000000:{occupied}") + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
            "net/route": (ROUTE_HEADER + "\n").encode(),
            "net/ipv6_route": b"",
            "1/comm": b"\xff\xfe\n",  # non-ASCII: per-domain UNKNOWN only
        },
    )
    report = collect_preflight("DIRECT-SERVER", "direct", platform="linux", reader=reader)
    assert report["outcome"] == "CONFLICT"
    assert report["domains"]["listening_ports"] == "CONFLICT"
    assert report["domains"]["systemd_presence"] == "UNKNOWN"
    assert report["domain_provenance"]["systemd_presence"]["notes"] == ["source_malformed"]
    assert report["conflicts"] == ["management_port_occupied_by_other_listener"]


def test_non_linux_platform_is_rejected_without_inspection():
    spy = StubReader({})

    def unexpected(*args, **kwargs):  # pragma: no cover - must never run
        raise AssertionError("reader constructed without --collect")

    spy.read_bounded = unexpected
    spy.read_stable = unexpected
    report = collect_preflight("DIRECT-SERVER", "direct", platform="win32", reader=spy)
    assert report == collector._reject("non_linux_platform_unsupported")
    assert report["collected"] is False


def test_unsupported_profile_invocation_is_rejected_without_inspection():
    spy = StubReader({})

    def unexpected(*args, **kwargs):  # pragma: no cover - must never run
        raise AssertionError("reader constructed without --collect")

    spy.read_bounded = unexpected
    spy.read_stable = unexpected
    for profile, invocation in (("DIRECT-SERVER", "ssh"), ("LOCAL-DOCKER", "direct"),
                                ("SERVER-DOCKER", "local"), (None, None)):
        report = collect_preflight(profile, invocation, platform="linux", reader=spy)
        assert report == collector._reject("unsupported_profile_or_invocation")
        assert report["collected"] is False


def test_unexpected_collection_failure_is_a_fixed_code_without_host_data(tmp_path):
    class BrokenReader:
        def read_stable(self, relative, limit):
            raise RuntimeError("/proc/net/tcp owner 4242 secret-value")

    report = collect_preflight("DIRECT-SERVER", "direct", platform="linux",
                               reader=BrokenReader())
    assert report["outcome"] == "BLOCKED"
    assert report["code"] == "collection_failed"
    assert report["collected"] is False
    assert "4242" not in json.dumps(report)
    assert "secret-value" not in json.dumps(report)
    assert "/proc" not in json.dumps(report)


# --------------------------------------------------------------------------
# CLI gate: no arguments, --help or bare invocations read nothing (exit 0)
# --------------------------------------------------------------------------

def test_cli_no_arguments_or_help_read_nothing(capsys, monkeypatch):
    def throw(*a, **k):  # pragma: no cover - must never run
        raise AssertionError("reader constructed without --collect")

    monkeypatch.setattr(collector, "ProcReader", throw)
    for argv in ([], ["--help"], ["-h"],
                 ["--profile", "DIRECT-SERVER"],
                 ["--profile", "DIRECT-SERVER", "--invocation"]):
        # Invocations without --collect (or with an incomplete flag) return
        # without inspecting: the throwing ProcReader proves none is built.
        # F5: usage/no-inspection paths exit 0.
        assert main(argv) == 0
    out = capsys.readouterr().out
    assert "usage" in out  # fixed usage text for no-args/help paths


def test_cli_collect_without_profile_is_blocked_not_silent(capsys, monkeypatch):
    def throw(*a, **k):  # pragma: no cover - must never run
        raise AssertionError("reader constructed for incomplete collect request")

    monkeypatch.setattr(collector, "ProcReader", throw)
    # F5 expectation change (disclosed): "--collect" with no profile or
    # invocation is an invalid collect request, so it is BLOCKED (exit 2)
    # with a fixed rejection report — never a silent 0. No reader is built.
    assert main(["--collect"]) == 2
    report = json.loads(capsys.readouterr().out.strip())
    assert report["outcome"] == "BLOCKED"
    assert report["collected"] is False


# --------------------------------------------------------------------------
# F5 regressions: settled CLI exit contract
# --------------------------------------------------------------------------

def test_f5_blocked_exits_2(capsys, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    assert main(["--collect", "--profile", "DIRECT-SERVER", "--invocation", "direct"]) == 2
    report = json.loads(capsys.readouterr().out.strip())
    assert report["outcome"] == "BLOCKED"
    assert report["code"] == "non_linux_platform_unsupported"

    # unsupported arguments are BLOCKED too
    assert main(["--collect", "--bogus"]) == 2
    report = json.loads(capsys.readouterr().out.strip())
    assert report["code"] == "unsupported_argument"


def test_f5_conflict_exits_1(capsys, monkeypatch, tmp_path):
    occupied = f"{MANAGEMENT_PORT:04X}"
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row(f"00000000:{occupied}") + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000") + "\n").encode(),
            "net/ipv6_route": b"",
            "1/comm": b"systemd\n",
        },
    )
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(collector, "ProcReader", lambda *a, **k: reader)
    assert main(["--collect", "--profile", "DIRECT-SERVER", "--invocation", "direct"]) == 1
    report = json.loads(capsys.readouterr().out.strip())
    assert report["outcome"] == "CONFLICT"
    assert "management_port_occupied_by_other_listener" in report["conflicts"]


def test_f5_unknown_exits_3(capsys, monkeypatch):
    reader = StubReader({})  # nothing readable: all observed domains UNKNOWN
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(collector, "ProcReader", lambda *a, **k: reader)
    assert main(["--collect", "--profile", "LOCAL-DOCKER", "--invocation", "local"]) == 3
    report = json.loads(capsys.readouterr().out.strip())
    assert report["outcome"] == "UNKNOWN"


def test_f5_pass_scoped_would_exit_0_without_authority():
    # Hypothetical mapping only: PASS_SCOPED is unreachable while seven
    # domains stay unobserved, but the contract must stay explicit and
    # grant nothing.
    assert EXIT_CODES["PASS_SCOPED"] == 0
    assert EXIT_CODES["CONFLICT"] == 1
    assert EXIT_CODES["UNKNOWN"] == 3
    assert EXIT_CODES["BLOCKED"] == 2


def test_cli_unsupported_arguments_are_rejected_without_reading(capsys, monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(collector, "ProcReader",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError(
                            "reader constructed for unsupported arguments")))
    for argv in (["--collect", "--profile", "DIRECT-SERVER", "--invocation", "ssh"],
                 ["--collect", "--profile", "DIRECT-SERVER", "--invocation", "direct",
                  "--extra", "x"],
                 ["--collect", "--bogus"]):
        # F5 expectation change (disclosed): BLOCKED exits 2, not 0.
        assert main(argv) == 2
        report = json.loads(capsys.readouterr().out.strip())
        assert report["code"] in ("unsupported_profile_or_invocation",
                                 "unsupported_argument")
        assert report["collected"] is False


def test_cli_collect_on_non_linux_reads_nothing(capsys, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(collector, "ProcReader",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError(
                            "reader constructed on non-linux platform")))
    # F5 expectation change (disclosed): BLOCKED exits 2, not 0.
    assert main(["--collect", "--profile", "DIRECT-SERVER", "--invocation", "direct"]) == 2
    report = json.loads(capsys.readouterr().out.strip())
    assert report["code"] == "non_linux_platform_unsupported"
    assert report["collected"] is False


def test_cli_collect_on_linux_calls_the_canonical_evaluator(capsys, monkeypatch, tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000") + "\n").encode(),
            "net/ipv6_route": b"",
            "1/comm": b"systemd\n",
        },
    )
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(collector, "ProcReader", lambda *a, **k: reader)
    # F5 expectation change (disclosed): all three observed domains OK but
    # seven domains unobserved -> UNKNOWN -> exit 3, never a silent 0.
    assert main(["--collect", "--profile", "DIRECT-SERVER", "--invocation", "direct"]) == 3
    report = json.loads(capsys.readouterr().out.strip())
    assert report["contract"] == CONTRACT
    assert report["collected"] is True
    assert report["domains"]["default_route"] == "OK"
    assert report["domains"]["systemd_presence"] == "OK"
    assert report["domains"]["listening_ports"] == "OK"
    # the report must carry exactly what the canonical evaluator produced
    observed = {"listening_ports": [], "default_route": {"routes": [{"interface": "eth0"}]},
                "systemd_presence": {"present": True}}
    expected = evaluate_topology(observed, "DIRECT-SERVER", "direct")
    assert report["outcome"] == expected["outcome"]
    assert report["code"] == expected["code"]
    assert report["domains"] == expected["domains"]


def test_cli_output_never_carries_host_data(capsys, monkeypatch, tmp_path):
    reader = make_proc(
        tmp_path,
        **{
            "net/tcp": (TCP_HEADER + "\n" + _tcp_row(f"00000000:{MANAGEMENT_PORT:04X}") + "\n").encode(),
            "net/tcp6": (TCP6_HEADER + "\n").encode(),
            "net/udp": (UDP_HEADER + "\n").encode(),
            "net/udp6": (UDP6_HEADER + "\n").encode(),
            "net/route": (ROUTE_HEADER + "\n"
                          + _route_row("00000000", "0003", "00000000", "SECRETIF") + "\n").encode(),
            "net/ipv6_route": b"",
            "1/comm": b"SECRETINIT\n",
        },
    )
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(collector, "ProcReader", lambda *a, **k: reader)
    # F5 expectation change (disclosed): CONFLICT exits 1, not 0.
    assert main(["--collect", "--profile", "DIRECT-SERVER", "--invocation", "direct"]) == 1
    text = capsys.readouterr().out
    assert "SECRETIF" not in text
    assert "SECRETINIT" not in text
    assert str(tmp_path) not in text
    assert "123456" not in text
    report = json.loads(text.strip())
    assert report["domain_provenance"]["listening_ports"]["notes"] == \
        ["management_port_owner_unattributed"]
    assert report["disclaimers"] == list(collector.DISCLAIMERS)


# --------------------------------------------------------------------------
# Literal kernel-format fixtures. These strings are written directly from the
# frozen PUBLIC v6.6 printf format strings — NOT derived from the shared
# helpers — so a helper regression cannot hide here:
#   fib_trie.c fib_route_seq_show (lines 2967-3027):
#     header  "%-127s\n" over "Iface\tDestination\tGateway \tFlags\tRefCnt\t"
#             "Use\tMetric\tMask\t\tMTU\tWindow\tIRTT"
#     row     "%s\t%08X\t%08X\t%04X\t%d\t%u\t%d\t%08X\t%d\t%u\t%u"
#     then    seq_setwidth(seq, 127) + seq_pad(seq, '\n') pads each row to
#             width 127 with trailing spaces.
#   ip6_fib.c ipv6_route_native_seq_show (lines 2528-2559):
#     "%pi6 %02x " dst/plen, "%pi6 %02x " src/plen, "%pi6" gw,
#     then " %08x %08x %08x %08x %8s\n" — all lowercase hex, no header row.
# --------------------------------------------------------------------------

LITERAL_V4_ROW = "eth0\t00000000\t00000000\t0003\t0\t0\t100\t00000000\t1500\t15000\t30"
LITERAL_V4_ROW_PADDED = LITERAL_V4_ROW + " " * (127 - len(LITERAL_V4_ROW))  # seq_pad

# Lowercase gateway fe80:: and lowercase-hex counters a, b, c; flags 0003 has
# RTF_UP, dst 0/0 is the default prefix; %8s right-aligns "eth0" in 8 columns.
LITERAL_V6_ROW = (
    "00000000000000000000000000000000 00 "
    "00000000000000000000000000000000 00 "
    "fe800000000000000000000000000000 "
    "0000000a 0000000b 0000000c 00000003     eth0"
)


def test_literal_kernel_format_v4_row_with_padding_is_accepted(tmp_path):
    # A row exactly as fib_route_seq_show emits it: decimal 100 metric,
    # %04X flags "0003", decimal counters, padded to width 127.
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n" + LITERAL_V4_ROW_PADDED + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"routes": [{"interface": "eth0"}]}


def test_literal_kernel_format_v6_lowercase_row_is_accepted(tmp_path):
    # A row exactly as ipv6_route_native_seq_show emits it: lowercase fe80
    # gateway and lowercase-hex counters a/b/c.
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n").encode(),
            "net/ipv6_route": (LITERAL_V6_ROW + "\n").encode(),
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"routes": [{"interface": "eth0"}]}


def test_literal_kernel_format_dual_default_is_ambiguous(tmp_path):
    # Both families carrying a kernel-format default row: the frozen
    # evaluator must report the conservative ambiguous-default conflict.
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n" + LITERAL_V4_ROW_PADDED + "\n").encode(),
            "net/ipv6_route": (LITERAL_V6_ROW + "\n").encode(),
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"
    assert result["value"] == {"routes": [{"interface": "eth0"},
                                          {"interface": "eth0"}]}
    evaluation = evaluate_topology({"default_route": result["value"]},
                                   "DIRECT-SERVER", "direct")
    assert evaluation["outcome"] == "CONFLICT"
    assert "ambiguous_default_route" in evaluation["conflicts"]


def test_literal_kernel_format_sign_and_hex_form_decorations_rejected(tmp_path):
    # %d/%u never emit "+", leading zeros or "0x"; each decorated decimal is
    # malformed even though int() alone would accept it.
    for bad_column in ("+100", "0100", "0x64"):
        row = f"eth0\t00000000\t00000000\t0003\t0\t0\t{bad_column}\t00000000\t1500\t15000\t30"
        reader = make_proc(
            tmp_path,
            **{
                "net/route": (ROUTE_HEADER + "\n" + row + "\n").encode(),
                "net/ipv6_route": b"",
            },
        )
        result = collect_default_route(reader)
        assert result["status"] == "UNKNOWN"
        assert result["notes"] == ["source_malformed"]


def test_literal_kernel_format_decimal_overflow_rejected(tmp_path):
    # %u is 32-bit unsigned: 4294967296 overflows; %d signed columns reject
    # a positive value in an unsigned column and vice versa.
    for column in ("4294967296", "-1"):
        row = f"eth0\t00000000\t00000000\t0003\t0\t0\t100\t00000000\t1500\t{column}\t30"
        reader = make_proc(
            tmp_path,
            **{
                "net/route": (ROUTE_HEADER + "\n" + row + "\n").encode(),
                "net/ipv6_route": b"",
            },
        )
        result = collect_default_route(reader)
        assert result["status"] == "UNKNOWN"
        assert result["notes"] == ["source_malformed"]


def test_literal_kernel_format_v6_uppercase_hex_rejected(tmp_path):
    # %pi6/%02x/%08x emit lowercase only; an uppercase gateway or counter is
    # not what the kernel emits and is malformed.
    upper_gw = (
        "00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 00 "
        "FE800000000000000000000000000000 "
        "0000000a 0000000b 0000000c 00000003     eth0"
    )
    upper_counter = (
        "00000000000000000000000000000000 00 "
        "00000000000000000000000000000000 00 "
        "fe800000000000000000000000000000 "
        "0000000A 0000000b 0000000c 00000003     eth0"
    )
    for row in (upper_gw, upper_counter):
        reader = make_proc(
            tmp_path,
            **{
                "net/route": (ROUTE_HEADER + "\n").encode(),
                "net/ipv6_route": (row + "\n").encode(),
            },
        )
        result = collect_default_route(reader)
        assert result["status"] == "UNKNOWN"
        assert result["notes"] == ["source_malformed"]


def test_literal_kernel_format_v4_flags_width_floor_is_enforced(tmp_path):
    # %04X emits at least 4 digits: a 3-digit flags field is not kernel
    # output, and 8 digits remains valid up to the 32-bit width.
    short_flags = "eth0\t00000000\t00000000\t003\t0\t0\t100\t00000000\t1500\t15000\t30"
    wide_flags = "eth0\t00000000\t00000000\t00000003\t0\t0\t100\t00000000\t1500\t15000\t30"
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n" + short_flags + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "UNKNOWN"  # 3-digit flags: below the %04X floor
    reader = make_proc(
        tmp_path,
        **{
            "net/route": (ROUTE_HEADER + "\n" + wide_flags + "\n").encode(),
            "net/ipv6_route": b"",
        },
    )
    result = collect_default_route(reader)
    assert result["status"] == "OK"  # 8-digit flags: within %04X..32-bit width
    assert result["value"] == {"routes": [{"interface": "eth0"}]}