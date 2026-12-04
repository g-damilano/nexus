"""Artifact/TEMP launcher around the hash-pinned original fixture/exercise."""
import argparse
import asyncio
import base64
import hashlib
from pathlib import Path
from types import SimpleNamespace
import sys

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN.parent))
import replay_v2 as original
from scripts import management_diagnostics_browser


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--population", type=int, choices=[72, 216], required=True)
    parser.add_argument("--case", choices=["tasks", "accounts"], required=True)
    parser.add_argument("--t6", action="store_true")
    args = parser.parse_args()
    assert hashlib.sha256(Path(original.__file__).read_bytes()).hexdigest() == "d159d3a0914ee425fd9f6f731f436a3079ab9ea2a96fa647a9182642097a7bb3"
    management_diagnostics_browser.TEMP = Path("G:/NexusQualification/a02ir3")
    original.ARGS = SimpleNamespace(arm="candidate", population=args.population, case=args.case,
        installed=Path("G:/NexusQualification/workspace-economy-runtime-v2/candidate3-installed"),
        browser=Path("C:/Program Files/Google/Chrome/Application/chrome.exe"))

    async def exercise(cdp, fixture, output):
        try:
            result = await original.exercise(cdp, fixture, output)
            if args.t6:
                from t6 import observe
                await observe(cdp, fixture, output, original)
            return result
        except original.CriticalCounterexample:
            # Actual current failure frame, not an earlier screenshot or re-execution.
            shot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            (output / "ACTUAL-FAILURE.png").write_bytes(base64.b64decode(shot["data"]))
            raise

    print(await original.run(original.ARGS, fixture_class=original.ReviewFixture, exercise_case=exercise))


if __name__ == "__main__":
    asyncio.run(main())
