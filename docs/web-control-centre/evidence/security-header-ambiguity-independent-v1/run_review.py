"""Run the unchanged owner guard from fresh private G: environment."""
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OWNER = Path("G:/NexusQualification/integrate-ux-docker-v1")
for child in ("local/Temp/opencode", "temp", "cache"):
    (HERE / child).mkdir(parents=True, exist_ok=True)
os.environ.update(LOCALAPPDATA=str(HERE / "local"), TEMP=str(HERE / "temp"),
                  TMP=str(HERE / "temp"), PYTHONDONTWRITEBYTECODE="1")
os.chdir(HERE)
sys.argv = [str(OWNER / "scripts/safe_pytest.py"),
            str(HERE / "test_independent_headers.py"), "-q", "--tb=short",
            "-o", "addopts=", "-p", "loguru",
            "-p", "scripts.egress_diagnostic_test_cleanup",
            "-o", "cache_dir=" + str(HERE / "cache")]
runpy.run_path(str(OWNER / "scripts/safe_pytest.py"), run_name="__main__")
