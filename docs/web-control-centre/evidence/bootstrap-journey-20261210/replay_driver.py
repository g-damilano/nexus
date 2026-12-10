"""Deterministic replay driver for slice S2 evidence (lane L29, oracle-first).

Re-captures the oracle RED (module withheld), GREEN, sibling replays and the
oracle node-id collection into this evidence directory, appending each run's
exit code. The projection module is only temporarily moved inside scripts/
and restored in a finally block; no production code, test content or state is
modified. Offline guard remains active for every run (safe_pytest wrapper).
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(r"H:\nexus-wcc-v01")
PY = r"J:\GitHub\nexus\.venv\Scripts\python.exe"
SAFE = REPO / "scripts" / "safe_pytest.py"
MODULE = REPO / "scripts" / "management_bootstrap_journey.py"
HOLD = REPO / "scripts" / ".management_bootstrap_journey.py.hold"
EV = Path(__file__).resolve().parent
ORACLE = REPO / "tests" / "test_management_bootstrap_journey.py"

BASE = [PY, "-B", "-P", str(SAFE), "-q", "-o", "addopts=",
        "-p", "pytest_asyncio.plugin"]

SIBLINGS = [
    "test_management_deployment_preflight.py",
    "test_management_topology_preflight.py",
    "test_management_deployment_lifecycle.py",
    "test_management_local_journey.py",
    "test_management_status_projection.py",
    "test_management_deployment_native_transaction.py",
]


def run(name, args, header=""):
    proc = subprocess.run(BASE + args, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=str(REPO))
    body = header + proc.stdout + proc.stderr + f"\nEXIT_CODE={proc.returncode}\n"
    (EV / name).write_text(body, encoding="utf-8")
    print(f"{name}: exit={proc.returncode}")
    return proc.returncode


def environment():
    proc = subprocess.run([PY, "-c",
                           "import sys, pytest; "
                           "print('python', sys.version); "
                           "print('pytest', pytest.__version__)"],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=str(REPO))
    (EV / "environment.txt").write_text(
        proc.stdout + proc.stderr + f"\nEXIT_CODE={proc.returncode}\n",
        encoding="utf-8")
    print("environment.txt: exit=%d" % proc.returncode)


def main():
    environment()
    proc = subprocess.run([PY, "-B", "-P", str(SAFE), "--collect-only",
                           str(ORACLE)], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=str(REPO))
    (EV / "oracle-nodeids.txt").write_text(
        "=== oracle node ids (collect-only) ===\n" + proc.stdout + proc.stderr
        + f"\nEXIT_CODE={proc.returncode}\n", encoding="utf-8")
    print("oracle-nodeids.txt: exit=%d" % proc.returncode)
    if HOLD.exists():
        print("ABORT: hold file already present; refusing to overwrite")
        return 3
    MODULE.rename(HOLD)
    try:
        run("oracle-red.txt", [str(ORACLE)])
    finally:
        HOLD.rename(MODULE)
    run("oracle-green.txt", [str(ORACLE)])
    parts = []
    codes = []
    for test in SIBLINGS:
        parts.append(f"=== tests/{test} ===")
        proc = subprocess.run(BASE + [str(REPO / "tests" / test)],
                              capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              cwd=str(REPO))
        parts.append(proc.stdout + proc.stderr)
        parts.append(f"EXIT_CODE={proc.returncode}")
        codes.append(proc.returncode)
        print(f"tests/{test}: exit={proc.returncode}")
    (EV / "sibling-replay.txt").write_text("\n".join(parts) + "\n",
                                           encoding="utf-8")
    return 0 if all(c == 0 for c in codes) else 4


if __name__ == "__main__":
    sys.exit(main())