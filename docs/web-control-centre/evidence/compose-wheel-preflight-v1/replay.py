"""Read-only actual retained-wheel CLI preflight; no image execution or writes."""
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
PRODUCER = ROOT / "scripts/management_compose_bundle.py"
PIN = "b232853a0717c034a49a91265515e604ef883d4bc955d14c789e663745a22b53"
RAW_GIT_PIN = "6a852846c2c6eb9a59b252e7999362d7d034129a2c994ddaa2eab11d12a79fe2"
OLD = Path("G:/NexusQualification/compose-artifact-private-v1/corrected/build")
NEW = Path("G:/NexusQualification/state-recreation-installed-v2/artifacts")
PROOF = Path("G:/NexusQualification/compose-wheel-preflight-v1/native95-expected.json")
assert sys.dont_write_bytecode and sys.flags.safe_path
raw = PRODUCER.read_bytes()
assert sha256(raw).hexdigest() in {PIN, RAW_GIT_PIN}
assert sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == RAW_GIT_PIN
blocked = []


def guard(event, args):
    mutation = event in {
        "os.mkdir", "os.remove", "os.rename", "os.rmdir", "os.chmod", "os.link",
        "os.symlink", "os.truncate", "os.utime", "os.system", "os.posix_spawn",
        "subprocess.Popen",
    } or event.startswith("socket.")
    if event == "open":
        mode, flags = args[1:3]
        # CPython read-only opens have flags O_RDONLY (0), plus platform hints.
        import os
        mutation = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            flags & (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC))
    if mutation:
        blocked.append(event)
        raise RuntimeError("Read-only preflight blocked operation")


sys.addaudithook(guard)
namespace = {"__name__": "frozen_wheel_preflight", "__file__": str(PRODUCER)}
exec(compile(raw, str(PRODUCER), "exec"), namespace)
observed = []
for directory, proof, count in ((OLD, OLD / "expected.json", 93), (NEW, PROOF, 95)):
    wheel = directory / "nexus_router-0.1.0-py3-none-any.whl"
    before = (sha256(wheel.read_bytes()).hexdigest(), sha256(proof.read_bytes()).hexdigest())
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        namespace["main"](["--inspect-only", "--wheel", str(wheel), "--artifact", str(proof)])
    result = json.loads(output.getvalue())
    assert result["status"] == "PASS_WHEEL_CUSTODY_ONLY" and result["package_count"] == count
    assert result["image_qualified"] is result["installation_qualified"] is False
    assert before == (sha256(wheel.read_bytes()).hexdigest(), sha256(proof.read_bytes()).hexdigest())
    observed.append(result)

# The actual latest wheel cannot produce a bundle with the qualified older image.
out = PROOF.parent / "MUST-NOT-CREATE"
assert not out.exists()
try:
    namespace["generate"](out, NEW / "nexus_router-0.1.0-py3-none-any.whl", PROOF,
                          "sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1",
                          "nexus-unqualified", "nexus-unqualified-state", 18900, "a" * 40)
except ValueError as error:
    assert str(error) == "95-member wheel custody verified; Docker image qualification pending."
else:
    raise AssertionError("Unqualified image accepted")
assert not out.exists() and blocked == []
print(json.dumps({
    "status": "PASS_ACTUAL_RETAINED_WHEEL_PREFLIGHT",
    "producer_executed_sha256": sha256(raw).hexdigest(), "cli_cases": observed,
    "native95_old_image_rejected": True, "bundle_created": False,
    "guard_blocked": blocked, "artifact_input_bytes_unchanged": True,
    "scope": "Actual CLI main in process; no child process, Docker, image build, listener, installation or protected handoff.",
}, indent=2))
