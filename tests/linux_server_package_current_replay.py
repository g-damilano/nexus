"""Fixed non-root Linux-container proof for a current-source candidate; never run on a host.

Additive to `tests/linux_server_package_replay.py` (retained95-v1), which stays
byte-frozen with its hardcoded 95-member population and port 8765 and is only
imported here, read-only, for its digest/command helpers. This replay derives the
installed member population from the v2 proof and the management port from the
candidate manifest, so a current-source wheel of any qualified length replays.

Requires externally enforced network isolation, read-only root, cap-drop=ALL,
no-new-privileges, bounded resources, tmpfs /work and read-only /proof, with
/proof/artifact holding the built candidate and /proof/expected.json holding the
v2 wheel proof. This tests the .deb payload and actual application, NOT apt or
systemd PID1, and is not host installation, live deployment or upgrade
qualification. Not yet run: container execution is a separate authority.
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

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
# Read-only reuse of the retained replay's helpers; the v1 module is never modified.
from tests.linux_server_package_replay import command, digest

PURPOSE = "nexus-current-source-first-install-candidate-v2"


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
        manifest = metadata["manifest"]
        if manifest.get("purpose") != PURPOSE:
            raise ValueError("candidate_purpose_rejected")
        port = manifest.get("management_port")
        if type(port) is not int or not 1024 <= port <= 65535:
            raise ValueError("manifest_port_rejected")
        # The mounted proof must be the exact proof the builder bound into the manifest.
        proof_raw = Path("/proof/expected.json").read_bytes()
        if hashlib.sha256(proof_raw).hexdigest() != manifest.get("proof_sha256"):
            raise ValueError("mounted_proof_not_builder_bound")
        proof = json.loads(proof_raw)
        release = manifest.get("wheel_sha256")
        if proof.get("wheel_sha256") != release:
            raise ValueError("proof_wheel_sha256_mismatch")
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
        for override in (
            "nexus-management.service", "nexus-management.service.d",
            "nexus-.service.d", "service.d",
        ):
            path = runtime_root / override
            path.mkdir() if override.endswith(".d") else path.write_bytes(b"synthetic override only")
            result = subprocess.run(
                ["/bin/sh", str(checker)], capture_output=True, timeout=5, check=False,
            )
            if result.returncode != 1:
                raise ValueError("applicable_override_accepted")
            rejected.append(override)
            path.rmdir() if path.is_dir() else path.unlink()
        unrelated = runtime_root / "other.service.d"
        unrelated.mkdir()
        command(["/bin/sh", str(checker)])
        report["synthetic_override_block_refusals"] = rejected
        report["unrelated_override_not_rejected"] = True
        report["phase"] = "payload-install"
        directory = root / "opt/nexus/releases" / release
        wheel = directory / manifest["wheel_filename"]
        if digest(wheel) != release:
            raise ValueError("wheel_digest_mismatch")
        unit = (root / "usr/lib/systemd/system/nexus-management.service").read_bytes()
        if b"--port " + str(port).encode() not in unit:
            raise ValueError("unit_port_not_manifest_port")
        venv = directory / "venv"
        command([sys.executable, "-I", "-B", "-m", "venv", "--system-site-packages", str(venv)])
        python = str(venv / "bin/python")
        command([python, "-I", "-B", "-m", "pip", "--isolated", "install", "--no-index", "--no-deps",
                 "--no-compile", "--ignore-installed", str(wheel)])
        package_root = next((venv / "lib").glob("python*/site-packages/nexus"))
        expected = proof["package_sha256"]
        actual = {
            "nexus/" + path.relative_to(package_root).as_posix(): digest(path)
            for path in package_root.rglob("*") if path.is_file()
        }
        # Proof-derived population, never a hardcoded 93/95 length.
        if actual != expected or len(actual) != len(expected):
            raise ValueError("installed_source_mismatch")
        report["installed_package_exact_files"] = len(actual)
        report["phase"] = "actual-management-start"
        state = work / "state"
        state.mkdir(mode=0o700)
        environment = dict(os.environ, NEXUS_LOG_DIR=str(state / "logs"))
        child = subprocess.Popen(
            [python, "-I", "-B", "-m", "nexus.management.bootstrap",
             "--state-dir", str(state), "--port", str(port)],
            cwd=state, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 20
        healthy = False
        while time.monotonic() < deadline and child.poll() is None:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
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
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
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
        if b"bootstrap-token" in status_path.read_bytes():
            raise ValueError("human_token_print_present_in_candidate")
        loader = importlib.machinery.SourceFileLoader("installed_status_probe", str(status_path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        status = importlib.util.module_from_spec(spec)
        loader.exec_module(status)
        if not status.owned_listener(child.pid):
            raise ValueError("actual_listener_owner_unverified")
        report.update(
            outcome="PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_CURRENT_MANAGEMENT",
            phase="complete", actual_health=200, protected_configuration=protected,
            actual_listener_owner_verified=True, uid=os.getuid(),
            management_port=port, wheel_sha256=release,
            wheel_source_commit=manifest.get("wheel_source_commit"),
            package_sha256=metadata["sha256"],
            scope="Actual .deb extraction, offline current-source wheel installation and "
                  "nonroot loopback management on the manifest port; proof-derived member "
                  "population; no apt/systemd-host installation.",
        )
    except Exception:
        report["failure"] = "current_source_package_replay_unverified_private_details_suppressed"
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