"""Three real source-free consumer CLI cases; no Docker/app/HTTP/first access."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys

BUNDLE = Path("G:/NexusQualification/compose-port-native-v2/input-bundle")
ROOT = Path("G:/NexusQualification/compose-port-cli-v1")
PS = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
HELPER = "2d3f172ea1c2f32b7a1cde24cde2c98e8647b4c6ec15f1295158e5dd1cd3c4ab"


def tree(path):
    return {p.relative_to(path).as_posix(): (
        {"directory": True} if p.is_dir() else {"sha256": sha256(p.read_bytes()).hexdigest()})
        for p in path.rglob("*")}


def main():
    assert os.name == "nt" and sys.version.split()[0] == "3.12.10"
    assert sys.dont_write_bytecode and sys.flags.safe_path
    assert sha256((BUNDLE / "Prepare-NexusComposePortCandidate.ps1").read_bytes()).hexdigest() == HELPER
    before = tree(BUNDLE)
    ROOT.mkdir(exist_ok=False)
    for name in ("temp", "local", "cwd"):
        (ROOT / name).mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("NEXUS_") and k not in ("PYTHONPATH", "VPN_LIBRARY_PATH")}
    env.update(TEMP=str(ROOT / "temp"), TMP=str(ROOT / "temp"), LOCALAPPDATA=str(ROOT / "local"))
    reservation = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    finally:
        reservation.close()
    assert port != json.loads((BUNDLE / "candidate.json").read_bytes())["port"]
    cap = {"command": None, "spawns": 0, "blocked": []}

    def guard(event, args):
        if event == "subprocess.Popen":
            if (cap["command"] is not None and args[0] == PS
                    and args[1] == subprocess.list2cmdline(cap["command"])
                    and args[2] == str(ROOT / "cwd") and args[3] is env and cap["spawns"] < 3):
                cap["spawns"] += 1
                return
        elif event not in {"socket.bind", "socket.connect", "socket.getaddrinfo",
                           "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
                           "os.system", "os.posix_spawn"}:
            return
        cap["blocked"].append(event)
        raise RuntimeError("Consumer CLI qualification scope blocked")

    sys.addaudithook(guard)
    facts = {"status": "NOT_COMPLETED", "cases": [], "helper_sha256": HELPER,
             "execution_policy_override": False, "source_free_consumer": True,
             "reservation_closed": reservation.fileno() == -1,
             "scope": "Preparation/consent/partial-refusal only; no Docker/app/HTTP/first-access acceptance or OS-wide audit."}

    def run(label, script, arguments, expected_exit, expected_outcome):
        command = [PS, "-NoProfile", "-NonInteractive", "-File", str(script), *arguments]
        cap["command"] = command
        process = None
        try:
            process = subprocess.Popen(command, executable=PS, cwd=str(ROOT / "cwd"), env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            stdout, stderr = process.communicate(timeout=20)
        except Exception:
            facts["last_owned_child"] = {
                "role": label, "pid": process.pid if process else None,
                "returncode": process.returncode if process else None,
                "liveness": "UNKNOWN" if process and process.returncode is None else "not_live"}
            raise  # No force-kill, retry, policy override or result inference.
        finally:
            cap["command"] = None
        (ROOT / (label + "-stdout-private.txt")).write_bytes(stdout)
        (ROOT / (label + "-stderr-private.txt")).write_bytes(stderr)
        result = json.loads(stdout.decode("utf-8-sig"))
        facts["cases"].append({"name": label, "exit": process.returncode,
                               "outcome": result["outcome"], "code": result["code"]})
        assert process.returncode == expected_exit and result["outcome"] == expected_outcome
        return result

    try:
        derived = ROOT / "derived"
        prepared = run("prepare", BUNDLE / "Prepare-NexusComposePortCandidate.ps1",
                       ["-Port", str(port), "-OutputDirectory", str(derived)], 0, "PREPARED")
        assert prepared["port"] == port and prepared["launch_authorized"] is False and prepared["health_verified"] is False
        original = json.loads((BUNDLE / "compose.json").read_bytes())
        changed = json.loads((derived / "compose.json").read_bytes())
        expected = deepcopy(original)
        expected["services"]["management"]["command"][2] = str(port)
        expected["services"]["management"]["ports"][0]["published"] = str(port)
        assert changed == expected
        old = json.loads((BUNDLE / "candidate.json").read_bytes())
        new = json.loads((derived / "candidate.json").read_bytes())
        expected_manifest = deepcopy(old)
        expected_manifest["port"] = port
        expected_manifest["files"]["compose.json"] = sha256((derived / "compose.json").read_bytes()).hexdigest()
        expected_manifest["derivation"] = {
            "purpose": "nexus-explicit-compose-port-v1",
            "parent_manifest_sha256": sha256((BUNDLE / "candidate.json").read_bytes()).hexdigest(),
            "parent_compose_sha256": sha256((BUNDLE / "compose.json").read_bytes()).hexdigest(),
            "previous_port": old["port"],
        }
        assert new == expected_manifest
        for name in ("README.txt", "Prepare-NexusComposePortCandidate.ps1",
                     "Start-NexusComposeCandidate.ps1", "Start-NexusManagementCandidate.ps1"):
            assert (BUNDLE / name).read_bytes() == (derived / name).read_bytes()
        consent = run("unapproved_launch", derived / "Start-NexusComposeCandidate.ps1",
                      ["-NoBrowser"], 2, "CONSENT_REQUIRED")
        assert consent["plan"]["port"] == port and consent["plan"]["url"] == f"http://127.0.0.1:{port}"
        partial = ROOT / "marked"
        partial.mkdir()
        for p in BUNDLE.iterdir():
            assert p.is_file()
            shutil.copyfile(p, partial / p.name)
        (partial / ".port-preparation-incomplete").write_bytes(b"incomplete\n")
        blocked = run("marked_launch", partial / "Start-NexusComposeCandidate.ps1",
                      ["-NoBrowser"], 1, "BLOCKED")
        assert blocked["code"] == "bundle_invalid_or_unavailable" and blocked["health_verified"] is False
        assert tree(BUNDLE) == before
        assert cap["spawns"] == 3 and cap["blocked"] == []
        assert not any(n == "nexus" or n.startswith("nexus.") for n in sys.modules)
        facts.update(status="PASS_SCOPED", original_tree_unchanged=True,
                     only_explicit_ports_changed=True, protected_fields_preserved=True,
                     partial_refused=True, separate_consent_preserved=True, all_three_children_exited=True)
    except Exception as error:
        facts["exception_class"] = type(error).__name__
    finally:
        facts["guard"] = {"spawns": cap["spawns"], "blocked": cap["blocked"]}
        (ROOT / "public-results.json").write_text(json.dumps(facts, indent=2) + "\n")
        print(json.dumps(facts, indent=2))
    return 0 if facts["status"] == "PASS_SCOPED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
