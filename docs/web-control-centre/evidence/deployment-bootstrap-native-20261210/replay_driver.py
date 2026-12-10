"""Deterministic replay driver for slice R4 evidence (lane L39, oracle-first).

Re-captures the oracle RED (producer module temporarily withheld), GREEN, the
oracle node-id collection and the ledger-named sibling replays plus the S1/S2
oracles into this evidence directory, appending each run's exit code. No
production code, test content, host state or scripts/server-install-v1 asset
is modified. Offline guard remains active for every run (safe_pytest wrapper).
Consumer HOLD (actual install on a host) is untouched: this driver only runs
pure-source test processes.
"""
import subprocess
import sys
from pathlib import Path

REPO = Path(r"H:\nexus-wcc-v01")
PY = r"J:\GitHub\nexus\.venv\Scripts\python.exe"
SAFE = REPO / "scripts" / "safe_pytest.py"
MODULE = REPO / "scripts" / "management_bootstrap_native_producer.py"
HOLD = REPO / "scripts" / ".management_bootstrap_native_producer.py.hold"
EV = Path(__file__).resolve().parent
ORACLE = REPO / "tests" / "test_deployment_bootstrap_native_producer.py"

BASE = [PY, "-B", "-P", str(SAFE), "-q", "-o", "addopts=",
        "-p", "pytest_asyncio.plugin"]

# Ledger R4 verification: three named sibling seams, plus the landed S1 and
# S2 oracles replayed alongside.
SIBLINGS = [
    "test_management_deployment_preflight.py",
    "test_management_topology_preflight.py",
    "test_management_deployment_lifecycle.py",
    "test_management_release_context_audit.py",
    "test_management_bootstrap_journey.py",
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
