"""Compatibility reexport wrapper for the packaged topology preflight evaluator.

The canonical implementation now lives in the packaged management package:
``src/nexus/management/topology_preflight.py`` (byte-equal mirror at
``nexus/management/topology_preflight.py``). This script-only module performs
guarded repository path setup for direct script execution and then explicitly
reexports the canonical public surface. No evaluation logic is copied,
redefined or shadowed here; the packaged module stays the single source of
truth and is untouched by this wrapper.

Repository-tooling compatibility only. The installed console command is
``nexus-topology-preflight`` (packaged collector entry point); this wrapper
grants no authority and performs no inspection.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:  # guarded: direct script execution only
    sys.path.insert(0, str(SRC))

from nexus.management.topology_preflight import (  # noqa: E402
    CONTRACT,
    DIAGNOSTICS,
    DNS_PORT,
    DOMAINS,
    FIREWALL_BACKENDS,
    MANAGEMENT_PORT,
    PAIRS,
    PROTECTED_PATHS,
    evaluate_topology,
    topology_contract,
)

__all__ = (
    "CONTRACT",
    "DIAGNOSTICS",
    "DNS_PORT",
    "DOMAINS",
    "FIREWALL_BACKENDS",
    "MANAGEMENT_PORT",
    "PAIRS",
    "PROTECTED_PATHS",
    "evaluate_topology",
    "topology_contract",
)