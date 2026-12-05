"""Closed DEP-REC population/bindings over the qualified offline wheel recipe."""
from hashlib import sha256
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[4]
recipe = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
raw = subprocess.check_output([
    "git", "-c", "safe.directory=" + root.as_posix(), "-c", "core.commitGraph=false",
    "-C", str(root), "show", "cb6066b9836d3af599552207ea867a5dae4a88ef:" + recipe,
])
assert sha256(raw).hexdigest() == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
text = raw.decode()


def replace(before, after):
    global text
    assert text.count(before) == 1
    text = text.replace(before, after)


for before, after in {
    "53fcfea39a4953cbf98b43292bbf8376eb63a45a": "a7737eb5e8dd289056d6427362cbc068f112e94d",
    "0353059a00f8988bafe689def971bca686988673": "4941594c84140067866c8fe916bf0f3b3d96ae16",
    "a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee": "cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f",
    "tests/test_runtime_log_api.py": "tests/test_state_recreation.py",
    "::test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow": "::test_recreated_state_authentication_and_accounts",
}.items():
    replace(before, after)
replace(
    '''    assert len(paths) == 94 and paths == names(parent)
    changed = [p for p in paths if read(candidate, p) != read(parent, p)]
    assert changed == ["src/nexus/management/server.py"]''',
    '''    parent_paths = names(parent)
    assert len(paths) == 95 and len(parent_paths) == 94
    assert set(paths) - set(parent_paths) == {"src/nexus/management/state_recreation.py"}
    assert set(parent_paths) <= set(paths)
    changed = [p for p in parent_paths if read(candidate, p) != read(parent, p)]
    assert changed == ["src/nexus/management/bootstrap.py"]''',
)
replace(
    '    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",',
    '''    assert expected["nexus/management/bootstrap.py"] == "0b123a27221feb8d8243084df69716ecfbe438aefe9cde817665df7cdc191d5c"
    assert expected["nexus/management/state_recreation.py"] == "3e28b1be628426e47f4579da2463889d7ed41d4ca81dcd252097424ba96ed351"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",''',
)
replace("package_count=94,", "package_count=95,")
replace("changed=changed,", 'changed=changed, added=["src/nexus/management/state_recreation.py"],')
replace("exact94-member owned target", "exact95-member owned target")
exec(compile(text, str(root / recipe), "exec"),
     {"__name__": "__main__", "__file__": str(root / recipe)})
