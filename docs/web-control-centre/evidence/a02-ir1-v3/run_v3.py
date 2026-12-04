"""Configure the existing harness TEMP to a short owned G: sidecar."""
import asyncio
from pathlib import Path
import replay_v2
from scripts import management_diagnostics_browser

management_diagnostics_browser.TEMP = Path("G:/NexusQualification/wi-a02-v3")

if __name__ == "__main__":
    asyncio.run(replay_v2.main())
