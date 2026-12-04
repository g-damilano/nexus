"""Artifact/import/TEMP-only adapter over unchanged independent original tasks."""
import argparse
import asyncio
import base64
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent


def load(name, path, expected):
    assert sha256(path.read_bytes()).hexdigest() == expected
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def main(args):
    # Regular package prevents the original historical SOURCE path from choosing
    # held-owner modules; all five bridge files are exact pre-existing helpers.
    sys.path.insert(0, str(ROOT / "bridge"))
    import scripts.management_control_browser as controls
    import scripts.management_diagnostics_browser as diagnostics
    import scripts.workspace_economy_browser as native
    assert Path(controls.__file__).resolve().is_relative_to(ROOT / "bridge")
    assert Path(native.__file__).resolve().is_relative_to(ROOT / "bridge")
    original = load("combined_original_a02_replay", ROOT / "original/replay_v2.py",
        "d159d3a0914ee425fd9f6f731f436a3079ab9ea2a96fa647a9182642097a7bb3")
    historical = Path(original.SOURCE).resolve()
    sys.path[:] = [p for p in sys.path if Path(p).resolve() != historical]
    original.SOURCE = ROOT / "source"
    t6 = load("combined_original_a02_t6", ROOT / "original/t6.py",
        "ac942d7dd131d3abfe06b3a58b7b75ae8ecbacc1ecc495a3ca8b514e1fca5036")
    diagnostics.TEMP = args.state.resolve()
    assert diagnostics.TEMP.drive.upper() == "G:" and diagnostics.TEMP.is_dir()
    original.ARGS = SimpleNamespace(arm="candidate", population=216 if args.mode == "editor" else 72,
        case="tasks" if args.mode == "editor" else "accounts", installed=ROOT / "installed",
        browser=Path("C:/Program Files/Google/Chrome/Application/chrome.exe"))

    async def exercise(cdp, fixture, output):
        try:
            result = await original.exercise(cdp, fixture, output)
            await t6.observe(cdp, fixture, output, original)
            import nexus
            import nexus.management.server as server
            assert Path(nexus.__file__).resolve().is_relative_to(ROOT / "installed")
            assert Path(server.__file__).resolve().is_relative_to(ROOT / "installed")
            (output / "combined-import-binding.json").write_text(json.dumps({
                "product_source":"a64f9226a2b260432a74c8158fe86d31c8fdd4bd",
                "Nexus_imports_in_combined_installed_target":True,
                "helper_binding":"Exact existing bridge modules; no held owner package dependency",
                "mode":args.mode,"qualification":"Single-agent combined installed, not independent acceptance"
            },indent=2),encoding="utf-8")
            return result
        except original.CriticalCounterexample:
            shot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (output / "ACTUAL-FAILURE.png").write_bytes(base64.b64decode(shot["data"]))
            (output / "ACTUAL-FAILURE-state-private.json").write_text(
                await cdp.evaluate(original.STATE),encoding="utf-8")
            raise

    print(await original.run(original.ARGS, fixture_class=original.ReviewFixture, exercise_case=exercise))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("editor","accounts"), required=True)
    parser.add_argument("--state", type=Path, required=True)
    asyncio.run(main(parser.parse_args()))
