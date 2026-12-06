"""One bounded COPY-only qualification transport; never installs on a host."""
import json
from pathlib import Path
import subprocess

DOCKER = r"C:\Program Files\Docker\Docker\resources\bin\docker.exe"
LAB = Path("G:/NexusQualification/direct-server-native-v1")
BASE = "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14"
ALIAS = "nexus-native-proof-base:61d48cc847bd"
IMAGE = "nexus-native-proof:v1-61d48cc847bd"
NAME = "nexus-direct-server-v1-proof3-copy"


def docker(*args, timeout=120):
    result = subprocess.run(
        [DOCKER, "--context", "desktop-linux", *args],
        capture_output=True, timeout=timeout, check=False,
    )
    if result.returncode:
        raise RuntimeError("qualification_docker_call_failed")
    return result.stdout


def main():
    output = LAB / "actual-copy-v1.json"
    if output.exists():
        raise RuntimeError("fresh_execution_result_required")
    report = {"outcome": "HOLD", "phase": "freshness", "application_attempts": 0}
    try:
        for reference in (ALIAS, IMAGE):
            if docker("image", "ls", "--filter", "reference=" + reference, "--format", "{{.ID}}").strip():
                raise RuntimeError("qualification_image_name_exists")
        if docker("container", "ls", "--all", "--filter", "name=^/" + NAME + "$", "--format", "{{.ID}}").strip():
            raise RuntimeError("qualification_container_name_exists")
        report["initial_failed_bind_container_listed"] = bool(docker(
            "container", "ls", "--all", "--filter",
            "name=^/nexus-direct-server-v1-proof3$", "--format", "{{.ID}}",
        ).strip())
        base = json.loads(docker("image", "inspect", BASE))[0]
        if base["Id"] != BASE:
            raise RuntimeError("qualification_base_mismatch")
        report["phase"] = "copy-only-build"
        docker("image", "tag", BASE, ALIAS)
        context = LAB / "transport-context-v1"
        build = subprocess.run(
            [DOCKER, "--context", "desktop-linux", "build", "--network=none",
             "--pull=false", "--tag", IMAGE, "--file", str(context / "Dockerfile"), str(context)],
            capture_output=True, timeout=120, check=False,
        )
        (LAB / "copy-build-private.txt").write_bytes(build.stdout + build.stderr)
        if build.returncode:
            raise RuntimeError("qualification_copy_build_failed")
        image = json.loads(docker("image", "inspect", IMAGE))[0]
        old_layers, new_layers = base["RootFS"]["Layers"], image["RootFS"]["Layers"]
        if new_layers[:len(old_layers)] != old_layers or len(new_layers) - len(old_layers) != 2:
            raise RuntimeError("qualification_base_layers_changed")
        for key in ("User", "Entrypoint", "Cmd", "Env", "WorkingDir", "Volumes"):
            if image["Config"].get(key) != base["Config"].get(key):
                raise RuntimeError("qualification_base_config_changed")
        report.update(base_layers_preserved=True, base_config_preserved=True, proof_copy_layers=2)
        report["phase"] = "actual-isolated-replay"
        report["application_attempts"] = 1
        result = subprocess.run([
            DOCKER, "--context", "desktop-linux", "run", "--name", NAME,
            "--label", "nexus.qualification=direct-server-native-v1",
            "--network", "none", "--read-only", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--user", "10001:10001",
            "--pids-limit", "128", "--cpus", "1", "--memory", "512m",
            "--tmpfs", "/work:rw,nosuid,nodev,mode=1777",
            "--tmpfs", "/var/lib/nexus:rw,noexec,nosuid,nodev,mode=1777",
            "--entrypoint", "/usr/local/bin/python", image["Id"],
            "-I", "-B", "/proof/replay.py",
        ], capture_output=True, timeout=120, check=False)
        (LAB / "actual-copy-private-stderr.txt").write_bytes(result.stderr)
        parsed = json.loads(result.stdout)
        report["replay"] = parsed
        if result.returncode or parsed.get("outcome") != "PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_MANAGEMENT":
            raise RuntimeError("qualification_native_replay_unverified")
        container = json.loads(docker("container", "inspect", NAME))[0]
        if container["State"]["Running"] or container["State"]["ExitCode"]:
            raise RuntimeError("qualification_container_not_stopped_successfully")
        mounts = container.get("Mounts", [])
        if mounts:
            # Docker lists tmpfs separately in HostConfig, not persistent mounts.
            if any(mount.get("Type") != "tmpfs" for mount in mounts):
                raise RuntimeError("qualification_persistent_or_host_mount")
        report.update(
            outcome="PASS_COPY_TRANSPORT_NATIVE_PACKAGE_AND_INSTALLED_MANAGEMENT",
            phase="complete", container_stopped=True, host_mounts=0,
            published_ports=False, real_systemd_install=False,
        )
    except Exception:
        report["failure"] = "qualification_incomplete_details_retained_privately"
    finally:
        output.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
    return report["outcome"].startswith("PASS_")


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
