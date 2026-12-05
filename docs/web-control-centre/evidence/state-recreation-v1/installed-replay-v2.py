"""Containment-repaired artifact: exact witness first, then canonical recovery."""
from hashlib import sha256
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[4]
path = "docs/web-control-centre/evidence/state-recreation-v1/installed-replay.py"
raw = subprocess.check_output([
    "git", "-c", "safe.directory=" + root.as_posix(), "-c", "core.commitGraph=false",
    "-C", str(root), "show", "788c4d6857ab9aafdfdaf52027bc908719a52fd3:" + path,
])
assert sha256(raw).hexdigest() == "26deb31a276d28232e8d98be18bab9f3e99ecc391c49f3a57514394265907bc3"
code = raw.decode()
for before, after in {
    "a7737eb5e8dd289056d6427362cbc068f112e94d": "518760cbba42de9afb60b826919973ebc48231a1",
    "3e28b1be628426e47f4579da2463889d7ed41d4ca81dcd252097424ba96ed351": "e9a7fc9b2a71e4a2055a32d09d5b1a902f01d78abac7e19a4f56a08c78110301",
}.items():
    assert code.count(before) == 1
    code = code.replace(before, after)
anchor = 'exec(compile(text, str(root / recipe), "exec"),'
assert code.count(anchor) == 1
code = code.replace(anchor, '''replace(
    '    argv = [str(launcher), node, "-q", "-x", "-o", "addopts=", "-o",',
    '    regression = str(root / "tests/test_state_recreation.py") + "::test_original_independent_dotdot_regression"\\n'
    '    argv = [str(launcher), regression, node, "-q", "-x", "-o", "addopts=", "-o",',
)
''' + anchor)
exec(compile(code, str(root / path), "exec"),
     {"__name__": "__main__", "__file__": str(root / path)})
