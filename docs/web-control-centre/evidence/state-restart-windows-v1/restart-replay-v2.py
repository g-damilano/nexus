"""Exact Windows audit-representation repair over immutable restart v1."""
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


V1_SHA = "f39648926296d6db77cd9c7b40bd8406ddf32fd60da0feb97b9b1cb048aa13dd"
V1 = Path(__file__).with_name("restart-replay.py")


def allow_spawn(parent, cap, args):
    command = cap.get("command")
    return (
        parent is True and type(command) is list and bool(command)
        and command[0] == sys.executable and cap["spawns"] < 2
        and type(args) is tuple and len(args) == 4
        and args[0] is None and args[2] is None
        and type(cap.get("launch_env")) is dict and args[3] is cap["launch_env"]
        and type(args[1]) is str
        and args[1] == subprocess.list2cmdline(command)
    )


def adapted_source():
    raw = V1.read_bytes()
    assert sha256(raw).hexdigest() == V1_SHA
    original = raw.decode()
    text = original
    replacements = [
        (
            'cap = {"listener": None, "port": None, "command": None,\n',
            'cap = {"listener": None, "port": None, "command": None, "launch_env": None,\n',
        ),
        (
            'if (parent and cap["command"] is not None\n'
            '                    and list(args[1]) == cap["command"] and cap["spawns"] < 2):',
            'if allow_spawn(parent, cap, args):',
        ),
        (
            '            cap["command"] = command\n'
            '            err = (output / label / "stderr.txt").open("wb")\n'
            '            process = await asyncio.create_subprocess_exec(\n'
            '                *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,\n'
            '                stderr=err, env=dict(os.environ),\n'
            '            )\n'
            '            cap["command"] = None\n',
            '            launch_env = dict(os.environ)\n'
            '            cap["command"] = command\n'
            '            cap["launch_env"] = launch_env\n'
            '            err = (output / label / "stderr.txt").open("wb")\n'
            '            try:\n'
            '                process = await asyncio.create_subprocess_exec(\n'
            '                    *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,\n'
            '                    stderr=err, env=launch_env,\n'
            '                )\n'
            '            finally:\n'
            '                cap["command"] = None\n'
            '                cap["launch_env"] = None\n',
        ),
    ]
    for old, new in replacements:
        assert text.count(old) == 1
        text = text.replace(old, new)
    before, after = ast.parse(original), ast.parse(text)
    originals = {
        node.name: node for node in ast.walk(before)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in ("scope_guard", "launch")
    }
    assert set(originals) == {"scope_guard", "launch"}
    restored = []

    class RestoreAllowed(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name == "scope_guard":
                restored.append(node.name)
                return copy.deepcopy(originals[node.name])
            return self.generic_visit(node)

        def visit_AsyncFunctionDef(self, node):
            if node.name == "launch":
                restored.append(node.name)
                return copy.deepcopy(originals[node.name])
            return self.generic_visit(node)

    normalized = RestoreAllowed().visit(after)
    assert sorted(restored) == ["launch", "scope_guard"]
    assert ast.dump(before, include_attributes=False) == ast.dump(normalized, include_attributes=False)
    proof = {
        "v1_sha256": V1_SHA, "literal_replacements": len(replacements),
        "only_changed_ast_regions": ["scope_guard", "launch"],
        "all_http_state_lifecycle_assertions_unchanged": True,
        "adapted_v1_sha256": sha256(text.encode()).hexdigest(),
    }
    return text, proof


def pure_controls():
    # Explicitly forbid execution/transport while testing the pure predicate.
    blocked = []

    def no_execution(event, args):
        if event in ("subprocess.Popen", "os.system", "os.posix_spawn",
                     "socket.bind", "socket.connect", "socket.getaddrinfo", "socket.sendto"):
            blocked.append(event)
            raise RuntimeError("Pure controls forbid process and network operations")

    sys.addaudithook(no_execution)
    _, proof = adapted_source()
    env = {"PURE_FIXTURE": "nonsecret"}
    command = [sys.executable, "-B", "-P", str(Path(__file__).resolve()),
               "--server", r"G:\Owned\fresh", "A"]
    cap = {"command": command, "launch_env": env, "spawns": 0}
    args = (None, subprocess.list2cmdline(command), None, env)
    passed = []

    def check(label, expected, *, parent=True, context=cap, audit=args):
        assert allow_spawn(parent, context, audit) is expected
        passed.append({"label": label, "expected_allowed": expected})

    check("owned_A", True)
    second = [*command[:-1], "B"]
    check("owned_B_second_spawn", True,
          context={**cap, "command": second, "spawns": 1},
          audit=(None, subprocess.list2cmdline(second), None, env))
    spaced = [sys.executable, "-B", "-P", r"G:\Owned Space\restart.py",
              "--server", r"G:\Owned Space\fresh", "A"]
    check("quoted_known_paths", True, context={**cap, "command": spaced},
          audit=(None, subprocess.list2cmdline(spaced), None, env))
    mutations = {
        "changed_interpreter": [command[0] + "-other", *command[1:]],
        "missing_B": [command[0], *command[2:]],
        "missing_P": [*command[:2], *command[3:]],
        "changed_script": [*command[:3], command[3] + "-other", *command[4:]],
        "changed_server_switch": [*command[:4], "--output", *command[5:]],
        "changed_output": [*command[:5], command[5] + "-other", command[6]],
        "changed_label": [*command[:-1], "B"],
        "extra_argument": [*command, "extra"],
        "metachar_output": [*command[:5], command[5] + "&extra", command[6]],
    }
    for label, changed in mutations.items():
        check(label, False, audit=(None, subprocess.list2cmdline(changed), None, env))
    check("trailing_command", False, audit=(None, args[1] + " & extra", None, env))
    check("leading_whitespace", False, audit=(None, " " + args[1], None, env))
    check("trailing_whitespace", False, audit=(None, args[1] + " ", None, env))
    check("cwd_override", False, audit=(None, args[1], r"G:\Other", env))
    check("executable_override_even_same", False, audit=(sys.executable, args[1], None, env))
    check("copied_environment", False, audit=(None, args[1], None, dict(env)))
    check("missing_environment", False, audit=(None, args[1], None, None))
    check("no_environment_anchor", False, context={**cap, "launch_env": None})
    check("not_parent", False, parent=False)
    check("nonboolean_parent", False, parent=1)
    check("no_expected_command", False, context={**cap, "command": None})
    check("third_spawn", False, context={**cap, "spawns": 2})
    check("list_valued_audit_command", False, audit=(None, command, None, env))

    class TextSubclass(str):
        pass

    check("string_subclass", False, audit=(None, TextSubclass(args[1]), None, env))
    other = [command[0] + "-other", *command[1:]]
    check("changed_expected_interpreter", False, context={**cap, "command": other},
          audit=(None, subprocess.list2cmdline(other), None, env))
    check("missing_audit_field", False, audit=args[:3])
    check("extra_audit_field", False, audit=(*args, None))
    assert blocked == []
    result = {
        "status": "PASS_SCOPED", "passed": len(passed),
        "allowed_controls": sum(row["expected_allowed"] for row in passed),
        "rejected_controls": sum(not row["expected_allowed"] for row in passed),
        "controls": passed, "process_or_network_events": blocked, "proof": proof,
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--pure"]:
        raise SystemExit(pure_controls())
    source, _ = adapted_source()
    exec(compile(source, str(Path(__file__).resolve()), "exec"),
         {"__name__": "__main__", "__file__": str(Path(__file__).resolve()),
          "allow_spawn": allow_spawn})
