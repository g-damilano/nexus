"""Closed UI-I composition, not a general merge engine or installed UI proof."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "docs/web-control-centre/evidence/ui-i-composition-v1/projection.json"
PROOF_SHA256 = "4af142400038583119fe951431078a40594758b38068bade3d03b5e82d68442e"
STATIC = ROOT / "src/nexus/management/static"


def proof():
    raw = PROOF.read_bytes()
    assert sha256(raw).hexdigest() == PROOF_SHA256
    return json.loads(raw)


def inverse(name, data, target="parent"):
    """Undo only frozen byte spans, checking boundaries and exact destination."""
    data = data.replace(b"\r\n", b"\n")
    record = proof()["files"][name]
    original = data
    previous = len(data) + 1
    for span in reversed(record[target + "_inverse"]):
        start, end = span["start"], span["start"] + span["length"]
        left, right = span["left"].encode(), span["right"].encode()
        if not (0 <= start <= end < previous
                and original[:start].endswith(left) and original[end:].startswith(right)
                and sha256(original[start:end]).hexdigest() == span["sha256"]):
            raise ValueError("Undeclared or changed closed span")
        data = data[:start] + span["replace"].encode() + data[end:]
        previous = start
    if sha256(data).hexdigest() != record[target + "_sha256"]:
        raise ValueError("Inverse is not the exact frozen destination")
    return data


@pytest.mark.parametrize("name", ["app.js", "index.html", "style.css"])
@pytest.mark.parametrize("target", ["parent", "batch"])
def test_exact_both_parent_projections(name, target):
    data = (STATIC / name).read_bytes().replace(b"\r\n", b"\n")
    record = proof()["files"][name]
    assert sha256(data).hexdigest() == record["merged_sha256"]
    assert sha256(inverse(name, data, target)).hexdigest() == record[target + "_sha256"]


def test_frozen_inputs_and_unchanged_a02_authority():
    p = proof()
    assert p["parent"] == "7eda79979044fd4b58430029d23758542bfc4a75"
    assert p["base"] == "3915b3f66fd714b344688093386cf8bb2d0864f4"
    assert p["batch"] == "479c1885419749ec401e00a5fad987898254ba9e"
    old = ROOT / "docs/web-control-centre/evidence/a02-integration-v1/projection.json"
    assert sha256(old.read_bytes()).hexdigest() == p["a02_proof_sha256"]
    a02 = json.loads(old.read_bytes())
    for name, record in p["files"].items():
        assert record["parent_sha256"] == a02["files"][name]["projected_sha256"]
        assert record["base_sha256"] == a02["files"][name]["baseline_sha256"]


def test_all_94_composed_package_members_and_mirrors_are_closed():
    extension_path = ROOT / "docs/web-control-centre/evidence/runtime-log-source-v1/inventory-extension-v2.json"
    extension_raw = extension_path.read_bytes().replace(b"\r\n", b"\n")
    assert sha256(extension_raw).hexdigest() == "ebf0999ae52691f4c39fffb35e410b31641518c044aabad2dbede25b97fa6b91"
    extension = json.loads(extension_raw)
    assert extension["parent"] == "6bc96d67a04c45357b69531ff2c3a9d8807d2ea4"
    assert extension["old_authority"] == PROOF.relative_to(ROOT).as_posix()
    assert extension["old_authority_sha256"] == PROOF_SHA256
    assert extension["old_count"] == 93
    assert extension["new_count"] == 94
    assert set(extension["added"]) == {"src/nexus/observability/runtime_logs.py"}
    expected = dict(proof()["unchanged_package"])
    assert len(expected) == 90
    for name, record in proof()["files"].items():
        expected["src/nexus/management/static/" + name] = record["merged_sha256"]
    assert len(expected) == 93
    assert not set(extension["added"]) & set(expected)
    expected.update(extension["added"])
    delta_path = ROOT / "docs/web-control-centre/evidence/runtime-log-api-v1/inventory-delta.json"
    delta_raw = delta_path.read_bytes().replace(b"\r\n", b"\n")
    assert sha256(delta_raw).hexdigest() == "ece0f185c51bc3a5e346d53c04cdef723fd4678f52d4508eff435f1e99d88bb2"
    delta = json.loads(delta_raw)
    assert delta["parent"] == "0353059a00f8988bafe689def971bca686988673"
    assert delta["previous_extension"] == extension_path.relative_to(ROOT).as_posix()
    assert delta["previous_extension_sha256"] == sha256(extension_raw).hexdigest()
    assert delta["count"] == len(expected) == 94
    assert set(delta["replaced"]) == {"src/nexus/management/server.py"}
    for path, change in delta["replaced"].items():
        assert expected[path] == change["before"]
        expected[path] = change["after"]
    owner_path = ROOT / "docs/web-control-centre/evidence/runtime-log-owner-v1/inventory-delta.json"
    owner_raw = owner_path.read_bytes().replace(b"\r\n", b"\n")
    assert sha256(owner_raw).hexdigest() == "1160a6f423c7289acc3ec4d08f393c66ceaffa63dad766c5fd1fc56987a4b7b3"
    owner = json.loads(owner_raw)
    assert owner["parent"] == "3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4"
    assert owner["previous_delta"] == delta_path.relative_to(ROOT).as_posix()
    assert owner["previous_delta_sha256"] == sha256(delta_raw).hexdigest()
    assert owner["count"] == len(expected) == 94
    assert set(owner["replaced"]) == {"src/nexus/management/server.py"}
    for path, change in owner["replaced"].items():
        assert expected[path] == change["before"]
        expected[path] = change["after"]
    export_path = ROOT / "docs/web-control-centre/evidence/runtime-log-export-v1/inventory-delta.json"
    export_raw = export_path.read_bytes().replace(b"\r\n", b"\n")
    assert sha256(export_raw).hexdigest() == "2097c34de3665e9a1dac4627aaaa05fe74451a21d99e9d93a5c85c7e2fa6c099"
    export_delta = json.loads(export_raw)
    assert export_delta["parent"] == "cb6066b9836d3af599552207ea867a5dae4a88ef"
    assert export_delta["previous_delta"] == owner_path.relative_to(ROOT).as_posix()
    assert export_delta["previous_delta_sha256"] == sha256(owner_raw).hexdigest()
    assert export_delta["count"] == len(expected) == 94
    assert set(export_delta["replaced"]) == {"src/nexus/management/server.py"}
    for path, change in export_delta["replaced"].items():
        assert expected[path] == change["before"]
        expected[path] = change["after"]
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / "src/nexus").rglob("*") if p.is_file()}
    assert actual == set(expected)
    mirrored = {p.relative_to(ROOT).as_posix() for p in (ROOT / "nexus").rglob("*") if p.is_file()}
    assert mirrored == {path.removeprefix("src/") for path in expected}
    for path, digest in expected.items():
        raw = (ROOT / path).read_bytes()
        assert sha256(raw.replace(b"\r\n", b"\n")).hexdigest() == digest, path
        assert raw == (ROOT / path.removeprefix("src/")).read_bytes(), path


def test_recovered_tests_and_only_needed_import_dependency_are_exact_owner_bytes():
    for path, digest in proof()["recovered"].items():
        assert sha256((ROOT / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest, path


def test_two_literal_resolutions_preserve_one_shared_focus_rule_and_guidance():
    p = proof()
    css = (STATIC / "style.css").read_text()
    assert css.count(p["resolutions"]["shared_rule"]) == 1
    assert p["resolutions"]["subsumed_rule"] not in css
    html = (STATIC / "index.html").read_text()
    assert '<p id="library-import-help" class="nx-muted" hidden>Check the existing profile inventory in endpoint selection first:' in html
    assert "Account setup does not verify connectivity or make blocked profiles ready." in html
    assert '$("library-import-help").hidden = libraryTask !== "import";' in (STATIC / "app.js").read_text()


@pytest.mark.parametrize("name,before,after", [
    ("app.js", "const MAX_BATCH_RESULT_ROWS = 512;", "const MAX_BATCH_RESULT_ROWS = 513;"),
    ("app.js", "row.file = null; // Move", "row.file = row.file; // Move"),
    ("app.js", "row.retry = false;", "row.retry = true;"),
    ("app.js", "batchResultCount() + count <=", "batchResultCount() + count >="),
    ("app.js", "fold(row.filename) === fold(filename)", "true"),
    ("app.js", 'await api("/api/profiles", "POST", body)', 'await api("/api/services", "POST", body)'),
    ("app.js", "accountSelected.size} endpoint", "accountSelected.size + 1} endpoint"),
    ("app.js", "draft.selected", "draft.widened"),
    ("app.js", "const SVG_NS =", "const managementEvents = [];\nconst SVG_NS ="),
    ("app.js", "let authorizationNotice =", "const restoreOwner = true;\nlet authorizationNotice ="),
    ("index.html", 'id="batch-files"', 'id="batch-file-picker"'),
    ("index.html", 'aria-label="Available endpoint profiles"', 'aria-label="All profiles"'),
    ("index.html", 'id="library-import-help" class="nx-muted" hidden', 'class="nx-muted"'),
    ("style.css", ".nx :is(#editor,#library)", ".nx #library"),
    ("style.css", "scroll-margin-block:var(--nx-space-2)", "scroll-margin-block:var(--nx-space-3)"),
    ("style.css", ".nx-batch-row { min-width: 0;", ".nx-batch-row { min-width: 600px;"),
])
@pytest.mark.parametrize("target", ["parent", "batch"])
def test_unauthorized_writer_member_fence_budget_style_names_and_held_code_rejected(name, before, after, target):
    data = (STATIC / name).read_text()
    assert before in data
    with pytest.raises(ValueError):
        inverse(name, data.replace(before, after, 1).encode(), target)
