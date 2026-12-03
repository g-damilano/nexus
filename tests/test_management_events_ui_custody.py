"""Protected backend/A01 source custody, independent of the new viewer behavior."""
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "docs/web-control-centre/evidence/management-events-ui-v1/pins.json").read_bytes())


def test_candidate2_backend_and_other90_package_files_are_unchanged_and_mirrored():
    for name, expected in PINS["unchanged_package_sha256"].items():
        raw = (ROOT / "src" / name).read_bytes()
        assert raw == (ROOT / name).read_bytes(), name
        assert sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == expected, name
    assert len(list(p for p in (ROOT / "src/nexus").rglob("*") if p.is_file()
                    and "__pycache__" not in p.parts)) == 93


def test_qualified_A01_control_editor_reconcile_history_function_spans_preserved():
    app = (ROOT / "src/nexus/management/static/app.js").read_text(encoding="utf-8")
    definitions = list(re.finditer(r"^(?:async )?function (\w+)\(", app, re.M))
    spans = {m[1]: app[m.start():definitions[i + 1].start()].rstrip()
             for i, m in enumerate(definitions[:-1])}
    for name, expected in PINS["qualified_A01_function_sha256"].items():
        assert sha256(spans[name].encode()).hexdigest() == expected, name


def test_canonical_tokens_components_mark_icons_and_five_entrypoints_unchanged():
    import tomllib
    entries = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    assert entries == PINS["all5_console_entries"]
    for name, expected in PINS["canonical_assets"].items():
        assert sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected
