"""Closed SEC-H bindings over the already qualified offline installed recipe."""
from hashlib import sha256
from pathlib import Path
import subprocess


root = Path(__file__).resolve().parents[4]
recipe = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
raw = subprocess.check_output([
    "git", "-c", "safe.directory=" + root.as_posix(),
    "-c", "core.commitGraph=false", "-C", str(root), "show",
    "cb6066b9836d3af599552207ea867a5dae4a88ef:" + recipe,
])
assert sha256(raw).hexdigest() == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
text = raw.decode()
bindings = {
    "53fcfea39a4953cbf98b43292bbf8376eb63a45a":
        "874a65cf4d95d517832e08b14ebee98293654dec",
    "0353059a00f8988bafe689def971bca686988673":
        "93980c2ee37b0d61de0a90d98d6ad2336edb4335",
    "a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee":
        "cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f",
    "tests/test_runtime_log_api.py": "tests/test_management_security_review.py",
    "::test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow":
        "::test_duplicate_security_header_does_not_consume_login_token",
}
for before, after in bindings.items():
    assert text.count(before) == 1
    text = text.replace(before, after)
exec(compile(text, str(root / recipe), "exec"),
     {"__name__": "__main__", "__file__": str(root / recipe)})
