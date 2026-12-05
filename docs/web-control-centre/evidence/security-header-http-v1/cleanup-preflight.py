"""Execute only exact cleanup AST slices with fakes; never import Nexus/network."""
import ast
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

source = Path(__file__).with_name("replay.py").read_bytes()
tree = ast.parse(source)


def slice_function(name):
    function = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == name)
    body = next(n.finalbody for n in function.body if isinstance(n, ast.Try))
    wrapper = ast.AsyncFunctionDef(
        name="cleanup", args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[],
                                           kw_defaults=[], defaults=[]),
        body=body, decorator_list=[],
    )
    module = ast.fix_missing_locations(ast.Module(body=[wrapper], type_ignores=[]))
    return compile(module, "<exact-cleanup-slice>", "exec")


class Resource:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True

    def fileno(self):
        return -1 if self.closed else 42  # Fake, never an OS descriptor.


async def run():
    raw = slice_function("raw_rejected")
    outer = slice_function("journey")
    rows = []
    for failure in ("none", "writer_close", "writer_wait"):
        sock = Resource()

        def close():
            if failure == "writer_close":
                raise RuntimeError("synthetic")

        async def wait_closed():
            if failure == "writer_wait":
                raise RuntimeError("synthetic")

        ns = dict(sock=sock, writer=SimpleNamespace(close=close, wait_closed=wait_closed), asyncio=asyncio)
        exec(raw, ns)
        raised = False
        try:
            await ns["cleanup"]()
        except RuntimeError:
            raised = True
        assert sock.closed and raised is (failure != "none")
        rows.append({"case": failure, "explicit_socket_closed": True, "exception_preserved": True})
    for failure in ("none", "client_close", "runner_cleanup"):
        listener = Resource()
        client = SimpleNamespace(closed=False)
        runner = SimpleNamespace(sites={"synthetic"}, server=object())
        attempted = []
        facts = {"cleanup": {}}

        async def client_close():
            attempted.append("client")
            if failure == "client_close":
                raise RuntimeError("synthetic")
            client.closed = True

        async def runner_cleanup():
            attempted.append("runner")
            if failure == "runner_cleanup":
                raise RuntimeError("synthetic")
            runner.sites = set()
            runner.server = None
            listener.close()

        client.close, runner.cleanup = client_close, runner_cleanup
        ns = dict(client=client, runner=runner, listener=listener, facts=facts)
        exec(outer, ns)
        raised = False
        try:
            await ns["cleanup"]()
        except RuntimeError:
            raised = True
        assert attempted == ["client", "runner"] and listener.closed
        assert raised is (failure != "none")
        assert all(facts["cleanup"].values()) is (failure == "none")
        rows.append({"case": failure, "subsequent_cleanup_attempted": True,
                     "listener_closed": True, "exception_and_failed_fact_preserved": True})
    return rows


if __name__ == "__main__":
    print(json.dumps({"status": "PASS_CLEANUP_PREFLIGHT", "cases": asyncio.run(run()),
                      "actual_network_resources": 0, "Nexus_imports": 0}, indent=2))
