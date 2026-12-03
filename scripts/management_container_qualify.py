"""Expert isolated Docker/Desktop qualification, never a live routing launcher.

Requires the already-running local Linux engine and verified G: storage. Creates
only uniquely labelled resources; never starts/stops/prunes unrelated workloads.
Private state, logs and bootstrap material stay on G:, outside build context.
"""
import argparse
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
import uuid


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def storage_preflight(workspace):
    if os.name != "nt" or workspace.resolve().drive.upper() != "G:":
        raise ValueError("This qualification requires the authorized G: workspace.")
    if shutil.disk_usage("G:/").free < 10 * 2**30:
        raise ValueError("G: requires at least 10 GiB free for bounded qualification.")
    import winreg
    paths = []
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                       r"Software\Microsoft\Windows\CurrentVersion\Lxss") as root:
        index = 0
        while True:
            try:
                name = winreg.EnumKey(root, index)
            except OSError:
                break
            index += 1
            with winreg.OpenKey(root, name) as key:
                if winreg.QueryValueEx(key, "DistributionName")[0] == "docker-desktop":
                    paths.append(winreg.QueryValueEx(key, "BasePath")[0])
    if not paths or not all(re.search(r"(?:^|[?\\])G:\\", path, re.I) for path in paths):
        raise ValueError("Docker WSL storage must be verified on G: before creating resources.")
    # Use the OS-known folder, not a caller-overridable test/temp environment.
    folder = ctypes.create_unicode_buffer(32768)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x001C, None, 0, folder) != 0:
        raise ValueError("Cannot verify the current user's actual Docker data location.")
    legacy = Path(folder.value) / "Docker/wsl"
    if legacy.exists() and any(legacy.rglob("*.vhdx")):
        raise ValueError("Default C: Docker VHD remains; resolve storage before qualification.")
    if not any(Path("G:/Docker").rglob("docker_data.vhdx")):
        raise ValueError("Docker data disk not observed below the authorized G:/Docker.")


class Docker:
    def __init__(self, executable, context, directory):
        self.prefix = [str(executable), "--context", context]
        self.directory = directory
        self.env = dict(os.environ, TMP=str(directory), TEMP=str(directory))
        if os.environ.get("DOCKER_HOST"):
            raise ValueError("Remove Docker host override before local qualification.")
        endpoint = self.json(["context", "inspect", context, "--format",
                              "{{json .Endpoints.docker.Host}}"])
        if not endpoint.startswith("npipe:////./pipe/"):
            raise ValueError("Only the local Docker Desktop named pipe is authorized.")
        if self.json(["version", "--format", "{{json .Server}}"])["Os"] != "linux":
            raise ValueError("Linux engine required.")

    def call(self, args, *, timeout=45):
        result = subprocess.run(self.prefix + args, capture_output=True, encoding="utf-8",
                                errors="replace", timeout=timeout, env=self.env)
        if result.returncode:
            # Private errors may contain daemon/host inventory; never echo them.
            (self.directory / "docker-error.log").write_text(result.stdout + result.stderr)
            raise RuntimeError("Owned Docker operation failed; private evidence retained on G:.")
        return result.stdout

    def json(self, args):
        return json.loads(self.call(args))

    def inspect_optional(self, name):
        result = subprocess.run(self.prefix + ["inspect", name, "--format", "{{json .}}"],
            capture_output=True, encoding="utf-8", errors="replace", timeout=15, env=self.env)
        if result.returncode:
            # Never assume a failed CLI operation means an async daemon action
            # did not happen. Distinguish absence from an unreachable engine.
            message = result.stderr.casefold()
            if "no such object" in message or "no such container" in message:
                return None
            raise RuntimeError("Container cleanup status unknown; engine query failed.")
        return json.loads(result.stdout)


def qualify(args):
    storage_preflight(args.workspace)
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", args.image):
        raise ValueError("Use the verified local immutable image ID, not a registry tag.")
    if not 1024 <= args.port <= 65535:
        raise ValueError("Use an explicit unprivileged loopback management port.")
    nonce = uuid.uuid4().hex[:12]
    directory = args.workspace / ("container-" + nonce)
    directory.mkdir(parents=True)
    docker = Docker(args.docker, args.context, directory)
    name, volume, network = ("nexus-qual-" + nonce + suffix for suffix in ("", "-state", "-network"))
    label = "nexus.qualification.session=" + nonce
    image = docker.json(["image", "inspect", args.image, "--format", "{{json .}}"])
    if (image["Os"] != "linux" or image["Config"]["User"] != "10001:10001"
            or image["Config"]["Entrypoint"] != ["nexus-management"]):
        raise ValueError("Expected the verified unprivileged management image.")
    base = f"http://127.0.0.1:{args.port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    session, csrf = "", ""
    report = dict(storage_drive="G:", default_C_vhd_count=0, image_id=args.image,
                  scope="Actual Docker Linux management-only installation, HTTP, restart/recreate and idle SIGKILL; no live VPN",
                  checks={}, outcome="RUNNING")
    def http(path, method="GET", body=None, headers=None):
        values = {"Origin": base}
        if session:
            values.update({"X-Nexus-Session": session, "X-Nexus-CSRF": csrf})
        values.update(headers or {})
        data = None if body is None else json.dumps(body).encode()
        if data is not None:
            values["Content-Type"] = "application/json"
        request = urllib.request.Request(base + path, data=data, headers=values, method=method)
        try:
            response = opener.open(request, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read(6 * 1024 * 1024 + 1)
            if len(raw) > 6 * 1024 * 1024:
                raise ValueError("Qualification response exceeded bound.")
            try:
                value = json.loads(raw)
            except (ValueError, UnicodeError):
                value = None
            return response.status, value, dict(response.headers)

    def ready():
        for _ in range(40):
            try:
                status, body, _ = http("/health")
                if status == 200 and body == {"management": "available"}:
                    return
            except (OSError, urllib.error.URLError):
                pass
            if not docker.json(["inspect", name, "--format", "{{json .State}}"])["Running"]:
                raise RuntimeError("Owned management container exited during startup.")
            time.sleep(.25)
        raise TimeoutError("Published loopback health was not ready.")

    def owned():
        info = docker.json(["inspect", name, "--format", "{{json .}}"])
        if info["Config"].get("Labels", {}).get("nexus.qualification.session") != nonce:
            raise ValueError("Refusing to modify a container outside this qualification.")
        return info

    def create():
        nonlocal created, attempted
        attempted = True
        docker.call(["run", "--detach", "--pull=never", "--name", name, "--label", label,
            "--network", network, "--user", "10001:10001", "--read-only", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges:true", "--pids-limit", "128", "--memory", "512m",
            "--cpus", "1", "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m",
            "--publish", f"127.0.0.1:{args.port}:8766",
            "--mount", f"type=volume,source={volume},target=/var/lib/nexus",
            args.image, "--container-gateway", "--port", str(args.port)])
        created = True
        ready()
        info = owned()
        bindings = info["HostConfig"]["PortBindings"]
        assert bindings == {"8766/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(args.port)}]}
        assert info["HostConfig"]["ReadonlyRootfs"] and info["HostConfig"]["CapDrop"] == ["ALL"]
        assert not info["HostConfig"]["Privileged"] and not info["HostConfig"].get("Devices")
        assert set(info["NetworkSettings"]["Networks"]) == {network}
        return info["Id"]

    def execute(code):
        return docker.call(["exec", "--user", "10001:10001", name, "python", "-c", code])

    def token():
        return execute("from pathlib import Path;print(Path('/var/lib/nexus/bootstrap-token').read_text().strip())").strip()

    def login():
        nonlocal session, csrf
        status, value, _ = http("/api/login", "POST", {"token": token()})
        assert status == 200 and value["authenticated"]
        session, csrf = value["session"], value["csrf"]

    def fingerprints():
        return json.loads(execute(
            "from pathlib import Path;import json,hashlib,os,shutil;"
            "p=Path('/var/lib/nexus');files=[p/'configuration.json',p/'instance-id',p/'credential.key',*sorted((p/'profiles').rglob('*.ovpn'))];"
            "print(json.dumps({'digests':{str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in files},"
            "'uid':os.getuid(),'gid':os.getgid(),'state_mode':oct(p.stat().st_mode&511),'key_mode':oct((p/'credential.key').stat().st_mode&511),"
            "'openvpn':shutil.which('openvpn') is not None,'tun':Path('/dev/net/tun').exists(),"
            "'caps':[x.split(':',1)[1].strip() for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('CapEff:')][0]}))"))

    created = False
    attempted = False
    try:
        docker.call(["volume", "create", "--label", label, volume])
        # Match the supplied Compose's dedicated bridge. Desktop's --internal
        # network did not forward published Windows loopback ports in replay.
        docker.call(["network", "create", "--label", label, network])
        assert docker.json(["network", "inspect", network, "--format", "{{json .Internal}}"]) is False
        identity = create()
        created = True
        assert http("/api/configuration")[0] == 401
        assert http("/health", headers={"Origin": "http://foreign.invalid"})[0] == 403
        assert http("/health", headers={"Host": "foreign.invalid"})[0] == 403
        assert http("/health", headers={"X-Forwarded-For": "127.0.0.1"})[0] == 403
        assert http("/health?unexpected=1")[0] == 400
        health_headers = http("/health")[2]
        assert health_headers.get("Cache-Control") == "no-store"
        login()
        assert http("/api/history/backup", "POST", {}, {"X-Nexus-CSRF": "wrong"})[0] == 403
        assert http("/api/configuration")[1]["services"] == []
        profile = (b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
                   b"<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
                   b"<key>\nPRIVATE SYNTHETIC KEY\n</key>\n")
        status, result, _ = http("/api/profiles", "POST", {"region":"Qualification",
            "filename":"endpoint.ovpn", "content_base64":base64.b64encode(profile).decode()})
        assert status == 201 and result["runtime_applied"] is False
        endpoint = result["profile"]["endpoint_id"]
        configuration = http("/api/configuration")[1]
        status, configuration, _ = http("/api/services", "POST", {
            "expected_revision":configuration["revision"], "service_id":"qualification-service",
            "port":19080, "endpoint_ids":[endpoint], "region":"Qualification"})
        assert status == 200 and configuration["runtime_applied"] is False
        before = fingerprints()
        assert before["uid"] == before["gid"] == 10001
        assert before["state_mode"] == "0o700" and before["key_mode"] == "0o600"
        assert not before["openvpn"] and not before["tun"] and int(before["caps"], 16) == 0
        report["checks"]["protected_first_access_and_desired_configuration"] = True
        report["checks"]["nonroot_readonly_no_capabilities_or_vpn"] = True
        for phase in ("restart", "recreate", "idle_sigkill"):
            owned()
            if phase == "restart":
                docker.call(["restart", "--time", "10", name])
                ready()
            elif phase == "recreate":
                docker.call(["stop", "--time", "10", name])
                docker.call(["rm", name])  # Only this labelled disposable container; volume is retained.
                created = False
                attempted = False
                assert create() != identity
            else:
                docker.call(["kill", "--signal", "KILL", name])
                assert owned()["State"]["ExitCode"] == 137
                docker.call(["start", name])
                ready()
            assert http("/api/configuration")[0] == 401  # Prior session revoked.
            session, csrf = "", ""
            login()
            after = http("/api/configuration")[1]
            assert after["revision"] == configuration["revision"] and after["services"] == configuration["services"]
            assert fingerprints() == before
            report["checks"][phase + "_preserves_state_and_revokes_session"] = True
        report["checks"]["dedicated_bridge_and_host_loopback_publication"] = True
        report["outcome"] = "PASS"
        if args.keep_running:
            owned()
            docker.call(["restart", "--time", "10", name])
            session, csrf = "", ""
            ready()
            # Qualified preview login remains private, outside all build inputs.
            import sys
            sys.path.insert(0, str(args.source / "src"))
            from nexus.management.bootstrap import private_write
            private_write(directory / "browser-login.token", token().encode(), create_only=True)
        (directory / "private-resources.json").write_text(json.dumps({
            "container":name, "volume":volume, "network":network, "url":base,
            "image":args.image, "docker":str(args.docker), "context":args.context}, indent=2)+"\n")
    except Exception as error:
        report["outcome"] = "FAIL"
        report["failure_type"] = type(error).__name__
        raise
    finally:
        if attempted and (report["outcome"] != "PASS" or not args.keep_running):
            try:
                info = docker.inspect_optional(name)
                if info is None:
                    report["cleanup"] = "owned_container_absent"
                elif info["Config"].get("Labels", {}).get("nexus.qualification.session") != nonce:
                    report["cleanup"] = "refused_unowned_container"
                    report["outcome"] = "FAIL_CLEANUP_OWNERSHIP"
                else:
                    if info["State"]["Running"]:
                        docker.call(["stop", "--time", "10", name])
                    report["cleanup"] = "owned_container_stopped"
            except Exception:
                report["cleanup"] = "UNKNOWN_REQUIRES_ENGINE_RECHECK"
                report["outcome"] = "FAIL_CLEANUP_UNKNOWN"
        (directory / "report.json").write_text(json.dumps(report, indent=2)+"\n")
        print(str(directory), flush=True)
    if report["outcome"] != "PASS":
        raise RuntimeError("Qualification cleanup was not confirmed; inspect retained private evidence.")
    return directory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docker", type=Path, required=True)
    parser.add_argument("--context", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18765)
    parser.add_argument("--keep-running", action="store_true")
    qualify(parser.parse_args())
