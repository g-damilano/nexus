"""Local installed-wheel replay on the existing synthetic test state only.

Developer tool; does not install globally or operate a VPN. Private process logs
stay in the approved temporary build directory, not in repository evidence.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile


def verify_installation(wheel, target):
    with zipfile.ZipFile(wheel) as archive:
        members = [name for name in archive.namelist()
                   if name.startswith("nexus/") and not name.endswith("/")]
        if not members:
            raise RuntimeError("Wheel has no application source.")
        for name in members:
            if (target / name).read_bytes() != archive.read(name):
                raise RuntimeError("Installed wheel bytes differ.")


def qualify_capture(report, expected_captures=16):
    captures = report["captures"]
    if len(captures) != expected_captures or any(
        item["pageOverflow"] or item["unnamedControls"] or item["smallTargets"]
        for item in captures
    ) or report["blocked_page_requests"]:
        raise RuntimeError("Capture heuristic qualification failed.")


def wait_ready(process, logfile, port):
    marker = f"Local management: http://127.0.0.1:{port}/"
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Synthetic management startup failed.")
        if marker in logfile.read_text(encoding="utf-8", errors="replace"):
            return
        time.sleep(.1)
    raise RuntimeError("Synthetic management readiness timed out.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--port", type=int, default=19765)
    parser.add_argument("--exercise-upload", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    stage, state = args.stage.resolve(), args.state.resolve()
    approved = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"
    if not stage.is_relative_to(approved) or not state.is_relative_to(approved):
        parser.error("Use approved disposable synthetic directories only.")
    wheel = next((stage / "artifacts").glob("*.whl"))
    target = Path(tempfile.mkdtemp(prefix="installed-replay-", dir=stage))
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps",
                    "--target", str(target), str(wheel)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    verify_installation(wheel, target)
    names = ("instance-id", "credential.key")
    before = {name: hashlib.sha256((state / name).read_bytes()).hexdigest()
              for name in names}
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("NEXUS_") and k != "VPN_LIBRARY_PATH"}
    code = ("import sys;sys.path.insert(0," + repr(str(target)) + ");"
            "from nexus.management.server import main;raise SystemExit(main())")
    with (stage / "server-private.log").open("wb") as log:
        process = subprocess.Popen(
            [sys.executable, "-u", "-P", "-c", code, "--state-dir", str(state),
             "--port", str(args.port)], cwd=stage, env=env, stdout=log, stderr=log)
        try:
            wait_ready(process, stage / "server-private.log", args.port)
            command = [
                sys.executable, str(root / "scripts/management_browser_smoke.py"),
                "--url", f"http://127.0.0.1:{args.port}",
                "--token-file", str(state / "bootstrap-token"),
                "--browser", str(args.browser), "--states",
                "control", "status", "editor", "advanced",
            ]
            if args.exercise_upload:
                command += ["import", "--exercise-upload"]
            command += ["--zoom-equivalent", "--exercise-editor"]
            result = subprocess.run(command, cwd=root, capture_output=True, text=True)
            if result.returncode:
                # The capture tool emits only a fixed phase label on failure.
                print(result.stderr, file=sys.stderr, end="")
                raise RuntimeError("Synthetic browser replay failed.")
            output = Path(result.stdout.strip())
            report = json.loads((output / "report.json").read_text())
            if process.poll() is not None:
                raise RuntimeError("Owned server exited during replay.")
            qualify_capture(report, 20 if args.exercise_upload else 16)
            preserved = {name: hashlib.sha256((state / name).read_bytes()).hexdigest()
                         == digest for name, digest in before.items()}
            assert all(preserved.values())
            print(json.dumps({"output": str(output), "smoke_exit": result.returncode,
                              "functional_editor": report["functional_editor"],
                              "functional_upload": report.get("functional_upload"),
                              "installed_wheel_bytes": "PASS",
                              "owned_process_ready_and_alive": True,
                              "capture_heuristics": "PASS_SCOPED; not full accessibility",
                              "preserved": preserved}, indent=2))
        finally:
            process.terminate()
            process.wait(timeout=15)


if __name__ == "__main__":
    main()
