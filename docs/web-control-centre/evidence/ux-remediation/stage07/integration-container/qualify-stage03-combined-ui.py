"""Owned synthetic stage03 installed Docker create/edit, no VPN."""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--stage", type=Path, required=True)
parser.add_argument("--port", type=int, required=True)
args = parser.parse_args()
root = Path("G:/NexusQualification/integrate-ux-docker-v1")
stage = args.stage.resolve()
assert stage.parent == Path("G:/NexusQualification")
state = json.loads((stage / "state.json").read_text())
lab = Path(state["qualification_result"])
resources = json.loads((lab / "private-resources.json").read_text())
base = resources["url"]
assert base == f"http://127.0.0.1:{args.port}"
prefix = [state["docker"], "--context", state["context"]]
session = csrf = ""
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
report = {"scope": "Stage03 installed Docker GUI desired intent; synthetic only",
          "source_commit": state["source_commit"], "image": state["image"],
          "outcome": "RUNNING", "phase": "initialize"}
result_file = stage / "stage03-ui-state.json"
with result_file.open("x") as file:
    file.write('{"outcome":"RUNNING"}\n')


def docker(argv):
    return subprocess.check_output(prefix + argv, encoding="utf-8", timeout=45)


def owned():
    info = json.loads(docker(["inspect", resources["container"], "--format", "{{json .}}"]))
    assert info["Config"]["Labels"]["nexus.qualification.session"] == lab.name.split("-")[-1]
    assert info["Image"] == state["image"] and info["State"]["Running"]
    assert info["HostConfig"]["PortBindings"] == {
        "8766/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(args.port)}]}
    return info


def fingerprints():
    return json.loads(docker(["exec", resources["container"], "python", "-c",
        "from pathlib import Path;import hashlib,json;"
        "p=Path('/var/lib/nexus');files=[p/'configuration.json',p/'instance-id',p/'credential.key',"
        "*sorted((p/'profiles').rglob('*.ovpn'))];"
        "print(json.dumps({str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in files}))"]))


def http(path, method="GET", body=None):
    headers = {"Origin": base, "Content-Type": "application/json"}
    if session:
        headers.update({"X-Nexus-Session": session, "X-Nexus-CSRF": csrf})
    request = urllib.request.Request(base + path, method=method, headers=headers,
        data=None if body is None else json.dumps(body).encode())
    with opener.open(request, timeout=5) as response:
        return response.status, json.loads(response.read(1024 * 1024))


def renew():
    global session, csrf
    before = fingerprints()
    info = owned()
    docker(["restart", "--time", "10", info["Id"]])
    session = csrf = ""
    for _ in range(80):
        try:
            if http("/health")[0] == 200:
                break
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(.25)
    else:
        raise TimeoutError("Owned synthetic management failed readiness.")
    assert owned()["Id"] == info["Id"]
    assert fingerprints() == before
    token = docker(["exec", "--user", "10001:10001", resources["container"], "python", "-c",
                   "from pathlib import Path;print(Path('/var/lib/nexus/bootstrap-token').read_text().strip())"]).strip()
    sys.path.insert(0, str(Path(state["source"]) / "src"))
    from nexus.management.bootstrap import private_write
    private_write(lab / "stage03-browser-login.token", token.encode())
    return token


try:
    report["phase"] = "renew-owned-first-access"
    token = renew()
    code, login = http("/api/login", "POST", {"token": token})
    assert code == 200 and login["authenticated"]
    token = ""
    session, csrf = login["session"], login["csrf"]
    _, previous = http("/api/configuration")
    report["phase"] = "import-second-synthetic-location"
    profile = (b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
        b"<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
        b"<key>\nPRIVATE SYNTHETIC KEY\n</key>\n")
    code, imported = http("/api/profiles", "POST", {"region": "Secondary",
        "filename": "secondary.ovpn", "content_base64": base64.b64encode(profile).decode()})
    assert code == 201 and imported["runtime_applied"] is False
    _, after_import = http("/api/configuration")
    assert after_import["services"] == previous["services"]
    assert after_import["revision"] == previous["revision"]
    renew()
    before = fingerprints()
    approved = stage / "AppData/Temp/opencode"
    approved.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("NEXUS_") and k not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
    env.update(LOCALAPPDATA=str(stage / "AppData"), TEMP=str(approved), TMP=str(approved),
               PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(root))
    helper = root / "scripts/management_container_ui_browser.py"
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == \
        "3c2195cb74b759e82c054ec07e1e68351466134ea986bff6308725b6474518e6"
    app_hash = "6942e23f2a27c7d99889dfcdac2fe8dc1e15a0411bfd2a2d8333a2956dfe75ad"
    report["phase"] = "actual-mixed-DOM-create-edit"
    process = subprocess.run([sys.executable, "-P", str(helper),
        "--url", base, "--token-file", str(lab / "stage03-browser-login.token"),
        "--browser", "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "--stage", str(approved / "stage03-create-edit"),
        "--app-js-sha256", app_hash],
        cwd=root, env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=180)
    (stage / "stage03-create-edit-private.log").write_text(process.stdout + process.stderr, encoding="utf-8")
    if process.returncode:
        raise RuntimeError("Actual DOM create/edit failed; evidence retained.")
    result = json.loads((approved / "stage03-create-edit/ui-report.json").read_text())
    assert result["outcome"] == "PASS" and result["editor_mutation_trace_qualified"]
    after = fingerprints()
    assert before["configuration.json"] != after["configuration.json"]
    assert {k:v for k,v in before.items() if k != "configuration.json"} == {
        k:v for k,v in after.items() if k != "configuration.json"}
    saved = json.loads(docker(["exec", resources["container"], "python", "-c",
        "from pathlib import Path;import json;from nexus.management.configuration import ConfigurationStore;"
        "print(json.dumps(ConfigurationStore(Path('/var/lib/nexus/configuration.json')).snapshot()))"]))
    editor = result["functional_editor_http"]["result"]
    actual = next(s for s in saved["services"] if s["service_id"] == editor["service_id"])
    assert actual["port"] == editor["port"] and actual["desired_revision"] == 2
    assert sorted(actual["endpoint_ids"]) == sorted(editor["selected_members"])
    for old in previous["services"]:
        assert next(s for s in saved["services"] if s["service_id"] == old["service_id"]) == old
    assert saved["runtime_applied"] is False
    report.update(outcome="PASS", phase="complete", runtime_applied=False,
        protected_state_and_old_services_preserved=True,
        persisted_service={k:actual[k] for k in ("service_id", "port", "endpoint_ids", "desired_revision")},
        actual_http_mutations=result["functional_editor_http"]["mutations"],
        actual_browser_zoom_200=result["actual_browser_zoom_200"],
        report=str(approved / "stage03-create-edit/ui-report.json"))
except Exception as error:
    report.update(outcome="FAIL", failure_type=type(error).__name__)
    raise
finally:
    result_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k != "actual_http_mutations"}, indent=2), flush=True)
