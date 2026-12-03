"""Stage04 visible disclosure setup; reuse unchanged HTTP and browser guards."""
import argparse
import asyncio
import json
from pathlib import Path

from scripts import management_container_ui_browser as parent
from scripts.management_control_browser import click


def key_selector(key):
    return "[data-selection-key=" + json.dumps(key) + "]"


async def signature(cdp):
    return await cdp.evaluate("""JSON.stringify({base:draft.base,
      revision:draft.revision,target:draft.service?.service_id||null,
      id:document.getElementById('service-id').value,
      port:document.getElementById('port').value,
      members:[...draft.selected].sort(),dirty:draft.dirty})""")


async def expand(cdp, region):
    before = await signature(cdp)
    selector = key_selector("expand:" + region)
    opened = await cdp.evaluate(
        f"document.querySelector({json.dumps(selector)})?.getAttribute('aria-expanded')")
    if opened == "false":
        await click(cdp, selector)
    if not await cdp.evaluate(
            f"document.querySelector({json.dumps(selector)})?.getAttribute('aria-expanded')==='true'"):
        raise AssertionError("Group is not visibly expanded.")
    if await signature(cdp) != before:
        raise AssertionError("Disclosure changed draft values.")
    if await cdp.evaluate("window.__serviceMutations.length") != 0:
        raise AssertionError("Disclosure requested a mutation.")


async def exercise(cdp):
    await click(cdp, "#add-service")
    await cdp.settle("!!draft&&!document.getElementById('editor').hidden")
    groups = await cdp.evaluate("""(async()=>{
      const valid=(await api('/api/inventory')).endpoints.filter(e=>e.status==='static_valid');
      const regions=[...new Set(valid.map(e=>e.region))];
      if(regions.length<2)throw Error('Two synthetic locations required');
      return {regions:regions.slice(0,2),
        a:valid.filter(e=>e.region===regions[0]).map(e=>e.endpoint_id),
        b:valid.find(e=>e.region===regions[1]).endpoint_id};
    })()""")
    await expand(cdp, groups["regions"][0])
    await click(cdp, key_selector("region:" + groups["regions"][0]))
    for endpoint in groups["a"][1:]:
        await click(cdp, key_selector("endpoint:" + endpoint))
    await expand(cdp, groups["regions"][1])
    await click(cdp, key_selector("endpoint:" + groups["b"]))
    expected = sorted([groups["a"][0], groups["b"]])
    await cdp.evaluate(f"""(()=>{{
      if(JSON.stringify([...draft.selected].sort())!==JSON.stringify({json.dumps(expected)}))
        throw Error('Wrong exact mixed selection');
      const search=document.getElementById('endpoint-search');
      search.focus();search.value={json.dumps(groups["b"])};
      search.dispatchEvent(new Event('input',{{bubbles:true}}));
      if(document.querySelector({json.dumps(key_selector("endpoint:" + groups["a"][0]))}))
        throw Error('Search-hidden member unexpectedly exposed');
      window.__nexusProbe={{id:document.getElementById('service-id').value,
        members:{json.dumps(expected)}}};
    }})()""")
    await click(cdp, "#service-form details > summary")
    if not await cdp.evaluate("""(()=>{
      const review=document.getElementById('selection-review');
      return review.getClientRects().length>0&&window.__nexusProbe.members.every(
        id=>[...review.children].some(e=>e.getClientRects().length&&e.textContent.includes(id)));
    })()"""):
        raise AssertionError("Exact selection is not visibly reviewable.")
    await click(cdp, "#save")
    await cdp.settle("!busy&&draft===null&&snapshot.services.some(s=>s.service_id===window.__nexusProbe.id)")
    saved = await cdp.evaluate("""(()=>{
      const p=window.__nexusProbe,s=snapshot.services.find(s=>s.service_id===p.id);
      if(s.desired_revision!==1||JSON.stringify([...s.endpoint_ids].sort())!==JSON.stringify(p.members))
        throw Error('Saved membership mismatch');
      p.created_revision=s.desired_revision;
      return {id:p.id,port:s.port,used:[...snapshot.services.map(s=>s.port),Number(location.port)]};
    })()""")
    await click(cdp, "button[data-service-id=" + json.dumps(saved["id"]) + "]")
    port = saved["port"] + 1
    while port in saved["used"]:
        port += 1
    if port > 65535:
        raise AssertionError("No synthetic edit port.")
    await cdp.evaluate(f"""(()=>{{
      window.__nexusProbe.port={port};const p=document.getElementById('port');
      p.focus();p.value={port};p.dispatchEvent(new Event('input',{{bubbles:true}}));
    }})()""")
    await click(cdp, "#save")
    await cdp.settle("!busy&&draft===null&&snapshot.services.some(s=>s.service_id===window.__nexusProbe.id&&s.port===window.__nexusProbe.port)")
    return await cdp.evaluate("""(async()=>{
      const p=window.__nexusProbe,v=await api('/api/configuration');
      const s=v.services.find(s=>s.service_id===p.id);
      if(v.runtime_applied!==false||s.desired_revision!==2||
        JSON.stringify([...s.endpoint_ids].sort())!==JSON.stringify(p.members))
        throw Error('Edited desired intent mismatch');
      return {service_id:p.id,selected_members:p.members,port:s.port,
        created_revision:p.created_revision,edited_revision:s.desired_revision,
        runtime_applied:false,hidden_search_membership_preserved:true,
        scope:'Actual visible disclosure and DOM controls; not pointer UX'};
    })()""")


async def run(args):
    original = parent.exercise_editor
    parent.exercise_editor = exercise
    try:
        return await parent.run(args)
    finally:
        parent.exercise_editor = original


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--token-file", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--app-js-sha256", required=True)
    asyncio.run(run(parser.parse_args()))
