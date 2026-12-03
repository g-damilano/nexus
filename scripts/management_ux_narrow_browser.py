"""Bounded real installed 320px/long-label rendering, not zoom or full Q02."""
import argparse
import asyncio
import json
from pathlib import Path

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, click
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases


class NarrowFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        self.service_id = "service-with-a-long-label-" + "endpoint-" * 4
        self.document["services"]["19080"]["service_id"] = self.service_id
        self.write_configuration()


async def exercise(cdp, fixture, output):
    results, captures = {}, []
    original = controls.VIEWPORTS
    controls.VIEWPORTS = ((320, 800),)
    try:
        captures += await controls.capture(cdp, output, "narrow-long-service")
        results["actual_320_viewport_without_page_overflow"] = await cdp.evaluate(
            "innerWidth===320 && document.documentElement.scrollWidth<=innerWidth")
        results["long_identity_kept_as_exact_text"] = await cdp.evaluate(
            "document.getElementById('services').textContent.includes(" +
            json.dumps(fixture.service_id) + ")")
        await click(cdp, f'button[data-service-id="{fixture.service_id}"]')
        captures += await controls.capture(cdp, output, "narrow-long-service-editor")
        results["exact_prefilled_draft_no_overflow"] = await cdp.evaluate(
            "draft.selected.size===1 && draft.selected.has('east:alpha')"
            " && document.documentElement.scrollWidth<=innerWidth")
        results["no_runtime_mutation"] = not fixture.actions()
        (output / "narrow-counterexamples.json").write_text(json.dumps({
            "results": results, "service_id": fixture.service_id,
            "runtime_requests": fixture.requests,
            "scope": "Actual installed 320px viewport and long stable ID; no CSS change, zoom, human or full Q02 claim"
        }, indent=2), encoding="utf-8")
        qualify_cases(results)
        return results, captures
    finally:
        controls.VIEWPORTS = original


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(run(parser.parse_args(), fixture_class=NarrowFixture,
                         exercise_case=exercise)))
