"""Immutable Git/AST inspection only. Never import or execute the replay driver."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

OWNER = Path("G:/NexusQualification/integrate-ux-docker-v1")
OUT = Path(__file__).resolve().parent
COMMIT = "a1fc3bc62abb962b9e7133aad6079158e1e5d84d"
PREFIX = "docs/web-control-centre/evidence/security-header-http-v1/"


def read(commit, path):
    return subprocess.check_output([
        "git", "-c", "safe.directory=" + OWNER.as_posix(),
        "-c", "core.commitGraph=false", "show", commit + ":" + path,
    ], cwd=OWNER, stderr=subprocess.PIPE)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


recipe = read(COMMIT, PREFIX + "replay.py")
assert digest(recipe) == "0448dc3e7b272a7b6265d95a89cf18db25a31f2158624a67b164317f95de0084"
assert (OWNER / (PREFIX + "replay.py")).read_bytes().replace(b"\r\n", b"\n") == recipe
tree = ast.parse(recipe)
compile(tree, "<review-only-no-execution>", "exec")
functions = {node.name: node for node in ast.walk(tree)
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
raw_try = next(node for node in functions["raw_rejected"].body if isinstance(node, ast.Try))
journey_try = next(node for node in functions["journey"].body if isinstance(node, ast.Try))
assert isinstance(raw_try.finalbody[0], ast.If)
assert "writer.wait_closed()" in ast.unparse(raw_try.finalbody[0])
assert ast.unparse(raw_try.finalbody[1]) == "sock.close()"
assert [ast.unparse(node.test) for node in journey_try.finalbody] == [
    "client is not None", "runner is not None", "listener is not None"]
assert not any(isinstance(node, ast.Try) for node in journey_try.finalbody)

inputs = []
for path in (
    PREFIX + "replay.py",
    "docs/web-control-centre/security-header-http-v1.md",
    *(PREFIX + name for name in (
        "preflight-initial.json", "preflight-client-hold.json", "transport-preflight.json",
        "live-initial-results.json", "protocol-preflight.json",
        "live-v2-results.json", "raw-matrix-preflight.json")),
):
    inputs.append({"commit": COMMIT, "path": path, "sha256": digest(read(COMMIT, path))})
base = "b801fcfcab667c9bb95381f49cd96d33a4565945"
for path, expected in (
    ("docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay.py",
     "f39648926296d6db77cd9c7b40bd8406ddf32fd60da0feb97b9b1cb048aa13dd"),
    ("docs/web-control-centre/evidence/runtime-log-host-v1/host-replay.py",
     "93503302a0bedf20005b33b0a1c0c03ccb267e79c84d324d992fbca2a9c1117a"),
):
    raw = read(base, path)
    assert digest(raw) == expected
    inputs.append({"commit": base, "path": path, "sha256": expected})
server = read(COMMIT, "src/nexus/management/server.py")
assert digest(server) == "cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f"
assert server == read("874a65cf4d95d517832e08b14ebee98293654dec", "src/nexus/management/server.py")
result = {
    "verdict": "HOLD_RECIPE", "review_kind": "Independent static Git/AST source review only",
    "commit": COMMIT, "recipe_sha256": digest(recipe), "compile_only": "PASS",
    "driver_imported_or_executed": False, "application_or_network_calls": 0,
    "private_targets_states_logs_accessed": False,
    "source_server_unchanged_from_874a": True,
    "critical_findings": [
        {"id": "CLEANUP-RAW", "lines": "339-343",
         "witness": "writer.wait_closed raising or timing out exits finally before sock.close"},
        {"id": "CLEANUP-JOURNEY", "lines": "451-462",
         "witness": "client.close raising skips runner.cleanup and listener.close; runner.cleanup raising skips listener.close"},
    ],
    "live_v3_gate": "CLOSED_PENDING_EXCEPTION_SAFE_CLEANUP_REVIEW",
    "inputs": inputs,
}
(OUT / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: result[key] for key in (
    "verdict", "commit", "recipe_sha256", "compile_only",
    "driver_imported_or_executed", "application_or_network_calls", "critical_findings")}, indent=2))
