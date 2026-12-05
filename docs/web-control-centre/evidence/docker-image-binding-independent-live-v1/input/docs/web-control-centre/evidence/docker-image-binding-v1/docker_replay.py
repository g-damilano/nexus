"""One reviewed/gated fresh EF-image owned restart. No live operation by default.

--inspect: local source/AST/hash checks only (no process, socket, native or Docker).
--run-reviewed-resource-gate-released: explicit parent release AND recipe review
must already exist. This switch is not an independent grant of authority.
"""
import ast
import base64
from hashlib import sha256
import http.client
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = "312c4df339df2b083cbbcecf00c2fb8d4674d9f7"
OUTPUT = Path("G:/NexusQualification/docker-image-binding-private-v1")
PS = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
DOCKER = "C:/Program Files/Docker/Docker/resources/bin/docker.exe"
IMAGE = "sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1"
PORT = 18896
ORIGIN = f"http://127.0.0.1:{PORT}"
PINS = {
    "Start-NexusManagementCandidate.ps1": "8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023",
    "Manage-NexusManagementCandidate.ps1": "86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691",
}
MEMBERS = ["North:alpha", "South:beta"]
ALL_MEMBERS = {*MEMBERS, "North:spare"}
PROFILE = (
    b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    b"<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
    b"<key>\nPRIVATE SYNTHETIC KEY\n</key>\nauth-user-pass\n"
)

# Fixed source, fixed paths, finite byte bounds, no arguments/env/path injection.
# Each ancestor is opened O_NOFOLLOW; no arbitrary file, shell, root or mutation.
# Raw result stays exclusively in the parent memory pipe, NEVER native event logs.
READER = r'''
import os, stat, json, base64
assert os.getuid() == 10001 and os.getgid() == 10001
allowed = {
 "instance-id":128, "credential.key":128, "configuration.json":1048576,
 "bootstrap-token":512, "profiles/North/alpha.ovpn":16384,
 "profiles/South/beta.ovpn":16384, "profiles/North/spare.ovpn":16384
}
def read_fixed(relative, maximum):
 parts = ("var/lib/nexus/" + relative).split("/")
 descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
 try:
  for part in parts[:-1]:
   next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
   os.close(descriptor)
   descriptor = next_fd
  try:
   target = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=descriptor)
  except FileNotFoundError:
   return None
  try:
   before = os.fstat(target)
   assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
   assert before.st_uid == 10001 and 0 < before.st_size <= maximum
   value = b""
   while len(value) <= maximum:
    chunk = os.read(target, min(65536, maximum + 1 - len(value)))
    if not chunk: break
    value += chunk
   after = os.fstat(target)
   assert 0 < len(value) <= maximum and len(value) == before.st_size
   assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns) == (
    after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
   return base64.b64encode(value).decode("ascii")
  finally: os.close(target)
 except FileNotFoundError:
  return None
 finally: os.close(descriptor)
result = {name:read_fixed(name, bound) for name,bound in allowed.items()}
# Only bounded metadata existence, never read/return the auth verifier contents.
root = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
for part in ("var", "lib", "nexus"):
 next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
 os.close(root)
 root = next_fd
try:
 try:
  info = os.stat("bootstrap-auth.json", dir_fd=root, follow_symlinks=False)
  assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == 10001
  assert 0 < info.st_size <= 4096
  present = True
 except FileNotFoundError: present = False
finally: os.close(root)
print(json.dumps({"files":result,"bootstrap_auth_present":present}, separators=(",",":")))
'''


class Hold(Exception):
    """Only fixed, allowlisted reason codes; no raw exception/value export."""


def require(value, code):
    if not value:
        raise Hold(code)


def digest(raw):
    return sha256(raw).hexdigest()


def local_inspection():
    """No execution or socket access: only this recipe's public source inputs."""
    manifest = json.loads((HERE / "live-manifest.json").read_bytes())
    require(manifest["status"] == "FROZEN_RECIPE_PENDING_PARENT_STATIC_REVIEW_AND_RESOURCE_RELEASE",
            "recipe_not_frozen_for_review")
    require(manifest["source_commit"] == SOURCE and manifest["image"] == IMAGE,
            "recipe_manifest_identity")
    require(set(manifest["recipe_files"]) == {"docker_replay.py", "live_native_plan.ps1"},
            "recipe_file_population")
    for name, expected in manifest["recipe_files"].items():
        require(name in {"docker_replay.py", "live_native_plan.ps1"}, "recipe_path")
        require(digest((HERE / name).read_bytes().replace(b"\r\n", b"\n")) == expected,
                "recipe_source_hash")
    require(manifest["fixture"]["path"] ==
            "docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay.py",
            "fixture_path")
    fixture = ROOT / manifest["fixture"]["path"]
    raw = fixture.read_bytes().replace(b"\r\n", b"\n")
    require(digest(raw) == manifest["fixture"]["sha256"], "fixture_source_hash")
    assignments = {node.targets[0].id: ast.literal_eval(node.value)
                   for node in ast.parse(raw).body
                   if isinstance(node, ast.Assign) and len(node.targets) == 1
                   and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id in {"PROFILE", "MEMBERS"}}
    require(assignments == {"PROFILE": PROFILE, "MEMBERS": MEMBERS}, "fixture_ast_literal")
    require(digest(READER.encode()) == manifest["reader_sha256"], "reader_source_hash")
    compile(READER, "<fixed-nonroot-reader>", "exec")  # parse only; never execute locally
    require(manifest["core_manager_sha256"] == PINS, "production_source_pins")
    for name, expected in PINS.items():
        require(digest((ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n")) == expected,
                "local_production_source_pin")
    # Source-only checks cannot claim a native interpreter, engine or image exists.
    return {"status": "PASS_SOURCE_INSPECTION_ONLY", "recipe_hashes_match": True,
            "fixture_ast_literals_identical": True, "process_socket_docker_calls": 0,
            "local_production_source_pins_match": True,
            "live_prerequisites": "NOT_RUN", "native32_repeated": False, "native40_repeated": False}


class Journey:
    def __init__(self):
        self.public = {"status": "HOLD", "phase": "source", "actual_restart_attempts": 0,
                       "http": [], "private_reader_calls": 0, "confirmed_native_state_calls": 0,
                       "management_operations_attempted": [],
                       "adapter_auth_verified": False, "adapter_persistence_verified": False}
        self.authority = None
        self.authority_bytes = None
        self.identity = None
        self.container_id = None
        self.sequence = 0
        self.state_uncertain = False
        self.proof_uncertain = False
        self.final_stopped = False
        self.created = False
        self.output_created = False
        self.env = dict(os.environ)
        self.before = None
        self.suffix = uuid4().hex[:12]
        self.instance = "nexus-imgbind-" + self.suffix
        self.volume = "nexus-state-imgbind-" + self.suffix
        self.network = self.instance + "-network"
        self.evidence = OUTPUT / "creation-evidence"
        self.bundle = OUTPUT / "bundle"

    def process(self, command, label, *, secret_pipe=False, timeout=90, accept_nonzero=False):
        """Only callers below supply fixed native/Docker command shapes."""
        self.sequence += 1
        prefix = OUTPUT / "logs" / f"{self.sequence:02d}-{label}"
        # Neither commands nor child environments ever contain state/auth bytes.
        prefix.with_suffix(".command-private.json").write_text(json.dumps(command) + "\n")
        try:
            result = subprocess.run(command, cwd=OUTPUT, env=self.env,
                                    capture_output=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            # Timeout output may contain reader secrets. Never serialize exception.
            raise Hold("process_unavailable_or_uncertain") from None
        if not secret_pipe:
            prefix.with_suffix(".stdout-private").write_bytes(result.stdout)
            prefix.with_suffix(".stderr-private").write_bytes(result.stderr)
        require(result.returncode == 0 or accept_nonzero, "native_or_docker_nonzero")
        require(len(result.stdout) <= 2 * 1024 * 1024, "pipe_bound_exceeded")
        if secret_pipe:
            require(not result.stderr, "private_reader_stderr")
        self.last_returncode = result.returncode
        return result.stdout

    def prepare(self):
        require(os.name == "nt" and sys.version.split()[0] == "3.12.10"
                and sys.dont_write_bytecode and sys.flags.safe_path, "python_host_required")
        require(not self.env.get("DOCKER_HOST"), "docker_host_override_rejected")
        # No deletion, replacement, resume, old-lab read or fallback output.
        require(not OUTPUT.exists(), "fresh_output_required")
        for parent in (OUTPUT.parent, *OUTPUT.parent.parents):
            require(not parent.is_symlink()
                    and not getattr(parent, "is_junction", lambda: False)(), "linked_output_parent")
        OUTPUT.mkdir()
        self.output_created = True
        for name in ("bundle", "logs", "temp", "cache", "local/Temp/opencode"):
            (OUTPUT / name).mkdir(parents=True)
        for key in tuple(self.env):
            if key.startswith("NEXUS_") or key in ("PYTHONPATH", "VPN_LIBRARY_PATH"):
                del self.env[key]
        self.env.update(TEMP=str(OUTPUT / "temp"), TMP=str(OUTPUT / "temp"),
                        LOCALAPPDATA=str(OUTPUT / "local"), PYTHONDONTWRITEBYTECODE="1",
                        PSModuleAnalysisCachePath=str(OUTPUT / "cache/module-analysis.bin"))
        git = ["git", "-c", "safe.directory=" + ROOT.as_posix(),
               "-c", "core.commitGraph=false", "-C", str(ROOT)]
        for name, expected in PINS.items():
            raw = self.process(git + ["cat-file", "blob", SOURCE + ":scripts/" + name], "git-source")
            require(digest(raw) == expected and b"\r" not in raw, "raw_git_source_mismatch")
            (self.bundle / name).write_bytes(raw)
            require(digest((self.bundle / name).read_bytes()) == expected, "bundle_readback_mismatch")
        helper = OUTPUT / "native-source-plan.ps1"
        helper.write_bytes((HERE / "live_native_plan.ps1").read_bytes().replace(b"\r\n", b"\n"))
        manifest = json.loads((HERE / "live-manifest.json").read_bytes())
        require(digest(helper.read_bytes()) == manifest["recipe_files"]["live_native_plan.ps1"],
                "native_helper_readback_mismatch")
        require({path.name for path in self.bundle.iterdir()} == set(PINS), "two_file_bundle_required")
        (OUTPUT / "recipe-custody.json").write_text(json.dumps(manifest, indent=2) + "\n")

    def native(self, operation):
        self.public["management_operations_attempted"].append(operation)
        manager = self.bundle / "Manage-NexusManagementCandidate.ps1"
        command = [PS, "-NoProfile", "-NonInteractive", "-File", str(manager),
                   "-Operation", operation]
        if operation == "Launch":
            command += ["-ImageId", IMAGE, "-InstanceName", self.instance,
                        "-StateVolume", self.volume, "-StateTarget", "/var/lib/nexus",
                        "-Port", str(PORT), "-EvidenceDirectory", str(self.evidence),
                        "-ApproveCreation", "-NoBrowser"]
        else:
            require(self.authority is not None, "fresh_authority_required")
            command += ["-OwnershipManifest", str(self.authority)]
            if operation in {"Start", "Stop"}:
                command += ["-ApproveManagementChange"]
        if operation in {"Launch", "Start", "Stop"}:
            self.state_uncertain = True
        raw = self.process(command, "native-" + operation.lower(), timeout=180, accept_nonzero=True)
        result = json.loads(raw.decode("utf-8-sig"))
        require(self.last_returncode == result.get("exit_code"), "native_exit_disagreement")
        if result.get("exit_code") != 0:
            code = result.get("code", "")
            raise Hold("native_" + code if re.fullmatch(r"[a-z_]{1,80}", code)
                       else "native_failure_unclassified")
        if operation == "Launch":
            require(result.get("outcome") == "MANAGEMENT_HEALTH_VERIFIED"
                    and result.get("state_binding_verified") is True
                    and result.get("health_verified") is True
                    and result.get("persistence_verified") is False
                    and result.get("browser_handling") == "suppressed", "launch_not_qualified")
            self.created = True
            self.public["confirmed_native_state_calls"] += 1  # launch event checked below
        else:
            require(result.get("outcome") == "OWNED_OBSERVATION"
                    and result.get("binding_verified") is True
                    and result.get("auth_verified") is False
                    and result.get("persistence_verified") is False
                    and result.get("container_id") == self.container_id
                    and result.get("url") == ORIGIN, "owned_observation_not_qualified")
            if operation in {"Start", "Stop"}:
                require(result.get("state_calls") == 1 and result.get("state_changed") is True,
                        "unexpected_state_call_population")
                self.public["confirmed_native_state_calls"] += 1
                require(result.get("running_observed") is (operation == "Start"),
                        "owned_running_confirmation_failed")
            if operation != "Stop":
                require(result.get("running_observed") is True
                        and result.get("health_verified") is True, "owned_running_health_required")
        if operation in {"Launch", "Start", "Stop"}:
            self.state_uncertain = False
        return result

    def no_consent(self):
        command = [PS, "-NoProfile", "-NonInteractive", "-File",
                   str(OUTPUT / "native-source-plan.ps1"), "-Manager",
                   str(self.bundle / "Manage-NexusManagementCandidate.ps1"),
                   "-Instance", self.instance, "-Volume", self.volume, "-Evidence", str(self.evidence)]
        result = json.loads(self.process(command, "native-source-plan").decode("utf-8-sig"))
        require(result == {"outcome": "CONSENT_REQUIRED", "code": "review_then_approve_fresh_creation",
                           "exit_code": 2, "docker_events": 0, "powershell51_x64": True},
                "source_plan_not_eligible_or_unexpected")
        require(not self.evidence.exists(), "no_consent_created_evidence")
        self.public["native_source_eligible_before_creation"] = True

    def exact_local_context(self):
        # Gated read-only stricter environment identity before any creation.
        raw = self.process([DOCKER, "--context", "desktop-linux", "context", "inspect",
                            "desktop-linux", "--format", "{{json .Endpoints.docker.Host}}"],
                           "exact-local-context")
        require(json.loads(raw) == "npipe:////./pipe/dockerDesktopLinuxEngine",
                "exact_local_desktop_pipe_required")
        self.public["exact_local_desktop_context"] = True

    def authority_snapshot(self):
        names = ("ownership.json", "ownership.mac", "ownership.key", "events-private.jsonl")
        bounds = (16384, 32, 32, 4194304)
        result = {}
        for name, bound in zip(names, bounds):
            path = self.evidence / name
            metadata = path.lstat()
            require(stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1
                    and not path.is_symlink() and 0 < metadata.st_size <= bound,
                    "authority_file_shape")
            result[name] = path.read_bytes()
        return result  # PRIVATE MEMORY; never serialized, hashed into public or rewritten

    def metadata(self, kind, name):
        require((kind, name) in {("container", self.container_id), ("volume", self.volume),
                                ("network", self.network)}, "metadata_scope_rejected")
        raw = self.process([DOCKER, "--context", "desktop-linux", kind, "inspect", name,
                            "--format", "{{json .}}"], "metadata-" + kind)
        return json.loads(raw)

    def identity_snapshot(self, running, *, verify_authority=True):
        # Precondition: just completed unchanged native owned observation.
        self.proof_uncertain = True
        if verify_authority:
            require(self.authority_snapshot() == self.authority_bytes, "authority_bytes_changed")
        container = self.metadata("container", self.container_id)
        volume = self.metadata("volume", self.volume)
        network = self.metadata("network", self.network)
        data = json.loads(self.authority_bytes["ownership.json"])
        require(container["Id"] == data["container_id"] == self.container_id
                and container["Image"] == data["image"] == IMAGE
                and container["Name"] == "/" + data["container"]
                and type(container["State"]["Running"]) is bool
                and container["State"]["Running"] is running, "metadata_identity_running_mismatch")
        require(volume["Name"] == self.volume and network["Name"] == self.network
                and volume["CreatedAt"] == data["volume_created_at"]
                and volume["Mountpoint"] == data["volume_mountpoint"]
                and network["Id"] == data["network_id"], "metadata_volume_network_mismatch")
        mounts = container["Mounts"]
        require(len(mounts) == 1 and mounts[0]["Type"] == "volume"
                and mounts[0]["Name"] == self.volume and mounts[0]["RW"] is True
                and mounts[0]["Destination"] == "/var/lib/nexus"
                and mounts[0]["Source"] == volume["Mountpoint"], "metadata_mount_mismatch")
        nonce = data["nonce"]
        require(all(obj["Labels"]["nexus.qualification.session"] == nonce
                    for obj in (volume, network))
                and container["Config"]["Labels"]["nexus.qualification.session"] == nonce,
                "metadata_labels_mismatch")
        attached = container["NetworkSettings"]["Networks"]
        require(set(attached) == {self.network}
                and attached[self.network]["NetworkID"] == data["network_id"],
                "metadata_attached_network_mismatch")
        # Exclude only lifecycle-dependent endpoint leases/Containers membership.
        # Stable creation/security/label/mount identities must remain byte-equivalent.
        stable_volume = {key: volume.get(key) for key in
                         ("Name", "Driver", "Scope", "Options", "Labels", "CreatedAt", "Mountpoint")}
        stable_network = {key: network.get(key) for key in
                          ("Name", "Id", "Created", "Scope", "Driver", "EnableIPv6", "IPAM",
                           "Internal", "Attachable", "Ingress", "ConfigFrom", "ConfigOnly", "Options", "Labels")}
        result = {"id": container["Id"], "image": container["Image"], "name": container["Name"],
                "mounts": mounts, "config": container["Config"], "host": container["HostConfig"],
                "networks": [(self.network, attached[self.network]["NetworkID"])],
                "volume": stable_volume, "network": stable_network}
        require(self.identity is None or result == self.identity, "owned_metadata_changed")
        self.proof_uncertain = False
        return result

    def observe(self):
        self.proof_uncertain = True
        self.native("Status")
        observation = self.identity_snapshot(True)
        return observation

    def private_state(self):
        # Fresh Status verifies HMAC, host/source/provenance and live exact ID first.
        self.observe()
        require(re.fullmatch(r"[0-9a-f]{64}", self.container_id) is not None, "exact_id_required")
        command = [DOCKER, "--context", "desktop-linux", "exec", "--user", "10001:10001",
                   self.container_id, "python", "-B", "-I", "-c", READER]
        self.public["private_reader_calls"] += 1
        raw = self.process(command, "fixed-private-reader", secret_pipe=True)
        value = json.loads(raw)
        expected = {"instance-id", "credential.key", "configuration.json", "bootstrap-token",
                    "profiles/North/alpha.ovpn", "profiles/South/beta.ovpn", "profiles/North/spare.ovpn"}
        require(set(value) == {"files", "bootstrap_auth_present"}
                and set(value["files"]) == expected
                and type(value["bootstrap_auth_present"]) is bool, "reader_schema")
        value["files"] = {name: None if content is None else base64.b64decode(content, validate=True)
                          for name, content in value["files"].items()}
        return value

    def request(self, stage, label, method, path, expected, session=None, csrf=None, body=None):
        self.public["phase"] = stage + "_" + label
        require((method, path) in {
            ("GET", "/health"), ("GET", "/api/configuration"), ("GET", "/api/inventory"),
            ("GET", "/api/accounts"), ("POST", "/api/login"), ("POST", "/api/profiles"),
            ("PUT", "/api/accounts"), ("POST", "/api/services")}, "http_scope")
        headers = {"Origin": ORIGIN, "Host": f"127.0.0.1:{PORT}"}
        if session is not None:
            headers["X-Nexus-Session"] = session
        if csrf is not None:
            headers["X-Nexus-CSRF"] = csrf
        encoded = None if body is None else json.dumps(body).encode()
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=15)
        try:
            connection.request(method, path, body=encoded, headers=headers)
            response = connection.getresponse()
            content = response.read(2 * 1024 * 1024 + 1)
            self.public["http"].append({"stage": stage, "name": label, "status": response.status})
            require(response.status == expected and len(content) <= 2 * 1024 * 1024,
                    "http_status_or_bound")
            return json.loads(content) if expected in (200, 201) else None
        finally:
            connection.close()

    def login(self, stage, token, expected=200, label="login"):
        value = self.request(stage, label, "POST", "/api/login", expected, body={"token": token})
        if expected == 200:
            require(value["authenticated"] is True, "authentication_failed")
            return value["session"], value["csrf"]

    @staticmethod
    def inventory(value, configured=True):
        require(value["live_verification"] == "not_run" and len(value["endpoints"]) == 3
                and {row["endpoint_id"] for row in value["endpoints"]} == ALL_MEMBERS,
                "inventory_membership")
        for row in value["endpoints"]:
            require(row["status"] == "static_valid" and row["connectivity"] == "unverified"
                    and row["credential_requirement"] == "managed_account"
                    and row["account_state"] == ("configured" if configured
                        and row["endpoint_id"] in MEMBERS else "required"), "inventory_account_state")
        return sorted(({key: row[key] for key in ("endpoint_id", "region", "status", "connectivity",
                                                "credential_requirement", "account_state")}
                       for row in value["endpoints"]), key=lambda row: row["endpoint_id"])

    @staticmethod
    def configuration(value):
        require(value["runtime_applied"] is False and value["state"] == "persisted_desired"
                and len(value["services"]) == 1, "configuration_runtime_or_population")
        row = value["services"][0]
        require(row["service_id"] == "restart-scope" and row["port"] == 19080 and row["region"] == "*"
                and len(row["endpoint_ids"]) == 2 and set(row["endpoint_ids"]) == set(MEMBERS)
                and row["desired_revision"] == 1 and row["recorded_applied_revision"] is None,
                "configuration_selection_or_revision")

    @staticmethod
    def accounts(value):
        # GET /api/accounts calls unchanged AccountStore._snapshot -> _decrypt.
        require(value["state"] == "managed" and value["runtime_applied"] is False
                and value["live_verification"] == "not_run"
                and value["accounts"] == [{"endpoint_id": member, "configured": True}
                                          for member in sorted(MEMBERS)], "accounts_decrypt_or_membership")

    @staticmethod
    def persistent(value):
        files = value["files"]
        names = {"instance-id", "credential.key", "configuration.json",
                 "profiles/North/alpha.ovpn", "profiles/South/beta.ovpn", "profiles/North/spare.ovpn"}
        require(all(files[name] is not None for name in names), "persistent_file_missing")
        require(all(files[name] == PROFILE for name in names if name.startswith("profiles/")),
                "profile_bytes_not_canonical")
        document = json.loads(files["configuration.json"])
        entries = document["credentials"]["entries"]
        require(len(entries) == 2 and {entry["endpoint"] for entry in entries} == set(MEMBERS),
                "ciphertext_membership")
        return {"files": {name: files[name] for name in names},
                "ciphertext": tuple(sorted((e["endpoint"], e["username_encrypted"], e["password_encrypted"])
                                           for e in entries))}

    def safe_snapshot(self, stage, session):
        configuration = self.request(stage, "configuration", "GET", "/api/configuration", 200, session)
        self.configuration(configuration)
        accounts = self.request(stage, "accounts", "GET", "/api/accounts", 200, session)
        self.accounts(accounts)
        inventory = self.request(stage, "inventory", "GET", "/api/inventory", 200, session)
        return {"configuration": configuration, "accounts": accounts, "inventory": self.inventory(inventory)}

    def launch(self):
        self.public["phase"] = "fresh_launch"
        result = self.native("Launch")  # all canonical prereqs, consent and state creation
        self.proof_uncertain = True
        require(re.fullmatch(r"[0-9a-f]{64}", result["container_id"]) is not None, "launch_id_shape")
        self.container_id = result["container_id"]
        self.authority = self.evidence / "ownership.json"
        require(Path(result["ownership_manifest"]) == self.authority
                and result["url"] == ORIGIN, "launch_authority_path")
        self.authority_bytes = self.authority_snapshot()
        data = json.loads(self.authority_bytes["ownership.json"])
        require(data["core_sha256"] == PINS["Start-NexusManagementCandidate.ps1"]
                and data["manager_sha256"] == PINS["Manage-NexusManagementCandidate.ps1"]
                and data["image"] == IMAGE, "launch_source_binding")
        events = [json.loads(line) for line in self.authority_bytes["events-private.jsonl"].splitlines()]
        docker = [event["arguments"][2:] for event in events if event["kind"] == "docker"]
        states = [args for args in docker if len(args) > 1 and args[1] in {"create", "start", "stop", "rm", "prune"}]
        require([args[:2] for args in states] == [
            ["volume", "create"], ["network", "create"], ["container", "create"], ["container", "start"]],
            "launch_state_call_sequence")
        require(states[-1] == ["container", "start", self.container_id], "launch_start_exact_id")
        self.identity = self.observe()

    def run(self):
        self.public["phase"] = "source_materialization"
        self.prepare()
        self.public["phase"] = "native_plan_eligibility"
        self.no_consent()
        self.public["phase"] = "exact_local_context_prerequisite"
        self.exact_local_context()
        self.launch()
        self.public["phase"] = "A_seed"
        a = self.private_state()
        token_a = a["files"]["bootstrap-token"].decode().strip()
        require(a["bootstrap_auth_present"], "initial_bootstrap_auth_missing")
        self.request("A", "health", "GET", "/health", 200)
        self.request("A", "unauthenticated", "GET", "/api/configuration", 401)
        session_a, csrf_a = self.login("A", token_a)
        for region, filename in (("North", "alpha.ovpn"), ("South", "beta.ovpn"), ("North", "spare.ovpn")):
            value = self.request("A", "profile_upload", "POST", "/api/profiles", 201, session_a, csrf_a,
                                 {"region": region, "filename": filename, "credential_mode": "managed",
                                  "content_base64": base64.b64encode(PROFILE).decode("ascii")})
            require(value["profile"]["status"] == "static_valid"
                    and value["runtime_applied"] is False
                    and value["live_verification"] == "not_run", "profile_upload_not_static")
        self.inventory(self.request("A", "inventory_before_accounts", "GET", "/api/inventory", 200, session_a), False)
        revision = self.request("A", "accounts_revision", "GET", "/api/accounts", 200, session_a)
        username, password = "restart-user-" + uuid4().hex, "restart-password-" + uuid4().hex
        saved = self.request("A", "accounts_save", "PUT", "/api/accounts", 200, session_a, csrf_a,
                             {"expected_revision": revision["configuration_revision"], "endpoint_ids": MEMBERS,
                              "username": username, "password": password})
        self.accounts(saved)
        self.request("A", "service_create", "POST", "/api/services", 200, session_a, csrf_a,
                     {"expected_revision": saved["configuration_revision"], "service_id": "restart-scope",
                      "port": 19080, "region": "*", "endpoint_ids": MEMBERS})
        safe_a = self.safe_snapshot("A", session_a)
        snapshot_a = self.private_state()
        require(snapshot_a["files"]["bootstrap-token"] is None
                and snapshot_a["bootstrap_auth_present"] is False, "initial_token_not_consumed")
        persistent_a = self.persistent(snapshot_a)
        require(username.encode() not in persistent_a["files"]["configuration.json"]
                and password.encode() not in persistent_a["files"]["configuration.json"],
                "plaintext_credentials_on_disk")
        self.public["seed"] = {"profiles": 3, "selected": 2, "unselected": 1,
                               "selected_regions": 2, "managed_accounts": 2,
                               "desired_services": 1, "runtime_applied": False}
        self.public["phase"] = "owned_stop_A"
        self.public["actual_restart_attempts"] = 1
        self.native("Stop")
        stopped = self.identity_snapshot(False)  # metadata only, NO stopped exec/HTTP
        require(stopped == self.identity, "stopped_identity_changed")
        self.public["phase"] = "owned_start_B"
        self.native("Start")
        snapshot_b = self.private_state()
        persistent_b = self.persistent(snapshot_b)
        require(persistent_a == persistent_b, "persistent_bytes_changed")
        token_b = snapshot_b["files"]["bootstrap-token"].decode().strip()
        require(snapshot_b["bootstrap_auth_present"] is True and token_b != token_a, "token_not_rotated")
        self.request("B", "old_session", "GET", "/api/configuration", 401, session_a)
        self.login("B", token_a, 401, "old_token")
        session_b, csrf_b = self.login("B", token_b, label="fresh_login")
        safe_b = self.safe_snapshot("B", session_b)
        require(safe_a == safe_b, "safe_api_state_changed")
        consumed = self.private_state()
        require(consumed["files"]["bootstrap-token"] is None
                and consumed["bootstrap_auth_present"] is False
                and self.persistent(consumed) == persistent_a, "fresh_token_consumption_or_state")
        safe_text = json.dumps(safe_b)
        secret_values = (username, password, token_a, token_b, session_a, csrf_a, session_b, csrf_b,
                         persistent_a["files"]["credential.key"].decode().strip())
        secret_values += tuple(value for entry in persistent_a["ciphertext"] for value in entry[1:])
        require(all(value not in safe_text for value in secret_values), "api_secret_exclusion")
        self.public.update(persistent_bytes_equal=True, managed_accounts_decrypted_after_restart=True,
                           safe_api_state_equal=True, old_session_401=True, old_token_401=True,
                           new_login_200_consumed=True, response_secret_exclusion=True,
                           authority_bytes_unchanged=True, exact_identity_mount_network_volume_unchanged=True)
        self.public["phase"] = "final_guarded_stop"
        self.native("Stop")
        self.final_stopped = True
        require(self.identity_snapshot(False, verify_authority=False) == self.identity,
                "final_retained_metadata_changed")
        require(self.public["confirmed_native_state_calls"] == 4 and len(self.public["http"]) == 19
                and self.public["private_reader_calls"] == 4,
                "journey_population_mismatch")
        self.public.update(status="PASS_SCOPED", phase="complete", starts=2, stops=2,
                           final_stopped_resources_retained=True, anonymous_volumes=0,
                           old_lab_operations=0, source_or_authority_rewrites=0)

    def failure_stop(self):
        # No automatic retry following a possibly attempted native state operation.
        # No cleanup if fresh authority issuance/observation is unavailable.
        if self.authority is None or self.state_uncertain or self.proof_uncertain or self.final_stopped:
            self.public["failure_disposition"] = "retain_no_additional_state_call"
            return
        try:
            self.observe()
            self.native("Stop")
            self.final_stopped = True
            self.identity_snapshot(False, verify_authority=False)
            self.public["failure_disposition"] = "fresh_authority_guarded_stop_confirmed_retained"
        except Exception:
            self.public["failure_disposition"] = "retain_unknown_no_retry"


def main():
    if sys.argv[1:] == ["--inspect"]:
        def source_only_guard(event, args):
            if event in {"subprocess.Popen", "os.system", "os.posix_spawn", "socket.bind",
                         "socket.connect", "socket.getaddrinfo", "socket.sendto"}:
                raise Hold("source_inspection_execution_forbidden")
        sys.addaudithook(source_only_guard)
    facts = local_inspection()
    if sys.argv[1:] == ["--inspect"]:
        print(json.dumps(facts, indent=2))
        return 0
    require(sys.argv[1:] == ["--run-reviewed-resource-gate-released"], "explicit_gate_required")
    journey = Journey()
    started = time.monotonic()
    try:
        journey.run()
    except Hold as error:
        journey.public["hold"] = str(error)  # fixed internal codes only
        journey.failure_stop()
    except Exception:
        journey.public["hold"] = "unexpected_critical_failure_no_retry"
        journey.failure_stop()
    finally:
        journey.public["outer_elapsed_seconds"] = round(time.monotonic() - started, 3)
        journey.public["state_operation_uncertain"] = journey.state_uncertain
        journey.public["authority_or_identity_uncertain"] = journey.proof_uncertain
        journey.public["actual_active_wait_tokens_provider_compute_cost"] = "UNKNOWN"
        if journey.output_created:
            (OUTPUT / "public-results.json").write_text(json.dumps(journey.public, indent=2) + "\n")
        print(json.dumps(journey.public, indent=2))
    return 0 if journey.public["status"] == "PASS_SCOPED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
