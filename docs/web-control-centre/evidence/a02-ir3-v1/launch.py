"""Final artifact selection over unchanged original fixture/T6 and existing guard."""
import argparse
import asyncio
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import sys

OWN = Path(__file__).resolve().parent
ROOT = OWN.parent
sys.path.insert(0, str(ROOT))
import replay_v2 as original
from scripts import management_diagnostics_browser


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["accounts-t6", "editor-t6", "native-defaults", "focus-preservation"], required=True)
    args = p.parse_args()
    assert hashlib.sha256(Path(original.__file__).read_bytes()).hexdigest() == "d159d3a0914ee425fd9f6f731f436a3079ab9ea2a96fa647a9182642097a7bb3"
    path = ROOT / "candidate3-review-v1/t6.py"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "ac942d7dd131d3abfe06b3a58b7b75ae8ecbacc1ecc495a3ca8b514e1fca5036"
    spec = importlib.util.spec_from_file_location("frozen_independent_t6", path)
    t6 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t6)
    management_diagnostics_browser.TEMP = Path("G:/NexusQualification/a02ir6")
    original.ARGS = SimpleNamespace(arm="candidate", population=216 if args.mode == "editor-t6" else 72,
        case="accounts" if args.mode == "accounts-t6" else "tasks",
        installed=Path("G:/NexusQualification/workspace-economy-runtime-v2/candidate6-installed"),
        browser=Path("C:/Program Files/Google/Chrome/Application/chrome.exe"))

    async def exercise(cdp, fixture, output):
        try:
            if args.mode in {"accounts-t6", "editor-t6"}:
                result = await original.exercise(cdp, fixture, output)
                await t6.observe(cdp, fixture, output, original)
                return result
            from supplemental import observe
            return await observe(args.mode, cdp, fixture, output, original)
        except original.CriticalCounterexample:
            # Exactly current failing frame and state, before existing cleanup.
            shot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (output / "ACTUAL-FAILURE.png").write_bytes(base64.b64decode(shot["data"]))
            state = await cdp.evaluate(original.STATE)
            (output / "ACTUAL-FAILURE-state.json").write_text(state, encoding="utf-8")
            raise

    print(await original.run(original.ARGS, fixture_class=original.ReviewFixture, exercise_case=exercise))


if __name__ == "__main__":
    asyncio.run(main())
