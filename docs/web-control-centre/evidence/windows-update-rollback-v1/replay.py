"""One shared artifact-revision A/B/A qualification; no installer transaction."""
import ast
import copy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[4]
HELPERS = ROOT / "docs/web-control-centre/evidence/state-restart-windows-v1"
PINS = {
    "A": {
        "shipping": "runtime-log-owner-private-v1",
        "source": "8057b732e923cee7fc2ea3dab1f26024e53ceefb",
        "custody": "1e4322be4ed1c5faccb58d8547adfc4ad190c34c2bda9f370556b3cc94109e7c",
        "wheel": "b71c34849dfd54c955d6b43bc2257519aa244a1af8384597acf3120821a64ae8",
        "server": "2b570d97272cb54d2824d27f679884306a13dc1629fb34f2dc5eba58e2f71915",
        "map": "509d9a27e0bf78bbdcb924a3af7ab1e399bdd383f55b6cf670a79804bc4e9249",
    },
    "B": {
        "shipping": "runtime-log-export-private-v1",
        "source": "0825cda330ec68066b09b5ba64235943eda5cfff",
        "custody": "68e88059ff7181f0ced5761f23cbc60a9ddbf4fbeb3cd2b4043cbf152cee4808",
        "wheel": "145d17674506a84d0c0d1111f4e5b91104bb0eee543dcd076196ef328bd5635b",
        "server": "8e4998b485beb99d047c12502257f458a160a71868d76bdd2cb8166921d5ef08",
    },
}
ROLES = ("A", "B", "C")


def artifact(role):
    return PINS["B" if role == "B" else "A"]


def shipping(role):
    return Path("G:/NexusQualification") / artifact(role)["shipping"] / "shipping"


def target(role):
    return shipping(role) / "target"


def verify_artifact(role):
    pin = artifact(role)
    raw = (shipping(role) / "custody.json").read_bytes()
    assert sha256(raw).hexdigest() == pin["custody"]
    prior = json.loads(raw)
    assert prior["candidate"] == pin["source"]
    expected = prior["package"]
    actual = {
        p.relative_to(target(role)).as_posix(): sha256(p.read_bytes()).hexdigest()
        for p in (target(role) / "nexus").rglob("*") if p.is_file()
    }
    assert actual == expected and len(actual) == prior["package_count"] == 94
    assert prior["unchanged_parent_members"] == 93 and prior["entry_points_unchanged"] == 5
    assert actual["nexus/management/server.py"] == pin["server"]
    wheel = shipping(role) / "artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha256(wheel.read_bytes()).hexdigest() == pin["wheel"] == prior["wheel_sha256"]
    with zipfile.ZipFile(wheel) as archive:
        paths = {n for n in archive.namelist() if n.startswith("nexus/") and not n.endswith("/")}
        assert paths == set(actual)
        assert all(sha256(archive.read(n)).hexdigest() == actual[n] for n in paths)
        metadata = archive.read("nexus_router-0.1.0.dist-info/METADATA")
        entries = archive.read("nexus_router-0.1.0.dist-info/entry_points.txt")
    assert b"\nVersion: 0.1.0\n" in metadata
    assert (target(role) / "nexus_router-0.1.0.dist-info/entry_points.txt").read_bytes() == entries
    assert len([line for line in entries.decode().splitlines() if " = " in line]) == 5
    manifest = sha256(json.dumps(actual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if "map" in pin:
        assert manifest == pin["map"]
    return {
        "source": pin["source"], "custody_sha256": pin["custody"],
        "wheel_sha256": pin["wheel"], "server_sha256": pin["server"],
        "target_map_sha256": manifest, "package_version": "0.1.0",
        "package_members": 94, "entries": 5, "package": actual,
    }, entries


def verify_pair():
    a, ae = verify_artifact("A")
    b, be = verify_artifact("B")
    assert set(a["package"]) == set(b["package"]) and ae == be
    delta = [n for n in a["package"] if a["package"][n] != b["package"][n]]
    assert delta == ["nexus/management/server.py"]
    return {"A": a, "B": b, "delta": delta, "other93_equal": True, "entries5_equal": True}


def command(output, role):
    assert role in ROLES
    return [sys.executable, "-B", "-P", str(SCRIPT), "--server", str(output), role]


def allow_spawn(parent, cap, args):
    count = cap["spawns"]
    known = cap.get("known_commands")
    expected = cap.get("command")
    return (
        parent is True and type(count) is int and 0 <= count < 3
        and type(known) is tuple and len(known) == 3
        and type(expected) is list and expected == known[count]
        and expected[0] == sys.executable
        and type(args) is tuple and len(args) == 4
        and args[0] is None and args[2] is None
        and type(cap.get("launch_env")) is dict and args[3] is cap["launch_env"]
        and type(args[1]) is str and args[1] == subprocess.list2cmdline(expected)
    )


def protected(path, directory=False):
    """Read back Windows owner and protected user/SYSTEM-only full-access DACL."""
    import ctypes
    from ctypes import wintypes as w
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    adv.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    adv.GetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
    adv.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.LPWSTR)]
    adv.GetFileSecurityW.argtypes = [w.LPCWSTR, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD)]
    adv.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = [
        ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.POINTER(w.LPWSTR), ctypes.c_void_p]
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    token, size, sid_text, descriptor_text = w.HANDLE(), w.DWORD(), w.LPWSTR(), w.LPWSTR()
    try:
        assert adv.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token))
        adv.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))
        data = ctypes.create_string_buffer(size.value)
        assert adv.GetTokenInformation(token, 1, data, size, ctypes.byref(size))
        sid = ctypes.cast(data, ctypes.POINTER(ctypes.c_void_p))[0]
        assert adv.ConvertSidToStringSidW(sid, ctypes.byref(sid_text))
        adv.GetFileSecurityW(str(path), 5, None, 0, ctypes.byref(size))
        security = ctypes.create_string_buffer(size.value)
        assert adv.GetFileSecurityW(str(path), 5, security, size, ctypes.byref(size))
        assert adv.ConvertSecurityDescriptorToStringSecurityDescriptorW(
            security, 1, 5, ctypes.byref(descriptor_text), None)
        sddl = descriptor_text.value
        owner, dacl = sddl.split("D:", 1)
        assert owner == "O:" + sid_text.value and dacl.startswith("P(")
        aces = re.findall(r"\(([^)]+)\)", dacl)
        flags = "OICI" if directory else ""
        # Windows canonicalizes inheritance flag order as OICI.
        assert set(aces) == {f"A;{flags};FA;;;SY", f"A;{flags};FA;;;{sid_text.value}"}
        assert len(aces) == 2
        return True
    finally:
        if sid_text:
            kernel.LocalFree(ctypes.cast(sid_text, ctypes.c_void_p))
        if descriptor_text:
            kernel.LocalFree(ctypes.cast(descriptor_text, ctypes.c_void_p))
        if token:
            kernel.CloseHandle(token)


def backup(output, expected, create=False):
    from nexus.management.bootstrap import _private_permissions, _unlinked, private_write
    root = output / "critical-backup"
    files = {
        "instance-id": expected["identity"], "credential.key": expected["key"],
        "configuration.json": expected["configuration"],
        **{"profiles/" + n: value for n, value in expected["profiles"].items()},
    }
    if create:
        root.mkdir(exist_ok=False)
        _private_permissions(root, directory=True)
        assert protected(root, True)
        for name, value in files.items():
            path = root / name
            for directory in reversed(path.parents):
                if directory.is_relative_to(root) and not directory.exists():
                    directory.mkdir()
                    _private_permissions(directory, directory=True)
            private_write(path, value, create_only=True)
    actual = {}
    for path in [root, *root.rglob("*")]:
        _unlinked(path)
        assert protected(path, path.is_dir())
        if path.is_file():
            actual[path.relative_to(root).as_posix()] = path.read_bytes()
    assert actual == files
    return {"critical_groups": 5, "files": len(files), "byte_equal": True,
            "owner_user_and_system_only_protected_dacl": True,
            "volatile_auth_incarnations_history_logs_excluded": True,
            "restore_performed": False}


def load_v2():
    path = HELPERS / "restart-replay-v2.py"
    assert sha256(path.read_bytes()).hexdigest() == "49ed3922073f0800885079b880e18d66bd18f8fb078c49b2c4ee73d6e84f33d6"
    spec = importlib.util.spec_from_file_location("accepted_restart_v2", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def adapted_source():
    text, prior_proof = load_v2().adapted_source()
    original = text
    replacements = []

    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, "literal locator count"
        text = text.replace(old, new)
        replacements.append(sha256(old.encode()).hexdigest())

    replace('and sock.family == socket.AF_INET and cap["connects"] < 19):',
            'and sock.family == socket.AF_INET and cap["connects"] < 28):')
    replace('    import aiohttp\n    import nexus\n',
            '    artifact_proof, _ = verify_artifact(ROLE)\n    import aiohttp\n    import nexus\n')
    replace('        facts["installed_import_ownership"] = True\n',
            '        facts["installed_import_ownership"] = True\n'
            '        facts["artifact_role"] = ROLE\n'
            '        facts["artifact_server_sha256"] = SERVER_SHA\n'
            '        facts["full94_freshness_verified"] = True\n')
    start = text.index('        path = ROOT / "docs/web-control-centre/evidence/runtime-log-host-v1/host-replay.py"')
    end = text.index('        assert aiohttp.__version__', start)
    replace(text[start:end], '        public["artifacts"] = verify_pair()\n')
    replace('        cap = scope_guard(True)\n',
            '        cap = scope_guard(True)\n'
            '        cap["known_commands"] = tuple(command(output, role) for role in ROLES)\n')
    replace('            command = [sys.executable, "-B", "-P", str(SCRIPT),\n'
            '                       "--server", str(output), label]\n',
            '            assert label == ROLES[cap["spawns"]]\n'
            '            assert all(r.get("verified_stopped") for r in active)\n'
            '            command = list(cap["known_commands"][cap["spawns"]])\n')
    replace('                             record["forced_owned_termination"] = True\n'
            '                             process.kill()  # This exact owned process ONLY.\n'
            '                             await process.wait()\n'.replace("                             ", "                            "),
            '                            record["forced_owned_termination"] = False\n'
            '                            public["owned_stop_timeout"] = True\n'
            '                            # No forced termination authority; retain owned context.\n')
    replace('            process, label = record["process"], record["label"]\n',
            '            assert not record.get("stop_attempted")\n'
            '            record["stop_attempted"] = True\n'
            '            process, label = record["process"], record["label"]\n')
    replace('                    if not record.get("verified_stopped"):\n',
            '                    if not record.get("stop_attempted"):\n')
    replace('                b = await launch("B")\n',
            '                public["phase"] = "quiescent_backup"\n'
            '                public["backup"] = backup(output, expected, create=True)\n'
            '                b = await launch("B")\n')
    # Add the effective route boundary without attaching a source.
    replace('                public["phase"] = "A_stop"\n',
            '                await request(a, "artifact_route", "GET", "/api/runtime-logs/export", 404, session_a)\n'
            '                public["phase"] = "A_stop"\n')
    replace('                public["phase"] = "B_stop"\n',
            '                await request(b, "artifact_route", "GET", "/api/runtime-logs/export", 503, session_b)\n'
            '                public["backup_after_forward"] = backup(output, expected)\n'
            '                public["phase"] = "B_stop"\n')
    replace('                assert len(public["http"]) == 19 and cap["blocked"] == []\n'
            '                assert cap["spawns"] == 2\n',
            '''                public["DEP-U-W"] = "PASS_SCOPED"
                public["phase"] = "C_launch"
                c = await launch("C")
                public["B_exit_before_C_start"] = b["verified_stopped"]
                public["three_distinct_processes"] = len({r["process"].pid for r in active}) == 3
                assert public["three_distinct_processes"]
                actual = state_bytes(output)
                public["rollback_persistent_bytes_equal"] = {key: actual[key] == expected[key] for key in expected}
                assert all(public["rollback_persistent_bytes_equal"].values())
                token_c = (output / "state/bootstrap-token").read_text().strip()
                public["rollback_bootstrap_token_rotated"] = token_c not in (token_a, token_b)
                assert public["rollback_bootstrap_token_rotated"]
                await request(c, "old_session", "GET", "/api/configuration", 401, session_b)
                await login(c, token_b, 401, "old_token")
                session_c, csrf_c = await login(c, token_c, name="fresh_login")
                assert not (output / "state/bootstrap-token").exists()
                assert not (output / "state/bootstrap-auth.json").exists()
                public["rollback_fresh_login_consumed_one_time_files"] = True
                config_c, text = await request(c, "configuration", "GET", "/api/configuration", 200, session_c)
                configuration(config_c)
                account_c, account_text = await request(c, "accounts", "GET", "/api/accounts", 200, session_c)
                accounts(account_c)
                value, inventory_text = await request(c, "inventory", "GET", "/api/inventory", 200, session_c)
                public["rollback_desired_configuration_equal"] = config_c == config_a
                public["rollback_managed_account_metadata_equal"] = account_c == account_a
                public["rollback_stable_inventory_equal"] = inventory(value, True) == inventory_a
                assert public["rollback_desired_configuration_equal"]
                assert public["rollback_managed_account_metadata_equal"] and public["rollback_stable_inventory_equal"]
                sensitive += (token_c, session_c, csrf_c)
                assert all(item not in text + account_text + inventory_text for item in sensitive)
                assert all(field not in account_text for field in
                           ("username_encrypted", "password_encrypted", "fernet_key_file"))
                public["rollback_account_snapshot_decryption"] = True
                public["rollback_response_secret_exclusion"] = True
                await request(c, "artifact_route", "GET", "/api/runtime-logs/export", 404, session_c)
                public["phase"] = "C_stop"
                await stop(c)
                assert c["verified_stopped"] and state_bytes(output) == expected
                public["backup_after_rollback"] = backup(output, expected)
                public["DEP-R-W"] = "PASS_SCOPED"
                assert len(public["http"]) == 28 and cap["blocked"] == []
                assert cap["spawns"] == 3
''')
    replace('    public = {"status": "FAIL", "phase": "artifact", "transition_attempts": 0, "http": []}\n',
            '    public = {"status": "FAIL", "phase": "artifact", "transition_attempts": 0, "http": [],\n'
            '              "DEP-U-W": "NOT_RUN", "DEP-R-W": "NOT_RUN"}\n')
    # No old main: entry dispatch below selects A/B/A BEFORE imports.
    replace(text[text.index('if __name__ == "__main__":'):], '')
    changed = {"scope_guard", "installed", "server_process", "parent_process"}
    before = ast.parse(original[:original.index('if __name__ == "__main__":')])
    after = ast.parse(text)
    originals = {n.name: n for n in before.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}

    class Restore(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name in changed:
                return copy.deepcopy(originals[node.name])
            return node

    assert ast.dump(before, include_attributes=False) == ast.dump(Restore().visit(copy.deepcopy(after)), include_attributes=False)
    fixture = ast.parse((ROOT / "tests/test_management_profile_upload.py").read_bytes())
    profile = next(ast.literal_eval(n.value) for n in fixture.body
                   if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PROFILE" for t in n.targets))
    original_profile = next(ast.literal_eval(n.value) for n in before.body
                            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PROFILE" for t in n.targets))
    assert original_profile == profile + b"auth-user-pass\n"
    return text, {"prior": prior_proof, "literal_count": len(replacements),
                  "changed_top_level_functions": sorted(changed),
                  "all_other_ast_equal": True, "profile_exact_qualified_fixture": True,
                  "adapted_sha256": sha256(text.encode()).hexdigest()}


def pure():
    blocked = []

    def guard(event, args):
        if event in {"subprocess.Popen", "os.system", "os.posix_spawn", "socket.bind",
                     "socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            blocked.append(event)
            raise RuntimeError("pure execution forbidden")

    sys.addaudithook(guard)
    _, proof = adapted_source()
    output = Path("G:/NexusQualification/Pure Space")
    known = tuple(command(output, role) for role in ROLES)
    env = {"PURE": "nonsecret"}
    rows = []

    def check(name, expected, count=0, cmd=None, audit=None, parent=True):
        cmd = known[min(count, 2)] if cmd is None else cmd
        cap = {"known_commands": known, "command": cmd, "spawns": count, "launch_env": env}
        args = (None, subprocess.list2cmdline(cmd), None, env) if audit is None else audit
        assert allow_spawn(parent, cap, args) is expected
        rows.append({"name": name, "allowed": expected})

    for count, role in enumerate(ROLES):
        check("known_" + role, True, count)
    check("fourth_spawn", False, 3)
    check("premature_C", False, 1, known[2])
    check("repeated_A", False, 1, known[0])
    check("unknown_role", False, 2, [*known[2][:-1], "D"])
    check("changed_argv", False, 2, [*known[2], "extra"])
    args = (None, subprocess.list2cmdline(known[2]), None, env)
    check("copied_environment_C", False, 2, audit=(*args[:3], dict(env)))
    check("executable_override_C", False, 2, audit=(sys.executable, *args[1:]))
    check("cwd_override_C", False, 2, audit=(None, args[1], str(output), env))
    check("child_cannot_spawn", False, 2, parent=False)
    check("negative_count", False, -1)
    assert not blocked
    return {"status": "PASS_SCOPED", "controls": rows, "count": len(rows),
            "process_network_events": blocked, "proof": proof}


def main():
    if sys.argv[1:] == ["--pure"]:
        print(json.dumps(pure(), indent=2))
        return 0
    if sys.argv[1:] == ["--preflight"]:
        _, proof = adapted_source()
        print(json.dumps({"artifacts": verify_pair(), "proof": proof}, indent=2))
        return 0
    assert len(sys.argv) in (3, 4) and sys.argv[1] in ("--server", "--output")
    output = Path(sys.argv[2]).resolve()
    assert output.is_relative_to(Path("G:/NexusQualification").resolve())
    role = sys.argv[3] if sys.argv[1] == "--server" else "A"
    assert role in ROLES
    source, _ = adapted_source()
    namespace = dict(globals(), __name__="reused_restart_helpers", __file__=str(SCRIPT))
    exec(compile(source, str(SCRIPT), "exec"), namespace)
    namespace.update(SCRIPT=SCRIPT, TARGET=target(role), SERVER_SHA=artifact(role)["server"], ROLE=role)
    if sys.argv[1] == "--server":
        assert len(sys.argv) == 4
        return namespace["server_process"](output, role)
    assert len(sys.argv) == 3
    return namespace["parent_process"](output)


if __name__ == "__main__":
    raise SystemExit(main())
