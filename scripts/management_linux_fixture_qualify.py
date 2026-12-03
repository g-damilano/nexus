"""Fixed installed-diagnostics proof in an owned, non-root Linux test container.

Not the offline pytest launcher. Its only permitted subprocess is stdlib's
literal ``uname -p`` metadata fallback. Never invoke this on the host; Docker
network=none/read-only/cap-drop-all isolation is an external prerequisite.
No platform string, paths, identifiers or raw diagnostics are printed.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import sysconfig


def main():
    if sys.platform != "linux" or not Path("/.dockerenv").is_file() or os.getuid() == 0:
        raise RuntimeError("Requires the owned non-root Linux qualification container.")
    expected = json.loads(Path("/proof/source-manifest.json").read_text())
    root = Path(sysconfig.get_paths()["purelib"]) / "nexus"
    checked = 0
    for path in root.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            key = "src/nexus/" + path.relative_to(root).as_posix()
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected[key]["sha256"]
            checked += 1
    assert checked == 92
    native_metadata_calls = []

    def guard(event, args):
        if event == "subprocess.Popen":
            executable, command, cwd, env = args
            if executable == "uname" and command == ["uname", "-p"] and cwd is None and env is None:
                native_metadata_calls.append(["uname", "-p"])
                return
            raise RuntimeError("Diagnostic proof rejected an unapproved subprocess.")
        if event in {
            "socket.connect", "socket.bind", "socket.getaddrinfo",
            "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
            "os.system", "os.posix_spawn",
        }:
            raise RuntimeError("Diagnostic proof rejected network/process activity.")

    sys.addaudithook(guard)
    from nexus import testing_cli

    assert Path(testing_cli.__file__).resolve().is_relative_to(root)
    assert testing_cli.platform.platform.__module__ == "platform"
    snapshot = testing_cli.gather_environment_snapshot(include_optional=False)
    assert snapshot["environment"]["platform"]
    assert snapshot["environment"]["python_executable"] == sys.executable
    assert snapshot["configuration"]["proxy_port_count"] >= 0
    assert all(item["available"] for item in snapshot["dependencies"].values())
    text = testing_cli.format_snapshot(snapshot)
    assert "Environment" in text and snapshot["environment"]["platform"] in text
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        result = testing_cli.main(["diagnostics", "--json", "--ignore-missing"])
    value = json.loads(output.getvalue())
    assert result == 0 and value["environment"] == snapshot["environment"]
    assert value["dependencies"] == snapshot["dependencies"]
    assert value["configuration"] == snapshot["configuration"]
    default = Path(testing_cli.build_parser().parse_args(["container"]).dockerfile)
    assert not default.is_file()  # Installed expert asset gap remains explicit.
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        container_result = testing_cli.main(["container", "--no-tty"])
    assert container_result == 1
    assert ("not available on PATH" in errors.getvalue()
            or "Dockerfile not found:" in errors.getvalue())
    assert native_metadata_calls == [["uname", "-p"]]
    print(json.dumps({
        "installed_package_files_exact_raw_Git": checked,
        "uid": os.getuid(),
        "real_unmocked_metadata_collection": True,
        "real_formatting_and_diagnostics_cli": True,
        "diagnostics_exit": result,
        "native_metadata_commands": native_metadata_calls,
        "installed_default_developer_dockerfile_present": False,
        "installed_container_command_exit": container_result,
        "docker_command_started": False,
        "scope": "Fixed diagnostic calls only; no network, VPN, TUN or runtime smoke",
    }, indent=2))


if __name__ == "__main__":
    main()
