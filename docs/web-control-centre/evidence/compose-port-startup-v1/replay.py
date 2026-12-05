"""Gated fresh derived-bundle Docker journey; no live work by default."""
import ast
import base64
from hashlib import sha256
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BASE = "9426ad56dab5672830cdeffb1781c7e642a54cea"
OUTPUT = Path("G:/NexusQualification/compose-port-startup-private-v3")
PS = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
GIT = "C:/Program Files/Git/cmd/git.exe"
DOCKER = "C:/Program Files/Docker/Docker/resources/bin/docker.exe"
IMAGE = "sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1"
PORT = 18898
ORIGIN = f"http://127.0.0.1:{PORT}"
WHEEL = Path("G:/NexusQualification/compose-artifact-private-v1/corrected/build/nexus_router-0.1.0-py3-none-any.whl")
ARTIFACT = WHEEL.with_name("expected.json")
PINS = {
    "Start-NexusManagementCandidate.ps1": "8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023",
    "Start-NexusComposeCandidate.ps1": "bb7dd4853f83e0aba10701294bd810f5721efea86d4a18a14224ade835a2ef48",
    "Prepare-NexusComposePortCandidate.ps1": "2d3f172ea1c2f32b7a1cde24cde2c98e8647b4c6ec15f1295158e5dd1cd3c4ab",
    "management_compose_bundle.py": "f74ec120366228c88b19b8f2bba546e382f6c6402799d8293173fa21400404ac",
}
REUSED = REPO / "docs/web-control-centre/evidence/docker-image-binding-v1/docker_replay.py"
REUSED_SHA = "3e98f771670f619f12e8b3aa459ae5007b7d689a48582230d345be70e7e9faf1"
raw = REUSED.read_bytes().replace(b"\r\n", b"\n")
assert sha256(raw).hexdigest() == REUSED_SHA
tree = ast.parse(raw)
for node in tree.body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in {"PROFILE", "MEMBERS", "READER"}:
        globals()[node.targets[0].id] = ast.literal_eval(node.value)
ALL_MEMBERS = {*MEMBERS, "North:spare"}
methods = {"request", "login", "inventory", "configuration", "accounts", "persistent", "safe_snapshot"}
old = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Journey")
selected = [n for n in old.body if isinstance(n, ast.FunctionDef) and n.name in methods]
assert len(selected) == len(methods)
defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in {"require", "digest"}]
defs += [ast.ClassDef(name="HTTPProof", bases=[], keywords=[], body=selected, decorator_list=[])]
exec(compile(ast.fix_missing_locations(ast.Module(body=defs, type_ignores=[])), "<pinned-http-proof>", "exec"))


class Hold(Exception):
    pass


def files(path):
    return {p.relative_to(path).as_posix(): "DIRECTORY" if p.is_dir() else digest(p.read_bytes())
            for p in path.rglob("*")}


def stable(container, volume, network):
    attached = container["NetworkSettings"]["Networks"]
    return {"id": container["Id"], "image": container["Image"], "name": container["Name"],
            "config": container["Config"], "host": container["HostConfig"], "mounts": container["Mounts"],
            "networks": {n: v["NetworkID"] for n, v in attached.items()},
            "volume": {k: volume.get(k) for k in ("Name", "Driver", "Scope", "Options", "Labels", "CreatedAt", "Mountpoint")},
            "network": {k: network.get(k) for k in (
                "Name", "Id", "Created", "Scope", "Driver", "EnableIPv6", "IPAM", "Internal",
                "Attachable", "Ingress", "ConfigFrom", "ConfigOnly", "Options", "Labels")}}


class Journey(HTTPProof):
    def __init__(self):
        self.env = dict(os.environ)
        self.active = None
        self.sequence = 0
        self.id = self.nonce = self.instance = self.volume = self.network = None
        self.identity = None
        self.state_uncertain = self.proof_uncertain = False
        self.final_stopped = False
        self.public = {"status": "HOLD", "phase": "inputs", "http": [], "private_reader_calls": 0,
                       "fixture_state_calls": 0, "fixture_operations": [], "product_ownership_authority": False}
        self.guard = {"spawns": 0, "connects": 0, "blocked": []}
        def audit(event, args):
            if event == "subprocess.Popen":
                if (self.active is not None and args[0] == self.active[0]
                        and args[1] == subprocess.list2cmdline(self.active)
                        and args[2] == str(OUTPUT) and args[3] is self.env):
                    self.guard["spawns"] += 1
                    return
            elif event == "socket.getaddrinfo":
                if args[:2] == ("127.0.0.1", PORT):
                    return
            elif event == "socket.connect":
                if args[1] == ("127.0.0.1", PORT) and self.guard["connects"] < 19:
                    self.guard["connects"] += 1
                    return
            elif event not in {"socket.bind", "socket.sendto", "socket.gethostbyname",
                               "socket.gethostbyaddr", "os.system", "os.posix_spawn"}:
                return
            self.guard["blocked"].append(event)
            raise Hold("scope_operation_blocked")
        sys.addaudithook(audit)

    def process(self, command, label, *, secret=False, accept=None):
        self.public["process_phase"] = label
        self.sequence += 1
        prefix = OUTPUT / "logs" / f"{self.sequence:03d}-{label}"
        prefix.with_suffix(".command-private.json").write_text(json.dumps(command) + "\n")
        self.active = command
        process = None
        try:
            process = subprocess.Popen(command, executable=command[0], cwd=str(OUTPUT), env=self.env,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            stdout, stderr = process.communicate(timeout=180)
        except (OSError, subprocess.TimeoutExpired) as error:
            self.public["process_failure"] = {"phase": label, "exception_class": type(error).__name__,
                                              "winerror": getattr(error, "winerror", None)}
            self.public["uncertain_child"] = {"phase": label, "pid": process.pid if process else None,
                                             "exit": process.returncode if process else None}
            raise Hold("process_unavailable_or_uncertain") from None
        finally:
            self.active = None
        if not secret:
            prefix.with_suffix(".stdout-private").write_bytes(stdout)
            prefix.with_suffix(".stderr-private").write_bytes(stderr)
        require(len(stdout) <= 2 * 1024 * 1024, "pipe_bound")
        require(process.returncode in (accept if accept is not None else {0}), "child_nonzero")
        if secret:
            require(not stderr, "private_reader_stderr")
        self.last_exit = process.returncode
        return stdout

    def ps(self, script, arguments, label, accept=None):
        raw = self.process([PS, "-NoProfile", "-NonInteractive", "-File", str(script), *arguments],
                           label, accept=accept)
        return json.loads(raw.decode("utf-8-sig"))

    def environment(self):
        require(os.name == "nt" and sys.version.split()[0] == "3.12.10"
                and sys.dont_write_bytecode and sys.flags.safe_path, "supported_python_required")
        require(not self.env.get("DOCKER_HOST"), "docker_override")
        for key in tuple(self.env):
            if key.startswith("NEXUS_") or key in {"PYTHONPATH", "VPN_LIBRARY_PATH"}:
                del self.env[key]
        self.env.update(TEMP=str(OUTPUT / "temp"), TMP=str(OUTPUT / "temp"),
                        LOCALAPPDATA=str(OUTPUT / "local"), PYTHONDONTWRITEBYTECODE="1",
                        PSModuleAnalysisCachePath=str(OUTPUT / "cache/module-analysis.bin"))

    def prepare(self):
        self.environment()
        require(not OUTPUT.exists(), "fresh_output_required")
        for p in (OUTPUT.parent, *OUTPUT.parent.parents):
            require(not p.is_symlink() and not getattr(p, "is_junction", lambda: False)(), "linked_output_parent")
        OUTPUT.mkdir()
        for name in ("producer", "logs", "temp", "cache", "local"):
            (OUTPUT / name).mkdir()
        git = [GIT, "-c", "safe.directory=" + REPO.as_posix(), "-c", "core.commitGraph=false",
               "-C", str(REPO), "show"]
        for name, pin in PINS.items():
            data = self.process(git + [BASE + ":scripts/" + name], "raw-git")
            require(digest(data) == pin and b"\r" not in data, "raw_git_pin")
            (OUTPUT / "producer" / name).write_bytes(data)
        namespace = {"__name__": "frozen_compose_producer",
                     "__file__": str(OUTPUT / "producer/management_compose_bundle.py")}
        exec(compile((OUTPUT / "producer/management_compose_bundle.py").read_bytes(), namespace["__file__"], "exec"), namespace)
        suffix = uuid4().hex[:12]
        instance = "nexus-portlive-" + suffix
        namespace["generate"](OUTPUT / "original", WHEEL, ARTIFACT, IMAGE, instance,
                              instance + "-state", 18841, json.loads(ARTIFACT.read_bytes())["source_commit"])
        original = files(OUTPUT / "original")
        prepared = self.ps(OUTPUT / "original/Prepare-NexusComposePortCandidate.ps1",
                           ["-Port", str(PORT), "-OutputDirectory", str(OUTPUT / "derived")], "prepare-port")
        require(prepared["outcome"] == "PREPARED" and prepared["exit_code"] == 0
                and prepared["port"] == PORT and prepared["health_verified"] is False, "preparation_failed")
        dry = self.ps(OUTPUT / "derived/Start-NexusComposeCandidate.ps1", ["-NoBrowser"], "derived-dry", {2})
        require(dry["outcome"] == "CONSENT_REQUIRED" and dry["plan"]["port"] == PORT
                and dry["plan"]["url"] == ORIGIN and dry["plan"]["image"] == IMAGE, "derived_dry_mismatch")
        require(files(OUTPUT / "original") == original, "original_mutated")
        helper = (HERE / "fixture_lifecycle.ps1").read_bytes()
        (OUTPUT / "fixture_lifecycle.ps1").write_bytes(helper)
        sink = self.ps(OUTPUT / "fixture_lifecycle.ps1", ["-Root", str(OUTPUT), "-Operation", "Preflight"],
                       "fixture-event-sink-preflight")
        require(sink == {"outcome": "FIXTURE_PREFLIGHT", "exit_code": 0, "buffer_event_count": 1, "docker_calls": 0},
                "fixture_event_sink_preflight")
        for operation, root in (("Remove", OUTPUT), ("Observe", OUTPUT / "not-the-lab")):
            denied = self.ps(OUTPUT / "fixture_lifecycle.ps1",
                             ["-Root", str(root), "-Operation", operation], "fixture-cold-denial", {1})
            require(denied == {"outcome": "HOLD", "exit_code": 1, "code": "fixture_guard_or_operation_failed"},
                    "fixture_cold_guard")
        inputs = {"base": BASE, "instance": instance, "original": original, "derived": files(OUTPUT / "derived"),
                  "recipe_sha256": digest(Path(__file__).read_bytes()), "helper_sha256": digest(helper),
                  "source_pins": PINS, "reused_sha256": REUSED_SHA, "image": IMAGE,
                  "wheel_sha256": namespace["WHEEL_SHA256"], "port": PORT,
                  "no_consent_exit": 2}
        (OUTPUT / "prepared-inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
        return {"status": "PASS_PREPARATION_ONLY", "raw_git_sources": 4, "derived_port": PORT,
                "no_consent_exit": 2, "original_tree_unchanged": True, "docker_calls": 0,
                "positive_event_sink_preflight": True, "cold_fixture_denials": 2,
                "resource_gate": "CLOSED", "guard": self.guard}

    def load(self):
        self.environment()
        inputs = json.loads((OUTPUT / "prepared-inputs.json").read_bytes())
        require(inputs["recipe_sha256"] == digest(Path(__file__).read_bytes())
                and inputs["helper_sha256"] == digest((HERE / "fixture_lifecycle.ps1").read_bytes())
                == digest((OUTPUT / "fixture_lifecycle.ps1").read_bytes())
                and inputs["source_pins"] == PINS and inputs["image"] == IMAGE and inputs["port"] == PORT,
                "prepared_identity_changed")
        require(files(OUTPUT / "original") == inputs["original"]
                and files(OUTPUT / "derived") == inputs["derived"], "prepared_bundle_changed")
        with (OUTPUT / "live-attempt.lock").open("x") as stream:
            stream.write("One attempt only. No resume authority.\n")
        self.inputs = inputs
        self.instance = inputs["instance"]
        self.volume, self.network = self.instance + "-state", self.instance + "-network"

    def metadata(self, kind, name):
        require((kind, name) in {("container", self.id), ("volume", self.volume), ("network", self.network)}, "metadata_scope")
        return json.loads(self.process([DOCKER, "--context", "desktop-linux", kind, "inspect", name,
                                        "--format", "{{json .}}"], "metadata-" + kind))

    def snapshot(self, running):
        self.proof_uncertain = True
        c, v, n = (self.metadata(k, name) for k, name in
                   (("container", self.id), ("volume", self.volume), ("network", self.network)))
        require(c["Id"] == self.id and c["Image"] == IMAGE and c["Name"] == "/" + self.instance + "-management"
                and c["State"]["Running"] is running and v["Name"] == self.volume and n["Name"] == self.network,
                "snapshot_identity")
        require(all(x["Labels"]["nexus.qualification.session"] == self.nonce for x in (v, n))
                and c["Config"]["Labels"]["nexus.qualification.session"] == self.nonce, "snapshot_nonce")
        result = stable(c, v, n)
        require(self.identity is None or result == self.identity, "stable_identity_changed")
        self.proof_uncertain = False
        return result

    def native(self, operation):
        self.public["fixture_operations"].append(operation)
        if operation in {"Stop", "Start"}:
            self.state_uncertain = True
        result = self.ps(OUTPUT / "fixture_lifecycle.ps1", ["-Root", str(OUTPUT), "-Operation", operation],
                         "fixture-" + operation.lower())
        require(result["outcome"] == "FRESH_FIXTURE_OBSERVATION" and result["container_id"] == self.id
                and result["binding_verified"] is True and result["product_ownership_authority"] is False
                and result["state_calls"] == (0 if operation == "Observe" else 1)
                and result["running"] is (operation != "Stop"), "fixture_observation")
        if operation != "Stop":
            require(result["health_verified"] is True, "fixture_health")
        self.public["fixture_state_calls"] += result["state_calls"]
        self.state_uncertain = False

    def observe(self):
        self.proof_uncertain = True
        self.native("Observe")
        return self.snapshot(True)

    def private_state(self):
        self.observe()
        self.proof_uncertain = True
        self.public["private_reader_calls"] += 1
        raw = self.process([DOCKER, "--context", "desktop-linux", "exec", "--user", "10001:10001",
                            self.id, "python", "-B", "-I", "-c", READER], "fixed-reader", secret=True)
        value = json.loads(raw)
        require(set(value) == {"files", "bootstrap_auth_present"} and set(value["files"]) == {
            "instance-id", "credential.key", "configuration.json", "bootstrap-token",
            "profiles/North/alpha.ovpn", "profiles/South/beta.ovpn", "profiles/North/spare.ovpn"}
            and type(value["bootstrap_auth_present"]) is bool, "reader_schema")
        value["files"] = {n: None if b is None else base64.b64decode(b, validate=True) for n, b in value["files"].items()}
        self.proof_uncertain = False
        return value

    def launch(self):
        context = json.loads(self.process([DOCKER, "--context", "desktop-linux", "context", "inspect",
                                          "desktop-linux", "--format", "{{json .Endpoints.docker.Host}}"], "exact-context"))
        require(context == "npipe:////./pipe/dockerDesktopLinuxEngine", "exact_local_context_required")
        self.state_uncertain = True
        launch = self.ps(OUTPUT / "derived/Start-NexusComposeCandidate.ps1",
                         ["-ApproveCreation", "-EvidenceDirectory", str(OUTPUT / "creation-evidence"), "-NoBrowser"],
                         "actual-derived-launch")
        require(launch["outcome"] == "MANAGEMENT_HEALTH_VERIFIED" and launch["health_verified"] is True
                and launch["persistence_verified"] is False and launch["url"] == ORIGIN
                and launch["browser_handling"] == "suppressed"
                and re.fullmatch(r"[0-9a-f]{64}", launch["container_id"])
                and re.fullmatch(r"[0-9a-f]{32}", launch["nonce"]), "derived_launch_not_qualified")
        self.id, self.nonce = launch["container_id"], launch["nonce"]
        (OUTPUT / "launch-result-private.json").write_text(json.dumps(launch) + "\n")
        events = [json.loads(line) for line in (OUTPUT / "creation-evidence/events-private.jsonl").read_bytes().splitlines()]
        commands = [e["arguments"][2:] for e in events if e["kind"] == "docker"]
        compose = [a for a in commands if a[:2] == ["compose", "--project-name"] and "create" in a]
        require(compose == [["compose", "--project-name", self.instance, "--file", str(OUTPUT / "derived/compose.json"),
                             "create", "--no-build", "--pull", "never", "--no-recreate", "management"]], "actual_compose_create_missing")
        transitions = [a for a in commands if a[:2] in (["container", "start"], ["container", "stop"])]
        require(transitions == [["container", "start", self.id]], "launch_state_sequence")
        for kind, name in (("volume", self.volume), ("network", self.network)):
            created = [a for a in commands if a[:2] == [kind, "create"]]
            require(created == [[kind, "create", "--label", "nexus.bundle.image=" + IMAGE,
                                 "--label", "nexus.qualification.session=" + self.nonce, name]], "fresh_resource_create_sequence")
        require(not any(a[:2] in ([k, action] for k in ("container", "volume", "network")
                                 for action in ("rm", "prune")) for a in commands), "destructive_launch_command")
        self.state_uncertain = False
        self.identity = self.observe()
        self.public.update(derived_compose_create_verified=True, alternate_port_publication_verified=True,
                           adapter_persistence_verified=False, adapter_auth_verified=False)

    def run(self):
        self.load()
        self.public["phase"] = "actual_derived_launch"
        self.launch()
        a = self.private_state()
        token_a = a["files"]["bootstrap-token"].decode().strip()
        require(a["bootstrap_auth_present"], "initial_auth_missing")
        self.request("A", "health", "GET", "/health", 200)
        self.request("A", "unauthenticated", "GET", "/api/configuration", 401)
        session_a, csrf_a = self.login("A", token_a)
        for region, name in (("North", "alpha.ovpn"), ("South", "beta.ovpn"), ("North", "spare.ovpn")):
            profile = self.request("A", "profile_upload", "POST", "/api/profiles", 201, session_a, csrf_a,
                                   {"region": region, "filename": name, "credential_mode": "managed",
                                    "content_base64": base64.b64encode(PROFILE).decode()})
            require(profile["profile"]["status"] == "static_valid" and profile["runtime_applied"] is False
                    and profile["live_verification"] == "not_run", "profile_static_only")
        self.inventory(self.request("A", "inventory_before_accounts", "GET", "/api/inventory", 200, session_a), False)
        revision = self.request("A", "accounts_revision", "GET", "/api/accounts", 200, session_a)
        username, password = "port-user-" + uuid4().hex, "port-password-" + uuid4().hex
        saved = self.request("A", "accounts_save", "PUT", "/api/accounts", 200, session_a, csrf_a,
                             {"expected_revision": revision["configuration_revision"], "endpoint_ids": MEMBERS,
                              "username": username, "password": password})
        self.accounts(saved)
        self.request("A", "service_create", "POST", "/api/services", 200, session_a, csrf_a,
                     {"expected_revision": saved["configuration_revision"], "service_id": "restart-scope",
                      "port": 19080, "region": "*", "endpoint_ids": MEMBERS})
        safe_a = self.safe_snapshot("A", session_a)
        snapshot_a = self.private_state()
        require(snapshot_a["files"]["bootstrap-token"] is None and snapshot_a["bootstrap_auth_present"] is False,
                "initial_token_not_consumed")
        persistent_a = self.persistent(snapshot_a)
        require(username.encode() not in persistent_a["files"]["configuration.json"]
                and password.encode() not in persistent_a["files"]["configuration.json"], "plaintext_on_disk")
        self.public["phase"] = "fixture_restart"
        self.native("Stop")
        require(self.snapshot(False) == self.identity, "stopped_identity")
        self.native("Start")
        snapshot_b = self.private_state()
        require(self.persistent(snapshot_b) == persistent_a, "persistent_bytes_changed")
        token_b = snapshot_b["files"]["bootstrap-token"].decode().strip()
        require(snapshot_b["bootstrap_auth_present"] and token_b != token_a, "fresh_token_missing")
        self.request("B", "old_session", "GET", "/api/configuration", 401, session_a)
        self.login("B", token_a, 401, "old_token")
        session_b, csrf_b = self.login("B", token_b, label="fresh_login")
        safe_b = self.safe_snapshot("B", session_b)
        require(safe_b == safe_a, "safe_api_changed")
        consumed = self.private_state()
        require(consumed["files"]["bootstrap-token"] is None and consumed["bootstrap_auth_present"] is False
                and self.persistent(consumed) == persistent_a, "fresh_token_consumption")
        secrets = (username, password, token_a, token_b, session_a, csrf_a, session_b, csrf_b,
                   persistent_a["files"]["credential.key"].decode().strip())
        secrets += tuple(v for entry in persistent_a["ciphertext"] for v in entry[1:])
        require(all(s not in json.dumps(safe_b) for s in secrets), "api_secret_exclusion")
        self.public["phase"] = "final_fixture_stop"
        self.native("Stop")
        self.final_stopped = True
        require(self.snapshot(False) == self.identity, "final_identity")
        require(len(self.public["http"]) == 19 and self.public["private_reader_calls"] == 4
                and self.public["fixture_state_calls"] == 3, "population_mismatch")
        require(files(OUTPUT / "original") == self.inputs["original"] and files(OUTPUT / "derived") == self.inputs["derived"],
                "bundle_bytes_changed")
        self.public.update(status="PASS_SCOPED", phase="complete", http_assertions=19,
                           persistent_bytes_equal=True, managed_accounts_decrypted_after_restart=True,
                           exact_mixed_two_of_three=True, safe_api_state_equal=True, auth_rotated_and_consumed=True,
                           response_secret_exclusion=True, starts=2, stops=2, final_stopped=True,
                           retained_container_volume_network=True, stable_resource_binding_unchanged=True,
                           original_and_derived_bundles_unchanged=True, no_app_image_build=True)

    def cleanup(self):
        if self.id is None or self.state_uncertain or self.proof_uncertain or self.final_stopped:
            self.public["failure_disposition"] = "retain_no_additional_state_call"
            return
        try:
            self.observe()
            self.native("Stop")
            self.final_stopped = True
            self.snapshot(False)
            self.public["failure_disposition"] = "fresh_fixture_guarded_stop_confirmed"
        except Exception:
            self.public["failure_disposition"] = "retain_unknown_no_retry"


def inspect():
    compile(READER, "<pinned-reader>", "exec")
    require(len(methods) == 7 and PORT != 18841 and PORT != 19080, "inspection_contract")
    # Projection sensitivity: lifecycle fields excluded, security/binding fields retained.
    c = {"Id": "a", "Image": "b", "Name": "c", "Config": {"User": "10001:10001"},
         "HostConfig": {"Privileged": False}, "Mounts": [{"Name": "state"}],
         "NetworkSettings": {"Networks": {"network": {"NetworkID": "id", "EndpointID": "lease"}}}}
    v, n = {"Name": "state", "CreatedAt": "now"}, {"Name": "network", "Id": "id"}
    before = stable(c, v, n)
    changed = json.loads(json.dumps(c))
    changed["NetworkSettings"]["Networks"]["network"]["EndpointID"] = "new-lease"
    require(stable(changed, v, n) == before, "lifecycle_projection")
    changed["HostConfig"]["Privileged"] = True
    require(stable(changed, v, n) != before, "security_projection")
    return {"status": "PASS_SOURCE_PREFLIGHT", "pinned_reuse": REUSED_SHA, "reused_methods": 7,
            "projection_controls": 2, "reader_parsed": True, "process_socket_docker_calls": 0}


if __name__ == "__main__":
    if sys.argv[1:] == ["--inspect"]:
        print(json.dumps(inspect(), indent=2))
    elif sys.argv[1:] == ["--prepare"]:
        journey = Journey()
        try:
            result = journey.prepare()
        except Exception as error:
            result = {"status": "HOLD_PREPARATION", "exception_class": type(error).__name__,
                      "hold_code": str(error) if isinstance(error, Hold) else "unclassified_exception",
                      "process_failure": journey.public.get("process_failure"),
                      "process_phase": journey.public.get("process_phase"),
                      "guard": journey.guard, "resource_gate": "CLOSED"}
        if OUTPUT.exists():
            (OUTPUT / "preparation-public-results.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["status"] == "PASS_PREPARATION_ONLY" else 1)
    else:
        require(sys.argv[1:] == ["--run-reviewed-resource-gate-released"], "explicit_mode_required")
        journey = Journey()
        try:
            journey.run()
        except Exception as error:
            journey.public["exception_class"] = type(error).__name__
            journey.public["hold_code"] = str(error) if isinstance(error, Hold) else "unclassified_exception"
            journey.cleanup()
        finally:
            journey.public["guard"] = journey.guard
            (OUTPUT / "public-results.json").write_text(json.dumps(journey.public, indent=2) + "\n")
            print(json.dumps(journey.public, indent=2))
        raise SystemExit(0 if journey.public["status"] == "PASS_SCOPED" else 1)
