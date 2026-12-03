"""Exact-owned Stage05 lab: focused editor/library genuine zoom, no writes."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time, urllib.request

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
stage = Path("G:/NexusQualification/stage02-combined-963aeb90ad1c")
state = json.loads((stage / "state.json").read_text())
lab = Path(state["qualification_result"])
resources = json.loads((lab / "private-resources.json").read_text())
prefix = [state["docker"], "--context", state["context"]]
base = resources["url"]
assert base == "http://127.0.0.1:18791"
result = {"scope": "Stage05 exact-owned focused workspace zoom; no save/VPN",
          "source_commit": state["source_commit"], "image": state["image"], "outcome": "RUNNING"}
result_path = stage / "stage05-workspace-zoom.json"
assert not result_path.exists()


def docker(args):
    return subprocess.check_output(prefix + args, encoding="utf-8", timeout=45)


def owned():
    info = json.loads(docker(["inspect", resources["container"], "--format", "{{json .}}"]))
    assert info["Config"]["Labels"]["nexus.qualification.session"] == lab.name.split("-")[-1]
    assert info["Image"] == state["image"] and info["State"]["Running"] is True
    assert info["HostConfig"]["PortBindings"] == {
        "8766/tcp": [{"HostIp": "127.0.0.1", "HostPort": "18791"}]}
    return info


def fingerprints():
    return json.loads(docker(["exec", resources["container"], "python", "-c",
        "from pathlib import Path;import hashlib,json;"
        "p=Path('/var/lib/nexus');files=[p/'configuration.json',p/'instance-id',p/'credential.key',"
        "*sorted((p/'profiles').rglob('*.ovpn'))];"
        "print(json.dumps({str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in files}))"]))


try:
    before = fingerprints()
    info = owned()
    docker(["restart", "--time", "10", info["Id"]])
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(80):
        try:
            with opener.open(base + "/health", timeout=2) as response:
                if response.status == 200:
                    break
        except OSError:
            pass
        time.sleep(.25)
    else:
        raise TimeoutError("Exact-owned management readiness failed.")
    assert owned()["Id"] == info["Id"] and fingerprints() == before
    token = docker(["exec", "--user", "10001:10001", resources["container"], "python", "-c",
        "from pathlib import Path;print(Path('/var/lib/nexus/bootstrap-token').read_text().strip())"]).strip()
    sys.path.insert(0, str(Path(state["source"]) / "src"))
    from nexus.management.bootstrap import private_write
    token_path = lab / "stage05-workspace-login.token"
    private_write(token_path, token.encode())
    token = ""
    out = stage / "AppData/Temp/opencode/stage05-workspace-zoom"
    env = {k: v for k, v in os.environ.items()
        if not k.startswith("NEXUS_") and k not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
    env.update(LOCALAPPDATA=str(stage / "AppData"), TEMP=str(out.parent), TMP=str(out.parent),
               PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(root))
    custody = json.loads((root / "docs/web-control-centre/evidence/ux-remediation/stage05/candidate5-custody.json").read_text())
    command = [sys.executable, "-P", str(root / "scripts/management_workspace_zoom.py"),
        "--url", base, "--token-file", str(token_path), "--browser",
        "C:/Program Files/Google/Chrome/Application/chrome.exe", "--stage", str(out),
        "--app-js-sha256", custody["package_sha256"]["nexus/management/static/app.js"]]
    run = subprocess.run(command, cwd=root, env=env, capture_output=True, timeout=180)
    (stage / "stage05-workspace-private.log").write_bytes(run.stdout + run.stderr)
    assert run.returncode == 0
    report = json.loads((out / "workspace-report.json").read_text())
    assert report["outcome"] == "PASS" and report["focused_views_qualified"] is True
    assert fingerprints() == before and owned()["Id"] == info["Id"]
    result.update(outcome="PASS", protected_state_unchanged=True, report=str(out / "workspace-report.json"),
                  focused_views=report["focused_views"])
except Exception as error:
    result.update(outcome="FAIL", failure_type=type(error).__name__)
    raise
finally:
    result_path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "focused_views"}, indent=2))
