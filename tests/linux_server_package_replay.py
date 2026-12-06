"""Fixed non-root Linux-container proof; never run on a host.

Requires externally enforced network=none, read-only root, cap-drop=ALL,
no-new-privileges, bounded resources, tmpfs /work and read-only /proof.
This tests the .deb payload and actual application, NOT apt or systemd PID1.
"""
import hashlib
import http.client
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(arguments, **kwargs):
    return subprocess.run(
        arguments, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        timeout=60, check=True, **kwargs,
    )


def run():
    if sys.platform != "linux" or not Path("/.dockerenv").is_file() or os.getuid() != 10001:
        raise RuntimeError("owned_nonroot_linux_container_required")
    report = {"outcome": "HOLD", "phase": "package", "real_systemd_install": False,
              "host_changes": False, "vpn_actions": 0}
    child = None
    try:
        artifact = Path("/proof/artifact")
        metadata = json.loads((artifact / "package.json").read_bytes())
        name = metadata["package"]
        if not re.fullmatch(r"nexus-server_0\.1\.0\+candidate\.[0-9a-f]{12}_all\.deb", name):
            raise ValueError("package_filename_rejected")
        package = artifact / name
        if digest(package) != metadata["sha256"]:
            raise ValueError("package_digest_mismatch")
        work = Path("/work")
        root, control = work / "root", work / "control"
        command(["dpkg-deb", "--info", str(package)])
        command(["dpkg-deb", "--extract", str(package), str(root)])
        command(["dpkg-deb", "--control", str(package), str(control)])
        for script in ("preinst", "postinst", "prerm", "postrm"):
            command(["/bin/sh", "-n", str(control / script)])
        refused = []
        for operation in ("install", "upgrade"):
            result = subprocess.run(
                ["/bin/sh", str(control / "preinst"), operation],
                capture_output=True, timeout=5, check=False,
            )
            if result.returncode != 1:
                raise ValueError("preinst_refusal_unverified")
            refused.append(operation)
        report["dpkg_deb_parse_extract"] = True
        report["maintainer_shell_syntax"] = True
        report["preinst_refused_operations"] = refused
        # Execute the exact override-detection shell block against synthetic
        # directories. No systemd manager or host paths are mocked into success.
        preflight = (control / "preinst").read_text()
        block = preflight[
            preflight.index('[ -n "$unit_paths" ]'):
            preflight.index("for path in /opt/nexus")
        ]
        unit_root, runtime_root = work / "units", work / "runtime-units"
        unit_root.mkdir()
        runtime_root.mkdir()
        checker = work / "check-overrides.sh"
        checker.write_text("unit_paths=" + shlex.quote(str(unit_root) + " " + str(runtime_root)) + "\n" + block)
        command(["/bin/sh", str(checker)])
        rejected = []
        for name in (
            "nexus-management.service", "nexus-management.service.d",
            "nexus-.service.d", "service.d",
        ):
            path = runtime_root / name
            path.mkdir() if name.endswith(".d") else path.write_bytes(b"synthetic override only")
            result = subprocess.run(
                ["/bin/sh", str(checker)], capture_output=True, timeout=5, check=False,
            )
            if result.returncode != 1:
                raise ValueError("applicable_override_accepted")
            rejected.append(name)
            path.rmdir() if path.is_dir() else path.unlink()
        unrelated = runtime_root / "other.service.d"
        unrelated.mkdir()
        command(["/bin/sh", str(checker)])
        report["synthetic_override_block_refusals"] = rejected
        report["unrelated_override_not_rejected"] = True
        report["phase"] = "payload-install"
        release = metadata["manifest"]["wheel_sha256"]
        directory = root / "opt/nexus/releases" / release
        wheel = directory / "nexus_router-0.1.0-py3-none-any.whl"
        if digest(wheel) != release:
            raise ValueError("wheel_digest_mismatch")
        venv = directory / "venv"
        command([sys.executable, "-I", "-B", "-m", "venv", "--system-site-packages", str(venv)])
        python = str(venv / "bin/python")
        command([python, "-I", "-B", "-m", "pip", "--isolated", "install", "--no-index", "--no-deps",
                 "--no-compile", "--ignore-installed", str(wheel)])
        package_root = next((venv / "lib").glob("python*/site-packages/nexus"))
        expected = json.loads(Path("/proof/expected.json").read_bytes())["package_sha256"]
        actual = {
            "nexus/" + path.relative_to(package_root).as_posix(): digest(path)
            for path in package_root.rglob("*") if path.is_file()
        }
        if actual != expected or len(actual) != 95:
            raise ValueError("installed95_source_mismatch")
        report["installed_package_exact_files"] = len(actual)
        report["phase"] = "actual-management-start"
        state = work / "state"
        state.mkdir(mode=0o700)
        environment = dict(os.environ, NEXUS_LOG_DIR=str(state / "logs"))
        child = subprocess.Popen(
            [python, "-I", "-B", "-m", "nexus.management.bootstrap",
             "--state-dir", str(state), "--port", "8765"],
            cwd=state, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 20
        healthy = False
        while time.monotonic() < deadline and child.poll() is None:
            connection = http.client.HTTPConnection("127.0.0.1", 8765, timeout=1)
            try:
                connection.request("GET", "/health")
                response = connection.getresponse()
                healthy = response.status == 200 and json.loads(response.read(1024)) == {"management": "available"}
                if healthy:
                    break
            except (OSError, ValueError, http.client.HTTPException):
                pass
            finally:
                connection.close()
            time.sleep(.1)
        if not healthy:
            raise ValueError("actual_management_health_unverified")
        connection = http.client.HTTPConnection("127.0.0.1", 8765, timeout=2)
        try:
            connection.request("GET", "/api/configuration")
            response = connection.getresponse()
            protected = response.status
            response.read(1024)
        finally:
            connection.close()
        if protected != 401:
            raise ValueError("protected_configuration_not_401")
        status_path = root / "usr/bin/nexus-server-status"
        loader = importlib.machinery.SourceFileLoader("installed_status_probe", str(status_path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        status = importlib.util.module_from_spec(spec)
        loader.exec_module(status)
        if not status.owned_listener(child.pid):
            raise ValueError("actual_listener_owner_unverified")
        report.update(
            outcome="PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_MANAGEMENT",
            phase="complete", actual_health=200, protected_configuration=protected,
            actual_listener_owner_verified=True, uid=os.getuid(),
            wheel_sha256=release, package_sha256=metadata["sha256"],
            scope="Actual .deb extraction, offline wheel installation and nonroot loopback management; no apt/systemd-host installation.",
        )
    except Exception:
        report["failure"] = "native_package_replay_unverified_private_details_suppressed"
    finally:
        if child is not None:
            child.terminate()
            try:
                child.wait(timeout=10)
                report["owned_management_child_stopped"] = True
            except subprocess.TimeoutExpired:
                report["outcome"] = "HOLD"
                report["owned_management_child_stopped"] = False
        print(json.dumps(report, indent=2))
    return report["outcome"].startswith("PASS_")


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
