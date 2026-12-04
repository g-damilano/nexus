"""Small A02 NO_CHANGE/paired tasks, actual installed HTTP/Chrome, synthetic only."""
import argparse
import asyncio
import base64
from contextlib import asynccontextmanager
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from scripts import management_control_browser as controls
from scripts.management_control_browser import Fixture, installed_path
from scripts.management_diagnostics_browser import run
from scripts.management_ux_oracles import qualify_cases

CASE = "port72"
BASELINE = True


class EconomyFixture(Fixture):
    def __init__(self, directory):
        super().__init__(directory)
        (self.state.profiles_path / "east/alpha.ovpn").unlink()
        self.population = 216 if CASE == "select216" else 72
        self.members = []
        regions = ("DE-Frankfurt", "NL-Amsterdam", "UK-London")
        profile = "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC\n</ca>\n"
        for i in range(self.population):
            region, name = regions[i % 3], f"server-{i:03}" + ("-long-identity" if i % 11 == 0 else "")
            folder = self.state.profiles_path / region
            folder.mkdir(exist_ok=True)
            endpoint = region + ":" + name
            managed = i == self.population - 1
            (folder / (name + ".ovpn")).write_text(profile + ("auth-user-pass\n" if managed else ""), encoding="utf-8")
            self.members.append(endpoint)
        self.target = self.members[-1]
        self.document = {"host": "127.0.0.1", "port_map": {"19080": "*"},
            "services": {"19080": {"service_id": "browser-service", "desired_revision": 1,
                                  "endpoint_ids": self.members[:2]}},
            "economy_unrelated": "SYNTHETIC-PRESERVE"}
        self.write_configuration()


async def key(cdp, selector, *, checkbox=False):
    await cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
      if(!e||e.disabled||!e.checkVisibility())throw Error('Native task target unavailable');
      e.scrollIntoView({{block:'center'}});e.focus();}})()""")
    await cdp.settle("document.activeElement===document.querySelector(" + json.dumps(selector) + ")")
    await cdp.evaluate("window.__economyKeys.push(" + json.dumps(selector) + ")")
    value, code, number, text = (" ", "Space", 32, " ") if checkbox else ("Enter", "Enter", 13, "\r")
    await cdp.call("Input.dispatchKeyEvent", type="keyDown", key=value, code=code,
                   windowsVirtualKeyCode=number, text=text)
    await cdp.call("Input.dispatchKeyEvent", type="keyUp", key=value, code=code, windowsVirtualKeyCode=number)
    await cdp.settle("!busy")


async def fill(cdp, identity, value):
    await cdp.evaluate(f"""(()=>{{const e=document.getElementById({json.dumps(identity)});
      e.focus();e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()""")


async def setup_trace(cdp):
    await cdp.evaluate("""window.__economyKeys=[];window.__economyCalls=[];window.__economyFetch=window.fetch;
      window.fetch=async(path,options={})=>{
        const row={path,method:options.method||'GET'};window.__economyCalls.push(row);
        if(path==='/api/services'&&row.method!=='GET'){
          const b=JSON.parse(options.body),e=window.__economyExpected;
          row.exact_members=JSON.stringify([...b.endpoint_ids].sort())===JSON.stringify([...e.members].sort());
          row.CAS=b.expected_revision===e.revision;
          row.incarnation=b.expected_incarnation===e.incarnation;
          row.protocol=options.headers['X-Nexus-Configuration-Protocol']==='incarnation-v1';
        }
        const response=await window.__economyFetch(path,options);row.status=response.status;
        if(path==='/api/services'&&row.method!=='GET')row.desired_only=(await response.clone().json()).runtime_applied===false;
        return response;
      };""")


async def expected(cdp):
    await cdp.evaluate("""window.__economyExpected={members:[...draft.selected],revision:draft.revision,
      incarnation:draft.service?draft.base.incarnation:null};""")


async def economy(cdp):
    return json.loads(await cdp.evaluate("""JSON.stringify((()=>{
      const visible=e=>!!e&&e.checkVisibility();
      const within=e=>{if(!visible(e))return false;const r=e.getBoundingClientRect();
        if(r.top<0||r.bottom>innerHeight)return false;
        const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
        return e===hit||e.contains(hit);};
      const counts=[...document.querySelectorAll('#endpoints p')].filter(visible).map(e=>e.textContent).join(' ');
      const scope=document.getElementById('selection-help');
      return {no_inactive_search_counts:!document.getElementById('endpoint-search').value&& !/search match/.test(counts),
        no_zero_problem_counts:! /0 selected requiring review/.test(counts),
        one_optional_scope:!!scope?.closest('details')&&visible(scope.closest('details').querySelector('summary')),
        review_save_access:[...document.querySelectorAll('#editor button,#editor a')].some(e=>/Review.*save|Save configuration/i.test(e.textContent)&&within(e)),
        selected_count_visible:within(document.getElementById('selected-count')),
        visible_count_characters:counts.length,viewport:{width:innerWidth,height:innerHeight},
        active_target:document.activeElement.id||document.activeElement.dataset.selectionKey||null};
    })())"""))


async def exercise(cdp, fixture, output):
    critical, economics, measures, captures = {}, {}, {}, []
    stage_layouts = []
    async def served():
        hashes = json.loads(await cdp.evaluate("""(async()=>JSON.stringify(Object.fromEntries(
          await Promise.all(['/','/app.js','/style.css','/components.css','/tokens.css','/icons.svg','/nexus-mark.svg'].map(async path=>{
            const r=await fetch(path,{credentials:'omit'});if(!r.ok)throw Error('Asset fetch failed');
            const digest=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
            return [path,[...new Uint8Array(digest)].map(b=>b.toString(16).padStart(2,'0')).join('')];
          })))) )()"""))
        installed = {"/" if p.name == "index.html" else "/" + p.name:sha256(p.read_bytes()).hexdigest()
                     for p in (args_installed / "nexus/management/static").iterdir() if p.is_file()}
        assert hashes == installed and len(hashes) == 7
        return hashes
    before_assets = await served()
    await setup_trace(cdp)
    async def capture(stage):
        image = await cdp.call("Page.captureScreenshot", format="png")
        (output / f"{case}-{stage}.png").write_bytes(base64.b64decode(image["data"]))
        sample = json.loads(await cdp.evaluate("""JSON.stringify((()=>{
          const rect=e=>{if(!e)return null;const r=e.getBoundingClientRect();
            return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,width:r.width,height:r.height};};
          return {scroll:{x:scrollX,y:scrollY},viewport:{width:innerWidth,height:innerHeight},
            focus:document.activeElement.id||document.activeElement.dataset.selectionKey||document.activeElement.tagName,
            focus_rect:rect(document.activeElement),save_rect:rect(document.getElementById('save')),
            selected_count_rect:rect(document.getElementById('selected-count')),
            inventory_scroll:{top:document.getElementById('endpoints').scrollTop,
              height:document.getElementById('endpoints').clientHeight,total:document.getElementById('endpoints').scrollHeight},
            native_activations:[...window.__economyKeys]};
        })())"""))
        (output / f"{case}-{stage}-geometry.json").write_text(json.dumps(sample,indent=2),encoding="utf-8")
        stage_layouts.append(json.loads(await cdp.evaluate(controls.LAYOUT)))
    async def review_link():
        if not await cdp.evaluate("!!document.querySelector('a[href=\"#editor-review\"]')"):
            return {"present":False,"tested":False}
        before = await cdp.evaluate("window.__economyCalls.filter(r=>r.method!=='GET').length")
        await cdp.evaluate("window.__economyReviewDraft=draft;window.__economyReviewBase=draft.base")
        await key(cdp, 'a[href="#editor-review"]')
        proof = await cdp.evaluate("""document.activeElement.id==='editor-review'
          &&draft===window.__economyReviewDraft&&draft.base===window.__economyReviewBase
          &&document.getElementById('save-review').getBoundingClientRect().top>=0
          &&document.getElementById('save-review').getBoundingClientRect().bottom<=innerHeight""")
        assert proof is True and await cdp.evaluate("window.__economyCalls.filter(r=>r.method!=='GET').length") == before
        await capture("native-review-link")
        return {"present":True,"tested":True,"exact_draft_base_no_write_focus_review":True}
    async def check(name, expression):
        critical[name] = await cdp.evaluate(expression) is True
    async def same_members(values):
        actual = json.loads(await cdp.evaluate("JSON.stringify([...draft.selected].sort())"))
        return actual == sorted(values)
    case = CASE
    if case == "select216":
        await cdp.call("Emulation.setDeviceMetricsOverride", width=320, height=800, deviceScaleFactor=1, mobile=False)
    else:
        await cdp.call("Emulation.setDeviceMetricsOverride", width=1440, height=900, deviceScaleFactor=1, mobile=False)
    await key(cdp, "#add-service" if case.startswith("select") else 'button[data-service-id="browser-service"]')
    await check("editor_visible_unrelated_tasks_hidden", """document.getElementById('editor').checkVisibility()
      &&!document.getElementById('library').checkVisibility()&&!document.getElementById('advanced-panel').checkVisibility()""")
    await check("immutable_original_base", "Object.isFrozen(draft.base)")
    await cdp.evaluate("""window.__economyDraft=draft;window.__economyBase=draft.base;
      window.__economyOriginal=JSON.stringify({values:draft.values,selected:[...draft.selected].sort(),revision:draft.revision});""")
    phase = case
    navigation = {"present":False,"tested":False}
    try:
        if case == "port72":
            critical["initial_members_exact"] = await same_members(fixture.members[:2])
            await check("existing_identity_readonly", "document.getElementById('service-id').readOnly===true")
            await fill(cdp, "port", "19091")
            await cdp.evaluate("document.getElementById('port').scrollIntoView({block:'center'})")
            measures = await economy(cdp)
            await capture("port-edited")
            economics = {k: measures[k] for k in ("no_inactive_search_counts", "no_zero_problem_counts", "one_optional_scope", "review_save_access")}
            await expected(cdp)
            await key(cdp, "#save")
            await cdp.settle("draft===null&&!busy")
            saved = json.loads(fixture.state.config_path.read_bytes())
            target = saved["services"]["19091"]
            critical["actual_saved_exact_port_identity_members"] = (
                target["service_id"] == "browser-service" and target["endpoint_ids"] == fixture.members[:2]
                and target["desired_revision"] == 2 and "19080" not in saved["services"])
            await check("save_returns_exact_origin_focus", "document.activeElement.dataset.serviceId==='browser-service'")
        elif case.startswith("select"):
            region = fixture.members[0].split(":")[0]
            group = [member for member in fixture.members if member.startswith(region + ":")]
            await fill(cdp, "endpoint-search", fixture.members[0])
            await key(cdp, f'input[data-selection-key="region:{region}"]', checkbox=True)
            critical["searched_location_selects_entire_hidden_scope"] = await same_members(group)
            await fill(cdp, "endpoint-search", "")
            await key(cdp, f'button[data-selection-key="expand:{region}"]')
            await key(cdp, f'input[data-selection-key="endpoint:{group[1]}"]', checkbox=True)
            await check("partial_group_is_native_indeterminate", f"document.querySelector('input[data-selection-key=\"region:{region}\"]').indeterminate===true")
            other = fixture.members[1]
            await fill(cdp, "endpoint-search", other)
            await key(cdp, f'input[data-selection-key="endpoint:{other}"]', checkbox=True)
            selected = [member for member in group if member != group[1]] + [other]
            await fill(cdp, "endpoint-search", "")
            critical["mixed_exact_subset_no_search_widening"] = await same_members(selected)
            # Own file only: real fresh inventory must retain selected blocked ID.
            path = fixture.state.profiles_path / region / (group[0].split(":")[1] + ".ovpn")
            original_profile = path.read_bytes()
            path.write_bytes(original_profile + b"up /synthetic/never-run\n")
            await key(cdp, "#refresh")
            critical["selected_blocked_retained"] = await same_members(selected)
            await check("fresh_blocked_problem_visible_and_save_blocked", """!document.getElementById('selection-problems').hidden
              &&document.getElementById('save').disabled&&document.getElementById('selection-problem-list').children.length===1""")
            path.write_bytes(original_profile)
            await key(cdp, "#refresh")
            critical["restore_never_substitutes_members"] = await same_members(selected)
            # Last native member in the expanded location, not a scripted scroll
            # to the Save footer; this is the decision/action-access measurement.
            await cdp.evaluate(f"""(()=>{{const e=document.querySelector('input[data-selection-key="endpoint:{group[-1]}"]');
              e.scrollIntoView({{block:'center'}});e.focus();}})()""")
            measures = await economy(cdp)
            await capture("selection-complete")
            economics = {k: measures[k] for k in ("no_inactive_search_counts", "no_zero_problem_counts", "one_optional_scope", "review_save_access", "selected_count_visible")}
            navigation = await review_link()
            await fill(cdp, "service-id", f"economy-{fixture.population}")
            await fill(cdp, "port", str(19100 + fixture.population))
            await expected(cdp)
            await key(cdp, "#save")
            await cdp.settle("draft===null&&!busy")
            saved = json.loads(fixture.state.config_path.read_bytes())
            target = saved["services"][str(19100 + fixture.population)]
            critical["actual_saved_exact_subset_identity"] = (
                target["service_id"] == f"economy-{fixture.population}"
                and set(target["endpoint_ids"]) == set(selected)
                and len(target["endpoint_ids"]) == len(selected)
                and saved["services"]["19080"] == fixture.document["services"]["19080"])
        else:
            await fill(cdp, "port", "19095")
            await cdp.evaluate("""window.__economyOriginal=JSON.stringify({values:draft.values,selected:[...draft.selected].sort(),revision:draft.revision});""")
            await key(cdp, "#editor-library")
            await key(cdp, "#library-accounts")
            await key(cdp, f'#account-endpoints input[data-endpoint-id="{fixture.members[0]}"]', checkbox=True)
            await key(cdp, "#library-close")
            await fill(cdp, "endpoint-search", fixture.target)
            await key(cdp, f'button[data-selection-key="endpoint-account:{fixture.target}"]')
            await check("explicit_context_fields_locked_before_review", f"""accountContext.endpoint_id==={json.dumps(fixture.target)}
              &&!accountContext.reviewed&&document.getElementById('account-fields').disabled
              &&accountSelected.size===1&&accountSelected.has({json.dumps(fixture.members[0])})""")
            economics = json.loads(await cdp.evaluate("""JSON.stringify({
              no_unrelated_import_help:[...document.querySelectorAll('#library p')].filter(e=>e.checkVisibility()).every(e=>!/^Import one existing/.test(e.textContent)),
              concise_context_selection:!document.getElementById('account-context-targets').textContent.includes(""" + json.dumps(fixture.members[0]) + """)
            })"""))
            await capture("context-before-review")
            await key(cdp, "#account-use-context")
            await check("explicit_use_only_exact_target", f"accountSelected.size===1&&accountSelected.has({json.dumps(fixture.target)})&&accountContext.reviewed")
            await fill(cdp, "account-username", "PRIVATE_ECONOMY_USER_CANARY")
            await fill(cdp, "account-password", "PRIVATE_ECONOMY_PASSWORD_CANARY")
            await key(cdp, "#library-overview")
            await check("Back_is_library_overview_not_Close", "controlView==='library'&&libraryTask==='overview'&&!document.getElementById('editor').checkVisibility()")
            await check("Back_clears_new_secrets", "!document.getElementById('account-username').value&&!document.getElementById('account-password').value")
            await key(cdp, "#library-close")
            await check("Close_returns_exact_editor_focus", f"controlView==='editor'&&document.activeElement.dataset.selectionKey==='endpoint-account:{fixture.target}'")
            await check("same_B_D_objects_values_members_revision", """draft===window.__economyDraft&&draft.base===window.__economyBase
              &&JSON.stringify({values:draft.values,selected:[...draft.selected].sort(),revision:draft.revision})===window.__economyOriginal""")
            saved = json.loads(fixture.state.config_path.read_bytes())

        calls = json.loads(await cdp.evaluate("JSON.stringify(window.__economyCalls)"))
        writes = [row for row in calls if row["method"] not in {"GET", "HEAD"}]
        if case == "accounts72":
            critical["zero_writes_from_context_navigation"] = writes == []
        else:
            critical["one_actual_current_CAS_exact_scope_desired_only"] = len(writes) == 1 and all(
                writes[0].get(key) is True for key in ("exact_members", "CAS", "incarnation", "protocol", "desired_only")) and writes[0]["status"] == 200
        critical["unrelated_configuration_preserved"] = saved["economy_unrelated"] == fixture.document["economy_unrelated"]
        critical["no_runtime_control_or_event_reads"] = not fixture.requests and not fixture.adapter.calls and not any(row["path"].startswith("/api/events") for row in calls)
        await check("no_secrets_in_visible_text_storage_URL", """(()=>{
          const bad=/PRIVATE_ECONOMY_(?:USER|PASSWORD)_CANARY/;
          return !bad.test(document.body.textContent+location.href)
            &&![localStorage,sessionStorage].some(s=>Object.keys(s).some(k=>bad.test(k+s.getItem(k))));
        })()""")
        await check("no_false_live_readiness", """![...document.querySelectorAll('.nx-state')]
          .some(e=>/^Ready$|^Verified$|VPN connected/i.test(e.textContent))""")
        await check("actual_unauthorized_configuration_read_denied", "(async()=>(await fetch('/api/configuration',{credentials:'omit'})).status===401)()")
        await check("focused_target_visible_not_occluded", """(()=>{
          const e=document.activeElement,r=e.getBoundingClientRect();
          const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
          return e.checkVisibility()&&r.top>=0&&r.bottom<=innerHeight&&(hit===e||e.contains(hit));
        })()""")
        layout = json.loads(await cdp.evaluate(controls.LAYOUT))
        await capture("completed")
        critical["names_44px_no_page_overflow"] = all(not row["pageOverflow"] and all(
            c["target44"] and bool(c["name"]) for c in row["controls"]) for row in [layout,*stage_layouts])
        after_assets = await served()
        assert after_assets == before_assets
        (output / "served7.json").write_text(json.dumps({"before":before_assets,"after":after_assets},indent=2),encoding="utf-8")
        # Save's ordinary flow is tested by actual keyboard activation above.
        (output / "economy-facts.json").write_text(json.dumps({"case":case,"baseline":BASELINE,
            "critical":critical,"economy":economics,"observations":measures,"review_navigation":navigation,
            "requests":[{k:row[k] for k in ("path","method","status") if k in row} for row in calls]},indent=2),encoding="utf-8")
        registry = json.loads((Path(__file__).resolve().parents[1] /
            "docs/web-control-centre/evidence/workspace-economy-v1/cohort.json").read_bytes())
        assert set(critical) == set(registry["common_critical"] + registry["cases"][case]["critical"])
        assert set(economics) == set(registry["cases"][case]["economy"])
        qualify_cases(critical)
        if not BASELINE:
            qualify_cases(economics)
        return critical, captures
    except Exception:
        (output / "economy-failure.json").write_text(json.dumps({"case":case,"phase":phase,
            "critical":critical,"economy":economics},indent=2),encoding="utf-8")
        raise


async def main(args):
    global CASE, BASELINE, args_installed
    CASE, BASELINE = args.case, not args.candidate
    args_installed = args.installed.resolve()
    output = await run(args, fixture_class=EconomyFixture, exercise_case=exercise)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--case", choices=("port72","select72","select216","accounts72"),required=True)
    parser.add_argument("--candidate", action="store_true")
    print(asyncio.run(main(parser.parse_args())))
