"""Focused editor/library at genuine browser zoom; no save or runtime action.

Uses the unchanged reviewed zoom runner and its exact process/network guards.
Caller supplies a separately owned synthetic instance and immutable asset hash.
"""
import argparse
import asyncio
import base64
import hashlib
import json
from pathlib import Path
import re

from scripts import management_browser_zoom as zoom
from scripts.management_control_browser import click


def qualify_views(rows):
    if len(rows) != 4 or {(r.get("factor"), r.get("view")) for r in rows} != {
            (1, "editor"), (1, "library"), (2, "editor"), (2, "library")}:
        raise ValueError("Missing or duplicated focused-view population.")
    for row in rows:
        if type(row["factor"]) is not int:
            raise ValueError("Invalid zoom factor.")
        for field in ("task_visible", "other_task_hidden", "focus_inside_task",
                      "dirty_draft_preserved", "no_mutation_attempts"):
            if row.get(field) is not True:
                raise ValueError("Focused task evidence failed: " + field)
        layout = row.get("layout", {})
        controls = layout.get("controls")
        if (layout.get("pageOverflow") is not False or not isinstance(controls, list)
                or not controls or any(not isinstance(c.get("name"), str)
                    or not c["name"].strip() or c.get("target44") is not True for c in controls)):
            raise ValueError("Focused layout is not qualified.")
        if (not isinstance(row.get("screenshot_sha256"), str)
                or re.fullmatch(r"[a-f0-9]{64}", row["screenshot_sha256"]) is None):
            raise ValueError("Missing screenshot custody.")
    for view in ("editor", "library"):
        normal = next(r["metrics"] for r in rows if r["view"] == view and r["factor"] == 1)
        enlarged = next(r["metrics"] for r in rows if r["view"] == view and r["factor"] == 2)
        zoom.qualify_zoom(normal, enlarged, [])
    return True


SETUP = r"""(()=>{
 const visible=e=>{
   if(!e||!e.isConnected||!e.getClientRects().length)return false;
   for(let p=e;p;p=p.parentElement){
     if(p.hidden||p.inert||getComputedStyle(p).display==='none'
       ||getComputedStyle(p).visibility==='hidden')return false;
     if(p.tagName==='DETAILS'&&!p.open&&!p.querySelector('summary')?.contains(e))return false;
   }return true;
 };
 const value=()=>draft?JSON.stringify({id:document.getElementById('service-id').value,
   port:document.getElementById('port').value,members:[...draft.selected].sort(),
   revision:draft.revision,dirty:draft.dirty}):null;
 window.__workspaceZoom={visible,value,mutations:[]};
 const original=window.fetch;
 window.fetch=(url,options={})=>{
   const method=(options.method||'GET').toUpperCase();
   if(!['GET','HEAD'].includes(method))
     window.__workspaceZoom.mutations.push({method,path:new URL(url,location.href).pathname});
   return original(url,options);
 };
})()"""


async def verify_asset(cdp, expected):
    observed = await cdp.evaluate("""(async()=>{
      const r=await fetch('/app.js');if(!r.ok)throw Error('Asset unavailable');
      const d=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
      return [...new Uint8Array(d)].map(n=>n.toString(16).padStart(2,'0')).join('');
    })()""")
    if observed != expected:
        raise ValueError("Wrong installed asset at focused navigation boundary.")


async def exercise(cdp, args, rows):
    metrics = await cdp.evaluate(zoom.METRICS)
    factor = metrics["devicePixelRatio"]
    if type(factor) not in (int, float) or factor not in (1, 2):
        raise ValueError("Unexpected actual zoom pixel ratio.")
    factor = int(factor)
    await cdp.evaluate(SETUP)
    await cdp.evaluate("(async()=>{window.__workspaceZoom.config=JSON.stringify(await api('/api/configuration'))})()")
    await click(cdp, "#add-service")
    await cdp.settle("!document.getElementById('editor').hidden&&!busy")
    await cdp.evaluate("""(()=>{
      const member=[...document.querySelectorAll('input[data-selection-key]')]
        .find(e=>!e.disabled&&window.__workspaceZoom.visible(e));
      if(!member)throw Error('No actual eligible synthetic member');
      if(!member.checked)member.click();
      const port=document.getElementById('port');port.value='19125';
      port.dispatchEvent(new Event('input',{bubbles:true}));
      if(!draft?.dirty)throw Error('Expected dirty draft');
      window.__workspaceZoom.original=window.__workspaceZoom.value();
    })()""")
    for view in ("editor", "library"):
        if view == "library":
            await click(cdp, "#editor-import")
            await cdp.settle("document.getElementById('import-region')===document.activeElement")
        facts = await cdp.evaluate(f"""(()=>{{
          const h=window.__workspaceZoom,task=document.getElementById(
            {json.dumps("editor" if view == "editor" else "library")});
          return {{task_visible:h.visible(task),
            other_task_hidden:!h.visible(document.getElementById(
              {json.dumps("library" if view == "editor" else "editor")})),
            focus_inside_task:!!task?.contains(document.activeElement)&&h.visible(document.activeElement),
            dirty_draft_preserved:h.value()===h.original&&draft?.dirty===true,
            no_mutation_attempts:h.mutations.length===0}};
        }})()""")
        layout = json.loads(await cdp.evaluate(zoom.LAYOUT))
        image = base64.b64decode((await cdp.call("Page.captureScreenshot", format="png"))["data"])
        name = f"{factor}00-percent-focused-{view}.png"
        (args.stage / name).write_bytes(image)
        rows.append(dict(factor=factor, view=view, metrics=await cdp.evaluate(zoom.METRICS),
                         layout=layout, screenshot=name,
                         screenshot_sha256=hashlib.sha256(image).hexdigest(), **facts))
    await click(cdp, "#return-to-selection")
    await cdp.settle("document.activeElement===document.getElementById('endpoint-search')")
    if not await cdp.evaluate("window.__workspaceZoom.value()===window.__workspaceZoom.original"):
        raise ValueError("Library return lost the draft.")
    await cdp.evaluate("""window.__zoomConfirm=window.confirm;window.__zoomConfirmCount=0;
      window.confirm=()=>{window.__zoomConfirmCount++;return true}""")
    try:
        await click(cdp, "#cancel-edit")
    finally:
        await cdp.evaluate("window.confirm=window.__zoomConfirm")
    if not await cdp.evaluate("""(async()=>window.__zoomConfirmCount===1&&draft===null
      &&window.__workspaceZoom.visible(document.getElementById('services'))
      &&document.activeElement===document.getElementById('add-service')
      &&window.__workspaceZoom.mutations.length===0
      &&JSON.stringify(await api('/api/configuration'))===window.__workspaceZoom.config)()"""):
        raise ValueError("Discard/return changed configuration, lost origin or requested a mutation.")


async def run(args):
    if args.stage.exists():
        raise FileExistsError("Use a new owned evidence stage.")
    original = zoom.RecordedCDP
    rows, owned = [], False

    class FocusedCDP(original):
        def __init__(self, *values):
            nonlocal owned
            super().__init__(*values)
            owned, self.pending = True, True

        async def evaluate(self, expression):
            if expression == zoom.METRICS and self.pending:
                self.pending = False
                await verify_asset(self, args.app_js_sha256)
                await exercise(self, args, rows)
                await verify_asset(self, args.app_js_sha256)
            return await super().evaluate(expression)

    zoom.RecordedCDP = FocusedCDP
    report = {"outcome": "RUNNING"}
    try:
        report = await zoom.run(args)
        qualify_views(rows)
        if report["app_js_sha256"] != args.app_js_sha256:
            raise ValueError("Wrong installed asset after focused navigation.")
        report["focused_views_qualified"] = True
        return report
    except Exception as error:
        original_report = args.stage / "report.json"
        if owned and original_report.is_file():
            report = json.loads(original_report.read_text(encoding="utf-8"))
        report.update(outcome="FAIL", focused_failure_type=type(error).__name__)
        raise
    finally:
        zoom.RecordedCDP = original
        report.update(focused_views=rows, scope="Actual synthetic focused editor/library plus real zoom; no save/VPN")
        report.setdefault("focused_views_qualified", False)
        if owned and args.stage.is_dir():
            for name in ("report.json", "workspace-report.json"):
                (args.stage / name).write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--token-file", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--app-js-sha256", required=True)
    asyncio.run(run(parser.parse_args()))
