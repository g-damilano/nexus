"""Compatibility reexport wrapper for the packaged topology preflight collector.

The canonical implementation now lives in the packaged management package:
``src/nexus/management/topology_collector.py`` (byte-equal mirror at
``nexus/management/topology_collector.py``), consumed through the packaged
evaluator ``nexus/management/topology_preflight.py``. This script-only module
performs guarded repository path setup for direct script execution and then
explicitly reexports the canonical public surface. No collection, evaluation
or CLI logic is copied, redefined or shadowed here; the packaged module stays
the single source of truth and is untouched by this wrapper.

Repository-tooling compatibility only. The installed console command is
``nexus-topology-preflight``; this wrapper grants no authority, performs no
inspection and changes no CLI, exit or privacy contract.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:  # guarded: direct script execution only
    sys.path.insert(0, str(SRC))

from nexus.management.topology_collector import (  # noqa: E402
    CONTRACT,
    DISCLAIMERS,
    EXIT_CODES,
    INIT_COMM_FILE,
    IPV6_ROUTE_FILE,
    MAX_INIT_COMM_BYTES,
    MAX_ROWS,
    MAX_ROUTE_BYTES,
    MAX_SOCKET_BYTES,
    NOTE_SOURCES,
    OBSERVED_DOMAINS,
    PROC_ROOT,
    ProcReader,
    ROUTE_FILE,
    ROUTE_HEADER_LABELS,
    RTF_UP,
    SOCKET_FILES,
    SOCKET_HEADER_LABELS,
    SOCKET_REMOTE_LABEL_V4,
    SOCKET_REMOTE_LABEL_V6,
    SourceError,
    TCP_STATE_LISTEN,
    UNOBSERVED_DOMAINS,
    _decimal,
    _domain,
    _emit,
    _hex,
    _ipv4_default_routes,
    _ipv6_default_routes,
    _parse_args,
    _reject,
    _rows,
    _socket_endpoint,
    _validate_socket_header,
    collect_default_route,
    collect_listening_ports,
    collect_observation,
    collect_preflight,
    collect_systemd_presence,
    main,
)

__all__ = (
    "CONTRACT",
    "DISCLAIMERS",
    "EXIT_CODES",
    "INIT_COMM_FILE",
    "IPV6_ROUTE_FILE",
    "MAX_INIT_COMM_BYTES",
    "MAX_ROWS",
    "MAX_ROUTE_BYTES",
    "MAX_SOCKET_BYTES",
    "NOTE_SOURCES",
    "OBSERVED_DOMAINS",
    "PROC_ROOT",
    "ProcReader",
    "ROUTE_FILE",
    "ROUTE_HEADER_LABELS",
    "RTF_UP",
    "SOCKET_FILES",
    "SOCKET_HEADER_LABELS",
    "SOCKET_REMOTE_LABEL_V4",
    "SOCKET_REMOTE_LABEL_V6",
    "SourceError",
    "UNOBSERVED_DOMAINS",
    "collect_default_route",
    "collect_listening_ports",
    "collect_observation",
    "collect_preflight",
    "collect_systemd_presence",
    "main",
)

if __name__ == "__main__":
    raise SystemExit(main())