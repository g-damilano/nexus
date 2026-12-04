"""A02 view-only genuine zoom using the existing exact profile/metric oracle."""
import argparse
import asyncio
import base64
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from scripts import management_browser_zoom as zoom
from scripts.management_control_browser import SafetyGuard, installed_path
from scripts.management_ux_oracles import qualify_cases
from scripts import workspace_economy_browser as tasks


async def views(cdp, fixture, stage, rows):
    metrics = await cdp.evaluate(zoom.METRICS)
    factor = metrics["devicePixelRatio"]
    assert factor in (1, 2)
    factor = int(factor)
    await tasks.setup_trace(cdp)
    await tasks.key(cdp, 'button[data-service-id="browser-service"]')
    await tasks.fill(cdp, "port", "19095")
    await cdp.evaluate("window.__zoomDraft=draft;window.__zoomBase=draft.base")
    region = fixture.members[0].split(":")[0]
    await tasks.key(cdp, f'button[data-selection-key="expand:{region}"]')
    last = [m for m in fixture.members if m.startswith(region + ":")][-1]
    await cdp.evaluate(f"""(()=>{{const e=document.querySelector('input[data-selection-key="endpoint:{last}"]');
      e.scrollIntoView({{block:'center'}});e.focus();}})()""")

    async def sample(view):
        critical = json.loads(await cdp.evaluate("""JSON.stringify((()=>{
          const e=document.activeElement,r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
          return {same_draft_base:draft===window.__zoomDraft&&draft.base===window.__zoomBase,
            exact_members:JSON.stringify([...draft.selected].sort())===""" + json.dumps(json.dumps(sorted(fixture.members[:2]), separators=(",", ":"))) + """,
            dirty_port:draft.dirty&&draft.values.port==='19095',
            focus_visible_not_occluded:e.checkVisibility()&&r.top>=0&&r.bottom<=innerHeight&&(hit===e||e.contains(hit)),
            no_HTTP_mutation_or_event_poll:window.__economyCalls.every(r=>r.method==='GET'&&!r.path.startsWith('/api/events'))};
        })())"""))
        layout = json.loads(await cdp.evaluate(zoom.LAYOUT))
        critical["names_44px_no_overflow"] = not layout["pageOverflow"] and all(
            c["target44"] and bool(c["name"]) for c in layout["controls"])
        qualify_cases(critical)
        image = await cdp.call("Page.captureScreenshot", format="png")
        (stage / f"{factor}00-{view}.png").write_bytes(base64.b64decode(image["data"]))
        rows.append({"factor":factor,"view":view,"metrics":await cdp.evaluate(zoom.METRICS),
                     "critical":critical,"economy":await tasks.economy(cdp)})

    await sample("editor")
    await tasks.fill(cdp, "endpoint-search", fixture.target)
    await tasks.key(cdp, f'button[data-selection-key="endpoint-account:{fixture.target}"]')
    await tasks.key(cdp, "#account-use-context")
    await sample("accounts")
    await tasks.key(cdp, "#library-close")
    assert await cdp.evaluate("draft===window.__zoomDraft&&draft.base===window.__zoomBase&&draft.values.port==='19095'")
    assert not fixture.adapter.calls and not fixture.requests


async def main(args):
    candidate = installed_path(args.installed)
    assert not any(n == "nexus" or n.startswith("nexus.") for n in sys.modules)
    sys.path.insert(0, str(candidate))
    for name in tuple(os.environ):
        if name.startswith("NEXUS_") or name == "VPN_LIBRARY_PATH":
            del os.environ[name]
    approved = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"
    directory = Path(tempfile.mkdtemp(prefix="workspace-economy-zoom-", dir=approved))
    previous = Path.cwd()
    os.chdir(directory)
    os.environ.update(NEXUS_LOG_DIR=str(directory/"private-logs"), NEXUS_LOG_LEVEL="CRITICAL",
        VPN_LIBRARY_PATH=str(directory/"state/profiles"), NEXUS_REGIONS_DIR=str(directory/"state/profiles"),
        NEXUS_DNS_STATE=str(directory/"dns-unused.json"))
    guard, rows = SafetyGuard(), []
    sys.addaudithook(guard)
    fixture = tasks.EconomyFixture(directory/"state")
    original = zoom.RecordedCDP
    class ViewCDP(original):
        def __init__(self, *values):
            super().__init__(*values)
            self.pending = True
        async def evaluate(self, expression):
            if expression == zoom.METRICS and self.pending:
                self.pending = False
                await views(self, fixture, directory, rows)
            return await super().evaluate(expression)
    try:
        async with fixture.server(guard):
            # Reuse one identical guard object: no broadened allowlist or new
            # permission. The zoom runner registers its own exact browser/ports.
            with patch.object(zoom, "SafetyGuard", return_value=guard), patch.object(zoom, "RecordedCDP", ViewCDP):
                result = await zoom.run(SimpleNamespace(url=fixture.base,token_file=fixture.state.token_path,
                    browser=args.browser,stage=directory/"actual-zoom"))
            assert len(rows) == 4 and {(r["factor"],r["view"]) for r in rows} == {
                (1,"editor"),(1,"accounts"),(2,"editor"),(2,"accounts")}
            zoom.qualify_zoom(next(r["metrics"] for r in rows if r["factor"]==1),
                              next(r["metrics"] for r in rows if r["factor"]==2),result["methods"])
            (directory/"economy-zoom.json").write_text(json.dumps({"scope":"Actual100/200% view-only; no resize substitute",
                "rows":rows,"genuine_zoom":True,"guard_events":guard.events,"no_runtime":not fixture.adapter.calls},indent=2),encoding="utf-8")
        return directory
    finally:
        (directory/"retained-zoom-rows.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
        guard.enabled = False
        os.chdir(previous)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--installed",type=Path,required=True)
    parser.add_argument("--browser",type=Path,required=True)
    print(asyncio.run(main(parser.parse_args())))
