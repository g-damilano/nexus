"""Pure guard contracts and bounded explicit repair after real-process crashes."""
import base64
import json
from pathlib import Path
import sys

import pytest

from scripts.management_history_process import command, approved_launch, MODES, STOPS, WORKER_PYTHON
from nexus.management.bootstrap import private_write
from nexus.management.service_control import ControlError
from tests.test_history_recovery import repair, durable, diagnostic, request


@pytest.mark.parametrize("mode", MODES)
def test_process_qualification_command_is_fixed_worker_not_general_runner(tmp_path, mode):
    value = command(tmp_path / "installed", tmp_path / "state", mode)
    assert value[:3] == [WORKER_PYTHON, "-P", "-S"]
    assert Path(value[3]).name == "management_history_process.py"
    assert "--worker" in value and value[value.index("--mode")+1] == mode


@pytest.mark.parametrize("mutation", ["program", "argv", "cwd", "env"])
def test_process_qualification_allowlist_rejects_any_other_launch(tmp_path, mutation):
    expected = command(tmp_path / "installed", tmp_path / "state", "seed")
    env = {"fixture": "owned"}
    values = [WORKER_PYTHON, expected.copy(), str(tmp_path), env.copy()]
    assert approved_launch(values, expected, tmp_path, env)
    if mutation == "program":
        values[0] = str(tmp_path / "another-python")
    elif mutation == "argv":
        values[1][-3] = "arbitrary"
    elif mutation == "cwd":
        values[2] = str(tmp_path / "elsewhere")
    else:
        values[3] = {}
    assert not approved_launch(values, expected, tmp_path, env)


@pytest.mark.parametrize("mode,stop", [("shell", ""), ("seed", "anywhere")])
def test_unsupported_process_operations_rejected(tmp_path, mode, stop):
    with pytest.raises(ValueError):
        command(tmp_path, tmp_path, mode, stop)


@pytest.mark.asyncio
async def test_generated_interrupted_restore_is_preserved_before_explicit_repair(repair):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    store = d.recovery.store
    private_write(store.path, b"synthetic corrupt main")
    history = store.directory / ".history-interrupted"
    restore = store.directory / (".restore-" + "1"*32)
    private_write(history, b"synthetic pending observation")
    private_write(restore, b"synthetic interrupted restore")
    before = {p.name: p.read_bytes() for p in (store.path, history, restore)}
    preview = d.recovery.preview(backup, "operator")
    assert preview["preserved_files"] == 3
    assert all((store.directory / name).read_bytes() == raw for name, raw in before.items())
    result = d.recovery.confirm(preview["preview_token"], "operator")
    assert result["history_restored"] and not result["runtime_applied"]
    assert not history.exists() and not restore.exists()
    archive, = store.directory.glob("recovery-*.nxbak")
    evidence = json.loads(d.recovery._evidence_cipher.decrypt(archive.read_bytes()))
    assert base64.b64decode(evidence["main"]) == before["history.json"]
    pending = {row["name"]: base64.b64decode(row["content"]) for row in evidence["pending"]}
    assert pending == {p.name: before[p.name] for p in (history, restore)}
    row = d.adapter.diagnostics.snapshot(dict(service_id="observed", desired_revision=1,
        port=19080, endpoint_ids=["north:alpha"], region="north"), "a"*64)
    assert row["availability"] == "unknown"


@pytest.mark.asyncio
@pytest.mark.parametrize("names", [
    [".restore-interrupted"], [".restore-" + "A"*32],
    [".restore-" + "1"*32, ".restore-" + "2"*32],
])
async def test_ambiguous_restore_evidence_is_still_held_without_deletion(repair, names):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    for name in names:
        private_write(d.recovery.store.directory / name, b"synthetic unknown evidence")
    with pytest.raises(ControlError):
        d.recovery.preview(backup, "operator")
    assert all((d.recovery.store.directory / n).read_bytes() == b"synthetic unknown evidence" for n in names)
