"""Independent Round 21 review: private synthetic files; no worker execution."""
import base64
import json
import os
import subprocess

import pytest

from scripts.management_history_process import approved_launch, command
from nexus.management.bootstrap import private_write
from nexus.management.service_control import ControlError
import nexus.management.history_recovery as recovery_module
from tests.test_history_recovery import repair, durable, diagnostic, request


RESTORE = ".restore-" + "abcdef0123456789" * 2


def protected(d):
    return {p: p.read_bytes() for p in
            (d.state.config_path, d.state.identity_path, d.state.key_path)}


@pytest.mark.asyncio
@pytest.mark.parametrize("with_history", [False, True])
async def test_review_exact_scratch_bytes_are_archived_not_adopted(repair, with_history):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    canonical = protected(d)
    store = d.recovery.store
    private_write(store.path, b"corrupt main: not backup")
    files = {store.path: store.path.read_bytes(),
             store.directory / RESTORE: b"scratch: definitely not valid history"}
    if with_history:
        files[store.directory / ".history-owned"] = b"unfinished observation"
    for path, raw in files.items():
        if path != store.path:
            private_write(path, raw)
    review = d.recovery.preview(backup, "reviewer")
    assert review["preserved_files"] == len(files)
    assert all(p.read_bytes() == raw for p, raw in files.items())
    result = d.recovery.confirm(review["preview_token"], "reviewer")
    assert result["historical_only"] and result["runtime_applied"] is False
    archive, = store.directory.glob("recovery-*.nxbak")
    evidence = json.loads(d.recovery._evidence_cipher.decrypt(archive.read_bytes()))
    assert base64.b64decode(evidence["main"]) == files[store.path]
    assert {item["name"]: base64.b64decode(item["content"]) for item in evidence["pending"]} == {
        p.name: raw for p, raw in files.items() if p != store.path}
    assert all(not p.exists() for p in files if p != store.path)
    assert len(json.loads(store.path.read_bytes())["records"]) == 1
    assert protected(d) == canonical
    assert d.adapter.diagnostics.storage_state == "durable"


@pytest.mark.asyncio
@pytest.mark.parametrize("names", [
    [".restore-"], [".restore-" + "a"*31], [".restore-" + "a"*33],
    [".restore-" + "g"*32], [".restore-" + "A"*32],
    [".restore-" + "a"*32 + ".bak"], [".restore-interrupted"],
    [RESTORE, ".restore-" + "1"*32],
    [RESTORE, ".history-a", ".history-b"],
])
async def test_review_ambiguous_names_or_counts_hold_every_byte(repair, names):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    canonical = protected(d)
    main = d.recovery.store.path.read_bytes()
    paths = [d.recovery.store.directory / name for name in names]
    for path in paths:
        private_write(path, b"preserve ambiguous scratch")
    with pytest.raises(ControlError):
        d.recovery.preview(backup, "reviewer")
    assert all(p.read_bytes() == b"preserve ambiguous scratch" for p in paths)
    assert d.recovery.store.path.read_bytes() == main
    assert not list(d.recovery.store.directory.glob("recovery-*.nxbak"))
    assert protected(d) == canonical


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["directory", "hardlink", "oversize"])
async def test_review_canonical_name_does_not_authorize_unsafe_file(repair, kind):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    store = d.recovery.store
    path = store.directory / RESTORE
    main = store.path.read_bytes()
    if kind == "directory":
        path.mkdir()
    elif kind == "hardlink":
        os.link(store.path, path)
    else:
        private_write(path, b"x" * (store.MAX_BYTES + 1))
    with pytest.raises(ControlError):
        d.recovery.preview(backup, "reviewer")
    assert path.exists()
    assert store.path.read_bytes() == main
    assert not list(store.directory.glob("recovery-*.nxbak"))


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["bytes", "inode", "added", "removed"])
async def test_review_pending_identity_is_bound_to_single_use_preview(repair, mutation):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    store = d.recovery.store
    path = store.directory / RESTORE
    private_write(path, b"original scratch")
    review = d.recovery.preview(backup, "reviewer")
    if mutation == "bytes":
        private_write(path, b"modified scratch")
    elif mutation == "inode":
        other = store.directory / "review-owned-swap"
        private_write(other, path.read_bytes())
        assert other.stat().st_ino != path.stat().st_ino
        os.replace(other, path)
    elif mutation == "added":
        private_write(store.directory / ".history-later", b"added")
    else:
        path.unlink()
    main = store.path.read_bytes()
    with pytest.raises(ControlError):
        d.recovery.confirm(review["preview_token"], "reviewer")
    assert store.path.read_bytes() == main
    assert not list(store.directory.glob("recovery-*.nxbak"))
    with pytest.raises(ControlError, match="history_preview_required"):
        d.recovery.confirm(review["preview_token"], "reviewer")


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["archive_write", "archive_sync"])
async def test_review_failed_preservation_never_installs_or_unlinks(repair, monkeypatch, failure):
    d = repair
    await request(d)
    backup = d.recovery.backup()
    store = d.recovery.store
    path = store.directory / RESTORE
    private_write(path, b"scratch survives preservation failure")
    canonical = protected(d)
    main = store.path.read_bytes()
    review = d.recovery.preview(backup, "reviewer")
    original = recovery_module.private_write

    def fail_write(target, raw, **kwargs):
        if target.name.startswith("recovery-"):
            raise OSError("synthetic archive failure")
        return original(target, raw, **kwargs)

    def fail_sync(directory):
        raise OSError("synthetic archive sync failure")

    monkeypatch.setattr(recovery_module,
                        "private_write" if failure == "archive_write" else "_sync",
                        fail_write if failure == "archive_write" else fail_sync)
    with pytest.raises(ControlError):
        d.recovery.confirm(review["preview_token"], "reviewer")
    assert path.read_bytes() == b"scratch survives preservation failure"
    assert store.path.read_bytes() == main
    assert protected(d) == canonical


@pytest.mark.parametrize("mutation", ["extra", "missing", "reordered", "script", "python",
                                    "cwd", "env", "none_executable", "string"])
def test_review_launch_guard_requires_exact_owned_command(tmp_path, mutation):
    expected = command(tmp_path / "installed path", tmp_path / "state path", "probe")
    env = {"PYTHONNOUSERSITE": "1"}
    values = [expected[0], expected.copy(), str(tmp_path), env.copy()]
    assert approved_launch(values, expected, tmp_path, env)
    if mutation == "extra":
        values[1].append("--extra")
    elif mutation == "missing":
        values[1].pop()
    elif mutation == "reordered":
        values[1][3:5] = reversed(values[1][3:5])
    elif mutation == "script":
        values[1][values[1].index("--worker") - 1] = str(tmp_path / "other.py")
    elif mutation == "python":
        values[0] = str(tmp_path / "python.exe")
    elif mutation == "cwd":
        values[2] += "-other"
    elif mutation == "env":
        values[3]["PYTHONPATH"] = "unapproved"
    elif mutation == "none_executable":
        values[0] = None
    else:
        values[1] = subprocess.list2cmdline(expected)
        assert approved_launch(values, expected, tmp_path, env) is (os.name == "nt")
        values[1] += " --extra"
    assert not approved_launch(values, expected, tmp_path, env)
