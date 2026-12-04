"""Closed LOG-E bindings over the immutable qualified LOG-A installed recipe."""
from hashlib import sha256
from pathlib import Path
import subprocess


root = Path(__file__).resolve().parents[4]
parent = "cb6066b9836d3af599552207ea867a5dae4a88ef"
recipe = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
raw = subprocess.check_output([
    "git", "-c", "safe.directory=" + root.as_posix(),
    "-c", "core.commitGraph=false", "-C", str(root), "show", parent + ":" + recipe,
])
assert sha256(raw).hexdigest() == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
text = raw.decode()
bindings = {
    "53fcfea39a4953cbf98b43292bbf8376eb63a45a":
        "0825cda330ec68066b09b5ba64235943eda5cfff",
    "0353059a00f8988bafe689def971bca686988673": parent,
    "a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee":
        "8e4998b485beb99d047c12502257f458a160a71868d76bdd2cb8166921d5ef08",
    "tests/test_runtime_log_api.py": "tests/test_runtime_log_export.py",
    "::test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow":
        "::test_real_retry_export_matches_get_without_secret_or_feedback",
}
for old, new in bindings.items():
    assert text.count(old) == 1
    text = text.replace(old, new)
exec(compile(text, str(root / recipe), "exec"),
     {"__name__": "__main__", "__file__": str(root / recipe)})
