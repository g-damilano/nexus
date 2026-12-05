"""Readonly pinned Git/AST re-review; never imports the live driver."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

OWNER = Path("G:/NexusQualification/integrate-ux-docker-v1")
OUT = Path(__file__).resolve().parent
OLD = "a1fc3bc62abb962b9e7133aad6079158e1e5d84d"
NEW = "1a2a7715ff372e7d4be9479014c4fe3fb9d2df48"
PREFIX = "docs/web-control-centre/evidence/security-header-http-v1/"


def read(commit, path):
    return subprocess.check_output([
        "git", "-c", "safe.directory=" + OWNER.as_posix(),
        "-c", "core.commitGraph=false", "show", commit + ":" + path,
    ], cwd=OWNER, stderr=subprocess.PIPE)


def sha(data):
    return hashlib.sha256(data).hexdigest()


old = read(OLD, PREFIX + "replay.py")
new = read(NEW, PREFIX + "replay.py")
assert sha(old) == "0448dc3e7b272a7b6265d95a89cf18db25a31f2158624a67b164317f95de0084"
assert sha(new) == "0a5a69c3b1d1a593303b22da69808547a49b7692e7f0073e16273b1c757becfd"
assert (OWNER / (PREFIX + "replay.py")).read_bytes().replace(b"\r\n", b"\n") == new
fixture = read(NEW, PREFIX + "cleanup-preflight.py")
assert (OWNER / (PREFIX + "cleanup-preflight.py")).read_bytes().replace(b"\r\n", b"\n") == fixture
compile(new, "<compile-only-no-live-execution>", "exec")
compile(fixture, "<compile-only-fake-control>", "exec")


def normalized(data):
    tree = ast.parse(data)
    functions = {node.name: node for node in ast.walk(tree)
                 if isinstance(node, ast.AsyncFunctionDef)}
    raw = functions["raw_rejected"]
    for name in ("raw_rejected", "journey"):
        protected = next(node for node in functions[name].body if isinstance(node, ast.Try))
        protected.finalbody = []
    class RemoveSetblocking(ast.NodeTransformer):
        def visit_Expr(self, node):
            if ast.unparse(node) == "sock.setblocking(False)":
                return None
            return self.generic_visit(node)
    RemoveSetblocking().visit(raw)
    return ast.dump(tree, include_attributes=False)


assert normalized(old) == normalized(new)
tree = ast.parse(new)
functions = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef)}
raw = functions["raw_rejected"]
raw_try = next(node for node in raw.body if isinstance(node, ast.Try))
assert ast.unparse(raw_try.body[0]) == "sock.setblocking(False)"
assert ast.unparse(raw_try.finalbody[-1].finalbody[-1]) == "sock.close()"
server = read(NEW, "src/nexus/management/server.py")
assert sha(server) == "cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f"
result = {
    "verdict": "ACCEPT_SCOPED_RECIPE",
    "commit": NEW,
    "invalidated_hold_recipe_sha256": sha(old),
    "accepted_recipe_sha256": sha(new),
    "cleanup_preflight_sha256": sha(fixture),
    "compile_only": "PASS",
    "entire_driver_ast_equal_except_two_cleanup_blocks_and_setblocking_placement": True,
    "server_source_sha256": sha(server),
    "live_driver_imported_or_executed": False,
    "independent_live_or_os_cleanup_proof": False,
    "authorization_scope": "One parent fresh v3 attempt only; no retry/rebuild/production changes",
}
(OUT / "static-results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
