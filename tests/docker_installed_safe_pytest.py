"""Run the existing offline guard against installed, not checkout, Nexus.

Development-image helper only. Copy the repository's reviewed tests, scripts and
packaging fixtures into /qualification; install Nexus in site-packages first.
Run as non-root, network=none, read-only, with a writable bounded /tmp tmpfs.
"""
from pathlib import Path


source = Path(__file__).resolve().parents[1] / "scripts/safe_pytest.py"
text = source.read_text()
old = 'SRC = ROOT / "src"'
assert text.count(old) == 1, "Re-review helper when offline launcher changes."
text = text.replace(
    old, 'import sysconfig\nSRC = Path(sysconfig.get_paths()["purelib"])')
text = text.replace(
    'Packaged imports: <repo>/src/nexus; offline guard active',
    'Installed imports: site-packages/nexus; offline guard active')
exec(compile(text, str(source), "exec"), {"__name__": "__main__", "__file__": str(source)})
