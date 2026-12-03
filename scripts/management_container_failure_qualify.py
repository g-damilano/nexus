"""Expert synthetic Docker failure lab; never an installer or VPN launcher.

Uses only a verified local management image and newly labelled G: resources.
Raw commands, errors, host identity and state fingerprints remain PRIVATE.
All containers finish stopped; volumes and evidence are retained for review.
"""
import argparse
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import socket
import subprocess
import time
import tomllib
import urllib.error
import urllib.request
import uuid

_spec = importlib.util.spec_from_file_location(
    "management_container_qualify", Path(__file__).with_name("management_container_qualify.py"))
_helper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_helper)
Docker, NoRedirect, storage_preflight = _helper.Docker, _helper.NoRedirect, _helper.storage_preflight


LABEL = "nexus.qualification.session"
STATE = "/var/lib/nexus"
RECOVERY_MESSAGE = (
    "Cannot start local management. Check private storage permissions and whether "
    "the port is occupied; retry with --port <unused-port>."
)
ROOT_MESSAGE = "Container transport requires a non-root Docker Linux container."


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def resource_name(nonce, suffix, kind):
    require(kind in {"state", "container", "network"}, "Unknown resource kind.")
    return f"nexus-failure-{nonce}-{suffix}-{kind}"


def response_json(raw):
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError):
        return None  # Canonical HTTP error responses may be plain text.


def publication_args(port, root):
    # The root guard precedes networking: a bind collision must not mask it.
    return [] if root else ["--publish", f"127.0.0.1:{port}:8766"]


def owned(info, *, name, nonce, image=None, volume=None, readonly=False):
    """Check exact identity before any stateful container operation."""
    require(info is not None, "Owned container is absent.")
    require(info.get("Name") == "/" + name and bool(info.get("Id")),
            "Container name/identity mismatch.")
    require(info.get("Config", {}).get("Labels", {}).get(LABEL) == nonce,
            "Refusing unowned container.")
    if image is not None:
        require(info.get("Image") == image, "Container image mismatch.")
    if volume is not None:
        mounts = info.get("Mounts", [])
        require(len(mounts) == 1 and mounts[0].get("Type") == "volume"
                and mounts[0].get("Name") == volume
                and mounts[0].get("Destination") == STATE
                and mounts[0].get("RW") is (not readonly),
                "Persistent state boundary mismatch.")
    return info


def failed_start(returncode, info, text, reason):
    """HTTP from a colliding primary cannot establish secondary readiness."""
    require(returncode != 0, "Expected startup failure was reported as success.")
    require(info is not None and not info["State"]["Running"],
            "Failed candidate is running or unobserved.")
    require(reason.lower() in text.lower(), "Expected actionable failure not observed.")
    require(not any(marker in text.casefold() for marker in
                    ("local management:", "container listener ready")),
            "Failed startup printed a ready claim.")
    return True


def occupied_port_failure(returncode, info, text, port):
    failed_start(returncode, info, text, "port is already allocated")
    require(f"Bind for 127.0.0.1:{port} failed" in text,
            "Failure does not identify the exact occupied loopback publication.")
    return True


def startup_diagnostic(returncode, info, text, *, root=False):
    """Accept only bounded canonical diagnostics; old logger failures stay HOLD."""
    reason = ROOT_MESSAGE if root else RECOVERY_MESSAGE
    failed_start(returncode, info, text, reason if text.strip() == reason else "")
    if text.strip() == reason:
        return "PASS"
    # Recognize only the frozen logger failure, never arbitrary traceback text.
    if ("Traceback (most recent call last):" in text
            and "nexus/utilities/logger.py" in text
            and (("PermissionError: [Errno 13]" in text and root)
                 or ("OSError: [Errno 30]" in text and not root))):
        return "HOLD_OLD_LOGGER_TRACEBACK"
    raise ValueError("Unknown or unsafe startup diagnostic.")


def cleanup_container(docker, name, nonce, image):
    """Stop only the exact owned object. Never delete any persistent volume."""
    info = docker.inspect_optional(name)
    if info is None:
        return "absent"
    owned(info, name=name, nonce=nonce, image=image)
    if info["State"]["Running"]:
        docker.call(["stop", "--time", "10", info["Id"]])
    after = owned(docker.inspect_optional(name), name=name, nonce=nonce, image=image)
    require(after["Id"] == info["Id"] and not after["State"]["Running"],
            "Cleanup did not confirm the same stopped object.")
    return "stopped-retained"


def qualify(args):
    storage_preflight(args.workspace)  # Before even a Docker resource is created.
    require(args.context == "desktop-linux", "Only authorized desktop-linux context.")
    require(re.fullmatch(r"sha256:[0-9a-f]{64}", args.image) is not None,
            "Immutable local image ID required.")
    require(18769 <= args.port <= 65535, "Use fresh authorized loopback port >=18769.")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", args.port))  # Fail before touching Docker if occupied.
    nonce = uuid.uuid4().hex[:12]
    directory = args.workspace / ("failures-" + nonce)
    directory.mkdir(parents=True)
    docker = Docker(args.docker, args.context, directory)
    report = {"outcome": "RUNNING", "checks": {}, "cleanup": {},
              "image": args.image, "port": args.port, "storage_preflight": True}
    names = []
    volumes = []
    label = LABEL + "=" + nonce
    network = resource_name(nonce, "bridge", "network")
    resources = {"nonce": nonce, "containers": names, "volumes": volumes, "network": network}
    counter = 0

    def capture(argv):
        nonlocal counter
        counter += 1
        result = subprocess.run(docker.prefix + argv, capture_output=True, encoding="utf-8",
                                errors="replace", timeout=45, env=docker.env)
        (directory / f"command-{counter:03}.json").write_text(json.dumps({
            "argv": docker.prefix + argv, "returncode": result.returncode,
            "stdout": result.stdout, "stderr": result.stderr}, indent=2))
        return result

    def volume(suffix):
        name = resource_name(nonce, suffix, "state")
        docker.call(["volume", "create", "--label", label, name])
        info = docker.json(["volume", "inspect", name, "--format", "{{json .}}"])
        require(info["Name"] == name and info["Labels"].get(LABEL) == nonce,
                "Volume identity mismatch.")
        volumes.append(name)
        return name

    def launch(suffix, state, *, readonly=False, root=False, code=None):
        name = resource_name(nonce, suffix, "container")
        require(docker.inspect_optional(name) is None, "Fresh resource name already exists.")
        names.append(name)  # Record attempt before an ambiguous daemon result.
        argv = ["run", "--pull=never", "--name", name, "--label", label,
                "--network", "none" if code or root else network,
                "--user", "0:0" if root else "10001:10001", "--read-only",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                "--pids-limit", "128", "--memory", "512m", "--cpus", "1",
                "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m", "--mount",
                f"type=volume,source={state},target={STATE}" + (",readonly" if readonly else "")]
        if code is None:
            argv += ["--detach"] + publication_args(args.port, root)
        else:
            argv += ["--entrypoint", "python"]
        argv += [args.image]
        argv += ["-c", code] if code is not None else ["--container-gateway", "--port", str(args.port)]
        result = capture(argv)
        info = owned(docker.inspect_optional(name), name=name, nonce=nonce, image=args.image,
                     volume=state, readonly=readonly)
        host = info["HostConfig"]
        require(host["ReadonlyRootfs"] and host["CapDrop"] == ["ALL"]
                and not host["Privileged"] and not host.get("Devices")
                and info["Config"]["User"] == ("0:0" if root else "10001:10001"),
                "Container hardening mismatch.")
        return name, result, info

    def check(name):
        return owned(docker.inspect_optional(name), name=name, nonce=nonce, image=args.image)

    base = f"http://127.0.0.1:{args.port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    session = {}

    def http(path, method="GET", body=None, authenticated=True):
        headers = {"Origin": base}
        if authenticated:
            headers.update(session)
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(base + path, method=method, headers=headers,
            data=None if body is None else json.dumps(body).encode())
        try:
            response = opener.open(request, timeout=3)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read(1024 * 1024 + 1)
            require(len(raw) <= 1024 * 1024, "HTTP bound exceeded.")
            return response.status, response_json(raw)

    def ready(name):
        identity = check(name)["Id"]
        for _ in range(60):
            info = check(name)
            require(info["Id"] == identity and info["State"]["Running"],
                    "Candidate exited; no HTTP-based false ready.")
            try:
                if http("/health", authenticated=False) == (200, {"management": "available"}):
                    return
            except (OSError, urllib.error.URLError):
                pass
            time.sleep(.25)
        raise TimeoutError("Owned candidate did not become ready.")

    def login(name):
        check(name)
        token = docker.call(["exec", "--user", "10001:10001", name, "python", "-c",
            "from pathlib import Path;print(Path('/var/lib/nexus/bootstrap-token').read_text().strip())"]).strip()
        status, value = http("/api/login", "POST", {"token": token}, authenticated=False)
        require(status == 200 and value["authenticated"], "Protected first access failed.")
        session.update({"X-Nexus-Session": value["session"], "X-Nexus-CSRF": value["csrf"]})

    fingerprint_code = (
        "from pathlib import Path;import hashlib,json,os;"
        "p=Path('/var/lib/nexus');"
        "files=[p/x for x in ['instance-id','credential.key','configuration.json',"
        "'bootstrap-token','bootstrap-auth.json']]+sorted((p/'profiles').rglob('*.ovpn'));"
        "print(json.dumps({'uid':os.getuid(),'files':{str(x.relative_to(p)):"
        "hashlib.sha256(x.read_bytes()).hexdigest() if x.exists() else None for x in files}}))")

    def fingerprint(state):
        _, result, _ = launch("inspect-" + uuid.uuid4().hex[:6], state,
                             readonly=True, code=fingerprint_code)
        require(result.returncode == 0, "Private state inspection failed.")
        value = json.loads(result.stdout)
        require(value["uid"] == 10001, "State inspection was not non-root.")
        return value["files"]

    def exited(name):
        for _ in range(60):
            info = check(name)
            if not info["State"]["Running"]:
                return info
            time.sleep(.25)
        raise TimeoutError("Expected startup rejection did not exit.")

    try:
        image = docker.json(["image", "inspect", args.image, "--format", "{{json .}}"])
        require(image["Id"] == args.image and image["Os"] == "linux"
                and image["Config"]["User"] == "10001:10001"
                and image["Config"]["Entrypoint"] == ["nexus-management"],
                "Verified management image required.")
        (directory / "host-image-private.json").write_text(json.dumps({
            "image": image, "version": docker.json(["version", "--format", "{{json .}}"]),
            "info": docker.json(["info", "--format", "{{json .}}"])}))
        docker.call(["network", "create", "--label", label, network])
        primary_state, second_state, root_state = (volume(x) for x in ("primary", "collision", "root"))
        primary, result, _ = launch("primary", primary_state)
        require(result.returncode == 0, "Primary launch failed.")
        ready(primary)
        proof = json.loads(docker.call(["exec", primary, "python", "-c",
            "import nexus,pathlib,hashlib,json,os,sys; p=pathlib.Path(nexus.__file__).parent;"
            "print(json.dumps({'uid':os.getuid(),'python':sys.version,'import':str(p),"
            "'files':{'src/nexus/'+str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() "
            "for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts}}))"]))
        expected = json.loads((args.source / "docs/web-control-centre/evidence/ux-remediation/"
            "stage01/integration-container/installed-package-proof.json").read_text())["files"]
        require(proof["uid"] == 10001 and "site-packages" in proof["import"]
                and proof["files"] == expected and len(expected) == 92,
                "Installed source identity mismatch.")
        (directory / "installed-proof-private.json").write_text(json.dumps(proof))
        metadata = json.loads(docker.call(["exec", primary, "python", "-c",
            "from importlib.metadata import distribution;from pathlib import Path;import json,hashlib;"
            "d=distribution('nexus-router');p=Path('/usr/local/bin/nexus-management');"
            "print(json.dumps({'entrypoints':{e.name:e.value for e in d.entry_points if e.group=='console_scripts'},"
            "'launcher_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'launcher':p.read_text()}))"]))
        source_pyproject = (args.source / "pyproject.toml").read_bytes()
        require(metadata["entrypoints"] == tomllib.loads(source_pyproject.decode())["project"]["scripts"]
                and metadata["entrypoints"]["nexus-management"] == "nexus.management.bootstrap:main"
                and "from nexus.management.bootstrap import main" in metadata["launcher"]
                and "nexus.management.server" not in metadata["launcher"],
                "Installed console metadata/launcher boundary mismatch.")
        report["packaging"] = {key: value for key, value in metadata.items() if key != "launcher"}
        report["packaging"]["source_pyproject_sha256"] = hashlib.sha256(source_pyproject).hexdigest()
        require(http("/api/configuration", authenticated=False)[0] == 401, "API not protected.")
        login(primary)
        profile = b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n<key>\nPRIVATE SYNTHETIC KEY\n</key>\n"
        status, value = http("/api/profiles", "POST", {"region": "FailureLab",
            "filename": "endpoint.ovpn", "content_base64": base64.b64encode(profile).decode()})
        require(status == 201 and value["runtime_applied"] is False, "Synthetic import failed.")
        endpoint = value["profile"]["endpoint_id"]
        revision = http("/api/configuration")[1]["revision"]
        status, configuration = http("/api/services", "POST", {"expected_revision": revision,
            "service_id": "failure-lab", "port": 19081, "endpoint_ids": [endpoint], "region": "FailureLab"})
        require(status == 200 and configuration["runtime_applied"] is False, "Desired save failed.")
        before = fingerprint(primary_state)
        primary_id = check(primary)["Id"]
        report["checks"]["initial_protected_desired_state_and_92_installed_files"] = True

        secondary, result, info = launch("collision", second_state)
        occupied_port_failure(result.returncode, info, result.stdout + result.stderr, args.port)
        require(check(primary)["Id"] == primary_id and check(primary)["State"]["Running"],
                "Collision affected primary lifecycle.")
        require(http("/api/configuration") == (200, configuration)
                and http("/api/configuration", authenticated=False)[0] == 401
                and fingerprint(primary_state) == before, "Collision altered primary/auth/state.")
        report["checks"]["occupied_port_rejected_primary_unaffected"] = True

        # Issue an unconsumed first-access token, then preserve ALL protected bytes.
        docker.call(["restart", "--time", "10", check(primary)["Id"]])
        session.clear()
        ready(primary)
        before_readonly = fingerprint(primary_state)
        docker.call(["stop", "--time", "10", check(primary)["Id"]])
        readonly, result, _ = launch("readonly", primary_state, readonly=True)
        require(result.returncode == 0, "Daemon failed instead of application read-only test.")
        info = exited(readonly)
        # Docker logs can write application stderr to the CLI's stderr.
        logs_result = capture(["logs", readonly])
        text = logs_result.stdout + logs_result.stderr
        diagnostic = startup_diagnostic(info["State"]["ExitCode"], info, text)
        report["checks"]["readonly_bounded_recovery_diagnostic"] = diagnostic == "PASS"
        report["findings"] = [] if diagnostic == "PASS" else [{"id": "F01", "outcome": diagnostic}]
        require(fingerprint(primary_state) == before_readonly,
                "Read-only failure changed protected bytes.")
        report["checks"]["readonly_state_rejected_all_protected_bytes_unchanged"] = True
        docker.call(["start", check(primary)["Id"]])
        ready(primary)
        require(http("/api/configuration", authenticated=False)[0] == 401, "Recovery API not protected.")
        login(primary)
        after = fingerprint(primary_state)
        require(http("/api/configuration") == (200, configuration)
                and all(after[k] == v for k, v in before.items()
                        if k not in {"bootstrap-token", "bootstrap-auth.json"}),
                "Read-write recovery lost desired state/identity/key/profile.")
        require(check(primary)["Id"] == primary_id, "Primary replaced during recovery.")
        report["checks"]["readwrite_recovery_same_instance_and_protected_first_access"] = True

        empty = fingerprint(root_state)
        _, root_tree, _ = launch("root-tree-before", root_state, readonly=True,
            code="from pathlib import Path;import json;print(json.dumps(sorted(str(x.relative_to('/var/lib/nexus')) for x in Path('/var/lib/nexus').rglob('*'))))")
        require(root_tree.returncode == 0 and json.loads(root_tree.stdout) == [],
                "Root case did not start with empty volume.")
        root, result, _ = launch("root", root_state, root=True)
        require(result.returncode == 0, "Daemon failed instead of root application test.")
        info = exited(root)
        result = capture(["logs", root])
        text = result.stdout + result.stderr
        diagnostic = startup_diagnostic(info["State"]["ExitCode"], info, text, root=True)
        report["checks"]["default_root_reaches_explicit_guard"] = diagnostic == "PASS"
        if diagnostic != "PASS":
            report["findings"].append({"id": "F02", "outcome": diagnostic})
        require(fingerprint(root_state) == empty and all(v is None for v in empty.values()),
                "Root rejection changed fresh protected state.")
        _, root_tree, _ = launch("root-tree-after", root_state, readonly=True,
            code="from pathlib import Path;import json;print(json.dumps(sorted(str(x.relative_to('/var/lib/nexus')) for x in Path('/var/lib/nexus').rglob('*'))))")
        require(root_tree.returncode == 0 and json.loads(root_tree.stdout) == [],
                "Root rejection wrote unexpected state.")
        report["checks"]["default_root_failure_preserves_empty_state"] = True
        safety = json.loads(docker.call(["exec", primary, "python", "-c",
            "import pathlib,shutil,json;print(json.dumps({'tun':pathlib.Path('/dev/net/tun').exists(),"
            "'openvpn':shutil.which('openvpn') is not None,"
            "'caps':[x for x in pathlib.Path('/proc/self/status').read_text().splitlines() if x.startswith('CapEff:')][0]}))"]))
        require(not safety["tun"] and not safety["openvpn"]
                and int(safety["caps"].split(':')[1].strip(), 16) == 0, "VPN authority observed.")
        report["checks"]["no_vpn_binary_tun_or_effective_capabilities"] = True
        (directory / "protected-fingerprints-private.json").write_text(json.dumps({
            "initial": before, "before_readonly": before_readonly, "after": after}))
        report["outcome"] = "HOLD_PRODUCT_DIAGNOSTICS" if report.get("findings") else "PASS"
    except Exception as error:
        report["outcome"] = "FAIL"
        report["failure_type"] = type(error).__name__
        raise
    finally:
        for name in names:
            try:
                report["cleanup"][name] = cleanup_container(docker, name, nonce, args.image)
            except Exception:
                report["cleanup"][name] = "UNKNOWN_OR_REFUSED"
                report["outcome"] = "FAIL_CLEANUP"
        (directory / "resources-private.json").write_text(json.dumps(resources, indent=2))
        (directory / "report.json").write_text(json.dumps(report, indent=2))
        print(str(directory), flush=True)
    require(report["outcome"] == "PASS", "Failure lab held; inspect private evidence.")
    return directory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docker", type=Path, required=True)
    parser.add_argument("--context", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18769)
    qualify(parser.parse_args())
