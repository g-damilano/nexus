"""Independent pure-Python replay; no application imports, network or processes."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
kind = sys.argv[1]
assert kind in ("baseline", "candidate", "adversarial")
tree = ROOT / ("candidate" if kind == "adversarial" else kind)
os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
os.environ["TEMP"] = os.environ["TMP"] = str(ROOT)
sys.path.insert(0, str(tree))
os.chdir(ROOT)
blocked = []

def guard(event, args):
    if event.startswith("socket.") or event in {
        "subprocess.Popen", "os.system", "os.posix_spawn",
    }:
        blocked.append(event)
        raise RuntimeError("Offline review guard: " + event)
    if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
        mode, flags = args[1:3]
        if (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        ):
            if not Path(os.fsdecode(args[0])).resolve().is_relative_to(ROOT):
                blocked.append("write-outside-owned-review")
                raise RuntimeError("Write outside review directory")

sys.addaudithook(guard)
import pytest

class Capture:
    def __init__(self):
        self.nodes = []
        self.reports = []
    def pytest_collection_finish(self, session):
        self.nodes = [item.nodeid for item in session.items]
    def pytest_runtest_logreport(self, report):
        if report.when == "call" or report.failed:
            self.reports.append({"nodeid": report.nodeid, "phase": report.when,
                                 "outcome": report.outcome})

capture = Capture()
target = ROOT / "test_adversarial.py" if kind == "adversarial" else tree / "tests/test_management_compose_bundle.py"
start = time.perf_counter()
code = pytest.main([str(target), "-q", "-o", "addopts=", "-c", "NUL",
                    "--import-mode=importlib", "--basetemp", str(ROOT / (kind + "-temp")),
                    "-o", "log_file=" + str(ROOT / (kind + ".log")),
                    "-o", "cache_dir=" + str(ROOT / (kind + "-cache"))], plugins=[capture])
result = {"kind": kind, "exit_code": int(code), "elapsed_seconds": time.perf_counter()-start,
          "collected": len(capture.nodes), "nodes": capture.nodes,
          "reports": capture.reports, "blocked_events": blocked,
          "python": sys.version, "synthetic_pins": True,
          "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in (tree / "scripts/management_compose_bundle.py",
                                      tree / "tests/test_management_compose_bundle.py")}}
result_path = ROOT / (kind + "-results.json")
if result_path.exists():
    (ROOT / (kind + "-initial-harness-results.json")).write_bytes(result_path.read_bytes())
result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print("REVIEW_RESULT", kind, code, "collected", len(capture.nodes), "blocked", blocked)
raise SystemExit(code or bool(blocked))
