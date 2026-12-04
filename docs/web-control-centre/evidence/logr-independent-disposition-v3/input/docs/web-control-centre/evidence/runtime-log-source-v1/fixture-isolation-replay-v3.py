"""Bounded installed fixture evidence: one unchanged node per fresh process."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
INSTALLED = Path("G:/NexusQualification/runtime-log-source-private-v2/installed")
RUN = Path("G:/NexusQualification/runtime-log-source-private-v3")
PHASE = sys.argv[1]
assert PHASE in ("provenance", "foreign", "retry")
output = RUN / PHASE
output.mkdir(parents=True, exist_ok=False)
for name in ("local/Temp/opencode", "temp", "cache"):
    (output / name).mkdir(parents=True, exist_ok=False)
env = dict(os.environ)
env.update(
    LOCALAPPDATA=str(output / "local"), TEMP=str(output / "temp"),
    TMP=str(output / "temp"), PYTHONDONTWRITEBYTECODE="1",
    LOGR_FACTS=str(output / "differential-facts.json"),
    LOGR_FIXTURE_FACTS=str(output / "fixture-facts.json"),
    LOGR_INSTALLED_MODULE=str(INSTALLED / "nexus/observability/runtime_logs.py"),
)
launcher = ROOT / "scripts/safe_pytest.py"
text = launcher.read_text()
assert text.count('SRC = ROOT / "src"') == 1
text = text.replace('SRC = ROOT / "src"', "SRC = Path(" + repr(str(INSTALLED)) + ")")
text = text.replace("Packaged imports: <repo>/src/nexus", "Installed imports: owned target/nexus")
node = (
    "test_runtime_log_source.py::test_real_retry_projection_and_legacy_noninterference[True]"
    if PHASE == "retry" else
    "test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks"
)
args = [
    str(ROOT / "tests" / node), "-q", "-x", "-o", "addopts=",
    "-o", "cache_dir=" + str(output / "cache"),
    "-p", "loguru", "-p", "scripts.egress_diagnostic_test_cleanup",
]
preload = ""
if PHASE == "provenance":
    # Load only this read-only observer; no early facade initialization.
    plugin = EVIDENCE / "fixture-provenance-v3.py"
    preload = (
        "import importlib.util; "
        "s=importlib.util.spec_from_file_location('logr_fixture_provenance',"
        + repr(str(plugin)) + "); m=importlib.util.module_from_spec(s); "
        "sys.modules[s.name]=m; s.loader.exec_module(m); "
    )
    args += ["-p", "logr_fixture_provenance"]
    assert sha256((INSTALLED / "nexus/observability/runtime_logs.py").read_bytes()).hexdigest() == (
        "883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230"
    )
code = (
    "import sys; " + preload + "sys.argv=" + repr([str(launcher)] + args)
    + "; exec(compile(" + repr(text) + "," + repr(str(launcher))
    + ",'exec'), {'__name__':'__main__','__file__':" + repr(str(launcher)) + "})"
)
start = time.monotonic()
with (output / "stdout.txt").open("wb") as out, (output / "stderr.txt").open("wb") as err:
    result = subprocess.run(
        [sys.executable, "-B", "-P", "-c", code],
        cwd=ROOT, env=env, stdout=out, stderr=err,
    )
combined = (output / "stdout.txt").read_text(errors="replace") + (
    output / "stderr.txt").read_text(errors="replace")
facts = {
    "phase": PHASE, "exit_code": result.returncode,
    "outer_elapsed_seconds": round(time.monotonic() - start, 3),
    "outer_logging_error_markers": combined.count("Logging error in Loguru Handler"),
    "outer_closed_stream_error_markers": combined.count("I/O operation on closed file."),
    "offline_guard_empty_reported": "Offline guard blocked events: []" in combined,
    "one_test_passed_reported": "1 passed in " in combined,
}
(output / "outer-facts.json").write_text(json.dumps(facts, indent=2) + "\n")
print(json.dumps(facts, indent=2))
raise SystemExit(result.returncode or int(
    facts["outer_logging_error_markers"] != 0
    or not facts["offline_guard_empty_reported"]
    or not facts["one_test_passed_reported"]
))
