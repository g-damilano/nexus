"""One reviewed offline derivative build and fixed non-management readers."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
LAB = Path("G:/NexusQualification/docker95-artifact-private-v4")
BASE = "881761c8bc56afafcd3985c31f4ab30cabf88f10"
IMAGE = "sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1"
WHEEL = Path("G:/NexusQualification/state-recreation-installed-v2/artifacts/nexus_router-0.1.0-py3-none-any.whl")
OLD = Path("G:/NexusQualification/compose-artifact-private-v1/corrected/build/expected.json")
DOCKER = "C:/Program Files/Docker/Docker/resources/bin/docker.exe"
GIT = "C:/Program Files/Git/cmd/git.exe"
PREFIX = [DOCKER, "--context", "desktop-linux"]


def require(value, code):
    if not value:
        raise ValueError(code)


def digest(raw):
    return sha256(raw).hexdigest()


class Journey:
    def __init__(self):
        require(os.name == "nt" and sys.version.split()[0] == "3.12.10"
                and sys.dont_write_bytecode and sys.flags.safe_path, "supported_python")
        require(not os.environ.get("DOCKER_HOST"), "docker_override")
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith("NEXUS_") and k not in ("VPN_LIBRARY_PATH", "PYTHONPATH")}
        self.env.update(TEMP=str(LAB), TMP=str(LAB), PYTHONDONTWRITEBYTECODE="1")
        self.active = None
        self.count = 0
        self.logs = LAB / ("preparation-logs" if sys.argv[1:] == ["--prepare"] else "actual-logs")
        self.logs.mkdir(exist_ok=False)
        self.blocked = []
        self.report = {"status": "HOLD", "phase": "inputs", "build_attempts": 0,
                       "reader_containers": [], "management_starts": 0}
        def guard(event, args):
            if event == "subprocess.Popen":
                if (self.active is not None and args[0] == self.active[0]
                        and args[1] == subprocess.list2cmdline(self.active)
                        and args[2] == str(LAB) and args[3] is self.env):
                    return
            elif not event.startswith("socket.") and event not in ("os.system", "os.posix_spawn"):
                return
            self.blocked.append(event)
            raise ValueError("parent_scope_blocked")
        sys.addaudithook(guard)

    def call(self, command, label, accept=(0,), timeout=45):
        self.report["phase"] = label
        self.count += 1
        prefix = self.logs / f"{self.count:03d}-{label}"
        prefix.with_suffix(".command-private.json").write_text(json.dumps(command))
        self.active = command
        child = None
        try:
            child = subprocess.Popen(command, executable=command[0], cwd=str(LAB), env=self.env,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            stdout, stderr = child.communicate(timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            self.report["uncertain_child"] = {
                "phase": label, "pid": child.pid if child else None,
                "exit": child.returncode if child else None,
            }
            raise
        finally:
            self.active = None
        prefix.with_suffix(".stdout-private").write_bytes(stdout)
        prefix.with_suffix(".stderr-private").write_bytes(stderr)
        require(child.returncode in accept, "child_nonzero:" + label)
        return child.returncode, stdout, stderr

    def docker(self, args, label):
        return self.call(PREFIX + args, label)[1]

    def obj(self, args, label):
        return json.loads(self.docker(args + ["--format", "{{json .}}"], label))

    def absent(self, kind, name):
        code, out, err = self.call(PREFIX + [kind, "inspect", name, "--format", "{{json .}}"],
                                   "fresh-" + kind, accept=(0, 1))
        require(code == 1 and not out.strip() and err.decode().strip() ==
                "Error response from daemon: No such " + kind + ": " + name, "freshness_unknown")

    def host(self):
        sys.path.insert(0, str(REPO))
        from scripts.management_container_qualify import storage_preflight
        storage_preflight(LAB)
        endpoint = json.loads(self.docker(
            ["context", "inspect", "desktop-linux", "--format", "{{json .Endpoints.docker.Host}}"], "endpoint"))
        require(endpoint == "npipe:////./pipe/dockerDesktopLinuxEngine", "local_engine_required")
        server = json.loads(self.docker(["version", "--format", "{{json .Server}}"], "server"))
        require(server["Os"] == "linux" and server["Arch"] == "amd64", "engine_platform")
        image = self.obj(["image", "inspect", IMAGE], "base-image")
        require(image["Id"] == IMAGE and image["Os"] == "linux"
                and image["Architecture"] == "amd64", "base_identity")
        require(image["Config"]["Entrypoint"] == ["nexus-management"]
                and image["Config"]["User"] == "10001:10001"
                and image["Config"]["WorkingDir"] == "/var/lib/nexus"
                and image["Config"]["Volumes"] == {"/var/lib/nexus": {}}, "base_contract")
        return image

    def prepare(self):
        require(not (LAB / "prepared.json").exists(), "preparation_consumed")
        self.host()
        command = [GIT, "-c", "safe.directory=" + REPO.as_posix(),
                   "-c", "core.commitGraph=false", "-C", str(REPO), "show"]
        producer = self.call(command + [BASE + ":scripts/management_compose_bundle.py"], "producer-source")[1]
        require(digest(producer) == "0fc91513f9785d0a7f863f658fe927efb6c265962bb7f5b2dee2ef9e163dee67",
                "producer_pin")
        namespace = {"__file__": str(REPO / "scripts/management_compose_bundle.py"), "__name__": "pinned_producer"}
        exec(compile(producer, namespace["__file__"], "exec"), namespace)
        custody = json.loads((HERE.parent / "state-recreation-v1/installed-v2-custody.json").read_bytes())
        old = json.loads(OLD.read_bytes())
        expected = {"package_sha256": custody["package"], "entries": old["entries"]}
        # Verify the current application tree in one Git archive, without checkout/import.
        archive = self.call(command[:-1] + ["-c", "core.autocrlf=false", "-c", "core.eol=lf",
                                          "archive", BASE, "src/nexus"],
                            "application-source")[1]
        import io
        import tarfile
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            actual = {"nexus/" + m.name[len("src/nexus/"):]: digest(tar.extractfile(m).read())
                      for m in tar.getmembers() if m.isfile()}
        require(len(actual) == 95 and actual == expected["package_sha256"], "current_source95_mismatch")
        context = LAB / "build"
        context.mkdir(exist_ok=False)
        (context / "expected.json").write_text(json.dumps(expected, sort_keys=True) + "\n")
        inspected = namespace["inspect_qualified_wheel"](WHEEL, context / "expected.json")
        require(inspected["package_count"] == 95, "wheel95_required")
        raw = WHEEL.read_bytes()
        require(digest(raw) == inspected["wheel_sha256"], "wheel_copy_snapshot")
        (context / WHEEL.name).write_bytes(raw)
        for name in ("installed_reader.py", "verify_installed.py"):
            (context / name).write_bytes((HERE / name).read_bytes())
        nonce = uuid4().hex[:12]
        alias = "nexus-d95-local-base:" + nonce
        recipe = (
            f"FROM {alias}\nUSER 0\n"
            f"COPY {WHEEL.name} /{WHEEL.name}\n"
            "COPY expected.json /candidate-expected.json\n"
            "COPY baseline.json /candidate-baseline.json\n"
            "COPY installed_reader.py /candidate-reader.py\n"
            "COPY verify_installed.py /candidate-verify.py\n"
            f"RUN python -B -m pip install --no-cache-dir --no-compile --no-index --no-deps --force-reinstall /{WHEEL.name}"
            " && python -B -P /candidate-reader.py > /candidate-proof.json"
            " && python -B -P /candidate-verify.py"
            f" && rm /{WHEEL.name} /candidate-expected.json /candidate-baseline.json"
            " /candidate-reader.py /candidate-verify.py\nUSER 10001:10001\n"
        ).encode()
        (context / "Dockerfile").write_bytes(recipe)
        frozen = {
            "source": BASE, "base": IMAGE, "nonce": nonce, "alias": alias,
            "files": {p.name: digest(p.read_bytes()) for p in context.iterdir()},
            "reader_sha256": digest((HERE / "installed_reader.py").read_bytes()),
            "driver_sha256": digest(Path(__file__).read_bytes()),
            "old_expected": {"package_sha256": old["package_sha256"], "entries": old["entries"]},
        }
        (LAB / "prepared.json").write_text(json.dumps(frozen, indent=2) + "\n")
        self.report.update(status="PASS_PREPARATION_ONLY", phase="prepared", package_count=95,
                           wheel_sha256=inspected["wheel_sha256"], docker_mutations=0)
        return frozen

    def reader(self, image, name, nonce, source):
        self.absent("container", name)
        command = ["-B", "-P", "-c", source]
        created = self.docker([
            "container", "create", "--pull", "never", "--name", name,
            "--label", "nexus.qualification.session=" + nonce,
            "--network", "none", "--read-only", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges:true", "--pids-limit", "64", "--memory", "128m",
            "--cpus", "1", "--tmpfs", "/var/lib/nexus:rw,noexec,nosuid,size=1m",
            "--entrypoint", "python", image, *command,
        ], "create-reader").decode().strip()
        require(re.fullmatch("[0-9a-f]{64}", created), "reader_id")
        def inspect():
            obj = self.obj(["container", "inspect", created], "reader-metadata")
            config, host = obj["Config"], obj["HostConfig"]
            require(obj["Id"] == created and obj["Image"] == image and obj["Name"] == "/" + name,
                    "reader_identity")
            require(config["Entrypoint"] == ["python"] and config["Cmd"] == command
                    and config["User"] == "10001:10001"
                    and config["Labels"]["nexus.qualification.session"] == nonce, "reader_command")
            require(host["NetworkMode"] == "none" and host["ReadonlyRootfs"] is True
                    and host["Privileged"] is False and host["CapDrop"] == ["ALL"]
                    and host["SecurityOpt"] == ["no-new-privileges:true"]
                    and not host["Binds"] and not host["PortBindings"] and not host["Devices"]
                    and host["Tmpfs"] == {"/var/lib/nexus": "rw,noexec,nosuid,size=1m"}, "reader_security")
            require(all(m["Type"] == "tmpfs" and m["Destination"] == "/var/lib/nexus"
                        for m in obj["Mounts"]), "reader_no_persistent_mount")
            require(obj["State"]["Running"] is False, "reader_not_stopped")
            return obj
        inspect()
        output = self.docker(["container", "start", "--attach", created], "read-installed")
        final = inspect()
        require(final["State"]["ExitCode"] == 0 and not final["State"]["Error"], "reader_exit")
        self.report["reader_containers"].append({"id": created, "image": image,
                                                "stopped": True, "exit": 0, "network": "none"})
        return json.loads(output)

    def run(self):
        require(not (LAB / "attempt.json").exists(), "attempt_consumed")
        frozen = json.loads((LAB / "prepared.json").read_bytes())
        require(frozen["driver_sha256"] == digest(Path(__file__).read_bytes()), "driver_changed")
        context = LAB / "build"
        require({p.name: digest(p.read_bytes()) for p in context.iterdir()} == frozen["files"], "context_changed")
        require(digest((HERE / "installed_reader.py").read_bytes()) == frozen["reader_sha256"], "reader_changed")
        image = self.host()
        (LAB / "attempt.json").write_text('{"status":"CONSUMED_ONE_BUILD_ALLOWANCE"}\n')
        source = (context / "installed_reader.py").read_text()
        namespace = {"__name__": "verifier"}
        exec(compile((context / "verify_installed.py").read_bytes(), "<pinned-verifier>", "exec"), namespace)
        old = self.reader(IMAGE, "nexus-d95-base-" + frozen["nonce"], frozen["nonce"], source)
        namespace["verify"](old, frozen["old_expected"], old, 93)
        (context / "baseline.json").write_text(json.dumps(old, sort_keys=True) + "\n")
        self.absent("image", frozen["alias"])
        self.docker(["image", "tag", IMAGE, frozen["alias"]], "bind-base-alias")
        bound = self.obj(["image", "inspect", frozen["alias"]], "alias-binding")
        require(bound["Id"] == IMAGE and bound["Config"] == image["Config"], "alias_binding")
        seal = {p.name: digest(p.read_bytes()) for p in context.iterdir()}
        (LAB / "build-context-seal.json").write_text(json.dumps(seal, indent=2) + "\n")
        self.report["build_attempts"] = 1
        self.call(PREFIX + ["build", "--network=none", "--pull=false", "--progress=plain",
                           "--iidfile", str(LAB / "image.id"), str(context)], "offline-build", timeout=240)
        new = (LAB / "image.id").read_text().strip()
        require(re.fullmatch("sha256:[0-9a-f]{64}", new) and new != IMAGE, "new_image_id")
        observed = self.obj(["image", "inspect", new], "candidate-image")
        require(observed["Id"] == new and observed["Os"] == "linux"
                and observed["Architecture"] == "amd64"
                and observed["Config"] == image["Config"], "candidate_config_identity")
        require(observed["RootFS"]["Layers"][:len(image["RootFS"]["Layers"])] == image["RootFS"]["Layers"],
                "dependency_base_layers")
        installed = self.reader(new, "nexus-d95-new-" + frozen["nonce"], frozen["nonce"], source)
        expected = json.loads((context / "expected.json").read_bytes())
        namespace["verify"](installed, expected, old, 95)
        require(seal == {p.name: digest(p.read_bytes()) for p in context.iterdir()}, "context_mutated")
        require(digest(WHEEL.read_bytes()) == frozen["files"][WHEEL.name], "retained_wheel_changed")
        self.report.update(
            status="PASS_SCOPED_INSTALLED_IMAGE", phase="complete", image_id=new, base_image_id=IMAGE,
            wheel_sha256=frozen["files"][WHEEL.name], package_count=95, baseline_package_count=93,
            exact_package_sha256=installed["package_sha256"], console_entries=installed["entries"],
            dependencies=installed["dependencies"], console_wrappers_unchanged=True,
            image_config_unchanged=True, base_layers_preserved=True, retained_wheel_unchanged=True,
            context_sha256=seal, reader_sha256=frozen["reader_sha256"],
            driver_sha256=frozen["driver_sha256"], no_package_bytecode_or_links=True,
            startup_authorized=False, scope="Offline derivative image plus two fixed installed-code readers; no management, persistent state, HTTP, VPN or application imports.")


if __name__ == "__main__":
    require(sys.argv[1:] in (["--prepare"], ["--run-reviewed-build"]), "explicit_mode_required")
    journey = Journey()
    try:
        journey.prepare() if sys.argv[1] == "--prepare" else journey.run()
    finally:
        journey.report.update(parent_processes=journey.count, parent_guard_blocked=journey.blocked)
        name = "preparation-public.json" if sys.argv[1] == "--prepare" else "public-results.json"
        (LAB / name).write_text(json.dumps(journey.report, indent=2) + "\n")
        print(json.dumps(journey.report, indent=2))
