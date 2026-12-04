"""Closed LOG-O bindings over the immutable qualified LOG-A installed recipe."""
from hashlib import sha256
from pathlib import Path
import subprocess


root = Path(__file__).resolve().parents[4]
parent = "3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4"
recipe_path = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
raw = subprocess.check_output([
    "git", "-c", "safe.directory=" + root.as_posix(),
    "-c", "core.commitGraph=false", "-C", str(root), "show",
    parent + ":" + recipe_path,
])
assert sha256(raw).hexdigest() == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
text = raw.decode()
bindings = {
    "53fcfea39a4953cbf98b43292bbf8376eb63a45a":
        "8057b732e923cee7fc2ea3dab1f26024e53ceefb",
    "0353059a00f8988bafe689def971bca686988673": parent,
    "a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee":
        "2b570d97272cb54d2824d27f679884306a13dc1629fb34f2dc5eba58e2f71915",
    "tests/test_runtime_log_api.py": "tests/test_runtime_log_owner.py",
    "::test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow":
        "::test_owned_startup_retry_api_shutdown_and_idempotent_cleanup",
}
for old, new in bindings.items():
    assert text.count(old) == 1
    text = text.replace(old, new)
exec(compile(text, str(root / recipe_path), "exec"),
     {"__name__": "__main__", "__file__": str(root / recipe_path)})
