"""Version-bound canonical safe_pytest invocation; no copied application."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).absolute().parent
OWNER = Path("G:/NexusQualification/integrate-ux-docker-v1")
git = ["git", "-c", f"safe.directory={OWNER}", "-C", str(OWNER)]
head = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
assert head == "a7737eb5e8dd289056d6427362cbc068f112e94d"
pins = {}
for name, expected in {
    "state_recreation.py": "3e28b1be628426e47f4579da2463889d7ed41d4ca81dcd252097424ba96ed351",
    "bootstrap.py": "0b123a27221feb8d8243084df69716ecfbe438aefe9cde817665df7cdc191d5c",
}.items():
    path = f"src/nexus/management/{name}"
    raw = subprocess.check_output(git + ["show", f"{head}:{path}"])
    assert hashlib.sha256(raw).hexdigest() == expected
    assert raw == subprocess.check_output(git + ["show", f"{head}:nexus/management/{name}"])
    clean_blob = subprocess.check_output(git + ["hash-object", f"--path={path}", str(OWNER / path)], text=True).strip()
    frozen_blob = subprocess.check_output(git + ["rev-parse", f"{head}:{path}"], text=True).strip()
    assert clean_blob == frozen_blob
    pins[name] = {"sha256": expected, "mirrors_git_equal": True, "checkout_filtered_git_equal": True}
(HERE / "custody.json").write_text(json.dumps({"head": head, "pins": pins}, indent=2) + "\n")
for name in ("local/Temp/opencode", "temp", "logs", "cache", "resources"):
    (HERE / name).mkdir(parents=True, exist_ok=True)
os.environ.update(LOCALAPPDATA=str(HERE / "local"), TEMP=str(HERE / "temp"),
                  TMP=str(HERE / "temp"), PYTHONDONTWRITEBYTECODE="1")
sys.path[:0] = [str(OWNER / "src"), str(OWNER)]
from nexus.management.bootstrap import _private_permissions
_private_permissions(HERE, directory=True)
# Avoid asynchronous logger writing to a pytest-owned transient stdout stream.
os.environ["NEXUS_LOG_DIR"] = str(HERE / "logs")
from nexus.utilities import logger
with (HERE / "logs/private-process.log").open("w") as stream:
    logger._logger.remove()
    logger._logger.add(stream)
    logger._LOGGER_CONFIGURED = True
    spec = importlib.util.spec_from_file_location("canonical_safe_pytest", OWNER / "scripts/safe_pytest.py")
    safe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(safe)
    sys.argv = [str(OWNER / "scripts/safe_pytest.py"), str(HERE / "test_independent.py"),
                "-q", "-x", "--tb=short", "-o", "addopts=", "-p", "loguru",
                "-p", "scripts.egress_diagnostic_test_cleanup",
                "-o", f"cache_dir={HERE / 'cache'}"]
    result = safe.main()
raise SystemExit(result)
