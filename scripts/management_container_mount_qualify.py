"""Expert missing/wrong mount observation, not an installer or launch adapter.

Only new labelled containers and a fresh labelled wrong-target volume are used.
Docker's own anonymous volumes are discovered before startup, checked fresh,
never modified/deleted by this tool, and retained with exact private lineage.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import socket
import time
import urllib.error
import urllib.request
import uuid


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guards = load("management_container_failure_qualify")
preflight = load("management_deployment_preflight")
STATE = preflight.STATE
WRONG = "/var/lib/nexus-wrong"
require = guards.require


def fresh_anonymous_state(info, preexisting, *, wrong_volume=None):
    """Verify Docker-created state lineage, never adopt a pre-existing volume."""
    mounts = info["Mounts"]
    require(len(mounts) == (2 if wrong_volume else 1), "Unexpected mounts.")
    canonical = [m for m in mounts if m["Destination"] == STATE]
    require(len(canonical) == 1, "Missing or ambiguous Docker state mount.")
    state = canonical[0]
    require(state["Type"] == "volume" and state["RW"] is True and bool(state.get("Name"))
            and state["Name"] not in preexisting, "State is not a newly created Docker volume.")
    if wrong_volume:
        wrong = [m for m in mounts if m["Destination"] == WRONG]
        require(len(wrong) == 1 and wrong[0]["Type"] == "volume"
                and wrong[0]["Name"] == wrong_volume and wrong[0]["RW"] is True
                and state["Name"] != wrong_volume, "Wrong-target experiment boundary mismatch.")
    return state["Name"]


def anonymous_volume_metadata(info, expected_name):
    require(info["Name"] == expected_name
            and info.get("Labels") == {"com.docker.volume.anonymous": ""},
            "Unqualified anonymous-volume metadata or foreign volume labels.")


def qualify(args):
    guards.storage_preflight(args.workspace)
    require(args.context == "desktop-linux", "Only authorized local desktop-linux context.")
    require(re.fullmatch(r"sha256:[0-9a-f]{64}", args.image) is not None, "Immutable local image required.")
    require(18771 <= args.port <= 65535, "Use a checked unused authorized port >=18771.")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", args.port))
    nonce = uuid.uuid4().hex[:12]
    directory = args.workspace / ("mounts-" + nonce)
    directory.mkdir(parents=True)
    docker = guards.Docker(args.docker, args.context, directory)
    label = guards.LABEL + "=" + nonce
    names, commands, lineage = [], [], {}
    network = "nexus-mount-" + nonce + "-network"
    wrong_volume = "nexus-mount-" + nonce + "-wrong-state"
    report = {"outcome": "RUNNING", "cases": {}, "cleanup": {}, "image": args.image,
              "storage_preflight": True, "port": args.port}

    def call(argv):
        commands.append(docker.prefix + argv)
        return docker.call(argv)

    def inspect(name):
        info = guards.owned(docker.inspect_optional(name), name=name, nonce=nonce, image=args.image)
        if name in lineage:
            saved = lineage[name]
            require(info["Id"] == saved["id"] and info["Mounts"] == saved["mounts"],
                    "Owned container identity/state boundary changed.")
        return info

    base = f"http://127.0.0.1:{args.port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), guards.NoRedirect())

    def http(path, body=None, session=None):
        headers = {"Origin": base, "Content-Type": "application/json"}
        if session:
            headers.update(session)
        request = urllib.request.Request(base + path, headers=headers,
            data=None if body is None else json.dumps(body).encode())
        try:
            response = opener.open(request, timeout=3)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read(1024 * 1024 + 1)
            require(len(raw) <= 1024 * 1024, "HTTP bound exceeded.")
            return response.status, guards.response_json(raw)

    def ready(name):
        for _ in range(60):
            require(inspect(name)["State"]["Running"], "Owned management startup exited.")
            try:
                if http("/health") == (200, {"management": "available"}):
                    return
            except (OSError, urllib.error.URLError):
                pass
            time.sleep(.25)
        raise TimeoutError("Owned management did not become reachable.")

    def start_case(suffix, wrong=False):
        name = "nexus-mount-" + nonce + "-" + suffix
        require(docker.inspect_optional(name) is None, "Fresh name already exists.")
        # Inventory is private and used only to prohibit adopting existing state.
        preexisting = set(call(["volume", "ls", "--quiet"]).splitlines())
        names.append(name)
        argv = ["create", "--pull=never", "--name", name, "--label", label,
                "--network", network, "--user", "10001:10001", "--read-only",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                "--pids-limit", "128", "--memory", "512m", "--cpus", "1",
                "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
                "--publish", f"127.0.0.1:{args.port}:8766"]
        declaration = []
        if wrong:
            argv += ["--mount", f"type=volume,source={wrong_volume},target={WRONG}"]
            declaration = [{"type": "volume", "source": wrong_volume, "target": WRONG, "read_only": False}]
        call(argv + [args.image, "--container-gateway", "--port", str(args.port)])
        info = inspect(name)
        state = fresh_anonymous_state(info, preexisting, wrong_volume=wrong_volume if wrong else None)
        volume_info = json.loads(call(["volume", "inspect", state, "--format", "{{json .}}"]))
        anonymous_volume_metadata(volume_info, state)
        host = info["HostConfig"]
        require(host["ReadonlyRootfs"] and host["CapDrop"] == ["ALL"]
                and not host["Privileged"] and not host.get("Devices")
                and info["Config"]["User"] == "10001:10001"
                and host["PortBindings"] == {"8766/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(args.port)}]},
                "Management-only authority/publication mismatch.")
        lineage[name] = {"id": info["Id"], "mounts": info["Mounts"], "state": state,
                         "volume": volume_info, "declared": declaration}
        call(["start", inspect(name)["Id"]])
        ready(name)
        require(http("/api/configuration")[0] == 401, "Fresh API was not protected.")
        token = call(["exec", name, "python", "-c",
            "from pathlib import Path;print(Path('/var/lib/nexus/bootstrap-token').read_text().strip())"]).strip()
        status, login = http("/api/login", {"token": token})
        require(status == 200 and login["authenticated"], "Protected login failed.")
        session = {"X-Nexus-Session": login["session"], "X-Nexus-CSRF": login["csrf"]}
        status, configuration = http("/api/configuration", session=session)
        require(status == 200 and configuration["services"] == [], "Expected new unconfigured desired state.")
        proof = json.loads(call(["exec", name, "python", "-c",
            "import nexus,os,hashlib,json,shutil;from pathlib import Path;from importlib.metadata import distribution;"
            "p=Path('/var/lib/nexus');n=Path(nexus.__file__).parent;"
            "print(json.dumps({'uid':os.getuid(),'import':str(n),"
            "'files':{'src/nexus/'+str(x.relative_to(n)):hashlib.sha256(x.read_bytes()).hexdigest() "
            "for x in n.rglob('*') if x.is_file() and '__pycache__' not in x.parts},"
            "'entry':{e.name:e.value for e in distribution('nexus-router').entry_points if e.group=='console_scripts'},"
            "'digests':{x:hashlib.sha256((p/x).read_bytes()).hexdigest() for x in ['instance-id','credential.key','configuration.json']},"
            "'wrong_empty':not any(Path('/var/lib/nexus-wrong').iterdir()) if Path('/var/lib/nexus-wrong').exists() else None,"
            "'tun':Path('/dev/net/tun').exists(),'openvpn':shutil.which('openvpn') is not None,"
            "'caps':[x.split(':',1)[1].strip() for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('CapEff:')][0]}))"]))
        expected = json.loads((args.source / "docs/web-control-centre/evidence/ux-remediation/"
            "stage02/integration-container/installed-package-proof.json").read_text())["files"]
        require(proof["files"] == expected and len(expected) == 92
                and proof["uid"] == 10001 and "site-packages" in proof["import"]
                and proof["entry"]["nexus-management"] == "nexus.management.bootstrap:main"
                and not proof["tun"] and not proof["openvpn"] and int(proof["caps"], 16) == 0,
                "Installed artifact/management-only identity mismatch.")
        if wrong:
            require(proof["wrong_empty"] is True, "Wrong-target volume unexpectedly received files.")
        (directory / (suffix + "-proof-private.json")).write_text(json.dumps(proof, indent=2))
        decision = preflight.state_mount_preflight(declaration, info["Mounts"])
        require(decision["outcome"] == "BLOCKED", "Preflight falsely approved missing/wrong declaration.")
        report["cases"][suffix] = {
            "management_healthy": True, "protected_first_access": True,
            "actual_state": "fresh Docker-injected anonymous volume",
            "explicit_state_declaration": bool(declaration), "preflight": decision,
            "wrong_volume_empty": proof["wrong_empty"] if wrong else None,
            "all_92_installed_files_match": True, "management_only": True}
        call(["stop", "--time", "10", inspect(name)["Id"]])
        require(not inspect(name)["State"]["Running"], "Owned container did not stop.")
        return name, proof

    try:
        image = json.loads(call(["image", "inspect", args.image, "--format", "{{json .}}"]))
        require(image["Id"] == args.image and image["Os"] == "linux"
                and image["Config"]["User"] == "10001:10001"
                and image["Config"]["Entrypoint"] == ["nexus-management"]
                and image["Config"]["Volumes"] == {STATE: {}}, "Expected management image VOLUME contract.")
        (directory / "host-image-private.json").write_text(json.dumps({
            "image": image, "version": docker.json(["version", "--format", "{{json .}}"]),
            "info": docker.json(["info", "--format", "{{json .}}"])}))
        call(["network", "create", "--label", label, network])
        call(["volume", "create", "--label", label, wrong_volume])
        v = json.loads(call(["volume", "inspect", wrong_volume, "--format", "{{json .}}"]))
        require(v["Name"] == wrong_volume and v["Labels"].get(guards.LABEL) == nonce,
                "Wrong-target synthetic volume not owned.")
        first, before = start_case("absent")
        second, after = start_case("absent-recreate")
        require(lineage[first]["state"] != lineage[second]["state"]
                and before["digests"]["instance-id"] != after["digests"]["instance-id"]
                and before["digests"]["credential.key"] != after["digests"]["credential.key"],
                "Recreate unexpectedly reused prior anonymous state.")
        # Existence is retained-state evidence, not a claim that old bytes were
        # re-read after stop or that a normal installer promised this behavior.
        require(json.loads(call(["volume", "inspect", lineage[first]["state"],
            "--format", "{{json .Name}}"])) == lineage[first]["state"], "Old anonymous state disappeared.")
        report["recreate"] = {"new_anonymous_volume": True, "new_identity_and_key": True,
                              "old_volume_retained": True, "lost_data_claim": False}
        start_case("wrong-target", wrong=True)
        report["outcome"] = "PASS_OBSERVATION_ONLY"
    except Exception as error:
        report["outcome"] = "FAIL"
        report["failure_type"] = type(error).__name__
        raise
    finally:
        for name in names:
            try:
                report["cleanup"][name] = guards.cleanup_container(docker, name, nonce, args.image)
            except Exception:
                report["cleanup"][name] = "UNKNOWN_OR_REFUSED"
                report["outcome"] = "FAIL_CLEANUP"
        (directory / "resources-private.json").write_text(json.dumps({
            "nonce": nonce, "containers": names, "lineage": lineage,
            "network": network, "wrong_volume": wrong_volume}, indent=2))
        (directory / "commands-private.json").write_text(json.dumps(commands, indent=2))
        (directory / "report.json").write_text(json.dumps(report, indent=2))
        print(str(directory), flush=True)
    require(report["outcome"] == "PASS_OBSERVATION_ONLY", "Mount observation held; inspect private evidence.")
    return directory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docker", type=Path, required=True)
    parser.add_argument("--context", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18771)
    qualify(parser.parse_args())
