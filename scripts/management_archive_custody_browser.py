"""Installed guided archive export and explicit capacity recovery, no live VPN."""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.management_control_browser import capture, click
from scripts.management_diagnostics_browser import run
from scripts.management_history_recovery_browser import RecoveryFixture, exercise as history_exercise, upload


async def exercise(cdp, fixture, output):
    scenarios, captures = await history_exercise(cdp, fixture, output)
    downloads = output / "owned-downloads"
    backup = downloads / "nexus-history.nxbak"
    store = fixture.adapter.diagnostics._store
    protected = {p: p.read_bytes() for p in (fixture.state.key_path, fixture.state.identity_path,
                                            fixture.state.config_path)}
    await click(cdp, "#status-tab")
    if not await cdp.evaluate("document.getElementById('history-tools').open"):
        await click(cdp, "#history-tools > summary")

    async def repair():
        await upload(cdp, backup)
        await click(cdp, "#history-preview")
        await cdp.settle("document.getElementById('history-dialog').open")
        await click(cdp, "#history-confirm")
        await cdp.settle("!busy")
        assert await cdp.evaluate("document.getElementById('history-result').textContent.includes('History restored')")

    await repair()
    assert len(list(store.directory.glob("recovery-*.nxbak"))) == 3
    await upload(cdp, backup)
    await click(cdp, "#history-preview")
    await cdp.settle("!busy")
    assert await cdp.evaluate("document.getElementById('history-result').textContent.includes('capacity is full')")
    scenarios["full_archive_capacity_blocks_repair_without_rotation"] = True
    await click(cdp, "#archive-list")
    await cdp.settle("!busy")
    assert await cdp.evaluate("document.querySelectorAll('#archive-items button').length===3")

    async def export_first():
        selected = await cdp.evaluate("document.querySelector('#archive-items button').dataset.archiveId")
        await click(cdp, "#archive-items button")
        await cdp.settle("!busy&&!document.getElementById('archive-form').hidden")
        return selected

    async def preview():
        assert not await cdp.evaluate("document.getElementById('archive-saved').checked")
        await click(cdp, "#archive-saved")
        await click(cdp, "#archive-preview")
        await cdp.settle("document.getElementById('archive-dialog').open")
        assert await cdp.evaluate("document.activeElement.id==='archive-cancel'")

    selected = await export_first()
    path = store.directory / f"recovery-{selected}.nxbak"
    downloaded = downloads / f"nexus-evidence-{selected}.nxevidence"
    for _ in range(100):
        if downloaded.is_file():
            break
        await asyncio.sleep(.05)
    value = json.loads(downloaded.read_bytes())
    assert value["kind"] == "encrypted-preserved-evidence"
    assert value["content"].encode() == path.read_bytes()
    assert "export_token" not in value and "synthetic-private" not in downloaded.read_text()
    assert len(list(store.directory.glob("recovery-*.nxbak"))) == 3
    scenarios["actual_encrypted_evidence_download_never_removes_archive"] = True
    await preview()
    captures += await capture(cdp, output, "archive-removal-review")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.settle("!busy&&!document.getElementById('archive-dialog').open")
    assert path.exists()
    assert await cdp.evaluate("document.activeElement.id==='archive-list'")
    scenarios["explicit_archive_cancel_keeps_evidence_and_returns_focus"] = True

    selected = await export_first()
    path = store.directory / f"recovery-{selected}.nxbak"
    await preview()
    raw = path.read_bytes()
    path.rename(path.with_suffix(".synthetic-retained"))
    path.write_bytes(raw)
    await click(cdp, "#archive-confirm")
    await cdp.settle("!busy")
    assert await cdp.evaluate("document.getElementById('archive-result').textContent.includes('changed')")
    assert path.read_bytes() == raw
    scenarios["same_bytes_replacement_invalidates_deletion_preview"] = True

    await click(cdp, "#archive-list")
    await cdp.settle("!busy")
    selected = await export_first()
    await preview()
    main = store.path.read_bytes()
    others = {p: p.read_bytes() for p in store.directory.glob("recovery-*.nxbak")
              if p.name != f"recovery-{selected}.nxbak"}
    await click(cdp, "#archive-confirm")
    await cdp.settle("!busy")
    assert await cdp.evaluate("document.getElementById('archive-result').textContent.includes('Selected local archive removed')")
    assert await cdp.evaluate("document.getElementById('history-result').hidden")
    assert not (store.directory / f"recovery-{selected}.nxbak").exists()
    assert store.path.read_bytes() == main
    assert all(p.read_bytes() == raw for p, raw in others.items())
    captures += await capture(cdp, output, "archive-capacity-freed")
    scenarios["only_explicit_selected_local_archive_removed"] = True
    await repair()
    assert len(list(store.directory.glob("recovery-*.nxbak"))) == 3
    scenarios["guided_repair_resumes_after_explicit_capacity_recovery"] = True

    await click(cdp, "#archive-list")
    await cdp.settle("!busy")
    selected = await export_first()
    await preview()
    before = len([r for r in fixture.api_calls if r["path"] == "/api/history/archives/confirm"])
    fixture.lose_repair_response = True
    await click(cdp, "#archive-confirm")
    await cdp.settle("!busy")
    assert await cdp.evaluate("document.getElementById('archive-result').textContent.includes('not confirmed')")
    assert not (store.directory / f"recovery-{selected}.nxbak").exists()
    captures += await capture(cdp, output, "archive-removal-uncertain")
    await click(cdp, "#archive-list")
    await cdp.settle("!busy")
    after = len([r for r in fixture.api_calls if r["path"] == "/api/history/archives/confirm"])
    assert after == before + 1
    assert await cdp.evaluate("document.querySelectorAll('#archive-items button').length===2")
    scenarios["uncertain_archive_removal_refreshes_without_replay"] = True
    assert all(p.read_bytes() == raw for p, raw in protected.items())
    assert not fixture.runtime._started
    assert fixture.runtime.active_service_ids == frozenset({"browser-service"})
    assert not any(r["path"] == "/api/service-control/action" for r in fixture.api_calls)
    return scenarios, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(run(parser.parse_args(), fixture_class=RecoveryFixture, exercise_case=exercise)))
