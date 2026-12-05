import io
import json
import zipfile
from pathlib import Path

import pytest
from scripts import management_compose_bundle as m


def fixture(tmp_path, monkeypatch, count=95, suffix="a"):
    wheel = tmp_path / ("fixture-" + suffix + ".whl")
    package = {f"nexus/member{n}.py": suffix.encode() for n in range(count)}
    entries = {"nexus-management": "nexus.management.bootstrap:main",
               **{f"other{n}": "other:main" for n in range(4)}}
    with zipfile.ZipFile(wheel, "w") as z:
        for name, data in package.items():
            z.writestr(name, data)
        z.writestr("nexus.dist-info/entry_points.txt",
                   "[console_scripts]\n" + "\n".join(f"{k}={v}" for k, v in entries.items()))
    proof = tmp_path / ("proof-" + suffix + ".json")
    proof.write_text(json.dumps({"package_sha256": {k: m.digest(v) for k, v in package.items()},
                                "entries": entries}))
    monkeypatch.setattr(m, "NATIVE95_WHEEL_SHA256" if count == 95 else "WHEEL_SHA256",
                        m.digest(wheel.read_bytes()))
    return wheel, proof


@pytest.mark.parametrize("option", ["--instance", "--volume", "--source-commit"])
def test_remaining_inspect_creation_options_refuse_before_reads(option, tmp_path, monkeypatch):
    def fail(*a):
        raise AssertionError("Unexpected input access")
    monkeypatch.setattr(Path, "read_bytes", fail)
    with pytest.raises(SystemExit) as exc:
        m.main(["--inspect-only", "--wheel", "missing", "--artifact", "missing", option, ""])
    assert exc.value.code == 2


@pytest.mark.parametrize("option", ["--output", "--image", "--instance", "--volume", "--source-commit", "--port"])
def test_each_creation_cli_required_before_input_access(option, tmp_path, monkeypatch):
    args = {"--wheel": "missing", "--artifact": "missing", "--output": str(tmp_path/"out"),
            "--image": "sha256:"+"a"*64, "--instance": "nexus-own", "--volume": "nexus-own",
            "--source-commit": "a"*40, "--port": "18898"}
    del args[option]
    with pytest.raises(SystemExit) as exc:
        m.main([part for pair in args.items() for part in pair])
    assert exc.value.code == 2
    assert not (tmp_path/"out").exists()


def test_95_block_precedes_existing_output_and_template_reads(tmp_path, monkeypatch):
    wheel, proof = fixture(tmp_path, monkeypatch)
    out = tmp_path/"existing"
    out.mkdir()
    (out/"sentinel").write_text("unchanged")
    original = Path.read_bytes
    def check(path):
        assert path.suffix != ".ps1", "Template read before image qualification"
        return original(path)
    monkeypatch.setattr(Path, "read_bytes", check)
    with pytest.raises(ValueError, match="Docker image qualification pending"):
        m.generate(out, wheel, proof, "sha256:"+"e"*64, "nexus-own", "nexus-own", 18898, "a"*40)
    assert list(out.iterdir()) == [out/"sentinel"]
    assert (out/"sentinel").read_text() == "unchanged"


def test_custody_hash_is_bound_to_inspected_bytes(tmp_path, monkeypatch):
    """Adversarial filesystem change between pin read and ZipFile reopen."""
    wheel, _ = fixture(tmp_path, monkeypatch, suffix="a")
    pinned_hash = m.digest(wheel.read_bytes())
    replacement, proof = fixture(tmp_path, monkeypatch, suffix="b")
    monkeypatch.setattr(m, "NATIVE95_WHEEL_SHA256", pinned_hash)
    real_zip = zipfile.ZipFile
    def replace_on_open(path, *args, **kwargs):
        if path == wheel:
            wheel.write_bytes(replacement.read_bytes())
        return real_zip(path, *args, **kwargs)
    monkeypatch.setattr(m.zipfile, "ZipFile", replace_on_open)
    try:
        result = m.inspect_qualified_wheel(wheel, proof)
    except ValueError:
        return
    # A coherent result must never attribute replacement contents to the original pin.
    with real_zip(io.BytesIO(wheel.read_bytes())) as archive:
        assert result["wheel_sha256"] == m.digest(wheel.read_bytes()), (
            "Custody PASS attributes replacement package bytes to the original pinned wheel hash")
