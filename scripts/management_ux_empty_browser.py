"""Actual installed empty/unavailable snapshot distinction, no runtime adapter."""
import argparse
import asyncio
from pathlib import Path

from scripts.management_control_browser import Fixture, capture, click
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases


class EmptyFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        self.document["port_map"] = {}
        self.document["services"] = {}
        self.write_configuration()


async def exercise(cdp, fixture, output):
    results, captures = {}, []
    results["B01_S01_confirmed_empty_is_unconfigured"] = await cdp.evaluate("""document
      .getElementById('services').textContent.includes('No services configured')
      &&!document.getElementById('add-service').disabled""")
    captures += await capture(cdp, output, "ux-empty")
    fixture.fail_configuration = True
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    results["B01_S01_unavailable_is_not_empty"] = await cdp.evaluate("""document
      .getElementById('services').textContent.includes('Saved configuration unavailable')
      &&!document.getElementById('services').textContent.includes('No services configured')
      &&document.getElementById('add-service').disabled
      &&document.getElementById('status-services').textContent.indexOf('Available ·')===-1""")
    captures += await capture(cdp, output, "ux-config-unavailable-empty")
    results["B01_no_runtime_mutations"] = not fixture.actions()
    qualify_cases(results)
    return results, captures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(run(parser.parse_args(), fixture_class=EmptyFixture,
                         exercise_case=exercise)))
