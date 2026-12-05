"""Exercise the exact recipe guard with synthetic events; never launch anything."""
import ast
import json
import os
from pathlib import Path

path = Path(__file__).with_name("replay.py")
tree = ast.parse(path.read_bytes())
ns = dict(os=os, Path=Path, armed=True, writes=[], blocked=[], token_reads=0,
          local_hostname_queries=0)
for name in ("normalize_write_path", "guard"):
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), "<exact-recipe-guard>", "exec"), ns)
normal = ns["normalize_write_path"]
allowed = normal("G:/NexusQualification/recovery-incomplete-v1/installed-v2/complete-marked/.management.lock")
ns["allowed_write_path"] = allowed
guard = ns["guard"]
cases = []


def rejected(label, event, args):
    try:
        guard(event, args)
    except RuntimeError:
        cases.append(dict(case=label, rejected=True))
    else:
        raise AssertionError(label)


for event in ("subprocess.Popen", "os.system", "os.posix_spawn", "os.spawn",
              "os.startfile", "os.startfile/2", "os.exec", "os.fork",
              "os.forkpty", "pty.spawn", "socket.bind", "socket.connect"):
    rejected(event, event, ())
guard("socket.gethostname", ())
assert ns["local_hostname_queries"] == 1
cases.append(dict(case="one_local_metadata_query_allowed", accepted=True))
rejected("repeated_local_metadata_query", "socket.gethostname", ())
rejected("hostname_with_arguments", "socket.gethostname", ("unexpected",))
guard("open", (allowed, None, os.O_RDWR | os.O_CREAT))
assert ns["writes"] == [allowed]
cases.append(dict(case="exact_current_lock_allowed", accepted=True))
for label, value in (
    ("outside_root_same_basename", "G:/NexusQualification/outside/.management.lock"),
    ("inside_root_wrong_lock", "G:/NexusQualification/recovery-incomplete-v1/installed-v2/partial-marked/.management.lock"),
    ("other_file", "G:/NexusQualification/recovery-incomplete-v1/installed-v2/complete-marked/credential.key"),
    ("unknown_fd", 42),
):
    rejected(label, "open", (value, None, os.O_WRONLY))
    assert ns["writes"][-1] == (normal(value) if isinstance(value, str) else None)
for flags in (os.O_RDONLY, os.O_RDWR):
    rejected("token_read_" + str(flags), "open",
             ("G:/NexusQualification/recovery-incomplete-v1/installed-v2/BOOTSTRAP-TOKEN", None, flags))
assert ns["token_reads"] == 2
report = dict(status="PASS_EXACT_RECIPE_GUARD_CONTROLS", passed=len(cases), cases=cases,
              scope="Synthetic audit calls; reads recipe source only. No process launch, network, tested write-open or installed application invocation.")
print(json.dumps(report, indent=2))
